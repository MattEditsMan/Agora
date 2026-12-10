"""Shared fixtures for the generated API tests."""

import pytest
from api.routers.api.internal.health import draining
from env.telemetry import env as telemetry_env
from fastapi import FastAPI
from fastapi.testclient import TestClient
from mistralai_capabilities.fastapi.hooks import FastAPIHooks

telemetry_env.telemetry_enabled = False


def build_app(
    *,
    hooks: FastAPIHooks | None = None,
    routers: str = "api.routers",
    prefix: str = "",
) -> FastAPI:
    # Importing api.main constructs its module-level app, so do it only after telemetry is disabled.
    from api.main import create_app

    app = create_app(hooks=hooks if hooks is not None else FastAPIHooks.empty())
    if routers != "api.routers" or prefix:
        from mistralai_capabilities.fastapi.routing import create_api_router

        app.router.routes.clear()
        app.include_router(create_api_router(routers, prefix=prefix))
    app.dependency_overrides[draining] = lambda: False
    return app


@pytest.fixture
def client() -> TestClient:
    return TestClient(build_app())


_INSTALLED = {"done": False}
_CUMULATIVE = {"reader": None}


class _MetricReader:
    """Delta view over one process-wide InMemoryMetricReader.

    OpenTelemetry refuses a second MeterProvider per process, so the reader is installed once for
    the session and each test reads the change since it started.
    """

    def __init__(self, reader) -> None:
        self._reader = reader
        self._baseline = self._snapshot()

    def _snapshot(self) -> dict:
        totals: dict = {}
        data = self._reader.get_metrics_data()
        if data is None:
            return totals
        for resource in data.resource_metrics:
            for scope in resource.scope_metrics:
                for metric in scope.metrics:
                    for point in getattr(metric.data, "data_points", []):
                        key = (metric.name, frozenset(point.attributes.items()))
                        value = getattr(point, "value", None)
                        if value is None and hasattr(point, "count"):
                            value = point.count
                        totals[key] = totals.get(key, 0) + (value or 0)
        return totals

    def total(self, name: str, attrs: dict | None = None) -> int:
        current = self._snapshot()
        total = 0
        for (metric_name, point_attrs), value in current.items():
            if metric_name != name:
                continue
            if attrs is not None:
                got = dict(point_attrs)
                if not all(got.get(key) == want for key, want in attrs.items()):
                    continue
            total += value - self._baseline.get((metric_name, point_attrs), 0)
        return total


@pytest.fixture
def metric_reader():
    from opentelemetry.metrics import set_meter_provider
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import InMemoryMetricReader

    if not _INSTALLED["done"]:
        reader = InMemoryMetricReader()
        set_meter_provider(MeterProvider(metric_readers=[reader]))
        _CUMULATIVE["reader"] = reader
        _INSTALLED["done"] = True
    yield _MetricReader(_CUMULATIVE["reader"])

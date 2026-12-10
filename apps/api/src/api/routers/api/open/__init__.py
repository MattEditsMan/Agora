"""Public surface: signup, login and the live socket. No version, no caller required."""

from fastapi import params

segment = ""

dependencies: tuple[params.Depends, ...] = ()

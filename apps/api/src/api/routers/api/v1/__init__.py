"""The authenticated API. Every route below answers on behalf of a signed-in person."""

from fastapi import params

from api.routers.api._deps import current_user

dependencies: tuple[params.Depends, ...] = (params.Depends(current_user),)

"""Join an Orbita with its invite code."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._views import JoinResult
from db.accessors import agora_member as members_accessor
from db.accessors import agora_space as spaces_accessor
from db.models.agora_member import AgoraMember

router = APIRouter()


class JoinPayload(BaseModel):
    code: str = Field(min_length=4, max_length=20)


@router.post("", operation_id="spaces_join", summary="Join an Orbita with a code")
async def join(payload: JoinPayload, user: CurrentUser, session: DbSession) -> JoinResult:
    space = await spaces_accessor.get_by_join_code(session, payload.code.strip().lower())
    if space is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Codice sconosciuto")
    existing = await members_accessor.get(session, space.id, user.id)
    if existing is not None:
        if existing.banned:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Sei stato espulso da questa Orbita")
        return JoinResult(space_id=space.id, name=space.name)
    await members_accessor.add(session, AgoraMember(space_id=space.id, user_id=user.id, role="member"))
    return JoinResult(space_id=space.id, name=space.name)

from fastapi import APIRouter, HTTPException
from ..core import database as db
from ..models.user import User

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/{phone}")
async def get_user(phone: str):
    user_data = await db.get_user_by_phone(phone)
    if not user_data:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    return user_data


@router.get("/{user_id}/history")
async def get_history(user_id: str):
    history = await db.get_user_slide_history(user_id, limit=10)
    return {"history": history}

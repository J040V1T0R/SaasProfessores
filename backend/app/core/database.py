from supabase import create_client, Client
from .config import settings
from typing import Optional
import logging

logger = logging.getLogger(__name__)

_supabase_client: Optional[Client] = None


def _ensure_buckets_on_startup():
    from ..services.storage_service import _ensure_buckets
    _ensure_buckets()


def get_supabase() -> Client:
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = create_client(
            settings.supabase_url,
            settings.supabase_service_key,
        )
    return _supabase_client


# ── Helpers de acesso ao banco ────────────────────────────────────────


async def get_user_by_phone(phone: str) -> Optional[dict]:
    client = get_supabase()
    result = client.table("users").select("*").eq("phone", phone).maybe_single().execute()
    return result.data


async def upsert_user(data: dict) -> dict:
    client = get_supabase()
    result = (
        client.table("users")
        .upsert(data, on_conflict="phone")
        .execute()
    )
    return result.data[0]


async def get_conversation(user_id: str) -> Optional[dict]:
    client = get_supabase()
    result = (
        client.table("conversations")
        .select("*")
        .eq("user_id", user_id)
        .maybe_single()
        .execute()
    )
    return result.data


async def upsert_conversation(data: dict) -> dict:
    client = get_supabase()
    result = (
        client.table("conversations")
        .upsert(data, on_conflict="user_id")
        .execute()
    )
    return result.data[0]


async def create_slide_request(data: dict) -> dict:
    client = get_supabase()
    result = client.table("slide_requests").insert(data).execute()
    return result.data[0]


async def update_slide_request(request_id: str, data: dict) -> dict:
    client = get_supabase()
    result = (
        client.table("slide_requests")
        .update(data)
        .eq("id", request_id)
        .execute()
    )
    return result.data[0]


async def increment_user_slides(user_id: str) -> None:
    client = get_supabase()
    client.rpc("increment_slides_used", {"p_user_id": user_id}).execute()


async def get_user_slide_history(user_id: str, limit: int = 5) -> list:
    client = get_supabase()
    result = (
        client.table("slide_requests")
        .select("topic, level, created_at, pptx_url")
        .eq("user_id", user_id)
        .eq("status", "done")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return result.data or []

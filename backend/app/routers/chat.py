"""
Router de chat para testes sem WhatsApp.
Simula o bot exatamente como funciona no WhatsApp,
mas retorna as respostas como JSON para o frontend.
"""
import logging
from unittest.mock import patch, AsyncMock
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from ..services import mock_whatsapp
from ..core import database as db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])

TEST_PHONE = "5500000000000"


class ChatMessageRequest(BaseModel):
    message: str
    has_media: bool = False
    media_url: Optional[str] = None


class ChatMessageResponse(BaseModel):
    messages: list
    state: str
    context: dict


@router.post("/message", response_model=ChatMessageResponse)
async def send_message(req: ChatMessageRequest):
    """
    Processa uma mensagem e retorna as respostas do bot.
    Quando entrar em modo GENERATING, executa a geração de slides
    de forma síncrona e retorna tudo na mesma resposta.
    """
    captured = mock_whatsapp.start_capture()

    with patch("app.services.conversation.wa", mock_whatsapp):
        # Substitui a chamada Celery por execução direta síncrona
        with patch("app.services.conversation.generate_slides_task") as mock_task:
            mock_task.delay = lambda **kw: None  # captura os kwargs
            mock_task.delay.call_args_kwargs = {}

            # Wrapper que captura os argumentos da task
            generation_kwargs = {}

            def capture_delay(**kwargs):
                generation_kwargs.update(kwargs)

            mock_task.delay = capture_delay

            from ..services.conversation import process_message
            await process_message(
                phone=TEST_PHONE,
                message_text=req.message,
                has_media=req.has_media,
                media_url=req.media_url,
            )

        # Se a conversa entrou em GENERATING, executa a geração agora
        if generation_kwargs:
            await _run_generation_sync(generation_kwargs, captured)

    user_data = await db.get_user_by_phone(TEST_PHONE)
    conv_data = {}
    if user_data:
        conv_data = await db.get_conversation(user_data["id"]) or {}

    return ChatMessageResponse(
        messages=captured,
        state=conv_data.get("state", "idle"),
        context=conv_data.get("context", {}),
    )


async def _run_generation_sync(kwargs: dict, captured: list):
    """Executa a geração de slides de forma síncrona no contexto do teste."""
    with patch("app.tasks.generate_slides.wa", mock_whatsapp), \
         patch("app.services.conversation.wa", mock_whatsapp):
        try:
            from ..tasks.generate_slides import _run_generation
            await _run_generation(**kwargs)
        except Exception as e:
            logger.error(f"Erro na geração de teste: {e}", exc_info=True)
            captured.append({
                "type": "text",
                "content": (
                    f"❌ Erro ao gerar slides: {str(e)}\n\n"
                    "Verifique se a ANTHROPIC_API_KEY está configurada no .env"
                ),
            })


@router.post("/reset")
async def reset_chat():
    """Reinicia a conversa de teste."""
    user_data = await db.get_user_by_phone(TEST_PHONE)
    if user_data:
        await db.upsert_conversation({
            "user_id": user_data["id"],
            "state": "idle",
            "context": {},
        })
    return {"status": "ok"}


@router.get("/state")
async def get_state():
    """Estado atual da conversa de teste."""
    user_data = await db.get_user_by_phone(TEST_PHONE)
    if not user_data:
        return {"state": "idle", "context": {}}
    conv_data = await db.get_conversation(user_data["id"]) or {}
    return {"state": conv_data.get("state", "idle"), "context": conv_data.get("context", {})}

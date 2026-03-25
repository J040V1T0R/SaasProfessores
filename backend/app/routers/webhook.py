"""
Router do webhook da Evolution API.
Recebe todos os eventos do WhatsApp e roteia para o handler de conversa.
"""
import logging
from fastapi import APIRouter, Request, HTTPException, Header
from ..core.config import settings
from ..services.conversation import process_message

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/webhook", tags=["webhook"])

SUPPORTED_MESSAGE_TYPES = {"conversation", "extendedTextMessage", "imageMessage", "documentMessage"}


@router.post("/evolution")
async def evolution_webhook(request: Request, apikey: str = Header(default=None)):
    """
    Recebe eventos da Evolution API.
    A Evolution API envia todos os eventos para esta URL.
    """
    # Valida a API key
    if apikey != settings.evolution_api_key:
        raise HTTPException(status_code=401, detail="Unauthorized")

    payload = await request.json()
    event = payload.get("event", "")

    # Só processa mensagens recebidas (ignora eventos de status, acks, etc.)
    if event != "messages.upsert":
        return {"status": "ignored", "event": event}

    data = payload.get("data", {})
    messages = data if isinstance(data, list) else [data]

    for msg in messages:
        await _process_incoming_message(msg)

    return {"status": "ok"}


async def _process_incoming_message(msg: dict):
    """Extrai dados da mensagem e chama o handler de conversa."""
    key = msg.get("key", {})

    # Ignora mensagens enviadas por nós mesmos
    if key.get("fromMe"):
        return

    # Número do remetente (formato: 5511999999999@s.whatsapp.net)
    remote_jid = key.get("remoteJid", "")
    phone = remote_jid.replace("@s.whatsapp.net", "").replace("@c.us", "")

    if not phone or "@g.us" in remote_jid:
        return  # Ignora grupos

    message_obj = msg.get("message", {})
    if not message_obj:
        return

    msg_type = list(message_obj.keys())[0] if message_obj else ""

    if msg_type not in SUPPORTED_MESSAGE_TYPES:
        logger.debug(f"Tipo de mensagem ignorado: {msg_type}")
        return

    # Extrai texto
    text = ""
    has_media = False
    media_url = None

    if msg_type == "conversation":
        text = message_obj.get("conversation", "")
    elif msg_type == "extendedTextMessage":
        text = message_obj.get("extendedTextMessage", {}).get("text", "")
    elif msg_type in ("imageMessage", "documentMessage"):
        has_media = True
        caption = message_obj.get(msg_type, {}).get("caption", "")
        text = caption
        # A URL da mídia será processada pelo serviço de download
        media_url = msg.get("mediaUrl") or msg.get("message", {}).get(msg_type, {}).get("url")

    if not text and not has_media:
        return

    logger.info(f"Mensagem recebida de {phone}: {text[:50] if text else '[mídia]'}")

    try:
        await process_message(
            phone=phone,
            message_text=text,
            has_media=has_media,
            media_url=media_url,
        )
    except Exception as e:
        logger.error(f"Erro ao processar mensagem de {phone}: {e}", exc_info=True)

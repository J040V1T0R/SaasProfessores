import httpx
import logging
from typing import Optional
from ..core.config import settings

logger = logging.getLogger(__name__)

BASE_URL = settings.evolution_api_url
INSTANCE = settings.evolution_instance_name
HEADERS = {
    "apikey": settings.evolution_api_key,
    "Content-Type": "application/json",
}


async def send_text(phone: str, message: str) -> bool:
    """Envia mensagem de texto simples."""
    url = f"{BASE_URL}/message/sendText/{INSTANCE}"
    payload = {
        "number": phone,
        "text": message,
    }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, json=payload, headers=HEADERS)
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"Erro ao enviar texto para {phone}: {e}")
        return False


async def send_typing(phone: str, duration_ms: int = 3000) -> None:
    """Mostra 'digitando...' por alguns segundos."""
    url = f"{BASE_URL}/chat/sendPresence/{INSTANCE}"
    payload = {
        "number": phone,
        "options": {"presence": "composing", "delay": duration_ms},
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(url, json=payload, headers=HEADERS)
    except Exception:
        pass  # Não é crítico


async def send_document(phone: str, file_url: str, filename: str, caption: str = "") -> bool:
    """Envia arquivo (PPTX ou PDF) via URL."""
    url = f"{BASE_URL}/message/sendMedia/{INSTANCE}"
    payload = {
        "number": phone,
        "mediatype": "document",
        "mimetype": _get_mimetype(filename),
        "caption": caption,
        "media": file_url,
        "fileName": filename,
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(url, json=payload, headers=HEADERS)
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"Erro ao enviar documento para {phone}: {e}")
        return False


async def send_image(phone: str, image_url: str, caption: str = "") -> bool:
    """Envia imagem (ex: capa do slide como preview)."""
    url = f"{BASE_URL}/message/sendMedia/{INSTANCE}"
    payload = {
        "number": phone,
        "mediatype": "image",
        "caption": caption,
        "media": image_url,
    }
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(url, json=payload, headers=HEADERS)
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"Erro ao enviar imagem para {phone}: {e}")
        return False


async def send_list_message(phone: str, title: str, body: str, sections: list[dict]) -> bool:
    """Envia mensagem com lista de opções (botões interativos)."""
    url = f"{BASE_URL}/message/sendList/{INSTANCE}"
    payload = {
        "number": phone,
        "title": title,
        "description": body,
        "buttonText": "Ver opções",
        "footerText": "Escolha uma opção",
        "sections": sections,
    }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, json=payload, headers=HEADERS)
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"Erro ao enviar lista para {phone}: {e}")
        # Fallback para texto simples se lista não funcionar
        text = f"*{title}*\n{body}\n\n"
        for section in sections:
            for row in section.get("rows", []):
                text += f"• {row['title']}\n"
        return await send_text(phone, text)


async def send_buttons(phone: str, body: str, buttons: list[dict], footer: str = "") -> bool:
    """Envia mensagem com botões de resposta rápida."""
    url = f"{BASE_URL}/message/sendButtons/{INSTANCE}"
    payload = {
        "number": phone,
        "description": body,
        "footer": footer,
        "buttons": buttons,
    }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, json=payload, headers=HEADERS)
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"Botões não suportados ({e}), usando texto simples")
        options = "\n".join([f"• {b['displayText']}" for b in buttons])
        return await send_text(phone, f"{body}\n\n{options}")


async def download_media(message_key: str) -> Optional[bytes]:
    """Baixa mídia de uma mensagem recebida."""
    url = f"{BASE_URL}/chat/getBase64FromMediaMessage/{INSTANCE}"
    payload = {"message": {"key": message_key}, "convertToMp4": False}
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(url, json=payload, headers=HEADERS)
            resp.raise_for_status()
            data = resp.json()
            import base64
            return base64.b64decode(data.get("base64", ""))
    except Exception as e:
        logger.error(f"Erro ao baixar mídia: {e}")
        return None


def _get_mimetype(filename: str) -> str:
    if filename.endswith(".pptx"):
        return "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    if filename.endswith(".pdf"):
        return "application/pdf"
    return "application/octet-stream"

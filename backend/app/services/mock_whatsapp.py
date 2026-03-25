"""
Mock do WhatsApp para modo de teste (interface web).
Captura todas as mensagens que seriam enviadas via WhatsApp
e as armazena para retornar ao frontend.
"""
from contextvars import ContextVar
from typing import Optional

# Contexto assíncrono: lista de mensagens capturadas na requisição atual
_captured: ContextVar[list] = ContextVar("captured_messages", default=None)


def start_capture() -> list:
    """Inicia a captura de mensagens. Retorna a lista compartilhada."""
    buf = []
    _captured.set(buf)
    return buf


def _append(msg: dict):
    buf = _captured.get(None)
    if buf is not None:
        buf.append(msg)


# ── Funções que substituem o whatsapp_service em modo teste ──────────

async def send_text(phone: str, message: str) -> bool:
    _append({"type": "text", "content": message})
    return True


async def send_typing(phone: str, duration_ms: int = 3000) -> None:
    pass  # ignorado no teste


async def send_document(phone: str, file_url: str, filename: str, caption: str = "") -> bool:
    _append({
        "type": "document",
        "filename": filename,
        "url": file_url,
        "caption": caption,
    })
    return True


async def send_image(phone: str, image_url: str, caption: str = "") -> bool:
    _append({"type": "image", "url": image_url, "caption": caption})
    return True


async def send_list_message(phone: str, title: str, body: str, sections: list) -> bool:
    text = f"*{title}*\n{body}\n\n"
    for section in sections:
        for row in section.get("rows", []):
            text += f"• {row['title']}\n"
    _append({"type": "text", "content": text})
    return True


async def send_buttons(phone: str, body: str, buttons: list, footer: str = "") -> bool:
    options = "\n".join([f"• {b.get('displayText', b.get('title', ''))}" for b in buttons])
    _append({"type": "text", "content": f"{body}\n\n{options}"})
    return True


async def download_media(message_key: str) -> Optional[bytes]:
    return None

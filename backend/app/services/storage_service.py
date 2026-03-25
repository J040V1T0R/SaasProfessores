import logging
from pathlib import Path
from ..core.database import get_supabase
from ..core.config import settings

logger = logging.getLogger(__name__)

BUCKET_SLIDES = "slides"
BUCKET_TEMPLATES = "templates"


def _ensure_buckets():
    """Cria os buckets no Supabase se não existirem."""
    client = get_supabase()
    for bucket in [BUCKET_SLIDES, BUCKET_TEMPLATES]:
        try:
            client.storage.create_bucket(bucket, options={"public": True})
        except Exception:
            pass  # Bucket já existe


async def upload_slide_file(file_path: Path, user_id: str) -> str:
    """
    Faz upload de PPTX ou PDF para o Supabase Storage.
    Retorna a URL pública do arquivo.
    """
    client = get_supabase()
    remote_path = f"{user_id}/{file_path.name}"

    with open(file_path, "rb") as f:
        content = f.read()

    mimetype = (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        if file_path.suffix == ".pptx"
        else "application/pdf"
    )

    client.storage.from_(BUCKET_SLIDES).upload(
        path=remote_path,
        file=content,
        file_options={"content-type": mimetype, "upsert": "true"},
    )

    url = client.storage.from_(BUCKET_SLIDES).get_public_url(remote_path)
    logger.info(f"Arquivo enviado: {url}")
    return url


async def upload_user_template(file_content: bytes, user_id: str, filename: str) -> str:
    """
    Faz upload do template enviado pelo professor.
    Retorna a URL pública.
    """
    client = get_supabase()
    remote_path = f"{user_id}/{filename}"

    client.storage.from_(BUCKET_TEMPLATES).upload(
        path=remote_path,
        file=file_content,
        file_options={"content-type": "image/jpeg", "upsert": "true"},
    )

    url = client.storage.from_(BUCKET_TEMPLATES).get_public_url(remote_path)
    return url


async def delete_file(bucket: str, path: str) -> None:
    client = get_supabase()
    client.storage.from_(bucket).remove([path])

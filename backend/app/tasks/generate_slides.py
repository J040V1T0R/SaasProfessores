"""
Task Celery: geração assíncrona de slides.
Roda em background para não bloquear o webhook do WhatsApp.
"""
import asyncio
import logging
from typing import Optional
from .celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=2, default_retry_delay=10)
def generate_slides_task(
    self,
    user_id: str,
    phone: str,
    topic: str,
    level: str,
    slides_count: Optional[int],
    colors: str = "",
    template_style: str = "profissional",
    user_template_url: Optional[str] = None,
    adjustment_request: Optional[str] = None,
):
    """
    Task principal de geração de slides.
    1. Claude gera estrutura JSON
    2. python-pptx monta o arquivo
    3. LibreOffice converte para PDF
    4. Upload para Supabase Storage
    5. Envia PPTX + PDF pelo WhatsApp
    6. Atualiza banco de dados
    """
    try:
        asyncio.run(_run_generation(
            user_id=user_id,
            phone=phone,
            topic=topic,
            level=level,
            slides_count=slides_count,
            colors=colors,
            template_style=template_style,
            user_template_url=user_template_url,
            adjustment_request=adjustment_request,
        ))
    except Exception as exc:
        logger.error(f"Erro na geração de slides para {phone}: {exc}", exc_info=True)
        try:
            self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            # Notifica o professor sobre o erro
            asyncio.run(_notify_error(phone))


async def _run_generation(
    user_id: str,
    phone: str,
    topic: str,
    level: str,
    slides_count: Optional[int],
    colors: str,
    template_style: str,
    user_template_url: Optional[str],
    adjustment_request: Optional[str],
):
    from ..services import ai_service, slide_service, storage_service, whatsapp_service as wa
    from ..core import database as db
    from ..services.conversation import mark_generation_completed

    # 1. Cria registro no banco
    slide_record = await db.create_slide_request({
        "user_id": user_id,
        "topic": topic,
        "level": level,
        "slides_count": slides_count or 0,
        "colors": colors,
        "template_style": template_style,
        "status": "processing",
    })
    request_id = slide_record["id"]

    # 2. Claude gera a estrutura JSON dos slides
    logger.info(f"Gerando estrutura IA: {topic} / {level}")
    structure = await ai_service.generate_slide_structure(
        topic=topic,
        level=level,
        slides_count=slides_count or 0,
        colors=colors,
        adjustment_request=adjustment_request or "",
    )

    actual_count = len(structure.slides)

    # 3. python-pptx monta o PPTX
    logger.info("Montando PPTX...")
    pptx_path = slide_service.generate_pptx(structure, style=template_style)

    # 4. Converte para PDF
    logger.info("Convertendo para PDF...")
    pdf_path = slide_service.convert_pptx_to_pdf(pptx_path)

    # 5. Upload para Supabase Storage
    logger.info("Fazendo upload dos arquivos...")
    pptx_url = await storage_service.upload_slide_file(pptx_path, user_id)
    pdf_url = None
    if pdf_path and pdf_path.exists():
        pdf_url = await storage_service.upload_slide_file(pdf_path, user_id)

    # 6. Atualiza registro no banco
    await db.update_slide_request(request_id, {
        "pptx_url": pptx_url,
        "pdf_url": pdf_url,
        "slides_count": actual_count,
        "status": "done",
    })
    await db.increment_user_slides(user_id)

    # 7. Envia arquivos pelo WhatsApp
    pptx_filename = f"Slides - {topic[:40]}.pptx"
    await wa.send_document(
        phone,
        file_url=pptx_url,
        filename=pptx_filename,
        caption=f"📊 Aqui está sua apresentação: *{topic}*",
    )
    if pdf_url:
        pdf_filename = f"Slides - {topic[:40]}.pdf"
        await wa.send_document(
            phone,
            file_url=pdf_url,
            filename=pdf_filename,
            caption="📄 Versão em PDF (para visualizar em qualquer dispositivo)",
        )

    # 8. Mensagem de conclusão + pergunta de feedback
    await mark_generation_completed(
        user_id=user_id,
        phone=phone,
        topic=topic,
        level=level,
        slides_count=actual_count,
        pptx_url=pptx_url,
        pdf_url=pdf_url,
    )

    # Limpa arquivos temporários
    try:
        pptx_path.unlink(missing_ok=True)
        if pdf_path:
            pdf_path.unlink(missing_ok=True)
    except Exception:
        pass


async def _notify_error(phone: str):
    from ..services import whatsapp_service as wa
    from ..services.conversation import MSG_ERROR
    await wa.send_text(phone, MSG_ERROR)

"""
Router de slides — para testes diretos e futuro dashboard.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from ..services import ai_service, slide_service, storage_service
from ..core import database as db

router = APIRouter(prefix="/api/slides", tags=["slides"])


class SlideGenerateRequest(BaseModel):
    user_id: str
    topic: str
    level: str
    slides_count: Optional[int] = None
    colors: Optional[str] = ""
    template_style: str = "profissional"


@router.post("/generate")
async def generate_slide(req: SlideGenerateRequest):
    """
    Endpoint direto para gerar slides (útil para testes e futuro dashboard).
    """
    try:
        structure = await ai_service.generate_slide_structure(
            topic=req.topic,
            level=req.level,
            slides_count=req.slides_count,
            colors=req.colors,
        )
        pptx_path = slide_service.generate_pptx(structure, style=req.template_style)
        pdf_path = slide_service.convert_pptx_to_pdf(pptx_path)

        pptx_url = await storage_service.upload_slide_file(pptx_path, req.user_id)
        pdf_url = None
        if pdf_path and pdf_path.exists():
            pdf_url = await storage_service.upload_slide_file(pdf_path, req.user_id)

        return {
            "status": "done",
            "slides_count": len(structure.slides),
            "title": structure.title,
            "pptx_url": pptx_url,
            "pdf_url": pdf_url,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/preview-structure")
async def preview_structure(req: SlideGenerateRequest):
    """
    Retorna apenas o JSON da estrutura gerada pelo Claude (sem montar o PPTX).
    Útil para depuração e validação de conteúdo.
    """
    structure = await ai_service.generate_slide_structure(
        topic=req.topic,
        level=req.level,
        slides_count=req.slides_count,
        colors=req.colors,
    )
    return structure.model_dump()

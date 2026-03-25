from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SlideRequest(BaseModel):
    id: Optional[str] = None
    user_id: str
    topic: str
    level: str
    slides_count: int
    colors: Optional[str] = None
    template_style: str = "profissional"
    user_template_url: Optional[str] = None
    pptx_url: Optional[str] = None
    pdf_url: Optional[str] = None
    status: str = "pending"   # pending | processing | done | error
    created_at: Optional[datetime] = None


class SlideStructure(BaseModel):
    """Estrutura retornada pelo Claude para montar os slides."""
    title: str
    subject: str
    level: str
    slides: list[dict]   # [{title, content, speaker_notes, slide_type}]
    color_primary: str = "#1565C0"
    color_secondary: str = "#FFFFFF"
    color_accent: str = "#FFC107"

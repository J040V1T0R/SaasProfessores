from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from enum import Enum


class ConversationState(str, Enum):
    IDLE = "idle"
    MENU = "menu"
    COLLECTING_TOPIC = "collecting_topic"
    COLLECTING_LEVEL = "collecting_level"
    COLLECTING_SLIDES_COUNT = "collecting_slides_count"
    COLLECTING_COLORS = "collecting_colors"
    COLLECTING_TEMPLATE_CHOICE = "collecting_template_choice"
    COLLECTING_TEMPLATE_FILE = "collecting_template_file"
    GENERATING = "generating"
    COMPLETED = "completed"
    FEEDBACK = "feedback"
    ADJUSTING = "adjusting"
    HISTORY = "history"
    HELP = "help"


class ConversationContext(BaseModel):
    # Dados coletados durante a conversa
    topic: Optional[str] = None           # ex: "Frações"
    level: Optional[str] = None           # ex: "5° ano do Ensino Fundamental"
    slides_count: Optional[int] = None    # None = automático
    colors: Optional[str] = None          # ex: "azul e branco"
    template_style: Optional[str] = None  # profissional | colorido | minimalista | infantil
    user_template_url: Optional[str] = None  # URL do template enviado pelo professor
    adjustment_request: Optional[str] = None  # pedido de ajuste no feedback
    last_slide_url: Optional[str] = None  # URL do último slide gerado


class Conversation(BaseModel):
    id: Optional[str] = None
    user_id: str
    state: ConversationState = ConversationState.IDLE
    context: ConversationContext = ConversationContext()
    updated_at: Optional[datetime] = None

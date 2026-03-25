from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum


class PlanType(str, Enum):
    FREE = "free"
    ESSENCIAL = "essencial"
    PRO = "pro"
    ESCOLA = "escola"


PLAN_LIMITS = {
    PlanType.FREE: 5,
    PlanType.ESSENCIAL: 30,
    PlanType.PRO: 999999,   # ilimitado
    PlanType.ESCOLA: 999999,
}


class User(BaseModel):
    id: Optional[str] = None
    phone: str                          # número WhatsApp: 5511999999999
    name: Optional[str] = None
    plan: PlanType = PlanType.FREE
    slides_used_month: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def monthly_limit(self) -> int:
        return PLAN_LIMITS[self.plan]

    @property
    def can_generate(self) -> bool:
        return self.slides_used_month < self.monthly_limit

    @property
    def remaining_this_month(self) -> int:
        return max(0, self.monthly_limit - self.slides_used_month)

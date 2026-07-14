"""Pydantic request/response schemas."""
import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models import Sentiment, InteractionType


# ---------- HCP ----------

class HCPBase(BaseModel):
    name: str
    specialty: Optional[str] = None
    institution: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    created_at: datetime


# ---------- Interaction ----------

class InteractionBase(BaseModel):
    hcp_id: uuid.UUID
    interaction_type: InteractionType = InteractionType.meeting
    date: str
    time: str
    attendees: list[str] = []
    topics_discussed: Optional[str] = None
    materials_shared: list[str] = []
    samples_distributed: list[str] = []
    sentiment: Sentiment = Sentiment.neutral
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_suggested_followups: list[str] = []


class InteractionCreate(InteractionBase):
    source: str = "form"
    raw_chat_transcript: Optional[str] = None


class InteractionUpdate(BaseModel):
    """All fields optional -- used by the `edit_interaction` LangGraph tool and PATCH endpoint."""
    interaction_type: Optional[InteractionType] = None
    date: Optional[str] = None
    time: Optional[str] = None
    attendees: Optional[list[str]] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[list[str]] = None
    samples_distributed: Optional[list[str]] = None
    sentiment: Optional[Sentiment] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_suggested_followups: Optional[list[str]] = None


class InteractionOut(InteractionBase):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    source: str
    created_at: datetime
    updated_at: datetime


# ---------- Chat ----------

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    hcp_id: Optional[uuid.UUID] = None
    interaction_id: Optional[uuid.UUID] = None


class ChatResponse(BaseModel):
    reply: str
    tool_called: Optional[str] = None
    interaction: Optional[InteractionOut] = None
    suggested_followups: list[str] = []

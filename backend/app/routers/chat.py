import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import schemas, crud
from app.database import get_db
from app.agent.graph import run_agent

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    try:
        result = run_agent(
            db,
            message=payload.message,
            hcp_id=str(payload.hcp_id) if payload.hcp_id else None,
            interaction_id=str(payload.interaction_id) if payload.interaction_id else None,
        )
    except Exception as exc:
        logger.exception("Agent failed to process chat message")
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}") from exc

    interaction_out = None
    suggested_followups: list[str] = []

    tool_payload = result.get("tool_payload") or {}
    interaction_id = tool_payload.get("interaction_id")
    if interaction_id:
        import uuid as _uuid
        interaction = crud.get_interaction(db, _uuid.UUID(interaction_id))
        if interaction:
            interaction_out = interaction

    if result.get("tool_called") == "suggest_followup":
        suggested_followups = tool_payload.get("suggestions", [])

    return schemas.ChatResponse(
        reply=result["reply"],
        tool_called=result.get("tool_called"),
        interaction=interaction_out,
        suggested_followups=suggested_followups,
    )

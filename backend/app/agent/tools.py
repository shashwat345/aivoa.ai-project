"""The 5 LangGraph tools available to the HCP interaction agent.

1. log_interaction        -- captures a new interaction from free text (LLM summarization +
                              entity extraction), mandatory per assignment spec.
2. edit_interaction        -- modifies an already-logged interaction, mandatory per assignment spec.
3. search_hcp_history      -- looks up an HCP's past interactions so the rep / agent has context.
4. suggest_followup        -- LLM-generated next-best-actions for a given interaction.
5. analyze_sentiment       -- classifies HCP sentiment (positive/neutral/negative) from text.
"""
import json
import uuid

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import crud, schemas
from app.agent.llm import invoke_with_fallback

EXTRACTION_PROMPT = """You are an assistant embedded in a Pharma CRM. Extract structured data \
from a field representative's free-text note about a Healthcare Professional (HCP) interaction.

Return ONLY valid JSON with these keys:
- hcp_name (string)
- interaction_type (one of: Meeting, Call, Email, Conference, "Virtual Meeting")
- topics_discussed (string)
- materials_shared (array of strings)
- samples_distributed (array of strings)
- sentiment (one of: positive, neutral, negative)
- outcomes (string)
- follow_up_actions (string)

Note: {note}
JSON:"""

FOLLOWUP_PROMPT = """Given this HCP interaction summary, suggest 2-3 concise, actionable follow-up \
tasks for a pharma field representative. Return one per line, no numbering.

Interaction: {summary}"""

SENTIMENT_PROMPT = """Classify the HCP's sentiment expressed in this text as exactly one word: \
positive, neutral, or negative.

Text: {text}"""


def _safe_json_extract(raw: str) -> dict:
    try:
        start = raw.index("{")
        end = raw.rindex("}") + 1
        return json.loads(raw[start:end])
    except Exception:
        return {}


def build_tools(db: Session) -> list[StructuredTool]:
    """Build the 5 tools bound to a request-scoped DB session."""

    # ---------------- 1. log_interaction ----------------
    class LogInteractionArgs(BaseModel):
        note: str = Field(..., description="Free-text note describing the HCP interaction, e.g. "
                                            "'Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure'")
        hcp_name: str | None = Field(None, description="HCP name if already known")

    def log_interaction(note: str, hcp_name: str | None = None) -> str:
        extracted = _safe_json_extract(invoke_with_fallback([
            {"role": "user", "content": EXTRACTION_PROMPT.format(note=note)}
        ]))

        name = hcp_name or extracted.get("hcp_name") or "Unknown HCP"
        hcp = crud.get_or_create_hcp(db, name)

        from datetime import datetime
        now = datetime.now()

        interaction = crud.create_interaction(db, schemas.InteractionCreate(
            hcp_id=hcp.id,
            interaction_type=extracted.get("interaction_type", "Meeting"),
            date=now.strftime("%Y-%m-%d"),
            time=now.strftime("%H:%M"),
            attendees=[],
            topics_discussed=extracted.get("topics_discussed", note),
            materials_shared=extracted.get("materials_shared", []),
            samples_distributed=extracted.get("samples_distributed", []),
            sentiment=extracted.get("sentiment", "neutral"),
            outcomes=extracted.get("outcomes", ""),
            follow_up_actions=extracted.get("follow_up_actions", ""),
            source="chat",
            raw_chat_transcript=note,
        ))
        return json.dumps({
            "status": "logged",
            "interaction_id": str(interaction.id),
            "hcp_name": hcp.name,
            "summary": extracted,
        })

    # ---------------- 2. edit_interaction ----------------
    class EditInteractionArgs(BaseModel):
        interaction_id: str = Field(..., description="UUID of the interaction to edit")
        instructions: str = Field(..., description="Natural language description of what to change, "
                                                     "e.g. 'change sentiment to positive and add that samples were left'")

    def edit_interaction(interaction_id: str, instructions: str) -> str:
        try:
            iid = uuid.UUID(interaction_id)
        except ValueError:
            return json.dumps({"status": "error", "message": "invalid interaction_id"})

        existing = crud.get_interaction(db, iid)
        if not existing:
            return json.dumps({"status": "error", "message": "interaction not found"})

        prompt = f"""You are updating an existing CRM interaction record based on a user's instructions.
Current record (JSON): {json.dumps({
            "interaction_type": existing.interaction_type.value if hasattr(existing.interaction_type, 'value') else existing.interaction_type,
            "topics_discussed": existing.topics_discussed,
            "materials_shared": existing.materials_shared,
            "samples_distributed": existing.samples_distributed,
            "sentiment": existing.sentiment.value if hasattr(existing.sentiment, 'value') else existing.sentiment,
            "outcomes": existing.outcomes,
            "follow_up_actions": existing.follow_up_actions,
        })}

Instructions: {instructions}

Return ONLY a JSON object containing just the fields that should change."""

        patch = _safe_json_extract(invoke_with_fallback([{"role": "user", "content": prompt}]))
        updated = crud.update_interaction(db, iid, schemas.InteractionUpdate(**{
            k: v for k, v in patch.items() if k in schemas.InteractionUpdate.model_fields
        }))
        return json.dumps({"status": "updated", "interaction_id": str(updated.id), "changes": patch})

    # ---------------- 3. search_hcp_history ----------------
    class SearchHistoryArgs(BaseModel):
        hcp_name: str = Field(..., description="Name (or partial name) of the HCP to search history for")

    def search_hcp_history(hcp_name: str) -> str:
        hcp = crud.find_hcp_by_name(db, hcp_name)
        if not hcp:
            return json.dumps({"status": "not_found", "message": f"No HCP found matching '{hcp_name}'"})
        history = crud.list_interactions_for_hcp(db, hcp.id, limit=5)
        return json.dumps({
            "status": "ok",
            "hcp_name": hcp.name,
            "past_interactions": [
                {
                    "date": h.date,
                    "type": h.interaction_type.value if hasattr(h.interaction_type, "value") else h.interaction_type,
                    "topics": h.topics_discussed,
                    "sentiment": h.sentiment.value if hasattr(h.sentiment, "value") else h.sentiment,
                    "outcomes": h.outcomes,
                }
                for h in history
            ],
        })

    # ---------------- 4. suggest_followup ----------------
    class SuggestFollowupArgs(BaseModel):
        interaction_summary: str = Field(..., description="Summary of the interaction to suggest follow-ups for")

    def suggest_followup(interaction_summary: str) -> str:
        raw = invoke_with_fallback([
            {"role": "user", "content": FOLLOWUP_PROMPT.format(summary=interaction_summary)}
        ])
        suggestions = [line.strip("- ").strip() for line in raw.splitlines() if line.strip()]
        return json.dumps({"status": "ok", "suggestions": suggestions})

    # ---------------- 5. analyze_sentiment ----------------
    class SentimentArgs(BaseModel):
        text: str = Field(..., description="Text to analyze HCP sentiment from")

    def analyze_sentiment(text: str) -> str:
        raw = invoke_with_fallback([
            {"role": "user", "content": SENTIMENT_PROMPT.format(text=text)}
        ]).strip().lower()
        sentiment = next((s for s in ("positive", "neutral", "negative") if s in raw), "neutral")
        return json.dumps({"status": "ok", "sentiment": sentiment})

    return [
        StructuredTool.from_function(
            func=log_interaction, name="log_interaction", args_schema=LogInteractionArgs,
            description="Log a new HCP interaction from a free-text note. Uses the LLM to extract "
                        "structured fields (topics, materials, sentiment, outcomes, follow-ups) and "
                        "creates a database record. Use this when the rep describes a visit/call/meeting."
        ),
        StructuredTool.from_function(
            func=edit_interaction, name="edit_interaction", args_schema=EditInteractionArgs,
            description="Edit an already-logged interaction by ID using natural language instructions "
                        "describing what should change."
        ),
        StructuredTool.from_function(
            func=search_hcp_history, name="search_hcp_history", args_schema=SearchHistoryArgs,
            description="Look up a given HCP's past logged interactions for context before/while logging a new one."
        ),
        StructuredTool.from_function(
            func=suggest_followup, name="suggest_followup", args_schema=SuggestFollowupArgs,
            description="Suggest 2-3 concrete next-best-action follow-up tasks based on an interaction summary."
        ),
        StructuredTool.from_function(
            func=analyze_sentiment, name="analyze_sentiment", args_schema=SentimentArgs,
            description="Classify the HCP's sentiment (positive/neutral/negative) expressed in a piece of text."
        ),
    ]

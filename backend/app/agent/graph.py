"""LangGraph StateGraph wiring the HCP interaction agent together.

Architecture
------------
    START -> agent -> (conditional) -> tools -> agent -> ... -> END

The `agent` node calls the Groq LLM (gemma2-9b-it, falling back to llama-3.3-70b-versatile) with
the 5 tools bound via function-calling. If the model requests a tool call, we route to the `tools`
node (a LangGraph prebuilt ToolNode) which executes it against Postgres, appends the tool result
back into the message list, and loops back to `agent` so the model can use that result to compose
its final natural-language reply. If the model does not request a tool, we go straight to END.

In MOCK mode (no GROQ_API_KEY), we skip the LLM tool-calling loop entirely and use a small
keyword router so the whole app remains demoable without a live key.
"""
import json

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from sqlalchemy.orm import Session

from app.agent.state import AgentState
from app.agent.tools import build_tools
from app.agent.llm import get_llm
from app.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are the AI assistant embedded in an AI-first CRM's HCP (Healthcare
Professional) module, used by pharma field representatives. You help reps log interactions with
HCPs, edit past interactions, look up an HCP's interaction history, suggest follow-up actions, and
gauge HCP sentiment. Always prefer calling a tool over guessing. After a tool returns, summarize
the result for the rep in one or two friendly sentences."""


def build_graph(db: Session):
    tools = build_tools(db)
    primary_llm = get_llm(settings.groq_primary_model).bind_tools(tools)
    fallback_llm = get_llm(settings.groq_fallback_model).bind_tools(tools)

    def agent_node(state: AgentState):
        messages = state["messages"]
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)
        try:
            # Primary model per assignment spec (gemma2-9b-it). If Groq has retired/rate-limited
            # it, transparently fall back to the secondary model so the app keeps working.
            response = primary_llm.invoke(messages)
        except Exception:
            response = fallback_llm.invoke(messages)
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()


def run_agent(db: Session, message: str, hcp_id: str | None = None, interaction_id: str | None = None) -> dict:
    """Entry point used by the /api/chat route. Returns a dict with reply text, which tool (if any)
    fired, and the tool's raw payload so the API layer can hydrate the interaction record."""

    if settings.mock_mode:
        return _run_mock(db, message)

    app_graph = build_graph(db)
    initial_state: AgentState = {
        "messages": [HumanMessage(content=message)],
        "hcp_id": hcp_id,
        "interaction_id": interaction_id,
    }
    result = app_graph.invoke(initial_state)

    tool_called = None
    tool_payload = {}
    reply = ""
    for m in result["messages"]:
        if isinstance(m, ToolMessage):
            tool_called = m.name
            try:
                tool_payload = json.loads(m.content)
            except Exception:
                tool_payload = {"raw": m.content}
        if isinstance(m, AIMessage) and m.content:
            reply = m.content

    return {"reply": reply or "Done.", "tool_called": tool_called, "tool_payload": tool_payload}


def _run_mock(db: Session, message: str) -> dict:
    """Keyword-based routing used when no GROQ_API_KEY is configured, so the demo still works."""
    tools_by_name = {t.name: t for t in build_tools(db)}
    text = message.lower()

    if any(k in text for k in ["edit", "update", "change"]) and "id:" in text:
        # naive extraction of an id: pattern, e.g. "edit id:<uuid> set sentiment positive"
        interaction_id = text.split("id:")[1].split()[0]
        payload = tools_by_name["edit_interaction"].func(interaction_id=interaction_id, instructions=message)
    elif any(k in text for k in [
        "history", "past", "previous", "last time", "before", "earlier", "discussed with"
    ]):
        name = message.split("with")[-1].strip() if "with" in text else message
        name = name.rstrip("?.! ")
        payload = tools_by_name["search_hcp_history"].func(hcp_name=name)
    elif any(k in text for k in [
        "follow up", "follow-up", "followup", "next step", "next action", "what should i do"
    ]):
        payload = tools_by_name["suggest_followup"].func(interaction_summary=message)
    elif any(k in text for k in ["sentiment", "mood", "feeling"]):
        payload = tools_by_name["analyze_sentiment"].func(text=message)
    else:
        # default: treat as a new interaction note to log
        payload = tools_by_name["log_interaction"].func(note=message)
        tool_called = "log_interaction"
        data = json.loads(payload)
        return {
            "reply": f"[MOCK] Logged interaction for {data.get('hcp_name', 'HCP')}. "
                     f"(Set GROQ_API_KEY for real gemma2-9b-it powered responses.)",
            "tool_called": tool_called,
            "tool_payload": data,
        }

    return {
        "reply": f"[MOCK] {payload}",
        "tool_called": None,
        "tool_payload": json.loads(payload) if payload.startswith("{") else {},
    }

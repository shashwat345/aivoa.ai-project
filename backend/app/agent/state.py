"""Shared state contract for the LangGraph HCP interaction agent."""
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    hcp_id: str | None
    interaction_id: str | None

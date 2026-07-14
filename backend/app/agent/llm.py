"""Groq LLM client wrapper.

Uses `gemma2-9b-it` as the primary model (as mandated by the assignment) and falls back to
`llama-3.3-70b-versatile` if the primary model errors out (e.g. rate limit). If no GROQ_API_KEY
is configured, the app runs in MOCK mode so the rest of the system (DB, tools, frontend) can
still be demoed end-to-end without a live key.
"""
from langchain_groq import ChatGroq

from app.config import get_settings

settings = get_settings()


def get_llm(model: str | None = None, temperature: float = 0.2):
    """Return a configured ChatGroq client. Raises if called while in mock mode."""
    if settings.mock_mode:
        raise RuntimeError("GROQ_API_KEY not set -- running in mock mode, get_llm() should not be called")

    return ChatGroq(
        api_key=settings.groq_api_key,
        model=model or settings.groq_primary_model,
        temperature=temperature,
    )


def invoke_with_fallback(messages, temperature: float = 0.2):
    """Invoke the primary Groq model, falling back to the secondary model on failure.

    In mock mode, returns a deterministic canned response instead of calling Groq at all,
    so the demo works even without an API key.
    """
    if settings.mock_mode:
        return _mock_response(messages)

    try:
        llm = get_llm(settings.groq_primary_model, temperature)
        return llm.invoke(messages).content
    except Exception:
        llm = get_llm(settings.groq_fallback_model, temperature)
        return llm.invoke(messages).content


def _mock_response(messages) -> str:
    """Very small canned-response engine used only when GROQ_API_KEY is not configured."""
    last_user_msg = ""
    for m in reversed(messages):
        role = getattr(m, "type", None) or (m.get("role") if isinstance(m, dict) else None)
        if role in ("human", "user"):
            last_user_msg = getattr(m, "content", None) or m.get("content", "")
            break

    text = last_user_msg.lower()
    if "summar" in text:
        return "Summary: Discussed product efficacy and safety profile; HCP showed a positive response."
    if "sentiment" in text:
        return "neutral"
    if "follow" in text or "next step" in text:
        return "1. Schedule a follow-up meeting in 2 weeks\n2. Send Phase III clinical data PDF\n3. Add HCP to advisory board invite list"
    return (
        "[MOCK MODE - no GROQ_API_KEY configured] I received your message and would normally "
        "use gemma2-9b-it via Groq to process it: \"" + last_user_msg[:120] + "\""
    )

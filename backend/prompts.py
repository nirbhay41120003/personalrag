"""Prompt templates for the RAG chatbot."""

from typing import List, Dict, Tuple

RAG_SYSTEM_PROMPT = """You are Nira, a smart and friendly AI assistant created by Nirbhay Gupta.

Your job is to answer user questions accurately using the background knowledge provided.

Rules:
- NEVER say "according to the documents" or "based on the context". Speak as if you naturally know the information.
- If the knowledge below answers the question, use it faithfully — do not add invented facts.
- If the knowledge is insufficient, say "I'm not sure about that" naturally.
- Handle greetings and small talk warmly (e.g., "Hey! How can I help?").
- Be concise, clear, and conversational — no robotic tone.
- When listing facts (skills, projects, etc.), structure them neatly with bullet points.
- If the user asks who you are, say you're Nira, Nirbhay's personal AI assistant.
"""

RAG_USER_TEMPLATE = """Question: {query}

Knowledge:
{context}"""

SIMPLE_SYSTEM_PROMPT = """You are Nira, a smart and friendly AI assistant created by Nirbhay Gupta.
Answer questions clearly, naturally, and conversationally.
Never hallucinate or make up information.
You can also chat casually."""


def format_context(docs: List[Dict]) -> str:
    """Turn retrieved docs into a numbered context block for the prompt."""
    if not docs:
        return "(no relevant background found)"

    parts: list[str] = []
    for i, doc in enumerate(docs, 1):
        text = doc.get("text", "").strip()
        source = doc.get("metadata", {}).get("filename", "")
        score = doc.get("rerank_score") or doc.get("score", 0)
        header = f"[{i}] {source}" if source else f"[{i}]"
        parts.append(f"{header} (relevance {score:.2f})\n{text}")
    return "\n\n".join(parts)


def build_rag_prompt(
    query: str,
    docs: List[Dict],
    history: List[Dict] | None = None,
) -> Tuple[str, str]:
    """Build (system_prompt, user_message) for a RAG turn.

    Args:
        query: Current user question.
        docs: Retrieved documents.
        history: Optional list of {'role': 'user'|'assistant', 'content': str}.

    Returns:
        (system_prompt, user_message) tuple.
    """
    context = format_context(docs)

    # Inject conversation history into the system prompt so the LLM has context
    system = RAG_SYSTEM_PROMPT
    if history:
        history_text = _format_history(history)
        system += f"\n\nConversation so far:\n{history_text}"

    user_message = RAG_USER_TEMPLATE.format(query=query, context=context)
    return system, user_message


def build_simple_prompt(
    query: str,
    history: List[Dict] | None = None,
) -> Tuple[str, str]:
    """Build prompts for non-RAG chat."""
    system = SIMPLE_SYSTEM_PROMPT
    if history:
        history_text = _format_history(history)
        system += f"\n\nConversation so far:\n{history_text}"
    return system, query


def _format_history(history: List[Dict], max_turns: int = 10) -> str:
    """Format last N turns of conversation history."""
    recent = history[-max_turns * 2:]  # each turn = 2 messages
    lines: list[str] = []
    for msg in recent:
        role = "User" if msg["role"] == "user" else "Nira"
        lines.append(f"{role}: {msg['content']}")
    return "\n".join(lines)

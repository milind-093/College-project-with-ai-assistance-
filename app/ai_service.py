from datetime import datetime, timezone, timedelta
import httpx
from sqlalchemy.orm import Session
from app.config import settings
from app.guardrails import inspect_and_sanitize_input, sanitize_output
from app.rag_engine import retrieve_relevant_context

IST = timezone(timedelta(hours=5, minutes=30))


def get_ist_now_str() -> str:
    return datetime.now(IST).strftime("%A, %d %b %Y, %I:%M %p IST")


def _offline_rag_fallback(query: str, retrieved_chunks: list[dict], ist_now: str) -> str:
    sep = chr(10) + "• "
    top_facts = sep.join(c["text"] for c in retrieved_chunks[:2])
    return f"({ist_now})" + chr(10) + chr(10) + "• " + top_facts


async def generate_campus_reply(user_message: str, db: Session, history: list[dict] | None = None) -> dict:
    history = history or []
    ist_now = get_ist_now_str()

    guard = inspect_and_sanitize_input(user_message)
    if not guard.allowed:
        return {"reply": guard.block_reason, "provider": "Guardrail Shield"}

    safe_query = guard.sanitized_text
    retrieved = retrieve_relevant_context(safe_query, db, top_k=4)
    rag_context_block = chr(10).join(f"[{c['source']}] {c['text']}" for c in retrieved)

    system_prompt = f"""You are BG-AI, the warm, parent-friendly virtual assistant for PDEA's Baburaoji Gholap College, Sangvi, Pune (pdeabgcollege.edu.in), affiliated with SPPU.
Current Live Date & Time: {ist_now}

RULES:
1. Do NOT greet with Namaskar/Namaste/Hello—answer directly and clearly.
2. Use the RETRIEVED CAMPUS KNOWLEDGE below for college queries, and give helpful, accurate educational answers for general subject/career questions.
3. Reply in the exact language the user writes in (English, Hindi, Marathi, or Hinglish).
4. Never repeat Aadhaar, PAN, or private phone numbers.

RETRIEVED CAMPUS KNOWLEDGE:
{rag_context_block}
"""

    if settings.GEMINI_API_KEY and not settings.GEMINI_API_KEY.startswith("your_"):
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        contents = []
        for turn in history[-6:]:
            role = "user" if turn.get("role") == "user" else "model"
            contents.append({"role": role, "parts": [{"text": str(turn.get("content", ""))}]})
        contents.append({"role": "user", "parts": [{"text": safe_query}]})

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "systemInstruction": {"parts": [{"text": system_prompt}]},
                        "contents": contents,
                        "generationConfig": {"temperature": 0.35, "maxOutputTokens": 650},
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    raw_text = (
                        data.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text", "")
                        .strip()
                    )
                    if raw_text:
                        return {"reply": sanitize_output(raw_text), "provider": "Gemini Live"}
        except Exception:
            pass

    if settings.GROQ_API_KEY and not settings.GROQ_API_KEY.startswith("your_"):
        messages = [{"role": "system", "content": system_prompt}]
        for turn in history[-6:]:
            role = "user" if turn.get("role") == "user" else "assistant"
            messages.append({"role": role, "content": str(turn.get("content", ""))})
        messages.append({"role": "user", "content": safe_query})

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}", "Content-Type": "application/json"},
                    json={"model": settings.GROQ_MODEL, "messages": messages, "temperature": 0.35, "max_tokens": 650},
                )
                if resp.status_code == 200:
                    raw_text = resp.json()["choices"][0]["message"]["content"].strip()
                    if raw_text:
                        return {"reply": sanitize_output(raw_text), "provider": "Groq Live"}
        except Exception:
            pass

    return {"reply": sanitize_output(_offline_rag_fallback(safe_query, retrieved, ist_now)), "provider": "Campus Helpdesk"}

from datetime import datetime, timezone, timedelta
import httpx
from sqlalchemy.orm import Session
from app.config import settings
from app.guardrails import inspect_and_sanitize_input, sanitize_output
from app.rag_engine import retrieve_relevant_context

IST = timezone(timedelta(hours=5, minutes=30))
INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GENERATE_CONTENT_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def get_ist_now_str() -> str:
    return datetime.now(IST).strftime("%A, %d %b %Y, %I:%M %p IST")


def _format_exception(exc: Exception) -> str:
    exc_name = type(exc).__name__
    exc_detail = str(exc).strip() or repr(exc)
    return f"{exc_name}: {exc_detail[:140]}"


def _extract_interaction_text(data: dict) -> str:
    if not isinstance(data, dict):
        return ""

    if isinstance(data.get("output_text"), str) and data["output_text"].strip():
        return data["output_text"].strip()

    outputs = data.get("outputs")
    if isinstance(outputs, list):
        parts = []
        for item in outputs:
            if isinstance(item, dict):
                if isinstance(item.get("text"), str) and item["text"].strip():
                    parts.append(item["text"].strip())
                elif isinstance(item.get("content"), list):
                    for c in item["content"]:
                        if isinstance(c, dict) and isinstance(c.get("text"), str) and c["text"].strip():
                            parts.append(c["text"].strip())
        if parts:
            return chr(10).join(parts).strip()

    output_obj = data.get("output")
    if isinstance(output_obj, dict):
        if isinstance(output_obj.get("text"), str) and output_obj["text"].strip():
            return output_obj["text"].strip()
        if isinstance(output_obj.get("content"), list):
            parts = [
                c["text"].strip()
                for c in output_obj["content"]
                if isinstance(c, dict) and isinstance(c.get("text"), str) and c["text"].strip()
            ]
            if parts:
                return chr(10).join(parts).strip()

    candidates = data.get("candidates")
    if isinstance(candidates, list) and candidates:
        cand0 = candidates[0]
        if isinstance(cand0, dict):
            content_obj = cand0.get("content", {})
            if isinstance(content_obj, dict) and isinstance(content_obj.get("parts"), list):
                parts = [
                    p["text"].strip()
                    for p in content_obj["parts"]
                    if isinstance(p, dict) and isinstance(p.get("text"), str) and p["text"].strip()
                ]
                if parts:
                    return chr(10).join(parts).strip()

    return ""


def _offline_rag_fallback(query: str, retrieved_chunks: list[dict], ist_now: str, diag_note: str = "") -> str:
    sep = chr(10) + "• "
    top_facts = sep.join(c["text"] for c in retrieved_chunks[:2])
    note_line = f"{chr(10)}{chr(10)}[AI Status: {diag_note}]" if diag_note else ""
    return f"({ist_now}){chr(10)}{chr(10)}• {top_facts}{note_line}"


async def generate_campus_reply(user_message: str, db: Session, history: list[dict] | None = None) -> dict:
    history = history or []
    ist_now = get_ist_now_str()

    guard = inspect_and_sanitize_input(user_message)
    if not guard.allowed:
        return {"reply": guard.block_reason, "provider": "Guardrail Shield"}

    safe_query = guard.sanitized_text
    retrieved = retrieve_relevant_context(safe_query, db, top_k=4)
    rag_context_block = chr(10).join(f"[{c['source']}] {c['text']}" for c in retrieved)

    system_instruction = (
        f"You are BG-AI, the helpful virtual assistant for PDEA's Baburaoji Gholap College, Sangvi, Pune "
        f"(pdeabgcollege.edu.in), affiliated with SPPU. Current Live Date & Time: {ist_now}. "
        f"Reply directly and clearly in the user's language (English, Hindi, Marathi, or Hinglish). "
        f"Prioritize campus knowledge for college queries and give clear educational answers for other queries. "
        f"Never expose Aadhaar, PAN, or private phone numbers.\n\nRETRIEVED CAMPUS KNOWLEDGE:\n{rag_context_block}"
    )

    recent_turns = []
    for turn in history[-6:]:
        role = "User" if turn.get("role") == "user" else "Assistant"
        recent_turns.append(f"{role}: {str(turn.get('content', ''))}")
    recent_turns.append(f"User: {safe_query}")
    combined_input = chr(10).join(recent_turns)

    last_error = ""
    timeout_cfg = httpx.Timeout(30.0, connect=10.0)

    if settings.GEMINI_API_KEY and not settings.GEMINI_API_KEY.startswith("your_"):
        candidate_models = []
        for m in [settings.GEMINI_MODEL, "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"]:
            if m and m not in candidate_models:
                candidate_models.append(m)

        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": settings.GEMINI_API_KEY,
        }

        async with httpx.AsyncClient(timeout=timeout_cfg) as client:
            for model_name in candidate_models:
                try:
                    resp = await client.post(
                        INTERACTIONS_URL,
                        headers=headers,
                        json={
                            "model": model_name,
                            "system_instruction": system_instruction,
                            "input": combined_input,
                        },
                    )
                    if resp.status_code == 200:
                        try:
                            payload_json = resp.json()
                        except Exception:
                            payload_json = {}
                        reply_text = _extract_interaction_text(payload_json)
                        if reply_text:
                            return {"reply": sanitize_output(reply_text), "provider": f"Gemini Interactions ({model_name})"}

                        # Fallback to :generateContent with same model & header
                        gc_resp = await client.post(
                            f"{GENERATE_CONTENT_BASE}/{model_name}:generateContent",
                            headers=headers,
                            json={
                                "systemInstruction": {"parts": [{"text": system_instruction}]},
                                "contents": [{"role": "user", "parts": [{"text": combined_input}]}],
                                "generationConfig": {"temperature": 0.4, "maxOutputTokens": 800},
                            },
                        )
                        if gc_resp.status_code == 200:
                            gc_text = _extract_interaction_text(gc_resp.json())
                            if gc_text:
                                return {"reply": sanitize_output(gc_text), "provider": f"Gemini ({model_name})"}

                        keys_info = list(payload_json.keys()) if isinstance(payload_json, dict) else type(payload_json).__name__
                        last_error = f"200 ({model_name}) empty text; keys={keys_info}"
                    else:
                        try:
                            err_msg = resp.json().get("error", {}).get("message", resp.text[:140])
                        except Exception:
                            err_msg = resp.text[:140]
                        last_error = f"Interactions {resp.status_code} ({model_name}): {err_msg}"
                except Exception as exc:
                    last_error = f"Interactions error ({model_name}): {_format_exception(exc)}"
    else:
        last_error = "GEMINI_API_KEY missing in environment"

    if settings.GROQ_API_KEY and not settings.GROQ_API_KEY.startswith("your_"):
        messages = [{"role": "system", "content": system_instruction}]
        for turn in history[-6:]:
            role = "user" if turn.get("role") == "user" else "assistant"
            messages.append({"role": role, "content": str(turn.get("content", ""))})
        messages.append({"role": "user", "content": safe_query})

        try:
            async with httpx.AsyncClient(timeout=timeout_cfg) as client:
                resp = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}", "Content-Type": "application/json"},
                    json={"model": settings.GROQ_MODEL, "messages": messages, "temperature": 0.4, "max_tokens": 800},
                )
                if resp.status_code == 200:
                    raw_text = resp.json()["choices"][0]["message"]["content"].strip()
                    if raw_text:
                        return {"reply": sanitize_output(raw_text), "provider": f"Groq ({settings.GROQ_MODEL})"}
                else:
                    last_error += f" | Groq {resp.status_code}"
        except Exception as exc:
            last_error += f" | Groq {_format_exception(exc)}"

    return {
        "reply": sanitize_output(_offline_rag_fallback(safe_query, retrieved, ist_now, last_error)),
        "provider": "Campus Helpdesk (Offline Fallback)",
    }

from provenance_guard.config import MODEL_NAME
from provenance_guard.signals.fallback_signal import run_local_signal_fallback
from provenance_guard.validation import clamp, parse_json_object

try:
    from groq import Groq
except ImportError:  # pragma: no cover - requirements.txt installs this.
    Groq = None


def run_llm_signal(text, groq_api_key=""):
    if groq_api_key and Groq is not None:
        try:
            return run_groq_signal(text, groq_api_key)
        except Exception as exc:
            fallback = run_local_signal_fallback(text)
            fallback["details"]["groq_error"] = str(exc)
            fallback["details"]["source"] = "local_fallback_after_groq_error"
            return fallback

    return run_local_signal_fallback(text)


def run_groq_signal(text, groq_api_key):
    client = Groq(api_key=groq_api_key)
    prompt = (
        "You are the first detection signal for a creative writing provenance "
        "system. Decide whether the text appears AI-generated. Return only JSON "
        "with: llm_score, a number from 0 to 1 where 1 means likely AI-generated; "
        "confidence, a number from 0 to 1; rationale, a short string; evidence, "
        "an array of short strings. Avoid overconfident claims because false "
        "positives against human creators are harmful."
    )
    completion = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": text},
        ],
        temperature=0,
        max_tokens=300,
    )
    raw_content = completion.choices[0].message.content or "{}"
    parsed = parse_json_object(raw_content)
    llm_score = clamp(parsed.get("llm_score", 0.5))
    confidence = clamp(parsed.get("confidence", max(llm_score, 1 - llm_score)))

    return {
        "ai_probability": round(llm_score, 4),
        "llm_score": round(llm_score, 4),
        "confidence": round(confidence, 4),
        "details": {
            "source": "groq",
            "model": MODEL_NAME,
            "rationale": parsed.get("rationale", "No rationale returned."),
            "evidence": parsed.get("evidence", []),
        },
    }

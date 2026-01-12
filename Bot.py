#!/usr/bin/env python3
"""
Simple Health Chatbot using a Gemini API key from .env.
- Does NOT provide prescriptions or medication recommendations.
- If user requests prescriptions, politely refuses and offers non-medical tips (breathing, yoga, relaxation).
- Uses the Google Generative API endpoint with an API key when available.

Usage: set GEMINI_API_KEY in a .env file then run `python Bot.py`
"""
import os
import re
import requests

try:
    from dotenv import load_dotenv
except Exception:
    def load_dotenv():
        print("Warning: python-dotenv not installed; .env will not be loaded. Set GEMINI_API_KEY in environment if needed.")
        return

load_dotenv()
#!/usr/bin/env python3
"""
HealthBot — Gemini-backed health assistant.

Behavior:
- Reads `GEMINI_API_KEY` and optional `GEMINI_MODEL` from a local `.env` (simple parser).
- Refuses to provide prescriptions or medicine recommendations locally.
- For other health questions, calls the Generative Language API and prints Gemini's response.

Usage: ensure `.env` contains `GEMINI_API_KEY` and optional `GEMINI_MODEL`, then run `python Bot.py`.
"""
import os
import json
import re
import requests
from typing import Optional


def load_env_manual(path: str) -> dict:
    env = {}
    if not os.path.exists(path):
        return env
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


ROOT = os.path.dirname(__file__)
env = load_env_manual(os.path.join(ROOT, ".env"))

API_KEY: Optional[str] = os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY")
raw_model: str = os.environ.get("GEMINI_MODEL") or env.get("GEMINI_MODEL") or "gemini-2.5-flash"


def _normalize_model_name(m: str) -> str:
    if not m:
        return "gemini-2.5-flash"
    return m.split("/")[-1].strip()


MODEL: str = _normalize_model_name(raw_model)
BASE_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"

MED_KEYWORDS = re.compile(r"\b(medication|medicine|prescribe|prescription|dose|pill|tablet|antibiotic|painkiller|opioid|ibuprofen|paracetamol|acetaminophen)\b", re.I)


def is_requesting_medication(text: str) -> bool:
    return bool(MED_KEYWORDS.search(text or ""))


def polite_refusal_and_tips() -> str:
    return (
        "I'm not able to provide prescriptions or recommend specific medications. "
        "Please consult a licensed healthcare professional for prescriptions.\n\n"
        "Non-medical measures that may help:\n"
        "- Breathing: Box breathing — inhale 4s, hold 4s, exhale 4s, hold 4s; repeat 4–6 times.\n"
        "- Diaphragmatic breathing: breathe slowly into your belly for 5–10 minutes.\n"
        "- Progressive muscle relaxation and gentle yoga (Child's Pose, Cat–Cow).\n"
        "- Hydration, rest, reduced screen time, and good sleep hygiene.\n\n"
        "If symptoms are severe, sudden, or worsening, seek medical care promptly."
    )


def build_payload(question: str) -> dict:
    system = (
        "You are a compassionate, safety-aware health-support assistant. "
        "Do NOT provide prescriptions, medication names, or dosages. If the user asks for medication, "
        "politely refuse and encourage seeing a licensed healthcare professional. "
        "When asked about possible causes, list plausible, non-diagnostic reasons and suggest safe self-care measures."
    )
    text = system + "\n\nQuestion: " + question
    return {
        "contents": [
            {"role": "user", "parts": [{"text": text}]}
        ]
    }


def extract_text_from_response(r: dict) -> str:
    # Try common shapes returned by the Generative Language API
    try:
        candidates = r.get("candidates")
        if candidates and isinstance(candidates, list):
            first = candidates[0]
            # nested content -> parts -> text
            content = first.get("content") or first
            parts = content.get("parts") if isinstance(content, dict) else None
            if parts and isinstance(parts, list) and parts[0].get("text"):
                return parts[0]["text"]
            # older shape
            if first.get("output"):
                return first.get("output")
        # fallback: top-level output/response
        if r.get("output"):
            return r.get("output")
        if r.get("response"):
            return r.get("response")
    except Exception:
        pass
    return json.dumps(r)


def list_models() -> str:
    """Call the ListModels endpoint (try v1 then v1beta) and return a readable summary."""
    if not API_KEY:
        return "(no API key available)"

    summaries = []
    for version in ("v1", "v1beta"):
        url = f"https://generativelanguage.googleapis.com/{version}/models?key={API_KEY}"
        try:
            r = requests.get(url, timeout=15)
        except Exception as e:
            summaries.append(f"{version}: connection error: {e}")
            continue
        if r.status_code != 200:
            try:
                msg = r.json().get("error", {}).get("message", r.text)
            except Exception:
                msg = r.text
            summaries.append(f"{version}: HTTP {r.status_code}: {msg}")
            continue
        try:
            data = r.json()
        except Exception:
            summaries.append(f"{version}: invalid JSON response")
            continue

        models = data.get("models") or data.get("model") or []
        if not models:
            # Some responses may contain top-level entries
            if isinstance(data, dict):
                # try to pretty-print keys
                summaries.append(f"{version}: unexpected response keys: {', '.join(data.keys())}")
            else:
                summaries.append(f"{version}: no models found")
            continue

        lines = [f"{version}: found {len(models)} models"]
        for m in models:
            name = m.get("name") or m.get("model") or str(m)
            # look for supported methods if present
            methods = m.get("supportedGenerationMethods") or m.get("supportedMethods") or m.get("capabilities") or None
            if isinstance(methods, list):
                methods = ",".join(methods)
            lines.append(f" - {name} (methods: {methods})")
        summaries.append("\n".join(lines))

    return "\n\n".join(summaries)


def fetch_models_structured() -> list:
    """Return list of model dicts from the API (tries v1 then v1beta)."""
    if not API_KEY:
        return []
    for version in ("v1", "v1beta"):
        url = f"https://generativelanguage.googleapis.com/{version}/models?key={API_KEY}"
        try:
            r = requests.get(url, timeout=15)
            if r.status_code != 200:
                continue
            data = r.json()
            models = data.get("models") or []
            if models:
                return models
        except Exception:
            continue
    return []


def call_gemini(question: str) -> str:
    if not API_KEY:
        return "Error: GEMINI_API_KEY not found in environment or .env"

    payload = build_payload(question)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"
    try:
        resp = requests.post(url, headers={"Content-Type": "application/json"}, json=payload, timeout=30)
    except requests.RequestException as e:
        return f"Connection error: {e}"

    if resp.status_code != 200:
        # Extract provider message if present
        try:
            err = resp.json().get("error", {}).get("message")
        except Exception:
            err = resp.text
        if resp.status_code == 404:
            # Try to list available models to give the user actionable info
            models_info = list_models()
            # Try to pick a supported model automatically and retry once
            candidates = fetch_models_structured()
            preferred = None
            for m in candidates:
                name = m.get("name") or m.get("model") or ""
                # normalize and check supported methods
                methods = m.get("supportedGenerationMethods") or m.get("supportedMethods") or m.get("capabilities") or []
                if isinstance(methods, list):
                    has_generate = any("generate" in str(x).lower() for x in methods)
                else:
                    has_generate = "generate" in str(methods).lower()
                if has_generate and "gemini" in name:
                    preferred = name
                    break

            if preferred:
                # normalize preferred to short form
                preferred_short = _normalize_model_name(preferred)
                # Retry with preferred model
                try:
                    payload2 = payload
                    url2 = f"https://generativelanguage.googleapis.com/v1beta/models/{preferred_short}:generateContent?key={API_KEY}"
                    r2 = requests.post(url2, headers={"Content-Type": "application/json"}, json=payload2, timeout=30)
                    if r2.status_code == 200:
                        try:
                            return extract_text_from_response(r2.json())
                        except Exception:
                            return r2.text
                except Exception:
                    pass

            return (
                f"Model not found (404) for '{MODEL}'. Provider message: {err}\n\n"
                "Available models (from API):\n" + models_info
            )
        if resp.status_code == 429:
            return "Quota exceeded or rate limited (429). Check billing/usage."
        return f"API error ({resp.status_code}): {err}"

    try:
        data = resp.json()
    except Exception:
        return f"Invalid JSON response: {resp.text}"

    return extract_text_from_response(data)


def main() -> None:
    print("HealthBot (Gemini) — ask about health topics. Type 'quit' to exit.")
    if not API_KEY:
        print("Warning: GEMINI_API_KEY missing. Set it in environment or .env.")
    while True:
        try:
            q = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if not q:
            continue
        if q.lower() in ("quit", "exit"):
            print("Goodbye.")
            break

        # Enforce local safety: never provide medicines/prescriptions
        if is_requesting_medication(q):
            print("\nAssistant:", polite_refusal_and_tips())
            continue

        reply = call_gemini(q)

        # If the model's response itself contains medication instructions, refuse
        if MED_KEYWORDS.search(reply or ""):
            print("\nAssistant:", polite_refusal_and_tips())
            continue

        print("\nAssistant:", reply)


if __name__ == "__main__":
    main()


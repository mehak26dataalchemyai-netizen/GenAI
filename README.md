# HealthBot

Simple command-line health-support chatbot that uses a Gemini API key for generation.

Key behavior:
- Does NOT provide medication names, dosages, or prescriptions.
- If a user asks for prescriptions, the bot politely refuses and suggests seeing a doctor, while offering non-medical self-care tips (breathing, yoga, relaxation).

Setup

1. Create a `.env` file in the project root with your Gemini API key:

```
GEMINI_API_KEY=YOUR_KEY_HERE
```

2. (Optional) set `GEMINI_MODEL` in `.env` to override the model name (defaults to `gemini-1.0`).

3. Install dependencies:

```bash
pip install -r requirements.txt
```

Run

```bash
python Bot.py
```

Notes

- This tool is not a replacement for professional medical advice. If symptoms are severe or persistent, consult a healthcare professional.
- The bot enforces a local check to refuse sending prescription requests to the model.

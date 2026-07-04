"""Lista os modelos Gemini disponiveis para a sua GEMINI_API_KEY."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from google import genai  # noqa: E402

from verificador import config as cfgmod  # noqa: E402

client = genai.Client(api_key=cfgmod.carregar_api_key())
print("Modelos que suportam generateContent:")
for m in client.models.list():
    if "generateContent" in (getattr(m, "supported_actions", None) or []):
        print("  ", m.name)

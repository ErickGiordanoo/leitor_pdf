"""Conta tokens de (imagem de pagina + prompt) - count_tokens e' gratuito."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from google import genai
from google.genai import types
from verificador import config as cfgmod

cfg = cfgmod.carregar_config()
client = genai.Client(api_key=cfgmod.carregar_api_key())
prompt = cfgmod.caminho(cfg, cfg.paths.prompt).read_text(encoding="utf-8")

img = sorted(cfgmod.caminho(cfg, cfg.paths.paginas).glob("*.png"))[0]
data = img.read_bytes()
r = client.models.count_tokens(
    model=cfg.ia.modelo,
    contents=[types.Part.from_bytes(data=data, mime_type="image/png"), prompt],
)
print(f"imagem: {img.name} ({len(data)//1024} KB)")
print(f"tokens de entrada (imagem+prompt): {r.total_tokens}")

"""
Carregamento de configuracao (config.yaml) e credenciais (.env).

Centraliza tudo o que e' parametrizavel para nao haver hardcode espalhado
pelo codigo. O caminho-base do projeto e' resolvido a partir deste arquivo,
entao os scripts funcionam de qualquer diretorio.
"""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import yaml
from dotenv import load_dotenv

# Raiz do projeto = pasta que contem 'verificador/'
RAIZ = Path(__file__).resolve().parent.parent
CONFIG_PADRAO = RAIZ / "config" / "config.yaml"


def _para_namespace(obj):
    """Converte dict aninhado em SimpleNamespace para acesso via ponto."""
    if isinstance(obj, dict):
        return SimpleNamespace(**{k: _para_namespace(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return [_para_namespace(v) for v in obj]
    return obj


def carregar_config(caminho: Path | None = None) -> SimpleNamespace:
    caminho = Path(caminho) if caminho else CONFIG_PADRAO
    with caminho.open(encoding="utf-8") as f:
        dados = yaml.safe_load(f)
    cfg = _para_namespace(dados)
    cfg.raiz = RAIZ  # disponibiliza a raiz para resolver paths relativos
    return cfg


def caminho(cfg: SimpleNamespace, relativo: str) -> Path:
    """Resolve um path do config (relativo a' raiz do projeto) em Path absoluto."""
    return (cfg.raiz / relativo).resolve()


def carregar_api_key() -> str:
    load_dotenv(RAIZ / ".env")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY nao encontrada. Crie um .env na raiz com:\n"
            "    GEMINI_API_KEY=sua_chave_aqui"
        )
    return api_key

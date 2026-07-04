"""
Cliente do Gemini: envia a imagem da pagina + prompt e devolve JSON.

Isola toda a conversa com a API: montagem da chamada, retry com backoff
para erros transitorios (429 quota / 503 sobrecarga) e parsing tolerante
do JSON de resposta.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from google import genai
from google.genai import types

CODIGOS_RETRYABLE = ("429", "500", "502", "503", "504",
                     "RESOURCE_EXHAUSTED", "UNAVAILABLE", "INTERNAL")

# Trechos que indicam que o modelo NAO aceita imagem (ex.: antigravity).
SINAIS_SEM_IMAGEM = ("image input modality", "input modality", "does not support image",
                     "modality is not enabled", "modality not supported")


class ModeloNaoAceitaImagem(Exception):
    """O modelo escolhido nao aceita entrada de imagem — inutil para visao."""


def _eh_retryable(msg: str) -> bool:
    return any(cod in msg for cod in CODIGOS_RETRYABLE)


def _erro_de_modalidade(msg: str) -> bool:
    m = msg.lower()
    return any(s in m for s in SINAIS_SEM_IMAGEM)


def extrair_json(texto: str | None):
    """Extrai o objeto JSON da resposta (ignora cercas markdown e texto ao redor)."""
    if not texto:
        return None
    ini, fim = texto.find("{"), texto.rfind("}")
    if ini != -1 and fim > ini:
        try:
            return json.loads(texto[ini:fim + 1])
        except json.JSONDecodeError:
            return None
    return None


class GeminiAnalyzer:
    """Encapsula o modelo, o prompt e a politica de retry."""

    def __init__(self, api_key: str, modelo: str, prompt: str,
                 temperatura: float = 0.0, max_tentativas: int = 5,
                 backoff_base_seg: int = 8, cache=None, rate_limiter=None,
                 log=print):
        self.client = genai.Client(api_key=api_key)
        self.modelo = modelo
        self.prompt = prompt
        self.temperatura = temperatura
        self.max_tentativas = max_tentativas
        self.backoff_base_seg = backoff_base_seg
        self.cache = cache
        self.rate_limiter = rate_limiter
        self.log = log

    def analisar_imagem(self, img_path: Path):
        """
        Envia a imagem ao Gemini. Retorna (obj_dict, texto_bruto).
        obj_dict e' None se a resposta nao for JSON valido ou se a chamada
        falhar apos todas as tentativas. Consulta/grava o cache quando disponivel;
        respeita o rate limiter (espacamento entre disparos) a cada chamada real.

        Thread-safe: pode ser chamado em paralelo por varias paginas.
        """
        img_bytes = Path(img_path).read_bytes()

        if self.cache is not None:
            hit = self.cache.obter(img_bytes, self.prompt, self.modelo, self.temperatura)
            if hit is not None:
                return hit

        ultimo_erro = ""
        for tentativa in range(1, self.max_tentativas + 1):
            try:
                if self.rate_limiter is not None:
                    self.rate_limiter.aguardar()
                resp = self.client.models.generate_content(
                    model=self.modelo,
                    contents=[
                        types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                        self.prompt,
                    ],
                    config=types.GenerateContentConfig(temperature=self.temperatura),
                )
                texto = getattr(resp, "text", None)
                obj = extrair_json(texto)
                if obj is None:
                    return None, texto or "(resposta vazia)"
                if self.cache is not None:
                    self.cache.salvar(img_bytes, self.prompt, self.modelo,
                                      self.temperatura, obj, texto)
                return obj, texto
            except Exception as e:  # noqa: BLE001
                ultimo_erro = str(e)
                if _erro_de_modalidade(ultimo_erro):
                    # inutil tentar de novo ou nas outras paginas: aborta ja
                    raise ModeloNaoAceitaImagem(
                        f"O modelo '{self.modelo}' nao aceita imagem "
                        f"(erro: {ultimo_erro[:120]}...). Use um modelo de visao "
                        f"(ex.: gemini-2.5-flash). Veja: python scripts/listar_modelos.py"
                    ) from e
                if _eh_retryable(ultimo_erro) and tentativa < self.max_tentativas:
                    espera = self.backoff_base_seg * tentativa
                    self.log(f"          (tentativa {tentativa} falhou: transitorio; "
                             f"aguardando {espera}s)")
                    time.sleep(espera)
                    continue
                return None, f"[ERRO chamada Gemini] {ultimo_erro}"
        return None, f"[ERRO chamada Gemini] {ultimo_erro}"

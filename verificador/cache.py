"""
Cache em disco do resultado da analise por pagina.

A chave e' o hash de (modelo + prompt + temperatura + bytes da imagem). Assim,
durante a iteracao do prompt, so as paginas realmente afetadas (prompt mudou,
ou a imagem mudou por DPI diferente) sao reenviadas ao Gemini; as demais saem
do cache instantaneamente. So resultados validos (JSON parseado) sao gravados —
erros transitorios nunca ficam em cache.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


class CacheDisco:
    def __init__(self, pasta: Path, ativo: bool = True):
        self.pasta = Path(pasta)
        self.ativo = ativo
        if ativo:
            self.pasta.mkdir(parents=True, exist_ok=True)

    def _chave(self, img_bytes: bytes, prompt: str, modelo: str,
               temperatura: float) -> str:
        h = hashlib.sha256()
        h.update(modelo.encode("utf-8"))
        h.update(b"\0")
        h.update(f"{temperatura}".encode("utf-8"))
        h.update(b"\0")
        h.update(prompt.encode("utf-8"))
        h.update(b"\0")
        h.update(img_bytes)
        return h.hexdigest()

    def obter(self, img_bytes: bytes, prompt: str, modelo: str,
              temperatura: float):
        """Retorna (obj, bruto) se houver hit; senao, None."""
        if not self.ativo:
            return None
        f = self.pasta / f"{self._chave(img_bytes, prompt, modelo, temperatura)}.json"
        if f.exists():
            try:
                dados = json.loads(f.read_text(encoding="utf-8"))
                return dados.get("obj"), dados.get("bruto")
            except (json.JSONDecodeError, ValueError, OSError):
                return None
        return None

    def salvar(self, img_bytes: bytes, prompt: str, modelo: str,
               temperatura: float, obj, bruto) -> None:
        if not self.ativo:
            return
        f = self.pasta / f"{self._chave(img_bytes, prompt, modelo, temperatura)}.json"
        try:
            f.write_text(json.dumps({"obj": obj, "bruto": bruto}, ensure_ascii=False),
                         encoding="utf-8")
        except OSError:
            pass  # cache e' otimizacao; falha ao gravar nao pode quebrar o pipeline

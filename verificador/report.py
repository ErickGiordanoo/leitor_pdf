"""
Relatorio para o analista: grava um registro por pagina em JSON e CSV.

O Gemini da' o sinal; o relatorio guarda esse sinal apontando para a imagem
da pagina. As colunas 'validacao_analista' e 'correcao_analista' ficam
vazias para o analista preencher ao conferir cada pagina.
"""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

CAMPOS = [
    "arquivo", "pagina", "total_paginas", "imagem",
    "status_pagina", "status_documento",
    "assinatura_presente", "tipo_marcacao", "confianca",
    "localizacao", "o_que_vejo", "observacao_gemini",
    "modelo", "dpi", "data_processamento",
    "validacao_analista", "correcao_analista", "erro",
]


def novo_registro(arquivo: str, pagina: int, total: int, imagem: str,
                  modelo: str, dpi: int) -> dict:
    return {
        "arquivo": arquivo,
        "pagina": pagina,
        "total_paginas": total,
        "imagem": str(imagem).replace("\\", "/"),
        "status_pagina": None,
        "status_documento": None,
        "assinatura_presente": None,
        "tipo_marcacao": None,
        "confianca": None,
        "localizacao": None,
        "o_que_vejo": None,
        "observacao_gemini": None,
        "modelo": modelo,
        "dpi": dpi,
        "data_processamento": datetime.now().isoformat(timespec="seconds"),
        "validacao_analista": "",   # analista: OK / CORRIGIR
        "correcao_analista": "",    # analista: o certo, se errado
        "erro": "",
    }


def _chave(linha: dict):
    return (linha.get("arquivo"), int(linha.get("pagina")))


def salvar(linhas: list[dict], json_path: Path, csv_path: Path, acumular: bool = True):
    """
    Grava o relatorio. Com acumular=True (padrao), junta com o que ja existe
    em json_path: paginas ja presentes (mesmo arquivo+pagina) sao ATUALIZADAS
    com o resultado novo; as demais sao preservadas. Isso permite testar um
    PDF por vez (ex.: por causa de quota) sem perder os resultados anteriores.
    """
    json_path.parent.mkdir(parents=True, exist_ok=True)

    registros: dict = {}
    if acumular and json_path.exists():
        try:
            for antigo in json.loads(json_path.read_text(encoding="utf-8")):
                registros[_chave(antigo)] = antigo
        except (json.JSONDecodeError, ValueError, TypeError):
            pass  # arquivo corrompido/vazio: comeca do zero

    for nova in linhas:
        registros[_chave(nova)] = nova

    ordenado = sorted(registros.values(), key=_chave)

    json_path.write_text(json.dumps(ordenado, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=";")
        writer.writeheader()
        writer.writerows(ordenado)
    return ordenado

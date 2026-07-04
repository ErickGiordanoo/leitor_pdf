"""
Regras de decisao: status por pagina e status por documento.

Reflete o requisito do cliente: TODAS as paginas precisam de marca valida
para o documento ser ASSINADO. Falso positivo (dizer assinado sem estar) e'
o pior erro, entao a regra e' conservadora.
"""

from __future__ import annotations

MARCACOES_DUVIDOSAS = ("texto_impresso", "carimbo", "incerto")


def status_pagina(obj: dict, limite_confianca: float) -> str:
    if obj.get("tipo_marcacao") == "rogado_digital":
        return "REVISAO_HUMANA"  # sempre, independente da confianca
    if obj.get("tipo_marcacao") in MARCACOES_DUVIDOSAS:
        return "REVISAO_HUMANA"
    conf = obj.get("confianca") or 0.0
    if conf < limite_confianca:
        return "REVISAO_HUMANA"
    return "ASSINADO" if obj.get("assinatura_presente") else "NAO_ASSINADO"


def status_documento(status_por_pagina, exige_todas: bool = True) -> str:
    if any(s == "ERRO_ANALISE" for s in status_por_pagina):
        return "ERRO_PROCESSAMENTO"
    if any(s == "REVISAO_HUMANA" for s in status_por_pagina):
        return "REVISAO_HUMANA"
    if not exige_todas:
        # modo alternativo: basta uma pagina assinada (nao e' o requisito atual)
        return "ASSINADO" if any(s == "ASSINADO" for s in status_por_pagina) else "NAO_ASSINADO"
    if any(s == "NAO_ASSINADO" for s in status_por_pagina):
        return "NAO_ASSINADO"
    return "ASSINADO"

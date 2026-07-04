"""
Avaliacao de acuracia: compara o resultado do Gemini com um gabarito humano.

Como funciona:
  1. Rode o pipeline (scripts/fase0.py) para gerar output/resultados.csv.
  2. Preencha data/gabarito/gabarito.csv com o "verdadeiro" por pagina
     (colunas: arquivo;pagina;gabarito_assinatura_presente  ->  true/false).
  3. Rode: python eval/avaliar.py
     Ele cruza os dois e reporta acerto, falsos positivos e falsos negativos.

Falso positivo (Gemini diz assinado, mas nao esta') e' o erro critico
deste projeto - por isso e' contado em separado.
"""

import csv
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "output" / "resultados.csv"
GABARITO = RAIZ / "data" / "gabarito" / "gabarito.csv"


def ler_csv(caminho: Path) -> list[dict]:
    with caminho.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def para_bool(v: str):
    if v is None:
        return None
    v = str(v).strip().lower()
    if v in ("true", "1", "sim", "s", "assinado"):
        return True
    if v in ("false", "0", "nao", "n", "vazio", "nao_assinado"):
        return False
    return None


def main():
    if not RESULTADOS.exists():
        print(f"ERRO: {RESULTADOS} nao existe. Rode antes: python scripts/fase0.py")
        sys.exit(1)
    if not GABARITO.exists():
        print(f"ERRO: {GABARITO} nao existe. Preencha o gabarito primeiro.")
        sys.exit(1)

    resultados = ler_csv(RESULTADOS)
    gab = {(g["arquivo"], str(g["pagina"])): para_bool(g.get("gabarito_assinatura_presente"))
           for g in ler_csv(GABARITO)}

    total = acertos = fp = fn = sem_gabarito = 0
    erros = []
    for r in resultados:
        chave = (r["arquivo"], str(r["pagina"]))
        verdade = gab.get(chave)
        if verdade is None:
            sem_gabarito += 1
            continue
        predito = para_bool(r.get("assinatura_presente"))
        total += 1
        if predito == verdade:
            acertos += 1
        elif predito and not verdade:
            fp += 1
            erros.append(("FALSO POSITIVO", chave, r.get("observacao_gemini", "")))
        elif not predito and verdade:
            fn += 1
            erros.append(("falso negativo", chave, r.get("observacao_gemini", "")))

    print("=" * 70)
    print("AVALIACAO DE ACURACIA (por pagina)")
    print("-" * 70)
    print(f"  paginas avaliadas : {total}")
    if total:
        print(f"  acertos           : {acertos}  ({acertos / total:.0%})")
    print(f"  FALSOS POSITIVOS  : {fp}   <-- erro CRITICO (diz assinado sem estar)")
    print(f"  falsos negativos  : {fn}")
    if sem_gabarito:
        print(f"  sem gabarito      : {sem_gabarito} (preencha no gabarito.csv)")
    if erros:
        print("-" * 70)
        print("Divergencias:")
        for tipo, (arq, pag), obs in erros:
            print(f"  [{tipo}] {arq} pag {pag}: {obs[:80]}")


if __name__ == "__main__":
    main()

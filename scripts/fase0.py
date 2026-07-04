"""
Entrypoint da Fase 0 (teste de viabilidade por PAGINA INTEIRA).

Renderiza os PDFs, manda cada pagina ao Gemini e grava o relatorio
(output/resultados.json e .csv) para o analista validar.

Uso:
    python scripts/fase0.py                 # processa data/input inteiro
    python scripts/fase0.py data/input/arquivo.pdf
    python scripts/fase0.py --modelo gemini-2.5-flash --dpi 200
"""

import argparse
import sys
from pathlib import Path

# permite rodar "python scripts/fase0.py" a partir da raiz do projeto
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from verificador import config as cfgmod  # noqa: E402
from verificador import pipeline  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Fase 0 - verificacao de assinatura por pagina inteira.")
    parser.add_argument("alvo", nargs="?", default=None,
                        help="PDF ou pasta (padrao: data/input do config).")
    parser.add_argument("--modelo", default=None, help="Sobrescreve o modelo do config.")
    parser.add_argument("--dpi", type=int, default=None, help="Sobrescreve o dpi do config.")
    parser.add_argument("--paralelo", type=int, default=None,
                        help="Paginas analisadas em paralelo (sobrescreve o config).")
    parser.add_argument("--sem-cache", action="store_true",
                        help="Ignora o cache e reanalisa todas as paginas.")
    args = parser.parse_args()

    cfg = cfgmod.carregar_config()
    if args.modelo:
        cfg.ia.modelo = args.modelo
    if args.dpi:
        cfg.renderizacao.dpi = args.dpi
    if args.paralelo:
        cfg.ia.max_paralelo = args.paralelo
    if args.sem_cache:
        cfg.ia.usar_cache = False

    try:
        pipeline.rodar(cfg, args.alvo)
    except (RuntimeError, FileNotFoundError) as e:
        print(f"ERRO: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

"""Renderizacao de paginas de PDF em imagem (PNG)."""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF


def listar_pdfs(alvo: Path) -> list[Path]:
    """Aceita um arquivo .pdf ou uma pasta com PDFs."""
    alvo = Path(alvo)
    if alvo.is_dir():
        return sorted(p for p in alvo.iterdir() if p.suffix.lower() == ".pdf")
    if alvo.is_file() and alvo.suffix.lower() == ".pdf":
        return [alvo]
    raise FileNotFoundError(f"'{alvo}' nao e um PDF nem uma pasta com PDFs.")


def renderizar_paginas(pdf_path: Path, dpi: int, pasta_saida: Path) -> list[Path]:
    """
    Renderiza todas as paginas do PDF em PNG e salva em pasta_saida.
    Retorna a lista de caminhos das imagens (uma por pagina, em ordem).
    """
    pasta_saida.mkdir(parents=True, exist_ok=True)
    imagens: list[Path] = []
    doc = fitz.open(pdf_path)
    try:
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=dpi)
            destino = pasta_saida / f"{pdf_path.stem}_p{i + 1}.png"
            pix.save(destino)
            imagens.append(destino)
    finally:
        doc.close()
    return imagens

"""Extração de texto dos PDFs de entrada."""

from pathlib import Path
from typing import List, Union

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class ErroExtracao(Exception):
    """PDF ilegível, corrompido ou sem texto digital."""


def extrair_paginas(caminho: Union[str, Path]) -> List[str]:
    """Retorna o texto de cada página, preservando a indentação (modo layout)."""
    try:
        leitor = PdfReader(str(caminho))
        paginas = [p.extract_text(extraction_mode="layout") or "" for p in leitor.pages]
    except (PdfReadError, OSError, ValueError) as exc:
        raise ErroExtracao(f"Não foi possível ler o PDF '{Path(caminho).name}': {exc}") from exc

    if not paginas:
        raise ErroExtracao(f"O PDF '{Path(caminho).name}' não possui páginas.")
    if all(not p.strip() for p in paginas):
        raise ErroExtracao(
            f"O PDF '{Path(caminho).name}' não contém texto digital "
            "(pode ser uma digitalização; OCR não é suportado no MVP)."
        )
    return paginas


def extrair_texto(caminho: Union[str, Path]) -> str:
    """Retorna o texto completo do PDF."""
    return "\n".join(extrair_paginas(caminho))

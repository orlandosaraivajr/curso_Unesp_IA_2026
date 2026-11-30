"""Gera o PDF corrigido: cópia das folhas com a correção e uma página de resumo."""

import csv
import io
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional, Union

from pypdf import PageObject, PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from .modelos import Avaliacao, formatar_nota

ALTURA_FAIXA = 120  # pontos acrescentados abaixo de cada folha
MARGEM = 40
VERMELHO = colors.HexColor("#B3261E")
CINZA = colors.HexColor("#555555")

ORIGENS = {
    "ia": "nota sugerida por IA",
    "regra": "nota atribuída por regra automática",
    "sem-ia": "modo sem IA",
    "erro": "falha na avaliação automática",
    "professor": "nota definida pelo professor",
}


def anotar_pdf(tarefas_pdf: Union[str, Path], avaliacoes: List[Avaliacao],
               saida: Union[str, Path], modo: str = "") -> None:
    """Cria a cópia corrigida de tarefas_entregues.pdf.

    Cada página original é mantida intacta e recebe, abaixo dela, uma faixa com a
    nota e a justificativa. Ao final é acrescentada a página de resumo.
    """
    leitor = PdfReader(str(tarefas_pdf))
    por_pagina = {a.pagina: a for a in avaliacoes}
    escritor = PdfWriter()

    for indice, original in enumerate(leitor.pages):
        largura = float(original.mediabox.width)
        altura = float(original.mediabox.height)
        nova = PageObject.create_blank_page(width=largura, height=altura + ALTURA_FAIXA)
        nova.merge_translated_page(original, 0, ALTURA_FAIXA)
        faixa = _desenhar_faixa(por_pagina.get(indice), largura, altura + ALTURA_FAIXA)
        nova.merge_page(faixa)
        escritor.add_page(nova)

    escritor.add_page(_pagina_resumo(avaliacoes, modo))
    with open(saida, "wb") as arq:
        escritor.write(arq)


def calcular_totais(avaliacoes: List[Avaliacao]) -> "OrderedDict[str, Dict]":
    """Agrupa as notas por aluno. Total fica None se alguma nota estiver pendente."""
    alunos: "OrderedDict[str, Dict]" = OrderedDict()
    for a in sorted(avaliacoes, key=lambda x: (x.aluno, x.exercicio)):
        info = alunos.setdefault(a.aluno, {"notas": {}, "total": 0.0, "maximo": 0.0})
        info["notas"][a.exercicio] = a.nota
        info["maximo"] += a.nota_maxima
        if info["total"] is not None:
            info["total"] = None if a.nota is None else info["total"] + a.nota
    return alunos


def gerar_csv(avaliacoes: List[Avaliacao]) -> str:
    """Planilha com uma linha por folha (separador ';' para abrir no LibreOffice/Excel)."""
    buffer = io.StringIO()
    w = csv.writer(buffer, delimiter=";")
    w.writerow(["aluno", "exercicio", "pagina", "nota", "nota_maxima", "origem", "justificativa"])
    for a in sorted(avaliacoes, key=lambda x: (x.aluno, x.exercicio)):
        w.writerow([a.aluno, a.exercicio, a.pagina + 1, formatar_nota(a.nota),
                    formatar_nota(a.nota_maxima), a.origem, a.justificativa])
    w.writerow([])
    w.writerow(["aluno", "total"])
    for aluno, info in calcular_totais(avaliacoes).items():
        w.writerow([aluno, formatar_nota(info["total"])])
    return buffer.getvalue()


def _desenhar_faixa(av: Optional[Avaliacao], largura: float, altura: float) -> PageObject:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(largura, altura))
    c.setStrokeColor(VERMELHO)
    c.setLineWidth(1.2)
    c.rect(MARGEM - 10, 8, largura - 2 * (MARGEM - 10), ALTURA_FAIXA - 16)

    y = ALTURA_FAIXA - 28
    c.setFillColor(VERMELHO)
    c.setFont("Helvetica-Bold", 12)
    if av is None:
        c.drawString(MARGEM, y, "Correção: página não avaliada")
    else:
        titulo = (f"Correção – {av.aluno} – Exercício {av.exercicio} – "
                  f"Nota: {formatar_nota(av.nota)} / {formatar_nota(av.nota_maxima)}")
        c.drawString(MARGEM, y, titulo)

        c.setFillColor(colors.black)
        c.setFont("Helvetica", 9)
        linhas = simpleSplit(av.justificativa, "Helvetica", 9, largura - 2 * MARGEM)
        if len(linhas) > 5:
            linhas = linhas[:5]
            linhas[-1] = linhas[-1][:-3] + "..."
        y -= 15
        for linha in linhas:
            c.drawString(MARGEM, y, linha)
            y -= 11

        c.setFillColor(CINZA)
        c.setFont("Helvetica-Oblique", 7.5)
        rodape = ORIGENS.get(av.origem, av.origem)
        if av.sintaxe:
            rodape += f" · {av.sintaxe}"
        if av.precisa_revisao:
            rodape += " · REVISAR"
        c.drawString(MARGEM, 15, rodape)
    c.save()
    buf.seek(0)
    return PdfReader(buf).pages[0]


def _pagina_resumo(avaliacoes: List[Avaliacao], modo: str) -> PageObject:
    largura, altura = A4
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(MARGEM, altura - 60, "Resumo da correção")
    c.setFont("Helvetica", 9)
    c.setFillColor(CINZA)
    if modo:
        c.drawString(MARGEM, altura - 76, f"Modo de avaliação: {modo}")
    c.drawString(MARGEM, altura - 88,
                 "As notas são sugestões automáticas e devem ser revisadas pelo professor.")
    c.setFillColor(colors.black)

    totais = calcular_totais(avaliacoes)
    exercicios = sorted({a.exercicio for a in avaliacoes})
    colunas = ["Aluno"] + [f"Ex. {e}" for e in exercicios] + ["Total"]
    larg_col = (largura - 2 * MARGEM) / len(colunas)

    y = altura - 120
    c.setFont("Helvetica-Bold", 10)
    for i, nome in enumerate(colunas):
        c.drawString(MARGEM + i * larg_col + 4, y, nome)
    c.line(MARGEM, y - 5, largura - MARGEM, y - 5)

    c.setFont("Helvetica", 10)
    for aluno, info in totais.items():
        y -= 20
        if y < 60:
            c.showPage()
            y = altura - 60
            c.setFont("Helvetica", 10)
        valores = [aluno] + [formatar_nota(info["notas"].get(e)) for e in exercicios]
        valores.append(f"{formatar_nota(info['total'])} / {formatar_nota(info['maximo'])}")
        for i, valor in enumerate(valores):
            c.drawString(MARGEM + i * larg_col + 4, y, valor)
        c.setStrokeColor(colors.lightgrey)
        c.line(MARGEM, y - 6, largura - MARGEM, y - 6)
        c.setStrokeColor(colors.black)

    c.save()
    buf.seek(0)
    return PdfReader(buf).pages[0]

from pypdf import PdfReader

from corretor.anotador import ALTURA_FAIXA, anotar_pdf, calcular_totais, gerar_csv
from corretor.modelos import Avaliacao


def avs():
    return [
        Avaliacao(0, "Aluno 01", 1, 2.5, "Correto.", "ia"),
        Avaliacao(1, "Aluno 01", 2, 0.0, "Folha em branco.", "regra"),
        Avaliacao(2, "Aluno 02", 1, 2.0, "Falta ;", "ia"),
        Avaliacao(3, "Aluno 02", 2, None, "Revisar.", "erro", precisa_revisao=True),
    ]


def test_pdf_corrigido_tem_mesmas_folhas_mais_resumo(pdfs, tmp_path):
    saida = tmp_path / "corrigido.pdf"
    anotar_pdf(pdfs["tarefas"], avs(), saida, "IA (teste)")
    original, corrigido = PdfReader(pdfs["tarefas"]), PdfReader(saida)
    assert len(corrigido.pages) == len(original.pages) + 1

    pag = corrigido.pages[0]
    assert float(pag.mediabox.height) == float(original.pages[0].mediabox.height) + ALTURA_FAIXA
    texto = pag.extract_text()
    assert "Nota: 2,5 / 2,5" in texto
    assert "Aluno 01" in texto          # conteúdo original preservado
    assert "Resumo da correção" in corrigido.pages[-1].extract_text()


def test_totais_por_aluno():
    totais = calcular_totais(avs())
    assert totais["Aluno 01"]["total"] == 2.5
    assert totais["Aluno 01"]["maximo"] == 5.0
    assert totais["Aluno 02"]["total"] is None   # há nota pendente


def test_csv_usa_virgula_decimal():
    csv = gerar_csv(avs())
    assert 'Aluno 02;1;3;2,0;2,5;ia;"Falta ;"' in csv   # texto com ; vai entre aspas

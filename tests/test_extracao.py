import pytest

from corretor.extracao import ErroExtracao, extrair_paginas, extrair_texto
from tests.conftest import criar_pdf


def test_extrai_uma_string_por_pagina(pdfs):
    paginas = extrair_paginas(pdfs["tarefas"])
    assert len(paginas) == 4
    assert "Aluno 01" in paginas[0]


def test_extrair_texto_concatena_paginas(pdfs):
    assert "Exercício 2" in extrair_texto(pdfs["lista"])


def test_arquivo_que_nao_e_pdf(tmp_path):
    falso = tmp_path / "falso.pdf"
    falso.write_text("isto não é um PDF")
    with pytest.raises(ErroExtracao):
        extrair_paginas(falso)


def test_pdf_sem_texto_digital(tmp_path):
    vazio = criar_pdf(tmp_path / "scan.pdf", [[]])
    with pytest.raises(ErroExtracao, match="texto digital"):
        extrair_paginas(vazio)

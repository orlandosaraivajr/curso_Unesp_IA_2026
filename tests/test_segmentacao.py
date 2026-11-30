import pytest

from corretor.modelos import NOTAS_PADRAO
from corretor.segmentacao import (ErroSegmentacao, extrair_niveis, segmentar_tarefas,
                                  separar_por_exercicio)


def test_separa_exercicios():
    texto = "Lista\nExercício 1 – Pilha\nfaça a pilha\nExercício 2 – Fila\nfaça a fila"
    blocos = separar_por_exercicio(texto)
    assert sorted(blocos) == [1, 2]
    assert "pilha" in blocos[1] and "fila" in blocos[2]


def test_nao_confunde_exercicio_no_meio_da_frase():
    # Regressão: "...relevância ao exercício\n1 - ..." não pode virar um novo bloco.
    texto = ("Exercício 1 – Pilha\n0 - pouca relevância ao exercício\n"
             "1 - não resolve\n2,5 - resolve")
    blocos = separar_por_exercicio(texto)
    assert list(blocos) == [1]
    assert extrair_niveis(blocos[1]) == [0.0, 1.0, 2.5]


def test_texto_sem_exercicios():
    with pytest.raises(ErroSegmentacao):
        separar_por_exercicio("nada aqui")


def test_niveis_padrao_quando_criterio_nao_tem_niveis():
    assert extrair_niveis("Avalie com bom senso.") == list(NOTAS_PADRAO)


def test_segmenta_folhas_e_remove_cabecalho_e_rodape():
    paginas = [
        "Aluno 07\nLista | Exercício 3 – Lista\n\n  int x = 1;\n  x++;\n\n   Aluno 07 – página 3/4",
        "Aluno 07\nLista | Exercício 4 – Lista\n\n\n   Aluno 07 – página 4/4",
    ]
    folhas = segmentar_tarefas(paginas)
    assert (folhas[0].aluno, folhas[0].exercicio, folhas[0].pagina) == ("Aluno 07", 3, 0)
    assert folhas[0].codigo == "int x = 1;\nx++;"
    assert folhas[1].em_branco


def test_pagina_sem_cabecalho_de_aluno():
    with pytest.raises(ErroSegmentacao, match="Página 1"):
        segmentar_tarefas(["int main() {}"])


def test_pagina_sem_numero_do_exercicio():
    with pytest.raises(ErroSegmentacao, match="Exercício N"):
        segmentar_tarefas(["Aluno 01\nsem cabeçalho\nint main() {}"])

"""Critérios de aceite determinísticos sobre os PDFs de exemplo (dados fictícios).

A comparação completa com o gabarito, que depende do modelo de linguagem, é feita
por scripts/validar_gabarito.py (requer OpenRouter configurado).
"""

import json
from pathlib import Path

import pytest

from corretor.avaliador import Avaliador
from corretor.pipeline import preparar
from tests.conftest import tem_gcc

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "arquivos_PDF_entrada"
GABARITO = json.loads((RAIZ / "tests/dados/gabarito.json").read_text(encoding="utf-8"))

pytestmark = pytest.mark.skipif(not (ENTRADA / "tarefas_entregues.pdf").exists(),
                                reason="PDFs de exemplo ausentes")


@pytest.fixture(scope="module")
def avaliacoes():
    e = preparar(ENTRADA / "lista_exercício.pdf", ENTRADA / "criterios_avaliação.pdf",
                 ENTRADA / "tarefas_entregues.pdf")
    return {(a.aluno, a.exercicio): a
            for a in Avaliador(None).avaliar_todas(e.folhas, e.enunciados, e.criterios)}


def test_todas_as_folhas_foram_identificadas(avaliacoes):
    esperadas = {(al, int(ex)) for al, notas in GABARITO.items() if al.startswith("Aluno")
                 for ex in notas}
    assert set(avaliacoes) == esperadas


def test_folha_em_branco_recebe_zero(avaliacoes):
    assert avaliacoes[("Aluno 02", 4)].nota == 0.0


@tem_gcc
def test_gcc_concorda_com_o_gabarito_nas_notas_2_e_2_5(avaliacoes):
    """Folhas com 2,0 no gabarito têm erro de sintaxe; folhas com 2,5 não têm."""
    for aluno, notas in GABARITO.items():
        if not aluno.startswith("Aluno"):
            continue
        for ex, nota in notas.items():
            sintaxe = avaliacoes[(aluno, int(ex))].sintaxe
            if nota == 2.0:
                assert "erro(s) de sintaxe" in sintaxe, (aluno, ex)
            if nota == 2.5:
                assert "erro(s) de sintaxe" not in sintaxe, (aluno, ex)

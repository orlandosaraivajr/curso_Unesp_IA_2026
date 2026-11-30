"""Orquestra extração → segmentação → avaliação."""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Union

from .avaliador import Avaliador
from .extracao import extrair_paginas, extrair_texto
from .modelos import Avaliacao, Folha
from .segmentacao import ErroSegmentacao, segmentar_tarefas, separar_por_exercicio

Caminho = Union[str, Path]


@dataclass
class Entradas:
    enunciados: Dict[int, str]
    criterios: Dict[int, str]
    folhas: List[Folha]


def preparar(lista_pdf: Caminho, criterios_pdf: Caminho, tarefas_pdf: Caminho) -> Entradas:
    """Lê e segmenta os três PDFs, validando a consistência entre eles."""
    enunciados = separar_por_exercicio(extrair_texto(lista_pdf))
    criterios = separar_por_exercicio(extrair_texto(criterios_pdf))
    folhas = segmentar_tarefas(extrair_paginas(tarefas_pdf))

    faltando_crit = sorted(set(enunciados) - set(criterios))
    if faltando_crit:
        raise ErroSegmentacao(
            f"Critérios ausentes para o(s) exercício(s): {', '.join(map(str, faltando_crit))}."
        )
    for f in folhas:
        if f.exercicio not in enunciados:
            raise ErroSegmentacao(
                f"Página {f.pagina + 1}: {f.aluno} respondeu o Exercício {f.exercicio}, "
                "que não existe na lista de exercícios."
            )
    return Entradas(enunciados, criterios, folhas)


def corrigir(lista_pdf: Caminho, criterios_pdf: Caminho, tarefas_pdf: Caminho,
             avaliador: Avaliador) -> List[Avaliacao]:
    entradas = preparar(lista_pdf, criterios_pdf, tarefas_pdf)
    return avaliador.avaliar_todas(entradas.folhas, entradas.enunciados, entradas.criterios)

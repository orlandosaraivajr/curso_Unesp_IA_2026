"""Separação do texto extraído em exercícios, critérios e folhas de alunos."""

import re
import textwrap
from typing import Dict, List

from .modelos import Folha, NOTAS_PADRAO


class ErroSegmentacao(Exception):
    """O conteúdo do PDF não segue o formato esperado."""


# Início de bloco: "Exercício N" no começo da linha (não atravessa quebras de linha).
_RE_BLOCO = re.compile(r"^[ \t]*Exerc[íi]cio[ \t]+(\d+)", re.IGNORECASE | re.MULTILINE)
# Cabeçalho das folhas: "Exercício N" em qualquer posição da linha.
_RE_EXERCICIO = re.compile(r"Exerc[íi]cio[ \t]+(\d+)", re.IGNORECASE)
_RE_ALUNO = re.compile(r"^\s*(Aluno\s+\d+)\s*$", re.IGNORECASE)
_RE_RODAPE = re.compile(r"^\s*Aluno\s+\d+\s*[–-]\s*p[áa]gina\s+\d+", re.IGNORECASE)
_RE_NIVEL = re.compile(r"^[ \t]*(\d+(?:[.,]\d+)?)[ \t]*[-–][ \t]+\S", re.MULTILINE)


def separar_por_exercicio(texto: str) -> Dict[int, str]:
    """Divide um texto em blocos iniciados por 'Exercício N'.

    Usado tanto para a lista de exercícios quanto para os critérios de avaliação.
    """
    marcas = list(_RE_BLOCO.finditer(texto))
    if not marcas:
        raise ErroSegmentacao("Nenhum 'Exercício N' encontrado no texto.")

    blocos: Dict[int, str] = {}
    for i, marca in enumerate(marcas):
        fim = marcas[i + 1].start() if i + 1 < len(marcas) else len(texto)
        numero = int(marca.group(1))
        bloco = _normalizar_espacos(texto[marca.start():fim])
        if numero in blocos:  # mesma numeração repetida: concatena
            blocos[numero] += "\n" + bloco
        else:
            blocos[numero] = bloco
    return blocos


def extrair_niveis(criterio: str) -> List[float]:
    """Lê os níveis de nota de um critério (linhas como '2,5 - resolve...').

    Se nenhum nível for encontrado, usa os níveis padrão (0; 1,0; 2,0; 2,5).
    """
    niveis = sorted({float(m.group(1).replace(",", ".")) for m in _RE_NIVEL.finditer(criterio)})
    return niveis or list(NOTAS_PADRAO)


def segmentar_tarefas(paginas: List[str]) -> List[Folha]:
    """Converte cada página de tarefas_entregues.pdf em uma Folha.

    Cada página deve começar com 'Aluno NN' e conter 'Exercício N' no cabeçalho.
    """
    folhas = []
    for indice, texto in enumerate(paginas):
        linhas = texto.splitlines()
        nao_vazias = [i for i, l in enumerate(linhas) if l.strip()]
        if not nao_vazias:
            raise ErroSegmentacao(f"Página {indice + 1}: página sem cabeçalho (totalmente vazia).")

        primeira = nao_vazias[0]
        m_aluno = _RE_ALUNO.match(linhas[primeira])
        if not m_aluno:
            raise ErroSegmentacao(
                f"Página {indice + 1}: cabeçalho 'Aluno NN' não encontrado na primeira linha."
            )

        # o número do exercício deve estar nas linhas seguintes do cabeçalho
        exercicio = None
        fim_cabecalho = primeira
        for i in nao_vazias[1:3]:
            m_ex = _RE_EXERCICIO.search(linhas[i])
            if m_ex:
                exercicio = int(m_ex.group(1))
                fim_cabecalho = i
                break
        if exercicio is None:
            raise ErroSegmentacao(
                f"Página {indice + 1}: cabeçalho 'Exercício N' não encontrado."
            )

        corpo = [l for l in linhas[fim_cabecalho + 1:] if not _RE_RODAPE.match(l)]
        codigo = textwrap.dedent("\n".join(corpo)).strip("\n")
        codigo = re.sub(r"\n{3,}", "\n\n", codigo)
        aluno = " ".join(m_aluno.group(1).split()).title()
        folhas.append(Folha(pagina=indice, aluno=aluno, exercicio=exercicio, codigo=codigo))
    return folhas


def _normalizar_espacos(texto: str) -> str:
    linhas = [" ".join(l.split()) for l in texto.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(linhas)).strip()

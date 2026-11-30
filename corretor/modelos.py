"""Estruturas de dados compartilhadas pelo pipeline."""

from dataclasses import dataclass, field, asdict
from typing import Optional

NOTAS_PADRAO = (0.0, 1.0, 2.0, 2.5)


@dataclass
class Folha:
    """Uma página de tarefas_entregues.pdf: a resposta de um aluno a um exercício."""

    pagina: int          # índice da página no PDF original (0-based)
    aluno: str           # ex.: "Aluno 01"
    exercicio: int       # ex.: 1
    codigo: str          # texto da resposta, sem cabeçalho e rodapé

    @property
    def em_branco(self) -> bool:
        return self.codigo.strip() == ""


@dataclass
class ResultadoSintaxe:
    """Resultado da verificação com gcc -fsyntax-only."""

    disponivel: bool                 # False se o gcc não estiver instalado
    erros_sintaxe: list = field(default_factory=list)   # ex.: "expected ';'"
    outros_erros: list = field(default_factory=list)    # ex.: função não declarada

    @property
    def tem_erro_sintaxe(self) -> bool:
        return bool(self.erros_sintaxe)

    def resumo(self) -> str:
        if not self.disponivel:
            return "verificação de sintaxe indisponível (gcc não encontrado)"
        if not self.erros_sintaxe and not self.outros_erros:
            return "gcc: nenhum erro encontrado"
        partes = []
        if self.erros_sintaxe:
            partes.append(f"{len(self.erros_sintaxe)} erro(s) de sintaxe")
        if self.outros_erros:
            partes.append(f"{len(self.outros_erros)} outro(s) erro(s) de compilação")
        return "gcc: " + ", ".join(partes)


@dataclass
class Avaliacao:
    """Nota sugerida (ou revisada) para uma folha."""

    pagina: int
    aluno: str
    exercicio: int
    nota: Optional[float]            # None = não foi possível avaliar, exige revisão
    justificativa: str
    origem: str                      # "regra", "ia", "sem-ia", "erro" ou "professor"
    sintaxe: str = ""                # resumo da verificação do gcc
    precisa_revisao: bool = False
    nota_maxima: float = 2.5

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, dados: dict) -> "Avaliacao":
        return cls(**dados)


def formatar_nota(nota: Optional[float]) -> str:
    """Formata nota no padrão brasileiro: 2.5 -> '2,5'; None -> '—'."""
    if nota is None:
        return "—"
    return f"{nota:.1f}".replace(".", ",")

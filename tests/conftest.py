"""Fixtures com dados sintéticos mínimos: PDFs gerados na hora e um LLM simulado."""

import json
import shutil

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

CODIGO_OK = """#include <stdio.h>
int main() {
    printf("ola\\n");
    return 0;
}"""

CODIGO_SEM_PONTO_E_VIRGULA = """#include <stdio.h>
int main() {
    printf("ola\\n")
    return 0;
}"""

tem_gcc = pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc não instalado")


def criar_pdf(caminho, paginas):
    """Cria um PDF em que cada item de `paginas` é uma lista de linhas de texto."""
    c = canvas.Canvas(str(caminho), pagesize=A4)
    for linhas in paginas:
        y = A4[1] - 50
        for linha in linhas:
            c.setFont("Courier", 10)
            c.drawString(50, y, linha)
            y -= 13
        c.showPage()
    c.save()
    return caminho


@pytest.fixture
def pdfs(tmp_path):
    """Lista com 2 exercícios, critérios e tarefas de 2 alunos (4 folhas)."""
    lista = criar_pdf(tmp_path / "lista.pdf", [[
        "Lista de Exercicios - Teste",
        "Exercício 1 – Ola",
        "Escreva um programa que imprima ola.",
        "Exercício 2 – Soma",
        "Escreva uma funcao que some dois inteiros.",
    ]])
    criterio = [
        "Atribua a cada exercício uma nota de 0 a 2,5:",
        "0 - não fez nada",
        "1 - não resolve",
        "2,0 - resolve com erros de sintaxe",
        "2,5 - resolve sem erros",
    ]
    criterios = criar_pdf(tmp_path / "criterios.pdf", [
        ["Exercício 1 – Ola"] + criterio + ["Exercício 2 – Soma"] + criterio
    ])
    cab = lambda aluno, ex: [aluno, f"Lista de Exercícios | Exercício {ex} – Teste", ""]
    rod = lambda aluno, p: ["", f"{aluno} – página {p}/2"]
    tarefas = criar_pdf(tmp_path / "tarefas.pdf", [
        cab("Aluno 01", 1) + CODIGO_OK.splitlines() + rod("Aluno 01", 1),
        cab("Aluno 01", 2) + rod("Aluno 01", 2),                       # em branco
        cab("Aluno 02", 1) + CODIGO_SEM_PONTO_E_VIRGULA.splitlines() + rod("Aluno 02", 1),
        cab("Aluno 02", 2) + ["int soma(int a, int b) { return a + b; }"] + rod("Aluno 02", 2),
    ])
    return {"lista": lista, "criterios": criterios, "tarefas": tarefas}


class LLMSimulado:
    """Substitui o OpenRouter nos testes: devolve respostas pré-definidas e registra as chamadas."""

    modelo = "modelo-simulado"

    def __init__(self, respostas=None):
        self.respostas = list(respostas or [])
        self.chamadas = []

    def completar(self, mensagens):
        self.chamadas.append(mensagens)
        if self.respostas:
            return self.respostas.pop(0)
        return json.dumps({"nota": 2.5, "justificativa": "Resolve o problema."})


@pytest.fixture
def llm():
    return LLMSimulado()

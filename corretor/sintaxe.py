"""Verificação determinística de sintaxe com o gcc.

O código do aluno NUNCA é executado: o gcc roda apenas com -fsyntax-only.
"""

import re
import shutil
import subprocess
import tempfile

from .modelos import ResultadoSintaxe

TIMEOUT_GCC = 10  # segundos
MAX_MENSAGENS = 10

# Mensagens do gcc que indicam erro de sintaxe (e não de semântica).
_PADROES_SINTAXE = ("expected", "stray", "unterminated", "missing terminating", "before")

# Só são permitidos includes de cabeçalhos do sistema sem caminho: #include <stdio.h>
_RE_INCLUDE = re.compile(r"^\s*#\s*include\b(.*)$", re.MULTILINE)
_RE_INCLUDE_SEGURO = re.compile(r"^\s*<[A-Za-z0-9_]+(?:/[A-Za-z0-9_]+)*\.h>\s*$")


def sanitizar_includes(codigo: str) -> str:
    """Neutraliza includes que poderiam ler arquivos do servidor.

    '#include "/etc/passwd"' faria o gcc ler o arquivo e expor trechos dele nas
    mensagens de erro (que depois seriam enviadas ao modelo de linguagem).
    """
    def trocar(m: re.Match) -> str:
        alvo = m.group(1)
        if _RE_INCLUDE_SEGURO.match(alvo) and ".." not in alvo:
            return m.group(0)
        return "/* include removido pelo corretor */"

    return _RE_INCLUDE.sub(trocar, codigo)


def verificar_sintaxe(codigo: str) -> ResultadoSintaxe:
    """Roda 'gcc -fsyntax-only' sobre o código e classifica as mensagens de erro."""
    gcc = shutil.which("gcc")
    if gcc is None:
        return ResultadoSintaxe(disponivel=False)

    with tempfile.TemporaryDirectory() as pasta:
        try:
            proc = subprocess.run(
                [gcc, "-fsyntax-only", "-std=c99", "-x", "c", "-"],
                input=sanitizar_includes(codigo),
                capture_output=True,
                text=True,
                timeout=TIMEOUT_GCC,
                cwd=pasta,
            )
        except subprocess.TimeoutExpired:
            return ResultadoSintaxe(disponivel=True, outros_erros=["tempo esgotado no gcc"])

    sintaxe, outros = [], []
    for linha in proc.stderr.splitlines():
        if " error: " not in linha:
            continue
        mensagem = linha.split(" error: ", 1)[1].strip()
        posicao = linha.split(" error: ", 1)[0].replace("<stdin>:", "linha ").rstrip(":")
        texto = f"{posicao}: {mensagem}"
        if any(p in mensagem for p in _PADROES_SINTAXE):
            sintaxe.append(texto)
        else:
            outros.append(texto)
    return ResultadoSintaxe(
        disponivel=True,
        erros_sintaxe=sintaxe[:MAX_MENSAGENS],
        outros_erros=outros[:MAX_MENSAGENS],
    )

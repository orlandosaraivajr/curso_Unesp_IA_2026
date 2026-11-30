"""Compara as notas sugeridas pela IA com o gabarito dos PDFs de exemplo.

Uso (requer OPENROUTER_API_KEY e OPENROUTER_MODEL):
    python scripts/validar_gabarito.py [--saida tarefas_corrigidas.pdf]

Critério de aceite (docs/specs/project_spec.md): pelo menos 80% das folhas com a
nota exata do gabarito. Sai com código 1 se o critério não for atingido.
"""

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from corretor.anotador import anotar_pdf  # noqa: E402
from corretor.avaliador import Avaliador  # noqa: E402
from corretor.llm import ClienteOpenRouter, ErroLLM  # noqa: E402
from corretor.modelos import formatar_nota  # noqa: E402
from corretor.pipeline import preparar  # noqa: E402

ENTRADA = RAIZ / "arquivos_PDF_entrada"
META_ACERTO = 0.80


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--saida", help="grava também o PDF corrigido neste caminho")
    args = parser.parse_args()

    try:
        cliente = ClienteOpenRouter.do_ambiente()
    except ErroLLM as exc:
        print(f"Erro: {exc}")
        return 2

    gabarito = json.loads((RAIZ / "tests/dados/gabarito.json").read_text(encoding="utf-8"))
    tarefas = ENTRADA / "tarefas_entregues.pdf"
    e = preparar(ENTRADA / "lista_exercício.pdf", ENTRADA / "criterios_avaliação.pdf", tarefas)
    avaliador = Avaliador(cliente)
    avaliacoes = avaliador.avaliar_todas(e.folhas, e.enunciados, e.criterios)

    print(f"Modelo: {cliente.modelo}\n")
    print(f"{'Aluno':<10}{'Ex.':>4}{'Esperada':>10}{'Obtida':>8}  Situação")
    acertos = 0
    for a in sorted(avaliacoes, key=lambda x: (x.aluno, x.exercicio)):
        esperada = gabarito[a.aluno][str(a.exercicio)]
        ok = a.nota == esperada
        acertos += ok
        print(f"{a.aluno:<10}{a.exercicio:>4}{formatar_nota(esperada):>10}"
              f"{formatar_nota(a.nota):>8}  {'ok' if ok else 'DIVERGE: ' + a.justificativa[:70]}")

    taxa = acertos / len(avaliacoes)
    print(f"\nAcerto: {acertos}/{len(avaliacoes)} folhas ({taxa:.0%}); meta: {META_ACERTO:.0%}")

    if args.saida:
        anotar_pdf(tarefas, avaliacoes, args.saida, avaliador.modo)
        print(f"PDF corrigido gravado em {args.saida}")
    return 0 if taxa >= META_ACERTO else 1


if __name__ == "__main__":
    sys.exit(main())

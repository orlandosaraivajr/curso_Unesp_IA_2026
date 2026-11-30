---
name: validar-gabarito
description: Valida as notas sugeridas pela IA contra o gabarito dos PDFs de exemplo. Use após alterar o prompt, as regras de avaliação, a segmentação ou o modelo do OpenRouter.
---

# Validar o corretor contra o gabarito

1. Rode a suíte offline primeiro; ela não usa rede:
   ```bash
   .venv/bin/pytest -q
   ```
   Se algum teste falhar, pare e corrija antes de seguir.

2. Verifique se `OPENROUTER_API_KEY` e `OPENROUTER_MODEL` estão definidas (sem imprimir a chave):
   ```bash
   test -n "$OPENROUTER_API_KEY" && echo "chave ok"; echo "modelo: $OPENROUTER_MODEL"
   ```
   Se não estiverem, peça ao usuário para configurá-las. Nunca peça que a chave seja colada no chat.

3. Rode a validação (faz chamadas pagas ao OpenRouter; avise o usuário antes):
   ```bash
   .venv/bin/python scripts/validar_gabarito.py
   ```

4. Relate ao usuário a taxa de acerto, as folhas divergentes e a justificativa da IA em cada uma.
   A meta é de pelo menos 80% das folhas com a nota exata.

5. Não altere `tests/dados/gabarito.json` para atingir a meta. Proponha ajustes no prompt
   (`corretor/avaliador.py`) ou nas regras, e valide de novo.

6. Se o modelo mudou, atualize o campo `ia.modelo` em `manifest.yaml`.

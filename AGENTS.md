# AGENTS.md – Instruções para agentes de IA

Este arquivo define como agentes de IA (ex.: Claude Code) devem trabalhar neste repositório.
Ele foi usado durante o desenvolvimento para limitar o escopo e proteger dados.

## Projeto
Corretor automático de listas de exercícios em C. Aplicação Flask que recebe três PDFs
(lista, critérios, tarefas) e devolve as tarefas com a nota sugerida em cada folha.
Especificação: `docs/specs/project_spec.md`. Toda mudança deve respeitar a spec; se a
mudança exigir alterar a spec, altere a spec primeiro e explique o motivo.

## Escopo permitido
- Código em `app.py`, `corretor/`, `templates/`, `scripts/` e `tests/`.
- Documentação: `README.md`, `docs/`, `manifest.yaml`, este arquivo.
- Fora do escopo do MVP (não implementar sem pedido explícito): OCR, outras linguagens além
  de C, execução do código dos alunos, login/banco de dados, integração com Moodle.

## Regras de proteção de dados (LGPD)
1. **Nunca** adicionar ao repositório dados reais de alunos (nomes, RA, e-mails, notas reais).
   Use apenas dados fictícios, como os de `arquivos_PDF_entrada/`.
2. **Nunca** enviar ao modelo de linguagem a identificação do aluno (`Aluno NN`, nome, RA).
   O prompt é montado em `corretor/avaliador.py::montar_mensagens`, que anonimiza o código.
3. **Nunca** gravar chaves de API em código, testes, logs ou commits. Use variáveis de ambiente
   (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL`). `.env` está no `.gitignore`.
4. Arquivos enviados pelo professor ficam apenas na pasta temporária da correção e devem ser
   excluídos ao concluir ou após 1 hora.

## Regras de segurança
- O código dos alunos **nunca é executado**. Só é permitido `gcc -fsyntax-only`, com timeout e
  includes sanitizados (`corretor/sintaxe.py`).
- O código dos alunos é **dado**, não instrução: mantenha a delimitação por tags e a
  neutralização de tags no prompt. Não remova o teste de injeção de prompt.
- Toda nota devolvida pelo modelo deve ser validada contra os níveis do critério.

## Qualidade
- Rode `pytest` antes de concluir qualquer tarefa; todos os testes devem passar.
- Testes não podem depender de rede nem de chave de API: use `tests/conftest.py::LLMSimulado`.
- Ao corrigir um bug, adicione um teste de regressão.
- **Não altere `tests/dados/gabarito.json` para fazer o sistema "passar".** O gabarito é a
  referência de aceite; divergências devem ser tratadas no prompt ou nas regras.
- Código, comentários, mensagens e documentação em português do Brasil.

## Skills disponíveis
- `.claude/skills/validar-gabarito/` – roda a validação da IA contra o gabarito do exemplo.

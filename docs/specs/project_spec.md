# Especificação do Projeto – Corretor Automático de Exercícios

**Autores:** Orlando Saraiva Jr e Jorge Falcão
**Versão da spec:** 0.1 (MVP)
**Trilha:** Técnico-Administrativa (apoio à rotina de ensino)

## 1. Objetivo

Reduzir o tempo de correção de listas de exercícios de programação em C. O sistema sugere
uma nota para cada folha entregue, segundo os critérios do professor, e gera uma cópia das
tarefas com a correção anotada. A nota final é sempre decidida pelo professor.

## 2. Entradas

| ID | Arquivo | Formato exigido |
|---|---|---|
| E1 | Lista de exercícios (`lista_exercício.pdf`) | PDF com texto digital; cada exercício começa numa linha `Exercício N`. |
| E2 | Critérios de avaliação (`criterios_avaliação.pdf`) | PDF com texto digital; blocos `Exercício N`, cada um com linhas `nota - descrição` (ex.: `2,5 - resolve...`). |
| E3 | Tarefas entregues (`tarefas_entregues.pdf`) | PDF com texto digital; **uma página por exercício**; 1ª linha `Aluno NN`; uma das 2 linhas seguintes contém `Exercício N`; rodapé opcional `Aluno NN – página x/y`. |
| E4 | Modo de avaliação | Com IA (OpenRouter) ou sem IA. |
| E5 | Configuração | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` (variáveis de ambiente). |

## 3. Processamento

1. **Validação do upload:** os três arquivos são obrigatórios, com extensão `.pdf` e assinatura `%PDF-`; tamanho total ≤ 20 MB.
2. **Extração** (`corretor/extracao.py`): o texto é extraído por página, em modo *layout*, preservando a indentação.
3. **Segmentação** (`corretor/segmentacao.py`):
   - E1 e E2 são divididos em blocos por `Exercício N`;
   - os níveis de nota de cada critério são lidos das linhas `nota - descrição`; se não houver nenhuma, usam-se os níveis 0; 1,0; 2,0; 2,5;
   - cada página de E3 vira uma *folha* (aluno, exercício, código), sem cabeçalho e rodapé.
4. **Consistência:** todo exercício da lista tem critério, e todo exercício das folhas existe na lista.
5. **Avaliação** (`corretor/avaliador.py`), por folha:
   - **R1:** folha em branco recebe a menor nota do critério, sem chamar a IA;
   - **R2:** o código passa por `gcc -fsyntax-only -std=c99` (`corretor/sintaxe.py`), com timeout de 10 s e includes que apontam para arquivos removidos. O código nunca é executado;
   - **R3:** no modo com IA, o modelo recebe enunciado, critério, resultado do gcc e código anonimizado, delimitados por tags, e responde em JSON `{nota, justificativa}`;
   - **R4:** a nota precisa ser um dos níveis do critério; caso contrário, há uma nova tentativa (até 2);
   - **R5:** se a IA der a nota máxima e o gcc tiver encontrado erro de sintaxe, a nota é rebaixada para o nível imediatamente inferior;
   - **R6:** no modo sem IA, a nota fica pendente e a justificativa traz o diagnóstico do gcc.
6. **Revisão:** o professor vê todas as sugestões (nota, justificativa, origem, diagnóstico do gcc, código) e pode alterá-las. Toda nota alterada recebe a origem `professor`.
7. **Anotação** (`corretor/anotador.py`): cada página original é preservada e ganha uma faixa inferior de 120 pt com a nota, a justificativa e a origem. Ao final, entra uma página de resumo.

## 4. Saídas

| ID | Saída | Conteúdo |
|---|---|---|
| S1 | `tarefas_corrigidas.pdf` | N páginas de E3, inalteradas, com a faixa de correção, mais 1 página de resumo (tabela aluno × exercício, total, modo de avaliação). |
| S2 | `notas.csv` | Uma linha por folha (aluno; exercício; página; nota; nota máxima; origem; justificativa) e os totais por aluno. Separador `;`, vírgula decimal, UTF-8 com BOM. |
| S3 | Tela de revisão | Tabela editável com as sugestões. |

As notas usam o formato brasileiro (`2,5`); uma nota pendente aparece como `—`.

## 5. Casos de erro

| ID | Situação | Comportamento esperado |
|---|---|---|
| CE1 | Arquivo ausente ou que não é PDF | Mensagem na tela inicial; nada é processado. |
| CE2 | PDF corrompido ou sem texto (digitalizado) | Mensagem "não contém texto digital"; a pasta da correção é removida. |
| CE3 | Lista ou critérios sem `Exercício N` | Mensagem de erro de segmentação. |
| CE4 | Página sem `Aluno NN` ou sem `Exercício N` | Mensagem indicando o número da página. |
| CE5 | Folha responde a um exercício que não existe na lista | Mensagem indicando a página e o aluno. |
| CE6 | Exercício sem critério | Mensagem listando os exercícios sem critério. |
| CE7 | IA selecionada, mas chave ou modelo ausentes | Mensagem orientando a configurar o OpenRouter ou usar o modo sem IA. |
| CE8 | Falha de rede/HTTP no OpenRouter, ou JSON/nota inválidos após 2 tentativas | A folha fica com nota pendente, origem `erro` e marcação "revisar"; as demais folhas seguem normalmente. |
| CE9 | gcc não instalado | A avaliação continua; o diagnóstico informa "verificação de sintaxe indisponível". |
| CE10 | Código com instruções para manipular a nota (injeção de prompt) | As tags são neutralizadas, o modelo é instruído a ignorar instruções e a nota é validada contra os níveis. |
| CE11 | `#include` com caminho de arquivo (ex.: `"/etc/passwd"`) | O include é removido antes do gcc. |
| CE12 | Identificador de correção inválido ou expirado na URL | HTTP 404. |
| CE13 | Nota enviada na revisão fora dos níveis | HTTP 400. |

## 6. Critérios de aceite

| ID | Critério | Verificação |
|---|---|---|
| CA1 | O PDF corrigido tem o mesmo número de folhas da entrada + 1 página de resumo, e o conteúdo original de cada folha é preservado. | `tests/test_anotador.py` |
| CA2 | Folhas em branco recebem 0 sem chamar a IA. | `tests/test_avaliador.py`, `tests/test_aceite.py` |
| CA3 | Nos PDFs de exemplo, as 20 folhas são identificadas (5 alunos × 4 exercícios). | `tests/test_aceite.py` |
| CA4 | Nos PDFs de exemplo, o gcc aponta erro de sintaxe em todas as folhas com gabarito 2,0 e em nenhuma folha com gabarito 2,5. | `tests/test_aceite.py` |
| CA5 | Com IA, pelo menos 80% das 20 folhas de exemplo recebem a nota exata do gabarito. | `scripts/validar_gabarito.py` (manual, requer OpenRouter) |
| CA6 | A identificação do aluno não aparece no prompt; e-mails e números longos são removidos. | `tests/test_avaliador.py` |
| CA7 | Uma tentativa de injeção de prompt não consegue fechar a tag de dados. | `tests/test_avaliador.py` |
| CA8 | Toda a suíte `pytest` roda sem rede e sem chave de API. | `pytest` |
| CA9 | Os arquivos de lista e critérios são apagados após a avaliação, e a pasta da correção é apagada ao concluir. | `tests/test_app.py` |

## 7. Requisitos não funcionais

- **Privacidade (LGPD):** somente dados pseudonimizados são enviados ao provedor externo. Os arquivos são retidos por no máximo 1 hora.
- **Reprodutibilidade:** temperatura 0; o modelo é registrado em `manifest.yaml` e aparece na página de resumo.
- **Transparência:** cada folha indica a origem da nota (IA, regra, professor, erro).
- **Desempenho:** até 4 chamadas paralelas à IA; uma lista de 20 folhas deve ser corrigida em poucos minutos.

## 8. Fora do escopo do MVP

OCR, outras linguagens além de C, execução do código com casos de teste, autenticação,
persistência em banco de dados e integração com o Moodle.

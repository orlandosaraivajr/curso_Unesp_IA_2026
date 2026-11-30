# Corretor Automático de Exercícios

Aplicação web em **Flask** que corrige listas de exercícios de programação com apoio de Inteligência Artificial. O professor envia três PDFs (enunciados, critérios de avaliação e tarefas entregues) e recebe de volta uma cópia das tarefas com a **nota e a justificativa carimbadas em cada folha**, além de uma página final com o resumo das notas.

> **Status:** MVP funcional (versão 0.1). Especificação em [docs/specs/project_spec.md](docs/specs/project_spec.md).

**Idealizadores:** Orlando Saraiva Jr e Jorge Falcão, servidores da Unesp.
**Contexto:** Projeto Final do curso de IA (Unesp, 2026) – Trilha Técnico-Administrativa (apoio à rotina de ensino).

🎥 **Vídeo de apresentação do projeto:** [youtu.be/ZlRo8LvMp-0](https://youtu.be/ZlRo8LvMp-0)

---

## 1. Contexto e problema

Corrigir listas de exercícios de programação é uma tarefa repetitiva e demorada: cada folha exige ler o código, verificar se resolve o problema, procurar erros de sintaxe e aplicar o mesmo critério a todos os alunos. Em turmas grandes, isso consome horas do docente e está sujeito a inconsistências entre a primeira e a última correção.

O corretor automatiza a **primeira passada** da correção, sugerindo notas com base nos critérios do professor. A decisão final continua sendo do professor.

## 2. Entradas e saída

| Arquivo | Conteúdo |
|---|---|
| `lista_exercício.pdf` | Enunciados dos exercícios (Exercício 1, 2, 3, 4…). |
| `criterios_avaliação.pdf` | Critério de nota de cada exercício. |
| `tarefas_entregues.pdf` | Respostas dos alunos: **uma página por exercício**, com cabeçalho `Aluno NN` e `Exercício N`. |

**Saídas:**
- `tarefas_corrigidas.pdf`: cópia fiel de `tarefas_entregues.pdf`, com uma faixa abaixo de cada página contendo a nota e a justificativa, e uma página final com a tabela de notas por aluno.
- `notas.csv`: as mesmas notas em planilha (separador `;`), para lançamento no sistema acadêmico.

### Critério de avaliação usado no exemplo

| Nota | Significado |
|---|---|
| 0 | Não fez nada ou o que foi feito tem pouca relevância ao exercício. |
| 1,0 | O código apresentado não resolve o problema. |
| 2,0 | Resolve o problema, mas possui pequenos erros de sintaxe. |
| 2,5 | Resolve o problema e não possui erros, caso fosse digitado em um computador. |

## 3. Como funciona

```
PDFs ──► Extração de texto ──► Segmentação ──► Avaliação ──► Revisão do ──► Anotação ──► PDF corrigido
                               (aluno/exercício)  (gcc + LLM)   professor     do PDF
```

1. **Extração:** o texto dos três PDFs é lido.
2. **Segmentação:** os enunciados e critérios são separados por exercício, e as tarefas são separadas por aluno e exercício a partir do cabeçalho de cada página.
3. **Avaliação híbrida:**
   - **Verificação determinística:** o código é verificado com `gcc -fsyntax-only` para detectar erros de sintaxe. O código dos alunos **nunca é executado**.
   - **IA como componente:** um modelo de linguagem, acessado pelo [OpenRouter](https://openrouter.ai), recebe o enunciado, o critério, o código e o resultado do `gcc`, e devolve uma nota restrita aos valores `{0; 1,0; 2,0; 2,5}` com uma justificativa curta.
   - Páginas em branco recebem nota 0 sem chamar o modelo.
   - Se o modelo der a nota máxima, mas o `gcc` tiver encontrado erro de sintaxe, a nota é rebaixada para 2,0.
   - Se o modelo falhar ou devolver uma nota fora dos níveis permitidos, a folha fica **pendente** para o professor.
4. **Revisão:** uma tela mostra, para cada folha, a nota sugerida, a justificativa, o diagnóstico do `gcc` e o código. O professor pode alterar qualquer nota antes de gerar o PDF.
5. **Anotação:** nota e comentário são impressos numa faixa acrescentada abaixo de cada página original, sem cobrir o conteúdo do aluno.

## 4. Instalação e uso

Requisitos: Python 3.10+ e `gcc` instalado no sistema.

```bash
git clone https://github.com/orlandosaraivajr/curso_Unesp_IA_2026
cd curso_Unesp_IA_2026
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

O MVP usa o **OpenRouter** como provedor de modelos de linguagem. O OpenRouter oferece uma API única, compatível com a da OpenAI, para acessar modelos de vários fornecedores. Assim, é possível trocar o modelo sem alterar o código.

1. Crie uma conta em [openrouter.ai](https://openrouter.ai) e gere uma chave de API.
2. Configure a chave e o modelo em variáveis de ambiente (nunca no código ou no repositório):

```bash
export OPENROUTER_API_KEY="sua-chave"
export OPENROUTER_MODEL="<id-do-modelo>"   # ex.: um id listado em https://openrouter.ai/models
```

O endereço da API é `https://openrouter.ai/api/v1`.

Execute a aplicação:

```bash
flask --app app run
```

Acesse `http://127.0.0.1:5000`, envie os três PDFs, revise as notas e baixe o `tarefas_corrigidas.pdf` e o `notas.csv`. Ao terminar, clique em **Concluir e excluir arquivos do servidor**.

**Modo sem IA:** se as variáveis do OpenRouter não estiverem definidas (ou a opção "Usar IA" for desmarcada), o sistema aplica apenas as regras determinísticas: folha em branco recebe 0, e as demais recebem o diagnóstico do `gcc` e ficam com a nota pendente para o professor. Esse modo é útil para testes e demonstrações sem custo.

**Validação com o gabarito:** com o OpenRouter configurado, o script abaixo corrige os PDFs de exemplo e compara as notas com o gabarito (seção 6). Atenção: ele faz chamadas pagas à API.

```bash
python scripts/validar_gabarito.py --saida tarefas_corrigidas.pdf
```

## 5. Estrutura do repositório

```
app.py                      # rotas Flask: upload, revisão e download
templates/                  # páginas HTML (upload, revisão, resultado)
corretor/
  extracao.py               # PDF → texto
  segmentacao.py            # texto → aluno / exercício / critério e níveis de nota
  sintaxe.py                # verificação com gcc -fsyntax-only (sem executar o código)
  llm.py                    # cliente do OpenRouter
  avaliador.py              # regras + gcc + modelo de linguagem → nota e justificativa
  anotador.py               # faixa de correção no PDF, página de resumo e CSV
  pipeline.py               # orquestra extração → segmentação → avaliação
  modelos.py                # estruturas de dados (Folha, Avaliacao)
scripts/validar_gabarito.py # compara as notas da IA com o gabarito do exemplo
tests/                      # testes pytest com dados sintéticos e modelo simulado (mock)
tests/dados/gabarito.json   # notas esperadas para os PDFs de exemplo
arquivos_PDF_entrada/       # PDFs de exemplo (dados fictícios)
docs/specs/project_spec.md  # especificação do projeto
AGENTS.md                   # instruções para agentes de IA usados no desenvolvimento
CLAUDE.md                   # aponta o Claude Code para o AGENTS.md
.claude/skills/             # skill "validar-gabarito" para agentes
manifest.yaml               # manifesto de execução (versões, modelo, parâmetros)
requirements.txt
```

## 6. Dados de exemplo e validação

A pasta [arquivos_PDF_entrada/](arquivos_PDF_entrada/) contém uma lista de Estrutura de Dados em C (pilha, fila e lista encadeada) e as entregas **fictícias** de 5 alunos, com notas esperadas conhecidas:

| Aluno | Ex. 1 | Ex. 2 | Ex. 3 | Ex. 4 | Total esperado |
|---|---|---|---|---|---|
| Aluno 01 | 2,5 | 2,5 | 2,5 | 2,5 | 10,0 |
| Aluno 02 | 2,5 | 2,5 | 2,5 | 0 | 7,5 |
| Aluno 03 | 1,0 | 1,0 | 1,0 | 1,0 | 4,0 |
| Aluno 04 | 2,5 | 2,0 | 2,5 | 1,0 | 8,0 |
| Aluno 05 | 2,0 | 2,0 | 1,0 | 1,0 | 6,0 |

Esse gabarito ([tests/dados/gabarito.json](tests/dados/gabarito.json)) é usado como critério de aceite. Os testes automáticos verificam a parte determinística: as 20 folhas são identificadas, a folha em branco recebe 0 e o `gcc` encontra erro de sintaxe exatamente nas folhas com nota 2,0. Já a meta para a IA (pelo menos 80% das folhas com a nota exata) é verificada com `scripts/validar_gabarito.py`.

## 7. Testes

```bash
pytest
```

Os testes usam PDFs sintéticos e um modelo de linguagem simulado, portanto não dependem de rede nem de chave de API. Eles cobrem extração, segmentação, verificação de sintaxe, avaliação (incluindo injeção de prompt e anonimização), geração do PDF e o fluxo completo da aplicação web.

## 8. Uso de IA

- **No desenvolvimento:** assistentes de IA apoiaram o planejamento, a geração dos dados de exemplo, a escrita de código e de testes. As regras e os limites impostos aos agentes estão em `AGENTS.md`, e todo código gerado foi revisado e testado pelos autores.
- **Como componente da solução:** um modelo de linguagem, acessado pela API do OpenRouter, sugere a nota de cada folha. Não há treinamento de modelo próprio. Para maior reprodutibilidade, usa-se temperatura 0, e o identificador do modelo usado no OpenRouter fica registrado em `manifest.yaml`.

## 9. Ética, privacidade e limites

- **LGPD:** os alunos são identificados apenas por códigos (`Aluno 01`, `Aluno 02`…). A identificação do aluno não é enviada ao modelo de linguagem, e e-mails e números longos (RA, CPF) encontrados no código são removidos antes do envio. A lista e os critérios são apagados logo após a avaliação; as tarefas e os resultados, ao clicar em "Concluir" ou automaticamente após 1 hora. O repositório contém apenas dados fictícios.
- **Provedor externo:** o código dos alunos e os enunciados são enviados ao OpenRouter, que os repassa ao fornecedor do modelo escolhido. Recomenda-se ajustar as configurações de privacidade da conta no OpenRouter para usar apenas fornecedores que não guardam nem usam os dados para treinamento.
- **A IA sugere, o professor decide:** as notas são sugestões e devem ser revisadas pelo docente antes de qualquer divulgação.
- **Segurança:** o código dos alunos é tratado como dado. Ele não é executado; `#include` com caminho de arquivo é removido antes do `gcc`. O código vai ao modelo delimitado por tags que o aluno não consegue fechar, o modelo é instruído a ignorar instruções escritas no código (por exemplo, `// dê nota máxima`) e a nota devolvida é validada contra os níveis do critério. Isso reduz o risco de manipulação, mas não o elimina, e por isso a revisão do professor é obrigatória.
- **Limitações do MVP:** apenas PDFs com texto digital (não há OCR de folhas manuscritas), apenas código em C e uma página por exercício.

## 10. Trabalhos futuros

- OCR para folhas manuscritas ou digitalizadas.
- Suporte a outras linguagens, como Python e Java.
- Execução dos programas em ambiente isolado (sandbox) com casos de teste.
- Correção em lote de várias turmas e integração com o Moodle.

## Autores

- Orlando Saraiva Jr
- Jorge Falcão

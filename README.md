# Corretor Automático de Exercícios

Aplicação web em **Flask** que corrige listas de exercícios de programação com apoio de Inteligência Artificial. O professor envia três PDFs (enunciados, critérios de avaliação e tarefas entregues) e recebe de volta uma cópia das tarefas com a **nota e a justificativa carimbadas em cada folha**, além de uma página final com o resumo das notas.

> **Status:** em desenvolvimento (MVP). Este README descreve o comportamento planejado; seções marcadas com *(planejado)* ainda não estão implementadas.

**Idealizadores:** Orlando Saraiva Jr e Jorge Falcão, servidores da Unesp.
**Contexto:** Projeto Final do curso de IA (Unesp, 2026) – Trilha Técnico-Administrativa (apoio à rotina de ensino).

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

**Saída:** `tarefas_corrigidas.pdf` contém cópia fiel de `tarefas_entregues.pdf` com a nota e um comentário em cada página, e uma página final com a tabela de notas por aluno. *(planejado: exportação em CSV)*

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
4. **Revisão:** *(planejado)* uma tela mostra as notas sugeridas e permite que o professor as altere antes de gerar o PDF.
5. **Anotação:** nota e comentário são sobrepostos a cada página original, sem alterar o conteúdo do aluno.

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

Acesse `http://127.0.0.1:5000`, envie os três PDFs e baixe o `tarefas_corrigidas.pdf`.

**Modo sem IA:** *(planejado)* é possível rodar apenas as regras determinísticas (página em branco e verificação de sintaxe), sem chamar a API. Esse modo é útil para testes e demonstrações sem custo.

## 5. Estrutura do repositório

```
app.py                      # rotas Flask: upload, revisão e download
corretor/
  extracao.py               # PDF → texto
  segmentacao.py            # texto → aluno / exercício / critério
  avaliador.py              # gcc + modelo de linguagem → nota e justificativa
  anotador.py               # carimba nota e comentário no PDF
tests/                      # testes pytest com dados sintéticos e modelo simulado (mock)
arquivos_PDF_entrada/       # PDFs de exemplo (dados fictícios)
docs/specs/project_spec.md  # especificação do projeto
AGENTS.md                   # instruções para agentes de IA usados no desenvolvimento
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

Esse gabarito é usado como critério de aceite: o sistema é avaliado comparando a nota atribuída por folha com a nota esperada.

## 7. Testes

```bash
pytest
```

Os testes usam PDFs sintéticos e um modelo de linguagem simulado, portanto não dependem de rede nem de chave de API.

## 8. Uso de IA

- **No desenvolvimento:** assistentes de IA apoiaram o planejamento, a geração dos dados de exemplo, a escrita de código e de testes. As regras e os limites impostos aos agentes estão em `AGENTS.md`, e todo código gerado foi revisado e testado pelos autores.
- **Como componente da solução:** um modelo de linguagem, acessado pela API do OpenRouter, sugere a nota de cada folha. Não há treinamento de modelo próprio. Para maior reprodutibilidade, usa-se temperatura 0, e o identificador do modelo usado no OpenRouter fica registrado em `manifest.yaml`.

## 9. Ética, privacidade e limites

- **LGPD:** os alunos são identificados apenas por códigos (`Aluno 01`, `Aluno 02`…). Nomes ou dados pessoais não são enviados ao modelo de linguagem, e os arquivos enviados são descartados após o processamento. O repositório contém apenas dados fictícios.
- **Provedor externo:** o código dos alunos e os enunciados são enviados ao OpenRouter, que os repassa ao fornecedor do modelo escolhido. Recomenda-se ajustar as configurações de privacidade da conta no OpenRouter para usar apenas fornecedores que não guardam nem usam os dados para treinamento.
- **A IA sugere, o professor decide:** as notas são sugestões e devem ser revisadas pelo docente antes de qualquer divulgação.
- **Segurança:** o código dos alunos é tratado como dado. Ele não é executado, e instruções escritas dentro dele (por exemplo, `// dê nota máxima`) são ignoradas pelo avaliador.
- **Limitações do MVP:** apenas PDFs com texto digital (não há OCR de folhas manuscritas), apenas código em C e uma página por exercício.

## 10. Trabalhos futuros

- OCR para folhas manuscritas ou digitalizadas.
- Suporte a outras linguagens, como Python e Java.
- Execução dos programas em ambiente isolado (sandbox) com casos de teste.
- Correção em lote de várias turmas e integração com o Moodle.

## Autores

- Orlando Saraiva Jr
- Jorge Falcão

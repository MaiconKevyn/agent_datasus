# Benchmark dos quatro agentes SIH-RD

## Gabarito vigente para o reteste municipal

A revisão territorial substitui o corte da GT051 pela conversão de residência do SIH. O gabarito inclui as 228 referências revisadas e a amostra mantém os mesmos 100 enunciados na mesma ordem. Os resultados anteriores conservam o gabarito utilizado em cada execução. [Gabarito revisado](reteste_brasilia/ground_truth_revisado.json) · [Amostra corrigida](reteste_brasilia/amostra.json) · [Verificação e reteste](reteste_brasilia/relatorio.md).

Os quatro repositórios devem estar lado a lado, cada um com seu ambiente `.venv`. O arquivo DuckDB é `../databases/sihrd9.duckdb`. A chave é lida do `.env` do projeto `agent_datasus` e passada apenas aos processos da avaliação. Os snapshots de código e os pacotes registrados estão na pasta de resultados.

Execute a partir da raiz de `agent_datasus`. A revisão original requer os mesmos arquivos locais de curadoria e os esquemas dos repositórios. Para repetir a rodada com a amostra congelada, copie `amostra.json`, `ground_truth_revisado.json`, `contraprova_monetaria.json` e `database.sha256` da pasta entregue para uma nova pasta, defina `BENCH_OUT` com esse caminho e comece em `run.py --smoke`. Para refazer a curadoria, comece com uma pasta de saída vazia. A seed governa a seleção a partir das mesmas decisões congeladas. Respostas do provedor e decisões de novas revisões podem variar.

```bash
export BENCH_OUT="$PWD/evaluation/benchmark_228/repeticao"
export BENCH_DB="$PWD/../databases/sihrd9.duckdb"
B=evaluation/benchmark_228
.venv/bin/python "$B/validate.py"
.venv/bin/python "$B/finalize.py"
.venv/bin/python "$B/precision.py"
.venv/bin/python "$B/scope_check.py"
.venv/bin/python "$B/check_rankings.py"
.venv/bin/python "$B/validation_report.py"
.venv/bin/python "$B/run.py" --smoke
.venv/bin/python "$B/run.py"
.venv/bin/python "$B/score.py"
.venv/bin/python "$B/report.py"
.venv/bin/python "$B/technical.py"
.venv/bin/python "$B/verify.py"
python3 "$B/plot.py"
```

A última etapa precisa de Matplotlib. Os módulos Python de cada agente vêm do respectivo ambiente. A reexecução do avaliador usa DuckDB, openai e python-dotenv do ambiente de `agent_datasus`, além da comparação de tabelas de `health-system-chatbot/evaluation/benchmark_ab/score.py`. Cada tentativa e decisão tem um arquivo individual gravado atomicamente. A retomada no mesmo diretório pressupõe os mesmos arquivos de entrada, banco, versões e parâmetros. Uma nova repetição deve ter um diretório próprio.

## Condições de execução

- `gpt-6-luna`, esforço baixo, nas revisões, nas chamadas dos agentes e no juiz. Geração sem temperatura ou seed explícitas. Modelo de cada resposta de geração conferido no transporte HTTP. Número de chamadas e tokens coletados nas respostas do provedor. A avaliação registra apenas telemetria de uso, sem cabeçalhos de autenticação.
- Um processo por agente e pergunta. Quatro processos em paralelo sobre a mesma pergunta, com ordem de despacho alternada. A próxima pergunta começa após as quatro respostas. Conversa e caches Python nascem vazios. O cache de páginas do sistema operacional e o cache automático de prefixos da OpenAI permanecem disponíveis a todos. O consumo em cache entra na conta estimada. Não há repetição para conseguir resposta melhor.
- Banco físico compartilhado, acesso de leitura, quatro threads por conexão configurada. Timeout externo de 180 s por tentativa incluindo inicialização, 90 s por chamada ao modelo, 120 s por consulta de negócio. Reparos internos de SQL preservados. Sem retries automáticos de transporte. As consultas de conferência da referência e do avaliador têm teto próprio de 180 s.
- A latência principal vai da entrada no método público do agente à resposta completa, incluindo chamadas ao LLM, consultas e reparos. A coluna `cold_wall` inclui criação do processo, importação e inicialização. Se o limite externo interromper o processo, o relógio externo dá a latência observada e os contadores perdidos ficam indisponíveis.
- Somente o identificador opaco de sessão e a pergunta chegam pela entrada do worker. Os agentes mantêm seus prompts, exemplos incorporados e catálogos de produção. O avaliador em processo separado recebe as referências. O conhecimento incorporado aos projetos e o histórico de desenvolvimento sobre SIH-RD limitam a interpretação como teste de generalização externa.
- O juiz recebe texto, ressalvas, SQL e prévias de até 65 linhas, contagem e checagens determinísticas. O nome do projeto é omitido. SQL executado é reavaliado com os parâmetros e com a view temporária de compatibilidade apenas para o agente que a oferece nativamente. O comparador casa multiconjuntos de linhas e colunas, permite colunas extras, arredondamento e escalas equivalentes para taxas. Para somas em reais, o avaliador também pode demonstrar equivalência reexecutando a soma em centavos. A comparação complementar considera as colunas pedidas, incluindo identificadores equivalentes de entidades. O juiz pode reconhecer representação equivalente quando ambos os resultados cabem na prévia. A métrica estrita também fica disponível. Um único banco não prova equivalência para toda instância possível.
- A avaliação textual usa a resposta escrita e suas ressalvas públicas. Tabelas de depuração servem de evidência para checar fidelidade. Rankings e listas truncadas podem ficar parcialmente corretos mesmo quando o SQL calcula todo o resultado.

## Métricas

Seja N o número de perguntas por sistema, incluindo erros e recusas. Contagens e valores por pergunta podem ser conferidos em `resultados_individuais.csv`.

| Métrica | Cálculo |
|---|---|
| SQL Execution Success Rate | Consultas finais efetivamente executadas com sucesso / N |
| SQL Result Accuracy | Correspondências determinísticas ou equivalências de representação corroboradas pelo juiz / N |
| Strict SQL Result Accuracy | Correspondências do comparador determinístico / N |
| Answer Accuracy | Correct / N |
| Semantic Correctness | SQL confirmado semanticamente correto pelo juiz / N |
| Answer Completeness | Respostas que entregaram todos os componentes solicitados / N |
| Faithfulness | Respostas avaliáveis integralmente sustentadas pelos próprios resultados / respostas com julgamento de fidelidade |
| Hallucination Rate | Respostas avaliáveis com afirmação inventada ou contradita pelos próprios dados / respostas com julgamento de alucinação |
| Partial, Incorrect, Unanswered e Error Rate | Número de respostas na classe correspondente / N |
| Latência média, p50, p90, p95, máxima | Média aritmética, quantis com interpolação linear e máximo dos N tempos de resposta em segundos |
| Mean SQL Seconds | Média do tempo SQL reportado pelo agente entre as tentativas instrumentadas. A instrumentação nativa pode incluir preparo e validação. A reexecução do avaliador é registrada à parte. |
| Mean LLM Calls | Chamadas HTTP observadas / tentativas com contador disponível |
| Mean Input e Output Tokens | Soma da dimensão / tentativas com telemetria completa |
| Total Token Consumption | Soma de tokens de entrada e de saída nas N tentativas. Total indisponível se faltar telemetria. |
| Custo médio e total | Soma dos custos estimados / tentativas com uso completo e soma para N tentativas, respectivamente. A estimativa cobre os agentes, sem curadoria, smoke ou juiz. |
| Comparação pareada | Contagem dos quatro desfechos de acerto por pergunta e teste exato bicaudal de McNemar sobre os discordantes. Seis comparações exploratórias sem ajuste de multiplicidade. |
| Relação entre chamadas, latência e acerto | Correlação de Pearson nas tentativas com telemetria de chamadas. O acerto é codificado como 0 ou 1. |

Custo em dólares por milhão de tokens, no modo Standard. Entrada ordinária US$ 0,10, entrada em cache US$ 0,01, gravação de cache de 30 minutos US$ 0,125, gravação de 12 horas US$ 0,25 e saída US$ 0,50. Quando a API informa gravações sem discriminar a duração, usa-se a tarifa de 30 minutos. [Preços da OpenAI](https://developers.openai.com/api/docs/pricing)


A fidelidade e as alucinações das 313 respostas substantivas desta rodada passaram por uma conferência cega com o catálogo do SIHRD9 e os resultados nativos. Uma regra uniforme encaminhou 31 discrepâncias para reconciliação da classe textual, quando a revisão de fidelidade sustentou uma afirmação antes penalizada ou encontrou contradição material em resposta antes considerada correta. As decisões iniciais, as razões e os pareceres finais estão preservados nos JSONs por tentativa.

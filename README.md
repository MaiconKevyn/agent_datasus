# Consulta DATASUS

Chat local em português para explorar internações por AIH, registros de procedimentos, indicadores municipais e cadastros de referência. A resposta inclui a unidade de análise, os filtros, a tabela de resultados e o SQL com seus parâmetros. Consultas temporais também mostram o período disponível.

## Iniciar

Requisitos verificados em macOS com Python 3.14. O processo precisa de acesso de leitura ao DuckDB com o esquema documentado e de acesso à API da OpenAI.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
# Somente em uma instalação nova, copie o modelo se ainda não houver .env
test -f .env || cp .env.example .env
.venv/bin/python -m datasus.cid10
.venv/bin/python -m uvicorn datasus.api:app --host 127.0.0.1 --port 8765 --no-access-log
```

Preencha o arquivo de ambiente antes de iniciar em uma instalação nova. Abra [o chat local](http://127.0.0.1:8765). Use Enter para enviar e Shift+Enter para quebrar a linha. A opção **Nova conversa** limpa o contexto da aba. Para instalar apenas as dependências da aplicação, use `requirements.txt`.

| Variável | Uso |
|---|---|
| DATABASE_PATH | Arquivo DuckDB existente. Caminhos relativos são resolvidos a partir do diretório do .env. |
| OPENAI_API_KEY | Credencial da API da OpenAI para a consulta de planejamento. |
| SQL_MODEL | Modelo OpenAI de planejamento com saída estruturada. |
| CHAT_ENGINE | `text_to_sql` (piloto padrão) ou `catalogo` (planejador anterior). Reinicie a aplicação após trocar. |
| ANSWER_MODEL | Opcional para síntese no piloto. Usa SQL_MODEL quando vazio. Resultados escalares simples são formatados em Python. |

## Fazer uma pergunta

O chat usa a data de Brasília no momento da pergunta. “Últimos 5 anos” inclui o ano atual e os quatro anteriores. “Últimos 5 anos completos” termina em dezembro do ano passado. Quando o extrato cobre apenas parte do intervalo anual, a resposta indica os anos disponíveis.

Experimente “Qual foi a permanência média das AIHs por ano de entrada?” e depois “E apenas para residentes do Paraná?”. Expanda **Resultado e SQL** para inspecionar os grupos, a ordem das colunas e os parâmetros posicionais. Uma pergunta como “Quantas internações houve no Paraná?” pede a definição de residência ou local do hospital.

A API recebe `POST /api/chat` com `{"pergunta":"Quantas internações por AIH constam na base inteira?"}`. Para continuar, envie o identificador `turno` da resposta anterior no corpo da próxima mensagem. `GET /api/status` mostra o modelo e os anos com dados. O contrato interativo fica em [/docs](http://127.0.0.1:8765/docs).

## Motor de consultas do piloto

O motor está em `datasus/text_to_sql/`. A aplicação importa o código deste repositório e lê o dicionário SIHRD9 distribuído com ele. O piloto requer o DuckDB e a chave OpenAI configurados acima. O endpoint `GET /api/status` informa o motor ativo.

O chat busca termos nas dimensões locais, envia a pergunta e até três turnos analíticos ao modelo e recebe SQL estruturado ou um pedido de esclarecimento. O DuckDB valida a instrução SELECT e executa a consulta em um cursor próprio, com prazo e acesso externo bloqueado. O motor pode corrigir SQL inválido até duas vezes. A API devolve o SQL executado, os dados e as suposições pela interface habitual.

Para respostas narrativas, o modelo de síntese recebe o SQL e uma amostra de até 50 linhas do resultado. Chamadas ao provedor usam `store=False`. Respostas escalares simples usam o valor retornado diretamente pelo banco. Pedidos ambíguos de geografia geram as opções de residência e de hospital antes da consulta. Cada identificador `turno` mantém o contexto da respectiva conversa.

## Motor de catálogo (`CHAT_ENGINE=catalogo`)

1. `config.py` lê o .env sem exportar credenciais para o navegador. `database.py` abre o DuckDB em modo somente leitura e carrega uma vez os anos disponíveis e o índice local de municípios homônimos. A mesma conexão verifica se todos os desfechos de óbito estão preenchidos para informar corretamente o denominador ao planejador.
2. `planner.py` envia ao modelo a pergunta, o vocabulário de análise, as correspondências encontradas no dicionário de CID e até três turnos de contexto. Retorna uma decisão estruturada de consultar, esclarecer, indicar falta de cobertura ou explicar insuficiência. O repositório de avaliação não é lido pela aplicação.
3. `catalog.py` define medidas, unidades, campos e junções revisados. `plan.py` valida compatibilidade de fonte, operadores, tipos, agrupamentos, limites e ordenação. O modelo escolhe elementos do catálogo e o compilador produz o SQL parametrizado. Isso permite controlar a granularidade e restringir a linguagem à análise suportada.
4. `database.py` exige exatamente uma instrução SELECT via parser do DuckDB. Os nomes e expressões vêm exclusivamente do catálogo. Valores são associados a parâmetros. A conexão bloqueia acesso externo, abre o arquivo em modo somente leitura, usa até quatro threads e configura 2 GB de memória para o mecanismo. Consultas comuns têm prazo de 15 segundos. A deduplicação de grandes tabelas por faixas disjuntas de AIH dispõe de 120 segundos. O DuckDB pode usar até 2 GB em uma pasta temporária privada, removida ao fechar a conexão. A interface nunca aceita SQL livre.
5. `render.py` utiliza diretamente as colunas retornadas e o plano validado. Faz distinção entre população vazia, zero observado e população com medida nula. Respostas agrupadas apresentam todas as linhas retornadas, até o limite configurado (30.000 por padrão), com aviso de truncamento. A interface pagina a tabela em blocos de 50 linhas. O limite de linhas é aplicado após agregações, janelas e ordenação. O compilador também suporta diferenças entre períodos, comparação com uma população de referência, médias móveis, quantis e interseção de rankings. Um grupo com valor nulo permanece identificável. Junções e filtros têm suas unidades documentadas no [perfil da base](docs/base.md).
6. `service.py` permite uma correção de plano inválido. Falha de credencial, indisponibilidade de modelo, limite da API, timeout e falha de banco produzem erro técnico. O SDK tem timeout configurado em 35 s e retries automáticos desativados. O identificador de conversa aponta para contexto em memória, com validade de uma hora e até 256 turnos armazenados no processo. Um reinício ou a expiração devolve HTTP 409 ao continuar uma conversa antiga.
7. `api.py` serve FastAPI e a interface HTML/CSS/JavaScript no mesmo endereço. Não é necessário Node, um servidor de frontend nem um framework de agentes. O fluxo tem uma decisão principal, uma ferramenta de banco e um limite explícito de reparo.

As linhas do resultado analítico são renderizadas como texto. O planejador recebe os termos e códigos do dicionário que correspondem à pergunta. O conteúdo que o usuário digita é enviado à OpenAI. A chamada usa `store=False`. Esta aplicação foi projetada para uma pessoa em loopback. A disponibilização em rede exigiria controles adicionais de autenticação e acesso.

## Testar e reproduzir a avaliação

Com o ambiente configurado, execute na raiz:

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m evaluation.profile
.venv/bin/python -m evaluation.run referencias
# Com a API já iniciada em outro terminal
.venv/bin/python -m evaluation.run dev --saida /tmp/datasus-dev.json
.venv/bin/python -m evaluation.run final --saida /tmp/datasus-final.json
```

A geração das referências e do perfil só consulta o banco. As rodadas dev/final fazem chamadas reais e faturáveis ao modelo configurado. A avaliação confere o SHA-256 integral do arquivo de 30,8 GB e executa as perguntas em série pela API. O tempo de identificação do banco fica fora da latência por pergunta. Para medir a mesma versão use o arquivo identificado nas [referências](evaluation/referencias.json). Veja o [relatório de avaliação](evaluation/RELATORIO.md) para resultados, erros e critérios de revisão.

## Limites de interpretação

A contagem padrão é de AIHs. Pessoas únicas, reinternações vinculadas a uma pessoa, prescrições, ajustes causais, recomendações clínicas e estimativas de risco individual excedem o escopo. O catálogo oferece as medidas e dimensões descritas no código. Pedidos não representáveis exigem esclarecimento ou indicação da limitação. A associação correta entre uma paráfrase e o catálogo depende do modelo e pode falhar mesmo que o SQL execute.

### Contraprova e demonstração no navegador

```sh
.venv/bin/python -m evaluation.run reserva --saida /tmp/datasus-reserva.json
.venv/bin/python -m evaluation.audit /tmp/datasus-reserva.json --saida /tmp/datasus-auditoria.json
# Opcional, com Chrome instalado
.venv/bin/python -m pip install playwright==1.65.2
.venv/bin/python -m evaluation.ui_smoke --canal chrome
```

O teste de navegador abre a interface, envia duas perguntas encadeadas, compara os totais com contagens independentes no banco, expande o SQL e verifica o layout móvel e o reinício da conversa. [Captura da consulta no Chrome](docs/chat.png).

O chat apresenta o nome dos diagnósticos ao lado dos códigos CID no texto e na tabela. O comando `python -m datasus.cid10` instala o dicionário em português. Também aceita `--arquivo` com uma cópia do ZIP oficial. Sem o arquivo, o chat usa o rótulo abreviado do banco e informa sua origem. [Dicionário e cobertura](docs/base.md#nomes-dos-diagnósticos).

Quando o município ou a UF admite dois recortes, o chat oferece **Local de residência** e **Local do hospital**. Você pode clicar ou digitar 1 ou 2. Uma confirmação como “sim” mantém as opções à vista. Ao mudar o agrupamento da mesma medida, o chat leva em conta a população escolhida. Um pedido explícito de alcance nacional altera o recorte.

Os testes focados de comparação anual, esclarecimento e ranking de diagnósticos têm seus comandos e resultados no [relatório do F04 e dos seguimentos](evaluation/F04.md).

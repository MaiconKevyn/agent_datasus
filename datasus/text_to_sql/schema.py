from typing import Any

SQL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["answerable", "esclarecer_geografia", "reasoning", "sql", "assumptions", "refusal", "escalar", "precisao_decimal"],
    "properties": {
        "esclarecer_geografia": {
            "type": "boolean",
            "description": "Verdadeiro quando falta escolher residência ou local da internação para uma consulta possível. Nesse caso deixe sql vazio e answerable=false.",
        },
        "answerable": {
            "type": "boolean",
            "description": "A pergunta pode ser respondida com as tabelas disponíveis?",
        },
        "reasoning": {
            "type": "string",
            "description": "Raciocínio curto: tabelas, filtros e regras críticas aplicadas.",
        },
        "sql": {
            "type": "string",
            "description": "A query SELECT em DuckDB. String vazia se answerable=false.",
        },
        "assumptions": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Interpretações assumidas que o usuário deveria conferir.",
        },
        "refusal": {
            "type": "string",
            "description": "Se answerable=false, explique o que falta na base. Senão, vazio.",
        },
        "precisao_decimal": {
            "type": "array",
            "description": "Precisão de apresentação pedida pelo usuário, inclusive em seguimentos. "
                           "Use o alias exato de cada medida afetada e o número de casas decimais. "
                           "Use [] se não houver pedido. Preserve identificadores e colunas de agrupamento.",
            "items": {
                "type": "object", "additionalProperties": False, "required": ["coluna", "casas"],
                "properties": {
                    "coluna": {"type": "string"},
                    "casas": {"type": "integer", "minimum": 0, "maximum": 100},
                },
            },
        },
        "escalar": {
            "description": "Use null para análises, explicações, comparações narrativas, gráficos, tabelas ou pedidos compostos. Para pedido inteiramente respondido por um único número, declare a coluna, a unidade do número retornado e um rótulo curto em português com medida, período e recortes, distinguindo residência e atendimento. Nunca antecipe o valor. Se houver ressalvas, registre em assumptions.",
            "anyOf": [{"type": "null"}, {
                "type": "object", "additionalProperties": False,
                "required": ["coluna", "rotulo", "unidade"],
                "properties": {
                    "coluna": {"type": "string", "description": "Alias exato do SELECT."},
                    "rotulo": {"type": "string"},
                    "unidade": {"type": "string", "enum": ["contagem", "reais", "percentual_0_100", "pontos_percentuais", "dias", "anos", "outra_no_rotulo"]},
                },
            }],
        },
    },
}

SQL_SCHEMA_COM_HISTORICO: dict[str, Any] = {
    **SQL_SCHEMA,
    "required": [*SQL_SCHEMA["required"], "continuidade"],
    "properties": {
        **SQL_SCHEMA["properties"],
        "continuidade": {
            "type": "object",
            "additionalProperties": False,
            "required": ["tipo", "herdado", "descartado"],
            "properties": {
                "tipo": {
                    "type": "string",
                    "enum": ["acompanhamento", "nova"],
                    "description": (
                        "'acompanhamento' se esta pergunta continua a anterior e você "
                        "partiu do SQL dela; 'nova' se é outro assunto e você começou "
                        "do zero."
                    ),
                },
                "herdado": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Cada recorte da pergunta anterior que você MANTEVE, em português "
                        "e com a coluna: \"filtro de covid: DIAG_PRINC = 'B342'\". "
                        "Vazio quando tipo='nova'."
                    ),
                },
                "descartado": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Cada recorte da pergunta anterior que você NÃO manteve, e por quê. "
                        "É o campo mais importante: um filtro descartado em silêncio é "
                        "como uma resposta sobre outro assunto passa por resposta certa."
                    ),
                },
            },
        },
    },
}

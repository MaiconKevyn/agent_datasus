"""Diagnóstico da rodada em que só a resolução prévia de CID foi alterada."""
import csv
import json
from pathlib import Path

out = Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text())

operations = {}
def group(ids, capability):
    for n in ids.split():
        operations[f"GT{int(n):03}"] = capability

group("019 027 067 089 106 107 114", "Distinguir código e descrição da especialidade do leito na AIH; manter a dimensão CNES exclusiva dos cadastros. Conferir UTI, município e denominador quando solicitados.")
group("033 050 057 063 064 151 156 157", "Validar IDADE contra o perfil de unidades do SIHRD9 e expor idade, filtros inclusivos e agregações; GT063 requer 130 linhas.")
group("043", "Pesquisar presença em todos os campos de CID secundário e excluir marcadores de ausência.")
group("047 105", "Representar mês civil ou dia da semana na data de admissão. Para o capítulo respiratório, resolver o rótulo ou os CIDs do capítulo.")
group("051 077", "Preservar a identidade da residência e, quando pedido, mapear as regiões administrativas a Brasília; fornecer resultados extensos por páginas.")
group("054 100 110 152 159 187", "Expor o campo monetário correto e a operação pedida, tratar nulos e somar valores nominais em centavos.")
group("066 069 087 174 180 186", "Entregar todos os grupos pedidos e conferir total de linhas e dicionários usados para os rótulos.")
group("068 081 227", "Contar AIHs distintas por procedimento, dimensionar a deduplicação e fazer o ranking dentro do grupo quando pedido.")
group("078 197 213 225", "Definir faixas de idade contíguas e aplicar a métrica e as dimensões adicionais, mantendo código CID e denominador.")
group("111 118", "Avaliar ausência de eventos no hospital depois de agrupar todas as internações; decidir sobre os hospitais, não sobre linhas isoladas.")
group("113 205", "Comparar a taxa de cada município elegível à taxa ponderada de todo o estado, com denominadores distintos.")
group("115 132 209 210 221", "Aplicar o mínimo de volume por grupo, quando pedido; classificar por partição; preservar empates, rótulos e o recorte solicitado.")
group("116 127", "Comparar dois intervalos anuais por chave, computar a diferença e aplicar elegibilidade no primeiro período.")
group("121", "Classificar a mesma população municipal por dois critérios, aplicar os desempates e fazer a interseção.")
group("126 216", "Executar uma segunda etapa após agregação; quartis sobre volumes hospitalares ou janela móvel sobre taxas anuais.")
group("129", "Disponibilizar a lista completa de CIDs distintos de AIHs com óbito com paginação/exportação verificável.")
group("161 165 189 190", "Usar a fonte cadastral ou o indicador municipal informado, preservando ano, chave municipal, unidade e agregação solicitada.")
group("168 178 211", "Calcular percentuais com o denominador da população filtrada ou de cada ano; entregar rótulos, contagens e percentuais conforme pedido.")
group("171 183 185 188 192", "Ligar o campo do fato à dimensão de complexidade, UTI, região de residência ou vínculo pertinente, incluindo as categorias exigidas.")
group("230", "Calcular o valor por dia-calendário inclusivo de cada AIH antes de obter a média por leito e desfecho.")
records = []
for p in sorted((out/"scores/agent_datasus").glob("*.json")):
    j=read(p)
    if j["label"] == "Correct":
        continue
    a=read(out/"attempts/agent_datasus"/p.name)
    g=next(x for x in read(out/"amostra.json")["items"] if x["id"]==p.stem)
    records.append(dict(id=p.stem,classe=j["label"],pergunta=a["question"],resposta=a["answer"],diagnostico_observado=j["reason"],
                        operacao_a_validar=operations[p.stem],sql_executado=a["sql"],sql_referencia=g["sql"],
                        linhas_referencia=len(g["expected"]["rows"])))
with (out/"auditoria_falhas.csv").open("w",encoding="utf-8-sig",newline="") as file:
    w=csv.DictWriter(file,list(records[0])); w.writeheader(); w.writerows(records)

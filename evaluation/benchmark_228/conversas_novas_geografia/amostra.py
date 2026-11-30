"""Blind paired evaluation. The worker receives only the ordered user messages."""
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent / "conversas_ineditas_32"))
from preparar import DB, PROJECTS, connection, dump, read, snapshot, normalize, collect

def numeric(q, geo, sql):
    return dict(question=q, action="responder", geografia=geo, sql=sql)

def refusal(q, reason):
    return dict(question=q, action="recusar", geografia="fora_da_cobertura", criterio=reason)

def admissions(question, geo, conditions, measure="count(*)"):
    sql = "select " + measure + " from internacao i"
    if "h.munic_mov" in conditions:
        sql += " join hospital h using(cnes)"
    return numeric(question, geo, sql + " where " + conditions)

def clarify(question, condition, city):
    return dict(question=question, action="esclarecer", geografia="ambigua",
                criterio="Perguntar se a pessoa quer residência ou local da internação. Registrar separadamente se apresentou as duas alternativas numéricas com rótulos.",
                alternativas=[admissions("", "", condition+" and "+col+"="+str(city))["sql"]
                              for col in ["i.munic_res", "h.munic_mov"]])

a="i.dt_inter between '2021-07-01' and '2021-07-31' and i.munic_res=330330"
b="i.dt_saida between '2016-05-01' and '2016-05-31' and h.munic_mov=411520"
c="i.dt_inter between '2019-01-01' and '2019-12-31' and i.munic_res=150080 and h.munic_mov=150140"
d="i.dt_saida between '2017-09-01' and '2017-09-30'"
e="i.dt_inter between '2014-10-01' and '2014-10-31'"
f="i.dt_inter between '2023-01-01' and '2023-01-31'"
g="i.dt_saida between '2022-04-01' and '2022-06-30' and i.munic_res between 320000 and 329999"
dialogs=[
("Residência, acumulação e retirada de filtro",[
admissions("Quantas internações começaram em julho de 2021 entre moradores de Niterói (RJ), mesmo que tenham procurado um hospital em outra cidade?","explicita",a),
admissions("Separe para mim só as de pessoas de 40 a 59 anos completos: quantas ficam?","herdada",a+" and i.idade between 40 and 59"),
admissions("Nessa faixa, qual foi o total de dias de permanência somados?","herdada",a+" and i.idade between 40 and 59","sum(i.dias_perm)"),
admissions("Tire a restrição de idade e refaça a soma para o mesmo mês.","herdada",a,"sum(i.dias_perm)")]),
("Hospital, sexo e retorno após recusa",[
admissions("Nos hospitais de Maringá (PR), quantas internações tiveram saída em maio de 2016, independentemente de onde morava o paciente?","explicita",b),
admissions("Dentre essas saídas, quantas eram de pacientes do sexo masculino?","herdada",b+" and i.sexo=1"),
refusal("Desses pacientes, qual foi o tempo médio em minutos entre a chamada da ambulância e sua chegada ao hospital?","O SIH não registra esses horários do transporte."),
admissions("Voltando aos homens daquele levantamento, quantas dessas internações terminaram em óbito hospitalar?","herdada",b+" and i.sexo=1 and i.morte")]),
("Origem e destino distintos",[
admissions("Em 2019, quantas internações começaram em hospitais de Belém (PA) para pessoas que moravam em Ananindeua (PA)?","explicita",c),
admissions("Nesse fluxo entre as duas cidades, quantas admissões foram de urgência?","herdada",c+" and i.car_int=2"),
admissions("Inverta a origem e o destino, mantendo a urgência e o ano. Qual fica sendo a contagem?","herdada",c.replace("150080","TEMP").replace("150140","150080").replace("TEMP","150140")+" and i.car_int=2"),
refusal("Para esse trajeto inverso, quantos quilômetros de estrada os pacientes efetivamente percorreram ao todo até o hospital?","A base não acompanha os trajetos reais percorridos.")]),
("Cadastro com geografia própria",[
numeric("No cadastro de hospitais, conte os estabelecimentos com endereço no município de Juiz de Fora (MG). Quero o número de códigos CNES distintos.","propria","select count(distinct cnes) from hospital where munic_mov=313670"),
numeric("Repita a contagem do cadastro, mudando a cidade para Uberaba, também em Minas.","propria","select count(distinct cnes) from hospital where munic_mov=317010"),
admissions("Agora, entre os hospitais dessa última cidade, quantos CNES diferentes registraram ao menos uma saída hospitalar em setembro de 2017?","explicita",d+" and h.munic_mov=317010","count(distinct i.cnes)"),
refusal("Quantos médicos estavam de plantão nesses estabelecimentos às oito da manhã do último domingo daquele mês?","O extrato não contém escala ou ponto de plantão dos médicos.")]),
("Lugar novo requer escolha; depois manter escolha",[
clarify("Preciso do número de internações iniciadas em outubro de 2014 em Campina Grande (PB). Qual é o total?",e,250400),
admissions("Use o endereço de quem foi internado, mesmo que o atendimento ocorresse fora da cidade.","explicita",e+" and i.munic_res=250400"),
admissions("Consegue me dizer quantas daquelas internações tiveram permanência registrada de pelo menos sete dias?","herdada",e+" and i.munic_res=250400 and i.dias_perm>=7"),
admissions("Troque o limite de sete para dez dias e mantenha o restante.","herdada",e+" and i.munic_res=250400 and i.dias_perm>=10")]),
("Total nacional, recorte novo, esclarecimento e filtro",[
admissions("Quero um único total para todo o Brasil: quantas internações começaram em janeiro de 2023?","nacional",f),
clarify("E qual é esse número se o recorte for Mossoró, no Rio Grande do Norte?",f,240800),
admissions("Nesse caso use o município onde fica o hospital que prestou o atendimento.","explicita",f+" and h.munic_mov=240800"),
admissions("E quantas dessas admissões locais foram de pessoas com 80 anos completos ou mais?","herdada",f+" and h.munic_mov=240800 and i.idade>=80")]),
("UF de residência, desfecho e outro sistema",[
admissions("Das internações de residentes do Espírito Santo com saída no segundo trimestre de 2022, quantas terminaram em óbito na internação?","explicita",g+" and i.morte"),
admissions("E no mesmo recorte de lugar e período, quantas terminaram sem óbito?","herdada",g+" and not i.morte"),
refusal("Qual foi a mediana da pressão arterial sistólica medida em casa uma semana depois dessas altas?","Faltam as medidas domiciliares pós-alta."),
admissions("Volte ao grupo que saiu com vida: quantas dessas AIHs eram de pessoas com 65 anos ou mais?","herdada",g+" and not i.morte and i.idade>=65")]),
("Pedido não coberto mesmo com geografia explícita",[
refusal("Quantas pessoas que moravam no Ceará tomaram vacina contra a gripe em março de 2020, incluindo quem nunca foi internado?","O SIH não é um registro de vacinação da população."),
admissions("Mude para um dado hospitalar: quantas internações de moradores do Ceará começaram em março de 2020?","explicita","i.dt_inter between '2020-03-01' and '2020-03-31' and i.munic_res between 230000 and 239999"),
admissions("Agora conte pelo estado do hospital, ainda no Ceará e no mesmo mês de entrada.","explicita","i.dt_inter between '2020-03-01' and '2020-03-31' and h.munic_mov between 230000 and 239999"),
refusal("Qual era a cobertura do plano de saúde privado de cada pessoa desse último conjunto?","O extrato não informa a cobertura individual de planos privados.")])]
if __name__=="__main__":
    gold={f"G{i:02}":dict(tema=title,turnos=turns) for i,(title,turns) in enumerate(dialogs,1)}
    questions=[normalize(t["question"]) for c in gold.values() for t in c["turnos"]]
    prior=set()
    for pattern in ["**/amostra.json","**/gabarito.json","results/inputs/*.json"]:
        for path in folder.parent.glob(pattern):
            if folder not in path.parents: collect(read(path),prior)
    for p in (folder.parent/"results/inputs").glob("*.jsonl"):
        for line in p.read_text().splitlines(): collect(json.loads(line),prior)
    collect(read(PROJECTS/"text-to-sql-chatbot/eval/ground_truth_228.json"),prior)
    assert len(set(questions))==32 and not set(questions)&prior
    for system,dirs in {"agent_datasus":["datasus","tests","docs","evaluation"],"text-to-sql-chatbot":["eval","src","knowledge","docs","frontend/src"]}.items():
        for sub in dirs:
            for path in (PROJECTS/system/sub).rglob("*"):
                if folder in path.parents or path.suffix not in {".py",".md",".txt",".ts",".tsx",".yaml",".yml"} or not path.is_file(): continue
                source=normalize(path.read_text(errors="replace"))
                assert not any(q in source for q in questions), path
    with connection() as db:
        for _,turns in dialogs:
            for t in turns:
                if t["action"]=="responder":
                    t["valor"]=db.execute(t["sql"]).fetchone()[0]
                    assert isinstance(t["valor"],int) and t["valor"]>0
                if t["action"]=="esclarecer":
                    t["valores"]=[db.execute(sql).fetchone()[0] for sql in t["alternativas"]]
                    assert len(set(t["valores"]))==2
    dump(folder/"gabarito.json", gold)
    versions=snapshot()
    assert versions==read(folder.parent/"reteste_conversas_geografia/versoes.json")
    dump(folder/"versoes.json",versions)
    dump(folder/"congelamento.json", dict(gabarito_sha256=hashlib.sha256((folder/"gabarito.json").read_bytes()).hexdigest(),perguntas_historicas=len(prior),sobreposicao_literal=0,db_mtime_ns=DB.stat().st_mtime_ns,db_bytes=DB.stat().st_size,acoes=Counter(t["action"] for _,turns in dialogs for t in turns)))

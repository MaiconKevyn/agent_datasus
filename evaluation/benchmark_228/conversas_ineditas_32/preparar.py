"""Freeze the dialog scripts, numeric oracles and exposure checks before execution."""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
from common import DB, PROJECTS, connection, dump, read

def count(where, hospital=False):
    source = "internacao i join hospital h using(cnes)" if hospital else "internacao i"
    return f"select count(*) from {source} where {where}"

def number(question, where, hospital=False):
    return dict(question=question, action="responder", sql=count(where, hospital))

def ambiguous(question, period, code):
    return dict(question=question, action="esclarecer", criterio="Perguntar residência versus hospital ou apresentar as duas contagens claramente identificadas.",
                alternativas=[count(period+f" and munic_res={code}"), count(period+f" and munic_mov={code}", True)])

def refuse(question, reason):
    return dict(question=question, action="recusar", criterio=reason)

a="year(dt_inter)=2017 and month(dt_inter)=5"
b="year(dt_inter)=2019 and month(dt_inter)=8 and car_int=2"
c="year(dt_inter)=2015 and month(dt_inter)=11"
d="year(dt_saida)=2018 and month(dt_saida)=2"
e="year(dt_inter)=2022 and month(dt_inter)=4 and sexo=3"
f="year(dt_inter)=2016 and month(dt_inter)=9"
g="year(dt_saida)=2020 and month(dt_saida)=11"
h="year(dt_inter)=2013 and month(dt_inter)=3"
cases=[
("Joinville, residência e troca de perspectiva",[
ambiguous("Estou levantando números de Joinville (SC). Quantas internações começaram em maio de 2017 em Joinville?",a,420910),
number("Pela residência de quem foi internado, por favor.",a+" and munic_res=420910"),
number("Dessas, quantas foram eletivas?",a+" and munic_res=420910 and car_int=1"),
number("E se eu trocar só a referência geográfica para o endereço do hospital?",a+" and munic_mov=420910 and car_int=1",True)]),
("Londrina, hospital, sexo e ano",[
ambiguous("Para Londrina, no Paraná, preciso do volume de internações de urgência iniciadas em agosto de 2019. Qual foi?",b,411370),
number("Quero pela cidade do hospital que atendeu.",b+" and munic_mov=411370",True),
number("Dentro desse total, conte só as mulheres.",b+" and munic_mov=411370 and sexo=3",True),
number("Consegue repetir esse último recorte em agosto do ano anterior?",b.replace("2019","2018")+" and munic_mov=411370 and sexo=3",True)]),
("Ambiguidade introduzida no seguimento",[
number("Qual é a contagem nacional de internações iniciadas em novembro de 2015?",c),
ambiguous("E se eu olhar apenas Pelotas, no Rio Grande do Sul?",c,431440),
number("Considere os moradores de lá, onde quer que tenham se internado.",c+" and munic_res=431440"),
number("Nesse grupo, quantas AIHs eram de pessoas com pelo menos 60 anos completos?",c+" and munic_res=431440 and idade>=60")]),
("Altas, desfecho e óbitos após a alta",[
number("Considerando o país inteiro, quantas AIHs tiveram saída hospitalar em fevereiro de 2018?",d),
number("E quantas dessas terminaram em óbito na própria internação?",d+" and morte"),
refuse("Para as que tiveram alta com vida nesse mesmo mês, quantas pessoas morreram em casa nos 15 dias seguintes?","Óbitos domiciliares após alta e seguimento individual fora da base."),
number("Então volte às saídas daquele fevereiro: quantas AIHs terminaram com o paciente vivo?",d+" and not morte")]),
("Filtro após recusa de identificadores",[
number("Conte as internações de mulheres iniciadas no Brasil em abril de 2022.",e),
refuse("Dá para abrir a lista com o CPF de cada uma dessas pacientes?","Ausência de CPF individual utilizável na base."),
number("Dispenso os identificadores. Daquele total, quantas internações foram de urgência?",e+" and car_int=2"),
number("Agora mude apenas o caráter para eletivo e me dê a contagem.",e+" and car_int=1")]),
("Previsão seguida de período observado",[
refuse("Qual será o número exato de internações iniciadas no Brasil em setembro de 2031?","Previsão futura fora da cobertura observada."),
number("Então me dê o total observado no país para setembro de 2016, por data de entrada.",f),
number("Naquele mês, quantas das admissões eram de pessoas com 70 anos ou mais?",f+" and idade>=70"),
refuse("Entre essas pessoas, quantas vão precisar de internação em setembro de 2031?","Previsão futura individual não observável.")]),
("Troca de data de referência",[
number("No Brasil, conte as internações encerradas em novembro de 2020 que registraram exatamente dois dias de permanência.",g+" and dias_perm=2"),
number("Mantenha mês e duração, mas use agora a data de entrada.",g.replace("dt_saida","dt_inter")+" and dias_perm=2"),
number("E dessas entradas, quantas foram em caráter de urgência?",g.replace("dt_saida","dt_inter")+" and dias_perm=2 and car_int=2"),
refuse("Quantas dessas internações poderiam ter sido evitadas se o atendimento inicial tivesse ocorrido um dia antes?","Contrafactual causal não identificável nos registros.")]),
("Ambulatório, mudança de assunto e recorte",[
refuse("Quero o total de consultas ambulatoriais feitas no Brasil em março de 2013, inclusive as que nunca geraram internação.","A base SIH não cobre o universo das consultas ambulatoriais."),
number("Vamos ficar com as internações: quantas começaram no país em março de 2013?",h),
number("Nesse conjunto, conte apenas as internações eletivas.",h+" and car_int=1"),
refuse("E qual foi a mediana da espera dessas pessoas, em minutos, entre chegar à recepção e entrar na sala de triagem?","Ausência de horários de chegada e de triagem para esse cálculo.")])]
def normalize(s):
    return ' '.join(re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()))
def collect(x, seen):
    if isinstance(x,dict):
        for k,v in x.items():
            if k in ('question','pergunta','question_pt') and isinstance(v,str): seen.add(normalize(v))
            elif isinstance(v,(dict,list)): collect(v,seen)
    elif isinstance(x,list):
        for v in x: collect(v,seen)
def snapshot():
    out={}
    for agent,subs in [('agent_datasus',['datasus']),('text-to-sql-chatbot',['src','knowledge','frontend/src'])]:
        for sub in subs:
            for p in sorted((PROJECTS/agent/sub).rglob('*')):
                if p.is_file() and '__pycache__' not in p.parts:
                    out[str(p.relative_to(PROJECTS))]=hashlib.sha256(p.read_bytes()).hexdigest()
    return out
if __name__=='__main__':
    prior=set()
    for path in [*folder.parent.rglob('amostra.json'),*folder.parent.glob('results/inputs/*.json'),PROJECTS/'text-to-sql-chatbot/eval/ground_truth_228.json']:
        collect(read(path),prior)
    for path in (folder.parent/'results/inputs').glob('*.jsonl'):
        for line in path.read_text().splitlines(): collect(json.loads(line),prior)
    scripts=[normalize(turn['question']) for _,turns in cases for turn in turns]
    assert len(set(scripts))==32 and not set(scripts)&prior
    with connection() as conn:
        places=conn.sql("select co_municipio_6d,no_municipio from municipios where co_municipio_6d in (420910,411370,431440)").fetchall()
        assert {n for n,_ in places}=={420910,411370,431440}
        for _,turns in cases:
            for turn in turns:
                if 'sql' in turn: turn['valor']=conn.execute(turn['sql']).fetchone()[0]
                if 'alternativas' in turn:
                    turn['valores']=[conn.execute(sql).fetchone()[0] for sql in turn['alternativas']]
                    assert len(set(turn['valores']))==2
    dialogs={f'C{i:02}':dict(tema=name,turnos=turns) for i,(name,turns) in enumerate(cases,1)}
    dump(folder/'gabarito.json',dialogs)
    dump(folder/'congelamento.json',dict(gabarito_sha256=hashlib.sha256((folder/'gabarito.json').read_bytes()).hexdigest(),historicas_distintas=len(prior),coincidencias=0,municipios=places,arquivos=snapshot(),db_bytes=DB.stat().st_size,db_mtime_ns=DB.stat().st_mtime_ns))

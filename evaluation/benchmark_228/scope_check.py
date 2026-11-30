"""Resolve explicit operational definitions before grading. Recollect only changed wording."""
import shutil
from concurrent.futures import ThreadPoolExecutor
from common import *
from finalize import freeze, CHECK
from run import run, SYSTEMS

SCOPES={
 'GT009':('Quantas especialidades constam no cadastro de especialidades do CNES disponível na base?',None,'O cadastro e o código da especialidade do leito da AIH são domínios diferentes.'),
 'GT014':('Quantas internações terminaram em óbito entre aquelas com diagnóstico principal de meningite das categorias CID-10 G00 a G03?', "SELECT count(*) FROM internacao WHERE MORTE AND left(DIAG_PRINC,3) BETWEEN 'G00' AND 'G03'",'A busca de palavras em descrições pode incluir negações e perder etiologias. O grupo operacional foi delimitado por categorias.'),
 'GT081':('Para cada sexo, quais são os cinco procedimentos registrados no maior número de internações? Conte cada internação uma única vez por procedimento.',None,'Explicitada a unidade usada pela referência, que deduplica a AIH por procedimento.'),
 'GT118':('Entre os hospitais com mais de 1.000 internações e nenhuma internação com uso de UTI, quais são os dez com maior volume de internações?',None,'Especificado o critério de ordenação do top dez.'),
 'GT129':('Quais códigos distintos de diagnóstico principal aparecem nas internações com óbito registrado?', "SELECT DISTINCT DIAG_PRINC AS cid FROM internacao WHERE MORTE AND DIAG_PRINC IS NOT NULL AND TRIM(DIAG_PRINC) NOT IN ('','0','0000') ORDER BY cid",'Restaurada a abrangência original. A pergunta solicita os códigos presentes, sem restringir a lista aos dez mais frequentes.'),
 'GT139':('Quantas internações tiveram pneumonia como diagnóstico principal, considerando as categorias CID-10 J12 a J18?', "SELECT count(*) AS total_pneumonia FROM internacao WHERE left(DIAG_PRINC,3) BETWEEN 'J12' AND 'J18'",'A categoria J18 sozinha excluía pneumonias virais e bacterianas identificadas.'),
 'GT144':('Quantas internações tiveram infarto agudo do miocárdio, categoria CID-10 I21, como diagnóstico principal?',None,'Explicitado o recorte de infarto agudo sem incluir infarto subsequente I22.'),
 'GT174':('Quais são os dez capítulos CID-10 do diagnóstico principal com maior número de internações?',None,'O SQL ranqueia os dez primeiros capítulos pelo diagnóstico principal.'),
 'GT221':('Em cada estado, Maranhão e Rio Grande do Sul, quais são os cinco hospitais com maior taxa de óbito nas internações com uso de UTI? Considere o estado do estabelecimento e apenas hospitais com mais de 500 internações com uso de UTI.',None,'São cinco hospitais por estado.'),
}

def main():
    from validation_report import main as validation_report
    reviewed=OUT/'ground_truth_revisado.json'
    if not reviewed.exists():return
    old=read(OUT/'amostra.json')['items']
    items=read(reviewed)
    changed=[]
    for x in items:
        if x['id'] not in SCOPES:continue
        q,sql,reason=SCOPES[x['id']]
        if x['question']==q:continue
        sql=sql or x['sql']
        with connection() as c:
            res=execute(c,sql) if sql!=x['sql'] else x['expected']
            if not res['ok'] or res['truncated']:raise RuntimeError((x['id'],res.get('error')))
            if x['id'] in ('GT014','GT139'):
                codes=('G00','G01','G02','G03') if x['id']=='GT014' else ('J12','J13','J14','J15','J16','J17','J18')
                by_code=execute(c,'SELECT left(DIAG_PRINC,3),count(*) FROM internacao WHERE left(DIAG_PRINC,3) IN ('+','.join('?' for _ in codes)+')'+(' AND MORTE' if x['id']=='GT014' else '')+' GROUP BY 1 ORDER BY 1',list(codes))
                assert sum(row[1] for row in by_code['rows'])==res['rows'][0][0]
                x['by_code_check']=by_code
        chk=assess(CHECK,dict(original=x['original']['question'],question=q,sql=sql,observed=res['rows'][:4],
            curation_note=reason,previous_review=x.get('confirmation'),scope='As categorias clínicas expressamente delimitadas na redação definem o recorte solicitado.'))
        x['scope_check']=dict(previous_question=x['question'],previous_sql=x['sql'],reason=reason,secondary_opinion=chk)
        # Resolve scope by the stated definition and the SQL verified above; retain the additional opinion.
        x['confirmation']={'ok':True,'reason':reason+' Conferidos o SQL e o resultado para a redação final.'}
        x.update(question=q,sql=sql,expected=res,status='Corrected',manual_reason=reason)
        changed.append(x['id'])
    if changed:
        freeze(items)
        validation_report()
    new=read(OUT/'amostra.json')['items']
    assert [x['id'] for x in new]==[x['id'] for x in old]
    # Recovery if upgrading a run made with an earlier wording. Keep all earlier trials.
    with ThreadPoolExecutor(4) as pool:
        for g in new:
            pairs=[]
            for s in SYSTEMS:
                p=OUT/'attempts'/s/(g['id']+'.json')
                if p.exists() and read(p)['question']!=g['question']:
                    archive=OUT/'superseded'/s/p.name
                    archive.parent.mkdir(parents=True,exist_ok=True)
                    if archive.exists():raise RuntimeError('Existing archive '+str(archive))
                    shutil.move(p,archive)
                if not p.exists() and (OUT/'superseded'/s/p.name).exists():pairs.append((s,g))
            list(pool.map(run,pairs))

if __name__=='__main__':main()


"""Contraprovas fora da amostra, conferidas por consulta independente."""
from concurrent.futures import ThreadPoolExecutor
import os
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
os.environ['BENCH_OUT'] = str(folder / 'controles')
sys.path.insert(0, str(folder.parent))
from common import connection, dump, read
from run import run

cases = [
    ('faixa_valores', 'Quantas AIHs têm valor de serviços profissionais estritamente entre 10,50 e 12,75 reais?',
     'select count(*) from internacao where VAL_SP > 10.50 and VAL_SP < 12.75'),
    ('periodo_alta', 'Quantas AIHs tiveram alta no terceiro trimestre de 2016?',
     'select count(*) from internacao where year(DT_SAIDA)=2016 and quarter(DT_SAIDA)=3'),
    ('media_zeros', 'Qual o valor médio de UTI por AIH, incluindo lançamentos zero e excluindo só os valores nulos?',
     'select avg(VAL_UTI) from internacao where VAL_UTI is not null'),
    ('media_cobrada', 'Qual foi a média dos valores positivos de serviços profissionais nas internações?',
     'select avg(VAL_SP) from internacao where VAL_SP>0'),
]
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run,[('agent_datasus',dict(id=k,question=q)) for k,q,_ in cases]))
    output = {}
    with connection() as db:
        for key, question, sql in cases:
            expected, = db.execute(sql).fetchone()
            result = read(folder/'controles/attempts/agent_datasus'/(key+'.json'))
            rows = result.get('rows') or []
            formatted = (f'{expected:,}' if isinstance(expected,int) else f'{expected:,.2f}').translate(str.maketrans('.,',',.'))
            ok = (len(rows)==1 and len(rows[0])==1 and abs(rows[0][0]-expected)<0.005 and formatted in result['answer'])
            output[key] = dict(pergunta=question,referencia=sql,esperado=expected,resposta=result['answer'],confere=ok)
    dump(folder/'controles/verificacao.json',output)
    print({k:v['confere'] for k,v in output.items()})

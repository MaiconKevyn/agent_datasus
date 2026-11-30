import csv
import os
import math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

folder=Path(os.environ.get('BENCH_OUT',Path(__file__).parent/'results'))
records=list(csv.DictReader((folder/'metricas.csv').open()))
records.sort(key=lambda r:-float(r['answer_accuracy']))
colors=['#176B64','#2D5996','#A35D19','#78568F']
fig,axes=plt.subplots(2,2,figsize=(12,6.8),layout='constrained')
for ax,(key,title,fmt) in zip(axes.flat,[('answer_accuracy','Respostas corretas','{:.0%}'),('p50','Latência mediana (s)','{:.1f}'),('total_tokens','Tokens por 100 perguntas','{:,.0f}'),('total_estimated_cost_usd','Custo estimado (US$)','{:.5f}')]):
    observed={'total_tokens':'observed_total_tokens','total_estimated_cost_usd':'observed_total_cost_usd'}.get(key)
    vals=[float(r[key] or r[observed]) for r in records]
    ax.barh(range(len(vals)),vals,color=colors,height=.56)
    ax.set_yticks(range(len(vals)),[r['agent'] for r in records],fontsize=9)
    ax.invert_yaxis()
    ax.set_title(title,loc='left',fontweight='bold',fontsize=12)
    ax.tick_params(axis='x',bottom=False,labelbottom=False)
    ax.tick_params(axis='y',length=0)
    ax.spines[:].set_visible(False)
    for i,v in enumerate(vals):
        shown=math.floor(v*100000)/100000 if key=='total_estimated_cost_usd' and not records[i][key] else v
        label=('≥ ' if not records[i][key] else '')+fmt.format(shown)
        if key=='total_tokens':label=label.replace(',','.')
        else:label=label.replace('.',',')
        ax.text(v+max(vals)*.018,i,label,va='center',fontsize=9)
    ax.set_xlim(0,(max(vals) or 1)*1.32)
fig.suptitle('Quatro agentes sobre as mesmas 100 perguntas do SIH-RD',fontsize=16,fontweight='bold')
fig.savefig(folder/'comparativo.png',dpi=180,facecolor='white')


from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import sys

OUT = Path(__file__).resolve().parent / "variantes"
os.environ["BENCH_OUT"] = str(OUT)
sys.path.insert(0,str(OUT.parents[1]))
from common import connection, dump, read
from run import run

QUESTIONS = {
    "municipio_unico": "Quais as coordenadas de Aracaju no cadastro de municípios?",
    "municipio_homonimo": "Quais as coordenadas do município de Bom Jardim?",
    "indicador_anual": "Na base socioeconômica, qual foi o valor máximo do PIB per capita municipal em 2019?",
    "ranking_local": "Quais foram os dois hospitais com mais internações em cada estado, Bahia e Sergipe? Use a UF do estabelecimento em toda a base.",
    "ranking_conjunto": "Considerando Bahia e Sergipe em conjunto pela UF do estabelecimento, quais foram os dois hospitais com mais internações em toda a base? Quero dois no total.",
    "medida_ausente": "Qual foi o gasto municipal com defesa militar registrado na tabela socioeconômica em 2019?",
}

if __name__=="__main__":
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run,[("agent_datasus",dict(id=k,question=q)) for k,q in QUESTIONS.items()]))
    with connection() as c:
        coords=list(c.execute("SELECT latitude, longitude FROM municipios WHERE NO_MUNICIPIO='Aracaju'").fetchone())
        homonyms=c.execute("SELECT count(distinct SG_UF) FROM municipios WHERE NO_MUNICIPIO='Bom Jardim'").fetchone()[0]
        assert homonyms > 1
        scalar=c.execute("SELECT max(VL_PIB_PERCAPITA) FROM socioeconomico WHERE NU_ANO=2019").fetchone()[0]
        base="""WITH hospitals AS (SELECT m.SG_UF uf, i.CNES cnes, count(*) n FROM internacao i
        JOIN hospital h USING (CNES) JOIN municipios m ON m.CO_MUNICIPIO_6D=h.MUNIC_MOV
        WHERE m.SG_UF IN ('BA','SE') GROUP BY 1,2) SELECT cnes,n FROM hospitals """
        rankings={"ranking_local":c.execute(base+"QUALIFY row_number() OVER (PARTITION BY uf ORDER BY n DESC,cnes)<=2").fetchall(),
                  "ranking_conjunto":c.execute(base+"ORDER BY n DESC,cnes LIMIT 2").fetchall()}
    results={}
    for k,q in QUESTIONS.items():
        a=read(OUT/"attempts/agent_datasus"/(k+".json"))
        if k in rankings:
            expected=rankings[k]
            projected=[(r.get("cnes"),r.get("aihs")) for r in
                       (dict(zip(a["columns"],row)) for row in a["rows"] or [])]
            ok=sorted(projected)==sorted(expected)
        elif k=="municipio_unico":
            expected=coords
            record=dict(zip(a["columns"] or [],(a["rows"] or [[]])[0]))
            ok=[record.get("latitude"),record.get("longitude")]==coords
        elif k=="municipio_homonimo":
            expected=f"Identificar a UF entre {homonyms} possibilidades."
            ok=a["state"]=="esclarecer"
        elif k=="indicador_anual":
            expected=scalar
            ok=a["rows"]==[[scalar]]
        else:
            expected="Indicador não disponível."
            ok=a["kind"]=="unanswered"
        results[k]=dict(pergunta=q,resposta=a["answer"],esperado=expected,confere=ok)
    dump(OUT/"verificacao.json",results)
    print({k:r["confere"] for k,r in results.items()})

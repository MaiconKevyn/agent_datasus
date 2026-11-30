"""Reconstitui a primeira chamada em memória. A API é substituída antes do planejamento."""
import json
import re
import sys
import tarfile
import unicodedata
from pathlib import Path
from unittest.mock import patch

folder = Path(__file__).resolve().parent
root = folder.parents[2]
sys.path.insert(0, str(root))
from datasus.config import Settings
from datasus.database import Database
from datasus.planner import Planner


def norm(text):
    plain = unicodedata.normalize('NFKD', text.casefold())
    return ' '.join(re.findall(r'[a-z0-9]+', ''.join(c for c in plain if not unicodedata.combining(c))))


def hits(terms, text):
    return [key for key, term in terms.items() if ' ' + norm(term) + ' ' in text]


class Captured(Exception):
    pass


def main():
    latest = folder.parent / 'reteste_fontes_rankings_entrega'
    sample = json.loads((latest/'amostra.json').read_text())['items']
    questions = {g['id']:g['question'] for g in sample}
    sqls = {g['id']:g['sql'] for g in sample}
    src = []
    with tarfile.open(latest/'datasus-avaliado.tar.gz') as archive:
        for member in archive:
            if member.isfile():
                body = archive.extractfile(member).read()
                assert body == (root/member.name).read_bytes()
                if member.name.endswith('.py'):
                    src.append(norm(body.decode()))
    source_text = ' ' + ' XXX '.join(src) + ' '
    cfg = Settings.load()
    db = Database(cfg)
    planner = Planner(cfg, db.outcomes_complete)
    detail = {}
    prompts = set()
    for key, question in questions.items():
        extra = {}
        if cid := db.diagnoses.mentions(question):
            extra['dicionario_cid'] = cid
        if city := db.coordinate_places(question):
            extra['municipios_cadastro'] = city
        with patch.object(planner.client.responses, 'create', side_effect=Captured) as capture:
            try:
                planner.plan(question, [], extra)
            except Captured:
                pass
            args = capture.call_args.kwargs
        content = json.loads(args['input'])
        assert content.pop('pergunta') == question and content['historico'] == []
        # Check all 100 references against each context, removing only the legitimate current question.
        corpus = ' ' + norm(args['instructions'] + ' ' + json.dumps(args['text'], ensure_ascii=False) + ' ' + json.dumps(content, ensure_ascii=False)) + ' '
        prompts.add(corpus)
        detail[key] = dict(chaves=sorted(content), perguntas_encontradas=hits(questions,corpus), sqls_encontrados=hits(sqls,corpus))
    db.close()
    result = dict(n=len(detail), n_contextos_com_pergunta=sum(bool(r['perguntas_encontradas']) for r in detail.values()),
                  n_contextos_com_sql=sum(bool(r['sqls_encontrados']) for r in detail.values()),
                  perguntas_no_codigo_python=hits(questions,source_text), sqls_no_codigo_python=hits(sqls,source_text),
                  ids_no_codigo_python=[k for k in questions if re.search(r'\b'+k.lower()+r'\b',source_text)],
                  por_questao=detail)
    (folder/'contextos.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in result.items() if k!='por_questao'})

if __name__ == '__main__':
    main()

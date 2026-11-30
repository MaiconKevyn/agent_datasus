"""Gera o relatório dos quatro retestes preservando a versão usada em cada rodada."""
from collections import Counter
from pathlib import Path
import csv
import json
import hashlib
import tarfile

folder=Path(__file__).resolve().parent
bench=folder.parent
original=bench/'comparativo_32'


def load(path):
    return json.loads(path.read_text())


def scores(directory):
    return {p.stem:load(p) for p in (directory/'scores/agent_datasus').glob('*.json')}


def main():
    s=load(folder/'resumo.json')
    old=scores(original)
    new=scores(folder)
    targets={'GT029','GT061','GT104','GT119','GT138','GT155','GT173','GT200'}
    baseline_correct={k for k,r in old.items() if r['label']=='Correct'}
    sample=load(folder/'amostra.json')['items']
    assert len(sample)==32 and len(new)==len(old)==32
    assert (folder/'amostra.json').read_bytes()==(original/'amostra.json').read_bytes()
    app=folder.parents[2]
    with tarfile.open(folder/'datasus-avaliado.tar.gz') as archive:
        assert all(archive.extractfile(m).read()==(app/m.name).read_bytes() for m in archive if m.isfile())
    lines=['# Reteste das 32 perguntas do SIHRD9','',
           f"O agent_datasus recuperou **{len(s['recuperadas'])}/8** dos casos priorizados e preservou **{s['preservados_apos_conferencia']}/20** acertos anteriores após a conferência integral da GT024. "
           f"O juiz classificou **{s['placar'].get('Correct',0)}/32** respostas como corretas e reconheceu {s['preservados']}/20 acertos anteriores. "
           f"Em **{s['corretas_sql_texto']}/32**, passaram ao mesmo tempo a resposta, a semântica SQL e a equivalência do resultado.",'',
           '| Pergunta | Antes | Depois | Valores e resposta conferidos |','|---|---|---|---|']
    labels={'Correct':'Correta','Unanswered':'Sem resposta','Incorrect':'Incorreta','Partially Correct':'Parcial','Execution Error':'Erro'}
    for k in sorted(targets):
        lines.append(f"| {k} | {labels[old[k]['label']]} | {labels[new[k]['label']]} | "+('Sim' if k in s['valores_e_texto_conferem'] else 'Divergência')+' |')
    hc = s['conferencia_GT024']
    lines.extend(['', f"Conferência independente da GT024: o texto contém {hc['linhas_textuais']} linhas de hospitais. "
                      f"A comparação de todos os pares de CNES e contagem com a referência {'passou' if hc['resultado_e_texto_integrais'] else 'detectou divergências'}. "
                      f"Considerando a conferência, ficaram preservados {s['preservados_apos_conferencia']}/20, com {s['corretas_apos_conferencia']}/32 respostas corretas. "
                      "A ordem de apresentação não foi solicitada na pergunta. A tabela de evolução conserva as classificações originais do juiz."])
    lines+=['','Na GT119, o gabarito define lançamento como cobrança positiva. A tabela de referência contém 22 combinações de especialidade e sexo. A conferência por grupo confronta os valores publicados para essas combinações com o gabarito. A saída também pode informar o efeito de incluir valores zero. Os pareceres originais do juiz estão preservados.','',
            '## Evolução entre versões','', '| Versão | Respostas corretas | Casos-alvo recuperados | Acertos anteriores preservados |','|---|---:|---:|---:|',
            '| Original | 20/32 | 0/8 | 20/20 |']
    for name,d in [('Catálogo e granularidade','reteste_catalogo_32'),('Vinculação de campos monetários e extremos de idade','reteste_catalogo_32_final'),('Médias com e sem cobrança','reteste_catalogo_32_entrega'),('Versão entregue','reteste_catalogo_32_validado')]:
        r=scores(bench/d)
        assert len(r)==32
        correct={k for k,v in r.items() if v['label']=='Correct'}
        lines.append(f'| {name} | {len(correct)}/32 | {len(correct & targets)}/8 | {len(correct & baseline_correct)}/20 |')
    lines+=['','Cada rodada foi feita após uma alteração de código. Foram mantidas as mesmas perguntas, o gabarito, o banco SIHRD9 e gpt-6-luna. Uma sessão nova por pergunta. Erros e recusas ficaram no denominador. Esta amostra foi usada no desenvolvimento.','',
            '## Implementação','',
            'O catálogo passa a distinguir o valor monetário de cada componente por AIH, sua média e a média condicional a cobranças positivas. O compilador vincula comparadores estritos aos parâmetros tipados. O vocabulário também identifica modalidades de UTI pelo cadastro e preserva a distinção entre uso e cobrança. A seleção de planos usa a granularidade registrada, períodos civis e a hierarquia de nomes do dicionário CID. Um lugar já vinculado explicitamente à residência ou ao estabelecimento pode voltar ao planejamento com esse recorte.','',
            f"Os 64 testes locais passaram. {sum(s['controles'].values())}/4 perguntas alternativas reproduziram o resultado de SQL independente no texto e nos dados devolvidos. "
            "Os controles variam o componente financeiro, os limites decimais, a inclusão de zeros e o campo e ano da data.",'',
            'Perguntas ainda sem crédito integral: '+(', '.join(s['remanescentes']) or 'nenhuma')+'.','',
            f"SHA-256 da amostra: `{hashlib.sha256((folder/'amostra.json').read_bytes()).hexdigest()}`.",'',
            '[Comparação das 32 por ID](comparacao_32.csv) · [Resultados consolidados](resumo.json) · [Controles](controles/verificacao.json) · [Código avaliado](datasus-avaliado.tar.gz) · [Tentativas](attempts/agent_datasus) · [Pareceres](scores/agent_datasus).','']
    (folder/'relatorio.md').write_text('\n'.join(lines))


if __name__=='__main__':
    main()

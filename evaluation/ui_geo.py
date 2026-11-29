"""Verify two complete geographic clarification flows in Chrome against independent SQL."""
import argparse

import duckdb
from playwright.sync_api import expect, sync_playwright

from datasus.config import Settings


def check(url, channel):
    filters = {
        "Local de residência": "i.MUNIC_RES = 431490",
        "Local do hospital": "i.CNES IN (SELECT CNES FROM hospital WHERE MUNIC_MOV=431490)",
    }
    with duckdb.connect(str(Settings.load().database),read_only=True) as db:
        reference = {name: db.execute(f"""
            SELECT year(i.DT_SAIDA), s.DESCRICAO, count(i.N_AIH)
            FROM internacao i JOIN sexo s USING(SEXO)
            WHERE i.MORTE AND {condition}
            GROUP BY 1, 2 ORDER BY 1, 2
        """).fetchall() for name, condition in filters.items()}
        ranking = db.execute("""
            SELECT DIAG_PRINC, count(N_AIH) n FROM internacao
            WHERE MORTE AND MUNIC_RES=431490 AND SEXO IN (SELECT SEXO FROM sexo WHERE DESCRICAO='Masculino')
            GROUP BY DIAG_PRINC ORDER BY n DESC, DIAG_PRINC LIMIT 5
        """).fetchall()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=channel)
        page = browser.new_page(locale="pt-BR")
        page.goto(url)
        field = page.get_by_role("textbox",name="Sua pergunta")

        def send(text=None, button=None):
            with page.expect_response(lambda r: r.url.endswith("/api/chat"),timeout=90000) as response:
                if button:
                    page.get_by_role("button",name=button,exact=True).click()
                else:
                    field.fill(text)
                    field.press("Enter")
            return response.value.json()

        for index, label in enumerate(filters, 1):
            page.get_by_role("button",name="Nova conversa").click()
            prior = send("Qual a quantidade de vínculos com o procedimento de nome exato PARTO NORMAL?")
            assert prior["estado"] == "respondido" and "PARTO NORMAL" in str(prior["consulta"]["parametros"]).upper()
            ask = send("quantas mortes de homens e mulheres em Porto Alegre em cada ano?")
            assert ask["estado"] == "esclarecer" and ask["opcoes"] == list(filters)
            again = send("sim")
            assert again["metricas"]["chamadas"] == 0 and again["turno"] == ask["turno"]
            expect(page.get_by_role("button",name=f"{index}. {label}")).to_be_visible()
            result = send(button=f"{index}. {label}")
            assert result["estado"] == "respondido", result["resposta"]
            q = result["consulta"]
            assert not q["truncado"] and set(q["colunas"]) == {"ano_saida","sexo","obitos"}, (q["colunas"], result["contexto"])
            positions = [q["colunas"].index(k) for k in ("ano_saida","sexo","obitos")]
            actual = sorted(tuple(row[i] for i in positions) for row in q["linhas"])
            assert actual == reference[label] and not any("parto" in str(p).lower() for p in q["parametros"])
            reply = page.locator(".reply").last
            reply.get_by_text("Resultado e SQL").click()
            expect(reply.locator("tbody tr")).to_have_count(len(actual))
            expect(page.locator(".choices button")).to_have_count(0)
            print(label, len(actual), "linhas conferidas; total", sum(row[2] for row in actual), flush=True)
            if index == 1:
                next_answer = send("quais sao os 5 diagnosticos que mais levam morte de homens?")
                if next_answer["estado"] == "esclarecer":
                    next_answer = send("CID principal")
                assert next_answer["estado"] == "respondido", next_answer["resposta"]
                details = next_answer["consulta"]
                fields = [details["colunas"].index(k) for k in ("cid_principal","obitos")]
                assert [tuple(row[i] for i in fields) for row in details["linhas"]] == ranking, (details, next_answer["contexto"])
                reply = page.locator(".reply").last
                reply.get_by_text("Resultado e SQL").click()
                expect(reply.get_by_role("columnheader",name="Diagnóstico",exact=True)).to_be_visible()
                for c, n in ranking:
                    info = details["diagnosticos"][c]
                    assert info["fonte"] == "DATASUS CID-10 V2008" and info["nome"] in next_answer["resposta"]
                    expect(reply.get_by_role("cell",name=info["nome"],exact=True)).to_be_visible()
                    print(c,info["nome"],n,flush=True)
        browser.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--url",default="http://127.0.0.1:8765")
    cli.add_argument("--canal",default="chrome")
    args = cli.parse_args()
    check(args.url,args.canal)

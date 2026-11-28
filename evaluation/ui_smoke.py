"""Optional browser-to-DB smoke test. Start the API before running."""
import argparse
from datetime import timedelta
from pathlib import Path

import duckdb
from playwright.sync_api import expect, sync_playwright

from datasus.config import Settings


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--url", default="http://127.0.0.1:8765")
    cli.add_argument("--canal", help="Ex.: chrome para usar Chrome instalado.")
    cli.add_argument("--captura", type=Path)
    args = cli.parse_args()
    with duckdb.connect(str(Settings.load().database),read_only=True) as db:
        day = db.execute("select min(dt_inter) from internacao").fetchone()[0]
        counts = [db.execute("select count(n_aih) from internacao where dt_inter=?", [day + timedelta(days=i)]).fetchone()[0] for i in range(2)]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.canal, headless=True)
        page = browser.new_page(viewport={"width":1040,"height":980},locale="pt-BR")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url)
        input_box = page.get_by_role("textbox", name="Sua pergunta")
        for i, question in enumerate([f"Quantas AIHs tiveram entrada em {day:%d/%m/%Y}?", "E no dia seguinte?"]):
            input_box.fill(question)
            with page.expect_response(lambda r: r.url.endswith("/api/chat"),timeout=90000) as response:
                input_box.press("Enter")
            data = response.value.json()
            assert data["estado"] == "respondido" and data["consulta"]["linhas"] == [[counts[i]]], data["estado"]
            reply = page.locator(".reply").last
            expect(reply).to_contain_text(f"{counts[i]:,}".replace(",","."))
            reply.get_by_text("Resultado e SQL").click()
            expect(reply.locator("pre")).to_contain_text("SELECT")
            print(question, data["resposta"], flush=True)
            if i == 0 and args.captura:
                page.screenshot(path=args.captura,full_page=True)
        page.set_viewport_size({"width":390,"height":760})
        page.get_by_role("button", name="Nova conversa").click()
        expect(page.get_by_role("heading",name="Consultar a base de saúde")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()

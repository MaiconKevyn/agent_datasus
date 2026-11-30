"""Repeat the frozen dialogs by submitting the regular web form."""
import asyncio
import hashlib
import json
import random
from pathlib import Path
from time import perf_counter

from playwright.async_api import async_playwright, expect

folder = Path(__file__).resolve().parent
sample = folder.parent / "conversas_novas_geografia"
base_url = "http://127.0.0.1:8765"


async def conversation(browser, gate, dialog, turns):
    async with gate:
        context = await browser.new_context(locale="pt-BR")
        try:
            page = await context.new_page()
            await page.goto(base_url)
            field = page.get_by_role("textbox", name="Sua pergunta")
            results = []
            parent = None
            for index, turn in enumerate(turns, 1):
                question = turn["question"]
                await field.fill(question)
                async with page.expect_response(lambda r: r.url.endswith("/api/chat"), timeout=150000) as event:
                    start = perf_counter()
                    await field.press("Enter")
                response = await event.value
                assert response.ok and response.request.post_data_json == {"pergunta": question, "turno": parent}
                data = await response.json()
                reply = page.locator(".reply").nth(index - 1)
                await expect(reply.locator("p").first).to_have_text(data["resposta"])
                seconds = perf_counter() - start
                parent = data["turno"]
                assert await reply.locator(".choices button").count() == len(data["opcoes"])
                if data["consulta"]:
                    await reply.locator("summary").click()
                    assert await reply.locator("pre").text_content() == data["consulta"]["sql"]
                results.append(dict(question=question, state=data["estado"], answer=data["resposta"],
                                    result=data["consulta"], options=data["opcoes"], seconds=seconds,
                                    metrics=data["metricas"], context=data["contexto"]))
            (folder/f"{dialog}.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
            print(dialog, [r["state"] for r in results],flush=True)
        finally:
            await context.close()


async def main():
    source = sample/"gabarito.json"
    assert hashlib.sha256(source.read_bytes()).hexdigest()==json.loads((sample/"congelamento.json").read_text())["gabarito_sha256"]
    dialogs = list(json.loads(source.read_text()).items())
    random.Random(3011).shuffle(dialogs)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="chrome",headless=True)
        try:
            api = await pw.request.new_context(base_url=base_url)
            status = await (await api.get("/api/status")).json()
            assert status["motor"]=="text_to_sql" and status["modelo"]=="gpt-6-luna"
            await api.dispose()
            gate=asyncio.Semaphore(4)
            await asyncio.gather(*(conversation(browser,gate,k,v["turnos"]) for k,v in dialogs))
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

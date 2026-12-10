"""Diagnosi: stampa i nomi delle squadre che diretta.it mostra per le coppe europee e quali delle partite attese si trovano."""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
import live_scraper as L
from team_names import teams_match

MATCHES = json.loads(os.environ.get("LIVE_MATCHES", "[]"))

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        page = await (await br.new_context(user_agent=L.UA)).new_page()
        for lega in os.environ.get("DIAG_LEGHE", "Europa League,Conference League").split(","):
            bases = L.LEAGUE_BASES[lega]
            bases = [bases] if isinstance(bases, str) else bases
            for base, sub in [(b, s) for b in bases for s in L.LEAGUE_SUBPAGES] + [(b, "") for b in L.LEAGUE_EXTRA.get(lega, [])]:
                url = base + sub
                try:
                    r = await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    await L.accept_cookies(page)
                    await page.wait_for_selector(".event__match", timeout=12000)
                except Exception as e:
                    print(f"[{lega}] {url}: NIENTE .event__match ({type(e).__name__}) titolo={await page.title()!r} url_finale={page.url}")
                    continue
                rows = page.locator(".event__match")
                n = await rows.count()
                nomi = []
                for i in range(n):
                    try:
                        h = (await rows.nth(i).locator(".event__homeParticipant").inner_text()).strip()
                        a = (await rows.nth(i).locator(".event__awayParticipant").inner_text()).strip()
                        nomi.append((h, a))
                    except Exception:
                        pass
                print(f"[{lega}] {url}: {n} partite, titolo={await page.title()!r}")
                for h, a in nomi[:60]:
                    print(f"      {h} - {a}")
                for m in MATCHES:
                    if m.get("league") != lega:
                        continue
                    ok = any(teams_match(m["home"], h) and teams_match(m["away"], a) for h, a in nomi)
                    print(f"   >> {m['home']} - {m['away']}: {'TROVATA' if ok else 'non trovata'}")
        await br.close()

asyncio.run(main())

"""Measure what a browser actually downloads, first screen and whole page.

Counting file sizes off disk overstates the cost, because srcset means the
browser picks one file per image and most of the art is lazy-loaded. This
serves the site over HTTP and counts the bytes on the wire, before and after
scrolling the page.

Run: python3 build/weight.py
"""
import asyncio, functools, http.server, mimetypes, pathlib, socketserver, sys, threading
from playwright.async_api import async_playwright

A = pathlib.Path(__file__).resolve().parent.parent
PAGES = ["index.html", "world.html", "dominion.html", "vallam.html",
         "factions.html", "houses.html"]

# Per device, because the weak-signal case is the phone and the phone is
# served narrower plates. Desktop is allowed more: it is picking the 1200px
# city plan on purpose, and a map nobody can read a grid reference from is not
# a saving.
BUDGET_FIRST = {390: 250 * 1024, 1400: 350 * 1024}
BUDGET_TOTAL = 900 * 1024   # the whole page, every plate loaded

mimetypes.add_type("image/avif", ".avif")
mimetypes.add_type("image/webp", ".webp")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


async def main():
    handler = functools.partial(Quiet, directory=str(A))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}/"
    over = []

    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for width, label in ((1400, "desktop"), (390, "phone")):
            print(f"  --- {label} @ {width}px ---")
            for n in PAGES:
                ctx = await b.new_context(viewport={"width": width, "height": 860})
                pg = await ctx.new_page()
                seen = {}
                pg.on("response", lambda r: seen.setdefault(r.url, r))
                await pg.goto(base + n, wait_until="networkidle")

                async def total():
                    s = 0
                    for resp in list(seen.values()):
                        try:
                            s += len(await resp.body())
                        except Exception:
                            pass
                    return s

                first = await total()
                await pg.evaluate("""async () => { const s = innerHeight;
                  for (let y = 0; y < document.body.scrollHeight; y += s) {
                    scrollTo(0, y); await new Promise(r => setTimeout(r, 40)); } }""")
                await pg.wait_for_timeout(900)
                whole = await total()

                flags = []
                if first > BUDGET_FIRST[width]:
                    flags.append("FIRST OVER")
                if whole > BUDGET_TOTAL:
                    flags.append("TOTAL OVER")
                print(f"    {n:<14} first {first/1024:7.1f} KB   "
                      f"whole {whole/1024:7.1f} KB   {len(seen)} requests"
                      + ("   " + " ".join(flags) if flags else ""))
                if flags:
                    over.append(f"{label} {n}: {' '.join(flags)}")
                await ctx.close()
            print()
        await b.close()
    httpd.shutdown()

    if over:
        print("  over budget:")
        for x in over:
            print("   !!", x)
        return 1
    print(f"  every page inside budget (first screen "
          f"{BUDGET_FIRST[390]//1024} KB on phone, {BUDGET_FIRST[1400]//1024} KB on "
          f"desktop; {BUDGET_TOTAL//1024} KB whole page)")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

"""Render the planning documents to PNGs for posting inline.

One image per wireframe sheet, one for the component inventory, one for the
sitemap. Written at 2x so they stay sharp when a discussion board scales them.

Run: python3 planning/make_images.py   (from the FinalProject folder)
"""
import asyncio, pathlib, sys
from playwright.async_api import async_playwright

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "out" / "images"
PAD = 18  # breathing room around each captured element


async def shoot(pg, selector, path, nth=0):
    """Capture one element plus a margin, so it does not sit edge to edge."""
    box = await pg.evaluate("""([sel, n, pad]) => {
      const el = document.querySelectorAll(sel)[n];
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return {x: Math.max(0, r.x - pad), y: Math.max(0, r.y + window.scrollY - pad),
              width: r.width + pad * 2, height: r.height + pad * 2};
    }""", [selector, nth, PAD])
    if not box:
        return False
    await pg.screenshot(path=str(path), full_page=True, clip=box)
    return True


SHEETS = ["1-index", "2-world", "3-dominion", "4-vallam", "5-factions", "6-houses"]


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    made, missing = [], []

    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1000, "height": 1400},
                                  device_scale_factor=2)
        pg = await ctx.new_page()

        # ---- the six page wireframes --------------------------------------
        await pg.goto((HERE / "wireframes.html").as_uri(), wait_until="load")
        await pg.wait_for_timeout(400)
        n_sheets = await pg.evaluate("document.querySelectorAll('.sheet').length")
        if n_sheets != len(SHEETS):
            print(f"  !! expected {len(SHEETS)} sheets, found {n_sheets}")
        for i, name in enumerate(SHEETS[:n_sheets]):
            f = OUT / f"wireframe-{name}.png"
            (made if await shoot(pg, ".sheet", f, i) else missing).append(f.name)

        # ---- the inventory table and the measurement note ------------------
        f = OUT / "wireframe-7-inventory.png"
        ok = await pg.evaluate("""([pad]) => {
          const h = [...document.querySelectorAll('h2')]
                      .find(x => x.textContent.includes('Component inventory'));
          if (!h) return null;
          const last = document.querySelectorAll('.callout')[1] ||
                       document.querySelectorAll('.callout')[0];
          const a = h.getBoundingClientRect(), z = last.getBoundingClientRect();
          window.__clip = {x: Math.max(0, a.x - pad), y: a.y + window.scrollY - pad,
                           width: a.width + pad * 2,
                           height: (z.bottom + window.scrollY) - (a.top + window.scrollY) + pad * 2};
          return true;
        }""", [PAD])
        if ok:
            clip = await pg.evaluate("window.__clip")
            await pg.screenshot(path=str(f), full_page=True, clip=clip)
            made.append(f.name)
        else:
            missing.append(f.name)

        # ---- the sitemap ---------------------------------------------------
        await pg.goto((HERE / "sitemap.html").as_uri(), wait_until="load")
        await pg.wait_for_timeout(400)
        f = OUT / "sitemap.png"
        (made if await shoot(pg, ".doc", f) else missing).append(f.name)

        await ctx.close()
        await b.close()

    # These are flat-colour diagrams with antialiased text. A 128-colour
    # palette is visually lossless on them and about 72% smaller, which
    # matters because they get posted and downloaded.
    from PIL import Image
    for n in made:
        f = OUT / n
        im = Image.open(f).convert("RGB")
        im.quantize(colors=128, method=Image.MEDIANCUT,
                    dither=Image.Dither.NONE).save(f, optimize=True)

    for n in made:
        p = OUT / n
        print(f"  {n:<30} {p.stat().st_size/1024:6.1f} KB")
    if missing:
        print("\n  COULD NOT CAPTURE:")
        for n in missing:
            print("   !!", n)
        return 1
    print(f"\n  {len(made)} images in out/images/")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

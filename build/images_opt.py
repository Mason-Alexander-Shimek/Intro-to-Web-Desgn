"""Add AVIF and WebP beside every photographic JPEG in images/.

The art was resized when it was first extracted but never format-optimised, so
vallam.html was carrying nearly two megabytes. AVIF lands at roughly a third of
the JPEG here, and the JPEG stays on disk as the fallback for anything that
cannot read either newer format.

Emblems are left alone. They are already quantised 64-colour PNGs with alpha,
mostly under 25 KB, and converting them would cost the transparency the dark
theme depends on.

Run: python3 build/images_opt.py
"""
import json, pathlib
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
IMAGES = HERE.parent / "images"

Q = {"avif": 50, "webp": 76}

# A photograph heavier than this also gets narrow variants, so a phone is not
# sent a 1500px plate. The city plan is the one that really matters: at 263 KB
# it was most of what index.html weighed, on every device.
WIDE_OVER = 120 * 1024
WIDTHS = (800, 1200)


def main():
    jpegs = sorted(IMAGES.glob("*.jpg"))
    if not jpegs:
        print("  no JPEGs found")
        return

    before = after_avif = after_webp = 0
    rows = []
    variants = {}
    for f in jpegs:
        with Image.open(f) as im:
            im = im.convert("RGB")
            avif = f.with_suffix(".avif")
            webp = f.with_suffix(".webp")
            im.save(avif, "AVIF", quality=Q["avif"])
            im.save(webp, "WEBP", quality=Q["webp"])
        # narrow variants for the heavy ones
        if f.stat().st_size > WIDE_OVER:
            with Image.open(f) as im2:
                im2 = im2.convert("RGB")
                for wpx in WIDTHS:
                    if im2.width <= wpx:
                        continue
                    small = im2.resize((wpx, round(im2.height * wpx / im2.width)),
                                       Image.LANCZOS)
                    small.save(f.with_name(f"{f.stem}-{wpx}.avif"), "AVIF",
                               quality=Q["avif"])
                    small.save(f.with_name(f"{f.stem}-{wpx}.webp"), "WEBP",
                               quality=Q["webp"])
                    variants.setdefault(f.stem, {})[str(wpx)] = True
                variants.setdefault(f.stem, {})["full"] = im2.width

        j, a, w = (f.stat().st_size, avif.stat().st_size, webp.stat().st_size)
        # If a newer format somehow loses, drop it rather than ship it.
        if a >= j:
            avif.unlink(); a = None
        if w >= j:
            webp.unlink(); w = None
        before += j
        after_avif += a if a else j
        after_webp += w if w else j
        rows.append((f.name, j, a, w))

    rows.sort(key=lambda r: -r[1])
    print(f"  {'file':<26} {'jpg':>8} {'avif':>8} {'webp':>8}   saving")
    for name, j, a, w in rows[:10]:
        best = a or w or j
        print(f"  {name:<26} {j/1024:7.1f}K {(a/1024 if a else 0):7.1f}K "
              f"{(w/1024 if w else 0):7.1f}K   {100 - best*100/j:4.0f}%")
    if len(rows) > 10:
        print(f"  ... and {len(rows)-10} more")
    (HERE / "variants.json").write_text(json.dumps(variants, indent=1) + "\n",
                                        encoding="utf-8")
    print(f"\n  {len(variants)} photograph(s) also have narrow variants")
    print(f"  {len(jpegs)} photographs: {before/1024/1024:.2f} MB as JPEG, "
          f"{after_avif/1024/1024:.2f} MB as AVIF "
          f"({100 - after_avif*100/before:.0f}% smaller)")


def emblem_tiles():
    """Small copies of the emblems for the crest index.

    AVIF and WebP both come out LARGER than these quantised 64-colour PNGs, so
    the format stays. The waste was resolution: the index tile renders at 65
    CSS pixels and the entry crest at 106, and both were being served the same
    520px file. One 240px copy covers both at 2x, and because both uses point
    at the same file the browser fetches it once per page rather than twice.
    """
    made = saved = 0
    for f in sorted(IMAGES.glob("*.png")):
        if f.stem.endswith("-240"):
            continue
        with Image.open(f) as im:
            if im.width <= 240:
                continue
            small = im.convert("RGBA").resize(
                (240, max(1, round(im.height * 240 / im.width))), Image.LANCZOS)
            small = small.quantize(colors=64, method=Image.FASTOCTREE)
            out = f.with_name(f"{f.stem}-240.png")
            small.save(out, optimize=True)
        made += 1
        saved += f.stat().st_size - out.stat().st_size
    print(f"  {made} emblem copies at 240px, {saved/1024:.0f} KB lighter than the 520px originals")


if __name__ == "__main__":
    main()
    emblem_tiles()

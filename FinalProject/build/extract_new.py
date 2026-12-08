"""Pull the entries added in the December rulebook into lore.json.

The December source is the full 423-page rulebook, not the 69-page setting
document the site was first built from, and it uses a different type scale
(20/14/12/10 rather than 70/34/19/13). extract.py cannot read it, and running a
full re-extract would drag the game rules in alongside the setting. So this
script takes only the new entries, matches the existing JSON shape exactly, and
splices them into place.

Run: python3 build/extract_new.py
"""
import io, json, pathlib, re, sys
import pymupdf
from PIL import Image, ImageOps

SRC = pathlib.Path("/mnt/user-data/uploads/Vallam_Rulebook.pdf")
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
LORE = HERE / "lore.json"
IMAGES = ROOT / "images"

# title -> (first page, last page, category to file it under)
NEW = {
    "The Daystar Foundation": (403, 404, "CULTURAL & SOCIAL SOCIETIES"),
    "Catacomb Club":          (418, 419, "CRIMINAL ORGANIZATIONS"),
    "The Flowered Lantern":   (421, 421, "CRIMINAL ORGANIZATIONS"),
}

HEAD, BODY, META = 14, 12, 10


def lines(doc, pno):
    """Every text line on a page, in reading order, with its size and y."""
    out = []
    page = doc[pno - 1]
    for b in sorted(page.get_text("dict")["blocks"], key=lambda b: (b["bbox"][1], b["bbox"][0])):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if not txt:
                continue
            sp = max(ln["spans"], key=lambda s: len(s["text"]))
            out.append({"size": round(sp["size"]), "t": txt, "y": ln["bbox"][1]})
    return out


def harvest(doc, title, first, last):
    """Collect the body and meta lines belonging to one entry."""
    body_lines, meta_lines, start_y = [], [], None
    for pno in range(first, last + 1):
        started = pno > first
        for ln in lines(doc, pno):
            if not started:
                # the entry begins at its own heading
                if ln["size"] >= HEAD and ln["t"].startswith(title[:18]):
                    started, start_y = True, ln["y"]
                continue
            # and ends at the next heading of its level or above
            if ln["size"] >= HEAD:
                return body_lines, meta_lines, start_y
            if ln["size"] <= META:
                meta_lines.append(ln["t"])
            elif ln["size"] >= BODY:
                body_lines.append(ln["t"])
    return body_lines, meta_lines, start_y


def paragraphs(ls):
    """Rejoin wrapped lines into paragraphs.

    A line that ends a sentence and is followed by one starting a new one is a
    paragraph break; everything else is a wrap.
    """
    paras, buf = [], []
    for i, t in enumerate(ls):
        buf.append(t)
        nxt = ls[i + 1] if i + 1 < len(ls) else None
        ends = t.rstrip().endswith((".", "?", "!", "”", '"'))
        starts = nxt is None or (nxt[:1].isupper() or nxt[:1] in "“\"")
        if ends and starts and len(" ".join(buf)) > 120:
            paras.append(" ".join(buf)); buf = []
    if buf:
        paras.append(" ".join(buf))
    return [{"p": re.sub(r"\s+", " ", p).strip()} for p in paras if p.strip()]


def join_meta(ls):
    """Meta is stored as whole facts, not as the lines they wrapped onto.

    A line continues the previous one unless the previous one closed a
    sentence, which is how the Ecdysis Society keeps two separate meta facts
    while every other entry keeps one.
    """
    out = []
    for t in ls:
        t = re.sub(r"\s+", " ", t).strip()
        if out and not out[-1].rstrip().endswith((".", "?", "!")):
            out[-1] = f"{out[-1]} {t}"
        else:
            out.append(t)
    return out


def classify(im):
    """Same test build/assets.py uses, so new art is sorted like the old."""
    sm = im.convert("RGB").resize((80, 80))
    px = list(sm.getdata())
    sat = sum(max(p) - min(p) for p in px) / len(px)
    if sat < 5:
        return "emblem"
    return "banner" if im.width / im.height >= 2.0 else "scene"


def knockout(im):
    """White-on-black line art -> white-on-transparent, as assets.py does."""
    rgb = im.convert("RGB")
    lum = ImageOps.grayscale(rgb)
    alpha = lum.point(lambda v: 0 if v < 14 else min(255, int((v - 14) * 255 / 200)))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out.crop(out.getbbox() or (0, 0, im.width, im.height))


def art_on(doc, first, last, start_y):
    """Extract the entry's art and run it through the site's asset pipeline.

    Raw plates come out of the PDF as white-on-black RGB at up to 2048px. The
    rest of the site's emblems are transparent, quantised and capped at 520,
    so new ones get the same treatment or they arrive as black boxes on a dark
    page and refuse to sit on the background like every other crest.
    """
    saved = []
    for pno in range(first, last + 1):
        page = doc[pno - 1]
        for img in page.get_images(full=True):
            xref = img[0]
            # On the entry's first page, anything sitting ABOVE its heading is
            # the tail of the previous entry. Without this check Catacomb Club
            # was given the Sycamore Room's emblem and the Daystar Foundation
            # the Ecdysis Society's, because both start partway down a page
            # the previous entry finishes on.
            if pno == first and start_y:
                rects = page.get_image_rects(xref)
                if rects and max(r.y1 for r in rects) < start_y:
                    continue
            try:
                pix = pymupdf.Pixmap(doc, xref)
            except Exception:
                continue
            if pix.width < 200 or pix.height < 200:    # rules and ornaments
                continue
            if pix.n - pix.alpha >= 4:                 # CMYK -> RGB
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            im = Image.open(io.BytesIO(pix.tobytes("png")))

            kind = classify(im)
            stem = f"p{pno}_x{xref}"
            if kind == "emblem":
                out = knockout(im)
                cap = 1500 if out.width / max(out.height, 1) > 2.5 else 520
                if out.width > cap:
                    out = out.resize((cap, round(out.height * cap / out.width)),
                                     Image.LANCZOS)
                out = out.quantize(colors=64, method=Image.FASTOCTREE)
                name = f"{stem}.png"
                out.save(IMAGES / name, optimize=True)
            else:
                out = im.convert("RGB")
                if out.width > 1500:
                    out = out.resize((1500, round(out.height * 1500 / out.width)),
                                     Image.LANCZOS)
                name = f"{stem}.jpg"
                out.save(IMAGES / name, quality=82, optimize=True, progressive=True)

            kb = (IMAGES / name).stat().st_size / 1024
            print(f"      art {name:<20} {kind:<7} {out.width}x{out.height:<5} {kb:5.1f} KB")
            saved.append(name)
    return saved


def main():
    if not SRC.exists():
        sys.exit(f"source not found: {SRC}")
    doc = pymupdf.open(SRC)
    lore = json.loads(LORE.read_text(encoding="utf-8"))

    orgs = next(n for n in lore if n["title"] == "Organizations")
    cats = {c["title"]: c for c in orgs["children"]}

    added, skipped = [], []
    for title, (first, last, cat_name) in NEW.items():
        cat = cats.get(cat_name)
        if cat is None:
            sys.exit(f"category not found in lore.json: {cat_name}")
        if any(e["title"] == title for e in cat["children"]):
            skipped.append(title)
            continue

        body_lines, meta_lines, y = harvest(doc, title, first, last)
        if not body_lines:
            sys.exit(f"no body text found for {title!r} on pages {first}-{last}")

        entry = {
            "title": title,
            "page": first,
            "y": round(y, 3) if y else 0,
            "body": paragraphs(body_lines),
            "meta": join_meta(meta_lines),
            "art": art_on(doc, first, last, y),
            "children": [],
        }
        cat["children"].append(entry)
        added.append((title, cat_name, entry))

    doc.close()

    if added:
        LORE.write_text(json.dumps(lore, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")

    for title, cat_name, e in added:
        words = sum(len(p["p"].split()) for p in e["body"])
        print(f"  + {title:<26} -> {cat_name}")
        print(f"      {len(e['body'])} paragraph(s), {words} words, "
              f"{len(e['meta'])} meta line(s), art {e['art'] or 'none'}")
    for t in skipped:
        print(f"  = {t} already present, left alone")

    for cat in orgs["children"]:
        print(f"  {cat['title']:<40} {len(cat['children'])}")
    total = sum(len(c["children"]) for c in orgs["children"])
    print(f"  {'TOTAL ENTRIES':<40} {total}")


if __name__ == "__main__":
    main()

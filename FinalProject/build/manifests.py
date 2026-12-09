import json, pathlib, re, sys

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent

ROOT = HERE.parent

IMAGES = ROOT / "images"

def art_refs():

    lore = json.loads((HERE / "lore.json").read_text(encoding="utf-8"))

    refs = []

    def walk(n):

        refs.extend(n.get("art") or [])

        for k in (n.get("children") or []):

            walk(k)

    for n in lore:

        walk(n)



    src = (HERE / "build_site.py").read_text(encoding="utf-8")

    refs += re.findall(r'ART\["([^"]+)"\]', src)

    return sorted(set(refs))

def build_art():

    on_disk = {p.stem: p for p in IMAGES.glob("*") if p.suffix in (".png", ".jpg")}

    man, missing = {}, []

    for ref in art_refs():

        stem = pathlib.Path(ref).stem

        f = on_disk.get(stem)

        if f is None:

            missing.append(ref)

            continue

        with Image.open(f) as im:

            w, h = im.size





        if f.suffix == ".png":

            kind = "emblem"

        else:

            kind = "banner" if w / max(h, 1) >= 2.0 else "scene"

        man[ref] = {"kind": kind, "file": f.name, "w": w, "h": h,

                    "kb": round(f.stat().st_size / 1024, 1)}

    if missing:

        sys.exit(f"art referenced but not on disk: {missing}")

    (HERE / "art_manifest.json").write_text(json.dumps(man, indent=1) + "\n",

                                            encoding="utf-8")

    kinds = {}

    for v in man.values():

        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1

    print(f"  art_manifest.json  {len(man)} entries  {kinds}")

    return man

def build_map():

    src = (HERE / "mapcrop.py").read_text(encoding="utf-8")

    m = re.search(r"PLACES\s*=\s*\{(.*?)\}", src, re.S)

    if not m:

        sys.exit("could not find PLACES in mapcrop.py")

    places = dict(re.findall(r'["\']([^"\']+)["\']\s*:\s*["\']([A-Z]\d+)["\']', m.group(1)))

    man, missing = {}, []

    for name, ref in places.items():

        f = IMAGES / f"map-{name}.jpg"

        if not f.exists():

            missing.append(f.name)

            continue

        man[name] = {"ref": ref, "file": f.name,

                     "kb": round(f.stat().st_size / 1024, 1)}

    full = IMAGES / "map-vallam-full.jpg"

    if not full.exists():

        sys.exit("map-vallam-full.jpg missing")

    with Image.open(full) as im:

        w, h = im.size

    man["_full"] = {"file": full.name, "w": w, "h": h,

                    "kb": round(full.stat().st_size / 1024, 1)}

    if missing:

        print(f"  !! map tiles referenced but absent: {missing}")

    (HERE / "map_manifest.json").write_text(json.dumps(man, indent=1) + "\n",

                                            encoding="utf-8")

    print(f"  map_manifest.json  {len(man)-1} tiles + the full plan "

          f"({w}x{h}, {man['_full']['kb']} KB)")

    return man

if __name__ == "__main__":

    build_art()

    build_map()

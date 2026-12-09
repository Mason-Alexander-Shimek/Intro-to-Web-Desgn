import re, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent

ROOT = HERE.parent

IMAGES = ROOT / "images"

DERIVED_SUFFIX = re.compile(r"-(240|800|1200)$")

DERIVED_EXT = {".avif", ".webp"}

def referenced():

    used = set()

    for p in ROOT.glob("*.html"):

        t = p.read_text(encoding="utf-8", errors="replace")

        for attr in re.findall(r'(?:src|srcset)\s*=\s*["\']([^"\']+)["\']', t):

            for part in attr.split(","):

                f = part.strip().split(" ")[0]

                if f.startswith("images/"):

                    used.add(f.split("/")[-1])

    return used

def main(dry=False):

    pages = list(ROOT.glob("*.html"))

    if not pages:

        sys.exit("no built pages found; run build/build_site.py first")

    used = referenced()

    doomed, kept_src = [], 0

    for f in sorted(IMAGES.glob("*")):

        if f.name in used:

            continue

        is_derived = f.suffix in DERIVED_EXT or DERIVED_SUFFIX.search(f.stem)

        if not is_derived:

            kept_src += 1

            continue

        doomed.append(f)

    freed = sum(f.stat().st_size for f in doomed)

    for f in doomed:

        print(f"  {'would remove' if dry else 'removed'}  {f.name:<30} "

              f"{f.stat().st_size/1024:7.1f} KB")

        if not dry:

            f.unlink()

    print(f"\n  {len(doomed)} unused derivative(s), {freed/1024:.0f} KB")

    print(f"  {len(used)} referenced file(s) kept, {kept_src} unreferenced source(s) kept")

    if kept_src:

        print("  (sources stay: they are the input images_opt.py regenerates from)")

if __name__ == "__main__":

    main(dry="--dry" in sys.argv)

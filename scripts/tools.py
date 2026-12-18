#!/usr/bin/env python3
"""Small helpers for the deck.

  python3 tools.py grid <screenshot.png> [--css-width 1440]
      Writes <name>-grid.png: the screenshot at CSS size with a labelled 100/50 px grid, to read
      the coordinates of UI elements for numbered callouts ("marks": [[n, x, y], ...]).

  python3 tools.py jpg <image> [--max 2400] [--crop x0,y0,x1,y1 --scale 2]
      Converts a screenshot to a compact JPG for upload, optionally cropping (CSS px * scale).

  python3 tools.py logos <dir-with-svg-or-png> <out-dir>
      Renders each official logo (svg/png) to a 512x512 transparent PNG with Playwright.

  python3 tools.py icon-add <name> [<name> ...] --from <lucide-react dir or lucide-static dir>
      Adds Lucide icons to assets/lucide-icons.json (from node_modules/lucide-react or lucide-static).

  python3 tools.py icons <name> [<name> ...]
      Renders the given icons on coloured badges into icons-preview.png to check they read well.

  python3 tools.py sheet <out.png> <img1> <img2> ...
      Contact sheet of screenshots with file names, to review a batch at once.
"""
from __future__ import annotations

import base64
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"


def cmd_grid(args):
    from PIL import Image, ImageDraw
    src = pathlib.Path(args[0])
    w = int(args[args.index("--css-width") + 1]) if "--css-width" in args else 1440
    im = Image.open(src).convert("RGB")
    h = round(im.size[1] * w / im.size[0])
    im = im.resize((w, h))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 100):
        d.line([(x, 0), (x, h)], fill=(255, 0, 0), width=1)
        d.text((x + 2, 2), str(x), fill="red")
    for y in range(0, h, 50):
        d.line([(0, y), (w, y)], fill=(255, 0, 0) if y % 100 == 0 else (255, 180, 180), width=1)
        d.text((2, y + 2), str(y), fill="red")
    out = src.with_name(src.stem + "-grid.png")
    im.save(out)
    print(out)


def cmd_jpg(args):
    from PIL import Image
    src = pathlib.Path(args[0])
    mx = int(args[args.index("--max") + 1]) if "--max" in args else 2400
    im = Image.open(src).convert("RGB")
    if "--crop" in args:
        sc = int(args[args.index("--scale") + 1]) if "--scale" in args else 2
        x0, y0, x1, y1 = (int(v) * sc for v in args[args.index("--crop") + 1].split(","))
        im = im.crop((x0, y0, x1, y1))
    im.thumbnail((mx, mx))
    out = src.with_suffix(".jpg")
    im.save(out, quality=88)
    print(out, im.size)


def browser():
    from playwright.sync_api import sync_playwright
    from preview import chromium_path
    p = sync_playwright().start()
    kw = {"executable_path": chromium_path()} if chromium_path() else {}
    return p, p.chromium.launch(**kw)


def cmd_logos(args):
    sys.path.insert(0, str(HERE))
    src, out = pathlib.Path(args[0]), pathlib.Path(args[1])
    out.mkdir(parents=True, exist_ok=True)
    p, b = browser()
    pg = b.new_page(viewport={"width": 512, "height": 512})
    for f in sorted(src.iterdir()):
        if f.suffix.lower() not in (".svg", ".png", ".jpg", ".webp"):
            continue
        mime = "svg+xml" if f.suffix.lower() == ".svg" else f.suffix.lower()[1:]
        data = base64.b64encode(f.read_bytes()).decode()
        pg.set_content(f"<html><body style='margin:0;background:transparent'><img src='data:image/{mime};base64,{data}' "
                       "style='width:512px;height:512px;object-fit:contain'></body></html>")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(out / f"{f.stem}.png"), omit_background=True)
        print(out / f"{f.stem}.png")
    b.close(); p.stop()


def parse_lucide_js(js: str) -> str | None:
    if "__iconNode = [" not in js:
        return None
    body = js[js.index("__iconNode = [") + 14: js.index("];\nconst")]
    els = []
    for tag, attrs in re.findall(r'\[\s*"(\w+)",\s*\{([^}]*)\}\s*\]', body):
        pairs = re.findall(r'(\w+):\s*"([^"]*)"', attrs)
        a = " ".join(f'{k}="{"#FFFFFF" if v == "currentColor" else v}"' for k, v in pairs if k != "key")
        els.append(f"<{tag} {a}/>")
    return "".join(els)


def cmd_icon_add(args):
    src = pathlib.Path(args[args.index("--from") + 1])
    names = [a for a in args[:args.index("--from")]]
    lib = json.loads((ASSETS / "lucide-icons.json").read_text())
    for n in names:
        js = src / "dist" / "esm" / "icons" / f"{n}.js"
        svg = src / "icons" / f"{n}.svg"
        inner = None
        if js.exists():
            text = js.read_text()
            inner = parse_lucide_js(text)
            if inner is None:
                m = re.search(r"from '\./([\w-]+)\.js'", text)
                if m:
                    inner = parse_lucide_js((js.parent / f"{m.group(1)}.js").read_text())
        elif svg.exists():
            text = svg.read_text()
            inner = re.sub(r"(?s)^.*?<svg[^>]*>|</svg>\s*$", "", text).strip().replace("currentColor", "#FFFFFF")
        if inner:
            lib[n] = inner
            print("added", n)
        else:
            print("not found", n)
    (ASSETS / "lucide-icons.json").write_text(json.dumps(lib, ensure_ascii=False, indent=0))


def cmd_icons(args):
    sys.path.insert(0, str(HERE))
    from build_deck import Builder, COLORS
    cols = list(COLORS)
    cells = "".join(
        f'<div style="display:inline-block;width:150px;margin:8px;text-align:center;font:13px Arial">'
        f'<div style="width:72px;height:72px;margin:0 auto;border-radius:20px;background:linear-gradient(135deg,{COLORS[cols[i % len(cols)]][0]},{COLORS[cols[i % len(cols)]][1]});'
        f'display:flex;align-items:center;justify-content:center">{Builder.icon(n, 38)}</div><div>{n}</div></div>'
        for i, n in enumerate(args))
    p, b = browser()
    pg = b.new_page(viewport={"width": 1000, "height": 600})
    pg.set_content(f"<html><body style='background:#F4F6F2'>{cells}</body></html>")
    pg.screenshot(path="icons-preview.png", full_page=True)
    b.close(); p.stop()
    print("icons-preview.png")


def cmd_sheet(args):
    from PIL import Image, ImageDraw
    out, files = args[0], args[1:]
    tiles = []
    for f in files:
        im = Image.open(f).convert("RGB")
        im.thumbnail((720, 720))
        tiles.append((pathlib.Path(f).name, im))
    cols = 3
    th = max(t[1].size[1] for t in tiles) + 24
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 720, rows * th), "white")
    d = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(tiles):
        x, y = (i % cols) * 720, (i // cols) * th
        sheet.paste(im, (x, y + 22))
        d.text((x + 6, y + 4), name, fill="red")
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)
    cmd, rest = sys.argv[1], sys.argv[2:]
    {"grid": cmd_grid, "jpg": cmd_jpg, "logos": cmd_logos, "icon-add": cmd_icon_add,
     "icons": cmd_icons, "sheet": cmd_sheet}[cmd](rest)

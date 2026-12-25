#!/usr/bin/env python3
"""Render a built deck to PNG files offline, to check layout before publishing.

    python3 preview.py --out <work-dir> --spec spec.json [--slides id1,id2] [--fonts]

Reads <work-dir>/project, writes <work-dir>/preview/NN-<id>.png and sheet-N.png (four slides per
sheet, half size) for a quick look. Images resolve from spec.images: "local:<key>" and
"/_blob/<id>" both map to the local file. Every other request is blocked, so fonts fall back to
Arial unless --fonts lets Google Fonts load (closer to the real viewer: Manrope runs wider).
<x-icon> and <x-shape> do not draw here; the real viewer draws them.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import pathlib

from playwright.sync_api import sync_playwright

from build_deck import BUILTIN_IMAGES

BASE_CSS = """* { margin: 0 } body { font: 32px/1.2 sans-serif }
body > section { width: 1920px !important; height: 1080px !important; overflow: hidden !important; box-sizing: border-box !important; position: relative; isolation: isolate }
section[hidden], aside, noscript { display: none !important }
h1 { font-size: 96px; font-weight: 600 } h2 { font-size: 64px; font-weight: 600 } h3 { font-size: 44px; font-weight: 600 }
p, li, h1, h2, h3, td, th { overflow-wrap: break-word; text-wrap: pretty }
x-shape, x-icon, x-embed { display: block }"""


def chromium_path() -> str | None:
    env = os.environ.get("CHROMIUM_PATH")
    if env:
        return env
    for pattern in ("~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell",
                    "~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"):
        found = sorted(glob.glob(os.path.expanduser(pattern)))
        if found:
            return found[-1]
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--slides", default="")
    ap.add_argument("--fonts", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    spec_path = pathlib.Path(a.spec).resolve()
    spec = json.loads(spec_path.read_text())
    deck = json.loads((out / "project" / "deck.json").read_text())
    want = [s for s in a.slides.split(",") if s] or deck["order"]
    files = {}
    images = dict(spec.get("images", {}))
    for key, name in BUILTIN_IMAGES.items():
        images[key] = {"path": str(out / "builtin" / name), **images.get(key, {})}
    for key, v in images.items():
        path = (spec_path.parent / v["path"]).resolve()
        files[f"local:{key}"] = path
        if v.get("blob"):
            files[v["blob"].rsplit("/", 1)[-1]] = path
    body = ""
    for sid in want:
        html = (out / "project" / "slides" / f"{sid}.html").read_text()
        for k in sorted(files, key=len, reverse=True):
            if k.startswith("local:"):
                html = html.replace(f'src="{k}"', f'src="/_img/{k[6:]}"')
        body += html
    fonts = "".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in deck.get("faces", {}).values() if f.get("href")) if a.fonts else ""
    page = f"<!doctype html><html><head><meta charset=utf-8>{fonts}<style>{BASE_CSS}</style><link rel=stylesheet href='/project/deck.css'></head><body>{body}</body></html>"
    by_key = {k[6:]: p for k, p in files.items() if k.startswith("local:")}
    by_blob = {k: p for k, p in files.items() if not k.startswith("local:")}

    def handle(route):
        url = route.request.url
        if url.startswith("http://deck.local/"):
            rest = url[len("http://deck.local/"):]
            if rest == "":
                return route.fulfill(body=page, content_type="text/html")
            if rest.startswith("project/"):
                return route.fulfill(path=str(out / rest), content_type="text/css" if rest.endswith(".css") else "text/plain")
            if rest.startswith("_img/") and rest[5:] in by_key:
                return route.fulfill(path=str(by_key[rest[5:]]))
            if rest.startswith("_blob/") and rest[6:] in by_blob:
                return route.fulfill(path=str(by_blob[rest[6:]]))
            return route.abort()
        if a.fonts and ("fonts.googleapis.com" in url or "fonts.gstatic.com" in url):
            return route.continue_()
        return route.abort()

    prev = out / "preview"
    prev.mkdir(exist_ok=True)
    for old in prev.glob("*.png"):
        old.unlink()
    with sync_playwright() as p:
        kwargs = {"executable_path": chromium_path()} if chromium_path() else {}
        browser = p.chromium.launch(**kwargs)
        ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, java_script_enabled=False)
        ctx.route("**/*", handle)
        page_ = ctx.new_page()
        page_.goto("http://deck.local/")
        page_.wait_for_timeout(1500 if a.fonts else 300)
        shots = []
        for i, sec in enumerate(page_.query_selector_all("body > section")):
            sec.scroll_into_view_if_needed()
            page_.wait_for_timeout(150)
            name = prev / f"{deck['order'].index(want[i]) + 1:02d}-{want[i]}.png"
            sec.screenshot(path=str(name), animations="disabled")
            shots.append(name)
            for chat in sec.query_selector_all(".wa-ph"):
                area = chat.query_selector(".wa-bd").bounding_box()
                last = chat.query_selector_all(".wa-bd > *")[-1].bounding_box()
                over = round(last["y"] + last["height"] - area["y"] - area["height"] + 6)
                if over > 0:
                    print(f"WARNING {want[i]}: chat '{chat.query_selector('.wa-nm').inner_text()}' is {over}px too tall, "
                          "shorten or drop a message")
            for el in sec.query_selector_all(".wa-col h3, .wa-nm, .wa-sub"):
                if el.evaluate("e => e.scrollWidth > e.clientWidth + 1"):
                    print(f"WARNING {want[i]}: '{el.inner_text()}' is wider than its phone, shorten it")
        browser.close()
    from PIL import Image
    for k in range(0, len(shots), 4):
        sheet = Image.new("RGB", (1920, 1080), "white")
        for j, f in enumerate(shots[k:k + 4]):
            sheet.paste(Image.open(f).resize((960, 540)), ((j % 2) * 960, (j // 2) * 540))
        sheet.save(prev / f"sheet-{k // 4 + 1}.png")
    print(f"{len(shots)} slides rendered into {prev}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

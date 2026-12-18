#!/usr/bin/env python3
"""Take product screenshots from a running local demo stand with Playwright.

    python3 capture.py plan.json

plan.json:
{
  "base_url": "http://127.0.0.1:5180",
  "out": "shots",                         # relative to plan.json
  "viewport": [1440, 900], "scale": 2, "locale": "ru-RU", "color_scheme": "light",
  "timezone": "America/New_York",         # optional; times on screen follow the browser's zone
  "login": {                              # optional; omit for public pages
    "path": "/login",
    "fill": {"input[type=email]": "demo@example.com", "input[type=password]": "$DEMO_PASSWORD"},
    "submit": "Enter",                    # a key, or a CSS selector to click
    "wait_url": "**/overview"
  },
  "shots": [
    {"name": "chats", "path": "/chats/123"},
    {"name": "deal", "path": "/deals", "do": [["text", "Some deal title"]], "crop": [0, 0, 1440, 900]},
    {"name": "long-chat", "path": "/chats/456", "height": 1420, "crop": [464, 0, 1440, 1185]}
  ]
}

Actions in "do", run in order, each followed by a short wait:
  ["text", "Exact text"]            click the first element with this exact text
  ["role", "tab", "Name"]           click by ARIA role and accessible name
  ["css", "selector"]               click the first match
  ["fill", "selector", "value"]     type into a field
  ["key", "Enter"]                  press a key
  ["wait", 1500]                    wait in ms
A value that starts with "$" is read from the environment, so passwords stay out of the plan.

Output: <out>/<name>.png (full window at the scale) and, with "crop" (CSS px of the window),
<out>/<name>.jpg cut to that box, at most 2800 px wide. The script prints the final url of each
shot, which is how you learn ids created on the stand (e.g. a deal page opened by its title).
"""
from __future__ import annotations

import glob
import json
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright


def chromium_path():
    env = os.environ.get("CHROMIUM_PATH")
    if env:
        return env
    for pattern in ("~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell",
                    "~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"):
        found = sorted(glob.glob(os.path.expanduser(pattern)))
        if found:
            return found[-1]
    return None


def val(v):
    return os.environ.get(v[1:], "") if isinstance(v, str) and v.startswith("$") else v


def main() -> int:
    plan_path = pathlib.Path(sys.argv[1]).resolve()
    plan = json.loads(plan_path.read_text())
    out = (plan_path.parent / plan.get("out", "shots")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    vw, vh = plan.get("viewport", [1440, 900])
    scale = plan.get("scale", 2)
    base = plan["base_url"].rstrip("/")
    from PIL import Image
    with sync_playwright() as p:
        kwargs = {"executable_path": chromium_path()} if chromium_path() else {}
        browser = p.chromium.launch(**kwargs)
        extra = {"timezone_id": plan["timezone"]} if plan.get("timezone") else {}
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=scale,
                                  locale=plan.get("locale", "ru-RU"), color_scheme=plan.get("color_scheme", "light"),
                                  **extra)
        page = ctx.new_page()
        login = plan.get("login")
        if login:
            page.goto(base + login.get("path", "/login"))
            page.wait_for_timeout(1500)
            for sel, v in login["fill"].items():
                page.fill(sel, val(v))
            submit = login.get("submit", "Enter")
            if submit[:1].isupper() and " " not in submit and not submit.startswith((".", "#", "[")):
                page.keyboard.press(submit)
            else:
                page.click(submit)
            if login.get("wait_url"):
                page.wait_for_url(login["wait_url"], timeout=30000)
            page.wait_for_timeout(2000)
        for shot in plan["shots"]:
            name = shot["name"]
            try:
                page.set_viewport_size({"width": vw, "height": shot.get("height", vh)})
                if shot.get("path"):
                    page.goto(base + shot["path"])
                    page.wait_for_timeout(shot.get("settle", 2500))
                for act in shot.get("do", []):
                    kind = act[0]
                    if kind == "text":
                        page.get_by_text(act[1], exact=True).first.click()
                    elif kind == "role":
                        page.get_by_role(act[1], name=act[2]).first.click()
                    elif kind == "css":
                        page.locator(act[1]).first.click()
                    elif kind == "fill":
                        page.locator(act[1]).first.fill(val(act[2]))
                    elif kind == "key":
                        page.keyboard.press(act[1])
                    elif kind == "wait":
                        page.wait_for_timeout(act[1])
                        continue
                    page.wait_for_timeout(1200)
                page.wait_for_timeout(800)
                png = out / f"{name}.png"
                page.screenshot(path=str(png))
                if shot.get("crop"):
                    x0, y0, x1, y1 = shot["crop"]
                    im = Image.open(png).convert("RGB").crop((x0 * scale, y0 * scale, x1 * scale, y1 * scale))
                    im.thumbnail((2800, 2800))
                    im.save(out / f"{name}.jpg", quality=88)
                print("ok", name, page.url)
            except Exception as exc:  # keep going: one broken step should not cost the other shots
                print("FAIL", name, str(exc).splitlines()[0])
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Build a deck for the claude.ai Slides artifact type from a JSON spec.

    python3 build_deck.py spec.json --out <work-dir>

Writes <work-dir>/project/deck.json, project/deck.css and project/slides/<id>.html, the exact
files the Slides type serves, plus <work-dir>/images-to-upload.json with the image keys that
have no uploaded blob yet. See references/spec-format.md for every slide kind and field.

Images: each slide names an image by key; spec["images"][key] has "path" (relative to the spec)
and, once uploaded, "blob" ("/_blob/<id>"). Until then the slide gets src="local:<key>", which
preview.py resolves; the Slides type accepts only /_blob/ urls, so upload before publishing.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
ICONS = json.loads((ASSETS / "lucide-icons.json").read_text())

# Badge colours: (gradient start, gradient end). White icons sit on them.
COLORS = {
    "green": ("#10B981", "#047857"), "blue": ("#3B82F6", "#1D4ED8"), "violet": ("#8B5CF6", "#6D28D9"),
    "orange": ("#F97316", "#C2410C"), "amber": ("#F59E0B", "#B45309"), "teal": ("#14B8A6", "#0F766E"),
    "pink": ("#EC4899", "#BE185D"), "red": ("#EF4444", "#B91C1C"), "indigo": ("#6366F1", "#4338CA"),
    "sky": ("#0EA5E9", "#0369A1"), "slate": ("#64748B", "#334155"), "cyan": ("#06B6D4", "#0E7490"),
}
TONE_HEX = {k: v[0] for k, v in COLORS.items()}
# The Slides type draws only these names in <x-icon>; any other name renders nothing.
X_ICONS = set("Activity Book Chart Chat Check CheckCircle Clock Cloud Code Database Globe "
              "GraduationCap Home Key Lightbulb Lightning Link Lock PaperPlane Play Search Settings "
              "Star ThumbsUp Tool Trust Users Verified Warning Wrench".split())

# Images that ship with the skill: key -> file in assets/. The build copies them next to its output,
# so they upload from the work folder like any other image.
BUILTIN_IMAGES = {"wa-wall": "wa-wall.png"}

# WhatsApp look of the problem slide. The glyphs outside the Lucide set are drawn here.
WA_BACK = '<path d="m15 18-6-6 6-6"/>'
WA_STICKER = ('<path d="M15.5 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V8.5Z"/>'
              '<path d="M15 3v4a2 2 0 0 0 2 2h4"/>')
WA_TICKS = ('<svg data-alt="decorative" width="24" height="16" viewBox="0 0 24 16" fill="none" stroke="#53BDEB" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1.5 8.5 5.5 12.5 14 3.5"/>'
            '<path d="M10.5 11.5 11.5 12.5 20 3.5"/></svg>')
WA_STATUS = ('<svg data-alt="decorative" width="92" height="20" viewBox="0 0 92 20"><g fill="#111B21">'
             '<rect x="0" y="12" width="4" height="6" rx="1"/><rect x="6" y="9" width="4" height="9" rx="1"/>'
             '<rect x="12" y="6" width="4" height="12" rx="1"/><rect x="18" y="3" width="4" height="15" rx="1"/>'
             '<path d="M42 17.5 45.2 14a4.6 4.6 0 0 0-6.4 0Z"/><rect x="62" y="5" width="20" height="11" rx="2"/>'
             '<rect x="87" y="8" width="2" height="5" rx="1"/></g><g fill="none" stroke="#111B21">'
             '<path d="M36.3 11.2a8.2 8.2 0 0 1 11.4 0M33.2 7.9a12.6 12.6 0 0 1 17.6 0" stroke-width="2.2" '
             'stroke-linecap="round"/><rect x="59.5" y="2.5" width="25" height="16" rx="4.5" stroke-width="1.3"/></g></svg>')
WA_TAIL = {
    "in": '<svg data-alt="decorative" width="10" height="16" viewBox="0 0 10 16"><path d="M10 0H2.2C.6 0-.2 1.8.9 3L10 13Z" fill="#FFFFFF"/></svg>',
    "out": '<svg data-alt="decorative" width="10" height="16" viewBox="0 0 10 16"><path d="M0 0H7.8C9.4 0 10.2 1.8 9.1 3L0 13Z" fill="#D9FDD3"/></svg>',
}
# Avatar kind -> (icon, circle, icon colour)
WA_AVATARS = {
    "group": ("users-round", "#D6E9F8", "#2F7DB5"), "person": ("user-round", "#FBE3CF", "#C06A24"),
    "client": ("user-round", "#D5F0E1", "#1F8A5B"), "ai": ("sparkles", "#E6DEFB", "#6D4BD0"),
}
WA_NAME_COLORS = ("#C4532D", "#6D28D9", "#0F766E", "#B4236A")  # senders in a group, in order of appearance
WA_INPUT = {"ru": "Сообщение", "en": "Message"}


class SpecError(Exception):
    pass


class Builder:
    def __init__(self, spec: dict, spec_dir: pathlib.Path):
        self.spec = spec
        self.spec_dir = spec_dir
        self.images = dict(spec.get("images", {}))
        self.brand = spec.get("brand", {})
        self.missing_blobs: set[str] = set()

    # ---------- helpers ----------
    def img(self, key: str) -> str:
        if key not in self.images:
            raise SpecError(f"image key '{key}' is not in spec.images")
        blob = self.images[key].get("blob")
        if blob:
            return blob
        self.missing_blobs.add(key)
        return f"local:{key}"

    @staticmethod
    def icon(name: str, size: int = 30) -> str:
        if name not in ICONS:
            close = [n for n in ICONS if name.split("-")[0] in n][:8]
            raise SpecError(f"icon '{name}' is not bundled; close ones: {close}. "
                            "Add it with scripts/tools.py icon-add <name> --from <lucide-react or lucide-static dir>.")
        s = size / 24
        return (f'<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}" data-alt="decorative">'
                f'<g transform="scale({s:.4f})" fill="none" stroke="#FFFFFF" stroke-width="2" '
                f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g></svg>')

    def badge(self, icon: str, color: str, big: bool = False, cls: str = "ic") -> str:
        if color not in COLORS:
            raise SpecError(f"colour '{color}' unknown; use one of {sorted(COLORS)}")
        size = 38 if big else 30
        extra = " big" if big and cls == "ic" else ""
        return f'<div class="{cls}{extra} c-{color}">{self.icon(icon, size)}</div>'

    @staticmethod
    def head(s: dict, default_icon: str) -> str:
        chip_icon = s.get("chip_icon", default_icon)
        if chip_icon not in X_ICONS:
            raise SpecError(f"chip_icon '{chip_icon}' is not an <x-icon> name; use one of {sorted(X_ICONS)}")
        return (f'<div class="head"><div class="chip"><x-icon name="{chip_icon}"></x-icon><p>{s["chip"]}</p></div>'
                f'<h2>{s["title"]}</h2></div>')

    @staticmethod
    def foot(source: str | None = None) -> str:
        src = f'<p class="src">{source}</p>' if source else ""
        return f'<div class="foot">{src}<p class="pn"></p></div>'

    def feat(self, it: dict) -> str:
        return (f'<div class="feat">{self.badge(it["icon"], it["color"])}'
                f'<div class="ft"><h3>{it["title"]}</h3><p>{it["text"]}</p></div></div>')

    def frame(self, shot: dict, w: int, h: int, bar: bool = True, marks: list | None = None) -> str:
        bar_html = ('<div class="bar"><div class="dot"></div><div class="dot"></div><div class="dot"></div></div>'
                    if bar else "")
        top = 32 if bar else 0
        mk = ""
        if marks:
            scale = w / shot.get("src_w", 1440)
            for n, x, y in marks:
                mk += (f'<div class="mk" style="left:{round(x * scale - 22)}px;top:{round(top + y * scale - 22)}px">'
                       f'<p>{n}</p></div>')
        return (f'<div class="frame" style="width:{w}px">{bar_html}'
                f'<img src="{self.img(shot["img"])}" alt="{shot["alt"]}" style="width:{w}px;height:{h}px">{mk}</div>')

    def logo_tile(self, it: dict) -> str:
        if it.get("fox") or it.get("brand"):
            art = f'<div class="lg-fox"><img src="{self.img(self.brand["logo"])}" alt="Логотип {self.brand.get("name", "")}"></div>'
        elif it.get("logo"):
            art = f'<img src="{self.img(it["logo"])}" alt="Логотип {it["name"]}">'
        else:
            art = self.badge(it["icon"], it.get("color", "teal"), cls="lg-ic")
        note = f'<p class="lnote">{it["note"]}</p>' if it.get("note") else ""
        return f'<div class="lg-tile">{art}<p>{it["name"]}</p>{note}</div>'

    # ---------- slide kinds ----------
    def k_cover(self, s):
        shot = s["shot"]
        phone = ""
        if s.get("phone"):
            p = s["phone"]
            phone = f'<div class="cv-phone"><img src="{self.img(p["img"])}" alt="{p["alt"]}"></div>'
        tags = ""
        if s.get("tags"):
            tags = '<div class="cv-tags">' + "".join(f'<p class="tag">{t}</p>' for t in s["tags"]) + "</div>"
        foot = f'<p class="cv-foot">{s["foot"]}</p>' if s.get("foot") else ""
        return ("dark cover", f'''<img class="cv-logo" src="{self.img(self.brand["logo"])}" alt="Логотип {self.brand.get("name", "")}">
<p class="cv-brand">{self.brand.get("name", "")}</p>
<h1 class="cv-title">{s["title"]}</h1>
<p class="cv-sub">{s.get("subtitle", "")}</p>
{tags}
<div class="cv-shot">{self.frame(shot, shot.get("w", 860), shot.get("h", 538))}</div>
{phone}{foot}''')

    @staticmethod
    def wa_icon(name: str, color: str, size: int, width: float = 1.8) -> str:
        return (f'<svg data-alt="decorative" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
                f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">{ICONS.get(name, name)}</svg>')

    def wa_messages(self, items: list, where: str) -> str:
        rows, prev, colors = "", None, {}
        for m in items:
            if m["t"] == "chip":
                rows += f'<p class="wa-day">{m["text"]}</p>\n'
                prev = None
                continue
            side = m["t"]
            if side not in WA_TAIL:
                raise SpecError(f"{where}: item type '{side}' unknown; use chip, in or out")
            if not m.get("time"):
                raise SpecError(f"{where}: message '{m['text'][:30]}' needs a time, e.g. \"11:20\"")
            who = m.get("who") if side == "in" else None
            first = (side, who) != prev  # only the first bubble in a row has a tail and a name
            prev = (side, who)
            name = ""
            if who:
                color = m.get("who_color") or colors.setdefault(who, WA_NAME_COLORS[len(colors) % len(WA_NAME_COLORS)])
                name = f'<p class="wa-name" style="color:{color}">{who}</p>' if first else ""
            # the no-break spaces keep room for the time on the last line, as WhatsApp does
            text = m["text"] + "&nbsp;" * (13 if side == "out" else 9)
            meta = f'<div class="wa-meta"><p>{m["time"]}</p>{WA_TICKS if side == "out" else ""}</div>'
            bubble = f'<div class="wa-b wa-b{side}{"" if first else " wa-next"}">{name}<p class="wa-t">{text}</p>{meta}</div>'
            tail = WA_TAIL[side] if first else ""
            rows += f'<div class="wa-r wa-{side}">{tail + bubble if side == "in" else bubble + tail}</div>\n'
        return rows

    def k_problem(self, s):
        if len(s["cards"]) != 3:
            raise SpecError("problem: exactly 3 chats fit")
        field = s.get("input", WA_INPUT.get(self.spec.get("lang", "ru"), WA_INPUT["en"]))
        dark = "#111B21"
        cols = ""
        for c in s["cards"]:
            chat = c["chat"]
            where = f"problem, chat '{chat['name']}'"
            kind = chat.get("avatar", "person")
            if kind not in WA_AVATARS:
                raise SpecError(f"{where}: avatar '{kind}' unknown; use one of {sorted(WA_AVATARS)}")
            icon, circle, ink = WA_AVATARS[kind]
            rows = self.wa_messages(chat["items"], where)
            clock = chat.get("clock") or [m["time"] for m in chat["items"] if m.get("time")][-1]
            cols += f'''<div class="wa-col">
<h3>{c["title"]}</h3>
<div class="wa-ph">
<img class="wa-wall" src="{self.img("wa-wall")}" alt="" data-alt="decorative">
<div class="wa-st"><p>{clock}</p>{WA_STATUS}</div>
<div class="wa-hd">{self.wa_icon(WA_BACK, dark, 30, 2.2)}<div class="wa-av" style="background:{circle}">{self.wa_icon(icon, ink, 28, 2)}</div><div class="wa-who"><p class="wa-nm">{chat["name"]}</p><p class="wa-sub">{chat["sub"]}</p></div>{self.wa_icon("video", dark, 30)}{self.wa_icon("phone", dark, 26)}</div>
<div class="wa-bd">{rows}</div>
<div class="wa-bar">{self.wa_icon("plus", dark, 32)}<div class="wa-fld"><p>{field}</p>{self.wa_icon(WA_STICKER, "#667781", 24)}</div>{self.wa_icon("camera", dark, 28)}{self.wa_icon("mic", dark, 28)}</div>
</div>
</div>
'''
        return ("s", self.head(s, "Warning") + f'\n<div class="wa-cols">\n{cols}</div>\n' + self.foot())

    def k_modules(self, s):
        mods = "".join(f'<div class="mod">{self.badge(m["icon"], m["color"], big=True)}<h3>{m["title"]}</h3><p>{m["text"]}</p></div>'
                       for m in s["items"])
        note = f'<p class="note">{s["note"]}</p>' if s.get("note") else ""
        return ("s", self.head(s, "CheckCircle") + f'\n<div class="mods">{mods}</div>\n{note}' + self.foot())

    def k_flow(self, s):
        ins, outs = s["inputs"], s["outcomes"]
        if len(ins) > 5 or len(outs) > 3:
            raise SpecError("flow: at most 5 inputs and 3 outcomes fit")
        hub_c = 273  # hub vertical centre in the drawing's local space (y = abs - 262)
        paths = []
        for i, _ in enumerate(ins):
            y0 = 38 + i * 106 + 42
            y1 = hub_c + round(40 * (i - (len(ins) - 1) / 2))
            paths.append(f'<path d="M282 {y0} C 380 {y0}, 370 {y1}, 462 {y1}" stroke="#8FE0BC" stroke-opacity="0.75" stroke-width="3" fill="none"/>'
                         f'<polygon points="472,{y1} 459,{y1 - 7} 459,{y1 + 7}" fill="#8FE0BC" fill-opacity="0.9"/>')
        for j, o in enumerate(outs):
            y0 = hub_c + round(40 * (j - (len(outs) - 1) / 2))
            y1 = 38 + j * 170 + 75
            c = TONE_HEX[o.get("tone", o["color"])]
            paths.append(f'<path d="M974 {y0} C 1070 {y0}, 1070 {y1}, 1160 {y1}" stroke="{c}" stroke-width="3.5" fill="none"/>'
                         f'<polygon points="1172,{y1} 1158,{y1 - 8} 1158,{y1 + 8}" fill="{c}"/>')
        if s.get("band"):
            paths.append('<path d="M722 486 L722 566" stroke="#60A5FA" stroke-width="3" stroke-dasharray="7 7" fill="none"/>'
                         '<polygon points="722,576 714,563 730,563" fill="#60A5FA"/>')
        drawing = (f'<svg class="hw-lines" viewBox="0 0 1664 682" width="1664" height="682" aria-label="{s.get("aria", "Схема пути обращения")}">'
                   + "".join(paths) + "</svg>")
        pills = ""
        for it in ins:
            if it.get("brand") or it.get("fox"):
                art = f'<div class="hw-fox"><img src="{self.img(self.brand["logo"])}" alt="Логотип {self.brand.get("name", "")}"></div>'
            elif it.get("logo"):
                art = f'<img class="hw-logo" src="{self.img(it["logo"])}" alt="Логотип {it["name"]}">'
            else:
                art = self.badge(it["icon"], it.get("color", "teal"))
            pills += f'<div class="hw-pill">{art}<p>{it["name"]}</p></div>'
        hub = s["hub"]
        rows = "".join(f'<div class="hw-agent">{self.badge(r["icon"], r["color"])}<div class="ft"><h3>{r["name"]}</h3><p>{r["role"]}</p></div></div>\n'
                       for r in hub["rows"])
        cards = ""
        tone_cls = {"amber": "o-team", "green": "o-done", "red": "o-lost"}
        for o in outs:
            cards += (f'<div class="hw-card {tone_cls.get(o.get("tone", o["color"]), "")}">{self.badge(o["icon"], o["color"])}'
                      f'<div class="ft"><h3>{o["title"]}</h3><p>{o["text"]}</p></div></div>\n')
        band = ""
        if s.get("band"):
            b = s["band"]
            band = f'<div class="hw-band">{self.badge(b["icon"], b["color"])}<p><b>{b["bold"]}</b> {b["text"]}</p></div>'
        labels = s.get("labels", {})
        body = f'''{drawing}
<div class="hw-col">
<p class="hw-label">{labels.get("inputs", "Клиенты пишут")}</p>
{pills}
</div>
<div class="hw-hub">
<div class="hw-hubhead"><img src="{self.img(self.brand["logo"])}" alt="Логотип {self.brand.get("name", "")}"><div><h3>{hub["title"]}</h3><p>{hub.get("subtitle", "")}</p></div></div>
{rows}</div>
<div class="hw-outs">
<p class="hw-label">{labels.get("outcomes", "Чем заканчивается")}</p>
{cards}</div>
{band}'''
        return ("dark s", self.head(s, "Play") + "\n" + body + "\n" + self.foot())

    def k_feature(self, s):
        shot = s["shot"]
        w, h = shot.get("w", 1000), shot.get("h", 625)
        text_w = 1664 - 64 - w
        if s.get("legend"):
            col = "".join(f'<div class="lg"><div class="mks"><p>{i}</p></div><div class="ft"><h3>{it["title"]}</h3><p>{it["text"]}</p></div></div>'
                          for i, it in enumerate(s["legend"], 1))
        else:
            col = "\n".join(self.feat(it) for it in s["items"])
        dense = " dense" if len(s.get("items", s.get("legend", []))) > 4 else ""
        style = f' style="width:{text_w}px"' if text_w != 600 else ""
        body = (f'<div class="row">\n<div class="col-text{dense}"{style}>\n{col}\n</div>\n'
                f'{self.frame(shot, w, h, bar=shot.get("bar", True), marks=s.get("marks"))}\n</div>')
        return ("s", self.head(s, s.get("chip_icon", "Star")) + "\n" + body + self.foot())

    def k_trio(self, s):
        cols = "".join(f'<div class="tcol">{self.frame(c, c["w"], c["h"], bar=False)}<h3>{c["title"]}</h3><p>{c["text"]}</p></div>\n'
                       for c in s["cols"])
        return ("s", self.head(s, "Tool") + f'\n<div class="trio">\n{cols}</div>' + self.foot())

    def k_wide(self, s):
        shot = s["shot"]
        feats = "\n".join(self.feat(it) for it in s["items"])
        return ("s", self.head(s, "CheckCircle") + f'\n<div class="wideshot">{self.frame(shot, shot.get("w", 1400), shot.get("h", 447), bar=False)}</div>\n'
                f'<div class="feats3">\n{feats}\n</div>' + self.foot())

    def k_duo(self, s):
        cols = "".join(f'<div class="dcol">{self.frame(c, 780, 488)}<h3>{c["title"]}</h3><p>{c["text"]}</p></div>\n' for c in s["cols"])
        return ("s", self.head(s, "Home") + f'\n<div class="duo">\n{cols}</div>' + self.foot())

    def k_showcase(self, s):
        left, right = s["left"], s["right"]
        cards = "".join(f'<div class="ty{" acc" if c.get("accent") else ""}"><h3>{c["title"]}</h3><p>{c["text"]}</p></div>\n' for c in s["cards"])
        body = (f'<div class="row">\n{self.frame(left, left.get("w", 480), left.get("h", 651), bar=False)}\n<div class="col-right">\n'
                f'{self.frame(right, right.get("w", 1000), right.get("h", 293), bar=False)}\n<div class="types">\n{cards}</div>\n</div>\n</div>')
        return ("s", self.head(s, "Users") + "\n" + body + self.foot())

    def k_logos(self, s):
        groups = s["groups"]
        def grp(g):
            return f'<div><p class="glabel">{g["label"]}</p><div class="logos">\n' + "".join(self.logo_tile(i) for i in g["items"]) + "\n</div></div>"
        first, rest = groups[0], groups[1:]
        body = '<div class="igroups">' + grp(first)
        if rest:
            body += '\n<div class="irow">' + "\n".join(grp(g) for g in rest) + "</div>"
        body += "</div>"
        note = f'\n<p class="note">{s["note"]}</p>' if s.get("note") else ""
        return ("s", self.head(s, "Link") + "\n" + body + note + self.foot())

    def k_tiles(self, s):
        tiles = "".join(f'<div class="tile">{self.badge(t["icon"], t["color"])}<h3>{t["title"]}</h3><p>{t["text"]}</p></div>\n' for t in s["items"])
        return ("s", self.head(s, "Star") + f'\n<div class="tiles4">\n{tiles}</div>' + self.foot())

    def k_industries(self, s):
        tiles = "".join(f'<div class="ctile">{self.badge(t["icon"], t["color"])}<div class="ft"><h3>{t["title"]}</h3><p>{t["text"]}</p></div></div>'
                        for t in s["items"])
        note = f'<p class="note">{s["note"]}</p>' if s.get("note") else ""
        return ("s", self.head(s, "Users") + f'<div class="tiles3">{tiles}</div>{note}' + self.foot())

    def k_stats(self, s):
        stats = "".join(f'<div class="stat"><p class="big">{x["big"]}</p><p>{x["text"]}</p></div>\n' for x in s["stats"])
        chart = s.get("chart")
        chart_html = ""
        if chart:
            top = max(b["value"] for b in chart["bars"]) or 1
            bars = "".join(f'<div class="bar-col"><p class="bar-v">{b.get("display", b["value"])}</p>'
                           f'<div class="bar{" hot" if b.get("hot") else ""}" style="height:{max(6, round(400 * b["value"] / top))}px"></div>'
                           f'<p class="bar-l">{b["label"]}</p></div>\n' for b in chart["bars"])
            chart_html = f'<div class="chart">\n<h3>{chart["title"]}</h3>\n<div class="bars">\n{bars}</div>\n</div>\n'
        body = f'<div class="traction">\n<div class="stats">\n{stats}</div>\n{chart_html}</div>'
        return ("dark s", self.head(s, "Chart") + "\n" + body + "\n" + self.foot(s.get("source")))

    def k_market(self, s):
        cols = ""
        for c in s["cols"]:
            second = f'<p class="mbig2">{c["big2"]}</p><p>{c["text2"]}</p>' if c.get("big2") else ""
            cols += f'<div class="mcol"><p class="mlabel">{c["label"]}</p><p class="mbig">{c["big"]}</p><p>{c["text"]}</p>{second}</div>\n'
        src = f'<p class="msrc">{s["sources"]}</p>' if s.get("sources") else ""
        return ("s", self.head(s, "Globe") + f'\n<div class="market">\n{cols}</div>\n{src}' + self.foot())

    def k_pricing(self, s):
        plans = ""
        for p in s["plans"]:
            per = f'<p class="per">{p["per"]}</p>' if p.get("per") else ""
            items = "".join(f'<div class="pi"><x-icon name="Check"></x-icon><p>{i}</p></div>' for i in p["items"])
            plans += f'<div class="plan"><h3>{p["name"]}</h3><div class="prow"><p class="price">{p["price"]}</p>{per}</div><div class="plist">{items}</div></div>'
        pills = "".join(f'<p class="pill">{x}</p>' for x in s.get("pills", []))
        return ("s", self.head(s, "Key") + f'<div class="plans">{plans}</div><div class="pnotes">{pills}</div>' + self.foot())

    def k_roadmap(self, s):
        cards = ""
        for i, c in enumerate(s["cards"], 1):
            bullets = "".join(f'<div class="pi"><x-icon name="Check"></x-icon><p>{b}</p></div>\n' for b in c["bullets"])
            cards += (f'<div class="dcard">\n<div class="dhead">{self.badge(c["icon"], c["color"], big=True)}<div><p class="dnum">{i:02d}</p>'
                      f'<h3>{c["title"]}</h3></div></div>\n<div class="dlist">\n{bullets}</div>\n</div>\n')
        return ("s", self.head(s, "Lightbulb") + f'\n<div class="dgrid">\n{cards}</div>\n' + self.foot())

    def k_contact(self, s):
        lines = "".join(f'<div class="end-c"><p class="mint">{l["label"]}</p><p>{l["value"]}</p></div>\n' for l in s["lines"])
        return ("dark cover", f'''<img class="end-logo" src="{self.img(self.brand["logo"])}" alt="Логотип {self.brand.get("name", "")}">
<div class="end-text">
<div class="chip"><x-icon name="{s.get("chip_icon", "PaperPlane")}"></x-icon><p>{s.get("chip", "Начать")}</p></div>
<h1>{s["title"]}</h1>
<p class="end-lead">{s.get("lead", "")}</p>
{lines}</div>''')

    # ---------- build ----------
    def build(self, out: pathlib.Path) -> list[str]:
        slides_dir = out / "project" / "slides"
        slides_dir.mkdir(parents=True, exist_ok=True)
        for key, name in BUILTIN_IMAGES.items():
            copy = out.resolve() / "builtin" / name
            copy.parent.mkdir(exist_ok=True)
            shutil.copyfile(ASSETS / name, copy)
            self.images[key] = {"path": str(copy), **self.images.get(key, {})}
        lang = self.spec.get("lang", "ru")
        order = []
        for s in self.spec["slides"]:
            kind = s["kind"]
            fn = getattr(self, f"k_{kind}", None)
            if fn is None:
                raise SpecError(f"slide '{s.get('id')}': unknown kind '{kind}'")
            try:
                cls, body = fn(s)
            except KeyError as exc:
                raise SpecError(f"slide '{s.get('id')}' ({kind}) misses field {exc}") from None
            notes = f'\n<aside>{s["notes"]}</aside>' if s.get("notes") else ""
            html = f'<section id="{s["id"]}" class="{cls}" lang="{lang}">\n{body}{notes}\n</section>\n'
            (slides_dir / f'{s["id"]}.html').write_text(html)
            order.append(s["id"])
        fonts = self.spec.get("fonts", {"heading": "Manrope", "text": "Inter"})
        faces = {}
        for fam, weights in ((fonts["heading"], "400..800"), (fonts["text"], "400;600")):
            faces[fam.lower().replace(" ", "-")] = {
                "family": fam,
                "href": f"https://fonts.googleapis.com/css2?family={fam.replace(' ', '+')}:wght@{weights}&display=swap",
            }
        sections = {f"s{i}": sec for i, sec in enumerate(self.spec.get("sections", []), 1)} or {
            "s1": {"description": self.spec["title"], "start": order[0]}}
        deck = {
            "v": 5, "createdOnFiles": {"v": 1, "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
            "lists": "css", "format": {"v": 1, "shared": ["project/deck.css"]},
            "title": self.spec["title"], "order": order, "cover": order[0], "sections": sections,
            "faces": faces, "designSystems": [],
        }
        (out / "project" / "deck.json").write_text(json.dumps(deck, ensure_ascii=False, indent=1))
        css = (ASSETS / "deck.css").read_text()
        if fonts != {"heading": "Manrope", "text": "Inter"}:
            css = css.replace("'Manrope'", f"'{fonts['heading']}'").replace("'Inter'", f"'{fonts['text']}'")
        palette = self.spec.get("palette", {})
        if palette:
            css += "\n/* brand palette from the spec */\n:root { " + " ".join(f"--{k}: {v};" for k, v in palette.items()) + " }\n"
        (out / "project" / "deck.css").write_text(css)
        todo = {k: str((self.spec_dir / self.images[k]["path"]).resolve()) for k in sorted(self.missing_blobs)}
        (out / "images-to-upload.json").write_text(json.dumps(todo, ensure_ascii=False, indent=1))
        return order


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    spec_path = pathlib.Path(a.spec).resolve()
    spec = json.loads(spec_path.read_text())
    try:
        order = Builder(spec, spec_path.parent).build(pathlib.Path(a.out))
    except SpecError as exc:
        print(f"spec error: {exc}", file=sys.stderr)
        return 1
    todo = json.loads((pathlib.Path(a.out) / "images-to-upload.json").read_text())
    print(f"built {len(order)} slides into {a.out}/project")
    if todo:
        print(f"{len(todo)} images have no blob yet: upload them, put the urls into spec.images[key].blob, rebuild "
              f"(list: {a.out}/images-to-upload.json)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

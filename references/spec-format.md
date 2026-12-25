# spec.json format

`scripts/build_deck.py` reads one JSON file and writes the Slides files. The full working example is
`examples/enji-chat/spec.json` (21 slides, every kind below). Text fields accept inline HTML
(`&nbsp;`, `<b>`), so keep a price or a short phrase on one line with `&nbsp;`.

## Top level

```json
{
  "title": "Product - презентация продукта",
  "lang": "ru",
  "fonts": {"heading": "Manrope", "text": "Inter"},
  "palette": {"accent": "#046C4E", "dark": "#0B2A20", "mint": "#8FE0BC"},
  "brand": {"name": "Product", "logo": "logo-white"},
  "images": {"logo-white": {"path": "screens/logo-white.png", "blob": "/_blob/..."}},
  "sections": [{"description": "One sentence about this part", "start": "cover"}],
  "slides": [ ... ]
}
```

- `fonts`: Google Fonts families. Both must have the deck's script (Cyrillic: Manrope, Inter,
  Rubik, Onest; Space Grotesk has no Cyrillic).
- `palette`: optional overrides of the CSS variables in assets/deck.css (`--dark`, `--light`,
  `--accent`, `--accent-soft`, `--mint`, `--ink`, `--body`, `--body-dark`, `--muted`, `--line`).
  Keep text contrast at 4.5:1. The default is a deep green brand.
- `brand.logo`: an image key of a white logo on a transparent background (shown on dark slides and in
  the flow hub). Make it from the product's logo with Pillow if only a dark/opaque one exists.
- `images[key].path` is relative to spec.json. `blob` is filled after upload; until then the slide
  gets `local:<key>` and only the preview can show it.
- `sections`: each `start` must be an existing slide id.

## Common slide fields

`id` (letters, digits, `-`), `kind`, `chip` (small section label above the title), `chip_icon`
(one of the `<x-icon>` names: Activity Book Chart Chat Check CheckCircle Clock Cloud Code Database Globe
GraduationCap Home Key Lightbulb Lightning Link Lock PaperPlane Play Search Settings Star ThumbsUp Tool
Trust Users Verified Warning Wrench), `title` (one line at 56 px: about 45 characters), `notes`
(speaker notes, visible to anyone with the deck).

Icon items everywhere: `{"icon": "<lucide name>", "color": "<colour>", "title": "...", "text": "..."}`.
Colours: green, blue, violet, orange, amber, teal, pink, red, indigo, sky, slate, cyan. Keep one
meaning per colour across the deck (we used: green = conversations/money/done, blue = people/contacts,
violet = AI/statuses/pipelines, orange = analytics/results, amber = time/scores, red = goals/loss,
pink = voice/broadcasts, teal = forms/imports, indigo = documents, sky = search/travel,
slate = settings/security, cyan = languages).

## Kinds

**cover** (dark): `title`, `subtitle`, `shot {img, alt, w=860, h=538}` (desktop screenshot in a window
frame), optional `phone {img, alt}` (mobile screenshot in a phone frame overlapping the desktop one),
optional `tags []`, `foot`. Title: 4 lines at most at 80 px in 760 px.

**problem**: three WhatsApp chats on phone screens. `cards` × 3 (exactly), each
`{title, chat: {name, sub, avatar, items: [...]}}`:
- `title`: one line above the phone, about 30 characters.
- `name`, `sub`: the chat header, e.g. "Отдел продаж" and "Айбек, Нургуль, Вы" for a group, "Айгерим"
  and "в сети" for one person.
- `avatar`: `person` (default), `client`, `group` or `ai`.
- `items`: `{"t": "chip", "text": "Пятница"}` (day label), `{"t": "in", "text", "time"}` (white bubble,
  left), `{"t": "out", "text", "time"}` (green bubble with blue ticks, right; the phone's owner).
  Every message needs a `time`. In a group give each `in` message a `who`; the name colour is picked
  by itself (`who_color` overrides it). Messages in a row from one sender share one name and one tail.
- optional `clock` (phone status bar; default: time of the last message) and, on the slide, `input`
  (placeholder of the message field; ready for `ru` and `en`).

One day label and 4-5 bubbles fit, up to two lines each (about 28 characters a line). preview.py
prints a WARNING when a chat is taller than its phone or a header is too wide; run it with `--fonts`
for this check. The wallpaper ships with the skill: the build copies it to `build/builtin/` and lists it as `wa-wall`
in images-to-upload.json; after upload put its url into the spec as `"images": {"wa-wall": {"blob":
"/_blob/<id>"}}` (no `path` needed).

**modules**: `items` × 5 (icon items, shown big), optional `note` (a line under the cards).

**flow** (dark infographic): `inputs` ≤ 5 (`{logo: key, name}`, `{brand: true, name}` for the
product's own widget, or an icon item), `hub {title, subtitle, rows: [{icon, color, name, role}] × 3}`,
`outcomes` ≤ 3 (icon item + `tone`: amber = handed to the team, green = done, red = lost), optional
`band {icon, color, bold, text}` (the record-keeping strip under the hub), optional
`labels {inputs, outcomes}`, `aria` (what the drawing shows, for screen readers).

**feature**: screenshot on the right, text on the left. `shot {img, alt, w=1000, h=625, bar=true,
src_w=1440}`; either `items` (icon items, 4 fit, 6 fit with short texts: the layout tightens past 4)
or `legend` ([{title, text}], numbered) plus `marks [[n, x, y], ...]` (callout circles at x, y in the
screenshot's own CSS pixels, src_w wide). For a non-16:10 screenshot set `w`/`h` to its ratio with
`h` ≤ 650 (frame height + 32 px bar must stay under ~682); the text column takes the remaining width.

**trio**: `cols` × 3 `{img, alt, w, h, title, text}`; keep `h` = 500 and set each `w` from the image
ratio; the three widths plus 96 px must stay under 1664.

**wide**: `shot {img, alt, w=1400, h=447}` for a wide, short crop, and `items` × 3 under it.

**duo**: `cols` × 2 `{img, alt, title, text}` (780×488 frames; images should be 16:10).

**showcase**: `left {img, alt, w=480, h=651}` (tall crop, e.g. a dialog), `right {img, alt, w=1000,
h=293}` (wide crop), `cards` × 6 `{title, text, accent?}` in a 3×2 grid under the right image.

**logos**: `groups` [{label, items}] — first group fills a row, the rest share the second row. Items:
`{logo: key, name, note?}`, `{brand: true, name}`, or an icon item. Up to 9 tiles in the first row;
6 + 3 in the second. Optional `note`.

**tiles**: `items` × 8 icon items in a 4×2 grid.

**industries**: `items` × 9 icon items in a 3×3 grid, optional `note`.

**stats** (dark): `stats` × 4 `{big, text}`, optional `chart {title, bars: [{label, value, display?,
hot?}]}` (bar heights scale to the largest value), `source` (shown in the footer).

**market**: `cols` × 3 `{label, big, text, big2?, text2?}`, `sources` (one line under the columns).

**pricing**: `plans` ≤ 4 `{name, price, per?, items []}`, `pills []` (trial, yearly discount, packs).

**roadmap**: `cards` × 4 `{icon, color, title, bullets × 4}`; keep each bullet to one line (~50
characters).

**contact** (dark): `title`, `lead`, `lines [{label, value}]`, optional `chip`, `chip_icon`.

## Output

`<out>/project/deck.json`, `deck.css`, `slides/<id>.html`, and `<out>/images-to-upload.json`
(key → absolute path of every image still without a blob). The build fails with a readable message on
an unknown kind, icon, colour, chip icon, image key or missing field.

Writing a slide by hand is fine when no kind fits: copy a built slide file, keep its classes, and add
CSS rules to `deck.css` under a new class name. Read the Slides type's `format.md` first
(`describe_type` with `file: artifact-type/reference/format.md`): pinned boxes, no `::before` text,
24 px minimum, inline `<svg>` with `width`/`height` equal to the `viewBox`.

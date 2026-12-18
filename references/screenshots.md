# Screenshots

## Capture

Write `<work>/capture.json` (format in the docstring of scripts/capture.py) and run
`python3 <skill>/scripts/capture.py <work>/capture.json`. Defaults that worked:

- viewport 1440×900, `scale` 2 (crisp after the deck shrinks them), `color_scheme` light, `locale`
  the deck's language (the app picks its UI language from the browser; if it stores a preference,
  set it in the plan's first steps).
- Sign in through the real login form with the stand's demo account; passwords as `$ENV` names.
- Find record ids (a chat, a deal) with a read-only query on the stand's database, or let a click by
  visible text open the page and read the url the script prints.
- A collapsed sidebar is fine; it leaves more room for content.

Review every batch on one image: `python3 <skill>/scripts/tools.py sheet sheet.png shots/*.png`.
Retake anything with an empty state, a spinner, a dev-only banner or a dialog you didn't want.

## Crops and sizes

The deck shows screenshots small, so crop to the part that carries the message and keep text legible:

| Slide use | Frame in the deck | Source |
|---|---|---|
| feature (default) | 1000×625 + 32 px window bar | full 1440×900 window |
| feature with a tall crop | h ≤ 650, w from the ratio | e.g. chat area only, x 464-1440 |
| trio | h 500, w from the ratio | three crops: a popup, a narrow list, a panel |
| wide | 1400×447 | a wide, short region (a task list) |
| showcase | 480×651 left + 1000×293 right | a dialog + a strip of cards |
| cover | 860×538 + phone | the main screen |

For a long conversation set `"height": 1420` on the shot so all messages fit, then crop away the empty
bottom: a crop's height decides how small the text gets (frame height / crop height). Crop in CSS
pixels with `"crop": [x0, y0, x1, y1]`; the JPG output is upload-ready.

## Callouts

For the main screen of a section, numbered circles plus a legend explain the UI better than prose.
Make a grid copy (`tools.py grid shots/chats.png`), read the CSS-pixel centre of each element, and put
`"marks": [[1, x, y], ...]` and a `legend` on a `feature` slide. Re-read the coordinates whenever the
screenshot is retaken: list order and row heights change with data.

## Logos and icons

- Integration logos: take the official files the product already ships (search its frontend for
  `assets/integrations`, `logos`, brand SVGs) and render them to 512 px PNGs with
  `tools.py logos <dir> <out>`. Never substitute a generic glyph for a third-party brand.
- The product's own logo: make a white-on-transparent PNG for dark slides (Pillow: threshold the
  light-background logo into an alpha mask).
- Feature icons: Lucide names from assets/lucide-icons.json (235 bundled); preview a set with
  `tools.py icons name1 name2 ...`; add more from a local lucide-react or lucide-static checkout with
  `tools.py icon-add <name> --from <dir>`.

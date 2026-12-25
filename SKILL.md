---
name: product-deck
description: >-
  Build a polished product deck (product / sales / partner / reseller presentation, 20-26 slides) for a
  software product straight from its code repository: inventory the features from the code, raise an
  isolated local demo stand with fictional data, take real screenshots of the current UI, and assemble
  a business-style deck with coloured meaning-based icons, a flow diagram, integrations with official
  logos, pricing, results, market and roadmap, published as a claude.ai Slides artifact that exports to
  PDF and PowerPoint. Use this skill whenever someone asks for a product deck, продуктовая презентация,
  презентация продукта, питч для партнёров или реселлеров, sales deck, deck "to send as PDF to people who
  will sell the product", slides about what their app does, or wants to redo or improve such a deck,
  even if they don't say "deck" and only describe the slides they want. It is meant to get a team to a
  70 % deck in one session that they then polish.
---

# Product deck from a code repository

This skill turns a product's repository into a presentation someone can send as a PDF to partners or
clients without embarrassment. It packages a process that was worked out on a real deck (Enji Chat,
a chat + AI agents + CRM SaaS), including every correction its owner made along the way. The aim is a
solid 70 %: right structure, real screenshots of the current interface, honest numbers, clean visual
system. The owner then polishes wording and details in the deck editor.

The deck is produced as files of the claude.ai **Slides** artifact type (served by the
`claude-artifacts` MCP server: `guide`, `create_from_type`, `upload_asset`, `publish_files`,
`edit_version`). A deck there downloads as PDF or PPTX from Share › Export. Without that server, the
same files still render locally (scripts/preview.py) and can be handed over as PNG/PDF; see
references/publishing.md.

## What you need before starting

- Read access to the product repository; ideally the ability to run it locally.
- Python 3 with Playwright and Pillow (`python3 -c "import playwright, PIL"`), and a Chromium
  Playwright can launch (`python3 -m playwright install chromium` if none is cached).
- The person who owns the product, to answer a few questions and to check facts.

## Workflow

Work in a scratch folder (call it `<work>`): the spec, screenshots, build output and previews live
there, not in the product repository. Keep the owner informed with one short line per phase; a deck
takes hours and they are watching.

### 1. Brief (one round of questions)

Ask, in one go (AskUserQuestion works well), only what changes the deck:
1. Audience and language: partners/resellers, clients, investors; which country/market.
2. Which numbers may be shown: revenue/MRR, number of paying clients, usage metrics. Client names
   or only industries.
3. A slide with partner terms or not; the contact line for the last slide.
4. Anything they already know must be on a slide.

Do not ask what the repository can answer (features, pricing, integrations). If they don't answer
something, use the conservative default (industries instead of names, no revenue) and say so.

### 2. Product inventory from the code

Read README, AGENTS/CLAUDE files, docs, routes and the UI navigation to list what the product really
does. Group features into 3-4 sections a buyer understands (for a chat/CRM product: Chats, AI agents,
CRM, Integrations). For every claim that will go on a slide, find where the code does it; the owner
will ask for features from memory, and some will turn out half-built (in our deck "the AI improves from
ratings" was false: ratings are stored but nothing reads them, so the slide says "по комментариям
агента донастраивают"). Pricing comes from code or the live public API, not from memory. Write the
inventory to `<work>/inventory.md`; it is the fact base for the copy.
Details and the metric/market rules: references/facts.md.

### 3. Outline

Start from the blueprint in references/slide-blueprint.md (cover, problem as three WhatsApp chats on phones,
platform modules, flow infographic, 3-5 slides per feature section, integrations with official logos,
analytics, "more" tiles, clients by industry, results, market, pricing, roadmap, contact) and adapt it
to the product. Tell the owner the outline in a few lines before shooting screenshots, because the
screenshot list follows from it.

### 4. Demo stand with fictional data

Screenshots must show the *current* interface filled like a living business, never a real client's
data. Bring up an isolated copy of the app (own database, own ports) next to anything the developer
already runs, seed one or two fictional companies with realistic, varied data, and create the states
each slide needs (agents configured, a conversation with a photo and a voice note, a deal with linked
chat...). Names must vary: our first seed reused the same two surnames everywhere and the owner
noticed at once. Stop every server you started when done.
How: references/demo-stand.md.

### 5. Screenshots

Use scripts/capture.py with a JSON plan (login, pages, clicks, crops). Shoot at 1440x900, scale 2,
light theme, interface in the deck's language. Crop to the part that tells the story; use a taller
window when a whole conversation must fit; check every batch on a contact sheet
(`scripts/tools.py sheet`). For numbered callouts read coordinates from `scripts/tools.py grid`.
Mobile app: shoot it in a simulator against the same demo data. Official integration logos come from
the product's own assets (`scripts/tools.py logos`), never redrawn.
How: references/screenshots.md.

### 6. Spec, build, preview

Describe the deck in `<work>/spec.json` (format: references/spec-format.md; a full working example is
examples/enji-chat/spec.json) and build:

```bash
python3 <skill>/scripts/build_deck.py <work>/spec.json --out <work>/build
python3 <skill>/scripts/preview.py --out <work>/build --spec <work>/spec.json
```

Open `<work>/build/preview/sheet-*.png` and fix what is wrong before publishing: text running into
another block, a title wrapping to three lines, an empty half slide, a screenshot so small its text is
unreadable. Preview uses Arial unless `--fonts` (Manrope runs wider), and does not draw `<x-icon>`.
Icons are Lucide (ISC) drawn white on a gradient badge whose colour follows the meaning: pick a
specific icon per item (stethoscope for a clinic, dumbbell for fitness), never the same generic one.
`scripts/tools.py icons <names>` previews a set; `scripts/tools.py icon-add` adds missing ones.

### 7. Publish and verify

Create the deck from the Slides type, upload every image (`upload_asset`), put each returned
`/_blob/<id>` into `spec.images[key].blob`, rebuild, and send the `project/` files with
`publish_files`. Then look at the real viewer (it draws fonts, `<x-icon>` and the PDF export).
After the first publish the owner edits slides in the page: before any later change, compare the live
file hashes (`list_files`) with your copies and never send a file the owner changed without merging
their edit; for small text changes use `edit_version`, which edits the live file.
How, with exact tool calls: references/publishing.md.

### 8. Hand over

Give the link, say which numbers came from where, list what is a placeholder or a guess (contact line,
roadmap items, any text in a language you write less well), and how to export a PDF (Share › Export).
Then iterate slide by slide on the owner's comments.

## Lessons from the first deck (apply them up front)

- Screenshots must be fresh: the owner rejected the first version because the UI had changed since.
- The Slides type only draws the `<x-icon>` names in its list; an unknown name (ArrowRight) shows
  nothing, and a smaller font inside a line is dropped ("$60 / мес" broke). build_deck.py avoids both.
- Same-colour generic icons read as noise; coloured, specific icons were the fix.
- The problem slide is three WhatsApp chats on phone screens (client waiting 14 hours, a lead lost
  between managers, the owner unable to count sales), not icon cards and not plain chat boxes: the
  owner asked for "максимально похоже на WhatsApp" and approved this look. `kind: "problem"` draws it;
  how to write the chats: references/slide-blueprint.md.
- "How it works" works as an infographic: channels with logos → one inbox with the AI agents → three
  outcomes (to the team, done by AI, lost) → CRM band. Four numbered cards did not explain it.
- Feature sections need depth: the owner asked for agents, CRM, chats and integrations each to get
  their own slides, with what each screen shows.
- A conversation screenshot should show the full capability (photo, voice note, AI replies, rating
  buttons), shot in a taller window and cropped so the text stays readable.
- Remove footers that repeat the obvious ("Product · Presentation"); keep only the page number and a
  data source where numbers need one.
- Roadmap: 3-4 directions, each with 3-4 concrete sub-points of what it gives, not six vague tiles.
- Results: show what is honest and impressive (revenue over the period including contract sales,
  usage growth), label the date and source, and never inflate.
- Text in a language you are less sure of (Kyrgyz in our case) is marked for the owner to proofread.

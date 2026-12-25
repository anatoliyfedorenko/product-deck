# Slide blueprint

The order that worked for a partner/reseller deck (they must understand the product well enough to
sell it): pain → what it is → how it works → each part in depth → proof → money → future → contact.
For investors move results and market earlier; for clients drop market and roadmap.

| # | id | kind | What it must do |
|---|----|------|-----------------|
| 1 | cover | cover | One-line promise (who it's for and what changes), a sentence under it, a real desktop screenshot, the phone app on top if there is one. |
| 2 | problem | problem | Three WhatsApp chats on phone screens that show the pain without a single statistic: a client who waited too long and left, a lead lost between staff, the owner unable to count results. Fictional names, the reader's language. Title states the pain plainly. |
| 3 | platform | modules | The product's 4-5 modules, one line each, and a note on what it replaces (the stack of tools people glue together today). |
| 4 | how | flow | Infographic of the main flow: where requests come from (channel logos) → the product's core (who handles them) → outcomes → where it's recorded. |
| 5-8 | section A | feature / trio / wide | The first and most important section, e.g. Chats: the main screen with numbered callouts; a capability slide with a full-capability screenshot; a trio of team tools; a slide about "nothing gets lost". |
| 9-11 | section B | showcase / feature | e.g. AI agents: the types and how they share work, how they are set up (goals, style), what they know (knowledge base), what they do on their own (CRM agent journal). |
| 12-16 | section C | feature / duo | e.g. CRM: contacts list, client card, pipelines, deal, companies and custom fields. One screen per slide, four short points next to it. |
| 17 | integrations | logos | Official logos only, grouped (channels, services, AI assistants), "soon" marked as such, a note on which need a paid plan. |
| 18 | analytics | feature | What the owner sees: the overview screen. |
| 19 | more | tiles | Eight smaller capabilities that don't deserve a slide. |
| 20 | clients | industries | Industries of real clients (names only with permission), one line on what the product does for each, a note on what they have in common. |
| 21 | traction | stats | 3-4 honest numbers (clients, revenue over the period, usage) and one growth chart, with date and data source. |
| 22 | market | market | Three columns (home market, next market, global category) with sourced figures; sources listed. |
| 23 | pricing | pricing | The real plans from the product's billing code, trial and discounts. |
| 24 | vision | roadmap | Four directions, each with four concrete sub-points of what it gives. Only what the owner confirms. |
| 25 | contact | contact | A call to action for the audience, site, a named contact. |

Twenty to twenty-six slides is right for "send as PDF": long enough to explain, short enough to read.

## Copy rules

- Titles are statements of benefit in plain words ("Ни одна заявка не теряется"), one line.
- Under a screenshot: 4 points, each a 2-4 word heading and one line of what it gives the business.
- Every product claim is backed by the inventory (code), every number by a source. If a fact is
  missing, write a bracketed placeholder (`[Telegram или телефон]`) and list it at handover.
- Write in the audience's language; interface text in screenshots should be in the same language.
- No filler footers, no "Презентация продукта" on every slide.
- Avoid em dashes in Russian copy if the owner dislikes them; use a hyphen or restructure.

## The problem slide in detail

Always three phones with WhatsApp open, as close to the real app as the slide allows: status bar,
chat header with avatar and "в сети", doodle wallpaper, white and green bubbles with tails, times,
blue ticks, the message field. The owner compared this with plain chat cards and chose it as the
standard look. `kind: "problem"` draws all of it; you write only the words.

- Above each phone: a short outcome as the title ("Ответили через 14 часов"), no numbers or badges.
- Each chat is one small story of 4-5 bubbles: a question, a weak answer, and a last line that shows
  the cost ("Спасибо, уже записалась в другое место", "Крутим как раньше").
- Mix the chats: a client, a team group, a contractor or an AI assistant, whichever fits the product.
- The green bubbles are the business owner's (or the business's) voice.
- People write short, lower-key messages with plausible times a few minutes apart. Names are fictional
  and different in each chat; say in the speaker notes that the chats are invented.

## The flow slide in detail

Left: 4-5 input pills with official logos (the product's own widget with its logo). Centre: a light
card "one inbox/hub" with the 3 roles or agents that handle requests. Right: three outcome cards with
coloured left borders and matching coloured arrows (amber: handed to people, green: done
automatically, red: lost/not a fit). Bottom: a blue band "the record keeps itself" connected by a
dashed arrow. build_deck.py draws the arrows; keep the counts within 5 inputs and 3 outcomes.

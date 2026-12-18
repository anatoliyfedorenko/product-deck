# Demo stand with fictional data

Goal: the product running locally, current code, filled like a living business in the deck's
language, isolated from the developer's own environment, with no real client data anywhere.

## 1. Find how the product runs locally

Look for, in this order: a project skill or script for local review (e.g. `scripts/local-dev.py`,
`make dev`, `docker compose up`), `docs/guides/local-development.md`, the README's "run locally"
section. Use the project's own way rather than inventing one.

Run an **isolated copy**: its own database name, its own ports, its own state directory, so it can't
break or be broken by the developer's running environment. If the launcher hard-codes them, wrap it:
import the launcher module and override its constants (database name, ports, state dir) before calling
its start function, as we did:

```python
spec = importlib.util.spec_from_file_location("localdev", ROOT / "scripts/local-dev.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.STATE = ROOT / ".tmp/showcase"; m.DATABASE = "app_showcase"
m.BACKEND_PORT, m.FRONTEND_PORT = 8100, 5180
env = m.environment(); env.pop("OPENAI_API_KEY", None)   # no live AI on the stand
subprocess.run([PYTHON, "-m", "alembic", "upgrade", "head"], cwd=ROOT / "backend", env=env, check=True)
m.start_components(env)
```

Use the latest main code (a worktree on `origin/main` is ideal) so screenshots match production.
Some desktop agents kill processes an agent started when its session closes: start the stand detached
(double fork + `os.setsid()`), and stop it yourself at the end (the launcher's stop, or kill the process
group). Don't touch servers you didn't start.

Leave live AI keys out of the stand: nothing should call a paid model or message a real person while
you stage data. Replies that a screenshot needs are written into the database as data.

### Lighter option: the web interface alone on mocked API answers

When the full stack can't run here (no Docker or the right runtime, little disk space, fixed ports already
taken), check whether the frontend has browser tests that mock every API call (for example a Playwright
fixture with a `mock-data` file). The real interface then runs with `npm run dev` and no backend:

- Write a spec next to the tests that imports their fixture, then a data module that edits the exported
  mock objects in place: rename people, projects and tasks, shift old dates so "today" is today (each shared
  object once), scale tiny test numbers to believable ones, delete test-only error states.
- Set the interface language and theme in `addInitScript` (localStorage keys), a fixed `timezoneId`, and
  `launchOptions.executablePath` when the cached Chromium differs from the one the test runner wants.
- Labels like "test-user-1", English log lines and "delivery-failed" statuses are the tell-tale test
  data: look for them on the contact sheet before cropping.

Say plainly in the handover that the screenshots show the real interface on made-up data, not a running
system.

## 2. Seed fictional data

Prefer a seed script in the repo (look for `seed_*demo*`), extend it if needed, and keep it in a
branch the owner can review. Rules that came out of owner review:

- **Fictional business, real-feeling content**: one or two companies in a believable industry for
  the audience (a travel agency and a processing call centre for a Kyrgyz SMB product), ~100-170
  contacts, ~130 deals, 80-100 chats, several pipelines with 3-4 stages each, a team of 4-5, history
  spread over ~3 months counted back from "now" so dates look current. Rerun the seed right before
  shooting so "today" is today.
- **Varied names**: draw first names and surnames from large mixed pools (local + Russian + other)
  and cap any surname at a few uses. The owner spotted "Пак, Цой, Пак, Цой" across every slide at once.
- **No real data**: never copy real client names, phones or messages from production. Phone numbers
  and emails use example domains or obviously fake ranges.
- **Every slide's state exists**: for each planned screenshot, make sure the data shows the feature
  in use (an inbox with a "needs a human" block, a CRM agent journal with entries, a deal linked to a
  chat, quick replies, tasks waiting, goals configured on an agent, several agents sharing chats).
  Create missing pieces through the UI with Playwright or through the API, or with careful SQL on the
  stand's own database when the product has no UI for it (e.g. writing a demo conversation).

## 3. Rich media conversations

A slide about AI capabilities needs a conversation that shows them. We built one with SQL on the
stand: the client sends a screenshot of the company's own (fictional) ad post with a question, the AI
answers by the image, the client sends a voice note, the AI answers by its transcript, then a booking
and a payment reply. Find how the product stores attachments (e.g. `message_attachments` + a media
table with bytes, `processing_status = 'processed'`, `processed_text` holding the image description
or the transcript, the machine text appended to the message content exactly as the product's media
processing code writes it) and mirror it. Draw the ad image yourself (an HTML card rendered with
Playwright); take a short audio file from an existing local test recording.

If the text is in a language you write less well, keep sentences short and simple and ask the owner to
proofread them.

## 4. Mobile app

If the product has a mobile app, shoot it against the same stand: start the app's dev server pointed
at the stand's API (e.g. `EXPO_PUBLIC_API_URL=http://127.0.0.1:8100/api npx expo start --dev-client`),
open the dev build on a simulator (iOS: the `mcp__Claude_Code_iOS_Simulator__control` tool, `attach`
first), sign in with the demo account, dismiss system prompts ("Save password?" → Not Now), and save a
full-resolution frame with `xcrun simctl io <udid> screenshot out.png`.

## 5. Clean up

Stop the stand, the app's dev server and any simulator session you opened. Leave the seed script and
its changes uncommitted unless the owner asks for a PR.

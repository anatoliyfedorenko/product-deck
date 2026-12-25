# Publishing as a claude.ai Slides artifact

The `claude-artifacts` MCP server hosts the deck. The owner opens it on claude.ai, edits in place,
presents, and exports PDF/PPTX (Share › Export).

## First publish

1. `guide` with `intent: "slides"` → it names the account's Slides type slug.
2. `create_from_type` with that slug and the deck title → returns the deck `slug`, `url`, `version`,
   and the type's instructions (read them once; this skill's build already follows them: v5 index with
   `format.shared`, one `<section>` per file, `deck.css` shared rules, page number via
   `counter(page)`).
3. `upload_asset` (up to 25 files per call) for every path in `<work>/build/images-to-upload.json`;
   the server only takes files from the session's folders, so if it refuses the work folder, ask for
   access with `mcp__ccd_directory__request_directory` (or have the owner add it with `/add-dir`);
   name each upload with a short name and the right extension. Put each returned `url`
   (`/_blob/<id>`) into `spec.images[key].blob`.
4. Rebuild (`build_deck.py`) so slides reference blobs, then `publish_files` with the deck slug,
   `base_version` = the version from step 2, `mode: "patch"`, and one entry per file:
   `project/deck.json`, `project/deck.css`, `project/slides/<id>.html` (`as` = that path, `path` =
   the absolute local file).
5. Give the owner the link. Say "created/updated the deck", not "published": it is private to them.

## Check in the real viewer

The preview cannot show fonts reliably, `<x-icon>` or the editor's layout engine. If the desktop app
shows the artifact pane, `mcp__Claude_Browser__preview_list` gives an `artifact_view` serverId and
`computer {action: "screenshot", serverId}` shows the slide the owner has open (read-only). Otherwise
ask the owner to flip through and send screenshots of anything off.

## Later changes without losing the owner's edits

The owner edits in the page; their changes live only in the artifact.

- Before sending any file, call `list_files` and compare each live `sha256` with your local copy.
  Equal: safe to replace. Different: the owner changed it; `read_file` it, apply your change to their
  version, and send that.
- A small text change on one file: `edit_version` with `path`, `base_version` and exact
  `old_text` → `new_text` pairs. It edits the live file, so their other edits stay; update your local
  copy the same way.
- Adding CSS: `edit_version` on `project/deck.css`, appending after a unique existing line, instead of
  sending your whole stylesheet over theirs.
- New images: `upload_asset`, then reference the returned blob.
- Removing a slide: `publish_files` with `remove: ["project/slides/<id>.html"]` and a `deck.json`
  without the id.
- A conflict (base_version not live) means someone saved: re-read, merge, retry.

## Without the artifacts server

Build and preview as usual; `preview/NN-<id>.png` are full-size 1920×1080 slides. Combine them into a
PDF (`python3 -c "from PIL import Image; ..."` with `save(..., save_all=True)`) for a first look, and
tell the owner that an editable deck needs the Slides artifact (or rebuild the content in their
presentation tool from the spec).

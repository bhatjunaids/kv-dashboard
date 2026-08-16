# Kitab Vitran — Material Tracking (combined)

One self-contained HTML file. The landing page offers two tiles; each opens a complete,
independent tracker:

| Tile | Tracker | Backend sheet |
|---|---|---|
| **Balvatika Material Tracking** | 9 titles across 75 districts, 881 blocks, 71,877 schools | `1ZL_6Mco…rX7nniTA` |
| **Teacher Guide & Diary Tracking** | 3 titles across 75 districts, 1,016 blocks, 1,31,383 schools | `1YyBUXBQ…W_36JrE` |

`docs/index.html` is the deliverable — 2.6 MB, no external dependencies beyond Google Fonts.
Open it, host it, or drop it anywhere; both trackers read their own Google Sheet live.

---

## How the two dashboards live in one file

Each tracker is a **complete HTML document**, gzipped and base64-encoded into a
`<script type="text/plain">` block. On tile click the shell decompresses it with
`DecompressionStream` and hands it to an iframe via `srcdoc`.

Two reasons it is built this way rather than merged into a single document:

- **Isolation.** Both trackers define `TITLES`, `DISTRICTS`, `renderDistrict`, `.chip`, `.tab`,
  `.panel` and dozens of other names. Merging them would mean renaming half of each file and
  re-testing everything. In separate documents nothing can collide — CSS, globals or timers.
- **Size.** base64 alone would inflate 2.7 MB of source to 3.5 MB. gzip first brings the
  finished file to 2.6 MB.

`srcdoc` (rather than a `blob:` URL) keeps the frame same-origin and means the file also works
when opened directly from disk over `file://`.

Navigating home removes the `srcdoc` attribute, which tears the document down so its 5-minute
auto-refresh timers and network polling stop rather than running invisibly in the background.

## Routing

The URL hash drives everything, so the browser Back button behaves and a view can be linked:

- `index.html` — landing page
- `index.html#bv` — Balvatika tracker
- `index.html#tg` — Teacher Guide & Diary tracker

A **Refresh** control and the tracker-swap buttons sit in the top bar; the swap buttons are
hidden on narrow screens.

## Rebuilding

```bash
python3 build/build.py
```

`build/build.py` packs `sources/*.html` into `build/shell.html` and writes `docs/index.html`.
**Edit `build/shell.html` for the landing page**, never `docs/index.html` — it is generated.

To pick up a change in either tracker, replace the file in `sources/` and rebuild:

```bash
cp ../tgtd-tracker/docs/index.html sources/tgtd.html && python3 build/build.py
```

The TG & TD tracker has its own build pipeline in `../tgtd-tracker` — change
`build/template.html` there and run its two scripts before copying the result across.

## What changed in the TG & TD tracker for this build

Its district **Analysis** tab was rebuilt to match the Balvatika layout, so the two trackers
read the same way:

- Per-title blocks showing % received against target
- A hero figure with the state-wide fill bar
- Four status cards — above 80%, 50–80%, below 50%, not reached
- Fill rate by title, and a donut of how the 75 districts split
- Completion by district, worst first

Block and school levels are unchanged: a straight **YES/NO** per title, since those sheets
record arrival rather than counts.

## The Ask screen

Both trackers gained a fifth screen that takes a plain-English question, turns it into a
**filter** (a level, a set of titles, some conditions, a sort, a limit), and runs that filter
over the same live rows the other screens show.

**A language model may decide what to look at. It never decides what the number is.** The only
thing a translator returns is a `FilterSpec` — a small JSON object validated against a strict
schema, with every unrecognised value dropped and reported rather than guessed. Every count,
total and percentage is computed afterwards by the shared engine, which the model never
touches. The filter that ran is shown as chips and as raw JSON, so any answer can be checked
against the District, Block and School tables by hand. A misread question therefore returns
the *wrong rows, visibly described*, not a confident wrong figure.

Two translators emit the same spec: a **built-in parser** (always available, no key, no
network — and it says so when it cannot pin a question down) and **Claude** (optional, for
free-form phrasing, via structured outputs against that same schema). Swapping one for the
other cannot change a number, only which rows get counted.

No API key is embedded — the page is static, so there is nowhere safe to put one. **Connect
Claude** stores a key the reader supplies in that browser's `localStorage` and calls
`api.anthropic.com` directly. It is a personal-machine feature, not a shared-kiosk one.

### One engine, two adapters

The query engine is identical in both trackers, wrapped in `ASKQL BEGIN` / `ASKQL END`
markers. Its canonical copy is **`../tgtd-tracker/build/askql.js`**; `sources/balvatika.html`
carries an inlined duplicate between those markers. Each tracker then supplies a small adapter
that normalises its own data into one row shape — that adapter is the only tracker-specific
part, and it decides where rows come from, never what an answer is.

To propagate an engine change into the Balvatika source:

```bash
python3 - <<'EOF'
from pathlib import Path; import re
eng = Path("../tgtd-tracker/build/askql.js").read_text().strip()
p = Path("sources/balvatika.html"); s = p.read_text()
pat = re.compile(r"/\* =+ ASKQL BEGIN =+.*?/\* =+ ASKQL END =+ \*/", re.S)
assert len(pat.findall(s)) == 1
p.write_text(pat.sub(lambda m: eng, s, count=1))
EOF
python3 build/build.py
```

The two levels differ in one respect worth knowing. Balvatika carries real copy counts at
district, block and school level, so **% of target** is a genuine fill rate everywhere. The
TG & TD block and school sheets record arrival rather than quantity, so each title counts as
one there and % of target is the share of selected titles received; Target and Received
columns appear only where they are real counts.

## Verified

- Both trackers reach **Live** status against their own Google Sheet from inside the frame
- Fonts, stylesheets and all modules resolve in both (5 modules in Balvatika, 4 in TG & TD)
- Tile click, top-bar swap, Back button and browser back/forward all route correctly
- No console errors; no horizontal overflow at 375 px

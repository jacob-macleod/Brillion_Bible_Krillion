# Brillion Bible Krillion — *The Concordance*

A lightweight, offline, single-round **Krillion-style** quiz finale built for an in-person, mixed-age Bible quiz (4 teams, ~10 minutes, King James Version).

Every correct answer scores points based on **raw KJV mention count** — the rarer the answer in Scripture, the higher it scores (`10`, `30`, `60`, `85`, or `100`).

---

## Quick Start (Quiz Night)

No server, build step, or internet connection required.

### Full Quiz Flow (Scoreboard → Krillion Finale → Overall Podium)
1. Open **`scoreboard/index.html`** in a browser.
2. Enter the quiz title and team names (**2–8 teams**) and enter each round's numeric score.
3. Before the finale, click **Start Krillion Finale →** — it opens `index.html` and passes all teams, colors, and current scores via a URL hash (`#handoff=...`), so it works reliably even over `file://`.
4. Run the 4 Krillion rounds — teams start with their scoreboard totals and the live standings show combined overall scores.
5. After Round 4, click **Reveal Overall Podium →** for the raised 3-place podium (**2nd left · 1st center · 3rd right**), with staggered reveal, runners-up list (4th+), and the full overall ledger.

*(You can also open **`index.html`** standalone — it supports 2–8 teams directly and offers an **Import from Scoreboard** button if saved scoreboard data exists in the same browser's `localStorage`.)*

### Running *The Concordance* Rounds
1. Keep `index.html` and `questions.js` in the same folder.
2. Edit team names if needed and click **Begin Finale**.
3. For each round:
   - Click **Start** on the locked **60-second** timer (plays a soft chime at `5–1s` and a bell chord at `0:00`; toggle with **Sound: On/Off** in the top bar).
   - Teams write their answer down during the timer to avoid copycats.
   - Type each team's answer into its box — matches and scores remain **hidden** until reveal.
   - Click **Reveal Answers** to animate all scores, tier badges, rarity bars, exact KJV mention counts, and first verse references together.
   - Use the discreet **`0 / 10 / 30 / 60 / 85 / 100`** buttons or **Edit** link on any revealed card to override a score or fix a typo on the spot.
   - Optionally click **Show 100-pt KJV Gems** after reveal to show unused obscure answers.

Game state autosaves to browser `localStorage` (`the_concordance_state_v1` and `quiz_scoreboard_state_v1`), so an accidental refresh won't lose scores.

---

## Files in This Project

| File | Purpose |
| :--- | :--- |
| `index.html` | Self-contained frontend (HTML, CSS, JS, Web Audio chimes, fuzzy matching, podium & round-by-round ledger). Uses system fonts so it works fully offline. |
| `questions.js` | Offline dataset loaded via `<script src="questions.js">` (avoids `file://` CORS blocks on `fetch()`). |
| `questions.json` | Plain JSON copy of the same generated dataset for easy inspection. |
| `build_dataset.py` | Python 3 script that counts raw KJV occurrences and generates `questions.js` and `questions.json`. |
| `scoreboard/index.html` | Companion offline quiz scoreboard for tracking all rounds (enter team names & numeric round scores, animated FLIP leaderboard, editable ledger, final podium). |
| `data/` *(gitignored)* | Raw external source files used only when regenerating the dataset. |

---

## Rounds & Rarity Tiers

677 verified KJV entries across 4 rounds:

| Round | Entries | `10` Household | `30` Well-Known | `60` Uncommon | `85` Rare | `100` Obscure |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. King** | 117 | 100+ (8) | 30–99 (21) | 10–29 (36) | 3–9 (25) | 1–2 (27) |
| **2. Town / City** | 369 | 60+ (8) | 15–59 (43) | 6–14 (67) | 3–5 (79) | 1–2 (172) |
| **3. Nation / People** | 103 | 150+ (8) | 40–149 (13) | 12–39 (19) | 4–11 (40) | 1–3 (23) |
| **4. Animal** | 88 | 80+ (6) | 25–79 (9) | 8–24 (20) | 3–7 (24) | 1–2 (29) |

### Data Sources & Disambiguation
- **KJV text:** [`thiagobodruk/bible`](https://github.com/thiagobodruk/bible) (`en_kjv.json`, 31,102 verses)
- **City metadata:** [`robertrouse/theographic-bible-metadata`](https://github.com/robertrouse/theographic-bible-metadata) / [viz.bible](https://viz.bible/bible-data/) (`places.json`)
- **Manual homonym overrides** (in `build_dataset.py`) prevent English words from inflating raw counts:
  - `Bear` (`13`), `Swallow` (`4`), `Fly` (`9`), `Pig / Swine` (`22`, *swine + boar + 1 sow*), `Rooster / Cock` (`14`, excludes *Hen* in Zech 6:14)
  - `So` (`1`, 2 Kings 17:4), `Laban` (`1`, Deut 1:1)
  - `Libya` (excludes English *put*), `City of Salt` removed, hyphen-safe word boundaries (`Beer` excludes `Beer-sheba`)
  - Modern/alternate spellings (e.g. `Donkey` → `Donkey (Ass)`, `Zidon` → `Sidon`, `Melchizidek` → `Melchizedek`) match cleanly via aliases and conservative Levenshtein fuzzy matching.

---

## Regenerating or Editing the Dataset

To rebuild `questions.js` and `questions.json` on a new machine (only `en_kjv.json` and `places.json` are required):

```bash
mkdir -p data
curl -sSL https://raw.githubusercontent.com/thiagobodruk/bible/master/json/en_kjv.json -o data/en_kjv.json
curl -sSL https://raw.githubusercontent.com/robertrouse/theographic-bible-metadata/master/json/places.json -o data/places.json
python3 build_dataset.py
```

Common tweaks:
- **Change prompts, aliases, notes, or tier thresholds:** edit `categories_spec` / `build_*()` in `build_dataset.py` and re-run it.
- **Change the timer length:** update `"timerSeconds": 60` in `build_dataset.py` (or directly in `questions.js` under `meta.timerSeconds`).
- **Quick one-off score tweaks:** edit the entry directly in `questions.js` (no Python required).

---

## Design Notes (Context for Future Sessions)

- One-off finale round for an in-person quiz with a mixed-age, mostly adult crowd unfamiliar with Krillion.
- **Theme:** *The Concordance* — dignified, dark-mode editorial aesthetic (slate/ivory/antique gold) designed to read well on a hall projector without feeling childish or ocean-themed.
- **Pacing:** 4 prompts × (~60s thinking + ~60–90s reveal/discussion) fits a ~10-minute slot.
- **Host UX:** Shared-screen typing with zero live previews or spoilers until clicking **Reveal Answers**, plus one-click manual overrides for surprising valid Bible answers.
- **Translation:** Strictly KJV (`1769`). Initial ranking is by raw KJV mention count; host can adjust any surprising entries after review.

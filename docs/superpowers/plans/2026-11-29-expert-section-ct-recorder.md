# Expert section and CT recorder page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A new expert part of the documentation menu, with an introduction page and a CT recorder page valid for both routers, linked from both calibration pages; the stale CT2 default fixed.

**Architecture:** Sphinx pages in French under `content/experts/`, a new hidden toctree in `content/index.rst` after "Logiciel & Étalonnage", one-line links from `content/firmware/etalonnage-monophase.rst` and `etalonnage-triphase.rst`.

**Tech Stack:** Sphinx (reStructuredText), the repository's pytest checks under `tests/`.

**Spec:** `docs/superpowers/specs/2026-11-29-expert-section-ct-recorder-design.md`

## Global Constraints

- French; no-break space U+00A0 before `:` `;` `?` `!` and inside « »; edits through Python scripts in files (`encoding="utf-8", newline=""`, `chr(0xA0)`), then a control-character check.
- Title levels of `RST_SECTION_LEVELS.md`: `=` (over and under for the page title, as the site does), `-`, `~`.
- Every fact checked in the firmware repositories' `dev` (`D:/Git/IoT/PVRouter-3-phase`, `D:/Git/IoT/PVRouter-1-phase`, read with `git show origin/dev:<path>`): environments, pins, setting names, commands, warm-up 120 s, recording at least 180 s, 500 000 baud, the analysis's verdict words.
- Links to the firmware repositories by full URL on `dev` (as `content/common/installation-arduino-ide.inc.rst:211`).
- The page says the tool is not yet tested on a real board.
- `make html` (WSL, `~/docs-venv`) adds no warning; `pytest tests` passes.

## Review Focus

1. A reader with a 3-phase router picks a single-phase environment (or the reverse): the table must say which repository each environment lives in.
2. A reader on the 7-segment board: the page must say the load is on D4 there.
3. A reader who records a grid CT with the house running: the page must say to clamp the CT on the heater cable only, or record at night with everything off.
4. A reader who pastes the 3-phase names into a single-phase `calibration.h`: the page shows the names per router and board.
5. A CT2 result: the page says it is for information only.

---

### Task 1: The expert section and the CT recorder page

**Files:**
- Create: `content/experts/index.rst` (label `experts`), `content/experts/enregistreur-ct.rst` (label `enregistreur-ct`)
- Modify: `content/index.rst` (a toctree, caption `🔬 Outils avancés`, after "💻 Logiciel & Étalonnage", listing `experts/index` and `experts/enregistreur-ct`)

- [ ] **Step 1:** Collect the facts from both READMEs and `main.cpp`/`platformio.ini`/`analyse.py` on `dev`; note each with its source.
- [ ] **Step 2:** Write `index.rst`: who the section is for (useful tools, curious readers), that it is optional, the list of its pages.
- [ ] **Step 3:** Write `enregistreur-ct.rst`: À quoi ça sert (the CT sag after a switch-on, the filter `lpf_gain`/`alpha`, when it is worth measuring), Ce qu'il vous faut, the table (environment, repository, board, load pin, CT, names printed), Pas à pas (install the tool, upload, record 3 min filter off, analyse, record with the filter, compare), Lire le résultat (no filter needed / filter needed with the lines / CT2 for information), Pour en savoir plus (READMEs by URL).
- [ ] **Step 4:** Build: `make html` in WSL; Expected: no warning mentioning `experts/` and the page in the menu.
- [ ] **Step 5:** Commit `docs: an expert section, and its first page, the CT recorder`.

### Task 2: Links from the calibration pages and the CT2 default

**Files:**
- Modify: `content/firmware/etalonnage-monophase.rst:162` (`f_ctRatingDiverted` 20 par défaut), `:170` (the filter line ends with a reference to `enregistreur-ct`)
- Modify: `content/firmware/etalonnage-triphase.rst` ("Pour aller plus loin" section: one sentence on the CT filter `lpf_gain`/`alpha` with a reference to `enregistreur-ct`)

- [ ] **Step 1:** Check `tests/test_calibration_docs.py` for assertions the edits touch (section lists, wording); run `pytest tests` before: Expected all pass.
- [ ] **Step 2:** Edit; run `pytest tests` and `make html`: Expected all pass, no new warning.
- [ ] **Step 3:** Commit `docs: the calibration pages point to the CT recorder; CT2 defaults to 20 A`.
- [ ] **Step 4:** Push the branch and open the PR to the docs repository's `dev` (check with `gh pr list` that none exists).

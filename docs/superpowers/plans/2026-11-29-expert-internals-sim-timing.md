# Expert pages: inside the router, grid simulator, real-time measurements — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three new French pages in the expert section, valid for both routers, describing the firmware `dev` branches.

**Architecture:** `content/experts/routeur-interieur.rst`, `simulateur.rst`, `temps-reel.rst`, each with its own facts checked in the firmware repositories; Graphviz diagrams inline (`.. graphviz::`); the expert index, the toctree in `content/index.rst`, the glossary and a link from `principe-fonctionnement.rst` updated once at the end.

**Tech Stack:** Sphinx (reStructuredText, `sphinx.ext.graphviz`), the repository's pytest checks.

**Spec:** `docs/superpowers/specs/2026-11-29-expert-internals-sim-timing-design.md`

## Global Constraints

- French; U+00A0 before `:` `;` `?` `!` and inside « »; files written with `encoding="utf-8"`, LF like the existing `content/experts/*.rst`; no control characters.
- Titles per `RST_SECTION_LEVELS.md`: `=` over and under (page), `-`, `~`.
- Every figure, name, command checked in `git show origin/dev:<path>` of `D:/Git/IoT/PVRouter-3-phase` and `D:/Git/IoT/PVRouter-1-phase`; links by full URL on `dev`.
- Graphviz only (no drawio); diagrams build in the dummy builder without warning.
- `pytest tests` passes; the Sphinx build adds no warning beyond the baseline (images, git plugin).

## Review Focus

1. A single-phase reader reads a 3-phase figure as theirs (channel count, 312 vs 624 µs, prediction): each difference must be said where it occurs.
2. A figure that drifted from the code (timings, thresholds, datalog period, commands).
3. Page 1 unreadable without firmware knowledge: diagrams and plain explanation before numbers.
4. Simulator commands that fail on a fresh WSL (missing step, wrong directory, the `sim_config.sh` step).
5. Page 3 copying measured worst cases that will go stale.

---

### Task 1: Page 1, `routeur-interieur.rst` (label `routeur-interieur`)

- [ ] Collect facts from both firmwares (processing.cpp, energy_bucket.h, load_priorities.h, fast_control.h, config_system.h, adc_chain.h, main.cpp), note each with its source.
- [ ] Write the page per the spec's list, with the three Graphviz diagrams (chain, ADC sequence timeline, bucket and thresholds).
- [ ] Build; no warning on the page.

### Task 2: Page 2, `simulateur.rst` (label `simulateur-reseau`)

- [ ] Collect facts from both `sim/README.md`, `sim/Makefile`, `sim/configs/`, scenarios.
- [ ] Write the page per the spec; commands for both repositories where they differ.
- [ ] Build; no warning on the page.

### Task 3: Page 3, `temps-reel.rst` (label `temps-reel`)

- [ ] Collect facts (README "What it measures", adc_chain.h, processing.cpp ISR, the `isr-change` skill of 3p for the method of comparing two versions).
- [ ] Write the page per the spec: fixed limits quoted, measured worst cases pointed to the READMEs.
- [ ] Build; no warning on the page.

### Task 4: Integration

- [ ] `experts/index.rst` lists the three pages; toctree in `content/index.rst`; glossary entries the pages need; link from `principe-fonctionnement.rst` to page 1.
- [ ] Control characters, Grammalecte, pytest, build.
- [ ] Fresh review of the whole branch against the Review Focus; fix.
- [ ] Commit per page (`docs: …`), push via HTTPS, PR to the docs `dev` (check no PR exists first).

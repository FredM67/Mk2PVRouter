---
name: docs-build-check
description: Use before committing or opening a PR that changes anything under content/ of the Mk2PVRouter docs (RST pages, includes, conf.py), when `make html` cannot run locally (Windows, no WeasyPrint GTK libraries, no drawio) - to build the HTML anyway and see the warnings the change adds compared with dev or main.
---

# Building the docs and comparing the warnings

## Overview

CI builds the docs in a Linux image with drawio, graphviz and WeasyPrint. Locally, `make html`
usually fails before writing a page: `conf.py` imports the PDF builder, which loads WeasyPrint,
which needs GTK; the drawio extension stops the build at the first diagram. Do not skip the build
because of that, and do not report "not run locally" if this script can run.

`scripts/build_check.py` builds the HTML without those two (a stub `weasyprint`, the
`sphinx_simplepdf` and `sphinxcontrib.drawio` extensions left out), once for the working tree and
once for the base branch in a temporary git worktree, and prints only the difference.

## Steps

1. A Python with the requirements, once per machine, outside the repo:
   ```bash
   python -m venv "$TEMP/docs-venv"
   "$TEMP/docs-venv/Scripts/python" -m pip install -r requirements.txt   # bin/python on Linux/macOS
   ```
2. From the repo root, with the base branch of your PR (`dev` by default, `main` for a fix to main):
   ```bash
   git fetch origin
   "$TEMP/docs-venv/Scripts/python" .claude/skills/docs-build-check/scripts/build_check.py --base origin/dev
   ```
   `NEW` = a warning your change adds: fix it. `FIXED` = one it removes. Exit 0: nothing new.
   About 20 s for both builds.
3. To look at a page: `--keep _build/check` writes the HTML there (`_build/` is not committed).

## What it does not check

- Diagrams (drawio), graphviz graphs, the board renders copied by `make copy-assets` and the
  configurators: their warnings come from the environment and are left out. CI builds them.
- The PDF. A change to `pdf-page.css`, `_ext/singlepage.py` or the simplepdf settings needs CI.
- Warnings that already exist on the base branch: only the difference is shown (`--no-base`
  lists them all).

## Red flags

| Thought | Reality |
|---|---|
| "`make html` fails on this machine, CI will build it" | Run this script; CI is the second check, not the only one. |
| "0 new warnings, the page is right" | The build checks the RST, not the facts: see hw-claims-check and firmware-sync. |
| "I'll stash my changes to build the base" | The script builds the base in a separate worktree; leave the working tree alone. |

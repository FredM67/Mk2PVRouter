---
name: firmware-sync
description: Use when the PVRouter-1-phase or PVRouter-3-phase firmware changed and the Mk2PVRouter docs may no longer match - a Dependabot bump of the 1-phase/3-phase submodule, a firmware PR merged on dev, a firmware release before merging dev into main, or a question like "which pages does this firmware change affect" or "are the docs still right for the current firmware".
---

# Keeping the docs in step with the firmware

## Overview

The docs cite firmware facts: `config.h`/`calibration.h` settings, `#define` switches, file
names, limits (9 loads at most), baud rates, serial messages. When the firmware moves, some of
those become wrong without any doc file changing. This skill finds the pages a firmware range
touches. Whether each fact is right is decided as in **hw-claims-check**: the firmware source
is the authority, cite `file:line`.

## Which firmware for which docs

| Docs branch | Firmware it describes | Ref to check against |
|---|---|---|
| `main` (stable) | the commits pinned by the `1-phase`/`3-phase` submodules | `HEAD` of the submodule |
| `dev` and branches based on dev | firmware `dev` (CI moves the submodules there) | `origin/dev` |

A firmware change merged on firmware `dev` → a doc PR on `dev`. A Dependabot bump on `main` →
check the bump's range on `main`. Never commit a submodule pointer in a doc PR: Dependabot moves
them on `main`, CI on `dev`.

## Steps

1. **Fetch both firmwares**: `git -C 1-phase fetch origin` and `git -C 3-phase fetch origin`
   (after `git submodule update --init 1-phase 3-phase` if they are empty).
2. **Find the range** `old..new` of each firmware:
   - Dependabot PR: the two commits in its title, or `git diff main...<pr branch> -- 1-phase 3-phase`;
   - firmware PR on dev: its merge commit `<sha>^..<sha>`, or several PRs `<first>^..origin/dev`;
   - release (dev into main): pinned `HEAD..origin/dev`.
   The two firmwares usually change together (parity): check both even if one PR is named.
3. **Read the commit messages**: `git -C 3-phase log --format='%h %s%n%b' old..new`. A `!`
   (`fix!:`, `refactor!:`) is a breaking change: a setting renamed or moved, a limit, a pin.
   Note every behaviour change in your own words: the script below only sees names.
4. **Run the impact script** for each firmware:
   ```bash
   python .claude/skills/firmware-sync/scripts/firmware_impact.py content 3-phase old new
   python .claude/skills/firmware-sync/scripts/firmware_impact.py content 1-phase old new
   ```
   `CHANGED NAME: page:line, ...` = a name whose definition or use changed in the range, cited
   on those lines. `GONE` = cited, and removed by the range: a doc line is now wrong for sure.
5. **Run the stale check** at the target ref, both firmwares at once:
   ```bash
   python .claude/skills/firmware-sync/scripts/firmware_impact.py content --stale 1-phase@origin/dev 3-phase@origin/dev
   ```
   (`1-phase 3-phase` without `@ref` for `main`). `STALE` = a ``NAME`` or file name in the docs
   that exists in neither firmware. Device names (`COM3`) are false positives.
6. **For each reported line and each behaviour change from step 3**, open the doc line and the
   firmware source at `new`, and fix the doc when it disagrees. Also grep the docs in French
   for the concept, not only the name: a limit changed in `validation.h` is written « 9 sorties
   au plus » in the RST (#209). Pages most often concerned: `firmware/firmware-monophase.inc.rst`,
   `firmware/firmware-triphase.inc.rst`, `firmware/configurateur-*.rst`, `firmware/etalonnage-*.rst`,
   `troubleshooting*.rst`, `experts/*.rst`.
7. **Check and hand over**: `python scripts/check_typography.py --fix`, `make html`, or the
   **docs-build-check** skill where it cannot run (no new warning). In the commit message, cite the firmware PRs (`FredM67/PVRouter-3-phase#288`,
   `FredM67/PVRouter-1-phase#62`). In your reply, list each changed fact with its `file:line`
   source, and the lines you checked and left unchanged.

## Not the docs' job

- The configurators (`/configurateur/`, `/configurateur-monophase/`) are copied from the
  firmware repos at build time: no doc change for them, only for prose that describes them.
- The firmware's own Readme, CHANGELOG and Doxygen are not sources for the docs (see
  hw-claims-check). Read the code.

## Red flags

| Thought | Reality |
|---|---|
| "The script found nothing, the docs are fine" | It sees names, not behaviour. Read the commit messages (step 3). |
| "Only 3-phase changed in the PR title" | Parity: the 1-phase change is usually a sibling PR. Check both. |
| "`CHANGED` means the doc is wrong" | It means: read this line. Often the doc is still right. |
| "`--stale` against the submodules' `HEAD` says the docs are stale" | On a branch based on `dev`, the pinned commits are old: CI builds against `origin/dev`. Check against `@origin/dev` there. |
| "The stable docs need the dev name" | `main` describes the pinned firmware. Dev-only facts go to `dev`. |
| "I'll bump the submodule while I'm at it" | Not in a doc PR. |

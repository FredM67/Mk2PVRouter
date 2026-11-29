# Expert section, first page: the CT recorder (design)

## Intent

The CT recorder (`dev/CtRecorder` and `analysis/ct_recorder` in both firmware repositories) is
not in the documentation site. A user who reads "keep the CT1 filter values, they are
provisional" has no way to know it exists. The site gains an expert section, for useful tools
and for curious readers, and the recorder is its first page.

## Goals

- A new part of the menu, "Pour aller plus loin" (title to settle in review), after "Logiciel &
  Étalonnage": its own toctree and a short introduction page saying who it is for. Later pages
  (grid simulator, ISR measurements...) join it.
- One page for the CT recorder, valid for both routers: what it is for and when it is worth it,
  what you need, the four steps (upload, record, analyse, check), reading the result. The
  differences between routers in one table: the environment to upload, the load pin, CT1/CT2,
  the setting names the analysis prints. Details (burst pattern, excluded bursts, shift limits)
  stay in the firmware READMEs, linked by URL.
- A link to the page from both calibration pages (`etalonnage-monophase.rst`,
  `etalonnage-triphase.rst`), where the CT filter is mentioned or belongs.
- Fix the stale default in `etalonnage-monophase.rst`: `f_ctRatingDiverted` is 20 A since
  PVRouter-1-phase #54, not 50.

## Non-goals

- No other expert page now. No change to the firmware repositories.
- No separate single-phase and 3-phase pages (option B) and no page that only links to the
  READMEs (option C).

## Constraints

- French, as the whole site; repository rules in `CLAUDE.md` and `RST_SECTION_LEVELS.md` (title
  levels `=`, `-`, `~`). French typography: no-break space before `:` `;` `?` `!` and inside « ».
- Every claim checked in the firmware code (environments, pins, setting names, commands, the
  120 s warm-up, the 3-minute recording), not copied from memory. The site builds without new
  warnings (`make html`).
- The tool is marked "not yet tested on a real board", as its READMEs say.

## Approaches

- **A. One page for both routers (chosen by the user).** The tool is the same in both
  repositories; the differences fit in a table.
- B. Single-phase and 3-phase pages with shared `.inc.rst` files: consistent with the site, but
  three files for a page that is 90 % identical.
- C. A short page that links to the READMEs: least to maintain, but site readers who never go to
  GitHub get only a pointer.

## Left to the builder

- Page and folder names (e.g. `content/experts/index.rst`, `content/experts/enregistreur-ct.rst`),
  the section title and emoji in the style of the other captions.
- Glossary entries if the page uses terms the glossary lacks (burst, CT filter).

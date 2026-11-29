# Expert section: inside the router, the grid simulator, real-time measurements (design)

## Intent

The site explains the router at the user's level (`principe-fonctionnement.rst`,
`burst-fire-control.rst`): enough for most readers, as the user put it, "for dummies". A reader
with some technical background who wants to dig deeper finds nothing between those pages and the
firmware source. The expert section ("🔬 Outils avancés", PR #196) was set up as its own part of
the menu to host such pages; it has only the CT recorder so far. It gains three pages: how the
router works inside, with diagrams; the grid simulator, to see it work; the real-time
measurements, to understand why the timings are tight and how they are checked.

## Readers

Someone with a minimum of technical knowledge (knows what an ADC, an interrupt, RMS and a
microcontroller are, or is willing to look them up), who built or owns a router and is curious,
or who considers changing the firmware. Not the beginner: the general principle pages stay as
they are and are the entry point.

## Goals

Three pages under `content/experts/`, in this order, valid for both routers (single-phase
`PVRouter-1-phase` and 3-phase `PVRouter-3-phase`), with the differences said where they occur:

1. **Le routeur de l'intérieur** (how it works inside), readable without installing anything:
   - the measurement chain: voltage and current sensors, the ADC sampling one channel after the
     other in free-running mode, one conversion every 104 µs (1664 CPU cycles), a full sample set
     every 312 µs (single-phase: V, I1, I2) or 624 µs (3-phase: V1, I1, V2, I2, V3, I3); old
     board (AVcc reference) and new board (internal 1.1 V);
   - from samples to power: the DC offset removal, the mains cycle window from zero crossing to
     zero crossing, the real power per cycle;
   - the energy bucket: what it represents, its capacity (working zone), the thresholds and how
     they move, why the router exports or imports a little on purpose;
   - deciding the loads: once per mains cycle, priorities, burst fire, the switch at the zero
     crossing (the triac follows at the next crossing), relays and their own slower logic;
   - what runs in the interrupt and what runs in `loop()` (datalog every 5 s, serial output,
     temperatures, RF);
   - the differences between routers: notably the single-phase prediction of the end of the
     cycle (`fast_control.h`), the 3-phase per-phase sums.
   - the 3 × 230 V setup without neutral runs the 3-phase firmware unchanged
     (`choix-configuration.rst`): one paragraph saying what the voltage channels measure there,
     checked in the code, and a link to the wiring page; no separate diagrams (my call).
   Diagrams: the chain (sensor → ADC → ISR → bucket → loads), a timeline of the ADC channel
   sequence within a mains cycle, the bucket over time with its thresholds and the load
   switching.
2. **Le simulateur de réseau** (`grid_sim`, `sim/` of both firmware repositories):
   - what it is: the unmodified firmware running in simavr, fed a simulated grid (voltage,
     PV production, house consumption, loads that react to the router's pins);
   - installing it (Linux or WSL; simavr), building the firmware for the simulator, running one
     scenario and all of them;
   - reading the report: grid import/export per phase, per load switch-ons, energy and switching
     latency, relays, RF, temperatures; the serial output with simulated time;
   - what it is good for (trying a setting before flashing, checking a change) and its limits;
   - writing or changing a scenario, at the level the README allows.
3. **Mesurer le temps réel** (real-time measurements):
   - the budget: one ADC interrupt per conversion, 1664 cycles between two; why the ISR writes
     ADMUX for the conversion after next, and the datasheet's 128-cycle rule;
   - what goes wrong if the ISR is too long (overruns, misfiled samples) and why it would not
     show as a crash but as wrong measurements;
   - the figures the simulator gives (`ADC ISR average / max`, ISR overruns, misfiled samples,
     ADMUX delay, min sample sets, 1-Wire timing relative to the mains cycle) and how to read
     them; comparing two firmware versions;
   - kept for readers who change the firmware; the page says so at the top.
   - the fixed limits are quoted (1664 cycles, 128 cycles, 104 µs); the measured worst cases,
     which change with every ISR change, are not copied: the page shows how to read them and
     points to each repository's `sim/README.md` for the current values (my call).

The expert index page lists the new pages; the general principle page links to page 1 ("pour
aller plus loin").

## Non-goals

- No change to the firmware repositories, their READMEs or the simulator.
- No code walkthrough line by line: the pages explain mechanisms and name the files and
  settings where they live, they do not reproduce source code beyond short excerpts.
- No duplication of the user-level pages: page 1 starts where `principe-fonctionnement.rst`
  stops and links back to it.
- No English versions.

## Anti-goals

- A page 1 that only a firmware contributor can follow (it must work with diagrams and plain
  explanations first, numbers second).
- Claims that drift from the code: every figure (timings, channel order, periods, thresholds,
  setting names, commands) is checked in the firmware repositories' `dev` branch.

## Constraints

- French, repository rules (`CLAUDE.md`, `RST_SECTION_LEVELS.md`: `=` over and under for page
  titles, `-`, `~`); no-break space U+00A0 before `:` `;` `?` `!` and inside « ».
- Diagrams in Graphviz (`sphinx.ext.graphviz`, already used by `principe-fonctionnement.dot`),
  so they build everywhere; no drawio (its CLI is missing in the local build). Plots, if any,
  are committed SVG or PNG images with the command that produced them noted in the page source.
- Links to the firmware repositories by full URL on `dev`.
- The site builds without new warnings; `pytest tests` passes.
- Simulator commands as the firmware repos' `sim/README.md` gives them (Linux/WSL,
  `PVR_SIM_BUILD=1 sh sim/configs/sim_config.sh` before building, `make -C sim check`, ...),
  for both repositories where they differ.

## Firmware version

The pages describe the firmware repositories' `dev` branch (simulator, `fast_control.h`, ISR
figures), as the CT recorder page does, with no version note; the PR goes to the docs `dev`
(user's decision: "Just do it on dev, as we've done before").

## Approaches

- **A. Three pages: inside, simulator, real-time (chosen by the user).** Each page answers one
  question; page 1 needs no tools.
- B. Two pages, the real-time measurements as a section of the simulator page: shorter, but
  the most specialised part weighs on a page meant for running scenarios.
- C. Short pages linking to the firmware READMEs: least to maintain, but the target readers land
  on English contributor documents.

## Order of work

Page 1 first (its own commit), then 2, then 3, in one pull request to the docs repository's
`dev`; or one PR per page if page 1 turns out long. Builder's call.

## Left to the builder

- File names (e.g. `routeur-interieur.rst`, `simulateur.rst`, `temps-reel.rst`), titles and
  sub-section split.
- Glossary entries for the new terms (ISR, ADC, ADMUX, energy bucket if missing).
- Which plots, if any, beyond the three Graphviz diagrams.

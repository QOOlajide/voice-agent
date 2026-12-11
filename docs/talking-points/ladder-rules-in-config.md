# Talking point: moving the ladder's rules into the config

Date: 2026-12-11. Slice 1a of the ladder counters (decision 17, item 30).
Written to revisit and explain in interviews.

## The short version

I moved a tuning number for the rescue ladder out of the code and into a
config file, and fixed a circular import that the move would have caused.
No behaviour changed; every existing test still passed.

## What changed, precisely

1. **A new setting in `engine/config/engine.config.json`:**
   `"successes_to_ease": 2`, in the `"ladder"` section next to
   `rung_order`. Nothing was renamed: it is a new setting that holds a
   number the design had already chosen.
2. **`LadderRules` moved** from `config.py` to `ladder.py`. `LadderRules`
   is the model that reads and checks the `"ladder"` section of the
   config.
3. **`transition(state, event, rules)`** now receives the whole rules
   object instead of only the rung order. Its first line,
   `rung_order = rules.rung_order`, unpacks the order, so the rest of the
   function did not change.

## What `successes_to_ease` means

It controls **when the conversation gets harder again** after it was made
easier.

- **Step-down** is how much Khālid simplifies his Arabic: 0 is normal, 1
  is short or either/or questions, 2 is yes/no questions with known words
  only. It goes **up** when the learner struggles (a failed rescue).
- It comes back **down** by 1 after a number of good turns in a row.
  Decision 17, item 6: "Step-down goes down (−1) after 2 successes in a
  row, not after every success, to avoid the rubber-band effect (one lucky
  answer snapping Khālid back to normal)."
- `successes_to_ease` is that number: **2**. It is a starting guess, an
  experiment to tune with real sessions.

Example, at step-down 2:

```
answers well        → 1 success in a row
answers well        → 2 → step-down 2 → 1, count back to 0
answer didn't land  → 0 (the row is broken)
```

## Why it must be 1 or more (`Field(ge=1)`)

Two different numbers are easy to mix up:

| | What it is | Allowed values |
|---|---|---|
| `step_down` (on the state) | how simple Khālid is **right now** | 0, 1 or 2; **starts at 0** (normal) |
| `successes_to_ease` (in the config) | **how many** good turns in a row before easing | 1 or more; set to 2 |

`step_down` starting at 0 is correct: that is "normal conversation".

`successes_to_ease` is a **count of turns to wait for**. A value of 0
would mean "ease after zero successes": step-down would drop on every
turn, even after a failure, so it could never stay up and the learner
would never get extra help. That is nonsense, so the config check refuses
it. `Field(ge=1)` is Pydantic for "greater than or equal to 1"; a test
(`test_successes_to_ease_must_be_at_least_1`) proves 0 and −1 are refused.

## Why a config file instead of a number in the code

- **The spec puts it there.** Engine spec, line 102:
  "`config/engine.config.json` — stuck phrases, hesitation patterns,
  ladder rules. Versioned; every session records the version."
- **Decision 17 said so.** Its consequences: "All thresholds (3 in 5
  turns, 2 in a row, 3 failures) are starting guesses to tune, and belong
  in the config."
- **Tuning without code changes.** The number is a guess; changing it
  should not need a code change, a review of logic, or a new release of
  the engine.
- **Replay.** The config is versioned and each session records its
  version, so a replayed session shows which threshold it ran with.
- **Fail fast.** The config is checked once, when it loads; a bad value
  stops the engine at start-up with a clear error instead of misbehaving
  mid-conversation.

## What `engine.config.json` contains

Three sections:

1. **`version`** (`"0.1.0"`): recorded with every session, so logs can be
   matched to the exact rules that produced them.
2. **`stuck_phrases`**: the phrases a learner says when lost, matched in
   order, specific before general (decisions 7, 13, 14). Each has an `id`,
   an `action` (what the engine does), an `entry_rung` (where a rescue
   starts) and regex patterns in Arabic and English. The six today:
   `understood_but_not`, `what_do_you_mean`, `what_does_x_mean`,
   `do_you_mean`, `repeat_please`, `didnt_understand`.
3. **`ladder`**: the rescue ladder's rules.
   - `rung_order`: cue → repeat → explain → English word → starter. The
     loader accepts only the spec's order for now (decision 17, item 20).
   - `successes_to_ease`: 2 (this change).

Rule of thumb used in this project: **data that may change for tuning or
content goes in the config; logic stays in code.** The rung order and the
thresholds are data; what happens on each event is logic.

## The circular import, and why moving `LadderRules` fixed it

- `config.py` already imported from `ladder.py` (it needs `LadderStep`).
- To use the new threshold, `transition` (in `ladder.py`) needs
  `LadderRules`. If `ladder.py` imported it from `config.py`, each file
  would import the other: Python cannot finish loading either one, and
  the engine fails at start-up with an `ImportError`. That is a
  **circular import**.
- Fix: move `LadderRules` into `ladder.py`, next to `transition`, its
  only user. `config.py` imports it from there, so the dependency runs one
  way only: `config.py → ladder.py`.

## How it was tested

- New: the shipped value is 2; `successes_to_ease` of 0 or −1 is refused
  (3 runs).
- One existing test built a config by hand and needed the new required
  field ("Field required" otherwise).
- The shared test rules (`RULES`) are built with `model_validate`, the
  same checked path the real config uses.
- One test builds rules with `model_construct`, which **skips** the
  checks on purpose: it passes a swapped rung order to prove `transition`
  follows whatever order it is given, which the config itself (rightly)
  refuses today.
- Result: 186 tests passed (183 before, plus 3), with no expected result
  changed.

## Fundamentals to mention

- **Configuration over code**: tunable values live in versioned data.
- **Fail fast**: invalid config refused at load time.
- **Dependency direction / avoiding circular imports**: a model lives
  next to its user; dependencies point one way.
- **Refactor safely**: a change with no behaviour change is proven by the
  existing tests staying green.

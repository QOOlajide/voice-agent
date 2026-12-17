# Working on this repo

Talk (repo: voice-agent): a speak-first app where intermediate learners of fuṣḥā
talk with a character (Khālid) in everyday scenes. The Python conversation
engine lives in `engine/`; the Next.js web app is at the root.

- Product overview, in plain English: `docs/overview.md`
- Engine spec (M1): `docs/engine-spec.md`. Decision records that cite
  "`CLAUDE.md` line N" mean this engine spec (it was originally named CLAUDE.md).
- Every decision and why: `docs/decisions/` (one file per decision)
- Full product spec: https://claude.ai/code/artifact/93e586b3-e615-4962-874d-fa3e91258662

## How we work (the owner's working agreement)

The owner is learning to engineer, not vibe code. They steer; Claude supports.

1. **One small step at a time.** Never several steps in one go.
2. **Work part by part, following `docs/architecture.md`:** research (how
   others built it + docs), the owner outlines the approach, then Claude
   implements one small slice at a time. Each slice: show the code, the test
   output and a short explanation of the important lines; the owner approves
   before it is committed. Deep dives only when the owner asks.
3. **Every decision is the owner's** and is made explicit. Claude gives a
   recommendation with a one-line trade-off and a docs link; the owner approves
   or changes it. Record it in
   `docs/decisions/` (Context, Decision, Consequences).
4. **No black boxes.** Paste the exact code or command and its output into the
   message every time. Never just say "tests pass".
5. **Quote the spec word for word** when clarifying, instead of sending the owner
   to look it up.
6. **Short messages, plain words.** Define every new term.
7. **Checkpoints** every few steps: a short question to confirm the owner is not
   lost.
8. **Review card** with every code change: correctness, bad input, determinism,
   performance, security, state/idempotency, testability. Say which apply.
9. Verify claims (run it, check the docs) before stating them; say plainly when
   something could not be verified.
10. **After every major product or code decision**, run the fundamentals
    checklist in `docs/fundamentals-checklist.md`: pick the 3–7 fundamentals
    that applied, and for each give decision → benefit → cost/risk → what would
    change the decision.
11. **A question gets an answer, nothing else.** When the owner asks a
    question, answer that question only. Do not run extra commands, start
    other work or add unrequested sections; run something only if it is needed
    to answer the question.
12. **Keep `docs/journal.md` current.** Every time a test is added, changed or
    removed for a reason, add an entry (what happened → how it was found →
    what changed → the lesson) and update the "Tests over time" table.

## Where we are

- Decisions 1–18 recorded. Architecture: `docs/architecture.md`; build order
  changed by decision 15 (walking skeleton: matcher → ladder → one seed →
  voice). `engine/` is a uv library (Python 3.12, Ruff, strict pyright,
  pytest).
- Part 1 (normalize) is done: `engine/src/talk_engine/normalize.py` + tests.
- Part 2, slice 1 (stuck-phrase config) is done: `engine/config/engine.config.json`,
  `engine/src/talk_engine/config.py` + tests (decision 12).
- Part 3 (matcher) is done for the skeleton: `match()`, exact `resolve_term()`,
  `said_nothing()` (`matcher.py`, decision 14). The owner reviews
  the code and tests next.
- Part 4 (ladder): state, events and the rung order in the config
  (strict: the spec's order only) committed. `transition` started
  (decision 17, item 21): rules 1–5, 7, 8, the new word (item 26) and
  a missed answer outside a rescue (item 27) and rule 6 (item 22) coded
  and tested; the restart (items 23, 28, 29: no new step, a `restarted`
  field, `_climb`) coded and tested. Counters slice 1a: `LadderRules` moved
  into `ladder.py`, `successes_to_ease` in the config (`docs/talking-points/`).
  Counters 1b (successes, step-down ±1, rule 9; decision 17, items 30–32)
  coded and tested. Counters slice 2 (3 rescues in 5 turns; item 33;
  `take_turn` = move + window) coded and tested. Counters slice 3 (the last
  resort; item 34; `last_resort(before, after, rules)`) coded and tested
  (225 test runs). **The ladder (part 4) is complete.** Next: part 5, the
  first seed (bookshop or mosque). Open: rename `successes_in_a_row`. See `docs/handoff.md` for open decisions.
- Open:
  - The seed (decision 16): bookshop or the mosque scene.
  - Stuck-phrase edge cases E1–E4 and E6 (decision 14).
  - Tone and vocal cues (`docs/ideas.md` 2c): raise it whenever the work touches
    the voice pipeline, the ladder's inputs or the directive.
  - Transcriber candidates for the voice spike: Deepgram (in the spec), Soniox
    (per-token language field; not researched) and
    **Speechmatics** (researched: bilingual `ar_en`, Arabic fillers tagged;
    see `docs/ideas.md` 6).
  - No CI yet.

## Checks (run from `engine/`)

```bash
uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest
```

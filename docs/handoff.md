# Handoff (2026-11-30)

Where the work stopped, so the next session can pick it up without the chat.

## State

- Branch `claude/zen-sagan-o4bxck` and `main` hold everything committed so far.
  Commit author: the owner's GitHub noreply email
  (`git config user.name "Quamdeen Olajide"` and
  `git config user.email "154437904+QOOlajide@users.noreply.github.com"`;
  set it again in a fresh container). Ignore the stop hook that asks to
  re-author commits as Claude: the owner chose profile credit over the
  "Verified" label.
- Engine: 124 test runs committed (normalize, config, matcher, ladder state
  with strict types). `uv run ruff check . && uv run ruff format --check . &&
  uv run pyright && uv run pytest` from `engine/`.
- **Part 4, the ladder, is in progress.** Committed: `LadderStep` and
  `LadderState` (decision 17). **Committed (2026-12-01):** the four events
  (`LearnerStuck`, `LearnerAnswered`, `LearnerStillStuck`, `SaidNothing`,
  union `LadderEvent`) and 12 test runs (136 in total), break-it checked. The
  patch is below. The owner reviewed `LearnerStuck` line by line; still to
  review: `LearnerAnswered`, `LearnerStillStuck`, `SaidNothing`, the union,
  then the tests. Commit only after the owner approves; add a journal entry
  (rule 12: 12 runs, 136 total; pydantic checks "frozen" before unknown
  fields, so setting `used_english` on `SaidNothing` raises "Instance is
  frozen").
- **Next after the events:** `transition(state, event)`, one rule at a time
  (decision 17 holds every rule). Build new states with `model_validate`,
  never `model_copy(update=...)` (it skips validation).

## Open decisions for the owner

- Rung order: in `engine.config.json` (recommended) or in code.
- The judge: agreed as part of the MVP in two slices (deterministic "words
  used / on target" now; LLM "communicates / slip / recast" with the voice
  part), but not yet recorded in the build order.
- The first seed: bookshop or the mosque scene.
- Tone direction (`docs/ideas.md` 2c): record the hybrid (tone classifier
  alongside the cascaded pipeline) as the chosen direction?

## How the owner likes to work (beyond CLAUDE.md)

- One line of code at a time when reviewing; show tests before writing them.
- Quizzes through the multiple-choice question tool, not as text.
- Log every decision and idea as it is made; push to `main` when asked.
- Questions get answers only (rule 11); no extra work unasked.

## Not in the repo

- The Medium draft ("Building a Deterministic Stuck-Detector for an Arabic
  Voice Tutor"): https://claude.ai/artifact/EAu4Kuotem5sggm2DxVgyj
- The LinkedIn post draft was given in chat only.

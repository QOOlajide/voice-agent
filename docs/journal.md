# Engineering journal

Talking points for discussing the project: what was built, what went wrong,
how it was caught and what changed. Decisions themselves live in
`docs/decisions/`; this journal is the story around them.

## Tests over time

Test runs (a test with several example rows runs once per row), measured
with `pytest --collect-only` at every commit that changed the tests:

| Date | Commit | Runs | What changed |
|---|---|---|---|
| 2026-10-30 | `c57ee3e` | 1 | engine created; smoke test only |
| 2026-11-04 | `30a01ba` | 24 | normalize (part 1): 15 tests, 23 runs |
| 2026-11-09 | `fd1c3e9` | 45 | stuck-phrase config (part 2): 21 runs |
| 2026-11-11 | `0a527ba` | 49 | matcher start-up half: 4 runs |
| 2026-11-16 | `c5a324d` | 109 | matcher finished: `match()`, resolution, said nothing |
| 2026-11-16 | `0310730` | 109 | two result tests merged into one parametrized test |
| 2026-11-18 | `686e777` | 108 | determinism test removed |
| 2026-11-25 | `22d567d` | 118 | ladder state (part 4, slice 1): 10 runs |
| 2026-11-27 | `4a12a5f` | 124 | ladder state: strict types, non-empty term: 6 runs |
| 2026-12-01 | `abb0c10` | 135 | ladder events: 11 runs |
| 2026-12-02 | `4f6bf0e` | 142 | rung order in the config: 7 runs |
| 2026-12-05 | `be6f64c` | 145 | transition starter, rule 8 (said nothing): 3 runs |
| 2026-12-07 | `52d8c93` | 150 | rule 7 (after the fallback): 5 runs |
| 2026-12-07 | `abf1d82` | 161 | tests for rules 1–5, the order, rules not coded yet: 11 runs |
| 2026-12-07 | `6e5ca0c` | 163 | a new word mid-ladder starts a fresh rescue: 2 runs |
| 2026-12-07 | `8ce25c6` | 164 | a missed answer outside a rescue changes nothing; event renamed: 1 run |
| 2026-12-08 | `4c92ed8` | 170 | rule 6's memory: `rescue_rung`, `check_retried`: 6 runs |
| 2026-12-09 | `b79cbec` | 176 | rule 6: a failed concept check goes back once: 6 runs net |
| 2026-12-11 | `48698fd` | 183 | the restart (`restarted`, `_climb`): 7 runs; 1 row changed |
| 2026-12-11 | `86376e0` | 186 | rules moved into `ladder.py`, `successes_to_ease` in the config: 3 runs |
| 2026-12-14 | `6418ad1` | 199 | counters 1b: successes, step-down ±1, rule 9: 13 new runs, 8 rows changed, 1 test removed |
| 2026-12-15 | `ffa46e8` | 212 | counters slice 2: 3 rescues in 5 turns (`take_turn`): 13 new runs |
| 2026-12-17 | `a8c639d` | 225 | counters slice 3: the last resort, `last_resort`: 13 new runs, 1 row moved |

| 2026-12-18 | Speechmatics spike branch | 225 engine (previous); 2 spike | isolated microphone streaming and unavailable microphone; spike tests executed directly, not collected by pytest |
| 2026-12-24 | uncommitted | 231 | VAD turn join: 4 new spike tests; pytest now collects `tests/test_speechmatics_mic.py` (`pythonpath = ["spikes"]`) |
| 2026-12-25 | uncommitted | 228 | join removed: 4 join tests dropped, 1 raw-`EndOfTurn` test added; 225 engine + 3 spike |
| 2026-12-25 | uncommitted | 228 | cluttered raw prints replaced by partial / final / turn-end lines; same 3 spike tests |
| 2026-12-28 | uncommitted | 235 | turn join restored: 7 new spike tests (join, empty, partials ignored, next turn, missing fields); diarization off; 225 engine + 10 spike |
| 2026-12-28 | uncommitted | 230 | join tests cut to 3: two finals join, partials stay out, next turn starts empty; 225 engine + 5 spike |
| 2026-12-29 | uncommitted | 230 | `test_config.py` now imports `LadderRules` from `talk_engine.ladder`; no runs added or removed |
| 2026-12-30 | uncommitted | 244 | bookshop seed + loader: 14 new runs |
| 2026-12-30 | uncommitted | 243 | scene length moved to the config: 1 seed test removed |
| 2026-12-31 | uncommitted | 237 | seed is a word pool, not a fixed goal: 6 old seed tests removed |
| 2026-12-31 | uncommitted | 241 | G6 seed tests: 6 new cases, 2 load errors made specific |
| 2026-12-31 | uncommitted | 247 | seed version, pool cap, Arabic check, pick_new_words: 6 new runs |
| 2027-01-01 | uncommitted | 252 | unreadable seed files and malformed versions: 5 new runs |
| 2027-01-01 | uncommitted | 253 | picker tests own their pool; known word with vowels: 1 new run |

## Tests that were wrong, or caught something

Each entry: what happened → how it was found → what changed → the lesson.

### Normalize (part 1)
- **Unicode failure modes found by testing failure modes.** A separate hamza
  mark (ا + ٔ) and the ligature ﻻ did not normalize like their ordinary
  forms. Found by writing tests for inputs that look the same but are
  stored differently. Fixed by adding Unicode NFKC as step 0 (decision 8).
  Lesson: text that looks identical is not always identical.
- **A test dropped, a test kept.** Of two candidate tests, one was dropped
  as redundant; punctuation-only input becoming "" was kept as crash
  prevention. Lesson: every test needs a failure it guards against.

### Config (part 2)
- **The validator flagged its own patterns.** The check "patterns must be
  in normalized form" rejected the `P` in `(?P<…>` and the `S` in `\S` as
  uppercase English letters; 4 tests failed. Fixed by stripping regex syntax
  before checking letters. Lesson: the tests caught a bug in the checking
  code, not in the data.
- **A missing test, added after the owner questioned the test list.**
  Patterns with stray spaces (double, leading, trailing, tabs) would never
  match normalized text, and nothing checked for them. Added 4 rows.
  Lesson: review the test list itself, not just the code.

### Matcher (part 3)
- **A test exposed a dead config line.** The test "the result names the
  pattern that matched" expected "من فضلك كرر" to be caught by the line
  `من فضلك (اعد|كرر)`. It failed: under search, the line
  `(اعد|كرر)( من فضلك)?` always matches first, so the second line could
  never fire. Removed it (decision 14, item 7). Lesson: write the expected
  answer before running; the assistant's belief was wrong, and only the
  test showed it.
- **A test that passed for the wrong reason.** "مكتبة" was meant to prove
  that "كتاب" is not matched inside a longer word, but "مكتبة" does not
  contain "كتاب" at all. Replaced by "الكتابة", which does. Found by
  re-reading the tests before committing. Lesson: a passing test proves
  nothing until you know why it passes.
- **A "tie" test that was not a tie.** It used "كتاب" (4 letters) against
  "قلم" (3), so length decided, not the tie rule. Replaced by "قلم" and
  "باب", 3 letters each. Lesson: check the test exercises the rule its name
  claims.
- **Break-it checks: proving tests can fail.** Each rule was broken on
  purpose for one run: whole-word check removed → 2 failed; ties to the last
  target → 1 failed; longest-wins removed → 3 failed; old one-word capture →
  4 failed. Punctuation cleaning switched off → 3 of 7 failed, and the 4 that
  passed revealed a second protection: the `\b` word boundary trims trailing
  punctuation. Lesson: a test you have never seen fail is a guess.
- **A row changed because the design changed.** "ما معنى طبعة، يا أستاذ"
  first expected "طبعة"; under capture-everything (decision 14, item 8) the
  matcher keeps "طبعة يا استاذ" raw and resolution picks "طبعة". The row
  still checks what it is for: no comma.
- **Two tests merged.** "Carries what the ladder needs" (Arabic) and
  "labelled English" checked the same behaviour, so they became one
  parametrized test, and the English row gained checks for action and rung.
  Asked whether this breaks testing fundamentals: no, one behaviour per test
  still holds ("DAMP, not DRY").
- **A test removed because it proved nothing.** "Same input twice gives an
  equal result" could not fail: the matcher has no state and no randomness.
  Removed; to revisit if the matcher gains state.
- **Test rows labelled by evidence.** For `said_nothing`, an empty transcript
  is documented for Deepgram; punctuation-only is plausible; spaces, "…" and
  a line break are assumptions, kept as cheap insurance and to be checked
  against real transcripts at the voice step.
- **Known weak spot, kept on purpose.** In "the result names the pattern",
  two rows use input identical to the pattern text, so they cannot tell the
  pattern apart from the learner's words. The owner chose to keep them.

### Ladder (part 4)
- **A pydantic trap found before it bit.** The ladder state is frozen, and
  the pydantic equivalent of `dataclasses.replace` is `model_copy(update=…)`.
  A quick check showed it does not validate: `step_down=5` was accepted
  silently, skipping the `Field(ge=0, le=2)` guard. `model_validate` refused
  it. So the transition function (slice 2) must build each new state with
  `model_validate`, with a test. Lesson: check what a convenience method
  skips before relying on it.
- **`raise ValueError`, not `assert`, for the state's guard.** The guard
  "no term outside a rescue" raises `ValueError`. Checked: pydantic turns
  only `ValueError` (and `AssertionError`) into a `ValidationError`; a
  `TypeError` or `RuntimeError` escapes unconverted. And `python -O` (or
  `PYTHONOPTIMIZE=1`) deletes `assert` statements: a two-line demo ran past
  a false assert. Tests are unaffected: with optimization on, the normalize
  tests still passed (23), and pytest warned that only asserts outside test
  files are ignored, because it rewrites asserts in test files. Lesson:
  `assert` in tests, `raise` in code the program depends on.

- **A probe found silent conversions.** Feeding the ladder state odd inputs
  showed pydantic's default "lax mode" accepted `step=3`, `step="3"`,
  `step_down=True` and `step_down="1"`, quietly converting them, and accepted
  an empty `term=""`. Only our own code builds these states, so a wrong type
  means a bug that should fail loudly. Fix: `strict=True` and
  `min_length=1` on `term`. The 5 new refusal tests failed before the fix
  (no error was raised) and passed after it. A sixth test checked that
  strict mode does not break replay: a state saved as JSON (where `step` is
  the number 3) still loads back exactly, so pydantic's JSON leniency for
  enums holds. Lesson: probe a model with wrong inputs, not only right ones;
  "it accepted it" can be the bug.

- **Two fields that could contradict, then one.** `LearnerAnswered` first
  stored `used_english` and `english_parts`, with a guard refusing
  contradictions (break-it checked: 2 rows failed without it). The owner
  asked how a single field would look: `used_english` became a property
  derived from `english_parts`, so a contradiction is impossible and the
  guard and its 4 consistency rows went away.
- **A computed field broke replay.** Making `used_english` a pydantic
  `@computed_field` (so it would be saved in the event log) was checked
  with a JSON round trip: saving wrote `used_english` into the JSON, and
  loading it back failed with "Extra inputs are not permitted", because
  `extra="forbid"` refuses the key. Kept a plain property; added a
  round-trip test. Lesson: test the full save-and-load path, not only
  creation.
- **A test name that claimed too much.** "An answer in Arabic used no
  English" only checked `LearnerAnswered()` with an empty list; the event
  never sees the learner's words. The owner caught it; it became
  `test_used_english_follows_english_parts`. Tests with real Arabic input
  belong to the English detector, deferred until the transcriber is chosen
  (decision 17, item 19).
- **Frozen is checked first.** Setting a field that does not exist on a
  frozen event (`SaidNothing().used_english = True`) raises "Instance is
  frozen", so one test covers all three events.

- **Five refusals that passed for the wrong reason.** The rung-order
  tests were run before the check existed. Five of six "must be refused"
  rows already passed: pydantic refused the names (`"cue"`) because a
  `LadderStep` expects a number, not because of our order rule; a correct
  config would have been refused too. Fix: the test now requires our own
  message ("rung_order must be the spec order"); then all six failed until
  the check was written, and passed after. Lesson: `pytest.raises` with a
  vague `match` can pass on the wrong error; match the message you mean.
- **A test dropped before it was written.** "Rungs can be reordered" was
  proposed for an "any order" rule; the owner chose a strict order first
  (adapt later), so it became a sixth refusal row (a swapped order).
- **An existing test needed the new field.** `test_duplicate_ids_are_refused`
  builds a config by hand; once `ladder` became required, that config
  failed for the missing field before reaching the duplicate check. Added
  the `ladder` section to it.

- **Why three rows for "said nothing changes nothing".** Break-it check:
  rule 8 was changed to return a fresh `LadderState()` instead of the
  state. The mid-rescue and concept-check rows failed; the calm row still
  passed, because a fresh state equals a calm one. One row alone would
  have hidden the bug. The owner asked whether to mock the event; a real
  `SaidNothing()` is used, since it is a value object with no behaviour
  (Mockito: "Don't mock value objects"). Lesson: pick rows where the wrong
  answer looks different from the right one.
- **A blocked command saved uncommitted work.** For the break-it check, the
  plan was to undo the change with `git checkout -- ladder.py`; the
  environment's safety check refused it, because it would also have erased
  the uncommitted `transition` code. The change was undone by editing the
  line back instead. Lesson: `git checkout -- file` throws away every
  uncommitted change in that file, not just the last one.

- **A question about inputs exposed a clash between two decisions.** The
  rule 7 test first had 3 rows, all with the same term. The owner asked
  whether it holds with different terms; a quick run showed the rule
  ignores terms, and that a new word right after the fallback would be
  dropped, against item 26 (rescue a new target word). The owner chose to
  drop it (item 24, choice B), and 2 rows were added (a new word; no term
  and an English answer). Failing first: with the rule removed, all rows
  failed. Lesson: vary the inputs a rule ignores, to prove it ignores them.

- **Only a different order can tell "read the list" from "add 1".**
  Break-it check: `_next_rung` was changed to `step + 1`. Every rules-table
  row still passed, because with the spec's order both give the same next
  rung; only `test_next_rung_follows_the_order_given` (a swapped order)
  failed. Lesson: when two implementations agree on the normal inputs, a
  test needs an input where they disagree.
- **Draft rows that went stale while waiting.** The "refuse to guess"
  rows were drafted before rules 6, 7 and 9 were decided. By commit time,
  rule 7 was coded (its row would have failed) and "still stuck with no
  rescue" was decided as a real error (item 25), so both rows were
  dropped and the test renamed from "undecided" to "not coded yet".

- **A contrast row that passed before the code.** The new-word test has
  two rows: a new word (fresh rescue) and the same word again (next rung).
  Before the code, only the first failed; the second describes behaviour
  that must not change, so it passing both times is the point. The owner
  then asked why "on a rung?" was checked twice; the two `if`s were nested
  so it is checked once (DRY), with no test change. Lesson: a refactor that
  keeps the tests green is the tests doing their job.

- **A test written for a rule the owner then overturned.** The first
  version raised `ValueError` when "still stuck" arrived with no rescue
  running (item 25), with a test that failed first and then passed. Before
  committing, the owner asked whether being stuck always means a rescue.
  Working through "أريد كتاب" to "which edition?" showed the judge's "no"
  will happen on normal turns: a speaking problem, not a bug. The test was
  replaced by "changes nothing" (item 27), checked against the old code
  (it failed on the error), and the event was renamed `DidNotCommunicate`
  so its name covers both cases. Lesson: a green test only proves the code
  matches the rule; the rule itself still needs questioning.

- **Matching our own message paid off again.** The 4 refusal rows for the
  new fields were run before the fields existed. Pydantic already refused
  them, as unknown fields ("extra"), so a test matching only
  `ValidationError` would have passed for the wrong reason. Each row
  matches our message ("only during the concept check", "must be a rung"),
  so all failed until the validator was written. Lesson (from the rung
  order): match the message you mean, not just the error type.

- **A new field exposed a bug in finished rules.** Adding `check_retried`
  raised a question: can a rescue end while it is `True`? Yes (go back
  once, climb to the fallback, answer). Rules 5 and 7 each wrote their own
  "end the rescue" and cleared only `step` and `term`, so the leftover
  flag made the calm state invalid. Two rows reproduced it (the fallback
  after a go-back; a new word after a go-back) and failed before the fix:
  one `_end_rescue` helper that every ending now uses. Lesson: when a state
  gains a field, check every place that resets the state.
- **Existing tests changed because a rule got stricter.** Making the
  concept check require `rescue_rung` (both directions) meant updating the
  4 existing test states that build a concept check; the two "not coded
  yet" rows for rule 6 were removed now that it is coded (rule 9's row
  stays). The owner asked how a True/False can test "once": the assertion
  compares the whole state, so `check_retried` flipping from False to True
  (and back to calm on the second failure) is what is checked.

- **A collection error is not proof of a rule.** The restart tests were run
  before the code: the whole file failed to load ("Extra inputs are not
  permitted"), because the rows build states with `restarted` at import
  time. That only proved the field was missing. A break-it check (field
  present, restart switched off in `_climb`) failed 3 rows: the two
  restart rows and the changed "same word again" row. Lesson: a failure
  before the code must fail for the reason the test is about.
- **An existing row changed with the rule.** "The same word again" on
  `EXPLAIN` expected `ENGLISH_WORD`; under the restart (item 23) that
  climb goes back to `CUE` with `restarted=True`, so the row was updated
  (decision 17, item 29).

- **A refactor proven by tests that did not change.** Moving `LadderRules`
  into `ladder.py` (to avoid a circular import) and passing the rules into
  `transition` touched every `transition` call in the tests, but no
  expected result changed and all 183 still passed. One hand-built config
  in `test_duplicate_ids_are_refused` needed the new required field
  (it failed with "Field required" first). The swapped-order test now
  builds its rules with `model_construct`, skipping the config's check on
  purpose. Lesson: a pure reshuffle should leave every expectation alone;
  if one has to change, it is not a pure reshuffle.

- **Old rows changed because a failed rescue now costs something.** Eight
  rows (rule 7 ×5, rule 6's second failure ×2, the fallback after a
  go-back) expected a calm `LadderState()`; each is a failed rescue, so
  they now expect `LadderState(step_down=1)`. The "rule 9: not coded yet"
  test was removed now that rule 9 is coded.
- **A row that passed for the wrong reason, then proved itself.** Before
  the code, "a failed rescue at step-down 2 stays 2" already passed:
  nothing ever changed step-down. After the code, a break-it check
  (removing `min(..., 2)`) made exactly that row fail. Lesson: a row that
  passes before the code needs a break-it check after it.
- **Three break-it checks for 1b.** No cap at 2 → 1 failed. Counting the
  row at step-down 0 → 4 failed (the new check refuses it, even in rescue
  endings). English counted as a success → 1 failed. Each restored after.
- **A gap left on purpose.** English in the concept check (rule 5) has no
  test; break 3 only reached rule 9. Recorded in decision 17, item 32.
- **Pseudocode is not code.** The owner reviewed the helpers as
  pseudocode, then saw "the code does not exist yet" while the tests
  failed, and was confused. Lesson: say plainly which stage a piece of
  code is at: plan, test, or real.

- **A stub showed the tests failing for the right reason.** The first run
  failed only because `take_turn` did not exist (an import error), which
  proves nothing about the rule. A stub that did the move without the
  window made the 7 window rows fail (silence passed, as it should).
- **A break-it check found a missing row.** Counting every stuck turn
  inside a rescue as a new rescue still passed all 211 tests: the only
  "climb" row used `DidNotCommunicate`, which never counts. Added "لم أفهم
  again on the same word" (rule 3); breaking it again failed that row.
- **A failed restore, caught.** Undoing that break-it check used a text
  replace that matched in more than one place, so the restore did nothing
  and the next "211 passed" ran on broken code. Found from the error in
  the output; the line was put back and confirmed with a search before
  re-running. Lesson: after a break-it check, confirm the code is really
  back before trusting the next green run.

- **A row moved to where it belongs.** "A failed rescue at step-down 2
  stays 2" (slice 1b) now also counts a failure at max, so it left the
  step-down test and became the `(0, 1)` row of the new "failure at max"
  test.
- **A safer break-it routine.** After the failed restore in slice 2, the
  good file was saved to the scratchpad before breaking anything, restored
  by copying it back, and checked byte for byte (`cmp`: identical) before
  the next run. Three breaks (no cap; `last_resort` ignoring "before"; a
  success not resetting the count) each failed the intended rows.
- **Rows that passed for the wrong reason before the code.** With a stub
  `last_resort` that always returns `None`, the three `None` rows passed;
  with no counting yet, the `(2, 2)` cap row passed. Break-it checks 1 and
  2 then made exactly those rows fail.

- **Commits authored under the wrong name.** After container restarts,
  git's identity silently reset to the assistant's, and 75 commits were
  recorded with the wrong author. Found by the owner on GitHub. The 8
  commits not yet inside a merged pull request were rewritten
  (`git filter-branch`, owner as author and committer, co-author lines
  removed; content byte-identical, checked with `git diff`) and force-pushed;
  the 3 hashes in the table above were updated. The 67 older commits inside
  merged PRs #4–#9 were left as they are, to avoid rewriting `main` back to
  October. Lesson: check `git config user.email` before every commit, not
  once per session.

### Product decisions that changed the code
- **Silence is not confusion.** `is_hesitation` was renamed `said_nothing`
  and the spec's "empty transcript → rung 2" changed: the learner may be
  thinking, or the transcriber may have missed them. The same for fillers
  ("uhh" is often followed by speech). Decision 14, items 10–11.
- **Multi-word terms.** A learner may ask about "البيت الجديد", not one
  word. An AI suggestion (stop at a list of known fillers) was tested on
  harder inputs and failed on 4 of 7; chosen instead: capture everything,
  then resolve against the seed's target words. Decision 14, items 8–9.

### Speechmatics voice spike (2026-12-18)
- **Test dependencies at the individual boundary.** The original draft passed the entire SDK to `transcribe`; the owner questioned that dependency. The refactor injects just the microphone and client, with callbacks registered before opening the connection. The two approved spike tests verify ordered audio chunks, cancellation cleanup, and no connection on failed microphone startup. Both passed via direct Python execution; pytest and the Speechmatics SDK were unavailable in the test environment. Lesson: fake dependencies prove our control flow, not real transcription or hardware compatibility. The existing engine suite is unchanged and was not rerun.

### Speechmatics VAD turn join (2026-12-24)
- **One turn is several final segments.** Segmentation docs: join a speaker's `AddSegment` texts between `StartOfTurn` and `EndOfTurn`. The spike now keeps those finals, ignores partials, and prints `turn: ...` on `EndOfTurn`. VAD is set explicitly; `min_turn_silence` stays unset (experimental). Four new tests: join with a space, empty join, partials not included, next turn starts empty. `pytest` collected 231 runs. Lesson: a printed `final:` line is not yet a learner utterance; the turn is the joined finals.

### Speechmatics raw turn messages (2026-12-25)
- **Join removed so the live messages can be inspected.** The owner asked whether Speechmatics or the SDK already joins a turn. `join_turn` and the four join tests were removed. `EndOfTurn` now prints the raw message and `client.transcript` (the SDK's join of the whole session). One new test checks that raw print. Lesson: do not add a join until a live `EndOfTurn` is shown to lack the turn text.
- **Live run: `EndOfTurn` has no transcript.** Owner's 2026-12-25 mic run: every `EndOfTurn` was only `{'message': 'EndOfTurn', 'metadata': {'end_time': ...}}`. Each turn in that run arrived as one `AddSegment`. `client.transcript` grew across the whole session. The raw dumps were then removed as clutter. Lesson: the service does not send a joined turn on `EndOfTurn`; a later join is still a client job if a turn ever yields several finals.

### Speechmatics turn join, diarization off (2026-12-28)
- **Join one turn, treat every final as the learner.** The spike now keeps finals in a buffer, ignores partials, and prints `turn: ...` on `EndOfTurn`. Diarization is `none`: the spike hears only the mic, and S1/S2 had split one voice. Seven new tests. Lesson: a speaker label is not a turn boundary; `EndOfTurn` is.
- **Join tests cut to the three facts that matter.** The owner dropped the join-helper, print-format, padding, and missing-field tests. Remaining: two finals join into `turn:`, partials never enter `turn:`, the next turn does not keep the previous text. Lesson: a test should prove a behavior the join can get wrong, not restate `" ".join`.

### CI blocker: LadderRules import (2026-12-29)
- **pytest passed while pyright failed.** `LadderRules` moved to `ladder.py`. `test_config.py` still imported it from `talk_engine.config`. Python allowed that at runtime, so 230 tests passed. Pyright reported `reportPrivateImportUsage`. Found by running `uv run pyright` before writing CI. The test now imports `LadderRules` from `talk_engine.ladder`. No test cases changed; 230 still collected. `uv run pyright` now reports `0 errors`. Lesson: a passing pytest run does not mean the type checker agrees; CI must run both.

### Bookshop seed (2026-12-30)
- **First scene card, checked on load.** Added `engine/seeds/bookshop.seed.json`, `seed.py`, and 14 test runs (244 total). A broken card is refused the same way as a broken config. Lesson: a seed is data the engine can trust only after the checker accepts it.
- **Code review found gaps the tests missed.** `"required": "yes"` and blank ids were accepted, and the shared 10-minute length was repeated on each card. Found during the line-by-line review. Fixed with per-field `strict=True`, one shared `NonBlank` type, and `scene_minutes` in the config. The seed's minutes test was removed; tests for the fixes wait for G6. Lesson: passing tests only cover the cases someone thought to write.
- **The seed no longer pretends the goal is known up front.** The product spec forms the goal after the talk starts, and new words depend on the learner. The card now holds a word pool. Tests for a 2–3 word limit, required steps, and goal leaks were removed with those fields. New G6 cases wait for the owner. Lesson: a check belongs at the moment the fact exists.
- **G6 tests now name the broken promise.** Added cases for missing fields, a short pool, a word with no English, Arabic duplicates after cleaning, and duplicate English forms. The missing-file and incomplete-card tests now require the real reason, not only "invalid seed". Lesson: a test should say what went wrong, not only that something failed.
- **Audit gaps closed before commit.** Added seed `version`, a pool cap of 12, a non-Arabic word test, a blank English test, and `pick_new_words`. Known words are skipped after cleaning; at most 3 new words are returned in pool order. Lesson: a word pool is unused until something picks from it.
- **Every read failure said "not found" (2027-01-01).** Loading an existing folder reported `seed file not found`, and `version: "banana"` was accepted. Found during code review. Only a missing file now says "not found"; other read failures, including non-UTF-8 bytes, give the real reason. The version must look like `0.1.0`, and the pool-cap test checks for the size reason. Lesson: catch the narrowest error that matches the message you print.
- **Picker tests missed uncleaned known words (2027-01-01).** Every known word in the tests was already cleaned, so a picker that skipped cleaning them still passed. Found during the test walkthrough by swapping in that broken picker. The tests now include a known word with vowel marks and build their own pool, so editing the shipped card cannot break them. Lesson: give a cleaning step input that actually needs cleaning.

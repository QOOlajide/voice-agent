# 17. The rescue ladder: a frozen state, a pure transition, help that eases off gradually

Date: 2026-11-22
Status: Accepted (states, counts and rules); events and transitions to be outlined next

## Context

The engine spec defines a five-rung rescue ladder plus an English fallback,
"Stop the moment the learner succeeds", one concept check after a successful
rescue, and step-down: "One integer 0–2. Unresolved item (fallback used) → +1
(max 2). Each success → −1 (min 0)." The spec does not say why step-down
exists, why 0–2, or what happens when a learner keeps failing at the easiest
level.

Research (part 4):
- **Contingent tutoring** (Wood et al. 1978; Wood & Wood 1999): raise help
  after a failure, lower it after a success. The ladder is the first half,
  step-down the second. A replication reportedly found no benefit (described
  in a blog post by Carl Hendrick; not verified).
- **Intelligent tutoring systems** (CTAT/Cognitive Tutors, OATutor,
  ASSISTments): hints run general → specific and end in a bottom-out hint
  that gives the answer (our fallback); hint sequences are stored as ordered
  data in content files, not code; Cognitive Tutors give a hint unasked on
  "a student's 3rd error in a subgoal" (AUTOHELP). Risk: hint gaming,
  rushing through hints to reach the answer.
- **Dynamic difficulty adjustment** (games): change difficulty "with
  moderation" to avoid the "rubber band" effect.
- **Wheel-spinning** (Beck & Gong 2013): learners who keep practising without
  progress need a different intervention, not more of the same.
- **One owner of the state** (IntelliCode, arXiv 2512.18669): a single writer
  validates state changes; matches the hybrid in decision 16.

## Decision

1. **States** (`IntEnum`, so each has a name and a number in order):
   not rescuing, rungs 1–5 (cue, repeat, explain, English word, starter),
   fallback, concept check. The concept check is a state because the same
   event means something different there: a right answer ends the rescue, a
   wrong one resumes the ladder (spec).
2. **Names and numbers.** Numbers keep the sequence; names leave room to test
   a different sequence for some learners later.
3. **Step-down runs alongside the ladder**, not as a ladder state: it lasts
   across rescues.
4. **The ladder remembers counts, not events:** rescues in the last 5 turns,
   successes in a row, failed rescues in a row at step-down 2, and the term
   being rescued.
5. **Step-down goes up (+1)** when a rescue fails (fallback used) **and** when
   there are 3 rescues within the last 5 turns, even if each succeeded: a
   learner struggling with many terms is failing repeatedly.
6. **Step-down goes down (−1) after 2 successes in a row**, not after every
   success, to avoid the rubber-band effect (one lucky answer snapping
   Khālid back to normal). Trade-off: help stays slightly longer than the
   original contingent rule.
7. **Last resort, in order:** at step-down 2, the **first** failed rescue
   shrinks the goal to its required steps (decision 16); one more failed
   rescue after that ends the scene gently. The time limit stays the
   backstop. Changed from "3 failed rescues in a row at step-down 2": the
   owner worked out that this meant 5 failed rescues in all (two to reach
   step-down 2, then three more), each up to 6 rungs long, far too slow
   for a learner already at yes/no questions. The "3" was borrowed loosely
   from Beck & Gong's mastery threshold (three correct in a row), which is
   about learning a skill, not about failures. Counts live in
   `failures_at_max` (1 → shrink, 2 → end); the thresholds go in the
   config.
   Rejected: stepping out of the scene to practise the word (it would feel
   like more teaching).
8. **"Not trying" vs struggling** cannot be told apart from words alone; the
   default is to treat it as struggling. Tone and vocal cues (idea 2c) may
   help later.
9. **A pure transition function**, `transition(state, event) → new state`,
   instead of objects that change themselves (the classic State pattern):
   no setup to test, the answer depends only on its inputs, and every turn
   leaves the old state intact for the event log and replay.
10. **The state is a frozen pydantic model**, not a frozen dataclass. Both
    freeze; pydantic checks values on creation with one line per rule
    (`Field(ge=0, le=2)` for step-down; a dataclass needs a hand-written
    `__post_init__`), gives JSON for the event log (`model_dump_json()`), and
    matches the rest of the engine. No new dependency: pydantic is already
    used (decision 12).
11. **No state-machine library** (python-statemachine, pytransitions): a new
    dependency for about 8 states, where one small function is clearer.

12. **A "success" is any turn that communicates**, normal answers included,
    not only a rescue that succeeded: step-down is about the difficulty of
    the whole conversation, and coping with normal turns is the best sign
    the learner is ready for more.
13. **Engine ② gets stricter with step-down.** The spec's level check allows
    95% known words, but step-down 2 promises "known words only". The level
    check will use the current step-down level to tighten (for example,
    100% known at level 2); exact thresholds to tune, in the config.

14. **The state is strict, and its term is never empty.** `strict=True`:
    values of the wrong type (`True` or `"1"` for step-down, `"3"` for the
    step) are refused instead of converted, because only our code builds
    states and a wrong type is a bug. Loading from JSON (replay) still works.
    `term` has `min_length=1`: a real word or `None`, never `""`.
    The state's guards raise `ValueError`. pydantic converts only
    `ValueError` (and `AssertionError`) into a `ValidationError`; other
    exceptions escape unconverted. `assert` is not used for guards because
    `python -O` / `PYTHONOPTIMIZE=1` deletes it. New states are built with
    `model_validate`, because `model_copy(update=…)` skips validation.
15. **Named `LadderStep`, not `Step`**, because "step" already means a goal
    step (decision 16).

16. **What "communicates" means** (the judge's field, undefined in the spec;
    it decides the ladder's "answered" vs "still stuck"). From the
    learner's side: **the learner got their meaning across: what they said
    makes clear what they wanted to say, in reply to what Khālid asked or
    said.** It does not require correct grammar, the target word or good
    pronunciation (slips, "on target" and recasts cover those). An answer
    that communicates but skips the target word counts as answered (spec:
    "gets no rescue; the target returns later"). The judge can only judge
    it from the words said. First labelled examples, Khālid having asked
    "أيّ طبعة تريد؟":

    | Learner says | Communicates? |
    |---|---|
    | الطبعة الثانية | yes |
    | الثاني (a slip, no target word) | yes |
    | أريد… هذا (pointing at a book) | yes |
    | أريد كتاب (does not answer which edition) | no |
    | طبعة… لا أعرف… كتاب (no clear meaning) | no |

    These start the hand-labelled set the judge must agree with (spec:
    agreement ≥ 85%).

17. **The ladder's events** (inputs to `transition`, one per learner turn),
    each a small frozen, strict pydantic model; `LadderEvent` is their union:
    - `LearnerStuck(entry_rung, term)`: the matcher found a stuck phrase
      (also "لم أفهم" again mid-ladder). Translated once from the matcher's
      `StuckMatch`, so the ladder does not depend on who noticed (later the
      judge or silence timing can raise it too).
    - `LearnerAnswered(english_parts)`, with `used_english` derived from it:
      the learner got their
      meaning across (item 16).
    - `DidNotCommunicate` (named `LearnerStillStuck` until item 27): the
      judge's "no", an answer that did not get the meaning across, during a
      rescue or not; only the judge can say this, so it is unused until then.
    - `SaidNothing`: `said_nothing()` is True; changes no state for now
      (decision 14).
    The same events apply in every state; the state decides what they mean.
    **`DidNotCommunicate` and `SaidNothing` have no fields (owner's choice).**
    The state already holds the rung and the term, and the event's type is
    the whole message. Who noticed (the judge, silence timing, fillers, tone)
    is not stored: the ladder reacts the same either way (YAGNI). A field such
    as `reason` is added only when `transition` must react differently to
    different kinds of "still stuck" (for example, repeating a rung more
    slowly after a long silence). It gets a default (`None`) so older events
    in the log still load. The words themselves are read by the matcher and
    the judge, never by the ladder.
    They live in `ladder.py`, next to their only user (Fowler: a domain
    event captures "things that can trigger a change to the state").
18. **English answers are a field, not a new event.** All English ("the
    second one") or a mix ("أريد the second edition") is still
    `LearnerAnswered`, with the English parts in `english_parts`
    (`used_english` is a property derived from it: one stored fact, so the two
    can never disagree; `@computed_field` was rejected because it writes
    `used_english` into the JSON, which `extra="forbid"` then refuses on
    load, breaking replay). The
    turn moves on normally: Khālid models the Arabic once (for a mix, gives
    the Arabic for the English part, recast-style, noted for review). It
    counts as neither a success nor a failure for step-down. Rejected: a
    separate event with a substate that waits for the Arabic, because the
    spec says phrase tracking is "Passive only. Help is never gated on
    saying a phrase". Research: learners switch languages for missing
    words, emotion and identity (Park et al. 2025, arXiv 2512.23136).
    To verify at the voice step: how `used_english` is detected (in Arabic
    mode Deepgram wrote English in Arabic letters; whether `multi` reports a
    language per word is unverified).

19. **The English detector waits for the transcriber (owner's choice A).**
    Nothing turns the learner's words into `english_parts` yet. That
    detector is built only after the voice spike picks a transcriber,
    because each needs a different one: Speechmatics' `ar_en` may write
    English in Latin letters, Soniox reports a language per token, and
    Deepgram's Arabic mode wrote English in Arabic letters. Rejected for
    now: a "Latin letters = English" detector (option B), which fails on
    English written in Arabic letters and would likely be thrown away
    (YAGNI). Until then, the event tests check only the rule
    `english_parts` → `used_english` and the JSON round trip; the tests
    with real Arabic input are written down for the detector in
    `docs/ideas.md` 6.

20. **The rung order lives in `engine.config.json` (owner's choice B).**
    Engine spec, line 102: "`config/engine.config.json` — stuck phrases,
    hesitation patterns, ladder rules. Versioned; every session records the
    version." OATutor and CTAT also store hint sequences as data. Because
    the config is versioned, a replayed session shows which order it used.
    `transition` reads the order instead of adding 1 to the step. Trade-off:
    a config field and its load-time checks now, where code (option A) would
    have been enough until a different order is actually tested.
    **Strict for now: only the spec's order is accepted** (owner's choice,
    changed from "all five once each, in any order"). The config names the
    rungs (`"cue"` … `"starter"`); the loader refuses any other list. The
    fallback is not in it: it always comes last, because it gives the
    answer away. Why strict: no other order has been tested, and research
    on choosing hints adaptively is not settled (a Thompson Sampling bandit
    was "only slightly more capable of selecting helpful support than
    randomly selecting", Prihar et al.). What it still buys: `transition`
    reads the order as data, so later something (Pipecat Flows, or a
    component that learns what a learner responds to) can supply another
    order without rewriting `transition` (`docs/ideas.md` 7). Trade-off: a
    different order needs a code change to the check.

21. **How `transition` is coded (first slice).**
    - Signature: `transition(state, event, rung_order) → LadderState`. It
      always returns a state, never True/False: "is the learner stuck?" is
      held by `state.step`. The rung order is passed in, not read from the
      file, so the function stays pure (Redux, "Rules of Reducers": "They
      should only calculate the new state value based on the `state` and
      `action` arguments").
    - **One `match` case per event** (PEP 636), with `if state.step …`
      inside each: the same event means different things in different
      states (item 17). Strict pyright reports a missing case
      (`reportMatchNotExhaustive` is "error" in strict mode).
    - **`SaidNothing` returns the state unchanged** (rule 8): silence or
      fillers alone are not confusion (decision 14). Returning the same
      state means no rung change, no counter change and no term change.
    - **New states are built by `_with`:**
      `LadderState.model_validate(state.model_dump() | changes)`, because
      `model_copy`'s updates are "not validated" (pydantic source). PEP 584:
      on `|`, "the last-seen value (i.e. that from the right-hand operand)
      wins". Weakness: pyright cannot check the field names in `changes`;
      `extra="forbid"` catches typos when the code runs.
    - **Open combinations raise `NotImplementedError`** (rules 6, 7, 9, and
      events in impossible states) instead of guessing, until the owner
      decides them.
    - Rules 1–5 are coded but checked only by a walk-through; tests come
      next. Rule 8 is tested with real events, not mocks (Mockito, "How to
      write good tests": "Don't mock value objects").

22. **A failed concept check goes back once, then lets go (rule 6, owner's
    choice).** Spec: "Wrong answer → resume the ladder", without saying
    where.
    - First failed check: back to the rung the learner answered on (option
      A), not the next one: the owner does not want learners pushed toward
      the fallback faster. The state remembers that rung (a new field,
      e.g. `rescue_rung`, set only during the concept check).
    - Second failed check in the same rescue: the rescue ends without
      giving the answer; the word "returns later" (spec) and the
      conversation carries on. Rejected: the fallback (Khālid gives the
      answer, a "bottom-out hint") and climbing on.
    - Rejected: dropping back to the cue (rung 1) after a failed check
      (an outside AI's suggestion), because it gives less help after a
      failure.
    - A rescue dropped this way counts as a failed rescue for step-down
      (+1), like the fallback (owner's choice): the word was not resolved,
      so the conversation eases. Extends the spec's "Unresolved item
      (fallback used) → +1". Trade-off: step-down rises without the
      learner hearing the answer.
23. **When "explain" fails, the rescue restarts once, with a completion
    prompt as rung 3 (owner's choice).** A completion prompt gives a
    parallel model and leaves a slot ("Ana Yusuf. Anta ___") instead of
    explaining in more words; the owner judges it better for learners who
    know few words, and keeps it for intermediate learners on the second
    pass.
    - Still stuck on `EXPLAIN` → back to the first rung, and on the way up
      rung 3 is the completion prompt: cue → repeat → completion → English
      word → starter → fallback. This replaces "next rung" for `EXPLAIN` on
      the first pass only; the restart happens once per rescue.
    - Needs: a new `LadderStep` member for the completion prompt (added at
      the end, so the numbers of existing steps, already in logged events,
      do not change), a state field for "already restarted", and the
      second-pass order in the config next to `rung_order`.
    - Changes the spec: its rung 3 is "Explain using known words"; its
      ladder has no restart.
    - Not adopted: an outside AI's claim that Speechmatics has a "Melia"
      multilingual model family (not verified); asking for the Arabic
      before a rescue closes (conflicts with the spec's "Passive only.
      Help is never gated on saying a phrase"; decision 18 stands).

24. **After the fallback, the learner's next turn ends the rescue (rule 7,
    owner's choice).** Spec: "| fallback | brief full explanation in
    English | then step down |". Any answer, stuck or still stuck, goes
    back to not rescuing with the term cleared, and counts as a failed
    rescue (step-down +1); the conversation continues. No concept check:
    the spec gives one only "after a successful rescue". `SaidNothing`
    still changes nothing (rule 8). Trade-off: whether the English
    explanation landed is not checked; the word "returns later".
    This holds even for a new target word right after the fallback (owner's
    choice B over item 26): "ما معنى قلم؟" ends the rescue and "قلم" returns
    later, so the learner gets a breather after a failed rescue.

25. **Two edge cases (owner's choices).**
    - A stuck phrase during the concept check (e.g. "لم أفهم") counts as a
      failed check: rule 6 applies (back once, then let go). Trade-off: a
      stuck phrase about another word is treated as about this one.
    - (Replaced by item 27.) `LearnerStillStuck` with no rescue running was
      first to raise an error, as a bug upstream.

26. **A new word mid-ladder: rescue it only if it matters (owner's choice).**
    The owner's concern: perfectionist learners try to understand every
    word, but the scene has a goal, and rescuing everything abuses the
    ladder (research: hint gaming).
    - The new word is one of the scene's target words: a fresh rescue at
      the stuck phrase's entry rung; the old word "returns later" (spec).
      In `transition`, a `LearnerStuck` whose term differs from the
      state's term starts a fresh rescue.
    - Any other word: no ladder. Khālid says "لا بأس" (optionally a
      one-line gloss) and carries on. The caller decides this (it knows the
      target words, through `resolve_term`) and sends no `LearnerStuck`.
      This adopts idea 2b (`docs/ideas.md`).
    - The overall brake stays item 5 (3 rescues in 5 turns → step-down +1);
      a hard limit per scene waits for real sessions.
    - Trade-off: a learner may leave without understanding a minor word,
      on purpose: the goal comes first.

27. **The judge's "no" outside a rescue changes nothing; the event is
    renamed `DidNotCommunicate` (owner's choice, replacing item 25's
    error).** The owner pointed out that a normal turn can fail without the
    learner being stuck: "أريد كتاب" to "which edition?" shows the question
    was understood but the answer did not land. That is a speaking problem,
    not an understanding one, and the ladder exists for understanding.
    - During a rescue: the help did not land, climb one rung (rule 2).
    - Outside a rescue: the ladder does not move; Khālid rephrases or
      narrows the question (step-down's job, e.g. "الأولى أم الثانية؟"), in
      the spirit of not over-teaching.
    - For the counters (later): it is **not a success**, so it resets
      `successes_in_a_row`, keeping step-down from easing too early.
    - Renamed from `LearnerStillStuck`, because "still stuck" read as
      "only during a rescue" and hid the second case.
    - Trade-off: the ladder does not record a missed normal turn as a
      state change; only the counters will see it.

28. **How the restart's completion prompt is stored: option B, no new step
    (owner's choice; changes item 23's "Needs").** The learner's help is
    exactly as item 23 says; only the code's way of recording it changed.
    - **What "completion prompt" means:** a kind of help Khālid gives, not
      an outcome. Short for *sentence completion*: Khālid says a model
      sentence and leaves a gap for the learner to fill, e.g. holding two
      books: "هذه الطبعة الأولى… وهذه الطبعة ___؟" → "الثانية!". The judge,
      separately, decides whether the learner's reply communicated.
    - **How it is stored:** there is **no** `COMPLETION` step. On the
      restart, rung 3 is still `step=EXPLAIN`, and a new state field
      `restarted` tells them apart:
      - `step=EXPLAIN, restarted=False` → Khālid **explains** the word
        using known words (the spec's rung 3).
      - `step=EXPLAIN, restarted=True` → Khālid gives a **completion
        prompt** (the second pass, item 23).
      Anyone reading a state, a log or a replay must read both fields to
      know what rung 3 did.
    - Rejected: option A, a new `LadderStep` member with a second rung
      order in the config. Clearer to read, but every rule would have to
      handle the new step (a missed case does the wrong thing), and the
      strict rung-order check would need a second order.
    - What would change it: giving beginners the completion prompt on
      their first pass; then a real step (option A) is worth it.

29. **How the restart is coded (items 23 and 28).**
    - **One helper, `_climb(state, rung_order)`**, replaces the two "next
      rung" calls in rule 2 (`DidNotCommunicate` on a rung) and rule 3
      (stuck again on the same word, or no word). If the learner is on
      `EXPLAIN` and `restarted` is False, it goes back to the first rung
      and sets `restarted=True`; otherwise it climbs one rung as before.
      Trade-off: one more function to read, but the restart rule lives in
      one place, so the two climbing rules cannot disagree (DRY).
    - **"The first rung" is `rung_order[0]`**, read from the config, not a
      fixed `CUE`, so it follows the config's order like every other climb
      (item 20). Trade-off: none today (the order is strict).
    - **What `restarted` means (state field):** True on the second pass,
      where rung 3 (`step=EXPLAIN`) is a completion prompt; False on the
      first pass, where rung 3 is an explanation (item 28). The state's
      check refuses `restarted=True` with no rescue running.
    - **When it is cleared:** whenever a rescue ends (`_end_rescue`, used by
      rules 5, 6 and 7) and when a new word starts a fresh rescue. Each
      word gets its own one restart. It is **not** cleared by rule 6's
      go-back, so a rescue never restarts twice.
    - **Defaults that follow from the plan (owner may change):**
      - A rescue that starts on the cue ("لم أفهم") also restarts when
        its first explanation fails: cue → repeat → explain → cue → repeat
        → completion prompt, six rungs before the English word.
      - If rule 6 goes back to `EXPLAIN` before any restart, and that
        explanation fails, it restarts too.
    - **A changed test:** "the same word again" on `EXPLAIN` used to expect
      `ENGLISH_WORD`; on explain's first pass that climb is now the
      restart, so it expects `CUE` with `restarted=True`.

30. **What counts for "successes in a row" (owner's choices).**
    The row decides when step-down eases again (item 6: −1 after 2
    successes in a row, to avoid the rubber-band effect).
    - A rescue counts **once**, when the concept check is passed, not also
      for the answer on the rung; otherwise one rescue alone would ease
      step-down.
    - A normal answer that communicates counts (rule 9, item 12). An
      answer that used English counts as neither (item 18).
    - The row is broken (back to 0) by a missed answer (item 27), a failed
      rescue, and a stuck phrase: someone who just said "لم أفهم" is not
      coping yet.
    - Thresholds go in the config now ("ladder" section, next to
      `rung_order`), so tuning needs no code change.
    - Step-down is also a signal that the level may be wrong: logged as
      `docs/ideas.md` 8. Shrinking the goal before simplifying the
      language: `docs/ideas.md` 9.

31. **The success row counts only while step-down is above 0 (owner's
    choice B).** `successes_to_ease` (the number) always exists in the
    config; the counting (`successes_in_a_row`) only matters while there
    is extra help to take away. At step-down 0 the row stays 0, so it means
    one thing: progress toward easing. The state's check refuses a row
    above 0 at step-down 0. Same behaviour for the learner as counting
    always (a failed rescue resets the row anyway), but clearer to read and
    in logs. Trade-off: one extra condition where successes are counted.

32. **How the counters (slice 1b) are coded.** What was built, what was
    chosen instead of alternatives, and what is not covered yet.
    - **Order of work: design, then tests, then code.** The helpers were
      first shown as pseudocode and discussed; then the tests were written
      and run against the old code (19 failed); then the code was written
      (199 passed). The owner was confused by the gap between "we went over
      these" and "the code does not exist yet": the discussion was of
      pseudocode only, and this should have been said more clearly.
    - **Three small helpers, each returning a dict of field changes:**
      `_success(state, rules)`, `_break_row()`, `_failed_rescue(state)`.
      Chosen over helpers that build a whole new state, because some turns
      need two changes at once (a passed check ends the rescue *and* counts
      a success); dicts merge into one `_with(...)` call. Trade-off: the
      keys are plain strings, so pyright cannot check field names; a typo is
      caught when the code runs (`extra="forbid"`) and by the tests. A
      `TypedDict` would catch it earlier; not done, to keep it small.
    - **`_end_rescue(state, **counters)`** now takes extra changes, so every
      ending sets its counters in the same step: a passed check
      (`_success`), the fallback and the 2nd failed check (`_failed_rescue`).
    - **Where each helper is called:** rule 9 (a normal answer) and rule 5
      (a passed check) call `_success`, unless the answer used English
      (`used_english`: no change, item 18); rule 1 (a stuck phrase starts a
      rescue) and `DidNotCommunicate` (climbing, or outside a rescue) call
      `_break_row`; rule 7 and the 2nd failed check call `_failed_rescue`.
      Rule 4 (an answer on a rung) changes no counter (item 30).
    - **Two guards on step-down (defence in depth):** `min(..., 2)` in
      `_failed_rescue` makes the right thing happen (stay at 2); the field's
      `le=2` / `ge=0` refuse any bug that gets past it.
    - **A new state check** refuses `successes_in_a_row > 0` at step-down 0
      (item 31), so the row only ever means "progress toward easing".
    - **Item 27 changed slightly:** a missed answer outside a rescue no
      longer leaves the state untouched; it breaks the row. The ladder
      still does not move.
    - **Not covered yet:** an English answer *in the concept check* (rule
      5's `used_english` branch) has no test; a mixed answer ("أريد the
      second edition") is not a separate test row (the code treats any
      English part the same). Offered to the owner, not added.
    - **Open:** the name `successes_in_a_row` (and the word "row") confused
      the owner; it only means something after a struggle. A clearer name
      (e.g. `recovery_streak`) is to be discussed.

33. **The busy-learner rule (counters slice 2; item 5), owner's choices.**
    - `recent_rescues` is a sliding window over the last `rescue_window`
      learner turns (5): one entry per turn, True if that turn **started**
      a rescue (rule 1, or a new word mid-ladder), not every turn spent
      inside one. When turn 6 comes in, turn 1 drops out.
    - When the window holds `rescues_to_tighten` (3) or more, step-down
      rises by 1 (never above 2), the success row resets, and the window
      is emptied, so 3 *new* rescues are needed to raise it again.
    - Silence (`SaidNothing`) is not a turn for the window (rule 8: it
      changes nothing).
    - Both numbers live in the config's `ladder` section; the loader
      refuses values below 1 and `rescues_to_tighten > rescue_window`.
    - **Coded as a new function, `take_turn(state, event, rules)`**: the
      move (`transition`) and then the window (`_remember_turn`). The turn
      loop calls `take_turn`. Chosen over putting the window inside
      `transition`, because the window changes the state on every turn and
      would have changed the expected state of ~50 older tests that are not
      about it. Trade-off: two public functions; the loop must call
      `take_turn`, which its docstring says.
    - "Started a rescue" is read by comparing the state before and after
      the move: a stuck phrase, now on a rung, and either calm before
      (rule 1) or a different word (item 26). "لم أفهم" again on the same
      word (rule 3) is a climb, not a start.

34. **How the engine learns "shrink the goal" / "end the scene" (counters
    slice 3; item 7): option A plus a helper (owner's choice).**
    - `failures_at_max` counts failed rescues **in a row while step-down
      is already 2**. A failed rescue at step-down 0 or 1 only raises
      step-down. Any success resets it to 0. The state refuses a count
      above 0 unless step-down is 2.
    - Thresholds in the config (item 7: "the thresholds go in the
      config"): `failures_to_shrink_goal: 1`, `failures_to_end_scene: 2`;
      the loader refuses values below 1 and shrink ≥ end. The count never
      goes past `failures_to_end_scene`.
    - The rest of the engine reads the state. A pure helper,
      `last_resort(before, after, rules)`, says what **just** happened this
      turn: `"shrink_goal"`, `"end_scene"` or `None`, by comparing the
      count before and after, so the goal is not shrunk again every turn.
    - **Why A over B** (B: `take_turn` returns the state plus a signal):
      reliability on replay. Everything is in the saved states, so after a
      restart, re-reading the last two states gives the same answer; B's
      signal would live only in the log. Also no change to `take_turn` or
      the ~60 tests that call it.
    - **Risk accepted:** the turn loop must remember to call `last_resort`
      after `take_turn`; if it forgets, the goal never shrinks and the scene
      never ends early (the time limit is still the backstop). B would make
      forgetting impossible. Mitigation: the turn loop's own test, when it
      is built, must cover a scene that reaches the last resort.
    - **Safety checks added during implementation (owner-approved,
      2026-12-17):** the state check (`failures_at_max` above 0 only at
      step-down 2), the config check (`failures_to_shrink_goal` below
      `failures_to_end_scene`), and the cap (the count never passes
      `failures_to_end_scene`). "A success resets the count" implements
      item 4's "in a row". The numbers come from item 7.

Open (outline next): the transitions; the "لم أفهم" four times in a row gap
(hint gaming).
Also open: the ladder keeps **one** term at a time (spec: "rung 3 on word X
only"; anything else unresolved "returns later"). If a learner is stuck on
two separate words at once, should the state hold a list of terms instead?

## Consequences

- Fundamentals touched (rule 10):
  - **State design pattern / state machines** → clear states and events →
    one more concept to learn → a much larger ladder would justify a library.
  - **Immutability** → every turn's state is kept for logging and replay → a
    new object per turn (negligible) → none expected.
  - **KISS / YAGNI** → one function, no library → we write the transition
    logic ourselves → many more states or features like diagrams.
  - **Separation of concerns / config over code** (item 20) → the rung
    order can change without a code change, and each session's config
    version records it → a config field and load-time checks to write and
    test → if the order never changes after real use, it was extra work.
  - **Testing** → table-driven tests (state, event → expected state) →
    the table must cover every state → none expected.
  - **Validation** → impossible values refused at creation → pydantic's small
    overhead per object (measured earlier at about 0.24 µs more than a
    dataclass) → none expected.
- All thresholds (3 in 5 turns, 2 in a row, 3 failures) are starting guesses
  to tune, and belong in the config.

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
  `LadderState` (decision 17). **Drafted, not committed:** the four events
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

## Patch: the drafted events (apply with `git apply`)

```diff
diff --git a/engine/src/talk_engine/ladder.py b/engine/src/talk_engine/ladder.py
index 15ccbe9..5cee3dd 100644
--- a/engine/src/talk_engine/ladder.py
+++ b/engine/src/talk_engine/ladder.py
@@ -44,3 +44,51 @@ class LadderState(BaseModel):
         if self.step is LadderStep.NOT_RESCUING and self.term is not None:
             raise ValueError("a term is only kept during a rescue")
         return self
+
+
+# --- Events: what happened on one learner turn (decision 17, items 17-18) ---
+
+
+class LearnerStuck(BaseModel):
+    """The learner is stuck: the matcher found a stuck phrase."""
+
+    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
+
+    entry_rung: LadderStep  # where the rescue starts (from the stuck phrase)
+    term: str | None = Field(default=None, min_length=1)
+
+    @model_validator(mode="after")
+    def _entry_rung_is_a_rung(self) -> Self:
+        if not LadderStep.CUE <= self.entry_rung <= LadderStep.STARTER:
+            raise ValueError("a rescue must start on rung 1-5")
+        return self
+
+
+class LearnerAnswered(BaseModel):
+    """The learner got their meaning across (decision 17, items 16 and 18)."""
+
+    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
+
+    used_english: bool = False
+    english_parts: tuple[str, ...] = ()
+
+    @model_validator(mode="after")
+    def _english_parts_match_the_flag(self) -> Self:
+        if self.used_english != bool(self.english_parts):
+            raise ValueError("english_parts must be given exactly when used_english")
+        return self
+
+
+class LearnerStillStuck(BaseModel):
+    """An answer during a rescue that did not communicate (needs the judge)."""
+
+    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
+
+
+class SaidNothing(BaseModel):
+    """The text says nothing once cleaned (decision 14)."""
+
+    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
+
+
+LadderEvent = LearnerStuck | LearnerAnswered | LearnerStillStuck | SaidNothing
diff --git a/engine/tests/test_ladder.py b/engine/tests/test_ladder.py
index be7f865..3f47802 100644
--- a/engine/tests/test_ladder.py
+++ b/engine/tests/test_ladder.py
@@ -1,9 +1,16 @@
 """Tests for the ladder state (decision 17)."""
 
 import pytest
-from pydantic import ValidationError
-
-from talk_engine.ladder import LadderState, LadderStep
+from pydantic import BaseModel, ValidationError
+
+from talk_engine.ladder import (
+    LadderState,
+    LadderStep,
+    LearnerAnswered,
+    LearnerStillStuck,
+    LearnerStuck,
+    SaidNothing,
+)
 
 
 def test_a_new_state_starts_calm() -> None:
@@ -91,3 +98,54 @@ def test_a_saved_state_loads_back_from_json() -> None:  # replay from the event
         failures_at_max=0,
     )
     assert LadderState.model_validate_json(state.model_dump_json()) == state
+
+
+# --- events ------------------------------------------------------------------
+
+
+def test_a_stuck_event_carries_its_rung_and_term() -> None:
+    event = LearnerStuck(entry_rung=LadderStep.EXPLAIN, term="طبعة")
+    assert (event.entry_rung, event.term) == (LadderStep.EXPLAIN, "طبعة")
+
+
+@pytest.mark.parametrize(
+    "step",
+    [LadderStep.NOT_RESCUING, LadderStep.FALLBACK, LadderStep.CONCEPT_CHECK],
+)
+def test_a_rescue_cannot_start_outside_rungs_1_to_5(step: LadderStep) -> None:
+    with pytest.raises(ValidationError, match="rung 1-5"):
+        LearnerStuck(entry_rung=step)
+
+
+def test_a_stuck_event_refuses_an_empty_term() -> None:
+    with pytest.raises(ValidationError, match="term"):
+        LearnerStuck(entry_rung=LadderStep.EXPLAIN, term="")
+
+
+@pytest.mark.parametrize(
+    ("used_english", "english_parts"),
+    [(False, ()), (True, ("the second one",))],
+)
+def test_an_answer_with_consistent_english_fields_is_accepted(
+    used_english: bool, english_parts: tuple[str, ...]
+) -> None:
+    LearnerAnswered(used_english=used_english, english_parts=english_parts)
+
+
+@pytest.mark.parametrize(
+    ("used_english", "english_parts"),
+    [(True, ()), (False, ("the second one",))],
+)
+def test_an_answer_with_contradicting_english_fields_is_refused(
+    used_english: bool, english_parts: tuple[str, ...]
+) -> None:
+    with pytest.raises(ValidationError, match="english_parts"):
+        LearnerAnswered(used_english=used_english, english_parts=english_parts)
+
+
+@pytest.mark.parametrize(
+    "event", [LearnerAnswered(), LearnerStillStuck(), SaidNothing()]
+)
+def test_events_cannot_be_changed_after_creation(event: BaseModel) -> None:
+    with pytest.raises(ValidationError, match="frozen"):
+        event.used_english = True  # type: ignore[attr-defined]
```

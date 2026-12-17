"""The rescue ladder's state (decision 17; engine spec: The rescue ladder, Step-down).

This slice holds only the state. How it changes, `transition(state, event)`,
comes next.
"""

from enum import IntEnum
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class LadderStep(IntEnum):
    """Where the ladder is. Each has a name and a number; rungs 1-5 are in order."""

    NOT_RESCUING = 0
    CUE = 1  # rung 1: gesture or prop, no new words, no English
    REPEAT = 2  # rung 2: same words, slower, in chunks
    EXPLAIN = 3  # rung 3: known words, ideally with a prop
    ENGLISH_WORD = 4  # rung 4: English for the key word only (at most 3 words)
    STARTER = 5  # rung 5: response starter, "Qul: ..."
    FALLBACK = 6  # brief full explanation in English
    CONCEPT_CHECK = 7  # one question proving the meaning landed


# --- The ladder's rules from engine.config.json (decision 17, items 20, 30) --

# The spec's rung order; the only one allowed for now (decision 17, item 20).
SPEC_RUNG_ORDER = (
    LadderStep.CUE,
    LadderStep.REPEAT,
    LadderStep.EXPLAIN,
    LadderStep.ENGLISH_WORD,
    LadderStep.STARTER,
)


class LadderRules(BaseModel):
    """The ladder's rules from the config (decision 17, item 20)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    rung_order: tuple[LadderStep, ...]
    # step-down eases (−1) after this many successes in a row (item 6)
    successes_to_ease: int = Field(ge=1)
    # the busy-learner rule (items 5, 33): this many rescues started within
    # the last `rescue_window` learner turns raise step-down by 1
    rescues_to_tighten: int = Field(ge=1)
    rescue_window: int = Field(ge=1)
    # the last resort (items 7, 34): failed rescues in a row at step-down 2
    # before the goal shrinks to its required steps, and before the scene ends
    failures_to_shrink_goal: int = Field(ge=1)
    failures_to_end_scene: int = Field(ge=1)

    @field_validator("rung_order", mode="before")
    @classmethod
    def _must_be_the_spec_order(cls, names: Any) -> tuple[LadderStep, ...]:
        # The config names the rungs ("cue"); only the spec's order is accepted
        # until a different order is tested on purpose.
        expected = [step.name.lower() for step in SPEC_RUNG_ORDER]
        if names != expected:
            raise ValueError(
                f"rung_order must be the spec order {expected} for now "
                f"(decision 17, item 20), got {names!r}"
            )
        return SPEC_RUNG_ORDER

    @model_validator(mode="after")
    def _tighten_fits_in_window(self) -> Self:
        if self.rescues_to_tighten > self.rescue_window:
            raise ValueError("rescues_to_tighten cannot exceed rescue_window")
        return self

    @model_validator(mode="after")
    def _shrink_comes_before_end(self) -> Self:
        if self.failures_to_shrink_goal >= self.failures_to_end_scene:
            raise ValueError(
                "failures_to_shrink_goal must be below failures_to_end_scene"
            )
        return self


class LadderState(BaseModel):
    """Everything the ladder remembers between learner turns. Frozen: each turn
    makes a new state, so the old one stays intact for the event log."""

    # strict: our own code builds every state, so a value of the wrong type is a
    # bug to surface, not a value to convert ("1" or True for step_down).
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    step: LadderStep = LadderStep.NOT_RESCUING
    step_down: int = Field(default=0, ge=0, le=2)  # 0 normal, 2 easiest
    # the word being rescued, if the learner named one; never an empty word
    term: str | None = Field(default=None, min_length=1)
    recent_rescues: tuple[bool, ...] = ()  # recent turns: was each one a rescue?
    successes_in_a_row: int = Field(default=0, ge=0)
    failures_at_max: int = Field(default=0, ge=0)  # failed rescues in a row at 2
    # rule 6 (decision 17, item 22): during the concept check, the rung the
    # learner answered on, to go back to once (a "history state"); and whether
    # that one go-back has been used in this rescue
    rescue_rung: LadderStep | None = None
    check_retried: bool = False
    # the restart (decision 17, items 23 and 28): True on the second pass,
    # where rung 3 (still step=EXPLAIN) means a completion prompt instead of
    # an explanation. Read step AND restarted to know what rung 3 does.
    restarted: bool = False

    @model_validator(mode="after")
    def _no_term_outside_a_rescue(self) -> Self:
        if self.step is LadderStep.NOT_RESCUING and self.term is not None:
            raise ValueError("a term is only kept during a rescue")
        return self

    @model_validator(mode="after")
    def _rule_6_memory_fits_the_step(self) -> Self:
        if self.rescue_rung is not None:
            if self.step is not LadderStep.CONCEPT_CHECK:
                raise ValueError("rescue_rung is kept only during the concept check")
            if not LadderStep.CUE <= self.rescue_rung <= LadderStep.STARTER:
                raise ValueError("rescue_rung must be a rung (1-5)")
        elif self.step is LadderStep.CONCEPT_CHECK:
            raise ValueError("the concept check needs rescue_rung to go back to")
        if self.check_retried and self.step is LadderStep.NOT_RESCUING:
            raise ValueError("check_retried is kept only during a rescue")
        if self.restarted and self.step is LadderStep.NOT_RESCUING:
            raise ValueError("restarted is kept only during a rescue")
        return self

    @model_validator(mode="after")
    def _success_row_needs_help_to_ease(self) -> Self:
        # decision 17, item 31: the row is progress toward easing, so it only
        # counts while there is extra help (step-down above 0) to take away
        if self.step_down == 0 and self.successes_in_a_row > 0:
            raise ValueError(
                "successes_in_a_row only counts while step_down is above 0"
            )
        # item 34: failed rescues in a row *at step-down 2*
        if self.failures_at_max > 0 and self.step_down != 2:
            raise ValueError("failures_at_max only counts at step_down 2")
        return self


# --- Events: what happened on one learner turn (decision 17, items 17-18) ---


class LearnerStuck(BaseModel):
    """The learner is stuck: the matcher found a stuck phrase."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    entry_rung: LadderStep  # where the rescue starts (from the stuck phrase)
    term: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _entry_rung_is_a_rung(self) -> Self:
        if not LadderStep.CUE <= self.entry_rung <= LadderStep.STARTER:
            raise ValueError("a rescue must start on rung 1-5")
        return self


class LearnerAnswered(BaseModel):
    """The learner got their meaning across (decision 17, items 16 and 18)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    english_parts: tuple[str, ...] = ()  # the English bits; empty = all Arabic

    @property
    def used_english(self) -> bool:
        """Worked out from english_parts, so the two can never disagree."""
        return bool(self.english_parts)


class DidNotCommunicate(BaseModel):
    """The judge's "no": the answer did not get the meaning across. During a
    rescue the help did not land; outside one, the turn is simply not a success
    (decision 17, item 27)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class SaidNothing(BaseModel):
    """The text says nothing once cleaned (decision 14)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


LadderEvent = LearnerStuck | LearnerAnswered | DidNotCommunicate | SaidNothing


# --- Transition: one learner turn moves the ladder (decision 17, item 9) ----


def transition(
    state: LadderState, event: LadderEvent, rules: LadderRules
) -> LadderState:
    """Return the ladder's new state after one learner turn. Pure: the old
    state is never changed, and nothing outside is read or written."""
    rung_order = rules.rung_order
    match event:
        case SaidNothing():
            return state  # rule 8: silence is not confusion (decision 14)

        case LearnerStuck() | DidNotCommunicate() | LearnerAnswered() if (
            state.step is LadderStep.FALLBACK
        ):
            # rule 7: after the English explanation, any answer ends the
            # rescue and the conversation continues (decision 17, item 24)
            return _end_rescue(state, **_failed_rescue(state, rules))

        case LearnerStuck(entry_rung=rung, term=term):
            if state.step is LadderStep.NOT_RESCUING:
                # rule 1: start; being stuck breaks the success row (item 30)
                return _with(state, step=rung, term=term, **_break_row())
            if state.step in rung_order:
                if term is not None and term != state.term:
                    # a new word mid-ladder: a fresh rescue; the old word
                    # returns later. The caller sends this only for target
                    # words (decision 17, item 26)
                    return _with(
                        state,
                        step=rung,
                        term=term,
                        check_retried=False,
                        restarted=False,
                    )
                # rule 3: "lam afham again, mid-ladder → next rung" (spec)
                return _climb(state, rung_order)
            if state.step is LadderStep.CONCEPT_CHECK:
                # a stuck phrase in the check is a failed check (item 25)
                return _failed_check(state, rules)
            raise NotImplementedError(f"stuck during {state.step.name}: open")

        case DidNotCommunicate():
            if state.step in rung_order:
                # rule 2: the help did not land, so climb one rung
                return _with(_climb(state, rung_order), **_break_row())
            if state.step is LadderStep.NOT_RESCUING:
                # a normal turn that did not land ("أريد كتاب" to "which
                # edition?"): a speaking problem, not an understanding one, so
                # the ladder does not move; Khālid rephrases (item 27). Not a
                # success, so the row breaks
                return _with(state, **_break_row())
            # the concept check is the only state left (rule 7 took the fallback)
            return _failed_check(state, rules)

        case LearnerAnswered(used_english=used_english):
            if state.step is LadderStep.NOT_RESCUING:
                # rule 9: a normal answer that communicates is a success
                # (item 12), unless it used English: neither (item 18)
                if used_english:
                    return state
                return _with(state, **_success(state, rules))
            if state.step in rung_order:
                # rule 4: "Stop the moment the learner succeeds" (spec)
                return _with(
                    state, step=LadderStep.CONCEPT_CHECK, rescue_rung=state.step
                )
            if state.step is LadderStep.CONCEPT_CHECK:
                # rule 5: the meaning landed, so the rescue is over; the
                # passed check is the rescue's one success (item 30)
                if used_english:
                    return _end_rescue(state)
                return _end_rescue(state, **_success(state, rules))
            raise NotImplementedError(f"answered during {state.step.name}: open")


def last_resort(
    before: LadderState, after: LadderState, rules: LadderRules
) -> str | None:
    """What the last resort says *this* turn (decision 17, items 7 and 34):
    "shrink_goal" or "end_scene" when `failures_at_max` has just reached that
    threshold, else None. Comparing before and after means the goal is shrunk
    once, not on every turn. The turn loop calls this after `take_turn`."""
    reached = after.failures_at_max
    was = before.failures_at_max
    if was < rules.failures_to_end_scene <= reached:
        return "end_scene"
    if was < rules.failures_to_shrink_goal <= reached:
        return "shrink_goal"
    return None


def take_turn(
    state: LadderState, event: LadderEvent, rules: LadderRules
) -> LadderState:
    """One learner turn: the ladder's move (`transition`), then the busy-learner
    window (decision 17, items 5 and 33). The turn loop calls this, not
    `transition` directly."""
    new = transition(state, event, rules)
    if isinstance(event, SaidNothing):
        return new  # silence is not a turn (rule 8)
    # a rescue STARTED this turn: from calm (rule 1), or a new word mid-ladder
    started = (
        isinstance(event, LearnerStuck)
        and new.step in rules.rung_order
        and (state.step is LadderStep.NOT_RESCUING or new.term != state.term)
    )
    return _with(new, **_remember_turn(new, rules, started))


def _remember_turn(
    state: LadderState, rules: LadderRules, started_rescue: bool
) -> dict[str, object]:
    """Slide the window: add this turn, keep the last `rescue_window` turns. At
    `rescues_to_tighten` rescues in it, more help (step-down +1, never above 2),
    the success row restarts, and the window empties so 3 *new* rescues are
    needed to raise it again."""
    window = (*state.recent_rescues, started_rescue)[-rules.rescue_window :]
    if window.count(True) >= rules.rescues_to_tighten:
        return {
            "step_down": min(state.step_down + 1, 2),
            "successes_in_a_row": 0,
            "recent_rescues": (),
        }
    return {"recent_rescues": window}


def _failed_check(state: LadderState, rules: LadderRules) -> LadderState:
    """Rule 6 (decision 17, item 22): the first failed concept check goes back
    to the rung the learner answered on; the second lets the rescue go."""
    if state.check_retried:
        return _end_rescue(state, **_failed_rescue(state, rules))
    return _with(state, step=state.rescue_rung, rescue_rung=None, check_retried=True)


def _end_rescue(state: LadderState, **counters: object) -> LadderState:
    """Back to normal conversation: the rescue's own memory is cleared, and
    any counter changes for how it ended (a success or a failure) applied."""
    return _with(
        state,
        step=LadderStep.NOT_RESCUING,
        term=None,
        rescue_rung=None,
        check_retried=False,
        restarted=False,
        **counters,
    )


# --- Counters (decision 17, items 5, 6, 12, 30, 31). Each returns the field
# changes for one kind of turn, so they can be merged into one new state.


def _success(state: LadderState, rules: LadderRules) -> dict[str, object]:
    """A good turn. It counts only while there is help to take away (item 31);
    at `successes_to_ease` in a row, step-down eases by 1 and the row restarts."""
    if state.step_down == 0:
        return {}
    row = state.successes_in_a_row + 1
    # a success also breaks any run of failed rescues at step-down 2 (item 34)
    if row >= rules.successes_to_ease:
        return {
            "step_down": state.step_down - 1,
            "successes_in_a_row": 0,
            "failures_at_max": 0,
        }
    return {"successes_in_a_row": row, "failures_at_max": 0}


def _break_row() -> dict[str, object]:
    """A missed answer or a stuck phrase: the success row starts again."""
    return {"successes_in_a_row": 0}


def _failed_rescue(state: LadderState, rules: LadderRules) -> dict[str, object]:
    """The fallback ended the rescue, or the 2nd concept check failed: more
    help (step-down +1, never above 2) and the row starts again. Already at
    step-down 2, there is no more help to give: it counts toward the last
    resort instead (items 7, 34), never past `failures_to_end_scene`."""
    changes: dict[str, object] = {
        "step_down": min(state.step_down + 1, 2),
        "successes_in_a_row": 0,
    }
    if state.step_down == 2:
        changes["failures_at_max"] = min(
            state.failures_at_max + 1, rules.failures_to_end_scene
        )
    return changes


def _climb(state: LadderState, rung_order: tuple[LadderStep, ...]) -> LadderState:
    """One rung up, except the first failed explanation restarts the ladder at
    its first rung, so rung 3 comes round again as a completion prompt
    (decision 17, items 23 and 28). Rules 2 and 3 both climb through here."""
    if state.step is LadderStep.EXPLAIN and not state.restarted:
        return _with(state, step=rung_order[0], restarted=True)
    return _with(state, step=_next_rung(state.step, rung_order))


def _next_rung(step: LadderStep, rung_order: tuple[LadderStep, ...]) -> LadderStep:
    """The rung after `step` in the config's order; after the last, the fallback."""
    i = rung_order.index(step)
    return rung_order[i + 1] if i + 1 < len(rung_order) else LadderStep.FALLBACK


def _with(state: LadderState, **changes: object) -> LadderState:
    """A new state with `changes`, fully validated (model_copy would skip it)."""
    return LadderState.model_validate(state.model_dump() | changes)

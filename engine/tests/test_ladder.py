"""Tests for the ladder state (decision 17)."""

import pytest
from pydantic import BaseModel, ValidationError

from talk_engine.ladder import (
    DidNotCommunicate,
    LadderEvent,
    LadderRules,
    LadderState,
    LadderStep,
    LearnerAnswered,
    LearnerStuck,
    SaidNothing,
    last_resort,
    take_turn,
    transition,
)


def test_a_new_state_starts_calm() -> None:
    state = LadderState()
    assert state.step is LadderStep.NOT_RESCUING
    assert state.step_down == 0
    assert state.term is None
    assert state.recent_rescues == ()
    assert (state.successes_in_a_row, state.failures_at_max) == (0, 0)


def test_rungs_are_numbered_in_order() -> None:  # the spec's rungs 1-5
    rungs = [
        LadderStep.CUE,
        LadderStep.REPEAT,
        LadderStep.EXPLAIN,
        LadderStep.ENGLISH_WORD,
        LadderStep.STARTER,
    ]
    assert [int(r) for r in rungs] == [1, 2, 3, 4, 5]
    assert LadderStep.STARTER < LadderStep.FALLBACK < LadderStep.CONCEPT_CHECK


@pytest.mark.parametrize("step_down", [-1, 3])
def test_step_down_outside_0_to_2_is_refused(step_down: int) -> None:
    with pytest.raises(ValidationError, match="step_down"):
        LadderState(step_down=step_down)


@pytest.mark.parametrize("field", ["successes_in_a_row", "failures_at_max"])
def test_negative_counts_are_refused(field: str) -> None:
    with pytest.raises(ValidationError, match=field):
        LadderState.model_validate({field: -1})


def test_a_term_outside_a_rescue_is_refused() -> None:
    with pytest.raises(ValidationError, match="only kept during a rescue"):
        LadderState(term="طبعة")


def test_a_term_during_a_rescue_is_kept() -> None:
    state = LadderState(step=LadderStep.EXPLAIN, term="طبعة")
    assert state.term == "طبعة"


def test_unknown_field_is_refused() -> None:  # a typo like "step_dwon"
    with pytest.raises(ValidationError, match="step_dwon"):
        LadderState.model_validate({"step_dwon": 1})


def test_state_cannot_be_changed_after_creation() -> None:
    state = LadderState()
    with pytest.raises(ValidationError, match="frozen"):
        state.step_down = 2  # type: ignore[misc]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("step", 3),  # a bare number instead of LadderStep.EXPLAIN
        ("step", "3"),  # text instead of the enum
        ("step_down", True),  # yes/no instead of a level
        ("step_down", "1"),  # text instead of a number
    ],
)
def test_values_of_the_wrong_type_are_refused_not_converted(
    field: str, value: object
) -> None:
    with pytest.raises(ValidationError, match=field):
        LadderState.model_validate({field: value})


def test_an_empty_term_is_refused() -> None:  # lookup can never find ""
    with pytest.raises(ValidationError, match="term"):
        LadderState(step=LadderStep.EXPLAIN, term="")


def test_a_saved_state_loads_back_from_json() -> None:  # replay from the event log
    state = LadderState(
        step=LadderStep.EXPLAIN,
        step_down=1,
        term="طبعة",
        recent_rescues=(False, True),
        successes_in_a_row=0,
        failures_at_max=0,
    )
    assert LadderState.model_validate_json(state.model_dump_json()) == state


# --- events ------------------------------------------------------------------


def test_a_stuck_event_carries_its_rung_and_term() -> None:
    event = LearnerStuck(entry_rung=LadderStep.EXPLAIN, term="طبعة")
    assert (event.entry_rung, event.term) == (LadderStep.EXPLAIN, "طبعة")


@pytest.mark.parametrize(
    "step",
    [LadderStep.NOT_RESCUING, LadderStep.FALLBACK, LadderStep.CONCEPT_CHECK],
)
def test_a_rescue_cannot_start_outside_rungs_1_to_5(step: LadderStep) -> None:
    with pytest.raises(ValidationError, match="rung 1-5"):
        LearnerStuck(entry_rung=step)


def test_a_stuck_event_refuses_an_empty_term() -> None:
    with pytest.raises(ValidationError, match="term"):
        LearnerStuck(entry_rung=LadderStep.EXPLAIN, term="")


@pytest.mark.parametrize(
    ("english_parts", "used_english"),
    [
        ((), False),  # no English parts -> no English used
        (("the second one",), True),  # any English part -> English used
    ],
)
def test_used_english_follows_english_parts(
    english_parts: tuple[str, ...], used_english: bool
) -> None:
    assert LearnerAnswered(english_parts=english_parts).used_english is used_english


def test_an_answer_loads_back_from_json() -> None:  # replay from the event log
    event = LearnerAnswered(english_parts=("the second one",))
    assert LearnerAnswered.model_validate_json(event.model_dump_json()) == event


@pytest.mark.parametrize(
    "event", [LearnerAnswered(), DidNotCommunicate(), SaidNothing()]
)
def test_events_cannot_be_changed_after_creation(event: BaseModel) -> None:
    with pytest.raises(ValidationError, match="frozen"):
        event.used_english = True  # type: ignore[attr-defined]


# --- transition (decision 17, item 9) ---------------------------------------

# the rules as the shipped config holds them (decision 17, items 20, 30)
RULES = LadderRules.model_validate(
    {
        "rung_order": ["cue", "repeat", "explain", "english_word", "starter"],
        "successes_to_ease": 2,
        "rescues_to_tighten": 3,
        "rescue_window": 5,
        "failures_to_shrink_goal": 1,
        "failures_to_end_scene": 2,
    }
)


@pytest.mark.parametrize(
    "state",
    [
        LadderState(),  # not rescuing
        LadderState(step=LadderStep.EXPLAIN, term="طبعة"),  # mid-rescue
        LadderState(
            step=LadderStep.CONCEPT_CHECK,
            term="طبعة",
            step_down=2,
            rescue_rung=LadderStep.EXPLAIN,
        ),
    ],
)
def test_saying_nothing_changes_nothing(state: LadderState) -> None:
    # rule 8: silence is not confusion (decision 14), in any state
    assert transition(state, SaidNothing(), RULES) == state


@pytest.mark.parametrize(
    ("term", "event"),
    [
        ("طبعة", LearnerAnswered()),
        ("طبعة", DidNotCommunicate()),
        ("طبعة", LearnerStuck(entry_rung=LadderStep.CUE)),
        # a new word right after the fallback is dropped too (item 24, choice B)
        ("طبعة", LearnerStuck(entry_rung=LadderStep.EXPLAIN, term="قلم")),
        (None, LearnerAnswered(english_parts=("the second one",))),
    ],
)
def test_any_answer_after_the_fallback_ends_the_rescue(
    term: str | None, event: LadderEvent
) -> None:
    # rule 7 (decision 17, item 24): no concept check, the conversation goes
    # on; the rescue failed, so step-down rises by 1 (item 5)
    state = LadderState(step=LadderStep.FALLBACK, term=term)
    assert transition(state, event, RULES) == LadderState(step_down=1)


S = LadderStep


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [
        # rule 1: a rescue starts on the matcher's entry rung, with its term
        (
            LadderState(),
            LearnerStuck(entry_rung=S.EXPLAIN, term="طبعة"),
            LadderState(step=S.EXPLAIN, term="طبعة"),
        ),
        (
            LadderState(),
            LearnerStuck(entry_rung=S.CUE),
            LadderState(step=S.CUE),
        ),
        # rule 2: a missed answer climbs one rung; the other fields are kept
        (
            LadderState(step=S.CUE, step_down=1),
            DidNotCommunicate(),
            LadderState(step=S.REPEAT, step_down=1),
        ),
        # rule 2: after the last rung comes the fallback
        (
            LadderState(step=S.STARTER, term="طبعة"),
            DidNotCommunicate(),
            LadderState(step=S.FALLBACK, term="طبعة"),
        ),
        # rule 3: "lam afham again, mid-ladder → next rung" (spec), whatever
        # entry rung the new stuck phrase carries; the term is kept
        (
            LadderState(step=S.REPEAT, term="طبعة"),
            LearnerStuck(entry_rung=S.CUE),
            LadderState(step=S.EXPLAIN, term="طبعة"),
        ),
        # rule 4: an answer on a rung goes to the concept check, remembering
        # the rung for rule 6
        (
            LadderState(step=S.EXPLAIN, term="طبعة"),
            LearnerAnswered(),
            LadderState(step=S.CONCEPT_CHECK, term="طبعة", rescue_rung=S.EXPLAIN),
        ),
        # rule 5: an answer in the concept check ends the rescue
        (
            LadderState(step=S.CONCEPT_CHECK, term="طبعة", rescue_rung=S.EXPLAIN),
            LearnerAnswered(),
            LadderState(),
        ),
    ],
)
def test_transition_rules(
    state: LadderState, event: LadderEvent, expected: LadderState
) -> None:
    assert transition(state, event, RULES) == expected


def test_next_rung_follows_the_order_given() -> None:
    # transition reads the order (decision 17, item 20), it does not add 1
    swapped = (S.REPEAT, S.CUE, S.EXPLAIN, S.ENGLISH_WORD, S.STARTER)
    # model_construct skips the config's "spec order only" check on purpose:
    # transition itself must follow whatever order it is given
    rules = LadderRules.model_construct(
        rung_order=swapped,
        successes_to_ease=2,
        rescues_to_tighten=3,
        rescue_window=5,
        failures_to_shrink_goal=1,
        failures_to_end_scene=2,
    )
    new = transition(LadderState(step=S.REPEAT), DidNotCommunicate(), rules)
    assert new.step is S.CUE


@pytest.mark.parametrize(
    ("event", "expected"),
    [
        # a new word starts a fresh rescue at its entry rung (item 26)
        (
            LearnerStuck(entry_rung=S.EXPLAIN, term="قلم"),
            LadderState(step=S.EXPLAIN, term="قلم"),
        ),
        # the same word again is "lam afham again" (rule 3); on explain's first
        # pass that climb is the restart (item 23)
        (
            LearnerStuck(entry_rung=S.EXPLAIN, term="طبعة"),
            LadderState(step=S.CUE, term="طبعة", restarted=True),
        ),
    ],
)
def test_a_new_word_mid_ladder_starts_a_fresh_rescue(
    event: LearnerStuck, expected: LadderState
) -> None:
    state = LadderState(step=S.EXPLAIN, term="طبعة")  # rescuing طبعة, rung 3
    assert transition(state, event, RULES) == expected


def test_a_missed_answer_outside_a_rescue_changes_nothing() -> None:
    # "أريد كتاب" to "which edition?": a speaking problem, not an
    # understanding one, so no rescue starts (decision 17, item 27)
    state = LadderState(step_down=1)
    assert transition(state, DidNotCommunicate(), RULES) == state


# --- rule 6's memory: the rung answered on, and "went back once" (item 22) --


def test_a_new_state_remembers_no_rung_and_no_retry() -> None:
    state = LadderState()
    assert state.rescue_rung is None
    assert state.check_retried is False


def test_the_concept_check_can_remember_the_rung_answered_on() -> None:
    state = LadderState(step=S.CONCEPT_CHECK, term="طبعة", rescue_rung=S.EXPLAIN)
    assert state.rescue_rung is S.EXPLAIN


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        # the rung is only remembered while the concept check runs
        ({"step": S.EXPLAIN, "rescue_rung": S.EXPLAIN}, "only during the concept"),
        ({"rescue_rung": S.CUE}, "only during the concept"),
        # it must be one of the rungs, never the fallback or calm
        ({"step": S.CONCEPT_CHECK, "rescue_rung": S.FALLBACK}, "must be a rung"),
        # "went back once" only means something while a rescue runs
        ({"check_retried": True}, "only during a rescue"),
    ],
)
def test_rule_6_memory_is_refused_where_it_makes_no_sense(
    fields: dict[str, object], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        LadderState.model_validate(fields)


# --- rule 6: a failed concept check goes back once, then lets go (item 22) --

CHECK = LadderState(step=S.CONCEPT_CHECK, term="طبعة", rescue_rung=S.EXPLAIN)
CHECK_AGAIN = LadderState(
    step=S.CONCEPT_CHECK, term="طبعة", rescue_rung=S.EXPLAIN, check_retried=True
)


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [
        # first failure: back to the rung answered on, once
        (
            CHECK,
            DidNotCommunicate(),
            LadderState(step=S.EXPLAIN, term="طبعة", check_retried=True),
        ),
        # a stuck phrase in the check is a failed check too (item 25)
        (
            CHECK,
            LearnerStuck(entry_rung=S.CUE),
            LadderState(step=S.EXPLAIN, term="طبعة", check_retried=True),
        ),
        # second failure: the rescue ends; the word returns later
        # (a failed rescue: step-down rises by 1, item 22)
        (CHECK_AGAIN, DidNotCommunicate(), LadderState(step_down=1)),
        (CHECK_AGAIN, LearnerStuck(entry_rung=S.CUE), LadderState(step_down=1)),
        # passing the check the second time ends the rescue cleanly
        (CHECK_AGAIN, LearnerAnswered(), LadderState()),
    ],
)
def test_a_failed_concept_check_goes_back_once(
    state: LadderState, event: LadderEvent, expected: LadderState
) -> None:
    assert transition(state, event, RULES) == expected


def test_the_concept_check_needs_the_rung_to_go_back_to() -> None:
    with pytest.raises(ValidationError, match="needs rescue_rung"):
        LadderState(step=S.CONCEPT_CHECK, term="طبعة")


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [
        # the fallback after a go-back: ending must clear "retried"
        (
            LadderState(step=S.FALLBACK, term="طبعة", check_retried=True),
            LearnerAnswered(),
            LadderState(step_down=1),
        ),
        # a new word starts a fresh rescue: its go-back is unused
        (
            LadderState(step=S.ENGLISH_WORD, term="طبعة", check_retried=True),
            LearnerStuck(entry_rung=S.EXPLAIN, term="قلم"),
            LadderState(step=S.EXPLAIN, term="قلم"),
        ),
    ],
)
def test_a_new_or_ended_rescue_forgets_the_go_back(
    state: LadderState, event: LadderEvent, expected: LadderState
) -> None:
    assert transition(state, event, RULES) == expected


# --- the restart: explain fails once → back to the cue, rung 3 becomes the
# completion prompt on the second pass (decision 17, items 23 and 28) -------


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [
        # explain fails on the first pass: back to the first rung, restarted
        (
            LadderState(step=S.EXPLAIN, term="طبعة"),
            DidNotCommunicate(),
            LadderState(step=S.CUE, term="طبعة", restarted=True),
        ),
        # "لم أفهم" on explain is the same failure (rule 3)
        (
            LadderState(step=S.EXPLAIN, term="طبعة"),
            LearnerStuck(entry_rung=S.CUE),
            LadderState(step=S.CUE, term="طبعة", restarted=True),
        ),
        # the second pass climbs normally and keeps the flag
        (
            LadderState(step=S.REPEAT, term="طبعة", restarted=True),
            DidNotCommunicate(),
            LadderState(step=S.EXPLAIN, term="طبعة", restarted=True),
        ),
        # the completion prompt fails: normal climb, no second restart
        (
            LadderState(step=S.EXPLAIN, term="طبعة", restarted=True),
            DidNotCommunicate(),
            LadderState(step=S.ENGLISH_WORD, term="طبعة", restarted=True),
        ),
    ],
)
def test_a_failed_explanation_restarts_the_ladder_once(
    state: LadderState, event: LadderEvent, expected: LadderState
) -> None:
    assert transition(state, event, RULES) == expected


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [
        # the rescue ends: the restart is forgotten with it
        (
            LadderState(
                step=S.CONCEPT_CHECK, term="طبعة", rescue_rung=S.EXPLAIN, restarted=True
            ),
            LearnerAnswered(),
            LadderState(),
        ),
        # a new word gets its own restart
        (
            LadderState(step=S.ENGLISH_WORD, term="طبعة", restarted=True),
            LearnerStuck(entry_rung=S.EXPLAIN, term="قلم"),
            LadderState(step=S.EXPLAIN, term="قلم"),
        ),
    ],
)
def test_a_new_or_ended_rescue_forgets_the_restart(
    state: LadderState, event: LadderEvent, expected: LadderState
) -> None:
    assert transition(state, event, RULES) == expected


def test_restarted_is_refused_outside_a_rescue() -> None:
    with pytest.raises(ValidationError, match="restarted is kept only during a rescue"):
        LadderState(restarted=True)


# --- counters 1b: successes and step-down (decision 17, items 5, 6, 12, 30, 31)


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [
        # rule 9: a normal answer is a success while there is help to take away
        (
            LadderState(step_down=2),
            LearnerAnswered(),
            LadderState(step_down=2, successes_in_a_row=1),
        ),
        # the 2nd success in a row eases step-down and starts the row again
        (
            LadderState(step_down=2, successes_in_a_row=1),
            LearnerAnswered(),
            LadderState(step_down=1),
        ),
        # at step-down 0 there is nothing to ease: no change (item 31)
        (LadderState(), LearnerAnswered(), LadderState()),
        # an answer that used English counts as neither (item 18)
        (
            LadderState(step_down=2, successes_in_a_row=1),
            LearnerAnswered(english_parts=("the second one",)),
            LadderState(step_down=2, successes_in_a_row=1),
        ),
        # rule 5: a passed concept check ends the rescue and is the success
        (
            LadderState(
                step=S.CONCEPT_CHECK, term="طبعة", rescue_rung=S.EXPLAIN, step_down=1
            ),
            LearnerAnswered(),
            LadderState(step_down=1, successes_in_a_row=1),
        ),
        (
            LadderState(
                step=S.CONCEPT_CHECK,
                term="طبعة",
                rescue_rung=S.EXPLAIN,
                step_down=1,
                successes_in_a_row=1,
            ),
            LearnerAnswered(),
            LadderState(),
        ),
        # rule 4: the answer on a rung is not counted; the check is (item 30)
        (
            LadderState(step=S.EXPLAIN, term="طبعة", step_down=1),
            LearnerAnswered(),
            LadderState(
                step=S.CONCEPT_CHECK, term="طبعة", rescue_rung=S.EXPLAIN, step_down=1
            ),
        ),
    ],
)
def test_successes_ease_step_down(
    state: LadderState, event: LadderEvent, expected: LadderState
) -> None:
    assert transition(state, event, RULES) == expected


@pytest.mark.parametrize(
    ("event", "expected"),
    [
        # a missed answer breaks the row (item 27)
        (DidNotCommunicate(), LadderState(step_down=2)),
        # a stuck phrase breaks the row, and starts a rescue (item 30)
        (LearnerStuck(entry_rung=S.CUE), LadderState(step=S.CUE, step_down=2)),
        # silence changes nothing, the row included (rule 8)
        (SaidNothing(), LadderState(step_down=2, successes_in_a_row=1)),
    ],
)
def test_what_breaks_the_success_row(event: LadderEvent, expected: LadderState) -> None:
    state = LadderState(step_down=2, successes_in_a_row=1)
    assert transition(state, event, RULES) == expected


@pytest.mark.parametrize(
    ("step_down", "expected_step_down"),
    [(0, 1), (1, 2)],
)
def test_a_failed_rescue_raises_step_down(
    step_down: int, expected_step_down: int
) -> None:
    state = LadderState(step=S.FALLBACK, term="طبعة", step_down=step_down)
    new = transition(state, LearnerAnswered(), RULES)
    assert new == LadderState(step_down=expected_step_down)


def test_no_success_row_at_step_down_0() -> None:
    with pytest.raises(ValidationError, match="only counts while step_down"):
        LadderState(successes_in_a_row=1)


# --- counters slice 2: the busy-learner rule (decision 17, items 5 and 33) --
# take_turn = transition (the move) + the sliding window of the last 5 turns.
# True in the window = that turn STARTED a rescue.

STUCK = LearnerStuck(entry_rung=S.CUE)  # "لم أفهم": starts a rescue from calm
F, T = False, True


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [
        # the 3rd rescue started within 5 turns: step-down +1, window emptied
        (
            LadderState(recent_rescues=(T, F, F, T)),
            STUCK,
            LadderState(step=S.CUE, step_down=1),
        ),
        # only the 2nd within 5 turns: no change, the start is remembered
        (
            LadderState(recent_rescues=(T, F, F, F)),
            STUCK,
            LadderState(step=S.CUE, recent_rescues=(T, F, F, F, T)),
        ),
        # 3 starts over 6 turns: the oldest drops out, so only 2 remain
        (
            LadderState(recent_rescues=(T, T, F, F, F)),
            STUCK,
            LadderState(step=S.CUE, recent_rescues=(T, F, F, F, T)),
        ),
        # at step-down 2 it stays 2 (never above 2); the window still empties
        (
            LadderState(step_down=2, recent_rescues=(T, T)),
            STUCK,
            LadderState(step=S.CUE, step_down=2),
        ),
        # a new word mid-ladder starts a rescue too, so it counts
        (
            LadderState(step=S.ENGLISH_WORD, term="طبعة", recent_rescues=(T, T)),
            LearnerStuck(entry_rung=S.EXPLAIN, term="قلم"),
            LadderState(step=S.EXPLAIN, term="قلم", step_down=1),
        ),
    ],
)
def test_three_rescues_in_five_turns_raise_step_down(
    state: LadderState, event: LadderEvent, expected: LadderState
) -> None:
    assert take_turn(state, event, RULES) == expected


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [
        # climbing inside a rescue is a turn, but not a new rescue
        (
            LadderState(step=S.CUE, term="طبعة", recent_rescues=(T,)),
            DidNotCommunicate(),
            LadderState(step=S.REPEAT, term="طبعة", recent_rescues=(T, F)),
        ),
        # "لم أفهم" again mid-ladder (rule 3) is a stuck phrase, but the same
        # rescue: it climbs, and is not counted as a new rescue
        (
            LadderState(step=S.CUE, term="طبعة", recent_rescues=(T,)),
            STUCK,
            LadderState(step=S.REPEAT, term="طبعة", recent_rescues=(T, F)),
        ),
        # the window never holds more than 5 turns: the oldest drops out
        (
            LadderState(recent_rescues=(T, F, F, F, F)),
            LearnerAnswered(),
            LadderState(recent_rescues=(F, F, F, F, F)),
        ),
        # silence is not a turn (rule 8): nothing changes, the window included
        (
            LadderState(recent_rescues=(T, T)),
            SaidNothing(),
            LadderState(recent_rescues=(T, T)),
        ),
    ],
)
def test_the_window_remembers_the_last_five_turns(
    state: LadderState, event: LadderEvent, expected: LadderState
) -> None:
    assert take_turn(state, event, RULES) == expected


# --- counters slice 3: the last resort at step-down 2 (items 7 and 34) ------


@pytest.mark.parametrize(
    ("failures_before", "failures_after"),
    [
        (0, 1),  # 1st failed rescue at step-down 2 → shrink the goal
        (1, 2),  # 2nd → end the scene
        (2, 2),  # never past failures_to_end_scene
    ],
)
def test_a_failed_rescue_at_step_down_2_counts_as_a_failure_at_max(
    failures_before: int, failures_after: int
) -> None:
    state = LadderState(
        step=S.FALLBACK, term="طبعة", step_down=2, failures_at_max=failures_before
    )
    new = transition(state, LearnerAnswered(), RULES)
    assert new == LadderState(step_down=2, failures_at_max=failures_after)


def test_a_failed_rescue_below_step_down_2_is_not_a_failure_at_max() -> None:
    # step-down 1 → 2: more help first; the count starts only once at 2
    state = LadderState(step=S.FALLBACK, term="طبعة", step_down=1)
    assert transition(state, LearnerAnswered(), RULES) == LadderState(step_down=2)


def test_a_success_resets_the_failures_at_max() -> None:
    # "in a row": a good normal answer at step-down 2 breaks the run
    state = LadderState(step_down=2, failures_at_max=1)
    new = transition(state, LearnerAnswered(), RULES)
    assert new == LadderState(step_down=2, successes_in_a_row=1)


def test_failures_at_max_only_counts_at_step_down_2() -> None:
    with pytest.raises(ValidationError, match="only counts at step_down 2"):
        LadderState(step_down=1, failures_at_max=1)


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        (0, 1, "shrink_goal"),  # just reached 1
        (1, 2, "end_scene"),  # just reached 2
        (1, 1, None),  # still 1: already shrunk, don't shrink again
        (0, 0, None),  # nothing happened
        (2, 2, None),  # already ended
    ],
)
def test_last_resort_says_what_just_happened(
    before: int, after: int, expected: str | None
) -> None:
    def at_max(failures: int) -> LadderState:
        return LadderState(step_down=2, failures_at_max=failures)

    assert last_resort(at_max(before), at_max(after), RULES) == expected

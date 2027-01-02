"""Tests for loading and validating engine.config.json."""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from talk_engine.config import EngineConfig, StuckPhrase, load_config
from talk_engine.ladder import LadderRules, LadderStep

CONFIG_PATH = Path(__file__).parent.parent / "config" / "engine.config.json"

# The spec's rung order, as written in the config (decision 17, item 20).
SPEC_ORDER = ["cue", "repeat", "explain", "english_word", "starter"]


def _phrase(**overrides: Any) -> dict[str, Any]:
    """A valid stuck phrase, with any fields replaced by `overrides`."""
    base: dict[str, Any] = {
        "id": "didnt_understand",
        "action": "ladder",
        "entry_rung": 1,
        "patterns_ar": ["لم افهم"],
    }
    return base | overrides


# --- the real config file ---------------------------------------------------


def test_shipped_config_loads() -> None:
    config = load_config(CONFIG_PATH)
    assert config.version
    assert len(config.stuck_phrases) == 6


def test_specific_phrases_come_before_general_ones() -> None:
    # "فهمت … لكن لم افهم" contains "لم افهم", so it must be checked first.
    ids = [p.id for p in load_config(CONFIG_PATH).stuck_phrases]
    assert ids.index("understood_but_not") < ids.index("didnt_understand")


# --- what a broken config must be refused for -------------------------------


def test_unknown_field_is_refused() -> None:  # a typo like "entry_rugn"
    with pytest.raises(ValidationError, match="entry_rugn"):
        StuckPhrase.model_validate(_phrase(entry_rugn=1))


def test_pattern_that_does_not_compile_is_refused() -> None:
    with pytest.raises(ValidationError, match="does not compile"):
        StuckPhrase.model_validate(_phrase(patterns_ar=["لم (افهم"]))


@pytest.mark.parametrize("pattern", ["لم أفهم", "ما معنى", "لَم افهم", "I don t"])
def test_pattern_not_in_normalized_form_is_refused(pattern: str) -> None:
    with pytest.raises(ValidationError, match="not in normalized form"):
        StuckPhrase.model_validate(_phrase(patterns_ar=[pattern]))


@pytest.mark.parametrize("pattern", ["لم  افهم", " لم افهم", "لم افهم ", "لم\tافهم"])
def test_pattern_with_stray_spaces_is_refused(pattern: str) -> None:
    with pytest.raises(ValidationError, match="stray spaces"):
        StuckPhrase.model_validate(_phrase(patterns_ar=[pattern]))


def test_term_action_needs_a_missed_term_group() -> None:
    with pytest.raises(ValidationError, match="missed_term"):
        StuckPhrase.model_validate(
            _phrase(action="rescue_term", entry_rung=3, patterns_ar=["ما معني"])
        )


def test_rescue_needs_an_entry_rung() -> None:
    with pytest.raises(ValidationError, match="needs an entry_rung"):
        StuckPhrase.model_validate(_phrase(entry_rung=None))


def test_confirm_must_not_have_an_entry_rung() -> None:
    with pytest.raises(ValidationError, match="does not start a rescue rung"):
        StuckPhrase.model_validate(
            _phrase(action="confirm", patterns_ar=[r"هل تقصد (?P<missed_term>.+)"])
        )


def test_rung_outside_1_to_5_is_refused() -> None:
    with pytest.raises(ValidationError):
        StuckPhrase.model_validate(_phrase(entry_rung=6))


def test_phrase_without_arabic_patterns_is_refused() -> None:
    with pytest.raises(ValidationError):
        StuckPhrase.model_validate(_phrase(patterns_ar=[]))


def test_duplicate_ids_are_refused() -> None:
    with pytest.raises(ValidationError, match="duplicate"):
        EngineConfig.model_validate(
            {
                "version": "1",
                "scene_minutes": 10,
                "stuck_phrases": [_phrase(), _phrase()],
                "ladder": {
                    "rung_order": SPEC_ORDER,
                    "successes_to_ease": 2,
                    "rescues_to_tighten": 3,
                    "rescue_window": 5,
                    "failures_to_shrink_goal": 1,
                    "failures_to_end_scene": 2,
                },
            }
        )


# --- the ladder's rung order (decision 17, item 20) -------------------------


def _ladder(**overrides: object) -> dict[str, object]:
    """A valid ladder section, with any fields replaced by `overrides`."""
    base: dict[str, object] = {
        "rung_order": ["cue", "repeat", "explain", "english_word", "starter"],
        "successes_to_ease": 2,
        "rescues_to_tighten": 3,
        "rescue_window": 5,
        "failures_to_shrink_goal": 1,
        "failures_to_end_scene": 2,
    }
    return base | overrides


def test_shipped_rung_order_is_the_spec_order() -> None:
    order = load_config(CONFIG_PATH).ladder.rung_order
    assert order == (
        LadderStep.CUE,
        LadderStep.REPEAT,
        LadderStep.EXPLAIN,
        LadderStep.ENGLISH_WORD,
        LadderStep.STARTER,
    )


@pytest.mark.parametrize(
    "order",
    [
        ["repeat", "cue", "explain", "english_word", "starter"],  # swapped
        SPEC_ORDER[:4],  # starter missing
        ["cue", "cue", "explain", "english_word", "starter"],  # cue twice
        [*SPEC_ORDER, "fallback"],  # the fallback is always last, not listed
        ["cue", "repeat", "explain", "english_word", "hint"],  # not a rung
        [],  # empty
    ],
)
def test_rung_order_must_be_the_spec_order_for_now(order: list[str]) -> None:
    with pytest.raises(ValidationError, match="rung_order must be the spec order"):
        LadderRules.model_validate({"rung_order": order})


def test_shipped_step_down_eases_after_2_successes() -> None:
    # decision 17, item 6: "after 2 successes in a row"
    assert load_config(CONFIG_PATH).ladder.successes_to_ease == 2


@pytest.mark.parametrize("value", [0, -1])
def test_successes_to_ease_must_be_at_least_1(value: int) -> None:
    with pytest.raises(ValidationError, match="successes_to_ease"):
        LadderRules.model_validate(_ladder(successes_to_ease=value))


def test_shipped_busy_learner_rule_is_3_in_5() -> None:
    # decision 17, item 5: "3 rescues within the last 5 turns"
    ladder = load_config(CONFIG_PATH).ladder
    assert (ladder.rescues_to_tighten, ladder.rescue_window) == (3, 5)


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"rescues_to_tighten": 0}, "rescues_to_tighten"),
        ({"rescue_window": 0}, "rescue_window"),
        # 6 rescues can never fit in a window of 5 turns
        ({"rescues_to_tighten": 6}, "cannot exceed rescue_window"),
    ],
)
def test_busy_learner_numbers_must_make_sense(
    fields: dict[str, object], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        LadderRules.model_validate(_ladder(**fields))


def test_shipped_last_resort_is_shrink_at_1_end_at_2() -> None:
    # decision 17, item 7: "1 → shrink, 2 → end"
    ladder = load_config(CONFIG_PATH).ladder
    assert (ladder.failures_to_shrink_goal, ladder.failures_to_end_scene) == (1, 2)


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"failures_to_shrink_goal": 0}, "failures_to_shrink_goal"),
        # the goal must shrink before the scene ends
        ({"failures_to_shrink_goal": 2}, "must be below failures_to_end_scene"),
    ],
)
def test_last_resort_numbers_must_make_sense(
    fields: dict[str, object], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        LadderRules.model_validate(_ladder(**fields))


# --- loading behaviour --------------------------------------------------------


def test_config_cannot_be_changed_after_loading() -> None:
    config = load_config(CONFIG_PATH)
    with pytest.raises(ValidationError, match="frozen"):
        config.version = "hacked"  # type: ignore[misc]


def test_load_error_names_the_file(tmp_path: Path) -> None:
    bad = tmp_path / "engine.config.json"
    bad.write_text(json.dumps({"version": "1", "stuck_phrases": []}))
    with pytest.raises(ValueError, match="invalid engine config .*engine.config.json"):
        load_config(bad)


def test_missing_file_gives_a_clear_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="invalid engine config"):
        load_config(tmp_path / "nope.json")

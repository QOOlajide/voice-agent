"""Tests for loading a scene seed and picking this learner's new words."""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from talk_engine.seed import PoolWord, Seed, load_seed, pick_new_words

SEED_PATH = Path(__file__).parent.parent / "seeds" / "bookshop.seed.json"


def _word(ar: str, en: str) -> dict[str, str]:
    return {"ar": ar, "en": en}


def _seed(**overrides: Any) -> dict[str, Any]:
    """A valid bookshop card, with any fields replaced by `overrides`."""
    base: dict[str, Any] = {
        "version": "0.1.0",
        "id": "bookshop",
        "place": "bookshop",
        "word_pool": [
            _word("كِتَاب", "book"),
            _word("طَبْعَة", "edition"),
            _word("ثَمَن", "price"),
        ],
    }
    return base | overrides


def test_shipped_bookshop_seed_loads() -> None:
    seed = load_seed(SEED_PATH)
    assert seed.version == "0.1.0"
    assert seed.id == "bookshop"
    assert seed.place == "bookshop"
    assert len(seed.word_pool) >= 3


def test_unknown_field_is_refused() -> None:
    with pytest.raises(ValidationError, match="scene"):
        Seed.model_validate(_seed(scene="bookshop"))


@pytest.mark.parametrize("place", ["", "   "])
def test_empty_or_blank_place_is_refused(place: str) -> None:
    with pytest.raises(ValidationError):
        Seed.model_validate(_seed(place=place))


def test_seed_cannot_be_changed_after_loading() -> None:
    seed = load_seed(SEED_PATH)
    with pytest.raises(ValidationError, match="frozen"):
        seed.place = "mosque"  # type: ignore[misc]


def test_missing_fields_are_named(tmp_path: Path) -> None:
    bad = tmp_path / "bookshop.seed.json"
    bad.write_text(json.dumps({"id": "bookshop"}))
    with pytest.raises(ValueError, match="invalid seed .*bookshop.seed.json") as caught:
        load_seed(bad)
    message = str(caught.value)
    assert "place" in message
    assert "word_pool" in message


def test_missing_file_says_it_was_not_found(tmp_path: Path) -> None:
    missing = tmp_path / "nope.json"
    with pytest.raises(ValueError, match="seed file not found: .*nope.json"):
        load_seed(missing)


def test_unreadable_path_gives_the_real_reason(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="cannot read seed file .*Is a directory"):
        load_seed(tmp_path)


def test_file_that_is_not_utf8_names_the_file(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_bytes(b"\xff")
    with pytest.raises(ValueError, match="cannot read seed file .*bad.json"):
        load_seed(bad)


@pytest.mark.parametrize("version", ["banana", "1.0", "0.1.0-beta"])
def test_malformed_version_is_refused(version: str) -> None:
    with pytest.raises(ValidationError, match="must look like 0.1.0"):
        Seed.model_validate(_seed(version=version))


def test_pool_with_fewer_than_three_words_is_refused() -> None:
    with pytest.raises(ValidationError, match="word_pool"):
        Seed.model_validate(
            _seed(word_pool=[_word("كِتَاب", "book"), _word("طَبْعَة", "edition")])
        )


def test_pool_with_more_than_twelve_words_is_refused() -> None:
    words = [_word(f"كلمة{i}", f"word{i}") for i in range(13)]
    # كلمة1 etc. may not be real words; the Arabic-letter check only needs letters
    with pytest.raises(ValidationError, match="at most 12 items"):
        Seed.model_validate(_seed(word_pool=words))


def test_word_without_english_is_refused() -> None:
    with pytest.raises(ValidationError, match="en"):
        Seed.model_validate(
            _seed(
                word_pool=[
                    {"ar": "كِتَاب"},
                    _word("طَبْعَة", "edition"),
                    _word("ثَمَن", "price"),
                ]
            )
        )


def test_blank_english_form_is_refused() -> None:
    with pytest.raises(ValidationError, match="blank"):
        Seed.model_validate(
            _seed(
                word_pool=[
                    _word("كِتَاب", "   "),
                    _word("طَبْعَة", "edition"),
                    _word("ثَمَن", "price"),
                ]
            )
        )


def test_non_arabic_pool_word_is_refused() -> None:
    with pytest.raises(ValidationError, match="not an Arabic word"):
        Seed.model_validate(
            _seed(
                word_pool=[
                    _word("price", "price"),
                    _word("طَبْعَة", "edition"),
                    _word("ثَمَن", "cost"),
                ]
            )
        )


def test_arabic_words_that_match_after_cleaning_are_refused() -> None:
    with pytest.raises(ValidationError, match="duplicate Arabic word"):
        Seed.model_validate(
            _seed(
                word_pool=[
                    _word("كتاب", "book"),
                    _word("كِتَاب", "volume"),
                    _word("ثَمَن", "price"),
                ]
            )
        )


def test_duplicate_english_forms_are_refused() -> None:
    with pytest.raises(ValidationError, match="duplicate English form"):
        Seed.model_validate(
            _seed(
                word_pool=[
                    _word("كِتَاب", "book"),
                    _word("مُجَلَّد", "book"),
                    _word("ثَمَن", "price"),
                ]
            )
        )


def _pool() -> tuple[PoolWord, ...]:
    """A fixed pool, so editing the shipped card cannot break picker tests."""
    return (
        PoolWord(ar="كِتَاب", en="book"),
        PoolWord(ar="طَبْعَة", en="edition"),
        PoolWord(ar="ثَمَن", en="price"),
        PoolWord(ar="بَائِع", en="seller"),
    )


@pytest.mark.parametrize("known", ["كتاب", "كِتَاب"], ids=["cleaned", "with_vowels"])
def test_known_words_are_not_picked_as_new(known: str) -> None:
    picked = pick_new_words(_pool(), [known])
    assert [word.ar for word in picked] == ["طَبْعَة", "ثَمَن", "بَائِع"]


def test_pick_keeps_pool_order_and_stops_at_three() -> None:
    picked = pick_new_words(_pool(), [])
    assert [word.en for word in picked] == ["book", "edition", "price"]


def test_learner_who_knows_most_of_the_pool_gets_fewer_than_two() -> None:
    picked = pick_new_words(_pool(), ["كتاب", "طبعة", "ثمن"])
    assert [word.ar for word in picked] == ["بَائِع"]

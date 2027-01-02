"""Load and validate a scene seed (product spec: Pick a POV, scene words).

A seed is the scene's recipe card: where you are, and the words that fit
that setting. It is not a script, and it does not hold the goal. The goal
is chosen later, after the talk starts. `pick_new_words` then chooses this
learner's new words from the pool. Like the config, a broken seed is
refused on load with a clear error.
"""

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator

from talk_engine.normalize import normalize

# Enough for a full pick of 3 when the learner knows none of the pool.
# A learner who knows some of these words can get fewer.
_MIN_POOL_WORDS = 3
# A safety cap chosen by judgment, not research: a scene menu, not a dictionary.
_MAX_POOL_WORDS = 12
# product spec §6: 2–3 new words.
_MAX_NEW_WORDS = 3


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _has_arabic_letter(value: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" for ch in value)


# One shared type, so no text field can be left without the blank check.
NonBlank = Annotated[str, AfterValidator(_not_blank)]


class PoolWord(BaseModel):
    """One word that can appear in this scene, with its English form."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    ar: NonBlank
    en: NonBlank

    @field_validator("ar")
    @classmethod
    def _arabic_survives_cleaning(cls, value: str) -> str:
        form = normalize(value)
        if not form or not _has_arabic_letter(form):
            raise ValueError(f"ar {value!r} is not an Arabic word")
        return value


class Seed(BaseModel):
    """One scene card, checked on load."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: NonBlank
    id: NonBlank
    place: NonBlank
    word_pool: tuple[PoolWord, ...] = Field(
        min_length=_MIN_POOL_WORDS, max_length=_MAX_POOL_WORDS
    )

    @field_validator("version")
    @classmethod
    def _version_is_three_numbers(cls, value: str) -> str:
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value):
            raise ValueError(f"version {value!r} must look like 0.1.0")
        return value

    @field_validator("word_pool")
    @classmethod
    def _pool_words_are_distinct(
        cls, words: tuple[PoolWord, ...]
    ) -> tuple[PoolWord, ...]:
        arabic: list[str] = []
        english: list[str] = []
        for word in words:
            ar = normalize(word.ar)
            en = word.en.strip().lower()
            if ar in arabic:
                raise ValueError(f"duplicate Arabic word {word.ar!r}")
            if en in english:
                raise ValueError(f"duplicate English form {word.en!r}")
            arabic.append(ar)
            english.append(en)
        return words


def pick_new_words(
    pool: tuple[PoolWord, ...], known_words: Iterable[str]
) -> tuple[PoolWord, ...]:
    """Return up to 3 pool words this learner does not already know.

    Known words are compared after cleaning, so كِتَاب and كتاب count as the
    same word. Pool order is kept, so the same inputs always give the same
    pick. A learner who already knows most of the pool gets fewer than 2.
    """
    known = {normalize(word) for word in known_words if normalize(word)}
    chosen: list[PoolWord] = []
    for word in pool:
        if normalize(word.ar) in known:
            continue
        chosen.append(word)
        if len(chosen) == _MAX_NEW_WORDS:
            break
    return tuple(chosen)


def load_seed(path: Path) -> Seed:
    """Read and validate the seed at `path`. Raises ValueError naming the file."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as err:
        raise ValueError(f"seed file not found: {path}") from err
    except (OSError, UnicodeDecodeError) as err:
        raise ValueError(f"cannot read seed file {path}: {err}") from err
    try:
        return Seed.model_validate_json(text)
    except ValueError as err:
        raise ValueError(f"invalid seed {path}:\n{err}") from err

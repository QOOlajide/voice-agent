"""The rescue ladder's state (decision 17; engine spec: The rescue ladder, Step-down).

This slice holds only the state. How it changes, `transition(state, event)`,
comes next.
"""

from enum import IntEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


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

    @model_validator(mode="after")
    def _no_term_outside_a_rescue(self) -> Self:
        if self.step is LadderStep.NOT_RESCUING and self.term is not None:
            raise ValueError("a term is only kept during a rescue")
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


class LearnerStillStuck(BaseModel):
    """An answer during a rescue that did not communicate (needs the judge)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class SaidNothing(BaseModel):
    """The text says nothing once cleaned (decision 14)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


LadderEvent = LearnerStuck | LearnerAnswered | LearnerStillStuck | SaidNothing

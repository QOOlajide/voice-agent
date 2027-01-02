# Implementation note: bookshop seed

Date: 2026-12-31
Slice: first scene card and loader
Decision: `docs/decisions/0022-seed-is-a-word-pool.md`

## Why

The product spec forms the goal after the talk starts. New words depend on
what this learner already knows. The seed therefore stores only the scene:
where you are, and the words that fit that setting.

## Pseudocode

```
load_seed(path):
  read the JSON
  if the file is missing or the card fails a check:
    stop, name the file and the reason
  return the locked card

card:
  version, id, place, word_pool (3–12 words)
  each word: Arabic + English
  refuse blanks, non-Arabic, duplicate Arabic after cleaning,
  duplicate English forms, unknown fields

pick_new_words(pool, known_words):
  skip pool words whose cleaned Arabic is in known_words
  keep pool order
  stop at 3
```

## Files

- `engine/seeds/bookshop.seed.json`
- `engine/src/talk_engine/seed.py` (`load_seed`, `pick_new_words`)
- `engine/tests/test_seed.py`
- `engine/config/engine.config.json` (`scene_minutes`)
- `engine/src/talk_engine/config.py`

## Test results

Run from `engine/` on 2026-12-31:

```bash
uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest -q
```

```
All checks passed!
15 files already formatted
0 errors, 0 warnings, 0 informations
247 passed in 0.11s
```

`tests/test_seed.py` covers a good card, missing fields, a short or long
pool, a non-Arabic word, a blank English form, duplicates, and picking new
words around what the learner already knows.

## Learning points

- A check belongs at the moment the fact exists. The goal is not known at
  seed load, so the seed must not pretend it is.
- Cleaning means normalize first, then compare. `كتاب` and `كِتَاب` are the
  same word.
- Passing tests only cover cases someone wrote down. Review found blank ids
  and `"required": "yes"` before those fields left the seed.

## Follow-up fixes (2027-01-01)

Only a missing file says "not found"; other read failures give the real
reason. `version` must look like `0.1.0`. Picker tests build their own pool
and include a known word with vowel marks. The same checks passed with
`253 passed in 0.11s`.

## Still open

- Form the goal, then fit the picked words to that goal.
- Add 2–3 recent recycled words once the word bank exists.
- Check the shown English goal against the chosen words' English forms.

# 22. A seed holds the scene's word pool; the goal and new words wait until the talk starts

Date: 2026-12-31
Status: Accepted

## Context

`productSpec.md` is the product source of truth. It says the goal is "fixed
from the learner's first real choice, within 2–3 turns" and that "Khālid
proposes a goal from the talk so far, and the engine checks that it fits the
learner's level and words." New words are "limited to the scene's target
words: 2–3 new plus 2–3 recent ones recycled." Onboarding sets the word bank.

The first seed draft stored a fixed goal, required/optional steps, and exactly
2–3 `new_words`. That treated the goal and the teaching words as known before
the learner spoke. Decision 16 still holds that a scene is a scenario and that
goals and target words are different things. This record changes only what the
seed file itself stores.

## Decision

1. A seed is a scene card: `id`, `place`, and `word_pool`.
2. Each pool word has Arabic (`ar`) and an English form (`en`). The English
   form is for the later check that the shown goal does not leak a target word.
3. The pool is the menu of words that fit the setting. It is not this
   learner's 2–3 new words.
4. The goal, its steps, and this learner's 2–3 new words are chosen after the
   goal forms. Those checks do not belong on seed load.
5. Scene length lives in `engine.config.json` as `scene_minutes` (10,
   experimental), because every scene shares it.
6. A broken seed is refused on load. A missing file says it was not found.
   Any other read failure says the file cannot be read and gives the reason.
   A bad card names the file and the reason.
7. The seed has a `version`, like the config, so a later session can record
   which card it used. It must be three numbers, such as `0.1.0`.
8. The pool has at least 3 words and at most 12.
9. `pick_new_words(pool, known_words)` returns up to 3 pool words this
   learner does not know, in pool order. Known words are compared after
   cleaning. Goal-fit and recycled recent words wait for those later slices.

## Consequences

- The matcher can later read Arabic forms from the pool.
- The picker can run with a typed list of known words before onboarding exists.
- Goal-fit and 2–3 recycled recent words are not in this slice.
- The English-form leak check waits for the goal slice.
- Decision 16's "one goal per scene, made of steps" still describes a formed
  goal. It no longer describes the seed file.

# KalamAI — Conversation Mode Product Spec

## 1. Onboarding

A short check of level, books studied, and known words sets the starting level and the word bank (new / rusty / known). *(Decision 16)*

## 2. Pick a POV

Generic, realistic moments (walking home from the mosque, visiting a bookshop), so the learner can steer wherever feels comfortable.

## 3. The scene opens, first person

You don't see yourself. Khālid is there (faceless: torso and hands), plus the world around you.

- ✅ **Visuals:** mostly-still pictures with small animations.
- Everything is ready before the microphone turns on.

## 4. The learner steers; the goal forms

- ✅ **When:** fixed from the learner's first real choice, within 2–3 turns. Experimental.
- ✅ **Who:** Khālid proposes a goal from the talk so far, and the engine checks that it fits the learner's level and words. The goal is made of steps, each required or optional.
- ✅ **A quiet learner:** Khālid waits longer than feels natural, points at something in the scene ("انظر إلى ذلك الرجل…"), and if there's still nothing, asks an easy either/or question ("مسجد أم بيت؟"). The goal forms from what they pick.
- ✅ **Showing the goal:** shown in English once it forms, worded **without the target words** ("Get the book you want", not "Buy the second edition"). If the learner struggles enough for the goal to shrink, it softly blurs away, or moves behind a "goal" button reading "to be decided". Experimental.

## 5. The scene follows the conversation

- ✅ **A new background for each goal step:** street → shop door → counter, switched as each step is reached. Khālid fills the moment while the next picture is prepared.
- ✅ **Zoom in on whatever the talk turns to:** the man walking past, his shoes, the book on the counter.
- ✅ **Only what's in the scene is shown.** New topics are talked about, but no new pictures appear.
- Never backbiting, even when someone in the scene becomes the topic.

## 6. Khālid has free rein, within the learner's level

He innovates and takes the talk anywhere. Invisibly, the level check keeps his lines at ≥ 95% words the learner knows (stricter at higher step-down), and new words are limited to the scene's target words: 2–3 new plus 2–3 recent ones recycled.

## 7. Helping the learner advance (the "offense")

- ✅ **Praise:** natural reactions like a friend ("ما شاء الله!", "صحيح!"), now and then, never every turn.
- ✅ **Recasts, not corrections:** slips are fixed by Khālid re-saying the sentence correctly inside his reply.
- ✅ **Small gaps are let go:** "لا بأس" for words that don't matter to the goal.
- ✅ **Retrieving a word:** allow sufficient time for independent retrieval. If the learner remains stuck, provide a minimal hint, such as the first sound, and allow another attempt.
- ✅ **Building on a short answer:** extend the answer or ask a follow-up, depending on the learner's level and the conversational goal. A short but sufficient answer does not always require expansion.
- ✅ **Pushing a learner who's doing well:** gradually increase difficulty within the learner's proficiency level and the current conversational goal. Do not introduce unnecessary complexity.
- ✅ **Context loss:** restore the learner's train of thought without supplying their intended answer.
- ✅ **Productive elicitation:** deliberately create opportunities for the learner to retrieve previously encountered vocabulary and construct sentences independently. Reintroduce words naturally in different conversational contexts rather than relying exclusively on immediate repetition or learner-initiated requests for assistance.
- ✅ **Minimum necessary assistance:** hesitation alone does not justify intervention. Preserve opportunities for independent thinking, retrieval, and sentence construction.

The aim is not merely to help the learner speak during the current conversation, but to develop their ability to speak independently in future conversations.

## 8. When they're truly lost: the ladder

✅ *(Built and tested)*

1. The cue comes first: the scene shows it, by zooming in or highlighting a prop.
2. Then repeat → explain → English word → starter.
3. If explaining fails, the ladder restarts once, with a fill-in-the-blank prompt as rung 3.
4. If everything fails, the fallback.
5. A concept check follows a rescue that worked.

Behind it, step-down eases the conversation, and the last resort shrinks the goal, then ends gently.

The aim: the visuals are so good that the ladder rarely goes past rung 1.

## 9. The scene ends

- ✅ **Duration:** 10 minutes is the initial target. Experimental.
- The scene ends when the goal is reached or the target duration is reached.
- Khālid wraps up naturally without abruptly interrupting the learner.
- An "End scene" button allows the learner to finish early.

## 10. The summary

It's built only from what happened:

- Words rescued, and which rung they needed.
- Words retrieved independently after hesitation.
- Words retrieved with hints.
- Words used without prompting.
- Recasts.
- Slips.
- Unresolved words, queued to come back.

The word bank updates accordingly. Independent production and assisted retrieval inform future productive elicitation.

The summary is encouraging, never a list of mistakes.

## 11. Come back tomorrow

- ✅ **Daily limit:** one session per day, as an experiment, so the learner leaves wanting more.
- Recent words return in subsequent scenes in different contexts, creating opportunities for independent retrieval and production.
- Step-down history quietly adjusts the starting level.

---

## Product decision status

All previously outstanding product decisions have been resolved.

The following decisions remain experimental and subject to validation:

- Goal formation within 2–3 turns.
- Goal visibility and presentation when the goal shrinks.
- The 10-minute session target.
- The one-session-per-day limit.

## Core product principle

KalamAI should not merely rescue learners when they struggle. It should deliberately create conversational opportunities that develop their ability to retrieve vocabulary, construct sentences, and initiate communication independently, while gradually reducing their dependence on assistance.

The rescue ladder is a support mechanism, not the entire learning strategy.
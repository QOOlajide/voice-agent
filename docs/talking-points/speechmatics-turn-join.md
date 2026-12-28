# Talking point: joining one Speechmatics turn

Date: 2026-12-28. Decision 20. Written to revisit and explain in interviews.

## The short version

Speechmatics does not hand us one finished sentence per learner turn. It
sends pieces. I collect the locked pieces, wait until the service says the
turn ended, then join them into one line. I turned speaker labels off
because the spike only hears the microphone.

## What the service actually sends

A **partial** (`AddPartialSegment`) is a live guess. Each new one replaces
the last. Speechmatics: never concatenate partials.

A **final** (`AddSegment`) is locked text. It will not change. One turn can
produce several finals, because a segment also ends on a speaker change.

**`EndOfTurn`** means the speaker finished. It arrives after the last final.
It carries only `end_time`, not the words. We saw that in a live run.

`client.transcript` is the SDK's join of **the whole session**, not one
turn. A live run showed it growing: `Yo. What's good? How are you? ...`

## Why I coded it this way

1. **Own buffer, not the SDK list.** `client.segments` keeps every final
   since the session started. Filtering that list by time would depend on
   SDK internals. A list we fill and empty is easy to test with fakes.

2. **Partials never enter the buffer.** They are for display. The engine
   must not act on a guess that can still change.

3. **Join on `EndOfTurn`, then clear.** The turn boundary is the service's
   message, not a speaker label and not punctuation. Clearing stops the
   next turn from repeating the previous text.

4. **Join with a space.** Agent STT already returns whole segments, often
   with punctuation. A space between two finished pieces is enough for the
   spike. The language pack's `word_delimiter` is for joining words; we
   have not printed `ar_en`'s live value yet.

5. **Diarization off.** Labels such as S1 and S2 mean "who the model thinks
   spoke," not "learner" versus "Khālid." In this spike Khālid is silent.
   One person was split across labels. Joining every speaker would mix two
   people later; joining one label now would drop text when the label
   flips. With labels off, every final is the learner.

6. **`.get()` on message fields.** The SDK catches a crash in our handler
   and only logs a warning, so a missing field would drop the turn
   silently.

7. **Three tests, not ten.** The owner cut tests that restated `" ".join`
   or the print format. Remaining: two finals join, partials stay out, the
   next turn starts empty.

## What I would say in an interview

"The hard part was not calling the API. It was deciding what one user
utterance is. The vendor gives you fragments and a turn-end signal with no
text. I treated partials as UI, finals as facts, and `EndOfTurn` as the
commit point. I also refused to trust speaker IDs until there were really
two voices in the audio."

## What this does not solve

- A learner who pauses mid-sentence may still be cut off at 0.2 s of
  silence (`min_turn_silence`, still experimental).
- Total silence never opens a turn: `StartOfTurn` fires on the first word.
- Echo of Khālid from the speakers is a later voice-pipeline problem.

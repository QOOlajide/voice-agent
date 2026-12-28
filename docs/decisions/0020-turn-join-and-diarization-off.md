# 20. Join one learner turn; turn diarization off in the spike

Date: 2026-12-28
Status: Accepted for the spike only.

## Context

Decision 19 streams the microphone to Speechmatics Agent STT and prints raw
events. Live runs showed that `EndOfTurn` carries only `end_time`, not the
turn text. One turn can contain several `AddSegment` messages. With
diarization on, one voice was labelled S1, S2 and UU. The spike hears only
the microphone: Khālid is not speaking yet. The engine needs one text per
learner turn.

Speechmatics: "To reconstruct everything one speaker said, join the
segments for that speaker between `StartOfTurn` and `EndOfTurn`."
(`https://docs.speechmatics.com/speech-to-text/agent-stt/segmentation`)
`EndOfTurn` "arrives after the final `AddSegment`."
(`https://docs.speechmatics.com/speech-to-text/agent-stt/turn-detection`)

## Decision

- Keep our own buffer of final segment texts. Do not use `client.transcript`
  or `client.segments`: those hold the whole session.
- Ignore partials. Speechmatics: each partial replaces the last; never
  concatenate them.
- On `EndOfTurn`, print `turn:` plus the finals joined with a space, then
  clear the buffer.
- Set `diarization` to `"none"` for this spike, so every final is treated
  as the learner.
- Test only the three join facts: two finals join, partials stay out, the
  next turn starts empty.

## Consequences

- The matcher, later, can read one `turn:` line instead of several `final:`
  lines.
- We cannot tell the learner from a bystander or a TV.
- When Khālid speaks through the speakers, echo cancellation is the later
  tool, not joining by speaker label.
- `min_turn_silence` is still experimental.
- This does not choose Speechmatics as the production transcriber.

# Plan: finish the Speechmatics spike

Goal: know exactly what text and timing the engine will receive for one
learner turn. Then stop the spike and move to the seed (decision 15, step 3).

- [x] 1. Join one turn into one text
- [x] 2. Decide diarization (speaker labels): off for the spike; only the mic is live
- [ ] 3. Test `min_turn_silence` on hesitant speech
- [x] 4. Record and commit: decision 20 and `docs/talking-points/speechmatics-turn-join.md`

Each step: what it needs, the owner's decisions, how it can break, sources.
"Rec." is a recommendation; the owner decides.

---

## 1. Join one turn into one text

**Needs:** collect each `AddSegment` text; on `EndOfTurn`, print one
`turn: ...` line with the joined text, then clear. A pure function for the
join, kept apart from the handlers, with offline tests.

**Decisions**

- Our own buffer, or the SDK's `client.segments` filtered by time?
  Rec. own buffer: pure and testable; cost: repeats state the SDK keeps.
- Separator: a space, or the language pack's `word_delimiter`? Rec. space;
  check the real delimiter in one live run.
- Clear the buffer on `EndOfTurn` only, or also on `StartOfTurn`? Rec.
  `EndOfTurn` only: never drops text; cost: a missing `EndOfTurn` would merge
  two turns.
- Per speaker or all speakers? Depends on step 2.

**How it can break → plan**

| Case | Plan |
|---|---|
| Several finals in one turn (seen live at 38.66s) | join them; test |
| A final with empty or padded text | strip; skip empty (the SDK does the same); test |
| No final before `EndOfTurn` | print `turn: ` (empty); the engine's `said_nothing()` handles it; test |
| Session ends mid-turn (Ctrl+C, network, `Error`) | no `EndOfTurn` → text lost; accept for the spike, or flush on exit |
| A message missing a field | the SDK catches handler errors and only logs a warning (`rt/_events.py`), so the turn is lost silently; use `.get()`; test |
| Arabic and English in one line | the string is correct; the terminal may display it out of order |
| Two handlers at once | not possible: the SDK calls handlers one at a time, in order (`emit`) |

**Sources**

- Speechmatics, [Segmentation](https://docs.speechmatics.com/speech-to-text/agent-stt/segmentation):
  "join the segments for that speaker between `StartOfTurn` and `EndOfTurn`."
- Speechmatics, [Turn detection](https://docs.speechmatics.com/speech-to-text/agent-stt/turn-detection):
  `EndOfTurn` arrives "after the final `AddSegment`".
- Deepgram, [Endpointing and interim results](https://developers.deepgram.com/docs/understand-endpointing-interim-results):
  same pattern, "concatenate `is_final: true` responses until `speech_final: true`".
- Pipecat's [Speechmatics service](https://reference-server.pipecat.ai/en/latest/_modules/pipecat/services/speechmatics/stt.html)
  also sends one frame per `AddSegment` and leaves the join to the next stage.
- SDK source `_transcript.py`: `client.transcript` joins the whole session,
  not one turn.

---

## 2. Decide diarization

**Needs:** one config choice and one live run.

**Options**

- a. Off (`"none"`, the default): no speaker labels; join the whole turn.
- b. On, and join every speaker in the turn.
- c. On, tuned: `max_speakers: 2`, `prefer_current_speaker: true`.

Rec. a for the spike: one learner, and a live run split one voice into S1/S2.
Cost: we cannot tell the learner from a bystander or a TV.

**How it can break → plan**

| Case | Plan |
|---|---|
| One person labelled S1 and S2 (seen) | option a removes it |
| `speaker` missing even when on | the docs say "present only when diarization attributed one"; use `.get()` |
| Khālid's voice from the speakers heard by the mic | later, in the voice step: echo cancellation, not diarization |
| A second real person talks | out of scope for the spike; note it |

**Sources**

- Speechmatics, [Segmentation, speaker labels](https://docs.speechmatics.com/speech-to-text/agent-stt/segmentation)
  (S1/S2, `speaker_sensitivity`, `max_speakers`, `prefer_current_speaker`).
- MDN, [`echoCancellation`](https://developer.mozilla.org/en-US/docs/Web/API/MediaStreamTrack/getSettings#echocancellation):
  "negates the sound produced by the speakers from being included in the
  microphone's generated input track" (for the later browser step).

---

## 3. Test `min_turn_silence` on hesitant speech

**Needs:** one constant in the spike; read the same hesitant sentences
(Arabic, with mid-sentence pauses) at a few values; count how often one
sentence is split into two turns, and note the delay.

**Decision:** which values to try, and which to keep. Rec. 0.2 (default),
0.6, 1.0. Cost per the docs: "every turn ends that much later".

**What the research says**

- Native speakers answer after ~200 ms on average (+208 ms across 10
  languages): [Stivers et al. 2009, PNAS](https://www.pnas.org/doi/10.1073/pnas.0903616106).
  The 0.2 s default is native-speed.
- Learner fluency research counts silences over 250–300 ms as hesitation
  pauses: [de Jong & Bosker 2013](https://www.isca-archive.org/diss_2013/jong13_diss.pdf).
  So learners pause longer than 0.2 s mid-sentence, often.
- Deepgram recommends 300–500 ms "for conversations where speakers pause
  mid-thought".
- Pipecat also uses 0.2 s of silence, but only as a signal: a separate step
  (a turn model, or a 0.8 s timeout) decides the turn ended
  ([User turn strategies](https://docs.pipecat.ai/api-reference/server/utilities/turn-management/user-turn-strategies)).
  In Speechmatics' `vad` mode, the silence *is* the decision.

**How it can break → plan**

| Case | Plan |
|---|---|
| Learner pauses mid-sentence; turn closes early | measured in this step |
| Wait too long; Khālid feels slow | note the delay; decision 5 tracks end-of-turn latency |
| Learner says nothing at all | no turn is ever opened (`StartOfTurn` fires on the first word), so the engine never gets a "said nothing" turn; needs our own timer later. Record it |
| Only "uhh" | unknown whether Agent STT keeps fillers (`remove_disfluencies` exists); check in the live run |
| Value out of range | the service rejects outside 0.2–3, and in `external` mode |

**Sources:** Speechmatics, [Turn detection](https://docs.speechmatics.com/speech-to-text/agent-stt/turn-detection); the three above.

---

## 4. Record and commit

**Needs:** decision 20 (join, diarization, silence results); journal entry
and tests table; `CLAUDE.md` "Where we are"; run the checks; owner
approves; commit on `spike/speechmatics-stt`.

**How it can break → plan**

| Case | Plan |
|---|---|
| The API key gets committed | `.env` is ignored (`.gitignore` line 6, `.env*`), checked |
| Check line fails on an old pyright error (`LadderRules` import in `test_config.py`) | fix in its own commit, or note it; owner decides |
| Two plans disagree (this file and `talking-points/speechmatics-spike-next.md`) | keep this one for the spike; mark the other as superseded |
| `.cursorignore` untracked | owner decides whether to commit it |
| Tests need the Speechmatics SDK | they do not: the SDK is imported inside `main()` only |

**Sources:** [Nygard, Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions);
[XP spike solution](http://www.extremeprogramming.org/rules/spike.html):
"Build the spike to only addresses the problem under examination ... expect
to throw it away."

---

## Already handled

- Microphone fails to start → no connection (test).
- Streaming stops cleanly on cancel (test).
- Bad API key → "Not Authorized"; key loaded from `.env` with `--env-file`.
- Region: global endpoint.

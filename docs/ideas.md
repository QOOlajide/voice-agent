# Ideas backlog

Ideas worth keeping, not yet decided. Each moves to `docs/decisions/` when chosen.

## 1. Insights after a conversation (from Talkpal)
Talkpal does real-time conversations but gives no insights or record of what the
learner said, and it was unclear how to end a call. Already covered by the spec:
the post-scene summary and word bank, and an "End scene" button on the live
scene. The live scene stays text-free on purpose ("scaffolding is spoken, not
shown"). Talk's differentiator: difficulty that adapts (rescue ladder,
step-down).

## 2. Scene visuals as contextual clues (under discussion)
Scenes are a core part of the pitch: images that also act as clues. Spec: images
generated once per seed and stored, faceless, human-reviewed; the `cue` event
shows a prop over the scene (rescue rung 1). Options raised: AI-generated images,
or Unsplash photos that change as the conversation progresses (many contain
faces, so filtering is needed); highlighting the important part of the scene.

### 2d. Truly faceless visuals: what can guarantee it
No AI image model or API guarantees zero faces; they lower the chance. Faces
can also appear where cropping a person's head does not help: a poster on a
bookshop wall, a picture on a book cover, a face printed on a shirt. A 100%
guarantee only comes from building images so faces are impossible:

| Approach | Why it's truly faceless | Trade-off |
|---|---|---|
| **3D scenes with headless figures** (mannequin-style hands and torsos, a fixed camera framed below the neck) | the model contains no head geometry, and the camera can't see one | needs 3D assets and some modelling work, but is fully reusable |
| **Drawn or vector illustration**, made by you or a designer | a person drew every line | slower to make new scenes |
| **Khālid as an abstract shape**, like the **orb** the spec already chose ("Khālid's presence as an animated orb") | there's no body to draw a face on | less "human" body language |
| **Human review** of every image | a person checks before it's used | slow for on-demand scenes |

Candidate mix if 100% matters: guaranteed-faceless pieces for everything
human (headless 3D or drawn hands and torsos, made once and reused), and AI
generation only for backgrounds and props, checked by a face detector for
stray faces such as posters. (Owner's current choice for on-demand scenes:
depth maps cropped at collarbone and wrists + an automatic face detector,
no human review; "very likely" faceless, not guaranteed.)

## 3. Facial cues for "stuck" detection (parked)
Faces carry real signals, but software reading a face without context is
unreliable (a squint can mean confusion, concentration, glare or needing
glasses). Also: the spec is voice-only and faceless; the EU AI Act restricts
emotion recognition in education settings (Article 5). Revisit only with:
opt-in camera and clear consent; processing on the device; used as a hint
combined with voice signals (hesitation, stuck phrases), never alone; and a test
showing it catches stuck moments that voice misses.

### 2a. "Live" scenes: the vision and the research to do (parked)
Vision: the scene feels live; when the learner is stuck on "book", Khālid's
hands hold the book up. Faceless hands fit the spec. Two ways to build it:
generated during the conversation (unique, but seconds of delay and no face
check) or prepared once per prop and played instantly on the `cue` event (the
spec's choice: "nothing is generated during a conversation").

Research before deciding (M2 spike / M4):
- **Praktika:** the closest product; streams audio so the avatar's mouth matches
  the speech. Note the spec chose faceless partly to avoid uncanny lip-sync.
- **Talkpal:** its call mode lets you just call and talk freely.
- Audio-to-visual latency; cost of generating images; how others generate
  faceless images reliably; faceless asset sources (e.g. CGTrader).

### 2b. Focus on what the learner can do; the teacher lets small gaps go (adopted for new words mid-ladder: decision 17, item 26)
Turning every mistake into a learning moment, even a discreet one, can feel
overwhelming, and the learner already gets feedback in the summary. Idea:
Khālid focuses on what the learner does understand. When the learner doesn't
understand something that is not pivotal, Khālid, the teacher, says
"لا بأس إن شاء الله" and carries on; he only works on the gap when it blocks
the goal (decision 16: goals made of steps). Only the teacher can truly judge
whether a gap is pivotal for the conversation.

Fits the spec's direction ("Help escalates only as far as needed";
"explicit contrast only on repeated slips"). To decide later: how Khālid's
judgement fits with the engine's control (e.g. he reports "gap not pivotal"
the way he reports a step, and the engine records it, like the hybrid in
decision 16).

### 2c. Tone and vocal cues (open question, raise during the voice part)
The cascaded pipeline (speech → text → LLM → text → speech) drops the
learner's tone: Khālid sees words, not whether the learner is joking,
frustrated, unsure or confident. That is the trade made so the engine can
check Khālid's line before the learner hears it (speech-to-speech models
hear tone directly; see OpenAI "Hello GPT-4o" and the Moshi paper,
arXiv 2410.00037).

Directions to research, not decided:
1. **Tone classifier (owner's priority):** a model listening to the same
   audio, outputting a label ("unsure", "laughing"…) that the engine passes
   to Khālid in the directive. "Unsure" vs "confident" matters most for a
   tutor: it should change how much the ladder helps.
2. **Timing signals:** pauses, restarts, slow speech, from word timestamps.
3. **Expressive voice for Khālid:** TTS that can sound encouraging or laugh.
4. **Speech-to-speech:** already in the spec's "Later" list.

Claude: bring this up whenever the work touches the voice pipeline, the
ladder's inputs or the directive.

## 4. One session a day, and monetizing by sessions (idea to consider)
Limit learners to **one session a day** at first. Reasons (owner): a good
session makes people want to come back the next day, and one a day does not
overwhelm them. Start as an experiment, not a fixed rule.

Monetization idea: free sessions per day, with paid access to more.

Caution from the owner's own experience: a system-design app the owner
liked asked for payment to continue even on a pro subscription. It worked
as a hook, but it also pushed the owner to look for a resource that does
not make them wait for knowledge. A limit can drive return visits or drive
people away; measure which.

Already in the spec (security section): "Per-user limits on sessions per
day" (there, to cap cost). To decide later: the number of free sessions,
what a paid tier unlocks, and how to measure whether the limit helps
retention (decision 5's headline metrics).

## 5. Recycling recent words across scenes (idea to consider)
Learning many new words at once is overwhelming. The owner learns best from
repeated exposure: meeting the same words again in different clips, in
different contexts, until they stick. KalamAI should do the same, which also
helps retention (familiar words make sessions feel easier).

Already in the design: 3–5 new words per scene (product spec), the level
check keeps Khālid at ≥ 95% known or rusty words, struggled words "return in
later scenes", and a word bank per learner (known, rusty, new).

What this adds: new words come back on purpose, even ones the learner got
right, in a different scene, until truly known. Each scene's target words
become a mix:

    2–3 NEW words (from the seed)
  + 2–3 RECENT words (met in earlier scenes, now in a new context)

- The seed keeps its own new words; at scene start the engine adds recent
  words from the word bank (the same moment decision 16 computes "the seed's
  words minus what this learner knows").
- The word bank counts encounters per word; a word becomes "known" only
  after several encounters, not one success.
- With on-demand scenes (decision 18), the generator can pick a scene where
  the recent words fit naturally.

First step: research how many encounters a word needs to stick (vocabulary
research by Webb and Nation is often cited for figures around 10 or more;
not yet verified), then set the mix and the "known" threshold.

## 6. Transcriber research: Speechmatics (for the voice spike)
Found by search (2026-12-01); vendor claims unless marked; not yet tested.

- **Arabic + English in one model:** a bilingual pack, `{"language": "ar_en"}`,
  announced 2026-02-25; a March 2026 model "handles Arabic dialects and
  English simultaneously" (code-switching). Vendor: sub-second latency,
  same model for streaming and batch. A rival (Soniox) claims it struggles
  with accents and code-switching (marketing; unverified).
- **Fillers are kept and tagged:** disfluency tagging is on by default
  (`"remove_disfluencies": false`), and the docs list **Arabic** among the
  supported languages. Speechmatics itself says to test a language with
  representative audio. Useful for decision 14: a filler-only turn can be
  told apart, and fillers kept out of `english_parts`.
- **Per-word language label: not documented.** The owner's pasted example
  shows `"language": "en"` on a word, but no doc found confirms it for
  `ar_en`. Speechmatics' own code-switching evaluation identifies the
  language "from character sets", which suggests English comes out in
  Latin letters in the bilingual pack; if so, script alone could fill
  `english_parts` (Deepgram in Arabic mode wrote English in Arabic letters).
- **Per-word timing and speaker labels:** confirmed (start and end time per
  word): timing signals for hesitation (decision 11) and tone (2c).
- **Pipecat support:** `SpeechmaticsSTTService` (`pipecat-ai[speechmatics]`),
  placed after the transport input; turn detection can be external (Smart
  Turn) or Speechmatics' own VAD. Regions EU1, EU2 (default), US1
  (enterprise only).

To test in the spike, with the owner's own recordings: does `ar_en` write
English in Latin letters? Are "امم" / "يعني" tagged as disfluencies? Accuracy
on non-native Arabic vs Deepgram `multi`.

Sources: speechmatics.com/company/articles-and-news/arabic-english-bilingual-speech-to-text ·
speechmatics.featurebase.app/changelog/20260225-realtime-saas ·
docs.speechmatics.com/features/word-tagging ·
speechmatics.com/company/articles-and-news/melia-code-switching-arabic-mandarin-tamil ·
docs.pipecat.ai/api-reference/server/services/stt/speechmatics

**Also a candidate: Soniox** (owner's earlier pick; ballparked, not researched).
Its own docs describe a per-token `language` field
(soniox.com/speech-to-text/features/language-detection), which is exactly
what `english_parts` needs. Compare all three in the spike.

### Detection tests to write when the English detector exists

Deferred on purpose (decision 17, item 19): the detector is built after the
voice spike chooses a transcriber.

| Learner says | Expected `english_parts` | Guards against |
|---|---|---|
| أريد الطبعة الثانية | `()` | false alarms on pure Arabic |
| أريد the second edition | `("the second edition",)` | missing a mix |
| the second one | `("the second one",)` | missing all-English |
| ريبيت بليز (English in Arabic letters) | flagged as English | the case seen in Deepgram's Arabic mode |
| um… الطبعة الثانية | `()` | an English filler counted as English |
| كمبيوتر (a loanword) | `()` | a loanword counted as English |

## 7. Adapting the rung order to each learner (idea, later)

The owner's idea (2026-12-02): start with the spec's fixed rung order, then
let the order adapt to what each learner usually responds to, for example
through Pipecat Flows choosing the next step, or a component that learns
from past rescues. Decision 17, item 20 keeps the order as config data that
`transition` reads, so this needs no rewrite of `transition`.

Research so far:
- Prihar et al. compared a Thompson Sampling bandit with random choice of
  help: it was "only slightly more capable of selecting helpful support than
  randomly selecting" (see arXiv 1310.3174 and related work).
- Schmucker et al. 2025 (arXiv 2508.00270): over 43,000 help actions, the
  best policy depends on the outcome measured (next answer right vs. the
  whole session).
- No consensus that one hint type is best for everyone.

Needs before trying it: logged rescues (which rung ended each rescue), enough
learners, and a clear outcome to optimise.

## 8. Step-down as a signal of level mismatch (idea, to measure)

The owner's point (2026-12-11): step-down measures two things. Inside a
scene it says the learner is struggling right now; across many scenes it
can mean **our** level is wrong: the starting level from onboarding is too
high, the seed's words are too hard, or Khālid's lines are above the
learner even after the level check (engine ②, `check_line`).

- Log every step-down change as an event (the event log is planned,
  decision 17, item 9).
- Measure, e.g. turns spent at step-down 1–2 per scene, or step-down
  rising in a scene's first few turns. High for many learners in one seed:
  the seed is too hard. High for one learner in every scene: their starting
  level is wrong.
- Feed it back into the learner's level (decision 16, item 10: level is
  refined "from how they actually speak in scenes"; the spec does not yet
  do this). Simple version: start the next scene at the step-down the
  learner ended the last one on.
- Step-down is never held against the learner: it is used to pick a
  better starting level, not to grade.

## 9. Shrink the goal before simplifying the language (idea, later)

The owner's idea (2026-12-11): today's order (decision 17, item 7) is
simpler language first (step-down 1, then 2), and only then a smaller goal
(required steps only), then a gentle end. Reversing part of it, shrinking
the goal first, may protect confidence: the learner finishes a smaller goal
in near-normal Arabic and feels capable, instead of meeting yes/no
questions on a goal that still looks large, which may feel like "this
isn't for me" and hurt retention. Not changed now (the ladder is nearly
finished); to test once real sessions exist, e.g. by comparing retention
or scene completion between the two orders.


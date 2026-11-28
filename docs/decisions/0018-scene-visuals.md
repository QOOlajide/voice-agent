# 18. Scene visuals: on-demand faceless scenes on a layered web stage

Date: 2026-11-29
Status: Accepted (design); built after the ladder, seed and voice skeleton (decision 15)

## Context

Scenes are part of the product's teaching: when a learner is stuck on a
noun or verb, the stage shows it (a prop, a gesture) before any English.
The spec says images are "generated once per seed and stored", "faceless",
"human-reviewed", and "nothing is generated during a conversation"; the
rescue ladder's rung 1 makes the engine "emit a `cue` client event with a
seed prop id". The owner brought a visual-layer specification from another
AI; its conflicts with earlier decisions were put to the owner one by one.

## Decision

**Architecture (from the visual-layer spec):**
1. **Scene manifest:** before the call, a JSON list of the scene's assets
   (background, Khālid's faceless torso poses, props, first-person hands),
   with positions as percentages of the stage.
2. **Lobby preloading:** the browser fetches and decodes every asset before
   the microphone turns on, so nothing flickers on the first cue.
3. **Layered web stage:** React (the existing Next.js client), layers
   background → Khālid → props → hands, animated with Framer Motion
   (e.g. highlight, pull off shelf, mime drinking, slide to counter).
   Rejected: Ren'Py (a desktop visual-novel engine; a second client).
4. **Sync on speech:** a visual cue is sent when the voice actually starts
   (Pipecat's text-to-speech-started signal), not when the text is
   written. The spec's "sub-20 ms" claim is unverified; measure in the
   voice spike.
5. **Generation:** serverless image APIs (e.g. FLUX via Black Forest Labs,
   fal.ai, Replicate), no always-on GPU server.

**The owner's choices on the six conflicts:**

| # | Conflict | Choice |
|---|---|---|
| 1 | On-demand scenes vs pre-made cards first (decision 16) | **Override:** scenes generated on demand, before the call |
| 2 | Khālid's LLM writes cue tags vs the engine decides | **Keep:** the engine decides cues (spec rung 1; decisions 13, 16, 17) |
| 3 | A visual hint after 3.5 s of silence | **Keep decision 14:** silence is not confusion |
| 4 | Simpler Arabic at the second help level | **Keep the spec's ladder:** rung 2 repeats, nothing simplified yet |
| 5 | Build the visuals now | **Keep decision 15:** ladder first |
| 6 | Keeping faces out | **Depth maps cropped at collarbone and wrists + an automatic face detector**, no human review (overrides the spec's "human-reviewed") |

## Consequences

- Choice 6 accepts a residual risk: a detector can miss a faint or stylised
  face, and faces can appear in backgrounds (posters, book covers). Options
  that guarantee faceless visuals are recorded in `docs/ideas.md` 2d.
- On-demand generation adds a cost per scene and a wait before the call;
  prices are from search results and need checking before budgeting.
- Open: how ordinary (non-rescue) progression changes the scene (candidate:
  one background per goal step, switched on `step_done`); which image API.

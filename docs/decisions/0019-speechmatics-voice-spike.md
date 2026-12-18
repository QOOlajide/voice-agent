# 19. Experiment with bilingual Speechmatics before integrating voice

Date: 2026-12-18
Status: Accepted for the spike only.

## Context

Decision 15 prioritizes an end-to-end walking skeleton. Real Arabic-English
transcription, hesitation and turn boundaries remain unverified. The owner
wanted a minimal local experiment and proof-first tests before Pipecat.

## Decision

- Follow the [Speechmatics Agent STT quickstart](https://docs.speechmatics.com/speech-to-text/agent-stt/quickstart)
  using Linden 1 and the [bilingual language code](https://docs.speechmatics.com/speech-to-text/languages)
  `ar_en`, partials and speaker diarization.
- Capture local microphone input with PyAudio at 16 kHz, 1024 samples per chunk.
  Keep the experiment in `engine/spikes/`, outside the pure engine package.
- Construct the client and microphone in `main`, register raw event handlers,
  and inject individual dependencies into `transcribe(mic, client)`.
- Start with two offline pytest-compatible tests: streaming and cancellation
  cleanup, and failed microphone startup. Do not add provider dependencies to
  the engine package.

## Consequences

The SDK and hardware must be checked locally; the two tests use mocks and pass
under direct Python invocation, not a real provider. Pipecat, segmentation,
learner-turn accounting, tone and vocal cues, and ladder integration remain
open. This does not settle the production transcriber choice. Use the explicit
test path since the spike is outside the engine's standard testpaths.

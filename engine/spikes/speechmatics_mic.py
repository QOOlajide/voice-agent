"""Local Arabic/English transcription spike; no engine integration yet."""

import asyncio
from typing import Any

SAMPLE_RATE = 16_000
CHUNK_SIZE = 1_024
RT_URL = "wss://global.rt.speechmatics.com/v2/agent"


def join_turn(parts: list[str]) -> str:
    """Join one turn's final segment texts with a space."""
    return " ".join(parts)


def register_handlers(client: Any, events: Any) -> None:
    """Collect finals for the current turn; print partials, finals, and the join."""
    # Finished pieces of the CURRENT turn only. Partials never go in here.
    buffer: list[str] = []

    @client.on(events.ADD_PARTIAL_SEGMENT)
    def on_partial(message):
        # Live guess. Show it. Do not save it: each partial replaces the last.
        transcript = message.get("segment", {}).get("transcript", "")
        print("partial:", transcript)

    @client.on(events.ADD_SEGMENT)
    def on_segment(message):
        # Locked text. Show it, then keep it for the turn line.
        transcript = message.get("segment", {}).get("transcript", "")
        text = transcript.strip()
        print(f"final: {text}")
        if text:
            buffer.append(text)

    @client.on(events.END_OF_TURN)
    def on_turn_end(message):
        # Speaker finished. Join the saved finals, then start the next turn empty.
        print(f"turn: {join_turn(buffer)}")
        end_time = message.get("metadata", {}).get("end_time", "?")
        print(f"turn ended: {end_time}s")
        buffer.clear()


async def transcribe(mic: Any, client: Any) -> None:
    """Stream microphone audio to an already configured client."""
    if not mic.start():
        print("Could not start microphone. Check PyAudio and device access.")
        return

    try:
        async with client:
            print("Listening. Press Ctrl+C to stop.")
            while True:
                audio = await mic.read(CHUNK_SIZE)
                await client.send_audio(audio)
    finally:
        mic.stop()


async def main() -> None:
    from speechmatics.agent_stt import (
        AgentSttAsyncClient,
        Microphone,
        Model,
        ServerMessageType,
        TranscriptionConfig,
        TurnConfig,
        TurnDetectionMode,
    )

    config = TranscriptionConfig(
        model=Model.LINDEN_1,
        language="ar_en",
        enable_partials=True,
        # Spike hears only the mic, so every final is treated as the learner.
        diarization="none",
    )
    turn_config = TurnConfig(turn_detection_mode=TurnDetectionMode.VAD)
    client = AgentSttAsyncClient(
        url=RT_URL,
        transcription_config=config,
        turn_config=turn_config,
    )
    register_handlers(client, ServerMessageType)

    mic = Microphone(sample_rate=SAMPLE_RATE, chunk_size=CHUNK_SIZE)
    await transcribe(mic, client)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

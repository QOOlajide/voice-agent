"""Local Arabic/English transcription spike; no engine integration yet."""

import asyncio
from typing import Any

SAMPLE_RATE = 16_000
CHUNK_SIZE = 1_024
RT_URL = "wss://global.rt.speechmatics.com/v2/agent"


def register_handlers(client: Any, events: Any) -> None:
    """Log the raw transcription events without interpreting learner turns."""

    @client.on(events.ADD_PARTIAL_SEGMENT)
    def on_partial(message):
        print("partial:", message["segment"]["transcript"])

    @client.on(events.ADD_SEGMENT)
    def on_segment(message):
        segment = message["segment"]
        speaker = segment.get("speaker", "unknown")
        print(f"final ({speaker}): {segment['transcript']}")

    @client.on(events.END_OF_TURN)
    def on_turn_end(message):
        print(f"turn ended: {message['metadata']['end_time']}s")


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
        diarization="speaker",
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

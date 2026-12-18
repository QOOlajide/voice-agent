"""Local Arabic/English transcription spike; no engine integration yet."""

import asyncio

SAMPLE_RATE = 16_000
CHUNK_SIZE = 1_024


def register_handlers(client, events) -> None:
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


async def transcribe(mic, client) -> None:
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
    )

    config = TranscriptionConfig(
        model=Model.LINDEN_1,
        language="ar_en",
        enable_partials=True,
        diarization="speaker",
    )
    client = AgentSttAsyncClient(transcription_config=config)
    register_handlers(client, ServerMessageType)

    mic = Microphone(sample_rate=SAMPLE_RATE, chunk_size=CHUNK_SIZE)
    await transcribe(mic, client)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

"""Offline tests for the microphone streaming spike."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, call

from speechmatics_mic import transcribe


def test_audio_streaming_and_cleanup_on_cancellation():
    mic = MagicMock()
    mic.start.return_value = True
    mic.read = AsyncMock(
        side_effect=[b"first", b"second", asyncio.CancelledError()]
    )

    client = MagicMock()
    client.send_audio = AsyncMock()

    try:
        asyncio.run(transcribe(mic, client))
    except asyncio.CancelledError:
        pass
    else:
        raise AssertionError("Expected the streaming task to be cancelled")

    mic.start.assert_called_once()
    assert mic.read.await_args_list == [call(1024)] * 3
    assert client.send_audio.await_args_list == [
        call(b"first"),
        call(b"second"),
    ]
    client.__aexit__.assert_awaited_once()
    mic.stop.assert_called_once()


def test_unavailable_microphone_does_not_connect():
    mic = MagicMock()
    mic.start.return_value = False
    mic.read = AsyncMock()

    client = MagicMock()
    client.send_audio = AsyncMock()

    asyncio.run(transcribe(mic, client))

    client.__aenter__.assert_not_awaited()
    mic.read.assert_not_awaited()
    client.send_audio.assert_not_awaited()

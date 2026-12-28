"""Offline tests for the microphone streaming spike."""

import asyncio
from collections.abc import Callable
from typing import Any
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from speechmatics_mic import register_handlers, transcribe

Handler = Callable[[dict[str, Any]], None]


def test_audio_streaming_and_cleanup_on_cancellation():
    mic = MagicMock()
    mic.start.return_value = True
    mic.read = AsyncMock(side_effect=[b"first", b"second", asyncio.CancelledError()])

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


class FakeEvents:
    ADD_PARTIAL_SEGMENT = "AddPartialSegment"
    ADD_SEGMENT = "AddSegment"
    END_OF_TURN = "EndOfTurn"


class FakeClient:
    def __init__(self) -> None:
        self.handlers: dict[str, Handler] = {}

    def on(self, event: str) -> Callable[[Handler], Handler]:
        def decorator(func: Handler) -> Handler:
            self.handlers[event] = func
            return func

        return decorator


def test_handlers_print_partial_final_and_turn_end_only(
    capsys: pytest.CaptureFixture[str],
):
    client = FakeClient()
    register_handlers(client, FakeEvents)

    client.handlers["AddPartialSegment"]({"segment": {"transcript": "How are"}})
    client.handlers["AddSegment"](
        {"segment": {"transcript": "How are you?", "speaker": "S1"}}
    )
    client.handlers["EndOfTurn"]({"metadata": {"end_time": 5.26}})

    printed = capsys.readouterr().out
    assert printed == (
        "partial: How are\nfinal (S1): How are you?\nturn ended: 5.26s\n"
    )

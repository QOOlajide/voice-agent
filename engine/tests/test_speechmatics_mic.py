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


def _ready_client() -> FakeClient:
    client = FakeClient()
    register_handlers(client, FakeEvents)
    return client


def test_two_finals_in_one_turn_are_joined(
    capsys: pytest.CaptureFixture[str],
):
    client = _ready_client()

    client.handlers["AddSegment"]({"segment": {"transcript": "But. Okay."}})
    client.handlers["AddSegment"]({"segment": {"transcript": "What do you do?"}})
    client.handlers["EndOfTurn"]({"metadata": {"end_time": 38.66}})

    printed = capsys.readouterr().out
    assert "turn: But. Okay. What do you do?\n" in printed


def test_partials_are_not_joined_into_the_turn(
    capsys: pytest.CaptureFixture[str],
):
    client = _ready_client()

    client.handlers["AddPartialSegment"]({"segment": {"transcript": "How are"}})
    client.handlers["EndOfTurn"]({"metadata": {"end_time": 1.0}})

    printed = capsys.readouterr().out
    assert "turn: \n" in printed
    assert "turn: How are" not in printed


def test_next_turn_does_not_include_the_previous_turn(
    capsys: pytest.CaptureFixture[str],
):
    client = _ready_client()

    client.handlers["AddSegment"]({"segment": {"transcript": "First."}})
    client.handlers["EndOfTurn"]({"metadata": {"end_time": 1.0}})
    client.handlers["AddSegment"]({"segment": {"transcript": "Second."}})
    client.handlers["EndOfTurn"]({"metadata": {"end_time": 2.0}})

    printed = capsys.readouterr().out
    assert "turn: First.\n" in printed
    assert "turn: Second.\n" in printed
    assert "turn: First. Second." not in printed

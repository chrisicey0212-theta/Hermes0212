"""Tests for the Telegram 🔈 Listen button (platforms.telegram.extra.listen_button).

Covers the three contracts: the row is appended (never clobbers other buttons), only final
assistant replies carry it, and a tap speaks the tapped message's own text through the same
TTS tool as text_to_speech before sending it back with ``send_voice``.
"""

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

_repo = str(Path(__file__).resolve().parents[2])
if _repo not in sys.path:
    sys.path.insert(0, _repo)

from gateway.config import PlatformConfig
from gateway.platforms.base import SendResult
from plugins.platforms.telegram.adapter import TelegramAdapter
from plugins.platforms.telegram.telegram_listen import (
    LISTEN_BUTTON_TEXT,
    LISTEN_CALLBACK_DATA,
    with_listen_row,
)


class _FakeButton:
    def __init__(self, text, callback_data=None):
        self.text, self.callback_data = text, callback_data


class _FakeMarkup:
    def __init__(self, rows):
        self.inline_keyboard = rows


@pytest.fixture(autouse=True)
def _struct_inline_keyboard(monkeypatch):
    """Structural PTB stand-ins (the test env stubs ``telegram`` with a MagicMock)."""
    import plugins.platforms.telegram.adapter as adapter_mod

    monkeypatch.setattr(adapter_mod, "InlineKeyboardButton", _FakeButton)
    monkeypatch.setattr(adapter_mod, "InlineKeyboardMarkup", _FakeMarkup)


def _make_adapter(extra=None):
    adapter = TelegramAdapter(PlatformConfig(enabled=True, token="test-token", extra=extra or {}))
    adapter._bot = AsyncMock()
    adapter._app = MagicMock()
    return adapter


def _last_row(markup):
    return markup.inline_keyboard[-1]


# ===========================================================================
# with_listen_row — append, never replace
# ===========================================================================

class TestWithListenRow:
    def test_single_glyph_button(self):
        markup = with_listen_row(None)
        (button,) = _last_row(markup)
        assert button.text == LISTEN_BUTTON_TEXT == "\U0001F508"
        assert button.callback_data == LISTEN_CALLBACK_DATA == "listen"

    def test_preserves_existing_rows(self):
        existing = _FakeMarkup([[_FakeButton("Yes", callback_data="cl:yes:1")]])
        markup = with_listen_row(existing)

        assert len(markup.inline_keyboard) == 2
        assert markup.inline_keyboard[0][0].callback_data == "cl:yes:1"
        assert _last_row(markup)[0].callback_data == "listen"

    def test_idempotent(self):
        once = with_listen_row(None)
        assert with_listen_row(once) is once  # a finalize edit re-applying the same markup adds no row

    def test_force_reply_is_left_alone(self):
        reply = SimpleNamespace(selective=True)  # no ``inline_keyboard``: a ForceReply-like markup
        assert with_listen_row(reply) is reply


# ===========================================================================
# Attachment points — final replies only
# ===========================================================================

class TestListenAttachment:
    @pytest.mark.asyncio
    async def test_final_send_carries_the_row(self):
        adapter = _make_adapter()
        adapter._bot.send_message = AsyncMock(return_value=SimpleNamespace(message_id=77))

        result = await adapter.send("12345", "Hello there", metadata={"notify": True})

        assert result.success is True
        markup = adapter._bot.send_message.call_args.kwargs["reply_markup"]
        assert _last_row(markup)[0].callback_data == "listen"

    @pytest.mark.asyncio
    async def test_preview_send_has_no_row(self):
        adapter = _make_adapter()
        adapter._bot.send_message = AsyncMock(return_value=SimpleNamespace(message_id=77))

        await adapter.send("12345", "streaming preview", metadata={"expect_edits": True})

        assert "reply_markup" not in adapter._bot.send_message.call_args.kwargs

    @pytest.mark.asyncio
    async def test_flag_off_detaches_from_final_send(self):
        adapter = _make_adapter({"listen_button": False})
        adapter._bot.send_message = AsyncMock(return_value=SimpleNamespace(message_id=77))

        await adapter.send("12345", "Hello there", metadata={"notify": True})

        assert "reply_markup" not in adapter._bot.send_message.call_args.kwargs

    @pytest.mark.asyncio
    async def test_finalize_edit_carries_the_row(self):
        adapter = _make_adapter()
        adapter._bot.edit_message_text = AsyncMock(return_value=SimpleNamespace(message_id=77))

        await adapter.edit_message("12345", "77", "The finished answer.", finalize=True)

        markup = adapter._bot.edit_message_text.call_args.kwargs["reply_markup"]
        assert _last_row(markup)[0].callback_data == "listen"

    @pytest.mark.asyncio
    async def test_interim_edit_has_no_row(self):
        adapter = _make_adapter()
        adapter._bot.edit_message_text = AsyncMock(return_value=SimpleNamespace(message_id=77))

        await adapter.edit_message("12345", "77", "partial answer", finalize=False)

        assert "reply_markup" not in adapter._bot.edit_message_text.call_args.kwargs


# ===========================================================================
# The tap — speak the tapped message, send it back as audio
# ===========================================================================

class TestListenCallback:
    @pytest.mark.asyncio
    async def test_tap_synthesizes_and_sends_voice(self, monkeypatch, tmp_path):
        adapter = _make_adapter()
        audio = tmp_path / "speech.ogg"
        audio.write_bytes(b"OggS\x00")
        seen = {}

        def fake_tts(text, output_path=None, **kwargs):
            seen["text"] = text
            return json.dumps({"success": True, "file_path": str(audio), "file_paths": [str(audio)]})

        monkeypatch.setattr("tools.tts_tool.text_to_speech_tool", fake_tts)
        monkeypatch.setattr("tools.tts_tool.check_tts_requirements", lambda: True)
        adapter.send_voice = AsyncMock(return_value=SendResult(success=True, message_id="90"))

        query = MagicMock()
        query.data = "listen"
        query.message = SimpleNamespace(chat_id=12345, message_id=77, text="Read me aloud",
                                        caption=None, message_thread_id=None)
        query.from_user = SimpleNamespace(id="12345", first_name="Chris")
        query.answer = AsyncMock()
        update = MagicMock()
        update.callback_query = query

        with patch.dict(os.environ, {"TELEGRAM_ALLOWED_USERS": "*"}, clear=False):
            await adapter._handle_callback_query(update, MagicMock())

        assert query.answer.await_count == 1  # the tap is acked promptly ("Speaking…")
        assert seen["text"] == "Read me aloud"
        kwargs = adapter.send_voice.call_args.kwargs
        assert kwargs["chat_id"] == "12345"
        assert kwargs["reply_to"] == "77"
        assert kwargs["audio_path"].endswith(".ogg")  # Opus path → Telegram voice bubble

    @pytest.mark.asyncio
    async def test_flag_off_ignores_the_tap(self, monkeypatch):
        adapter = _make_adapter({"listen_button": False})
        adapter.send_voice = AsyncMock()

        def explode(**kwargs):  # pragma: no cover - must never run
            raise AssertionError("TTS must not run when listen_button is false")

        monkeypatch.setattr("tools.tts_tool.text_to_speech_tool", explode)

        query = MagicMock()
        query.data = "listen"
        query.message = SimpleNamespace(chat_id=12345, message_id=77, text="Read me",
                                        caption=None, message_thread_id=None)
        query.from_user = SimpleNamespace(id="12345", first_name="Chris")
        query.answer = AsyncMock()
        update = MagicMock()
        update.callback_query = query

        with patch.dict(os.environ, {"TELEGRAM_ALLOWED_USERS": "*"}, clear=False):
            await adapter._handle_callback_query(update, MagicMock())

        assert query.answer.await_count == 1
        adapter.send_voice.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_unauthorized_tap_is_refused(self, monkeypatch):
        adapter = _make_adapter()
        adapter.send_voice = AsyncMock()
        monkeypatch.setattr("tools.tts_tool.check_tts_requirements", lambda: True)

        query = MagicMock()
        query.data = "listen"
        query.message = SimpleNamespace(chat_id=12345, message_id=77, text="Read me",
                                        caption=None, message_thread_id=None)
        query.from_user = SimpleNamespace(id="999", first_name="Stranger")
        query.answer = AsyncMock()
        update = MagicMock()
        update.callback_query = query

        with patch.dict(os.environ, {"TELEGRAM_ALLOWED_USERS": "111"}, clear=False):
            await adapter._handle_callback_query(update, MagicMock())

        assert query.answer.await_count == 1  # denial toast
        adapter.send_voice.assert_not_awaited()
"""🔈 Listen: an inline button on each assistant reply that reads that reply aloud on tap.

One glyph (U+1F508, the smallest speaker) is the whole label, so the button stays compact and
low-profile under the message. A tap speaks the text of the message it sits on —
``callback_query.message`` already IS that reply, so no message id rides in ``callback_data`` —
through the same TTS backend as the ``text_to_speech`` tool (Edge by default: free, no key),
and posts the audio back into the same chat/topic. Long replies use the tool's own chunking.

Delivery reuses the adapter's ``send_voice`` path: an Ogg/Opus voice bubble where the chat
allows it, an audio file where it does not (the privacy setting that forces attachments is
honoured there). Gated by ``platforms.telegram.extra.listen_button`` (default true): false
detaches the button AND disables this handler.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
from typing import Any, Optional

logger = logging.getLogger("plugins.platforms.telegram.adapter")

LISTEN_CALLBACK_DATA = "listen"
LISTEN_BUTTON_TEXT = "\U0001F508"  # 🔈 low-volume speaker: a single-glyph, compact button


def _inline_classes() -> tuple[Any, Any]:
    """``(InlineKeyboardButton, InlineKeyboardMarkup)`` through the adapter module.

    The adapter resolves PTB names at import and tests rebind them there; going through the
    same seam keeps this module consistent with the rest of the adapter's buttons.
    """
    from plugins.platforms.telegram import adapter as tg_adapter
    button, markup = tg_adapter.InlineKeyboardButton, tg_adapter.InlineKeyboardMarkup
    if button is None or markup is None:  # SDK absent at adapter import: try the package directly
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        button, markup = button or InlineKeyboardButton, markup or InlineKeyboardMarkup
    return button, markup


def with_listen_row(reply_markup: Any = None) -> Any:
    """Return *reply_markup* with the Listen row appended (a fresh markup when None).

    Existing rows (a clarify card, an approval prompt) are preserved: the button is an extra
    last row, never a replacement. A non-inline keyboard (ForceReply/custom) is returned
    untouched — Telegram forbids mixing those with an inline row.
    """
    button_cls, markup_cls = _inline_classes()

    if reply_markup is not None and getattr(reply_markup, "inline_keyboard", None) is None:
        return reply_markup
    rows = [list(row) for row in (getattr(reply_markup, "inline_keyboard", None) or [])]
    if any(getattr(button, "callback_data", None) == LISTEN_CALLBACK_DATA
           for row in rows for button in row):
        return reply_markup  # already attached (a finalize edit re-applies the same markup)
    rows.append([button_cls(LISTEN_BUTTON_TEXT, callback_data=LISTEN_CALLBACK_DATA)])
    return markup_cls(rows)


def _message_text(message: Any) -> str:
    """The body of the tapped reply: plain ``text``, else a media message's ``caption``."""
    return str(getattr(message, "text", None) or getattr(message, "caption", None) or "")


def _voice_metadata(message: Any) -> dict[str, Any]:
    """Routing metadata for the audio reply: same topic lane as the tapped message."""
    metadata: dict[str, Any] = {"notify": True}
    thread_id = getattr(message, "message_thread_id", None)
    if thread_id is not None:
        metadata["thread_id"] = str(thread_id)
    return metadata


def _source_for_tap(adapter: Any, query: Any) -> Any:
    """The tapped chat's ``SessionSource``: tapper identity + the reply's chat/topic.

    The chat/topic normalization comes from the adapter's own message→source builder (it owns
    the forum vs DM-topic rules); only the identity moves to ``query.from_user`` — the reply's
    ``from_user`` is the bot.
    """
    message = getattr(query, "message", None)
    if message is None:
        return None
    try:
        located = adapter._source_from_message_for_auth(message)
        tapper = getattr(query, "from_user", None)
        tapper_id = str(getattr(tapper, "id", "") or "").strip()
        tapper_name = str(getattr(tapper, "username", "") or getattr(tapper, "full_name", "") or "").strip()
        return adapter.build_source(
            chat_id=located.chat_id, chat_type=located.chat_type,
            user_id=tapper_id or located.user_id, user_name=tapper_name or located.user_name,
            thread_id=located.thread_id, message_id=str(getattr(message, "message_id", "") or "") or None)
    except Exception:
        logger.debug("[Listen] could not build a SessionSource for the tapped reply", exc_info=True)
        return None


def _tts_scope(adapter: Any, source: Any) -> Any:
    """The tapped chat's routed runtime scope — config AND credentials — for synthesis.

    Callback handlers are registered directly with ``CallbackQueryHandler`` and never bind a
    profile scope, so an unbound read would use the LAUNCH profile's ``tts`` provider/voice and
    API keys while a shared bot routes the chat to a satellite. This is the TTS twin of
    ``gateway/platforms/helpers.py::_gate_stt_scope`` (same canonicalize-then-enter shape);
    ``_media_delivery_scope`` is NOT enough here because it binds an EMPTY secret scope (it only
    validates paths, which read no credentials). ``asyncio.to_thread`` copies contextvars, so
    the home/secret scope follows synthesis into the worker thread. No-op outside a runner.
    """
    runner = getattr(adapter, "gateway_runner", None)
    enter = getattr(runner, "_async_profile_scope_for_source", None)
    if source is None or not callable(enter):
        return contextlib.nullcontext()
    adapter._canonicalize(source)
    return enter(source)


def _synthesize(text: str, output_path: str) -> tuple[list[str], Optional[str]]:
    """Worker-thread half: the TTS tool -> ``(audio paths, None)`` or ``([], why it failed)``."""
    from tools.tts_tool import text_to_speech_tool
    try:
        result = json.loads(text_to_speech_tool(text=text, output_path=output_path))
    except (json.JSONDecodeError, TypeError):
        return [], "the speech engine returned an unreadable result"
    if not result.get("success"):
        return [], str(result.get("error") or "the speech engine failed")
    candidates = result.get("file_paths") or [result.get("file_path")]
    paths = [str(path) for path in candidates if path and os.path.isfile(path)]
    return paths, None if paths else "the speech engine wrote no audio file"


async def _speak(adapter: Any, message: Any) -> Optional[str]:
    """Synthesize + deliver the reply's audio; returns a failure reason (None on success)."""
    from gateway.platforms.base import build_auto_tts_output_path

    text = adapter.prepare_tts_text(_message_text(message))
    if not text:
        return "nothing speakable in that message"
    output_path = build_auto_tts_output_path(adapter.platform)  # .ogg for Telegram voice bubbles
    paths: list[str] = []
    try:
        paths, error = await asyncio.to_thread(_synthesize, text, output_path)
        if error is not None:
            return error
        chat_id, reply_to = str(message.chat_id), str(message.message_id)
        metadata = _voice_metadata(message)
        # send_voice owns the bubble-vs-file decision (extension, chat policy, flood recovery).
        for path in paths:
            await adapter.send_voice(chat_id=chat_id, audio_path=path, reply_to=reply_to, metadata=metadata)
        return None
    except Exception as exc:  # a tap never fails the turn it is attached to
        logger.warning("[%s] Listen button TTS failed: %s", getattr(adapter, "name", "Telegram"), exc)
        return str(exc) or type(exc).__name__
    finally:
        for path in {output_path, *paths}:
            try:
                os.unlink(path)
            except OSError:
                pass


async def handle_listen_tap(adapter: Any, query: Any, cb: dict[str, Any]) -> None:
    """``listen`` callback: answer the tap, then speak the tapped reply in its own chat."""
    from plugins.platforms.telegram.adapter import _toast, _unauthorized
    from plugins.platforms.telegram.callback_answer import answer_callback

    if not getattr(adapter, "_listen_button_enabled", False):
        await answer_callback(query)  # a stale button from before the flag was turned off
        return
    message = getattr(query, "message", None)
    if message is None or getattr(message, "chat_id", None) is None:
        await answer_callback(query, _toast("platform.telegram.listen.failed"))
        return
    if not await adapter._callback_authorized(query, cb, _unauthorized()):
        return
    if not _message_text(message).strip():
        await answer_callback(query, _toast("platform.telegram.listen.failed"))
        return
    # One synthesis per reply at a time: a second tap while it runs must not queue another upload.
    inflight: set = adapter.__dict__.setdefault("_listen_inflight", set())
    key = (str(message.chat_id), str(getattr(message, "message_id", "")))
    if key in inflight:
        await answer_callback(query, _toast("platform.telegram.listen.speaking"))
        return
    inflight.add(key)
    try:
        # BOTH the provider requirements check and synthesis read the ROUTED profile's config and
        # credentials: a shared bot may serve this chat from a satellite profile, and the callback
        # handler itself never binds that scope (see _tts_scope).
        async with _tts_scope(adapter, _source_for_tap(adapter, query)):
            from tools.tts_tool import check_tts_requirements
            if not check_tts_requirements():
                await answer_callback(query, _toast("platform.telegram.listen.unavailable"), show_alert=True)
                return
            await answer_callback(query, _toast("platform.telegram.listen.speaking"))
            error = await _speak(adapter, message)
    finally:
        inflight.discard(key)
    if error is None:
        return
    logger.warning("[%s] Listen button could not speak %s: %s", getattr(adapter, "name", "Telegram"), key, error)
    try:  # the tap was already answered, so the failure is a short chat note (topic-aware)
        await adapter._send_control_message(
            key[0], _toast("platform.telegram.listen.failed"), parse_mode=None,
            thread_id=_voice_metadata(message).get("thread_id"), metadata=None)
    except Exception:
        logger.debug("[%s] Listen failure note could not be sent", getattr(adapter, "name", "Telegram"), exc_info=True)
"""A restart reminds the chat whose conversation is still parked on a turn lost in that restart.

The pause outlives every restart, but the notice that explained it died with the process that sent
it: without a boot reminder the chat looks dead until someone types into it. Only the route's
CURRENT conversation is reminded — one the user already /reset away from is abandoned, and an
unattended (automation) lost turn settles itself and pauses nobody.
"""
from types import SimpleNamespace

import pytest

from gateway.config import Platform
from gateway.session import SessionSource
from gateway.session_unattended_unknown import remind_paused_routes
from tests.gateway.test_unknown_automation_settles import (
    _automation_head,
    _lost_head_then_restart,
    _person_head,
)

PAUSE_MARKER = 'This conversation is paused'


class _Adapter:
    name = 'telegram'

    def __init__(self):
        self.sent = []

    async def send(self, chat_id, text, reply_to=None, metadata=None):
        self.sent.append({'chat_id': chat_id, 'text': text, 'metadata': metadata})
        return SimpleNamespace(success=True)


def _wire(runner, authority, adapter, *, current='s'):
    """The boot-reminder seam: the route's current conversation, its delivery adapter, thread metadata."""
    runner.session_authority = authority
    runner._delivery_adapter_for = lambda source: adapter
    runner._thread_metadata_for_source = lambda source: {'message_thread_id': 7}
    setattr(runner, '_session_key_for_source', lambda source: 'telegram:dm:gw10')
    runner.session_store.peek_session_id = lambda key: current
    return runner


@pytest.fixture(autouse=True)
def _interim(monkeypatch):
    # The reminder is no turn's answer: it must carry the interim marker, never seal a stream.
    monkeypatch.setattr('gateway.run._interim_metadata', lambda md: dict(md or {}, interim=True), raising=False)


async def _paused_chat(tmp_path, monkeypatch, admit_head):
    executed = []
    store, authority, _head, _follower = await _lost_head_then_restart(tmp_path, monkeypatch, executed, admit_head)
    return store, authority, executed


@pytest.mark.asyncio
async def test_boot_reminds_the_chat_whose_route_is_still_parked(tmp_path, monkeypatch):
    store, authority, executed = await _paused_chat(tmp_path, monkeypatch, _person_head)
    adapter = _Adapter()
    runner = _wire(authority.runner, authority, adapter)
    try:
        assert await remind_paused_routes(runner) == 1
        assert len(adapter.sent) == 1, adapter.sent
        sent = adapter.sent[0]
        assert sent['chat_id'] == 'gw10'
        assert PAUSE_MARKER in sent['text'] and '/discard' in sent['text'], sent
        assert sent['metadata']['interim'] is True and sent['metadata']['message_thread_id'] == 7, sent
        # A reminder is not a turn: nothing ran, and the lost turn is still fenced unknown.
        assert executed == []
        assert any(r.status == 'unknown' for r in store.persistence.admissions.list(session_id='s'))
    finally:
        store.close_all_db_handles()


@pytest.mark.asyncio
async def test_boot_does_not_remind_a_chat_that_reset_away_from_the_pause(tmp_path, monkeypatch):
    """The abandoned conversation is still paused, but the chat moved on: reminding it would post a
    pause notice into a fresh conversation on every boot."""
    store, authority, executed = await _paused_chat(tmp_path, monkeypatch, _person_head)
    adapter = _Adapter()
    runner = _wire(authority.runner, authority, adapter, current='a-fresh-session')
    try:
        assert await remind_paused_routes(runner) == 0
        assert adapter.sent == []
        assert executed == []
    finally:
        store.close_all_db_handles()


@pytest.mark.asyncio
async def test_boot_does_not_remind_an_unattended_lost_turn(tmp_path, monkeypatch):
    """An automation delivery has nobody to ask: it settles itself, so no chat is owed a reminder."""
    store, authority, executed = await _paused_chat(tmp_path, monkeypatch, _automation_head)
    adapter = _Adapter()
    runner = _wire(authority.runner, authority, adapter)
    try:
        assert await remind_paused_routes(runner) == 0
        assert adapter.sent == []
    finally:
        store.close_all_db_handles()


@pytest.mark.asyncio
async def test_boot_does_not_remind_a_local_conversation(tmp_path, monkeypatch):
    """A CLI/TUI conversation has no chat to post into: its own client reads the pause."""
    store, authority, executed = await _paused_chat(tmp_path, monkeypatch, _person_head)
    authority.sessions['s'].source = SessionSource(platform=Platform.LOCAL, chat_id='local')
    adapter = _Adapter()
    runner = _wire(authority.runner, authority, adapter)
    try:
        assert await remind_paused_routes(runner) == 0
        assert adapter.sent == []
    finally:
        store.close_all_db_handles()

"""An ``unknown`` turn nobody is waiting on settles as interrupted (#134889 GW-10, #139532).

A turn lost across an owner restart is fenced ``unknown`` and pauses its session's FIFO, because
only the person who sent it knows whether to resend it. An automation delivery has no such person:
a cron run (``CRON_PRINCIPAL_ID``), a process completion or heartbeat (``automation:<route>``,
``local_automation_v1``, a native envelope's ``automation`` block) or a webhook delivery
(``webhook_delivery``) or a Kanban card attempt (``kanban_card_v1``, set by the dispatcher). Pausing on it stalls every message queued behind it until an operator
notices (a Bot Chat sat ten hours behind one).

Such a row settles through the same fenced resolution a person's Discard uses
(``admissions.resolve_unknown``): terminal ``interrupted``, never requeued or replayed, with a
Hermes transcript notice committed in the same transaction. No second recovery store.
"""
from __future__ import annotations

import logging

from persistence.authority.vocabulary import CRON_PRINCIPAL_ID

logger = logging.getLogger(__name__)


def is_unattended(row) -> bool:
    """True for an admission no person submitted (so nobody can be asked to resend it)."""
    principal = row.get('principal_id') or ''
    if principal == CRON_PRINCIPAL_ID or principal.startswith('automation:'):
        return True
    payload = row.get('payload') or {}
    native = payload.get('native_text_v1') or {}
    # A webhook delivery: the provider already got its 202 and nobody can be asked to resend it.
    # A Kanban card attempt (#134889 KB-8): the dispatcher's marker, committed only by
    # ``SessionAuthority.submit(_kanban_card=...)``; a card row main minted without it still pauses.
    return ('local_automation_v1' in payload or 'kanban_card_v1' in payload
            or 'automation' in native or 'webhook_delivery' in native)


def _unattended_unknown(records):
    from gateway.session_authority import admission_row
    return [row for row in map(admission_row, records) if row['status'] == 'unknown' and is_unattended(row)]


def settle_recovered_unattended(store, epoch) -> int:
    """Boot recovery, right after ``admissions.recover`` fenced lost turns ``unknown`` and before
    any FIFO is scheduled: settle every unattended one and warn about each person's lost turn,
    which stays a barrier even when no route or adapter recovers to show its pause notice.
    Synchronous; runs off the owner loop. *store* is the profile's storage interface handle."""
    from agent.turn_failure_copy import AUTOMATION_INTERRUPTED_NOTICE
    from gateway.session_ingress_media import release_admission_media
    from persistence.core.errors import AuthorityRefusal
    records = store.admissions.list_unknown()
    unattended = _unattended_unknown(records)
    settle_ids = {row['admission_id'] for row in unattended}
    for record in records:
        if record.admission_id not in settle_ids:
            logger.warning('Session %s admission %s (profile=%s) remains unknown_execution; queued input is '
                           'blocked, not replayed. Use /discard (Slack: /hermes discard) to acknowledge the '
                           'lost turn, or /reset', record.target_session_id, record.admission_id,
                           store.scope.hermes_home_key)
    settled = 0
    for row in unattended:
        try:
            store.admissions.resolve_unknown(epoch=epoch, admission_id=row['admission_id'],
                                             generation=row['generation'], notice=AUTOMATION_INTERRUPTED_NOTICE)
        except AuthorityRefusal as exc:
            logger.warning('Lost automation admission %s left unknown: %s', row['admission_id'], exc.reason)
            continue
        release_admission_media(store, row['admission_id'])
        settled += 1
        logger.info('Lost automation admission %s on session %s settled interrupted (not replayed)',
                    row['admission_id'], row['target_session_id'])
    return settled


async def remind_paused_routes(runner) -> int:
    """One notice per boot for each chat whose current conversation is still parked on a person's
    lost turn; returns how many chats were told.

    The pause outlives every restart, but the notice that explained it died with the process that
    sent it, so the chat looks dead until someone types into it. Only the route's CURRENT
    conversation is reminded: one the user already /reset or /new'd away from is abandoned, and
    reminding it would post a pause notice into a chat that moved on, on every boot. Best-effort
    per chat — a store that cannot answer or a send that fails is logged, never raised into boot.
    """
    import asyncio

    from gateway.run import _interim_metadata
    from gateway.session_authorities import serving_authorities
    from gateway.session_authority import admission_row
    from gateway.session_ingress import pause_notice_text
    from gateway.session_persistence import authority_persistence

    told = 0
    for authority in serving_authorities(runner):
        try:
            # One read per profile, not per session: the lost turns are already indexed by status.
            records = await asyncio.to_thread(authority_persistence(authority).admissions.list_unknown)
        except Exception:
            logger.warning('Could not read the lost turns of profile %s to remind its paused chats',
                           getattr(authority, 'profile_id', '?'), exc_info=True)
            continue
        paused = {row['target_session_id'] for row in map(admission_row, records)
                  if row['status'] == 'unknown' and not is_unattended(row)}
        for sid in sorted(paused):
            live = authority.sessions.get(sid)
            try:
                source = getattr(live, 'source', None)
                platform = getattr(getattr(source, 'platform', None), 'value', None)
                # A CLI/TUI/API conversation has no chat to remind: its own client reads the pause.
                if source is None or platform in (None, 'local', 'api_server') or not getattr(source, 'chat_id', None):
                    continue
                route_key = runner._session_key_for_source(source)
                peeked = runner.session_store.peek_session_id(route_key)
                if not peeked or authority.logical_owner(peeked) != sid:
                    continue
                adapter = runner._delivery_adapter_for(source)
                if adapter is None:
                    continue
                # Interim: no turn's answer, so it never seals an open stream or fills an answer slot.
                metadata = _interim_metadata(runner._thread_metadata_for_source(source))
                result = await adapter.send(source.chat_id, pause_notice_text(live, 'unknown_execution'),
                                            metadata=metadata)
                if getattr(result, 'success', True) is False:
                    # Safe fields only: the raw error can echo tokens or message content.
                    logger.warning('The restart pause reminder for session %s was not delivered (error_kind=%s)',
                                   sid, getattr(result, 'error_kind', None))
                    continue
                told += 1
                logger.info('Reminded chat %s that session %s is still paused on a turn lost in a restart',
                            source.chat_id, sid)
            except Exception:
                logger.warning('Could not remind the paused chat for session %s', sid, exc_info=True)
    return told


async def settle_unattended_unknown(authority, ref) -> bool:
    """The drain found an ``unknown`` head (fenced in this owner, e.g. a lost managed worker):
    settle the unattended ones through the owner's resolution. True when any settled, so the
    drain re-reads its FIFO instead of pausing; a person's ``unknown`` row still pauses it."""
    import asyncio

    from agent.turn_failure_copy import AUTOMATION_INTERRUPTED_NOTICE
    from gateway.session_persistence import authority_persistence
    from persistence.core.errors import AuthorityRefusal
    rows = await asyncio.to_thread(authority_persistence(authority).admissions.list, session_id=ref.session_id)
    settled = False
    for row in _unattended_unknown(rows):
        try:
            await authority.resolve_unknown_as_owner(ref, row['admission_id'], row['generation'],
                                                     notice=AUTOMATION_INTERRUPTED_NOTICE)
        except AuthorityRefusal as exc:
            logger.warning('Lost automation admission %s left unknown: %s', row['admission_id'], exc.reason)
            continue
        settled = True
    return settled

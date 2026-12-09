# Telegram DM Topic Sessions (`/topic`)

Multi-session mode for a single Telegram DM: one bot, many parallel chats, where **each topic is an independent Hermes session** (fresh history + fresh context). It is presentation/session separation only — same profile means the model, memory, skills, and config (the "brain") are shared across every topic; only the conversation context is separate.

## Enable (one time)
1. BotFather → your bot → **Bot Settings → Threads Settings** → turn ON **Threaded Mode**, and turn OFF "Disallow users to create new threads" (users must be allowed to create topics).
2. Send `/topic` once in the DM. Hermes verifies Threads Settings and flips on multi-session mode. If Threads isn't on, it replies with the exact BotFather steps (and may upload a screenshot of the setting).

## Create each new session — the core move
- Tap **"All Messages"** at the top of the bot interface and send any message there → Telegram creates a NEW topic for it → **that topic is an independent Hermes session**. Rename it, then talk there.
- `/title <name>` inside a topic names the session and auto-renames the topic.
- Repeat via All Messages for every parallel session (e.g. Coding, Data, General).

## Pitfalls / behaviors
- **`/new` inside a topic resets ONLY that topic's session — it does NOT create a parallel chat.** For a new parallel session, always go All Messages → new topic. This is the #1 point of confusion; if the user asks "how do I make another session," `/new` is the wrong answer.
- Once topic mode is on, the **root DM becomes a system lobby** — send `/topic`, `/status`, `/help`, `/usage` there; normal prompts go inside a topic. A "general chat" is just another topic, not the root.
- `/topic <session-id>` inside a topic restores a previous (unlinked) session into that topic.
- `/topic off` disables the mode; existing topics stay in Telegram but stop being gated as independent sessions, and the root DM works as a normal chat again. `/topic` re-enables.
- `/topic help` prints the in-app help (source of the steps above).

## Under the hood (config) — the "both modes at once" answer
- `platforms.telegram.extra.dm_threads`: `per_thread` (default) = every thread its own session; `shared` = the whole DM is one session.
- `shared` **+** `/topic` lanes **or** operator-declared `platforms.telegram.extra.dm_topics` = the "both" mode: the base DM stays one shared session while named topic threads stay isolated sessions. So you can keep a normal main chat AND separate topic sessions — it is not either/or (the only either/or is the underlying `dm_threads` switch).
- Requires BotFather Threaded Mode ON: without it Telegram stamps no thread ids and everything collapses to one DM session — which is why a bot with Threads off always feels like one merged chat.
- Source of record: `gateway/session_dm_threads.py` (session-key logic), `gateway/run_topics.py` (handlers), help text keys `gateway.topic.*` in `locales/en.yaml`.

## Renaming the session + topic without a `/title` round-trip

When the user says "rename this session/topic to X", do it yourself instead of telling them to send `/title` (gateway-only; the CLI has no equivalent). Reproduce the handler in `gateway/slash_commands_session.py` (`_handle_title_command`) — it does exactly two writes:

1. **Session title** — find the live row and write it with *user* provenance:
   ```sql
   -- sessions table; the PK column is `id`, NOT `session_id`
   SELECT id,title,title_source FROM sessions
    WHERE thread_id='<thread>' ORDER BY last_activity_at DESC LIMIT 5;  -- match chat_id too
   UPDATE sessions SET title='<Name>', title_source='user' WHERE id='<session_id>';
   ```
   `title_source` must be `user`: auto-titling (`set_auto_title`) only overwrites untitled rows or strictly lower provenance, so an `llm` title would be re-derived and clobber the name. Leave `title_source='llm'` only for machine-generated names.
2. **Telegram topic name** — Bot API call, token from `TELEGRAM_BOT_TOKEN` in `$HERMES_HOME/.env`:
   ```python
   urllib.request.urlopen(Request(
     f"https://api.telegram.org/bot{token}/editForumTopic",
     data=urllib.parse.urlencode({"chat_id": cid, "message_thread_id": tid, "name": name}).encode()))
   ```

Verify both: DB readback of `(title, title_source)` and `ok: true` from `editForumTopic`. A short `sqlite3` UPDATE against the live `state.db` is safe — WAL handles the concurrent gateway writer — but keep it to a single statement and never hand-edit rows the session store is actively building.

## See also
- A second **bot identity** (separate profile, own token, own memory) is a different axis from this file: `references/multi-bot-messaging.md`. `/topic` gives one bot many chats; a new profile gives the deployment another bot.

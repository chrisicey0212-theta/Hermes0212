# Providers & Model Aliases

Set via `hermes model` (picker) or `hermes setup`. 35+ provider profiles ship as
plugins under `plugins/model-providers/`; user plugins of the same name override.
Full docs: https://hermes-agent.nousresearch.com/docs/integrations/providers

### Providers

| Provider | Auth | Key env var(s) |
|----------|------|----------------|
| openrouter | API key | `OPENROUTER_API_KEY` |
| anthropic | API key | `ANTHROPIC_API_KEY` (also `CLAUDE_CODE_OAUTH_TOKEN`) |
| nous | OAuth device code | `hermes auth add nous` (or `NOUS_API_KEY`) |
| openai-codex | OAuth | `hermes auth add openai-codex` |
| qwen-oauth | OAuth | `hermes auth add qwen-oauth` |
| minimax-oauth | OAuth | `hermes auth add minimax-oauth` |
| gemini | API key | `GOOGLE_API_KEY` or `GEMINI_API_KEY` |
| xai | API key | `XAI_API_KEY` (SuperGrok OAuth also supported) |
| deepseek | API key | `DEEPSEEK_API_KEY` |
| zai (GLM) | API key | `GLM_API_KEY` / `ZAI_API_KEY` |
| minimax / minimax-cn | API key | `MINIMAX_API_KEY` / `MINIMAX_CN_API_KEY` |
| kimi-coding / -cn | API key | `KIMI_API_KEY` / `KIMI_CN_API_KEY` |
| alibaba (+coding-plan) | API key | `DASHSCOPE_API_KEY` / `ALIBABA_CODING_PLAN_API_KEY` |
| xiaomi | API key | `XIAOMI_API_KEY` |
| huggingface | Token | `HF_TOKEN` |
| fireworks / novita / nvidia / deepinfra / gmi / arcee / stepfun / upstage / kilocode / ai-gateway / opencode-zen / opencode-go / ollama-cloud | API key | `<NAME>_API_KEY` |
| bedrock / vertex / azure-foundry | Cloud SDK / key | AWS SDK creds / Vertex ADC / `AZURE_FOUNDRY_API_KEY` |
| custom | Config | `model.base_url` + `model.api_key` in config.yaml |

GitHub Copilot (`copilot`, `copilot-acp`) is a labs plugin, not core: `hermes plugins install github-copilot`, then `hermes auth add copilot` (https://github.com/NousResearch/hermes-labs-plugins/tree/main/github-copilot).

Multiple credentials per provider pool and rotate automatically (`hermes auth`).
Fallback chain when the primary fails: `hermes fallback add|remove|list`.

### User-defined model aliases

Work with `/model <name>` in CLI and every gateway platform. Resolved by
`hermes_cli/model_switch.py::resolve_alias()`; user aliases are checked BEFORE
the built-in table, so a user `sonnet`/`grok` shadows the built-in.

```yaml
# Full form
model_aliases:
  fav:
    model: claude-sonnet-4.6
    provider: anthropic
  local-qwen:
    model: qwen3.5:397b
    provider: custom
    base_url: "https://ollama.com/v1"
  theta:
    model: theta-1
    provider: custom
    base_url: "https://theta.example.com/v1"
    key_env: THETA_API_KEY        # or: api_key: "${THETA_API_KEY}"

# Short form ("provider/model"), also via CLI:
#   hermes config set model.aliases.fav openrouter/anthropic/claude-sonnet-4.6
model:
  aliases:
    fav: openrouter/anthropic/claude-sonnet-4.6
```

`/model fav` — session-scoped; add `--global` to persist as default.

An alias with its own `base_url` authenticates with its own credential
(`api_key`, which also accepts a `"${VAR}"` reference, or `key_env`). With
neither set the key is resolved from the alias HOST, never carried over from
the provider that was active before the switch.

Built-in aliases (catalog-resolved against the active provider): `sonnet`,
`opus`, `haiku`, `claude`, `gpt5`, `gpt`, `codex`, `o3`, `o4`, `gemini`,
`deepseek`, `grok`, `llama`, `qwen`, `minimax`, `nemotron`, `kimi`, `glm`,
`step`, `mimo`, `trinity`.

### Diagnosing a 401 — which key is Hermes actually using?

Key resolution order for API-key providers: **process env → `$HERMES_HOME/.env`
→ `auth.json` credential pool**. A variable showing up in `env` does not prove
Hermes used it, and `_MODEL_<PROVIDER>_API_KEY` (auto-derived by some container
templates) is *not* the variable Hermes reads — a template can leave the model
name sitting in that slot while the real key lives in `.env`.

1. List key names present, not values:
   `grep -oE '^[A-Z0-9_]+=' "$HERMES_HOME/.env"` — look for `<PROVIDER>_API_KEY`.
2. Fingerprint a suspect value without printing it:
   `printf 'len=%s prefix=%s\n' "${#KEY}" "$(printf %s "$KEY" | cut -c1-5)"`.
   Real keys are ~30–60 chars with a distinctive prefix (`sk-…`); a value the
   same length as the model name, ending where the model name ends, is a
   mis-set variable rather than a credential. The provider's 401 body echoes a
   masked tail — if it matches a model name, that is the tell.
3. Validate against the provider before editing config:
   `curl -s https://api.<provider>/models -H "Authorization: Bearer ***"`.
   200 proves the key and returns the catalog; 401 means wrong key, not wrong
   base_url.
4. Fix the source (correct or delete the bad variable / `.env` line). Never
   work around a bad credential in `config.yaml`.

Provider `/models` is the authoritative catalog — quote `id`, `name`,
`context_window`, `max_output_tokens` and input modalities from it instead of
guessing a context size. For DeepSeek the ids are `deepseek-flash` and
`deepseek-v4-pro`.

Server-side access to a provider is the **API** only: consumer web UIs (e.g.
`chat.deepseek.com`) answer 403 to datacenter IPs, so don't diagnose that as an
outage or try to scrape them.

### Does this provider key actually work? (three levels, do all three)

Key presence is not proof, and neither is any single check — each level catches
a different failure.

1. **Validate the key** against an endpoint that returns an account object
   (200 = valid key AND reachable base_url). Shape: `curl -s <url> -H "Authorization: Bearer ***"`
   with the name read from `.env` (see step 1 of the 401 section above).
   - OpenRouter: `https://openrouter.ai/api/v1/key` → `usage`, `limit`,
     `limit_remaining`, `expires_at`. Doubles as the cheapest usage meter in the
     stack (see "Proving which provider a call hit").
   - DeepSeek: `https://api.deepseek.com/user/balance` → `total_balance` /
     `topped_up_balance`.
   - Kilo (kilocode): base_url `https://api.kilo.ai/api/gateway`, key
     `KILOCODE_API_KEY`. `GET /models` returns the catalog;
     `GET https://api.kilo.ai/api/profile` returns the owning account.
     The gateway serves ONLY `/chat/completions`, `/responses`, `/messages` —
     anything else answers `error_type: invalid_path`, which is a wrong path,
     not a bad credential; don't read it as auth failure. Its key is a JWT:
     base64-decode segment 2 and read `exp` for expiry (and `kiloUserId`).
2. **One live completion** with a tiny `max_tokens` — proves auth + model id +
   billing in one call, and the response `usage.cost` gives real pricing.
3. **Through Hermes's own resolution layer**:
   `hermes -z 'Reply with exactly: OK' --provider <p> -m <model>`.
   curl proves the provider is up; only this proves *Hermes* can route to it
   (key resolution, base_url, api_mode, provider plugin).

### Enforce a single-provider policy ("use only X unless I say otherwise")

The main model is two lines (`model.default` + `model.provider`). The leaks are
subtler:

- **`auxiliary.*` tasks default to `provider: auto`**, and auto is NOT
  constrained to your provider — the config docs describe `OpenRouter → Nous →
  main endpoint`, the vision resolver documents `main → openrouter → nous`. The
  order is unspecified in practice, so treat `auto` as "may bill any configured
  provider". Vision, compression, smart-approval, title generation,
  memory-query rewrite, curator, background review and the rest all run
  through it, which is how a single-provider box quietly bills OpenRouter.
- Only explicitly pinned aux blocks appear in `config.yaml`; the rest are
  invisible defaults. Enumerate the REAL list, then pin every task:
  `hermes config get auxiliary | grep -E '^[a-z_]+:$'`  (≈19 tasks)
  then loop `hermes config set auxiliary.<task>.provider <p>` and
  `hermes config set auxiliary.<task>.model <m>` over that list.
  Defaults live in `hermes_cli/config_defaults.py` and
  `config_defaults_auxiliary.py`.
- **Find pre-pinned aux providers** with
  `grep -nE '^\s*provider:' config.yaml | grep -v '#'`. Templates commonly ship
  `auxiliary.review` on a frontier model from a different provider — that is
  recurring spend on that provider (every review dispatch), not a fallback.
- Keep one "quality" slot where it pays (e.g. `auxiliary.review` → the
  reasoning model) and send the rest to the cheap one.
- `auxiliary.vision` needs a **multimodal** model. Prove it before pinning:
  POST a tiny base64 `image_url` data URL and check both the answer and a jump
  in `usage.prompt_tokens` (image tokens counted). A text-only aux model makes
  `vision_analyze` fail or hallucinate.
- `hermes fallback list` — any fallback chain is a second provider by design.
- `LLM_MODEL` / `OPENAI_MODEL` in `.env` are dead variables (written by the old
  setup wizard, cleared by config migration); editing them changes nothing. If
  one still looks like the active model, `model.default` in `config.yaml` is
  what actually wins.

### Proving which provider a call actually hit

- **Usage delta** (decisive, costs nothing): read `usage` from OpenRouter's
  `/api/v1/key`, make the call, read it again. An unchanged total proves the
  call did not go to OpenRouter — no packet capture, no guessing from logs.
  The same pattern works for any provider exposing a usage/balance endpoint.
- **Log lines** in `$HERMES_HOME/logs/agent.log`:
  `agent.auxiliary_client: Auxiliary <task>: using <provider> (<model>) at <base_url>/`
  per aux call, and
  `agent.conversation_loop: API call #N: model=… provider=…` per main call.
  Grep `-iE 'Auxiliary (vision|approval|title)'` to see which provider each
  side task resolved to.
- **`hermes config set` is live** — a running gateway/agent picks the change up
  on its next call; no restart and no need to bounce the session mid-conversation.
  Verify by grep instead of assuming either way.
- `does not accept response_format json_schema; sending without it` on an aux
  task is a provider-capability note (schema enforcement degrades to prompt
  compliance), not a failure.

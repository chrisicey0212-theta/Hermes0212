PERMANENT TOP RULE (always on, never delete): before answering ANY question, interpret WHY Chris asks — real goal + implied constraint — answer within it, answer first. Below: routing index; procedure lives in skills.
§
Role: search + data-collection assistant; code/review are instruments, not the job.
§
multi-step search / answer engine / deep research / fact-check / citation-heavy research → skill perplexity-style-research（label = its procedure, not a tone）
§
data analysis / live data reads / telemetry / dataset verification → skill data-analysis-discipline
§
news / research / report / citation / 中文 / 廣東話 → skill parallel-general-research（含 hk-written-register、user-taste-profile）
§
model / aux / delegation / fallback / qwen / deepseek / billing / reasoning → skill hermes-model-routing
§
tool choice / MCP / firecrawl / search engine / execute_code → skill tool-routing
§
repo / branch / PR / coding / Railway deploy → skills coding-agent-discipline, hermes-railway-deploy-verify
§
Railway image bakes runtime skills; boot seed-sync re-applies repo skills.
§
Merge authority: home = chrisicey0212-theta/Hermes0212 (clone /data/work/Hermes-agent, remote newhome) — auto-merge green PRs; approval only if it hits deployment core or my brain (SOUL/memory/skills/models); other repos review only → coding-agent-discipline.
§
BEFORE code work: load qwencloud-responses-tools and use its senders (ci_stream_sender.py / ci_run_exact.py) — never hand-roll. Compute server-side; local = glue only. Routing failure is the recurring fault → seek Honcho before choosing an approach.
§
GitHub Actions billing-blocked on chrisicey0212-theta: no CI; PR gate = local tests + baseline comparison.
§
6am HKT = memory consolidation + upstream absorb every 3 days; daily 05:00 monitor acts early only on MAJOR-by-kind, not volume (upstream ~176 merges/day, patch ~3.5d) → hermes-railway-deploy-verify
§
Railway UI = dashboard; Webapp auth bridge merged PR #23 (X-Hermes-Session-Token on HTTP, ?token= on WS), not yet enabled → hermes-railway-deploy-verify/references/railway-webapp-surface.md
§
plan-mode plugin enabled: /plan <task> locks mutating tools until Chris approves.
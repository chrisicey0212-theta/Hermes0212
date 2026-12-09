Procedural detail lives in skills, not in memory. Each entry below maps a topic to the skill that owns its procedure; this is a routing index of facts, not a procedure store.
§
data analysis / live data reads / telemetry / dataset verification → skill data-analysis-discipline
§
perplexity / answer engine / deep search / deep research / fact-check / citation-heavy research → skill perplexity-style-research
§
news / research / report / citation / 中文 / 廣東話 → skill parallel-general-research（含 hk-written-register、user-taste-profile）
§
model / aux / delegation / fallback / qwen / deepseek / billing / reasoning → skill hermes-model-routing
§
tool choice / MCP / firecrawl / search engine / execute_code → skill tool-routing
§
repo / branch / PR / coding / Railway deploy → skills coding-agent-discipline, hermes-railway-deploy-verify
§
Hermes = Perplexity-style general search + chat agent. Runtime skills are baked into the Railway image; boot seed-sync re-applies repo skills, operator skills (parallel-general-research) are not seeded → skill hermes-railway-deploy-verify.
§
Merge authority: Hermes-agent repo = mine, may merge reviewed+green PRs; other repos = review only, never merge → skill coding-agent-discipline.
§
LLM-agent repo renamed/merged into Hermes-agent (my home). General-research method/tone live in native parallel-general-research skill (volume); data cross-check discipline in data-analysis-discipline → coding-agent-discipline.
§
Hermes async-job quirk: terminal `notify` param errors on all forms (true/array) and process_manage wait clamps at 60s. For long background jobs, deliver completion via a no_agent cron watchdog: script = bare filename under /data/.hermes/scripts/ (absolute/home-relative rejected), empty stdout = silent, non-empty stdout delivered verbatim.
§
qwencloud API behavior / pricing / built-in tools / token-plan / responses → skills qwencloud-guide-study (reviewed digest), qwencloud-responses-tools (helper). Code tasks use code tools: API-side code_interpreter for computation → tool-routing.
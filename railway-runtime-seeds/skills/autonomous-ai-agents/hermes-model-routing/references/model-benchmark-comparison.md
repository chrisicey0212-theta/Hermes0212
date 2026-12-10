# Qwen4-Max vs DeepSeek V4.1 Flash — capability map (as of 2026-12-04)

Scores from LLMBenchmark Index (independent boards where marked), plus one controlled head-to-head run. Vendor-reported numbers are labelled as such and never mixed into the independent columns.

## Index

| Axis | Qwen4-Max | DeepSeek V4.1 Flash 1017 |
|---|---|---|
| Overall | 73.9 (#18/119) | 62.7 (#55/119) |
| AA Intelligence | 43.0 | 32.0 |
| Reasoning | 93.3 (#5/125) | 80.0 (#26/125) |
| Math | 89.3 | 85.3 |
| Coding | 70.4 (#19/99) | 63.1 (#33/99) |
| Agentic | 61.9 (#15/39) | 47.3 (#20/39) |
| Knowledge | 72.7 | 62.3 |

Coding detail: Terminal-Bench 4.0 (Vals) 48.5% vs 31.8%; Vibe Code 74.0 vs 74.6; LiveBench coding 69.8 vs 80.4; LMArena WebDev 1750 vs 1660 Elo.

Reading: Qwen wins reasoning, agentic endurance and terminal work. DeepSeek wins puzzle-style coding and is far cheaper. DeepSeek's documented weakness is long professional agent runs — it stops audits early and submits placeholder results (Pydantic AI evaluation), which matches the Terminal-Bench gap.

## Price, speed, shape

| | Qwen4-Max | DeepSeek V4.1 Flash |
|---|---|---|
| Input / output per 1M | $1.425 / $4.275 | $0.15 / $0.60–0.68 |
| Cache read per 1M | $0.0712 | $0.001–0.006 |
| Cache write per 1M | $1.7813 | not listed |
| Output speed | 91 t/s | 123–159 t/s |
| First token | ~1.7 s | ~0.6 s |
| Context / max output | 1M / 131K | 1.05M / 384–393K |
| Modalities in | text, image, video | text, image |
| Weights | closed | open (763B) |

Input price ratio ≈ 9.5×, output ≈ 6.5×, cache read ≈ 12–70×. For an agent loop that resends history every turn, the cache-read gap decides the bill.

## Own head-to-head (2026-12-04, HK finance note, same prompt)

- Qwen4-Max: 12.4 s, 812 output tokens (653 reasoning). Diction read local: 縮量、斷纜、收手、「儲局」、點陣圖、泊短錢; used 厘 and 百分點 correctly.
- DeepSeek Flash: 5.7 s, 1,139 tokens (1,031 reasoning) but delivered only ~110 characters of text — under-wrote the 150-character brief while spending ten times the visible output in thinking.
- Neither had data, so both invented figures. Actual HSI close 22,272 with HK$255.4bn turnover: Qwen said 25,320 (−13%), DeepSeek 18,123 (−19%) with 896億 turnover (−65%).

## Verdict for this deployment

- Default agent / parallel / latency-bound work → DeepSeek Flash.
- Hard reasoning, difficult debugging, vision or video reads, and writing where register and texture are the product → Qwen4-Max.
- Writing quality detail and the 這/呢 register counts live in `model-quality-literary-tasks.md`; do not re-run that comparison from scratch.
- DeepSeek thinking is on by default in the 1017 snapshot: for pure writing, disable thinking or budget enough tokens, or it burns the allowance on reasoning.

## Qwen4-Max cross-vendor profile (verified 2026-12-10) + Chris's weighting

Sources: AA Intelligence Index v5 (benchleader / artificialanalysis), datacamp Qwen4-Max review, token.app + llmbenchmark GPT-5.5 comparisons, coderouter 175-task run, robotfrontline Dec leaderboard, the-decoder launch analysis. AA index = 9 evals, four equal categories (Knowledge Work / Coding / Science / General).

Composite (AA, top effort): Fable 5.2 64.8 > GPT-6.2 Astra 62.2 > Gemini 4 Neon 61.5 > Opus 5.5 59.1 > GPT-6.2 Sol 57.3 > Sonnet 5.5 54.7 ≈ GPT-6.1 Sol 54.7 > Kimi K3.1 Pro 46–47 > **Qwen4-Max 43** ≈ GLM-5.4 42 > Haiku 5.5 36.5 > DeepSeek Flash 32.

### STRENGTHS (hold / lead)
- Professional/domain knowledge work: BioMysteryBench 85.0 (leads Astra 78.9), HealthBench Professional 60.0 (≈Opus 59.9), Work360 52.69 (Alibaba self-reported).
- Business automation / long-horizon agent: AutomationBench 72.6 (>Opus 69.5, single aggregator); Agents' Last Exam / HLAB-Vals lead on Alibaba's own table (self-reported).
- Scoped coding: DeepSWE 75.7 (>Opus 74.2); vs older GPT-5.5: Vibe Coding 74.0>67.9, GPQA 94.0>90.7.
- Factual reliability vs plan peers: AA-Omniscience 28 > GLM-5.4 17; HLE-Diamond 44.9 > GLM 36.9 → best knowledge-reliability model on the Token Plan.
- LiveBench 92.2 (>Sonnet 91.6). Output list price ~1/11 Astra, ~45% Sol, ~22% Opus.

### WEAKNESSES (extra care required)
- Frontier science/math: FrontierMath T4 53.7 vs GPT-5.5 72.5 / Astra 98; CritPt hard physics 43 vs GLM 52; HLE 51.7 vs Opus 59.8 / Sol 54.0.
- Vision (charts/video): Chartography 54.2 vs Astra 71.1 / Opus 66.3; Video-Index 68.1 vs Astra 76.7.
- Terminal / repo-scale coding: Terminal-Bench 4.0 48.5 vs Astra 59.1 / Opus 59.6 / Kimi 67.2; ProgramBench 31.5 vs Opus 65.
- Expert-knowledge absolute: Omniscience 28 modest; General category trails frontier.
- Speed: median 11.3s/task vs Sonnet 4.0 / Opus 4.8 (coderouter).
- Verbosity: ~105k output tokens/AA task, ~72% reasoning; AA cost/task $3.27 vs GPT-6.2 Sol $1.01 — Sol dominates on score AND measured cost.

### CHRIS'S STANDING WEIGHTING (2026-12-10)
- Latency ("waiting") and token burn are NOT concerns — his Token Plan is discounted (night credits). Never trade accuracy for speed/token economy; never recommend downgrading the model or lowering thinking just to save tokens he does not care about.
- "Extra careful for weakness": when a task touches a marked weakness — hard science/math, chart/video reading, terminal/repo-scale coding, or any factual claim — apply extra verification: tool-grounded cross-check, state uncertainty plainly, never overclaim, prefer cited sources over memory. Speed/verbosity need no mitigation.
- Daily-usage verdict: qwen4-max sufficient for cited Q&A + small scoped coding; Astra/Opus/Fable sell science/terminal/vision depth he no longer uses (SPX analysis dropped). GPT-6.2 Sol is the only model beating it on his axes at lower measured cost — relevant only if a PAYG route is added (OpenAI not on Token Plan).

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

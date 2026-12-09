<!-- QwenCloud docs study batch 2, reader 3 (deepseek-v4.1-flash-1017 subagent), 2026-12-07. Self-report; subordinate to Part A live probes. -->

{
  "pages": [
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/realtime-streaming",
      "title": "Real-time speech synthesis",
      "purpose": "Streaming TTS: send text segments over a persistent WebSocket, receive audio chunks as they synthesize, so speech can start before an LLM finishes its answer.",
      "facts": {
        "protocol": "WebSocket (bidirectional; raw protocol or DashScope SDK)",
        "endpoint_ws": "wss://ap-southeast-1.maas.qwencloudapi.com/api-ws/v1/inference (replace ap-southeast-1 for other regions)",
        "endpoint_sdk_base_url": "https://ap-southeast-1.maas.qwencloudapi.com/api/v1",
        "raw_protocol_events": ["run-task", "continue-task", "finish-task", "task-started", "task-finished", "binary audio frames"],
        "python_sdk_call": "client.audio.tts.connect(model=..., voice=..., format=..., sample_rate=...) then session.send_text() / session.flush() / session.stop() / session.audio_chunks()",
        "request_params": ["model", "voice", "format", "sample_rate", "instruction", "language_hints", "hot_fix (Qwen-Audio-TTS only)", "enable_markdown_filter", "enable_ssml", "word_timestamp_enabled"],
        "io_formats": "In: plain text segments, SSML (must be one complete input - fragmented SSML is unsupported), Markdown (optional filter). Out: PCM, WAV, MP3, Opus at sample rates up to 48 kHz (example uses mp3 @ 24000).",
        "cancel": "session.cancel() (Python SDK >= 2.0.1) or SpeechSynthesizer.streamingCancel() (Java SDK >= 2.22.26), or raw finish-task with directive=cancel; server answers task-finished",
        "connection_lifecycle": "One connection can run multiple tasks sequentially (new run-task with new task_id after task-finished); Qwen-Audio-TTS and CosyVoice close after 60 s idle following task completion",
        "expressive_control": "instruction for natural-language style plus inline tags in text, e.g. [excited], [laughing], [whispers], [sad], [angry], [asmr], [sarcastic] - applies to qwen-audio-3.1-tts-plus/flash and 3.0-tts-plus/flash",
        "markdown_filter": "enable_markdown_filter=true supported by Qwen-Audio-TTS and CosyVoice except cosyvoice-v2",
        "regions": "Singapore and China North 2 (Beijing); cosyvoice-v3.5-plus, cosyvoice-v3.5-flash and cosyvoice-v2 are Beijing-only and need the cn-beijing endpoint plus a Beijing key",
        "aoq": "Separate AOQ access documented at /api-reference/speech-synthesis/{qwen-audio-tts,cosyvoice}/aoq-access"
      },
      "model_support": {
        "singapore": ["qwen-audio-3.1-tts-plus", "qwen-audio-3.1-tts-flash", "qwen-audio-3.0-tts-plus", "qwen-audio-3.0-tts-flash", "cosyvoice-v3-plus", "cosyvoice-v3-flash", "qwen3-tts-flash-realtime"],
        "china_north_2_only": ["cosyvoice-v3.5-plus", "cosyvoice-v3.5-flash", "cosyvoice-v2"]
      },
      "billing": "No billing section on this page; it defers to /developer-guides/administration/rate-limits and model pricing. No per-character or per-audio-second unit stated.",
      "limits": "Request frequency and concurrency must stay within per-model rate limits (/developer-guides/administration/rate-limits); 60 s idle connection close; SSML cannot be sent in fragments. No numeric RPM/TPM on the page.",
      "harness_relevance": "Correct transport for Hermes to speak incrementally with low first-audio latency, but it requires a DashScope-style WebSocket client, not the OpenAI-compatible chat endpoint. The raw run-task/continue-task/finish-task protocol is implementable in any language, so a Hermes skill can wrap it without the Python SDK."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/realtime-translation",
      "title": "Real-time audio and video translation - Qwen",
      "purpose": "Simultaneous interpretation: stream audio (optionally video frames) in, get translated text and/or synthesized speech out at ~2.3 s latency, with speaker diarization and optional voice cloning.",
      "facts": {
        "protocol": "WebSocket (also AOQ and WebRTC)",
        "endpoint": "wss://ap-southeast-1.maas.qwencloudapi.com/api-ws/v1/realtime?model=qwen3.8-livetranslate-flash-realtime (cn-beijing for China North 2)",
        "auth": "Authorization header 'Bearer ' plus the DASHSCOPE_API_KEY environment variable, sent on the WebSocket handshake",
        "session_config": ["session.translation.language (e.g. en)", "session.output_modalities ['text'] or ['text','audio'] (default both)", "session.input_modalities ['audio','video'] to enable images", "session.translation.corpus.phrases (hotword map)", "session.audio.input.turn_detection (default type=speaker_detection, threshold fixed at 0.5)"],
        "client_events": ["session.update", "input_audio_buffer.append (Base64 PCM or Opus)", "input_image_buffer.append (Base64 image)", "input_audio_buffer.commit / clear (manual mode only)", "session.finish"],
        "server_events": ["session.created", "session.updated", "input_audio_buffer.speech_started / speech_stopped", "response.text.delta", "response.audio_transcript.delta", "response.audio.delta (Base64)", "response.done", "conversation.item.input_audio_transcription.delta / .completed", "session.finished"],
        "io_formats": "Input default 16000 Hz mono 16-bit PCM; Opus optional via session.audio.input.format.type. Output PCM fixed at 24000 Hz. Default voice is Tina.",
        "context_limits": "qwen3.8-livetranslate-flash-realtime: context 53248 tokens, max input 49152, max output 4096",
        "turn_detection": "VAD mode (default; server commits automatically) or Manual mode (session.turn_detection=null; client sends input_audio_buffer.commit)",
        "failure_modes": "Closing without session.finish loses the final segment and can hang the connection; error 'no semantic result after merged audio exceeded 60s' forces a new session (re-send session.update, wait for session.updated, resume audio)",
        "speaker_ids": "speaker_id returned on input_audio_buffer.speech_started; associate with item_id and previous_item_id to render per-speaker subtitles",
        "migration_from_gummy": "Different protocol: endpoint becomes /api-ws/v1/realtime?model=..., binary frames become Base64 in input_audio_buffer.append, result-generated becomes response.text.delta, stop() becomes session.finish/session.finished"
      },
      "model_support": ["qwen3.8-livetranslate-flash-realtime", "qwen3.5-livetranslate-flash-realtime", "qwen3.5-livetranslate-flash-realtime-2026-05-19"],
      "billing": "Token-metered. Audio: 7 tokens per second of input audio, 12.5 tokens per second of output audio. Image: 0.5 tokens per 32x32 px. Open connections with no speech are not billed; in manual mode committed silence does count. Real-time cloning during translation is free; pre-created voices via the Voice Cloning API cost $0.01 per voice (failed creation not billed). Token prices at /developer-guides/getting-started/pricing.",
      "limits": "RPM counts only new WebSocket connection requests (responses on an existing connection do not count; reconnects do). No cap on simultaneous open connections. Rate-limit rejection closes with code 1007 and 'Requests rate limit exceeded, please try again later.'. Hotwords: recommend no more than 1,000. Coverage: 60 languages, 29 with audio+text output, 31 text-only.",
      "harness_relevance": "Not a drop-in 'translate this string' API - it is a full-duplex session with mandatory session.finish teardown. For one-shot file or transcript translation, the Chat Completions model qwen3-livetranslate-flash (18 languages, audio+video input) is the lower-effort path."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/s2s-models",
      "title": "Speech-to-speech overview",
      "purpose": "Model-selection map for S2S voice agents, real-time translation and offline/file speech, plus a migration table from OpenAI and Gemini realtime models.",
      "facts": {
        "approach_comparison": "S2S single model (low latency, perceives tone/emotion) vs pipeline ASR + LLM + TTS (higher latency, independently swappable components)",
        "migration_map": {"OpenAI GPT-Live 1 / Gemini 3.8 Live": "qwen-audio-3.1-live", "OpenAI GPT-Realtime-2.1 Mini": "qwen-audio-3.1-realtime-flash", "Gemini 3.5 Live Translate": "qwen3.8-livetranslate-flash-realtime"},
        "use_case_map": {"realtime audio/video conversation": "qwen3.8-omni-flash-realtime", "voice assistants / customer service": "qwen-audio-3.1-realtime-plus", "conversation with task delegation": "qwen-audio-3.1-live", "cost-sensitive conversation": "qwen-audio-3.1-realtime-flash", "simultaneous interpretation": "qwen3.8-livetranslate-flash-realtime", "video dubbing / podcast translation (file)": "qwen3-livetranslate-flash"},
        "modes": "Realtime (WebSocket / WebRTC / AOQ) vs file mode over HTTP/Chat Completions (higher latency, better quality, supports function calling, web search, thinking, video context)",
        "capability_matrix": "Function calling on Qwen-Audio Realtime, qwen3.8-omni-flash-realtime and Qwen3.5-Omni; web search via enable_search on Qwen-Audio Realtime 3.1/3.0 plus and flash; thinking mode on qwen3.8-omni-flash (default on) and Qwen3.5-Omni but not Qwen-Audio Realtime; Livetranslate has no function calling or web search",
        "language_scale": "Qwen3.8-Omni-Flash-Realtime and Qwen3.5-Omni: 113 input languages/dialects; Livetranslate 3.8/3.5: 60 languages; Qwen3-Livetranslate: 18 languages plus 5 Chinese dialects at ~3 s latency, 7 of them text-only"
      },
      "model_support": {
        "qwen_audio_realtime": ["qwen-audio-3.1-realtime-plus", "qwen-audio-3.1-realtime-flash", "qwen-audio-3.0-realtime-plus", "qwen-audio-3.0-realtime-flash"],
        "qwen_audio_live": ["qwen-audio-3.1-live"],
        "omni": ["qwen3.8-omni-flash", "qwen3.8-omni-flash-realtime", "qwen3.5-omni-plus", "qwen3.5-omni-plus-realtime", "qwen3.5-omni-flash", "qwen3.5-omni-flash-realtime", "qwen3.5-omni-*-2026-03-15 snapshots", "qwen3-omni-flash", "qwen3-omni-flash-realtime-2025-09-15 (WebSocket)"],
        "livetranslate": ["qwen3.8-livetranslate-flash-realtime", "qwen3.5-livetranslate-flash-realtime", "qwen3.5-livetranslate-flash-realtime-2026-05-19", "qwen3-livetranslate-flash (Chat Completions, audio+video input)", "qwen3-livetranslate-flash-2025-12-01"]
      },
      "billing": "No prices on this page; per-model pricing at /developer-guides/getting-started/pricing.",
      "limits": "No numeric limits stated. Behavioural constraints: Qwen3-Omni-Flash cannot generate voice in thinking mode; Qwen-Audio Realtime has no thinking mode; Chat Completions Omni function calling is limited to China North 2 (Beijing) with text output.",
      "harness_relevance": "Tells Hermes which model to pick per job: realtime duplex (qwen-audio-3.1-realtime-*), translation only (livetranslate), offline reasoning over audio/video (qwen3.8-omni-flash via Chat Completions). Dated snapshots (-2026-03-15, -2026-05-19, -2025-12-01) exist for regression pinning."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/speech-to-text-models",
      "title": "Speech-to-text overview",
      "purpose": "ASR model-selection map: streaming vs short-message vs synchronous file vs async batch transcription, with per-family language coverage.",
      "facts": {
        "selection_table": {"live captions / continuous": "qwen-audio-3.1-asr-flash-streaming", "short dictation / voice messages": "qwen-audio-3.1-asr-flash-message", "recordings up to 5 min": "qwen-audio-3.1-asr-flash", "long recordings / background batch": "qwen-audio-3.1-asr-flash-filetrans"},
        "delivery_modes": "Realtime: audio chunks in, intermediate and final results while recording. Non-realtime sync: result in the same request, optional SSE. Async filetrans: task ID first, result files after completion.",
        "features": ["hotwords", "context (prior dialogue / business background)", "text refinement (qwen-audio-3.1-asr-flash-message and -flash)", "dialect expression preservation", "speaker diarization (qwen-audio-3.1-asr-flash, -filetrans)", "sentence and word timestamps", "sensitive-word filtering"],
        "audio_requirements": "Deferred to /developer-guides/speech/asr-realtime#usage-limits and /developer-guides/speech/asr; this overview gives no sample-rate, format, size or duration numbers"
      },
      "model_support": {
        "qwen_audio_3_1": ["qwen-audio-3.1-asr-flash-streaming", "qwen-audio-3.1-asr-flash-message", "qwen-audio-3.1-asr-flash", "qwen-audio-3.1-asr-flash-filetrans"],
        "qwen_audio_3_0": ["qwen-audio-3.0-asr-flash-streaming", "qwen-audio-3.0-asr-flash", "qwen-audio-3.0-asr-flash-filetrans"],
        "fun_asr": ["fun-asr", "fun-asr-realtime", "fun-asr-realtime-2026-02-28", "fun-asr-flash-8k-realtime", "fun-asr-flash-2026-06-15"],
        "qwen3_asr": ["qwen3-asr-flash", "qwen3-asr-flash-realtime", "qwen3-asr-flash-filetrans"],
        "paraformer": ["paraformer-v2", "paraformer-realtime-v2", "paraformer-8k-v2", "paraformer-realtime-8k-v2"]
      },
      "billing": "Not stated on this page.",
      "limits": "No numeric limits here (see asr/asr-realtime usage-limits). Language coverage varies sharply: qwen-audio-3.1-asr-flash lists ~80 languages including Turkish, Persian, Marathi, Malayalam, Nepali; the -streaming variant covers a narrower ~30-language set; fun-asr-flash-8k-realtime and paraformer-*-8k-* are Mandarin only.",
      "harness_relevance": "For Hermes voice input, qwen-audio-3.1-asr-flash-message (short utterances, final result by default) or -flash (files up to 5 min) are the low-ceremony choices; -filetrans needs task polling for long audio. Streaming is only worth it for live captions."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/ssml",
      "title": "SSML and LaTeX",
      "purpose": "Markup for prosody, pronunciation and sound effects, plus CosyVoice LaTeX-to-Chinese-speech for mathematical formulas.",
      "facts": {
        "supported_tags": ["<speak> root, required; multiple in sequence, no nesting", "<break time> 1-10 s or 50-10000 ms, default 1 s, consecutive breaks capped at 10 s cumulative", "<sub alias> text substitution", "<phoneme alphabet=py|cmu ph=...>", "<soundEvent> sound-effect insertion"],
        "speak_attributes": {"voice": "overrides the request voice parameter", "rate": "0.5-2.0, default 1", "pitch": "0.5-2.0, default 1", "volume": "integer 0-100, default 50", "effect": "robot | lolita | lowpass | echo | eq | lpfilter | hpfilter (one per tag)", "effectValue": "eq takes 8 integers -20..20 for bands 40/100/200/400/800/1600/4000/12000 Hz; lpfilter/hpfilter take a cutoff in (0, sample_rate/2]", "bgm": "internet-reachable WAV URL, 16 kHz mono 16-bit; loops if speech outlasts it; must be OSS-hosted, signed URL for private objects", "backgroundMusicVolume": "used with bgm"},
        "websocket_flag": "enable_ssml=true plus a single continue-task event",
        "sdk_versions": "Python >= 2.0.1, Java >= 2.20.3; SSML only for non-streaming and unidirectional streaming calls",
        "xml_escaping": "escape inside tags: quote -> &quot;, apostrophe -> &apos;, & -> &amp;, < -> &lt;, > -> &gt;",
        "latex": "CosyVoice LaTeX: wrap formulas in $...$, $$...$$, \\(...\\) or \\[...\\]; backslashes doubled in request strings; covers arithmetic, geometry (\\triangle, \\perp, \\parallel, \\cong), conditions (\\implies, \\iff, \\because, \\therefore) and \\quantity{unit} units (mm, cm, m, km, kg, m^2, km/h); output is Chinese speech",
        "example_call": "synthesizer.call('<speak rate=\"2\">My speaking rate is faster than a normal person's.</speak>')"
      },
      "model_support": {
        "ssml": ["qwen-audio-3.1-tts-plus", "qwen-audio-3.1-tts-flash", "qwen-audio-3.0-tts-plus", "qwen-audio-3.0-tts-flash", "cosyvoice-v3.5-flash", "cosyvoice-v3.5-plus", "cosyvoice-v3-flash", "cosyvoice-v3-plus", "cosyvoice-v2"],
        "voice_constraint": "only cloned voices or system voices explicitly marked SSML-capable in the Qwen-Audio-TTS / CosyVoice voice lists",
        "region_note": "cosyvoice-v3.5-flash, cosyvoice-v3.5-plus and cosyvoice-v2 are China North 2 (Beijing) only"
      },
      "billing": "No billing section; SSML/LaTeX are synthesis-time options with no separate SKU mentioned.",
      "limits": "Break caps (10 s per break, 10 s cumulative). No documented text-length cap on this page. Audio effects increase synthesis latency. BGM must be 16 kHz mono 16-bit WAV.",
      "harness_relevance": "Cheapest way for Hermes to make TTS intelligible: <break> for pacing, <sub> for acronyms and units, <phoneme> for names. Hard constraint: SSML must be submitted as one complete input, so it cannot be combined with the segment-by-segment streaming path."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/tts",
      "title": "Non-real-time speech synthesis",
      "purpose": "One-shot HTTP TTS: complete text in, complete audio (or SSE chunks) out.",
      "facts": {
        "protocol": "HTTPS POST",
        "endpoint": "https://ap-southeast-1.maas.qwencloudapi.com/api/v1/services/audio/tts/SpeechSynthesizer",
        "request_shape": "{\"model\":\"qwen-audio-3.1-tts-flash\",\"input\":{\"text\":\"...\",\"voice\":\"longanhuan_v3.1\",\"format\":\"wav\",\"sample_rate\":24000}}; optional input.instruction, input.language_hints, input.hot_fix, enable_markdown_filter",
        "response_shape": "Non-streaming: JSON with output.audio.url, a downloadable audio URL valid 24 h. SSE: output.audio.data, Base64 chunks to concatenate in order.",
        "io_formats": "Output wav / mp3 / pcm / opus up to 48 kHz; example uses wav @ 24000",
        "sdk_dependency": "Only pip install requests; no DashScope SDK required",
        "cosyvoice_note": "CosyVoice examples use the China North 2 (Beijing) endpoint - the only region where CosyVoice is reachable through this HTTP API"
      },
      "model_support": {
        "singapore": ["qwen-audio-3.1-tts-plus", "qwen-audio-3.1-tts-flash", "qwen-audio-3.0-tts-plus", "qwen-audio-3.0-tts-flash", "qwen3-tts-flash"],
        "china_north_2": ["cosyvoice-v3.5-plus", "cosyvoice-v3.5-flash", "cosyvoice-v3-plus", "cosyvoice-v3-flash"]
      },
      "billing": "No billing section; points to model pricing. Billing unit (per character vs per audio second) is not documented here.",
      "limits": "No numeric request limits on the page; directs to /developer-guides/administration/rate-limits. Returned audio URL expires after 24 h.",
      "harness_relevance": "Best fit for a Hermes tool call: plain HTTPS + JSON, no SDK, returns a URL to fetch immediately. This is exactly the shape exposed on the Token Plan host, so a skill can swap only the base URL."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/tts-high-concurrency-best-practices",
      "title": "Speech synthesis best practices",
      "purpose": "Production guidance for TTS: segmentation timing, task lifecycle, audio retrieval, connection and object pooling, server sizing, diagnostics.",
      "facts": {
        "sequencing": "Wait for task-started before sending continue-task segments; the server auto-segments (complete sentences synthesize immediately, incomplete ones buffer until finish-task); always send finish-task or audio is truncated",
        "audio_retrieval": {"http_non_streaming": "download output.audio.url, valid 24 h, re-synthesize after expiry", "http_sse": "decode output.audio.data Base64 and append in order", "websocket": "binary frames carry audio; text events carry sentence metadata"},
        "connection_reuse": "One WS connection can serve many tasks sequentially (new run-task with new task_id after task-finished). Connections close 60 s after task completion when idle. Python SDK client.audio.tts.connect closes the underlying connection per task; use client.ws_connection() and pass connection= to share, close with WsConnection.close.",
        "pooling": "Python and Java object pools for Qwen-Audio-TTS and CosyVoice; size at 1.5-2x peak concurrency. Python: borrow_synthesizer / return_synthesizer / close() on failure / shutdown() at the end.",
        "capacity_reference": {"4vCPU_8GiB": "100 concurrent tasks, pool 500", "8vCPU_16GiB": "150 concurrent tasks, pool 500", "16vCPU_32GiB": "200 concurrent tasks, pool 500", "connection_pool_env": "DASHSCOPE_CONNECTION_POOL_SIZE = DASHSCOPE_MAXIMUM_ASYNC_REQUESTS = DASHSCOPE_MAXIMUM_ASYNC_REQUESTS_PER_HOST = 2000"},
        "auth_pitfall": "The API key is sent only in the WebSocket handshake Authorization header; later run-task messages carry no key, so changing the key does not change an existing connection's identity or quota. In Python set dashscope.api_key before creating the pool; SpeechSynthesizerObjectPool is a process-wide singleton, so isolate different keys in different processes.",
        "protocol_error": "Reusing a connection after a client-side abort fails with Invalid action('run-task')! Please follow the protocol! - close and discard the connection",
        "metrics": "RTF = total synthesis time / audio duration; Python get_first_package_delay() and get_last_request_id(); Java getLastRequestId(). Test rig guidance: warm up 1-2 min at target concurrency before measuring.",
        "sdk_min": "dashscope >= 1.25.2 for object pooling"
      },
      "model_support": ["qwen-audio-3.1-tts-plus", "qwen-audio-3.1-tts-flash", "qwen-audio-3.0-tts-plus", "qwen-audio-3.0-tts-flash", "cosyvoice-v3-plus", "cosyvoice-v3-flash"],
      "billing": "Not addressed on this page.",
      "limits": "Per-model request-rate and concurrency limits live in /developer-guides/administration/rate-limits and apply per QwenCloud account, shared across RAM users, workspaces and API keys. The server-sizing table is guidance, not a service quota.",
      "harness_relevance": "Directly actionable for a long-lived Hermes process: reuse one WebSocket/object pool instead of connecting per utterance, warm up before measuring first-audio latency, honour the 60 s idle close. The handshake-key caveat means Hermes must not hot-swap API keys on a pooled connection."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/tts-models",
      "title": "Speech synthesis overview",
      "purpose": "TTS model-selection map: standard vs custom voice, cloning vs design, WebSocket vs HTTP, and the per-model capability matrix.",
      "facts": {
        "decision_axes": ["preset system voices vs custom voice", "voice cloning from an audio sample vs voice design from a text description", "WebSocket (streaming, low latency) vs HTTP (whole text, batch)"],
        "naming_rule": "Qwen-Audio-TTS/CosyVoice use the same model name for both WebSocket and HTTP; Qwen models encode transport in the name - '-realtime' suffix means WebSocket, no suffix means HTTP",
        "recommended": {"low_latency_interaction": "qwen-audio-3.1-tts-flash", "quality_audiobooks_brand": "qwen-audio-3.1-tts-plus", "voice_design": "cosyvoice-v3.5-plus (China North 2 only)"},
        "migration_map": {"OpenAI gpt-4o-tts / Google Chirp 3": "qwen-audio-3.1-tts-plus", "ElevenLabs Multilingual v3": "qwen-audio-3.0-tts-flash (cloning) or cosyvoice-v3.5-plus (design)"},
        "instruction_control_models": ["qwen-audio-3.1-tts-plus", "qwen-audio-3.1-tts-flash", "qwen-audio-3.0-tts-plus", "qwen-audio-3.0-tts-flash", "cosyvoice-v3.5-plus", "cosyvoice-v3.5-flash", "cosyvoice-v3-flash"],
        "voice_service": "voice-enrollment manages both cloned and designed voices"
      },
      "model_support": {
        "qwen_audio_tts": {"qwen-audio-3.1-tts-plus": "WS+HTTP, cloning+design+instruction", "qwen-audio-3.1-tts-flash": "WS+HTTP, cloning+design+instruction, widest language list (~50 extra languages)", "qwen-audio-3.0-tts-plus": "WS only, cloning+instruction, no design", "qwen-audio-3.0-tts-flash": "WS only, cloning+instruction, no design"},
        "cosyvoice": {"cosyvoice-v3.5-plus": "WS, cloning+design+instruction, Beijing only, no system voices", "cosyvoice-v3.5-flash": "WS, cloning+design+instruction, Beijing only", "cosyvoice-v3-plus": "WS, cloning+design, no instruction", "cosyvoice-v3-flash": "WS, cloning+design+instruction", "cosyvoice-v2": "WS, cloning only, Beijing only"},
        "qwen3_tts": {"qwen3-tts-flash": "HTTP, system voices only", "qwen3-tts-flash-realtime": "WebSocket, system voices only"}
      },
      "billing": "No billing detail; defers to Model pricing.",
      "limits": "No numeric limits. Language coverage: Qwen-Audio-TTS system voices are Mandarin + English only; cloned voices cover ~23 languages plus 21 Chinese dialects; qwen-audio-3.1-tts-flash adds a long tail of ~50 languages (Bulgarian, Dutch, Hungarian, Hindi, Ukrainian, ...).",
      "harness_relevance": "Pick qwen-audio-3.1-tts-flash for responsive agent speech and qwen-audio-3.1-tts-plus for quality; qwen3-tts-flash is the simplest HTTP-only option with no custom-voice machinery. Mind the -realtime suffix convention when constructing model IDs."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/voice-cloning",
      "title": "Voice cloning",
      "purpose": "Create a reusable custom voice from a reference audio sample, bound to one target model, then use it for TTS or realtime conversation.",
      "facts": {
        "api": "client.audio.voices.create(target_model=..., prefix='myvoice', url='https://...wav') -> voice_id (Python SDK >= 2.0.1); the HTTP API also accepts a Base64 Data URI",
        "synthesis_reuse": "Pass the returned voice_id as voice and use the same target_model",
        "binding_rule": "A cloned voice is bound to its target_model at creation and cannot be used with another model; create one voice per model to reuse the same sample",
        "audio_requirements": {"formats": "WAV (16-bit), MP3, M4A", "duration": "10-20 s recommended, no more than 60 s", "file_size": "<= 10 MB", "sample_rate": ">= 16 kHz", "channels": "mono or stereo; only the first channel is processed and must contain valid speech", "content": "at least 5 s of continuous clear reading, pauses <= 2 s, no background music, noise or other speakers, no singing"},
        "recording_tips": "small room <= 10 m2 with sound absorption, ~10 cm mic distance, consistent pace, full sentences rather than short phrases, no sensitive content (political/pornographic/violent content makes cloning fail)",
        "voice_management": "Shared across Qwen-Audio-TTS, Qwen-Audio-Realtime and CosyVoice: list, get details, update (replace reference audio keeping the voice ID), delete to free quota"
      },
      "model_support": {
        "singapore": ["qwen-audio-3.1-tts-plus", "qwen-audio-3.1-tts-flash", "qwen-audio-3.0-tts-plus", "qwen-audio-3.0-tts-flash", "cosyvoice-v3-plus", "cosyvoice-v3-flash"],
        "china_north_2_additions": ["cosyvoice-v3.5-plus", "cosyvoice-v3.5-flash", "cosyvoice-v2"]
      },
      "billing": "Voice creation is free. Synthesis with a cloned voice bills at the target model's normal rate. (Contrast: the omni-voice-cloning API referenced from the translation page charges $0.01 per voice.)",
      "limits": "1,000 custom voices per account, shared between cloning and design across all models; creation fails at the cap until voices are deleted. Created voices remain valid by default (no stated expiry).",
      "harness_relevance": "Enables a persistent house voice for Hermes with no training. Operational constraint: the voice ID is model-scoped, so switching TTS models silently breaks existing voices (InvalidParameter / Engine error 411)."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/voice-design",
      "title": "Voice design",
      "purpose": "Generate a brand-new voice from a natural-language description, preview it, then use it for synthesis.",
      "facts": {
        "api": "client.audio.voice_design.create(target_model=..., voice_prompt='...', preview_text='...', preferred_name='announcer', language='en', parameters={'sample_rate':24000,'response_format':'wav'}) -> voice_id plus preview_audio.data (Base64 WAV)",
        "region": "China North 2 (Beijing) only - requires a cn-beijing key and base_url https://cn-beijing.maas.qwencloudapi.com/api/v1",
        "prompt_dimensions": ["gender", "age band (child 5-12, teen 13-18, young adult 19-35, middle-aged 36-55, senior 55+)", "pitch", "speed", "emotion", "timbre characteristics (resonant, crisp, husky, mellow, deep)", "use case (news, advertising, audiobook, animation, assistant, documentary)"],
        "prompt_rules": "be specific, combine dimensions, describe perceptible qualities, do not request imitation of a real person, be concise; the same description can yield different voices, so generate several and compare previews",
        "engine": "CosyVoice voice design is powered by FunAudioGen-VD"
      },
      "model_support": ["qwen-audio-3.1-tts-plus", "qwen-audio-3.1-tts-flash", "qwen-audio-3.0-tts-plus", "qwen-audio-3.0-tts-flash", "cosyvoice-v3.5-plus", "cosyvoice-v3.5-flash", "cosyvoice-v3-plus", "cosyvoice-v3-flash"],
      "billing": "Voice creation is free; synthesis with a designed voice bills at the target model's rate.",
      "limits": "voice_prompt <= 500 characters (Chinese or English only); preview_text 15-200 characters (Chinese or English only); 1,000 custom voices per account shared with cloning; voice bound to target_model; designed voices do not support dialect instructions.",
      "harness_relevance": "Lets Hermes mint a distinct persona voice from text with no sample audio, but only against the Beijing endpoint - a real blocker if the agent holds only a Singapore or Token Plan key."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/voice-list/cosyvoice",
      "title": "CosyVoice voice list",
      "purpose": "Catalog of CosyVoice system voices per model, with per-voice SSML / Instruct / Timestamp flags and region availability.",
      "facts": {
        "structure": "One table per model version: cosyvoice-v3-flash, cosyvoice-v3-plus (offset ~20672), cosyvoice-v2 (offset ~23130). Columns: Scenario | Name + voice parameter + attribute + age + language | Feature support (SSML / Instruct / Timestamp) | Sample | Supported regions. Scenario buckets include social companionship, child voice, smart toys, dialects, poetry recitation, telesales, customer service, voice assistant.",
        "representative_voices_v3": ["longanyang (sunny young man 20-30, benchmark)", "longanhuan_v3 (energetic female, 9 Chinese dialects)", "longanhuan", "longhuhu_v3 (girl 6-10)", "longpaopao_v3 (bubble voice 6-15)", "longjiaxin_v3 (elegant Cantonese female)", "longlaotie_v3 (Northeastern male)", "longshange_v3 (Northern Shaanxi male)", "longyingxiao_v3 (telesales female)", "longxiaochun_v3 (voice assistant female)", "longyumi_v3 (YUMI)"],
        "v2_voices": "loong*_v2 English / Japanese / Korean set (loongabby_v2, loongannie_v2, loongandy_v2, loongdavid_v2, loongkyong_v2, loongtomoka_v2, loongtomoya_v2 ...) with SSML, Instruct and Timestamp all unsupported; China North 2 only",
        "instruct_format": "Instruct text must be Chinese and follow fixed templates ending in a period: 你说话的情感是<emotion>。 / 你正在进行<场景>，你说话的情感是<emotion>。 / 你现在说话的角色是<角色>，你说话的情感是<emotion>。 / 请用<方言>表达。 Emotions: neutral, fearful, angry, sad, surprised, happy, disgusted",
        "timestamps_flag": "word_timestamp_enabled (enableWordTimestamp in the Java SDK)"
      },
      "model_support": "cosyvoice-v3-flash, cosyvoice-v3-plus, cosyvoice-v2 (cosyvoice-v3.5-* ship no system voices - cloned or designed only)",
      "billing": "Not stated on this page.",
      "limits": "Region gating is per voice: many v3 voices are China North 2 (Beijing) only, some are Singapore + Beijing. Only voices marked SSML-supported may be used with enable_ssml.",
      "harness_relevance": "These IDs are CosyVoice-only, lowercase snake_case (longanyang, longanhuan_v3) and fail on qwen-audio-* models. Instruct strings are Chinese-only and format-sensitive, so the template table is worth hardcoding rather than prompting."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/voice-list/qwen-audio-tts",
      "title": "Qwen-Audio-TTS voice list",
      "purpose": "System voices for the Qwen-Audio-TTS family plus downloadable 500+ base-voice catalogs for the 3.0 models.",
      "facts": {
        "structure": "Sections per model: qwen-audio-3.1-tts-plus (4 flagship voices), qwen-audio-3.1-tts-flash (tabs: multilingual and dialect / premium Chinese / premium English / additional system / additional language), qwen-audio-3.0-tts-plus, qwen-audio-3.0-tts-flash. Rows give Name, Voice ID, gender, and SSML / instruction control / timestamps flags.",
        "representative_3_1_voices": ["longanlingxin_v3.1 (female)", "xunanchuan_v3.1 (male)", "longanhuan_v3.1 (female)", "longanfengyue_v3.1 (female)"],
        "language_hints": "Array with a single code: ja, ko, fr, de, pt, it, vi, id, ar, es, ms, ru, th, tl, plus Chinese dialect codes such as zh-sh; omit for Mandarin/English; ['other'] as fallback. Example: {\"text\":\"侬好，今朝天气蛮好。\",\"voice\":\"longanlingxin_v3.1\",\"language_hints\":[\"zh-sh\"]}",
        "error_semantics": "A voice not supported by the model returns InvalidParameter, e.g. [cosyvoice:]Engine error [411]: TTS speak operation failed",
        "base_voices": "qwen-audio-3.0-tts-plus and -flash each expose 500+ cloned base voices named qwen-audio-3.0-tts-{plus|flash}-{suffix}, distributed as .xlsx lists plus a shared preview .zip"
      },
      "model_support": ["qwen-audio-3.1-tts-plus", "qwen-audio-3.1-tts-flash", "qwen-audio-3.0-tts-plus", "qwen-audio-3.0-tts-flash"],
      "billing": "Not stated on this page.",
      "limits": "Region gating: multilingual/dialect, premium English and additional-language voices are available in Singapore + Beijing; all other categories are China North 2 (Beijing) only. qwen-audio-3.1-tts-plus offers only 4 system voices.",
      "harness_relevance": "longanhuan_v3.1 is the voice used in every Singapore example, making it the safest default for a Hermes skill. Premium Chinese/English voices are Beijing-only, so a Singapore-keyed agent is limited to the multilingual and dialect set."
    },
    {
      "url": "https://docs.qwencloud.com/developer-guides/speech/voice-list/qwen-tts",
      "title": "Qwen-TTS voice list",
      "purpose": "Voice catalog for Qwen3-TTS realtime (qwen3-tts-flash-realtime) and non-realtime (qwen3-tts-flash) synthesis.",
      "facts": {
        "structure": "Two sections: 'Real-time speech synthesis' for qwen3-tts-flash-realtime and 'Non-real-time speech synthesis' for qwen3-tts-flash (starts at char ~11834). Columns: voice Name (which is also the voice parameter), description, supported languages.",
        "naming": "The voice parameter is the capitalized English name itself: Cherry, Serena, Ethan, Chelsie, Momo, Vivian, Moon, Maia, Kai, Nofish, Bella, Jennifer, Ryan, Katerina, Aiden, Eldric Sage, Mia, Mochi, Bellona, Vincent, Bunny, Neil, Elias, Arthur, Nini, Seren, Pip, Stella, Bodega, Sonrisa, Alek, Dolce, Sohee, Ono Anna, Lenn, Emilien, Andre, Radio Gol",
        "dialect_voices": ["Jada (Shanghainese)", "Dylan (Beijing)", "Li (Nanjing)", "Marcus (Shaanxi)", "Roy (Southern Min)", "Peter (Tianjin)", "Sunny (Sichuan)", "Eric (Sichuan)", "Rocky (Cantonese)", "Kiki (Cantonese)"],
        "common_languages": "Chinese (Mandarin), English, French, German, Russian, Italian, Spanish, Portuguese, Japanese, Korean for nearly every voice"
      },
      "model_support": ["qwen3-tts-flash-realtime", "qwen3-tts-flash"],
      "billing": "Not stated on this page.",
      "limits": "Fixed catalog: no cloning, no design, no instruction control, no SSML (per tts-models). Dialect voices cover only their named dialect plus the shared 10 languages.",
      "harness_relevance": "Lowest-friction voice set for Hermes: memorable IDs (Cherry, Ethan, Serena) with no model-voice compatibility traps, at the cost of all expressive controls."
    }
  ],
  "cross_cutting_findings": [
    "Token Plan does expose speech: /token-plan/best-practices/integration-overview lists speech synthesis at https://token-plan.maas.qwencloudapi.com/api/v1/services/audio/tts/SpeechSynthesizer, speech recognition at https://token-plan.maas.qwencloudapi.com/api/v1/services/aigc/multimodal-generation/generation, and real-time voice at wss://token-plan.maas.qwencloudapi.com/api-ws/v1/realtime?model=qwen-audio-3.0-realtime-plus. Speech sits outside the OpenAI/Anthropic-compatible text protocols, so agents reach it through a Slash Command, Skill or Agent wrapper; the doc's tool table names the Hermes path as ~/.hermes/skills/media/<skill>/SKILL.md.",
    "None of the 13 speech pages mention Token Plan. They only document {region}.maas.qwencloudapi.com pay-as-you-go endpoints in Singapore and China North 2 (Beijing); plan coverage has to be inferred from the Token Plan integration overview, not from the speech guides.",
    "Keys and endpoints are not interchangeable: DashScope-endpoint calls bill pay-as-you-go and do not consume Token Plan Credits, while sk-sp- keys work only against token-plan.maas.qwencloudapi.com. Mismatching them is the classic 401 (see /developer-guides/preparation/api-key).",
    "Two transports, one family: Qwen-Audio-TTS and CosyVoice keep the same model ID across WebSocket (/api-ws/v1/inference) and HTTP (/api/v1/services/audio/tts/SpeechSynthesizer); Qwen models encode transport in the ID (-realtime = WebSocket). HTTP is the only path that needs no SDK.",
    "Audio is always retrieved indirectly: non-streaming HTTP returns a URL valid 24 h, SSE returns Base64 chunks, WebSocket returns binary frames. No response embeds raw audio bytes in JSON.",
    "Three voice mechanisms with different economics: system voices (free, catalog-bound), voice cloning (free creation, model-bound, 1,000/account), voice design (free creation, Beijing only, 500-char prompt), plus the separate omni-voice-cloning API at $0.01/voice used by LiveTranslate.",
    "Region gating is the sharpest operational constraint: CosyVoice entirely, voice design entirely, cosyvoice-v3.5-*, cosyvoice-v2 and most premium qwen-audio-3.1-tts-flash voices are China North 2 (Beijing) only. Singapore, the Token Plan region, gets Qwen-Audio-TTS 3.1/3.0, cosyvoice-v3-plus/flash and Qwen3-TTS.",
    "Streaming semantics differ per family and are not interchangeable: TTS uses run-task/continue-task/finish-task with task-started/task-finished; LiveTranslate uses session.update/input_audio_buffer.append/session.finish with session.created/session.finished and response.text.delta (response.text.text on 3.5). Closing LiveTranslate without session.finish loses the last segment.",
    "Billing units are mostly undocumented on these pages. The only concrete numbers: LiveTranslate 7 tokens/s input audio, 12.5 tokens/s output audio, 0.5 tokens per 32x32 px image; omni voice cloning $0.01/voice. TTS per-character or per-second pricing appears nowhere in this set - it lives in /developer-guides/getting-started/pricing.",
    "No numeric RPM/TPM/concurrency quota appears on any of the 13 pages; all delegate to /developer-guides/administration/rate-limits. The only hard numbers are engineering guidance: 60 s idle close, 1.5-2x peak pool sizing, 100/150/200 concurrent tasks per 4/8/16 vCPU server, 1,000-voice account cap.",
    "Headline language counts are not TTS capability: qwen-audio-3.1-tts-flash system voices are Mandarin + English only, while its cloned voices cover ~23 languages plus 21 Chinese dialects; qwen3-tts-flash voices share a fixed 10-language set; LiveTranslate's 60 languages are translation, not synthesis."
  ],
  "gaps": [
    "No TTS price or billing unit (per character / per 10k characters / per audio second) on tts, tts-models, realtime-streaming or any voice-list page - all defer to /developer-guides/getting-started/pricing, which was out of scope for this reader.",
    "No numeric rate limits (RPM, TPM, concurrent connections or tasks) on any assigned page; all point to /developer-guides/administration/rate-limits.",
    "Whether individual speech model IDs are covered by Token Plan Credits is not stated on the speech pages; the Token Plan integration overview lists a TTS interface but not the permitted model IDs or Credits per call.",
    "ASR audio input requirements (formats, sample rates, max duration and size) are only on the asr / asr-realtime pages, not on speech-to-text-models.",
    "The SSML page documents no maximum text length; per-segment and cumulative length limits live in the per-model client-events API pages (qwen-audio-tts/client-events, cosyvoice/client-events), which were not assigned.",
    "The qwen-audio-3.1-tts-flash premium Chinese/English and additional-language voice tables rendered with empty preview cells, so those voice IDs could not be enumerated - only the four multilingual voices are named.",
    "qwen3-tts-flash-realtime and -flash sections list the same voice names; whether every voice exists on both variants is implied but not stated explicitly.",
    "The Token Plan integration overview was fetched as supporting evidence, outside the 13 assigned URLs; its speech-synthesis and realtime-voice sub-pages (/token-plan/best-practices/speech-synthesis, /realtime-voice) were not read, so exact Token Plan model IDs and Credit rates remain unverified."
  ]
}
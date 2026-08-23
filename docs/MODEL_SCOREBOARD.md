# Model scoreboard

Personal field notes from testing models on a single DGX Spark.

This is not a universal leaderboard. It is a practical “what would I actually run?” table.

| Model | Best use | Context tested | Speed feel | Verdict |
|---|---|---:|---|---|
| DeepSeek V4 Flash IQ2XXS DS4 | huge MoE / tool-heavy reasoning experiments | 128K | slower raw decode, wild capability | keeper with guardrails |
| Laguna S 2.1 NVFP4 | daily-driver long-context endpoint | 250K | steady | keeper |
| Qwen3.6 35B-A3B NVFP4 | coding / agent throughput | 262K | fast aggregate | keeper |
| Qwen3.8 27B NVFP4 | new Qwen coding / multimodal-capable agent experiments | 262K | moderate single stream, good C8 aggregate | promising experiment |
| Qwen3.5 122B-A10B NVFP4 | large Qwen MoE / concise agent experiments | 128K | surprisingly usable but heavy | experiment |
| Qwen Coder Next NVFP4 | coding experiments | varies | very fast for active size | tool/reasoning quirks need care |
| Qwen3.6 27B NVFP4 | lightweight experiments | high | slower than hoped on our setup | not production |

## Current recommended starting points

## Selection cheat sheet

Use this when someone asks “what should I run first?” rather than asking for a leaderboard.

| If you want | Start with | Why |
|---|---|---|
| fastest stable coding-agent endpoint | Qwen3.6 35B-A3B NVFP4 + RedHatAI DSpark | strong aggregate throughput, 262K context, mature recipe |
| long-context daily driver | Laguna S 2.1 NVFP4 + DFlash | stable memory profile and production feel at very long context |
| maximum “it runs at home” capability | DeepSeek V4 Flash IQ2 GGUF via DS4 | huge MoE experience, but needs watchdog/admission guardrails |
| NVIDIA long-context testbed | Nemotron 3.5 Lightning 30B-A3B NVFP4 + DSpark | million-token-class context and interesting hybrid architecture |
| newer Qwen experiment | Qwen3.8 27B NVFP4 + built-in MTP | clean serving, multimodal path, but not our fastest single-stream model |
| larger MoE experiment | Qwen3.5 122B-A10B NVFP4 | surprisingly usable, but leaves less headroom for multiple users |
| lightweight Qwen test | Qwen3.6 27B NVFP4 | useful for comparison, not our preferred production choice |

For a new Spark owner, the order is usually: verify hardware, run a known-good small model, then choose between Laguna for long-context stability and Qwen3.6 35B for fast agent throughput.

### Biggest model that actually ran at home

Use DeepSeek V4 Flash through DS4 if you want the “how is this running on one Spark?” experience. It needs stronger guardrails than vLLM models: memory admission, a watchdog with boot grace, and a proxy if you want an OpenAI-compatible family/agent endpoint.

Recipe:

https://github.com/sojufx/DeepSeek-V4-Flash-One-Spark-Stable-Serve

### Daily driver

Use Laguna S 2.1 if you care about long-context stability and production feel.

Recipe:

https://github.com/sojufx/Laguna-S-2.1-DGX-Spark-Recipe

### Fast coding / agent model

Use Qwen3.6 35B-A3B NVFP4 if you care about aggregate throughput and coding-agent shape.

Recipe:

https://github.com/sojufx/Qwen3.6-35B-NVFP4-DGX-Spark-Recipe

### New Qwen 27B long-context experiment

Use Qwen3.8 27B NVFP4 if you want to test the newer Qwen coding/agent family on one Spark with 262K context, built-in MTP, Qwen XML tools, and experimental multimodal support. It is not the fastest model on raw single-stream decode in our early run, but it is clean to serve and has a nice quality/context/simplicity shape.

Recipe:

https://github.com/sojufx/Qwen3.8-27B-NVFP4-DGX-Spark-Recipe

### Large Qwen MoE experiment

Use Qwen3.5 122B-A10B NVFP4 if you want to test a larger Qwen MoE on a single Spark. It can be concise and useful in agent workflows, but it is heavier than Laguna and Qwen3.6 35B, so treat it as an experiment before making it daily production.

Recipe:

https://github.com/sojufx/Qwen3.5-122B-A10B-DFlash-DGX-Spark-Recipe

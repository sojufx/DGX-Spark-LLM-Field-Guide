# Model scoreboard

Personal field notes from testing models on a single DGX Spark.

This is not a universal leaderboard. It is a practical “what would I actually run?” table.

| Model | Best use | Context tested | Speed feel | Verdict |
|---|---|---:|---|---|
| Mistral 5 Nano (NemoChonk 95B-A7B) NVFP4 | smartest on one Spark: reasoning, agents, vision | 1M | 60 tok/s single, 139 at 4 users | keeper, current production |
| Qwen4 35B-A3B NVFP4 (+ Lean checkpoint) | fastest daily driver: coding, agents, vision | 262K | 259 tok/s single, 685 at 4 users | keeper, fastest; previous production |
| Qwen3.8 Flash-Next FP4 (TensorFold) | 177B-class MoE on one Spark | 262K | 153 tok/s single, 403 at 4 users | keeper |
| DeepSeek V4 Flash IQ2XXS DS4 | huge MoE / tool-heavy reasoning experiments | 128K | slower raw decode, wild capability | keeper with guardrails |
| Laguna S 2.1 NVFP4 | daily-driver long-context endpoint | 250K | steady | keeper |
| Qwen3.6 35B-A3B NVFP4 | coding / agent throughput | 262K | fast aggregate | keeper |
| Qwopus3.8 27B Flash NVFP4 | quality-first dense Qwen coding / multimodal agent | 262K | DFlash2 K=16 | keeper |
| Qwen3.5 122B-A10B NVFP4 | large Qwen MoE / concise agent experiments | 128K | surprisingly usable but heavy | experiment |
| Qwen Coder Next NVFP4 | coding experiments | varies | very fast for active size | tool/reasoning quirks need care |
| Qwen3.6 27B NVFP4 | lightweight experiments | high | slower than hoped on our setup | not production |

## Current recommended starting points

## Selection cheat sheet

Use this when someone asks “what should I run first?” rather than asking for a leaderboard.

| If you want | Start with | Why |
|---|---|---|
| fastest stable coding-agent endpoint | Qwen4 35B-A3B NVFP4 + DFlash2 (SGLang) | 259 tok/s single, 685 at 4 users, 262K context, prefix cache; Lean checkpoint thinks ~49% less |
| previous fast agent endpoint (vLLM) | Qwen3.6 35B-A3B NVFP4 + RedHatAI DSpark | strong aggregate throughput, 262K context, mature recipe |
| long-context daily driver | Laguna S 2.1 NVFP4 + DFlash | stable memory profile and production feel at very long context |
| maximum “it runs at home” capability | DeepSeek V4 Flash IQ2 GGUF via DS4 | huge MoE experience, but needs watchdog/admission guardrails |
| NVIDIA long-context testbed | Nemotron 3.5 Lightning 30B-A3B NVFP4 + DSpark | million-token-class context and interesting hybrid architecture |
| quality-first dense Qwen | Qwopus3.8 27B Flash NVFP4 + DFlash2 K=16 | my NVFP4 conversion with BF16 LM head, vision and MTP kept |
| larger MoE experiment | Qwen3.5 122B-A10B NVFP4 | surprisingly usable, but leaves less headroom for multiple users |
| lightweight Qwen test | Qwen3.6 27B NVFP4 | useful for comparison, not our preferred production choice |

For a new Spark owner, the order is usually: verify hardware, run a known-good small model, then start with Qwen4 35B-A3B for fast agent throughput, or Laguna for long-context stability.

### Biggest model that actually ran at home

Use DeepSeek V4 Flash through DS4 if you want the “how is this running on one Spark?” experience. It needs stronger guardrails than vLLM models: memory admission, a watchdog with boot grace, and a proxy if you want an OpenAI-compatible family/agent endpoint.

Recipe:

https://github.com/sojufx/DeepSeek-V4-Flash-One-Spark-Stable-Serve

### Daily driver

Use Laguna S 2.1 if you care about long-context stability and production feel.

Recipe:

https://github.com/sojufx/Laguna-S-2.1-DGX-Spark-Recipe

### Fast coding / agent model

Use Qwen4 35B-A3B NVFP4 on SGLang with RadixArk's DFlash2 drafter: 259 tok/s single, 685 tok/s at 4 users, 262K context, prefix caching. My Lean checkpoint thinks about 49% less at the same eval score.

Recipe:

https://github.com/sojufx/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe

Lean checkpoint:

https://huggingface.co/sojufx/Qwen4-35B-A3B-Lean-NVFP4

On vLLM, Qwen3.6 35B-A3B NVFP4 is still a solid choice:

https://github.com/sojufx/Qwen3.6-35B-NVFP4-DGX-Spark-Recipe

### Quality-first dense Qwen 27B

Use Qwopus3.8 27B Flash with my ModelOpt NVFP4 conversion (BF16 language-model head, vision and MTP weights kept) and the DFlash2 drafter at K=16 on SGLang, 262K context. A quality-first target paired with a speed-first drafter; the target verifies every token.

Recipe:

https://github.com/sojufx/Qwen3.8-27B-NVFP4-DGX-Spark-Recipe

### Large Qwen MoE experiment

Use Qwen3.5 122B-A10B NVFP4 if you want to test a larger Qwen MoE on a single Spark. It can be concise and useful in agent workflows, but it is heavier than Laguna and Qwen3.6 35B, so treat it as an experiment before making it daily production.

Recipe:

https://github.com/sojufx/Qwen3.5-122B-A10B-DFlash-DGX-Spark-Recipe

# Compatibility matrix

These are field observations, not guarantees. Treat each row as a starting point and always verify against the linked recipe.

## Base stack

| Component | Practical baseline | Notes |
|---|---|---|
| Hardware | DGX Spark / GB10, 128GB unified memory | Linux usually sees about 121GB usable |
| OS | Ubuntu 24.04 / DGX OS 7.x | keep NVIDIA kernel, driver, and CUDA packages coherent |
| Driver | NVIDIA 580.x | current local serving path uses driver 580.173.02 successfully |
| CUDA | 13.x | most current NVFP4/Blackwell recipes expect CUDA 13 |
| Python | 3.12 | common requirement for recent vLLM environments |
| Architecture env | `CUTE_DSL_ARCH=sm_121a` | required by some CuteDSL/NVFP4 paths; use only where a recipe asks for it |

## Model/runtime field matrix

| Model family | Engine tested | What worked | Watch out for |
|---|---|---|---|
| Laguna S 2.1 NVFP4 | vLLM 0.26/0.27 | FP8 KV, prefix caching, DFlash, capped prefill | giant prefill shapes can spike unified memory |
| Qwen3.6 35B-A3B NVFP4 | vLLM 0.27.2 nightly | RedHatAI DSpark K=8, FP8 KV, 262K context; auto backend selected FlashInfer CUTLASS plus Triton FP8 | mixed-precision trunk/draft backends are sensitive to global overrides |
| Qwen3.8 27B NVFP4 | vLLM 0.27.2 nightly | built-in MTP, vision-capable serving path, 262K context | single-stream speed was weaker than Qwen3.6 35B in our runs |
| Ling 3.0 Flash | SGLang Spark-adapted path / model-specific vLLM fork | INT4/FP4 variants can serve, MTP helps | memory growth and context/concurrency tuning need close monitoring |
| DeepSeek V4 Flash IQ2 GGUF | DwarfStar/DS4 | one-Spark 685B-class MoE serving with guardrails | high TTFT, limited concurrent sequences, needs watchdog/admission control |
| Nemotron 3.5 Lightning 30B-A3B NVFP4 | vLLM 0.27 | DSpark, FP8 KV, Marlin MoE, FlashInfer Mamba path, very long context | Mamba cache flags and draft checkpoint must match exactly |
| Qwen3.5 122B-A10B NVFP4 | vLLM 0.26 | usable larger MoE experiment | heavier than daily-driver models; less headroom for four users |
| Ornith 1.5 35B-A3B NVFP4 | vLLM 0.27.2 nightly | reasoning/tool-call parsers, 262K context, FP8 KV | requires recent runtime and correct XML/reasoning parser |

## Backend selection notes

| Backend/path | Good for | Caution |
|---|---|---|
| Auto selection | first choice for supported checkpoints | log what it selected so you can reproduce it |
| Marlin | conservative fallback, broad compatibility | can leave throughput on the table versus fused Blackwell paths |
| FlashInfer CUTLASS | fast NVFP4 MoE on supported builds | may reject or break mixed-precision draft layers if forced globally |
| Triton FP8 | useful FP8 draft/MoE path | validate quality and stability alongside speed |
| CuteDSL / TRTLLM paths | promising Blackwell kernels | version-sensitive; JIT and architecture pins matter |

## Version-change rules

Before moving a production model to a new vLLM release:

1. Build a separate environment.
2. Launch on a different port.
3. Confirm model loading, tool calls, reasoning output, and streaming.
4. Benchmark C1/C4 and a long-context prompt.
5. Watch memory through several real conversations.
6. Only then repoint production.

Never judge a new runtime by whether the model loads. Judge it by how it behaves after a large prefill and several concurrent sessions.

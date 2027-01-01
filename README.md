# DGX Spark LLM Field Guide

Practical notes, configs, and benchmarks from running local LLMs on a single NVIDIA DGX Spark / GB10.

> Tiny box. Huge memory. Very easy to anger.

## What this is

This repo is a field guide for people serving local models on DGX Spark with vLLM, NVFP4/FP8 models, long context, speculative decoding, and OpenAI-compatible agent workloads.

It is not an official leaderboard. It is a living notebook of things that worked, things that crashed, and configs that survived real use.

## Start here

- [Getting started](docs/GETTING_STARTED.md)
- [Operations runbook](docs/OPS_RUNBOOK.md)
- [Troubleshooting playbook](docs/TROUBLESHOOTING.md)
- [Compatibility matrix](docs/COMPATIBILITY_MATRIX.md)
- [Client integration](docs/CLIENT_INTEGRATION.md)
- [Memory planning](docs/MEMORY_PLANNING.md)
- [Security checklist](docs/SECURITY_CHECKLIST.md)
- [DGX Spark survival guide](docs/SURVIVAL_GUIDE.md)
- [Safe vLLM configs](configs/VLLM_SAFE_CONFIGS.md)
- [Benchmark methodology](docs/BENCHMARK_METHOD.md)
- [Benchmark kit](benchmarks/fixed_decode_bench.py)
- [Model scoreboard](docs/MODEL_SCOREBOARD.md)
- [Community results](COMMUNITY_RESULTS.md)
- [Blog-style survival guide](docs/DGX_SPARK_SURVIVAL_GUIDE.md)
- [Glossary](docs/GLOSSARY.md)
- [Recipe template](templates/RECIPE_TEMPLATE.md)

## Published recipes

| Recipe | Best use | Context | Notes |
|---|---|---:|---|
| [Mistral 5 Nano Lean (NemoChonk 95B-A7B) NVFP4 DGX Spark Recipe](https://github.com/sojufx/Mistral5-Nano-Lean-NVFP4-DGX-Spark) | current production — smartest daily driver on one Spark: coding, reasoning, agents, vision, 1M context | 1M | my [Lean NVFP4 checkpoint](https://huggingface.co/sojufx/NemoChonk-Nano-95B-A7B-Lean-NVFP4) (~60% fewer thinking tokens, 2.5–2.8× faster real-world completion) + retrained Lean drafter (`drafter5.safetensors`), `sm_121a` CUDA kernels (`moe4` v2 up to 16 tok / 8 users thanks to `@pos-ei-don`, `nemo_gdp_cuda`, `nemo_sparse_w2`, `nemo_dense_nvfp4`), NVFP4 drafter + 32K head, Hybrid GPU Suffix; **126.3 tok/s** single (code, 114.9 prose, up to **139.2 JSON**), **243.9 tok/s** at 4 users |
| [Agnes 3.1 Pro (198B-A8.3B) NVFP4 DGX Spark Recipe](https://github.com/sojufx/Agnes-3.1-Pro-NVFP4-DGX-Spark) | 198B MoE + 51B SSD n-gram table on one Spark: coding, vision, tool calling, 262K context | 262K | my [NVFP4+MXFP8+FP8 PLE checkpoint](https://huggingface.co/sojufx/Agnes-3.1-Pro-NVFP4) + [MXFP8 DFlash2 drafter](https://huggingface.co/sojufx/Agnes-3.1-Pro-DFlash2-MXFP8), SGLang file-backed SSD PLE mmap (with `.ready` fast-reload), bit-exact `LoopDedup` (`-11.25 GiB` RAM), GB10 FlashInfer MXFP8 tactics + `hot49152` draft head, INT8 `HC_W8`, narrow BF16 GEMV (`BA1`); **71+ tok/s** single (code, **83–84 tok/s** JSON, thinking off), **150–160 tok/s** aggregate at 4 users |
| [Mistral 5 Nano (NemoChonk 95B-A7B) NVFP4 DGX Spark Recipe](https://github.com/sojufx/Mistral5-NemoChonk-Nano-NVFP4-DGX-Spark) | full-thinking 95B-A7B reference build: reasoning, agents, vision, 1M context | 1M | Mistral's vLLM fork + my SM121 patches, my [NVFP4 checkpoint](https://huggingface.co/sojufx/NemoChonk-Nano-95B-A7B-Preview-NVFP4), sparse 4-bit `nemo_moe4` + overlap, MTP; ~91+ tok/s single, ~204+ tok/s at 4 users |
| [Qwen4 35B-A3B NVFP4 DGX Spark Recipe](https://github.com/sojufx/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe) | fastest daily driver: coding, agents, vision | 262K | SGLang day-0, RadixArk DFlash2, prefix cache; 259 tok/s single, 685 tok/s at 4 users. Optional [Lean checkpoint](https://huggingface.co/sojufx/Qwen4-35B-A3B-Lean-NVFP4): ~49% less thinking, same eval |
| [Qwen3.8 Flash-Next FP4-Local DGX Spark Recipe](https://github.com/sojufx/Qwen3.8-Flash-Next-FP4-Local-DGX-Spark-Recipe) | NVIDIA's FP4-Local checkpoint, plain stack | 262K | exact MTP K=3, FP8 KV, 4 slots, vision and tools, localhost-only backend |
| [DeepSeek V4 Flash One-Spark Stable Serve](https://github.com/sojufx/DeepSeek-V4-Flash-One-Spark-Stable-Serve) | huge MoE / DeepSeek at home | 128K | DS4 native server, memory admission guard, watchdog, OpenAI-compatible proxy |
| [Laguna S 2.1 DGX Spark Recipe](https://github.com/sojufx/Laguna-S-2.1-DGX-Spark-Recipe) | daily-driver long-context endpoint | 250K | stable memory profile, DFlash, prefix cache |
| [Ling 3.0 Flash DGX Spark Recipe](https://github.com/sojufx/Ling-3.0-Flash-DGX-Spark-Recipe) | Ling 3.0 Flash on one Spark | 256K | vLLM Ling path, MTP=1, FP8 KV, prefix cache, thinking off |
| [Qwopus3.8 27B Flash NVFP4 DGX Spark Recipe](https://github.com/sojufx/Qwen3.8-27B-NVFP4-DGX-Spark-Recipe) | quality-first dense Qwen coding / multimodal agent | 262K | my [ModelOpt NVFP4 conversion](https://huggingface.co/sojufx/Qwopus3.8-27B-Flash-NVFP4) (BF16 LM head, vision/MTP kept), SGLang DFlash2 K=16 |
| [Qwen3.5 122B A10B DFlash DGX Spark Recipe](https://github.com/sojufx/Qwen3.5-122B-A10B-DFlash-DGX-Spark-Recipe) | large Qwen MoE / concise agent experiments | 128K | vLLM 0.26, NVFP4, MTP/DFlash notes, heavier than Laguna |
| [Nemotron 3.5 Lightning 30B-A3B NVFP4 DGX Spark Recipe](https://github.com/sojufx/Nemotron-3.5-Lightning-30B-A3B-NVFP4-DGX-Spark-Recipe) | NVIDIA long-context MoE testbed | 1M | vLLM 0.27, NVIDIA DSpark, FP8 KV, Marlin MoE, Mamba/FlashInfer path |
| [Qwen3.6 35B NVFP4 DGX Spark Recipe](https://github.com/sojufx/Qwen3.6-35B-NVFP4-DGX-Spark-Recipe) | fast coding / agent workload | 262K | native vLLM 0.27, RedHatAI DSpark K=8, FP8 KV, Marlin MoE |
| [Ornith 1.5 35B-A3B NVFP4 DGX Spark Recipe](https://github.com/sojufx/Ornith-1.5-35B-A3B-NVFP4-DGX-Spark) | agentic coding / tool use / long-horizon work | 262K | native vLLM 0.27.2, NVFP4, Marlin MoE, FlashInfer, FP8 KV, qwen3_xml parser, medium thinking |
| [Qwen3.8 Flash-Next FP4 TensorFold Recipe](https://github.com/sojufx/sojufx-Qwen3.8-Flash-Next) | 177B-class MoE on one Spark | 262K | TensorFold v1.3.7 + my kernel/draft-head changes, FP8 KV, images/PDF/video; 153 tok/s single, 403 tok/s at 4 users |

## Rules of thumb

Before changing a model, runtime, or backend, read the [Getting started](docs/GETTING_STARTED.md), [Compatibility matrix](docs/COMPATIBILITY_MATRIX.md), [Memory planning](docs/MEMORY_PLANNING.md), and [Benchmark methodology](docs/BENCHMARK_METHOD.md) pages.

1. Use FP8 KV for serious long-context serving.
2. Cap prefill with `--max-num-batched-tokens`.
3. Do not blindly max `--gpu-memory-utilization`.
4. Prefix caching matters for agents.
5. Speculative decoding is model-specific.
6. Benchmark real outputs, not 5-token screenshots.
7. After hard OOM behavior, clean shutdown and full power cycle can matter.

## Why this exists

DGX Spark is a strange and wonderful little machine. Its 128GB unified memory makes long-context local LLMs possible, but also means bad memory spikes can affect the whole box.

The goal here is simple: make Spark recipes reproducible instead of mystical.

## Contribute your results

Open an issue with:

- hardware
- model
- vLLM version
- context length
- KV dtype
- speculative decoding config
- C1/C2/C4 throughput
- long-context behavior
- crash/OOM notes

If enough people share results, this repo can become a practical map for single-Spark local inference.

## License

Apache-2.0.

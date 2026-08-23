# Glossary

Short definitions for terms used throughout this guide.

## Hardware/memory

**GB10**: NVIDIA Grace Blackwell architecture used by DGX Spark.

**Unified memory**: CPU and GPU share one physical memory pool. GPU allocation failures can become system-wide problems.

**UMA**: unified memory architecture.

**KV cache**: stored attention key/value state for ongoing contexts. Long context and many concurrent sequences consume more of it.

**FP8 KV**: stores KV state in 8-bit floating-point format to reduce memory and sometimes improve throughput. It can affect accuracy without proper scaling/validation.

**Working set**: weights plus cache plus activations plus runtime buffers needed at a moment in time.

## Serving

**vLLM**: common OpenAI-compatible inference engine used by most recipes here.

**SGLang**: another inference engine; some model families publish Spark-adapted paths for it.

**OpenAI-compatible API**: HTTP interface resembling `/v1/chat/completions` and `/v1/models`.

**TTFT**: time to first token. Important for how responsive an agent feels.

**TPOT**: time per output token during decoding.

**ITL**: inter-token latency, often reported as p50/p99.

**Prefill**: processing input tokens before generation begins.

**Chunked prefill**: splits large prompt processing into chunks to reduce memory spikes.

**Prefix caching**: reuses processed prompt prefixes across requests. Very useful for agent loops.

**Continuous batching**: mixes new requests into the decode loop instead of waiting for a fixed batch boundary.

**CUDA graphs**: captured execution graphs that reduce launch overhead. They consume additional memory.

**Enforce eager**: disables CUDA graph capture/use. Sometimes useful for debugging.

## Quantization

**NVFP4**: NVIDIA 4-bit floating-point format targeting Blackwell hardware.

**MXFP4**: mixed/block-scale 4-bit floating-point format.

**INT4/AWQ/GPTQ**: integer or weight-only 4-bit approaches.

**W4A16**: 4-bit weights with 16-bit activations/compute.

**W4A4**: 4-bit weights and 4-bit activation/compute path, usually requiring compatible kernels.

**GGUF**: llama.cpp-family model container/quantization format.

**IQ/Q quantizations**: GGUF quantization families with different size/quality tradeoffs.

## Speculative decoding

**Speculative decoding**: a smaller/draft path proposes multiple tokens that the target verifies in parallel.

**Draft model**: separate checkpoint used to propose candidate tokens.

**MTP**: multi-token prediction, often built into a checkpoint as a native draft head.

**DFlash**: draft/speculative method used by several long-context recipes.

**DSpark**: DeepSeek/NVIDIA-associated speculative decoding approach used by several recipes.

**K / num_speculative_tokens**: number of draft positions attempted per step. Larger K is not always faster because rejected drafts waste work.

**Acceptance rate**: fraction or expected number of proposed tokens accepted. The key determinant of whether speculation pays off.

## Backends/kernels

**Marlin**: broadly compatible quantized kernel path, sometimes slower than fused Blackwell alternatives.

**FlashInfer**: Blackwell-focused inference kernel stack used by several vLLM paths.

**CuteDSL**: CUDA DSL-based kernel path used by some NVFP4/MoE configurations.

**TRTLLM path**: TensorRT-LLM-compatible kernel route exposed by some builds.

**MoE backend**: implementation selected for mixture-of-experts layers. Mixed-precision target/draft checkpoints can make global overrides fragile.

## Agents/tools

**Tool calling**: model emits structured arguments for the client to execute.

**Tool-call parser**: converts model-native syntax into OpenAI-style `tool_calls`.

**Reasoning parser**: separates hidden chain-of-thought from final visible content.

**Reasoning effort**: client/server hint controlling how much thinking the model performs.

**Finish reason**: why generation stopped, such as `stop`, `length`, or `tool_calls`.

**Truncation**: output ended because of a token cap, often causing broken JSON or incomplete diffs.

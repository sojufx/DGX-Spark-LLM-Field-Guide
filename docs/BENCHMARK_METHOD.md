# Benchmark methodology

The goal is not to produce the biggest screenshot number. The goal is to understand whether a model feels good as a real local endpoint.

This repo includes a reusable fixed-prompt runner in [`benchmarks/fixed_decode_bench.py`](../benchmarks/fixed_decode_bench.py).

## Minimum useful tests

| Test | Why |
|---|---|
| C1 short decode | baseline single-user speed |
| C2/C4 concurrency | family/team serving behavior |
| long-context decode | whether speed collapses after a large prefix |
| warm prefix repeat | agent-loop behavior |
| code-shaped output | coding agent usefulness |
| prose-shaped output | chat/reasoning behavior |

## Avoid misleading benchmarks

Do not rely on:

- 3-token or 5-token completions
- one lucky prompt
- only cold starts
- only warm starts
- only single stream
- only leaderboard prompts

## Suggested output sizes

Use at least:

```text
128 generated tokens
```

For better comparison:

```text
500 generated tokens
```

## Report these fields

```text
hardware:
vLLM version:
model:
draft model:
context length:
KV dtype:
gpu memory utilization:
max num seqs:
max num batched tokens:
speculative config:
C1 tok/s:
C2 aggregate tok/s:
C4 aggregate tok/s:
long-context tok/s:
TTFT:
notes:
```

## Example commands

Single user, 512-token output:

```bash
python3 benchmarks/fixed_decode_bench.py \
  --api http://127.0.0.1:8000/v1/chat/completions \
  --key "$VLLM_API_KEY" \
  --model ornith \
  --prompt generic \
  --concurrency 1 \
  --max-tokens 512 \
  --repeat 2
```

Four concurrent users:

```bash
python3 benchmarks/fixed_decode_bench.py \
  --api http://127.0.0.1:8000/v1/chat/completions \
  --key "$VLLM_API_KEY" \
  --model ornith \
  --prompt code_edit \
  --concurrency 4 \
  --max-tokens 512 \
  --repeat 2
```

Run all built-in prompt shapes after major backend or draft changes:

```bash
python3 benchmarks/fixed_decode_bench.py \
  --api http://127.0.0.1:8000/v1/chat/completions \
  --key "$VLLM_API_KEY" \
  --model ornith \
  --all-prompts \
  --concurrency 1 \
  --max-tokens 512 \
  --repeat 2
```

Discard the first cold run when JIT/backend warmup is expected. Do not discard failures.

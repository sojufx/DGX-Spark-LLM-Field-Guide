# Memory planning on unified memory

On DGX Spark, GPU memory pressure and Linux memory pressure are the same emergency. Plan for peak working set, not just weight size.

## What consumes memory

A serving process usually includes:

```text
base weights
draft/speculator weights
KV cache reservation
activation/workspace memory
CUDA graphs
runtime/JIT caches
tokenizer/model metadata
system/desktop services
page cache and temporary prefill spikes
```

Model file size is not the deployment size. Quantized weights may be 20GB while the full serving working set is much larger.

## Use runtime numbers first

The startup log is more reliable than hand math:

```text
GPU KV cache size: ...
Maximum concurrency for ... tokens per request: ...
Loading weights took ...
```

After warmup, check real pressure:

```bash
free -h
vmstat 1 5
ps aux --sort=-rss | head
```

Focus on `available`, not merely `free`.

## Rough planning formula

For a rough upper bound:

```text
deployment memory =
  weights
  + draft weights
  + KV cache reservation
  + activation/JIT/CUDA-graph overhead
  + desktop/system reserve
```

KV cost depends on layer count, KV heads, head dimension, dtype, sequence count, and architecture. Two models with the same parameter count can have very different KV costs.

Useful simplification:

```text
KV bytes per token = bytes_per_element * kv_elements_per_layer * layers
```

FP8 KV roughly halves the storage compared with BF16/FP16 KV, but it does not eliminate attention compute or activation spikes.

## Starting points

These are conservative field defaults for first launch:

| Situation | Start with |
|---|---|
| unknown large model | utilization 0.55 to 0.60, sequences 2, batched tokens 2048 |
| known stable daily driver | utilization 0.65 to 0.75, sequences 8 to 16, batched tokens 4096 to 8192 |
| four interactive users | leave headroom; do not assume everyone uses short prompts |
| 250K+ context | FP8/equivalent KV and strict prefill caps |
| speculative decoding | include draft memory and failed-draft compute in your plan |

Then increase one knob at a time.

## Context is not concurrency

If startup reports:

```text
Maximum concurrency for 262,144 tokens per request: 19x
```

that does not mean nineteen users can each send 262K-token requests simultaneously with no latency cost. It means KV capacity exists under that idealized calculation.

Interactive reality also includes attention time, queueing, prefill spikes, draft verification, and CPU/GPU contention.

## Memory creep versus normal growth

Normal:

- memory rises as conversations occupy KV blocks
- prefix cache grows with repeated agent prefixes
- allocator retains workspace after large prefills

Investigate:

- memory continues rising with idle sessions
- every small request adds a large irreversible increment
- swap grows steadily
- service survives but SSH/dashboard becomes sluggish

Compare three runs:

```text
fresh restart, no traffic
warm server, short chats
warm server, long-context agents
speculative decoding off/on
```

If only the experimental speculative path leaks, roll back the drafter/backend before blaming the target model.

## Emergency budget

Keep enough available memory for SSH, logs, dashboard, and clean shutdown. On a production Spark I avoid designs that intentionally consume nearly all 121GB.

A useful warning line:

```bash
free -h | awk 'NR==2 && $7 ~ /G/ {print $7}'
```

Better yet, alert outside the model process so a wedged inference server cannot silence the monitor.

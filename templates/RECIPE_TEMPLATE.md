# Recipe template

Copy this file when publishing a new model recipe. Fill every section you can. If a value is unknown, say unknown rather than inventing a number.

## Summary

One paragraph explaining what this recipe does and who should use it.

## Verified setup

| Item | Value |
|---|---|
| Hardware | DGX Spark / GB10, 128GB unified memory |
| Date verified | YYYY-MM-DD |
| Model | org/model or local checkpoint name |
| Quantization | NVFP4, FP8, AWQ, GGUF, etc. |
| Draft/speculator | org/model or built-in |
| Runtime | vLLM/SGLang/DS4 version or commit |
| Python/CUDA | Python X.Y / CUDA X.Y |
| Max context tested | number |
| API surface | OpenAI-compatible or other |

## Download

```bash
export HF_HOME=/opt/huggingface
hf download <org>/<model> \
  --local-dir /opt/huggingface/models/<local-name>
```

List any additional draft model downloads here.

## Environment install

```bash
uv venv ~/recipe-env --python 3.12
uv pip install --python ~/recipe-env/bin/python \
  "<exact-runtime-version>" --torch-backend=auto
```

Include forks, patches, native servers, or extra dependencies only when necessary.

## Launcher

Use absolute paths where possible:

```bash
#!/usr/bin/env bash
set -euo pipefail

MODEL=/opt/huggingface/models/<local-name>
DRAFT=/opt/huggingface/models/<draft-name>

exec ~/recipe-env/bin/vllm serve "$MODEL" \
  --host 0.0.0.0 \
  --port 8000 \
  --served-model-name ornith \
  --api-key "${VLLM_API_KEY:?Set VLLM_API_KEY}" \
  --tensor-parallel-size 1 \
  --trust-remote-code \
  --max-model-len <number> \
  --gpu-memory-utilization <number> \
  --max-num-seqs <number> \
  --max-num-batched-tokens <number> \
  --kv-cache-dtype fp8_e4m3 \
  --enable-prefix-caching \
  --enable-chunked-prefill
```

Remove flags the model does not support. Add tool/reasoning parser flags only after testing them.

## Expected startup

Paste representative startup lines:

```text
Loading weights took ...
GPU KV cache size: ...
Maximum concurrency for ... tokens per request: ...
Application startup complete.
```

## Smoke test

```bash
curl http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $VLLM_API_KEY" \
  -d '{
    "model": "ornith",
    "messages": [{"role":"user","content":"Say ready."}],
    "max_tokens": 32,
    "temperature": 0
  }'
```

## Benchmark

Use the repository benchmark kit and report median results, not best-case screenshots.

| Test | Aggregate tok/s | Per-stream tok/s | Notes |
|---|---:|---:|---|
| C1, 512-token output |  |  |  |
| C2, 512-token output |  |  |  |
| C4, 512-token output |  |  |  |
| Long-context prompt |  |  |  |

Include the exact command used.

## Memory profile

Record these after warmup:

```text
system memory total:
system memory used:
available memory:
KV pool reported by runtime:
maximum full-context concurrency:
swap used:
```

## Known issues

List real issues observed, even if unresolved:

```text
issue:
trigger:
workaround:
upstream/reference:
```

## Rollback

Provide the exact commands or backup path needed to return to the previous production model.

## Autostart

Explain the systemd unit name and whether it starts automatically after reboot.

## Credits and sources

Credit upstream model authors, quantizers, engine maintainers, and community discoveries. Link the original recipe or discussion when one exists.

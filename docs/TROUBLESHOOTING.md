# Troubleshooting playbook

Use this page as a symptom-first map. Check the cheapest explanations before changing five settings at once.

## Fast triage order

Run these checks before touching model flags:

```bash
systemctl status your-vllm-service --no-pager
ss -ltnp | grep ':8000' || true
free -h
df -h /
dmesg -T | tail -100
journalctl -u your-vllm-service -n 200 --no-pager
```

Then verify the endpoint locally:

```bash
curl http://127.0.0.1:8000/v1/models \
  -H "Authorization: Bearer $VLLM_API_KEY"
```

If local works but remote fails, the problem is usually networking, firewall, proxy, DNS, or authentication rather than the model.

## Symptom map

| Symptom | Likely causes | First fixes |
|---|---|---|
| Service is active but port is closed | still loading, startup failed earlier, wrong port, engine dead | wait for `Application startup complete`, check service log, confirm `--port`, look for traceback |
| SSH dies during long prefill | unified-memory spike, OOM pressure, aggressive batch/prefill | stop service, lower `max-num-batched-tokens`, lower concurrency, reduce context or GPU utilization |
| System memory climbs slowly during chat | KV cache growth, conversation accumulation, draft/cache overhead, leak in experimental path | restart between tests, inspect running requests, compare with speculative decoding off |
| Whole box locks under load | prefill working set exceeds safe headroom | cap prefill first, then sequences, then utilization; test at shorter context |
| Model loads but requests hang | dead engine, queue saturation, oversized prompt, tool parser loop | check logs for `EngineDeadError`, inspect active/waiting metrics, send a tiny non-tool request |
| Empty response after retries | wrong reasoning/tool parser, thinking-only output, max tokens too low, malformed template kwargs | disable reasoning temporarily, try matching parser from recipe, raise output cap for complex tasks |
| Hermes says provider failed | endpoint unreachable, auth mismatch, unsupported parameter, context overflow | curl same endpoint/key/model, simplify request, check gateway/provider logs |
| OpenCode/Hermes truncates tool calls | output token cap, huge generated file, continuation retries exhausted | increase client output cap for hard jobs, make agent write smaller chunks, keep server context unchanged |
| Public URL fails but LAN works | tunnel down, origin mismatch, Cloudflare timeout, auth layer changed | test local endpoint, test direct LAN endpoint, inspect tunnel logs |
| Speed drops with several users | expected batching tradeoff, long-context attention cost, KV pressure | measure aggregate and per-stream separately, tune `max-num-seqs` by workload |
| Machine feels slow after repeated OOM | power/clock recovery state, bad kernel regression, background process stuck | clean shutdown, brief AC-power removal, boot known-good kernel, restore last good launcher |
| New nightly crashes on startup | backend/model architecture mismatch | pin last working version, remove new backend override, restore backup launcher |

## Startup log lines that matter

Good signs:

```text
Loading weights took ...
GPU KV cache size: ...
Maximum concurrency for ... tokens per request: ...
Application startup complete.
```

Also record which MoE/backend paths were selected, for example:

```text
NvFp4 MoE backend
Fp8 MoE backend
AttentionBackendEnum...
```

Bad signs:

```text
EngineDeadError
CUDA out of memory
Model architectures ... are not supported
no kernel image is available for execution on the device
```

For an unsupported draft-model architecture, do not keep restarting the same config. Either upgrade to a build that supports it or roll back to the known-good drafter.

## Memory emergency checklist

1. Stop the inference service if SSH still works.
2. Kill any stray benchmark, downloader, editor, or duplicate vLLM process.
3. Run `free -h`; ignore cached memory unless available memory is also low.
4. Restart with conservative values:

```bash
--gpu-memory-utilization 0.55
--max-num-seqs 2
--max-num-batched-tokens 2048
--kv-cache-dtype fp8_e4m3
```

5. Reintroduce one variable at a time.

Do not treat a lucky successful load as proof of production stability. A model can load and still die on the first large prefill.

## Rollback rule

Before every experiment, save the launcher:

```bash
cp -a start-vllm.sh start-vllm.sh.bak-before-$(date +%Y%m%dT%H%M%S)
```

If the machine becomes unusable or users notice latency, restore the last known-good file instead of debugging in place.

## When it is the network

Check this sequence:

1. Is the process listening?
2. Does local `curl` work?
3. Does LAN IP work?
4. Does DNS/domain resolve to the right origin?
5. Is the tunnel/proxy running?
6. Are API key and model name identical at every hop?
7. Did Cloudflare timeout on a very long generation?

A public reverse proxy often needs its own timeouts and streaming behavior checked separately from vLLM.

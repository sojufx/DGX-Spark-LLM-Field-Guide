# Client integration guide

vLLM is only half of the system. The client must send a request shape the server and parser actually understand.

## Endpoint layout

A practical setup separates three audiences:

| Audience | Example endpoint | Notes |
|---|---|---|
| Local admin | `http://127.0.0.1:8000/v1` | safest for tests and benchmarking |
| LAN clients | `http://<spark-ip>:8000/v1` | still require an API key |
| Public/family users | `https://your-domain/v1` | put HTTPS, auth, limits, and logging in front |

Keep the same `--served-model-name` across environments if you do not want every client to change its model name during failover.

## OpenAI-compatible smoke test

Test the exact hostname clients will use:

```bash
curl https://your-domain/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $VLLM_API_KEY" \
  -d '{
    "model": "ornith",
    "messages": [{"role":"user","content":"Say ready."}],
    "max_tokens": 64,
    "temperature": 0
  }'
```

If this works but an agent fails, compare:

- base URL
- API key
- model name
- max output tokens
- reasoning/thinking parameters
- tool schema
- streaming setting

## Tool calls

The server parser must match the checkpoint's emitted format. A wrong parser can silently turn tool calls into prose.

Common patterns seen in our recipes:

| Model/checkpoint family | Useful parser pattern |
|---|---|
| Qwen coder/tool models | `qwen3_coder` or newer XML-specific parser |
| Qwen models emitting XML tool calls | `qwen3_xml` |
| Reasoning checkpoints with `<think>` blocks | matching `qwen3` or model-specific reasoning parser |
| Laguna/poolside-style serving | use the parser named by the model recipe |

Enable tool choice only after a direct test proves the model emits parseable calls.

## Thinking and reasoning controls

Reasoning improves some hard tasks and destroys perceived speed on simple ones.

Server-side default:

```bash
--default-chat-template-kwargs '{"enable_thinking":true}'
```

For light agent work, prefer a request-level override rather than disabling reasoning globally:

```json
{
  "model": "ornith",
  "messages": [],
  "chat_template_kwargs": {
    "enable_thinking": false
  },
  "max_tokens": 2048,
  "temperature": 0
}
```

For coding agents, keep a higher cap available for hard jobs. A permanent tiny cap causes truncated edits; a permanent huge cap wastes tokens on easy replies.

Practical tiers:

| Workload | Suggested behavior |
|---|---|
| greeting, lookup, formatting | thinking off or low effort, modest max tokens |
| ordinary code edit | low/medium reasoning, enough room for complete diff |
| architecture/debugging | medium/high reasoning and larger output cap |
| long-horizon agent task | high cap plus continuation rules and smaller file writes |

If the provider rejects `reasoning_effort=minimal`, normalize it to `low` at the gateway/proxy and decide whether that request should also disable thinking.

## Hermes/OpenCode patterns

For agent harnesses:

1. Set the endpoint, key, and served model name explicitly.
2. Use a realistic default output cap, not a tiny one.
3. Allow per-task override of reasoning effort and max tokens.
4. Keep `show_tool_calls` visible locally for debugging until tool calls are stable.
5. If long files truncate, instruct the agent to write sections instead of one enormous tool call.
6. Watch server active/waiting counts when a job appears stuck.

A useful local proxy rule is to normalize unsupported values before they reach vLLM:

```text
minimal -> low
minimal + simple request -> enable_thinking false
explicit medium/xhigh -> preserve user intent
```

Do not hide all provider errors from the user. Log enough detail server-side to distinguish auth failure, context overflow, parser failure, and timeout.

## Cloudflare/public access

Recommended order:

1. Bind vLLM locally or to LAN only.
2. Put HTTPS/reverse proxy/tunnel in front.
3. Add identity or access control.
4. Add rate limiting and request-size limits.
5. Keep API keys out of repositories and shell history.
6. Test streaming, long generation timeout, and disconnect behavior.

Public endpoints should never rely on obscurity alone. A public URL without identity/rate limiting becomes someone else's GPU.

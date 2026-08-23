# Security checklist

DGX Spark is powerful enough that an exposed endpoint is not a toy leak. Secure it like a small production server.

## Minimum baseline

- Do not expose raw vLLM directly to the internet.
- Always set an API key, even on LAN.
- Keep model downloads and configs owned by a dedicated non-root user.
- Separate public, family/LAN, and admin paths.
- Back up launcher and systemd configuration before experiments.
- Keep secrets out of git, screenshots, tweets, and shell history.

## Network exposure ladder

| Level | Binding/access | Appropriate for |
|---|---|---|
| private test | `127.0.0.1`, strong key | benchmarks and debugging |
| home LAN | LAN IP/interface, strong key | trusted devices |
| controlled public | HTTPS tunnel, identity, rate limit | family/friends or demo users |
| open public | not recommended without hardening | avoid unless you really operate a service |

## Authentication

vLLM supports bearer keys:

```bash
--api-key "${VLLM_API_KEY:?Set VLLM_API_KEY}"
```

Store the value in a protected environment file or secret manager, not in a public recipe:

```bash
sudo install -m 600 /dev/null /etc/default/vllm-secret
sudoedit /etc/default/vllm-secret
```

Systemd example:

```ini
[Service]
EnvironmentFile=/etc/default/vllm-secret
ExecStart=/home/your-user/bin/start-vllm.sh
```

The secret file itself should contain:

```text
VLLM_API_KEY=strong-value
```

Rotate keys if they were ever committed, shared in chat, or included in a support screenshot.

## Reverse proxy and tunnels

In front of vLLM, add:

```text
TLS termination
identity or access policy
request body size limits
rate limiting
generation/streaming timeouts
logging without prompt/API-key leakage
```

Cloudflare Tunnel is convenient, but it is not a substitute for authentication. Test both short and multi-minute streamed generations through the same path users will hit.

## Remote SSH

Prefer key authentication over passwords.

Useful checks:

```bash
sudo sshd -T | grep -E 'passwordauthentication|permitrootlogin|maxauthtries'
last -a | head
journalctl -u ssh -n 100 --no-pager
```

If password login stays enabled on a home network, use a unique strong password, disable direct root SSH, and keep router exposure closed.

## Supply chain hygiene

Only run remote code with `--trust-remote-code` when you actually trust the checkpoint repository. Prefer pinned revisions and verify unusual forks.

Before using a community quantization or drafter:

1. Check publisher history.
2. Compare config/tokenizer files against the base model.
3. Download completely.
4. Run offline quality probes.
5. Benchmark stability before exposing it to others.

A malicious or malformed checkpoint is a much bigger risk than a slow benchmark result.

## Logging

Log enough to debug:

```text
timestamp
client/source
endpoint
model name
status
latency
prompt/output token totals
finish reason
```

Avoid logging:

```text
API keys
full prompts unless required and protected
sensitive tool outputs
user file contents
```

## Incident quick response

If an unauthorized client appears:

1. Stop or firewall the endpoint.
2. Rotate the API key.
3. Review proxy and vLLM logs.
4. Check running processes and disk space.
5. Restart from a known-good launcher/config.
6. Close the accidental exposure before reopening service.

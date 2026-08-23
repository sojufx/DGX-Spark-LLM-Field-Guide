# Getting started with DGX Spark LLM serving

This is the shortest path from a freshly booted DGX Spark / GB10 to a stable OpenAI-compatible local LLM endpoint. The later model recipes assume these basics are already working.

## What you need

- NVIDIA DGX Spark / GB10 with 128GB unified memory
- DGX OS or Ubuntu with the NVIDIA 580+ driver and CUDA 13 runtime support
- At least 100GB free NVMe space for medium/large quantized models
- A wired network connection for first setup and heavy downloads
- A non-root user with sudo access
- An NVIDIA account if you want gated models from Hugging Face or NVIDIA repositories

## First boot

Connect power and Ethernet, let the machine boot, then use either the DGX Dashboard or SSH.

The dashboard usually appears on:

```text
http://localhost
http://<spark-ip>
http://dgx.local
```

If the browser does not find it, find the DHCP address on your router or connect a display for the out-of-box experience.

From another machine, verify SSH:

```bash
ssh your-user@<spark-ip>
```

Then run the basic health checks:

```bash
hostnamectl
free -h
df -h /
nvidia-smi
```

Expected shape:

```text
GPU name: NVIDIA GB10
Driver: 580.x or newer
CUDA Version: 13.x
Unified memory: about 121Gi usable by Linux
```

Do not worry that `nvidia-smi` reports unified-memory usage as `Not Supported`; check real memory pressure with `free -h`.

## NVIDIA stack and version sync

DGX Spark is sensitive to mixed versions. The important rule is: keep the system NVIDIA stack coherent, then install Python inference stacks into isolated environments.

Check the installed stack:

```bash
nvidia-smi --query-gpu=name,driver_version --format=csv
uname -r
cat /etc/os-release | grep PRETTY_NAME
dpkg -l | grep -E "dgx-release|cuda-toolkit|libnvidia-compute" | head
```

Keep DGX OS, kernel, driver, and CUDA packages synced through NVIDIA's repository rather than hand-picking unrelated GPU packages:

```bash
sudo apt update
apt list --upgradable
sudo apt full-upgrade
sudo apt autoremove
sudo reboot
```

After reboot:

```bash
uname -r
nvidia-smi
systemctl status nvidia-persistenced.service --no-pager
```

Practical compatibility notes:

- Current single-Spark recipes here target CUDA 13 and Python 3.12.
- Install vLLM in its own virtual environment or `uv` environment.
- Do not upgrade the driver, CUDA, vLLM, FlashInfer, and model checkpoint at the same time.
- Some NVFP4/MoE paths require `CUTE_DSL_ARCH=sm_121a`; use it only where the recipe says so.
- If an update breaks startup, choose the previous NVIDIA kernel from GRUB and roll back the bad package before trying experiments again.

For production machines, I do updates in this order: back up the working launcher, stop the inference service, apply system updates, reboot, run health checks, restart the service, then benchmark.

## Prepare storage and model cache

Large quantized checkpoints fill disks quickly. Put the Hugging Face cache on the large NVMe partition:

```bash
mkdir -p /opt/huggingface/hub
sudo chown -R "$USER:$USER" /opt/huggingface
```

Persist it in your shell profile:

```bash
echo 'export HF_HOME=/opt/huggingface' >> ~/.bashrc
source ~/.bashrc
```

Download a model with the Hugging Face CLI:

```bash
hf download <org>/<model> --local-dir /opt/huggingface/models/<model-name>
```

Or, on older CLI versions:

```bash
huggingface-cli download <org>/<model> --local-dir /opt/huggingface/models/<model-name>
```

Before serving, confirm enough space and that all shards are complete:

```bash
df -h /opt/huggingface
du -sh /opt/huggingface/models/*
find /opt/huggingface/models/<model-name> -maxdepth 1 -type f -name '*.safetensors' -printf '%s %f\n' | sort -n
```

A partial download can waste an hour of debugging later.

## Install vLLM safely

Use one environment per major experiment. This keeps a known-good production server alive while you test a new nightly.

With Python:

```bash
python3 -m venv ~/vllm-env
source ~/vllm-env/bin/activate
python -m pip install --upgrade pip
python -m pip install "vllm==<recipe-version>" --torch-backend=auto
```

Or with `uv`:

```bash
uv venv ~/vllm-env --python 3.12
uv pip install --python ~/vllm-env/bin/python "vllm==<recipe-version>" --torch-backend=auto
```

Replace `<recipe-version>` with the exact version from the model recipe. Nightlies are excellent for new Blackwell features, but they are not the place to learn whether your storage or authentication works.

Verify the environment:

```bash
~/vllm-env/bin/vllm --version
~/vllm-env/bin/python - <<'PY'
import torch
print(torch.__version__)
print(torch.cuda.is_available())
print(torch.cuda.get_device_name(0))
PY
```

## Start with a conservative server

Use this pattern for a first launch. It is deliberately safer than a maximum-throughput config.

```bash
~/vllm-env/bin/vllm serve /opt/huggingface/models/<model-name> \
  --host 127.0.0.1 \
  --port 8000 \
  --served-model-name ornith \
  --api-key change-this-key \
  --tensor-parallel-size 1 \
  --trust-remote-code \
  --max-model-len 131072 \
  --gpu-memory-utilization 0.60 \
  --max-num-seqs 4 \
  --max-num-batched-tokens 4096 \
  --kv-cache-dtype fp8_e4m3 \
  --enable-prefix-caching \
  --enable-chunked-prefill
```

When it is up, test from another terminal:

```bash
curl http://127.0.0.1:8000/v1/models \
  -H "Authorization: Bearer change-this-key"

curl http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer change-this-key" \
  -d '{
    "model": "ornith",
    "messages": [{"role":"user","content":"Say ready."}],
    "max_tokens": 32,
    "temperature": 0
  }'
```

Once this passes, move to a published recipe instead of inventing a high-performance config from zero.

## Watch the right things

While the server loads and serves, keep these open:

```bash
watch -n 2 free -h
```

Service logs:

```bash
journalctl -u your-vllm-service -f
```

Or, for a file-backed service:

```bash
tail -f /home/$USER/vllm-production.log
```

Important startup lines:

```text
Loading weights took ...
GPU KV cache size: ...
Maximum concurrency for ... tokens per request: ...
Application startup complete.
```

If memory approaches the ceiling during prefill, lower these first:

1. `--max-num-batched-tokens`
2. `--max-num-seqs`
3. `--gpu-memory-utilization`
4. `--max-model-len`
5. speculative decoding depth or draft model

## Make it survive reboots

Create a launcher script, then point systemd at it.

Example `/home/your-user/bin/start-vllm.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

export VLLM_API_KEY="${VLLM_API_KEY:?Set VLLM_API_KEY}"
exec /home/your-user/vllm-env/bin/vllm serve \
  /opt/huggingface/models/your-model \
  --host 0.0.0.0 \
  --port 8000 \
  --served-model-name ornith \
  --api-key "$VLLM_API_KEY"
```

Make it executable:

```bash
chmod +x /home/your-user/bin/start-vllm.sh
```

Example `/etc/systemd/system/vllm.service`:

```ini
[Unit]
Description=vLLM production endpoint
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=your-user
Environment=VLLM_API_KEY=change-this-key
ExecStart=/home/your-user/bin/start-vllm.sh
Restart=always
RestartSec=10
TimeoutStopSec=60

[Install]
WantedBy=multi-user.target
```

Enable it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now vllm.service
systemctl status vllm.service --no-pager
```

Now the same model returns automatically after power loss or reboot.

## Network exposure and safety

For private testing, bind to loopback:

```bash
--host 127.0.0.1
```

For family LAN access, bind to all interfaces but still require an API key:

```bash
--host 0.0.0.0
--api-key strong-production-key
```

For public access, put HTTPS, rate limiting, and identity controls in front of vLLM. Do not expose a raw vLLM port directly to the internet.

## Recommended learning order

1. Verify `nvidia-smi`, memory, disk, and SSH.
2. Sync DGX OS and NVIDIA packages once, then stop changing them.
3. Download one known-good model completely.
4. Launch with conservative vLLM settings.
5. Run a fixed-output benchmark, not a five-token demo.
6. Add systemd autostart and backups.
7. Move to a published model-specific recipe.
8. Change only one variable at a time.

## Recovery after a bad crash

Stop the service cleanly if possible:

```bash
sudo systemctl stop vllm.service
```

Check logs and memory:

```bash
journalctl -u vllm.service -n 200 --no-pager
free -h
dmesg -T | tail -100
```

If the box survived repeated hard OOM lockups and now feels slow, do a clean shutdown, briefly unplug AC power, plug it back in, and boot again. Then restore your last known-good launcher before running more experiments.

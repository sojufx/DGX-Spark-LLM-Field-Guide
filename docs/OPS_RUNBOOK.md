# Operations runbook

This is the routine I use to keep a Spark useful after experiments, updates, and crashes.

## Golden rules

1. Always know which launcher is production.
2. Back up the launcher before every experiment.
3. Change system packages, runtime version, model weights, and serving flags separately.
4. Do not benchmark immediately after changing everything.
5. Restore the known-good launcher before debugging a broken state.

## Before an experiment

Record current state:

```bash
date
hostnamectl
uname -r
nvidia-smi
free -h
df -h /
systemctl status your-vllm-service --no-pager
```

Save the launcher:

```bash
cp -a /home/$USER/bin/start-vllm.sh \
  /home/$USER/bin/start-vllm.sh.bak-before-$(date +%Y%m%dT%H%M%S)
```

Optional state snapshot:

```bash
git -C ~/model-configs status --short
sha256sum /home/$USER/bin/start-vllm.sh
```

## Safe update flow

### 1. Stop inference cleanly

```bash
sudo systemctl stop your-vllm.service
```

Confirm the process exited:

```bash
ps aux | grep -E '[v]llm|[d]s4-server'
free -h
```

### 2. Update system packages

```bash
sudo apt update
apt list --upgradable
sudo apt full-upgrade
sudo apt autoremove
```

Read the upgrade list. On DGX Spark, watch for changes to:

- Linux NVIDIA kernel image/modules
- NVIDIA driver libraries
- CUDA toolkit meta-packages
- DGX OS release/dashboard packages

### 3. Reboot and verify

```bash
sudo reboot
```

After reboot:

```bash
uname -r
nvidia-smi
systemctl status nvidia-persistenced.service --no-pager
free -h
df -h /
```

### 4. Restart service and smoke-test

```bash
sudo systemctl start your-vllm.service
tail -f /home/$USER/vllm-production.log
```

Then send a small request and one realistic 256-token request before declaring the update complete.

## Runtime upgrades

Create a new environment instead of upgrading production in place:

```bash
uv venv ~/vllm-next --python 3.12
uv pip install --python ~/vllm-next/bin/python \
  "vllm==<new-version>" --torch-backend=auto
```

Point a test launcher at `~/vllm-next/bin/python`. Keep the old launcher untouched until the new one passes C1/C4 and long-context checks.

## Backup and rollback

Minimum backup set:

```text
production launcher script
systemd unit file
proxy/tunnel config
vLLM environment name/version
model directory name/checkpoint revision
benchmark command used
last known-good benchmark results
```

Rollback launcher:

```bash
cp -a start-vllm.sh.bak-before-TIMESTAMP start-vllm.sh
sudo systemctl restart your-vllm.service
```

Rollback kernel:

1. Reboot.
2. Open GRUB advanced options.
3. Select the previous `...-nvidia` kernel.
4. Verify `uname -r`.
5. Remove or hold the problematic package before rebooting normally.

## Routine health checks

Daily or before heavy use:

```bash
systemctl is-active your-vllm.service
curl -fsS http://127.0.0.1:8000/v1/models \
  -H "Authorization: Bearer $VLLM_API_KEY" >/dev/null && echo API_OK
free -h
df -h /
```

Disk warning thresholds:

| Free space | Action |
|---:|---|
| above 20% | normal |
| 10 to 20% | clean old downloads/checkpoints soon |
| below 10% | stop downloads and delete failed experiments |
| below 5% | do not start large models |

## Clean shutdown after hard hangs

If the machine survives repeated hard OOM lockups and feels nerfed:

```bash
sudo shutdown now
```

Wait for full shutdown, briefly unplug AC power, plug it back in, then boot clean. Afterward, verify clocks, temperature, fan behavior, and a short benchmark before resuming production.

## Change-control checklist

For every material change, write down:

```text
change:
reason:
backup path:
rollback command:
expected improvement:
actual result:
stability notes:
keep or revert:
```

This takes two minutes and saves hours when three experiments blur together.

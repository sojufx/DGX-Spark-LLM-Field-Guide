#!/usr/bin/env python3
"""Fixed-prompt decode benchmark for OpenAI-compatible servers."""

import argparse
import json
import os
import statistics
import threading
import time
import urllib.request


PROMPTS = {
    "generic": "Write a compact Python function that validates an email address, then explain the edge cases.",
    "code_edit": """Fix this bug with a minimal patch.

The bot opens BUY orders after the daily risk lock. If risk_locked is true, block new BUY
orders but allow SELL/close actions.

def should_place_order(signal, position, risk_locked):
    if signal == "SELL":
        return position.qty > 0
    if signal == "BUY" and position.qty == 0:
        return True
    if risk_locked:
        return False
    return False

Return the corrected function and three focused tests.""",
    "agent_tool": """You are a coding agent. Diagnose why a local OpenAI-compatible server truncates
long tool calls. Return JSON with keys root_cause, config_changes, verification_steps, risks.""",
    "long_context": """Review this production note and write a concise readiness assessment.

Hardware: single DGX Spark with 128GB unified memory.
Serving: OpenAI-compatible vLLM endpoint.
Needs: long-context agents, four family users, stable memory, prefix reuse.
Current risk: large prefills can spike unified memory.
""",
}


def one_request(api, api_key, model, prompt, max_tokens, temperature, timeout, index, results):
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
    }
    request = urllib.request.Request(
        api,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode())
    elapsed = time.perf_counter() - started
    usage = body.get("usage", {})
    completion_tokens = usage.get("completion_tokens")
    if completion_tokens is None:
        completion_tokens = len(body["choices"][0]["message"].get("content", "").split())
    results[index] = {
        "elapsed_s": elapsed,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": completion_tokens,
        "tok_s": completion_tokens / elapsed if elapsed else 0.0,
        "finish_reason": body.get("choices", [{}])[0].get("finish_reason"),
    }


def run_concurrency(args, prompt):
    results = {}
    threads = [
        threading.Thread(
            target=one_request,
            args=(
                args.api,
                args.key,
                args.model,
                prompt,
                args.max_tokens,
                args.temperature,
                args.timeout,
                index,
                results,
            ),
        )
        for index in range(args.concurrency)
    ]
    wall_started = time.perf_counter()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    wall = time.perf_counter() - wall_started
    total_tokens = sum(row["completion_tokens"] for row in results.values())
    per_stream = [results[index]["tok_s"] for index in sorted(results)]
    return {
        "concurrency": args.concurrency,
        "aggregate_tok_s": total_tokens / wall if wall else 0.0,
        "wall_s": wall,
        "per_stream_tok_s": per_stream,
        "prompt_tokens": [results[index].get("prompt_tokens") for index in sorted(results)],
        "completion_tokens": [results[index]["completion_tokens"] for index in sorted(results)],
        "finish_reason": [results[index]["finish_reason"] for index in sorted(results)],
    }


def print_row(row):
    streams = ", ".join(f"{value:.1f}" for value in row["per_stream_tok_s"])
    print(
        f"C{row['concurrency']}: aggregate={row['aggregate_tok_s']:.1f} tok/s "
        f"wall={row['wall_s']:.2f}s per_stream=[{streams}] finish={row['finish_reason']}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8000/v1/chat/completions")
    parser.add_argument("--key", default=os.environ.get("OPENAI_API_KEY", ""))
    parser.add_argument("--model", required=True)
    parser.add_argument("--prompt", choices=sorted(PROMPTS), default="generic")
    parser.add_argument("--all-prompts", action="store_true")
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--repeat", type=int, default=2)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()

    if not args.key:
        parser.error("set --key or OPENAI_API_KEY")

    names = sorted(PROMPTS) if args.all_prompts else [args.prompt]
    print(json.dumps({"api": args.api, "model": args.model, "max_tokens": args.max_tokens}))

    for name in names:
        print(f"\n=== {name} ===")
        rows = []
        for repeat in range(1, args.repeat + 1):
            print(f"run {repeat}/{args.repeat}")
            row = run_concurrency(args, PROMPTS[name])
            rows.append(row)
            print_row(row)
        medians = [row["aggregate_tok_s"] for row in rows]
        per_stream_medians = [statistics.median(row["per_stream_tok_s"]) for row in rows]
        print(
            f"median aggregate={statistics.median(medians):.1f} tok/s "
            f"median per-stream={statistics.median(per_stream_medians):.1f} tok/s"
        )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""EXP-007c: concurrent-client served throughput against one llama-server.

Starts one llama-server per thread count, fires C concurrent
/completion requests (fixed prompt, n_predict 128, temperature 0,
seed 42, mirroring the sweep payload), and records aggregate
generation throughput (total predicted tokens / batch wall time)
plus per-request rates from the server timings. 3 rounds per cell
after one warmup request. Writes one JSON document.
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def wait_health(port: int, timeout: float = 300.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(2)
    raise RuntimeError("server did not become healthy")


def one_request(port: int, prompt: str) -> dict:
    body = json.dumps(
        {"prompt": prompt, "n_predict": 128, "temperature": 0.0, "seed": 42}
    ).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/completion",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        data = json.loads(r.read())
    wall = time.time() - t0
    return {
        "tokens_predicted": data.get("tokens_predicted"),
        "timings": data.get("timings"),
        "wall_s": wall,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--server-bin", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--threads", type=int, nargs="+", default=[8, 16])
    ap.add_argument("--concurrency", type=int, nargs="+", default=[2, 4])
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--port", type=int, default=8093)
    args = ap.parse_args()

    results = {}
    for t in args.threads:
        proc = subprocess.Popen(
            [args.server_bin, "-m", args.model, "-t", str(t),
             "--host", "127.0.0.1", "--port", str(args.port)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            wait_health(args.port)
            one_request(args.port, args.prompt)  # warmup
            for c in args.concurrency:
                rounds = []
                for _ in range(args.rounds):
                    t0 = time.time()
                    with ThreadPoolExecutor(max_workers=c) as ex:
                        reqs = list(ex.map(lambda _: one_request(args.port, args.prompt), range(c)))
                    wall = time.time() - t0
                    total_tokens = sum(r["tokens_predicted"] for r in reqs)
                    rounds.append({
                        "wall_s": wall,
                        "total_tokens": total_tokens,
                        "aggregate_tok_s": total_tokens / wall,
                        "per_request": reqs,
                    })
                key = f"t{t}_c{c}"
                results[key] = {
                    "threads": t, "concurrency": c, "rounds": rounds,
                    "aggregate_tok_s_mean": sum(r["aggregate_tok_s"] for r in rounds) / len(rounds),
                }
                print(f"{key}: aggregate {results[key]['aggregate_tok_s_mean']:.2f} tok/s", flush=True)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
        time.sleep(3)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(results, indent=1))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

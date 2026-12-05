#!/usr/bin/env python3
"""EXP-007b: OS-level counters around served generation at t8 vs t16.

For each thread count: start llama-server (pinned build), warm up,
then drive 5 sequential /completion requests (sweep payload) while
recording, before and after: system-wide context switches
(/proc/stat ctxt), the server process's voluntary/nonvoluntary
context switches (/proc/<pid>/status), and the server process's
CPU time (/proc/<pid>/stat utime+stime). Also attempts
`perf stat` on the server for the request window and records
whether the VM permitted it. Writes one JSON document.
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

CLK = 100  # USER_HZ on x86_64 Linux


def read_ctxt() -> int:
    for line in Path("/proc/stat").read_text().splitlines():
        if line.startswith("ctxt"):
            return int(line.split()[1])
    raise RuntimeError("ctxt not found")


def read_proc(pid: int) -> dict:
    status = Path(f"/proc/{pid}/status").read_text()
    out = {}
    for line in status.splitlines():
        if line.startswith("voluntary_ctxt_switches"):
            out["voluntary"] = int(line.split()[1])
        elif line.startswith("nonvoluntary_ctxt_switches"):
            out["nonvoluntary"] = int(line.split()[1])
    stat = Path(f"/proc/{pid}/stat").read_text().split()
    out["cpu_ticks"] = int(stat[13]) + int(stat[14])
    return out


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
    with urllib.request.urlopen(req, timeout=3600) as r:
        return json.loads(r.read())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--server-bin", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--threads", type=int, nargs="+", default=[8, 16])
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--port", type=int, default=8094)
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
            perf = subprocess.Popen(
                ["perf", "stat", "-p", str(proc.pid), "-e",
                 "context-switches,cpu-migrations,page-faults", "sleep", "600"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            time.sleep(1)
            perf_permitted = perf.poll() is None
            before_sys, before_proc = read_ctxt(), read_proc(proc.pid)
            t0 = time.time()
            total_tokens = 0
            for _ in range(args.reps):
                resp = one_request(args.port, args.prompt)
                total_tokens += resp.get("tokens_predicted", 0)
            wall = time.time() - t0
            after_sys, after_proc = read_ctxt(), read_proc(proc.pid)
            perf_out = ""
            if perf_permitted:
                perf.terminate()
                try:
                    _, perf_out = perf.communicate(timeout=15)
                except subprocess.TimeoutExpired:
                    perf.kill()
            results[f"t{t}"] = {
                "threads": t,
                "reps": args.reps,
                "total_tokens": total_tokens,
                "wall_s": wall,
                "tok_s": total_tokens / wall,
                "sys_ctxt_delta": after_sys - before_sys,
                "proc_voluntary_delta": after_proc["voluntary"] - before_proc["voluntary"],
                "proc_nonvoluntary_delta": after_proc["nonvoluntary"] - before_proc["nonvoluntary"],
                "proc_cpu_s": (after_proc["cpu_ticks"] - before_proc["cpu_ticks"]) / CLK,
                "perf_permitted": perf_permitted,
                "perf_stat_stderr": perf_out.strip()[-2000:],
            }
            r = results[f"t{t}"]
            print(f"t{t}: {r['tok_s']:.2f} tok/s, proc ctxt/token "
                  f"{(r['proc_voluntary_delta'] + r['proc_nonvoluntary_delta']) / total_tokens:.1f}, "
                  f"cpu/wall {r['proc_cpu_s'] / wall:.2f}", flush=True)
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

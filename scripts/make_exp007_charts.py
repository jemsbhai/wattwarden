"""Generate the EXP-007 onset chart from the committed artifacts.

Usage: python scripts/make_exp007_charts.py --outdir <dir>
Writes fig2_onset.png: served Q4_0 throughput on the dense thread
grid (EXP-007a), mean of 5 with sd error bars.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()
    res = json.loads((REPO / "experiments/exp_007a_onset/results.json").read_text())
    pts = []
    for v in res.values():
        s = v["summary"]["gen_tok_s"]
        pts.append((v["condition"]["threads"], s["mean"], s["stdev"]))
    pts.sort()
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    es = [p[2] for p in pts]

    fig, ax = plt.subplots(figsize=(3.5, 2.5), dpi=300)
    ax.errorbar(xs, ys, yerr=es, marker="o", ms=3.5, lw=1.2,
                color="#1f77b4", ecolor="#1f77b4", capsize=2)
    ax.axvspan(15.5, 30.5, color="#d62728", alpha=0.08)
    ax.annotate("cliff at $t{=}16$", xy=(16, 30.5), xytext=(17.5, 45),
                fontsize=7, color="#d62728",
                arrowprops=dict(arrowstyle="->", color="#d62728", lw=0.8))
    ax.set_xlabel("generation threads", fontsize=8)
    ax.set_ylabel("served tok/s (Q4_0)", fontsize=8)
    ax.set_xticks(xs)
    ax.tick_params(labelsize=7)
    ax.set_xlim(7, 31)
    ax.set_ylim(0, 85)
    ax.grid(True, lw=0.3, alpha=0.5)
    fig.tight_layout(pad=0.4)
    out = Path(args.outdir) / "fig2_onset.png"
    fig.savefig(out)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

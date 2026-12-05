# Experimental Logbook: wattwarden

Append-only. Entries are planned before execution and completed after.
Corrections are dated addenda; past entries are never edited.

---

## EXP-001: KleidiAI kernels vs generic build, Ampere A1 baseline

**Date:** planned (fill at execution, with timezone)
**Researcher:** Muntaser Syed
**Type:** computational
**Status:** planned

### Hypothesis
llama.cpp built with KleidiAI kernels (GGML_CPU_KLEIDIAI=ON) delivers higher
prompt-processing and token-generation throughput than the generic Arm build
on Ampere A1 (Neoverse N1) for Q4_0 quantized models, because KleidiAI
provides dotprod micro-kernels matched to N1. Expected direction: positive.
Magnitude: unknown, to be measured, no prior claim.

### Independent Variables
- Build flags: GGML_CPU_KLEIDIAI=ON vs OFF (same llama.cpp commit)

### Dependent Variables / Metrics
- Prompt processing tokens/s (llama-bench pp)
- Token generation tokens/s (llama-bench tg)
- TTFT ms via llama-server, measured by the sweep driver

### Control Conditions
- Same model file (Qwen2.5-1.5B-Instruct, Q4_0), same thread count (4),
  same instance, same llama.cpp commit SHA, same seed, same prompt set
- Repetitions: 5 per condition; report mean and standard deviation

### Protocol
1. Provision Oracle Ampere A1 (A1.Flex, 4 OCPU, 24 GB).
2. Record OS, kernel, compiler versions into environment snapshot.
3. Clone llama.cpp at a pinned commit; record SHA.
4. Build twice (KleidiAI ON, OFF); record both build logs.
5. Run llama-bench 5x per condition; record raw output.
6. Compute mean and standard deviation; write results here and in
   findings.md.

### Environment
- Hardware: Oracle A1.Flex, 4 OCPU Ampere Altra (Neoverse N1), 24 GB (fill
  exact shape and region at execution)
- Software: fill at execution (OS, gcc, cmake, llama.cpp SHA)
- Git commit: fill at execution
- Config file: configs/base.yaml (frozen copy into experiments/exp_001/)
- Seeds: 42

### Results
Pending.

### Observations
Pending.

### Interpretation
Pending.

### Artifacts
- experiments/exp_001_kleidiai_baseline/ (created at execution)

---

## Addendum (2026-08-11, before any execution), re: EXP-001

Oracle halved the Always Free Ampere A1 allowance to 2 OCPUs and 12 GB
effective 2026-06-15 (official docs updated; no announcement). EXP-001 was
planned against the old 4 OCPU / 24 GB assumption and has not yet run.
Protocol amendments, recorded here rather than by editing the entry:

- Instance for EXP-001 becomes the Always Free A1 at 2 OCPUs / 12 GB; the
  fixed thread condition changes from 4 to 2.
- The full thread-scaling sweep (1 through 16 threads) moves to a paid
  hourly Ampere Altra host (Hetzner CAX41 class, same Neoverse N1
  microarchitecture) and will be registered as its own experiment.
- The free A1 instance's role shifts to always-on judging endpoint.
- hosts section of configs/base.yaml updated accordingly on this date.

---

## Addendum (2026-08-11, before any execution), re: EXP-001 sweep host

Hetzner CAX capacity checked at provisioning time: out of stock in every
region that offers the type. Sweep host changes from Hetzner CAX41
(Neoverse N1) to GCP Axion c4a-standard-16 (Neoverse V2) on trial
credits, with c4a-standard-8 as the quota fallback. Consequences:

- The many-core sweep and the KleidiAI ON/OFF ablation now run on
  Neoverse V2, where i8mm and SVE2 kernel paths are available; N1 has
  dotprod only, so the ablation contrast is expected to differ by
  microarchitecture and both will be reported separately.
- The N1 data points come from the Always Free A1 endpoint (2 OCPUs).
- configs/base.yaml hosts section updated accordingly on this date.

---

## Addendum (2026-08-11, before any execution), re: EXP-001 final protocol

Consolidated protocol for execution on the GCP Axion session (declared
before the instance runs; supersedes thread-count language above):

- Host: GCP c4a-standard-16 (Neoverse V2), Ubuntu 24.04 arm64.
- Builds: llama.cpp at one recorded commit SHA, built twice:
  GGML_CPU_KLEIDIAI=ON and OFF, Release, all cores.
- Model: qwen2.5-1.5b-instruct-q4_0.gguf (single model for the
  ablation; the full quant grid belongs to the sweep, not EXP-001).
- Conditions: build flag {ON, OFF} x threads {8, 16}. Threads are a
  declared control set, not an independent variable claim.
- Tool: llama-bench, -p 512 -n 128, JSON output, 5 repetitions per
  cell, executed by scripts/exp001_kleidiai_ablation.sh.
- Recorded: commit SHA, compiler and OS versions, lscpu flags, raw
  llama-bench JSON per repetition.
- Report: mean and standard deviation of pp and tg tokens/s per cell.

---

## EXP-002: Quant x thread sweep, Axion c4a-standard-16

**Date:** planned 2026-08-11, executes in the same Axion session
**Researcher:** Muntaser Syed
**Type:** computational
**Status:** planned

### Hypothesis
Token generation throughput saturates below the full 16 threads because
decode is memory-bandwidth bound; prompt processing scales closer to
linearly. Q4_0 delivers the highest tg tokens/s; Q8_0 the lowest.
Directions predicted; magnitudes to be measured.

### Independent Variables
- Quantization: Q4_0, Q4_K_M, Q8_0 (fixed model: Qwen2.5-1.5B-Instruct)
- Threads: {1, 2, 4, 8, 16}

### Dependent Variables / Metrics
- TTFT ms, generation tokens/s, e2e s (client-side, wattwarden bench)

### Control Conditions
- KleidiAI build only; one llama-server cold start per condition;
  fixed prompt (prompt_index 0); n_predict 128; seed 42; 5 reps + 1
  unrecorded warmup per condition.

### Protocol
wattwarden sweep --exp-id exp_002_axion_sweep on the box; artifacts
per driver design (frozen config, environment snapshot, raw jsonl,
results.json).

### Environment
GCP c4a-standard-16, Ubuntu 24.04 arm64; llama.cpp SHA from
environment.txt; wattwarden at the current local commit.

### Results / Observations / Interpretation
Recorded in the completed-results block below (2026-08-14).

---

## Addendum (2026-08-14, at execution), re: EXP-001 and EXP-002 OS

Instance booted GCP's default image: Debian 13 (kernel 6.12 arm64), not
Ubuntu 24.04 as declared. No protocol impact (identical apt packages and
toolchain); environment.txt records the actual OS. Hostname: wattwarden.

---

## EXP-001: Results (completed 2026-08-14, Axion c4a-standard-16, Debian 13)

llama.cpp commit 6fed9f6ff (build 10436); qwen2.5-1.5b-instruct-q4_0
(model_size 1,060,276,736 B; gguf n_params 1,777,088,000: output head
stored untied). 5 invocations per cell; unit of analysis is the
per-invocation avg_ts.

| build | threads | pp tok/s (mean, sd) | tg tok/s (mean, sd) |
|---|---|---|---|
| generic  | 8  | 311.1, 0.18 | 93.7, 0.42 |
| generic  | 16 | 494.1, 1.25 | 140.9, 1.89 |
| kleidiai | 8  | 315.8, 0.07 | 87.6, 0.69 |
| kleidiai | 16 | 500.1, 2.05 | 120.1, 5.50 |

KleidiAI/generic ratios: pp 1.015x (t8), 1.012x (t16); tg 0.935x (t8),
0.853x (t16).

### Observations
- Hypothesis REFUTED for token generation: the KleidiAI build is 6.5%
  slower at t8 and 14.7% slower at t16. Prefill gain is ~1.3%, barely
  above noise.
- Variance signature: kleidiai t16 tg sd (5.50) is 3x to 13x every
  other cell, suggesting scheduling or threadpool interaction at full
  core count.
- Implied weight-streaming bandwidth (tg x model bytes): ~99 GB/s at
  t8, ~149 GB/s at t16 (generic). Thread doubling yields 1.50x tg:
  partial bandwidth saturation, consistent with the EXP-002 hypothesis.
- The GGUF stores the output head untied (n_params 1.777B vs 1.543B
  architectural): decode bandwidth pricing should use measured
  model_size bytes, not architectural parameter counts.

### Interpretation
The generic aarch64 path in this llama.cpp commit already runtime
repacks Q4_0 and uses i8mm/dotprod kernels; KleidiAI substitution
helps batched GEMM (prefill) marginally and hurts batch-1 GEMV
(decode) on this silicon at this commit. The correct production flag
on this host, for this workload, is KleidiAI OFF. Scope limits: one
model, one quant, one commit, one machine; no claim beyond that cell.
Consequence recorded for EXP-002 below.

---

## Addendum (2026-08-14, after EXP-001, before EXP-002 execution)

EXP-002 pre-registration said "KleidiAI build only." Informed by the
EXP-001 refutation, the sweep executes on the generic build (the
faster decode configuration on this host). This is a documented
sequential-design decision, not a post-hoc metric choice: the
dependent variables and grid are unchanged.

---

## EXP-002: Results (completed 2026-08-14, Axion c4a-standard-16, generic build)

Server-measured via wattwarden sweep (client-side clock), 5 reps + 1
warmup per condition, prompt_index 0, n_predict 128, seed 42.

tg tok/s (mean; sd in raw results.json):

| quant | t1 | t2 | t4 | t8 | t16 |
|---|---|---|---|---|---|
| Q4_0   | 17.0 | 30.5 | 55.4 | 92.8 | 52.4 |
| Q4_K_M | 14.7 | 27.4 | 48.8 | 81.5 | 50.7 |
| Q8_0   | 13.9 | 26.3 | 47.9 | 79.6 | 48.4 |

Best serving config on this host: Q4_0 t8, 92.8 tok/s, TTFT 14.8 ms.

### Observations
- t16 regresses ~40% below t8 for all quants, while EXP-001's
  llama-bench measured 140.9 tok/s at t16 on the same binary, model,
  and machine. The t8 cells cross-validate within 1% of llama-bench
  (92.8 vs 93.7), so the divergence is specific to the full-core
  condition, not the method.
- Byte-throughput ceiling ~150 GB/s appears consistently: Q8_0 t8
  streams 150.8 GB/s; llama-bench Q4_0 t16 streamed 149 GB/s. Q4_0 t8
  (99 GB/s) is below the ceiling, hence its continued scaling in the
  bench setting.
- Hypothesis check: saturation-below-16-threads confirmed in the bench
  setting via EXP-001 (1.50x from t8 to t16); in the serving setting
  the t16 condition is dominated by a different effect (below).
- Output lengths differ per quant at fixed seed (93, 110, 99 tokens):
  expected, throughput normalizes per token.

### Interpretation (superseded in part by EXP-004; see below)
The sweep co-locates llama-server and the measuring client on the same
16 vCPUs, and ggml generation threads busy-spin. At t16 no cores
remain for the HTTP path, the client, or the OS; scheduling
interference collapses throughput. This is a real deployment finding,
not an artifact to discard: on an N-core Arm host serving over HTTP
with any co-located work, cap generation threads below N. The advisor
must treat t equal to core count as contaminated in co-located mode.
Follow-up registered as EXP-004 (remote-client separation) when a
second host is available; scope of the present numbers is co-located
serving, stated as such.

---

## Addendum (2026-08-14): kernel identity attested by sampling profile

perf record, 999 Hz, 43,490 samples over llama-bench Q4_0 t8 decode
(-p 0 -n 128 -r 4), generic build:

- 60.37% self time in ggml_gemv_q4_0_4x8_q8_0 (libggml-cpu.so.0.20.0),
  invoked via ggml::cpu::repack::tensor_traits<block_q4_0, 8, 4>::
  compute_forward.
- Confirms the EXP-001 interpretation directly: the generic build's
  runtime-repack path with an arch-dispatched Q4_0 GEMV dominates
  decode. Single-kernel weight streaming also matches the TOML model's
  bandwidth-priced decode structure.
- Tool note: Arm Performix code_hotspots (runs 5594a28de43e,
  1df83bc0482a) attested the silicon (Neoverse-V2, MIDR 0x410fd4f1)
  and produced exportable artifacts, but could not symbolize the
  dlopen'd libggml-cpu module, leaving the dominant frame anonymous
  (53.8%) with sample bleed onto one-time init symbols. Documented as
  a limitation for this workload shape; memory_access recipe is
  unavailable on this VM (no SPE exposure from the hypervisor).

---

## EXP-004: Remote-client separation test of the t16 collapse

**Date:** planned 2026-08-14, executes in the same Axion session
**Researcher:** Muntaser Syed
**Type:** computational
**Status:** completed

### Hypothesis
The EXP-002 t16 collapse is caused by client-server co-location on a
fully subscribed core set. Prediction: with the measuring client moved
off-box (laptop, via SSH tunnel), served tg at t16 recovers
substantially above the co-located 52.4 tok/s, toward the pure-bench
140.9; served tg at t8 stays approximately 93 tok/s (control),
because at t8 free cores existed either way.

### Independent Variables
- Client location: co-located (EXP-002 data) vs remote (this run)
- Threads: 16 (treatment), 8 (control)

### Dependent Variables / Metrics
- gen_tok_s via wattwarden probe, 5 reps. TTFT is recorded but carries
  one WAN round trip and SSH overhead; it is not compared against
  co-located TTFT.

### Control Conditions
- Same binary (generic), model (Q4_0), port, context, prompt, seed,
  n_predict as EXP-002; server foregrounded with no other load.

### Protocol
1. Box: llama-server -t 16. Laptop: ssh -L tunnel; wattwarden probe,
   5 reps.
2. Box: restart llama-server -t 8. Laptop: probe again.
3. Record both summaries here.

### Results / Observations / Interpretation
Condition A completed 2026-08-14 (t16, remote client via SSH tunnel):
gen_tok_s 52.14 (sd 0.025, n 5) vs co-located 52.4. TTFT 120.6 ms
carries the WAN plus tunnel round trip, excluded from comparison as
pre-registered. Protocol deviation, immaterial to tg: the probe used
its default prompt (near-identical to sweep prompt_index 0) and ran
the full 128 tokens.

Condition B completed 2026-08-14 (t8, remote client, control):
gen_tok_s 93.24 (sd 0.240, n 5) vs co-located 92.8. Control passes:
the tunnel and remote client do not distort tg.

HYPOTHESIS REFUTED: client location does not move served t16
throughput. The collapse is server-side. Revised candidate mechanism:
llama-server's own serving threads (HTTP accept loop plus a per-token
SSE writer) oversubscribe a fully loaded core set of busy-spinning
generation workers, forcing a context switch per token; llama-bench
runs exactly 16 compute threads and nothing else. Tested next as
EXP-005.

---

## EXP-005: One spare core for the serving machinery

**Date:** planned 2026-08-14, same session
**Researcher:** Muntaser Syed
**Type:** computational
**Status:** completed

### Hypothesis
If the t16 collapse is serving-thread oversubscription, then
llama-server with 15 generation threads (one core left for HTTP and
the SSE writer) recovers most of the gap: prediction tg > 120 tok/s
(remote client, same protocol as EXP-004). If tg stays near 52, the
mechanism is something else and will be reported as unexplained.

### Variables and Controls
- IV: generation threads 15 vs 16 (remote client held fixed).
- DV: gen_tok_s, 5 reps, wattwarden probe via tunnel.
- Controls: same binary, model, port, context; EXP-004 t16 remote is
  the direct baseline.

### Results / Observations / Interpretation
Completed 2026-08-14. t15 remote: gen_tok_s 53.49 (sd 0.051, n 5) vs
t16 remote 52.14. HYPOTHESIS REFUTED: one spare core recovers ~2.6%,
not the predicted majority of the gap. Per the pre-registered
alternative, the mechanism is recorded as UNEXPLAINED.

State of knowledge after EXP-002/004/005: served decode is
client-location-invariant and scales cleanly through t8 (93.2 remote,
92.8 co-located, within 1% of bench); a server-side collapse onsets
somewhere in t9..t14 (t15 and t16 both ~52-54); the identical
llama_decode path in llama-bench scales to t16 (140.9). Untested
conjecture, labeled as such: per-token threadpool sleep/wake storms in
the server's decode-sample-write loop, absent from bench's tight
loop, with wake cost scaling in thread count. Not pursued further in
this session; the operational rule (threads at or below 8 on this
host when serving) is empirical and does not depend on the mechanism.

---

## Addendum (2026-08-14), re: EXP-005: exploratory cliff locator

Post-hoc single point, labeled exploratory (not pre-registered): t12
remote gen_tok_s 57.18 (sd 0.065, n 5). Served-throughput scan now
reads t8 93.2, t12 57.2, t15 53.5, t16 52.1: collapse onset is
between t9 and t11, with gentle decline beyond. Served throughput
peaks at or near t8 on this host.

---

## Editorial addendum (2026-08-14): logbook re-sequencing

Earlier today, file edits anchored on the ambiguous line "Pending."
spliced EXP-004 condition-A results and the EXP-005 entry into the
middle of the EXP-002 registration. This revision re-sequences the
blocks chronologically, adds the previously unfiled EXP-004 condition
B and the EXP-005 t12 locator, and marks EXP-002's interpretation as
partially superseded by EXP-004. No measured value, hypothesis,
refutation, or dated statement was altered or removed.

---

## EXP-003a: Time-structure calibration of the TOML decode model

**Date:** planned 2026-08-14, laptop analysis of committed artifacts
**Researcher:** Muntaser Syed
**Type:** computational (analysis of EXP-001/EXP-002 data; no new runs)
**Status:** planned

### Hypothesis
The TOML decode decomposition holds on Axion V2: at a fixed thread
count, decode time per token is approximately linear in model bytes
across quantizations (bandwidth term), with a positive intercept
(compute and overhead term). Predictions, made before fitting:

- At t8, the fitted slope inverts to an effective bandwidth in the
  130 to 170 GB/s range, consistent with the ~150 GB/s ceiling
  observed directly.
- Intercepts are positive at every t, and the Q4_K_M cell sits above
  the two-point line through Q4_0 and Q8_0 (its kernels cost more per
  byte), so the three-quant linear fit will show visible residual at
  t >= 4. If instead residuals are near zero everywhere, the
  quant-dependent compute claim is refuted.
- At t1 the compute term dominates and the bandwidth estimate is
  poorly identified (wide spread across t levels is expected there).

### Method
For each thread level t in {1,2,4,8,16}: ordinary least squares of
time-per-token (1/tg, from EXP-002 means) against model bytes (GGUF
file sizes) across the three quants; report slope, intercept,
implied GB/s, and R^2. Secondary per-quant view across t. Pure
Python closed-form regression; script scripts/fit_exp003.py; outputs
to experiments/exp_003_time_fit/.

### Scope
Time structure only. Energy constants remain uncalibrated until
EXP-003b anchors them against a host with power telemetry (Apple
Silicon powermetrics planned). The meter's calibrated flag does not
flip in EXP-003a.

### Results / Observations / Interpretation
Completed 2026-08-14. Fit outputs: experiments/exp_003_time_fit/.

Prediction outcomes:
1. REFUTED as posed: the per-thread cross-quant regression is not a
   usable bandwidth instrument. Effective GB/s swings 87 to 720
   non-monotonically with R^2 0.41 to 0.87. Cause: ill conditioning
   (Q4_0 and Q4_K_M bytes differ by only 51 MB) plus quant-dependent
   kernel cost dominating the byte signal.
2. CONFIRMED: Q4_K_M sits above the fitted line at every thread
   level (+4.41 ms at t1 shrinking to +0.30 ms at t16), the exact
   signature of costlier per-byte kernels predicted in advance.
3. CONFIRMED trivially; identification is poor at every t in this
   view, not only t1.

Post-hoc discovery, labeled exploratory: within each quant, decode
time per token obeys time = A + B/t over t in {1,2,4,8} with R^2
0.9990 to 1.0000. Floors A are quant-INDEPENDENT (4.44, 4.55, 3.95
ms) rather than proportional to model bytes: the serial component is
per-token overhead, not weight streaming. All byte and MAC work lives
in the parallel term B/t (54.7, 63.4, 68.2 ms). Q8_0 at t8 lies on
its own 1/t line (fit 12.47 ms vs measured 12.56 ms), so the data
through t8 do not require a binding bandwidth ceiling; the ~150 GB/s
figure is an approached upper range, consistent with a ceiling but
not demonstrated as one below t16. Findings and write-up wording
corrected accordingly on this date. Extrapolating the law to t16
predicts 127 tok/s for Q4_0 against the measured bench 140.9,
consistent with mild super-1/t scaling entering at high t.

Consequence for the TOML meter: on this host the calibrated TIME
model is A plus B_q/t; energy anchoring remains EXP-003b. The
calibrated flag stays False.

---

## Addendum (2026-08-14), re: EXP-003b instrument

The EXP-003a scope named Apple Silicon powermetrics as the planned
EXP-003b instrument. Corrected: no Mac exists in this lab. EXP-003b
will use an Android Arm SoC via the battery energy counter APIs
(BatteryManager ENERGY_COUNTER, or current times voltage where the
counter is absent), the same instrument the mobile entry's battery
governor uses. Device model to be recorded at registration time.

---

## Addendum (2026-08-14), re: EXP-001 original N1 registration

The original EXP-001 entry (Ampere A1, Neoverse N1) is formally closed
as superseded: the ablation executed on Axion V2 under the final
protocol addendum, with results recorded above. The N1 leg remains
deferred-optional, tied to the Always Free A1 endpoint decision; if it
runs, it will be registered as its own experiment, not as EXP-001.

---

## EXP-003b: Energy anchoring on Pixel 8 Pro battery telemetry

**Date:** planned 2026-08-14
**Researcher:** Muntaser Syed
**Type:** hardware measurement (on-device)
**Status:** planned

### Instrument
Google Pixel 8 Pro (Tensor G3: 1x Cortex-X3, 4x A715, 4x A510),
Android 16, Termux (F-Droid build) with termux-api battery JSON;
/sys/class/power_supply/battery current_now and voltage_now as the
secondary source if readable. Sampler logs timestamp, current,
voltage, temperature at 1 Hz. Discharge sign convention recorded at
setup.

### Conditions (pre-registered)
llama-bench, -p 0 -n 128, built in Termux at a recorded commit:
- Q4_0 x threads {1, 4, 8}
- Q8_0 x threads {4, 8}
Five repetitions per cell. Two quants vary bytes at fixed MACs, which
separates per-byte from per-MAC energy in the fit.

### Controls
Unplugged (charging invalidates drain measurement), airplane mode on,
minimum fixed brightness with screen kept on (screen power lands in
baseline), 120 s idle baseline before and after the block, 90 s
cooldown between repetitions, battery temperature recorded per sample.
Guard: flag any repetition where temperature rises more than 6 C over
block start; do not silently discard.

### Analysis
Net power = run power minus idle baseline mean; energy per token =
integral of V times I over the run, net, divided by tokens generated.
Fit e_dram_per_byte and e_mac from the five cells against known
per-token bytes and MACs; report residuals. Outcome: a calibrated
tensor-g3 profile (calibrated=True); Neoverse profiles remain
structure-validated estimates with an explicit transfer note.

### Predictions (before any measurement)
- J/token for 1.5B Q4_0 at t4 lands in 0.2 to 1.0 J.
- Q8_0 costs more J/token than Q4_0 at equal threads.
- t4 is more energy-efficient per token than t1 (throughput gain
  outpaces power gain). If t8 loses efficiency versus t4, the A510
  cluster's contribution is not paying for its power.

### Results / Observations / Interpretation
Completed 2026-08-15. Raw: experiments/exp_003b_phone_raw/ (merged
two-part session); mechanical outputs: exp_003b_phone (v1, superseded)
and exp_003b_phone_v2 (the record).

Session narrative and deviations, in order:
1. Part 1 froze during the Q8_0 t4 rep-1 cooldown. Root cause: Android
   suspended the Termux:API companion app (a Ctrl+C traceback caught
   the script blocked inside a termux-battery-status read). Mitigation
   for part 2: wake lock plus battery-unrestricted for Termux and
   Termux:API. All Q4_0 cells and Q8_0 t4 rep 1 completed and were
   marked before the freeze.
2. Part 2 (exp003b_patch.sh) reran Q8_0 t4 x5 and Q8_0 t8 x5 with its
   own pre and post baselines. Q8_0 t4 therefore carries n=6 (the
   part-1 orphan included; its window predates the freeze).
3. Parts merged by scripts/merge_exp003b_parts.py after a PowerShell
   redirection re-encoded the first merge as UTF-16 (loaders hardened
   to utf-8-sig).
4. Coverage audit (scripts/audit_exp003b_coverage.py) revealed the
   sampler never reached 1 Hz anywhere: ~0.46 Hz idle (five python
   subprocess spawns per sample plus the API round trip) degrading to
   0.14..0.32 under load as the spawns competed with llama-bench.
   This was a sampler design flaw, not Doze.
5. The audit exposed a v1 estimator flaw: interior-only trapezoid
   dropped edge seconds of gross energy while baseline subtraction
   charged full duration, a systematic undercount worst in the
   sparsest cells. v2 extends first and last sample power to the
   window boundaries (single-sample windows: mean power times
   duration). v1 outputs are retained as the record of the correction.

Final measured table (v2; J per generated token, 512 tokens per
invocation; baseline 4.909 W):

| cell | n | J/token | sd | mean coverage |
|---|---|---|---|---|
| Q4_0 t1 | 5 | 0.1925 | 0.0608 | 0.95 |
| Q4_0 t4 | 5 | 0.2126 | 0.0174 | 0.76 |
| Q4_0 t8 | 5 | 0.2750 | 0.0388 | 0.93 |
| Q8_0 t4 | 6 | 0.2823 | 0.0313 | 0.92 |
| Q8_0 t8 | 5 | 0.3173 | 0.0284 | 0.94 |

Prediction outcomes:
1. CONFIRMED, after correction: Q4_0 t4 = 0.213 J/token, inside the
   pre-registered 0.2 to 1.0 band. The v1 value (0.122) sat below the
   band purely through the integration undercount: the audit rescued
   a correct prediction from a false refutation.
2. CONFIRMED: Q8_0 costs more than Q4_0 at both thread levels (0.282
   vs 0.213 at t4; 0.317 vs 0.275 at t8).
3. REFUTED as stated: t4 is not more efficient than t1. Point
   estimates reverse (t1 0.193 vs t4 0.213) but differ by only ~0.7
   standard errors against t1's wide spread: t1 and t4 are
   statistically indistinguishable. The monotone rise IS resolved at
   t8 (0.275, clearly above both): the registered rider engages, the
   A510 cluster does not pay for its power, and more broadly every
   added cluster on Tensor G3 buys speed at an energy-per-token cost.
   Fastest is not cheapest on this SoC, the mirror image of the Axion
   throughput story.

Fit (J/token = e_mac x MACs + e_byte x bytes, measured GGUF bytes):
- Two-parameter, ADOPTED: e_byte 88.3 pJ/byte, e_mac 84.6 pJ/MAC
  (single coefficient shared across quants by design), ss_res 0.0043.
  These are SYSTEM-LEVEL effective constants: cache, fabric, DRAM
  controller, and active-idle overhead fold into the per-op prices.
- Three-parameter (adds static power times bench decode time):
  static_w = -0.244 W, unphysical sign for a negligible ss_res gain;
  REJECTED as overfit on five cells.
- Residual structure: Q4_0 t8 at +0.048 J is the outlier in both
  fits: cluster-topology energy that the linear byte/MAC form cannot
  express. Named as a model limitation and a finding.
- Round-trip coherence: the calibrated profile predicts ~0.210 J/token
  for the t4-shaped workload vs 0.213 measured.

Limitations, stated:
- Baseline 4.909 W is high for minimum-brightness idle; thermally
  elevated late baselines imply a systematic on net cell energy of
  order +/-0.02 J/token on the smallest cells, comparable to the
  reported sds.
- Cell windows include model load; -n 512 bounds the contamination to
  a few percent (pre-execution amendment).
- Sampler ceiling ~0.46 Hz with load-dependent starvation (min 3
  samples in a window); v2 boundary extension addresses the energy
  accounting, and a single-process sampler logging charge_counter is
  the named improvement (no coulomb cross-check was possible: the
  column was never recorded).
- One model, one device, Q4_0 and Q8_0 only; Q4_K_M is unmeasured on
  this target and the profile deliberately excludes it.

Outcome: TENSOR_G3 ArmCpuProfile committed with calibrated=True and
the constants above (static power folded into per-op prices;
p_static_w 0). Neoverse profiles remain uncalibrated
structure-validated estimates. The pre-registered outcome statement is
met: the meter carries its first fully calibrated Arm profile,
measured on-device.

---

## Addendum (2026-08-15, before any execution), re: EXP-003b protocol

Two amendments, both triggered by the analyzer's own test gate before
any measurement ran:

1. Tokens per invocation change from 128 to 512 (llama-bench -p 0
   -n 512 -r 1). Reason: the measurement window brackets the whole
   invocation including model load from flash; at -n 128 load energy
   is a material fraction, at -n 512 decode dominates and the load
   contamination is bounded to a few percent. It remains a documented
   limitation. Average decode context for the workload model becomes
   ~256 tokens.
2. The registered fit said per-byte and per-MAC energies. With one
   model, MACs per token are constant across all cells, so a naive
   third parameter (intercept) is perfectly collinear and singular;
   the test suite caught this. The 3-parameter model is defined as
   static power times bench-measured decode time per token (avg_ts),
   identifiable because threads vary decode time at fixed bytes. The
   2-parameter model is reported alongside it.

---

## EXP-006: x86 replication of the bench/served thread-scaling divergence

**Date:** planned 2026-11-29; executed 2026-12-05
**Researcher:** Muntaser Syed
**Type:** computational
**Status:** complete

### Purpose
Replication run for the INFOTEH-JAHORINA 2027 manuscript
(github.com/jemsbhai/wattwarden-infoteh), whose central result is the
EXP-002 serving collapse on Neoverse V2. This experiment tests whether
that result is a property of the serving stack or of the Arm silicon.

### Hypothesis
The EXP-002 collapse is a property of the llama.cpp serving stack,
not of Neoverse V2. Prediction: on an x86-64 host, llama-bench
generation throughput (Q4_0) rises or plateaus from t8 to the full
thread count while llama-server throughput at the full thread count
falls materially below its own mid-range peak (the Axion pattern:
peak at half the threads, ~40% collapse at full count). If served
throughput instead tracks the benchmark to the full count, the effect
is Arm-specific and the manuscript's scope narrows accordingly.
Either outcome is a result and will be reported as measured.

### Independent Variables
- Executable: llama-bench vs llama-server (via the wattwarden sweep)
- Threads: {1, 2, 4, 8, 16}, capped at the host's logical CPU count
  by the sweep driver; the effective list is recorded in the frozen
  config
- Quantization: Q4_0 primary; Q4_K_M and Q8_0 carried by the sweep

### Dependent Variables / Metrics
- Generation tokens/s (llama-bench JSON; sweep client-side clock)
- TTFT ms (sweep only)

### Control Conditions
- Same llama.cpp commit 6fed9f6ff, same GGUF files from the pinned
  HuggingFace source in scripts/provision_axion.sh, same prompts
  file and prompt_index 0, n_predict 128, seed 42
- Repetitions: 5 per cell (bench); 5 plus 1 warmup (sweep)

### Protocol
1. Record the environment (lscpu, OS, compiler versions) into
   environment.txt in the experiment directory.
2. Build llama.cpp generic Release at the pinned commit (x86; the
   KleidiAI flag is Arm-only and out of scope here).
3. llama-bench, Q4_0, threads {1, 2, 4, 8, 16}, 5 reps, JSON output.
   (Extension beyond EXP-001's {8, 16} cells, recorded here so the
   bench curve is complete on this host.)
4. wattwarden sweep with configs/exp006_x86.yaml (frozen copy into
   the experiment directory at execution).
5. File raw outputs under experiments/exp_006_x86_replication/ and
   summarize here and in findings.md.

### Deviations to record if they occur
- WSL2 instead of bare-metal Linux: thread scheduling differs; the
  run would be reported with that limitation, not silently.
- Fewer than 16 logical CPUs: the thread set caps and the "full
  count" conditions read as the capped maximum.
- Laptop thermal throttling: record any visible power/thermal state;
  a sustained-clock caveat applies to laptop hosts regardless.

### Artifacts
- experiments/exp_006_x86_replication/
- scripts/exp006_x86_replication.sh
- configs/exp006_x86.yaml

### Results (2026-12-05)

Hypothesis CONFIRMED. On the x86 host the collapse reproduces with
the same shape as on Neoverse V2, so it is a property of the
llama.cpp serving stack, not of the Arm silicon.

llama-bench tg128, Q4_0 (mean of 5 reps, tok/s): t1 10.66,
t2 20.43, t4 37.07, t8 62.45, t16 92.71. The benchmark rises
monotonically to t16, as predicted.

Served generation (wattwarden sweep, mean of 5 reps, tok/s):

| Quant  | t1    | t2    | t4    | t8 (peak) | t16   | t16 vs peak |
|--------|-------|-------|-------|-----------|-------|-------------|
| Q4_0   | 10.99 | 20.46 | 36.30 | 60.70     | 30.20 | -50.3%      |
| Q4_K_M | 10.70 | 19.52 | 34.56 | 56.65     | 29.78 | -47.4%      |
| Q8_0   | 7.28  | 13.34 | 23.96 | 39.24     | 25.64 | -34.7%      |

Served tracks the benchmark closely through t8 (Q4_0: 60.70 served
vs 62.45 bench) and then diverges: at t16 the benchmark reaches
92.71 while served falls to 30.20. The served peak sits at t8 on
both architectures (Axion: peak t8 92.8, t16 52.4, -43.5%).

### Deviations from the pre-registration

- Host: the run executed on a rented Lambda Cloud 1x A10 instance
  (Intel Xeon Platinum 8358, 30 vCPUs, Ubuntu 22.04, bare-metal
  Linux) instead of the planned 4090 laptop under WSL2. The laptop
  attempt was abandoned on toolchain grounds (Ubuntu 20.04: no
  cmake >= 3.18, no Python >= 3.10 in supported repos) at the
  user's direction. Thread set, pinned llama.cpp commit
  6fed9f6ff, models, prompts, and repetitions are as registered.
  The frozen sweep config's host block still names the laptop; the
  captured environment.txt / environment.json record the actual
  host.
- Execution: scripts/exp006_x86_replication.sh pre-creates the
  experiment directory for the bench outputs, which the sweep CLI
  then refuses (experiments are append-only). The bench outputs
  were staged aside, the sweep ran against a fresh directory, and
  the staged files were merged back, giving the registered layout.
  No data was lost or re-measured.

## EXP-007: strengthening arms for the INFOTEH manuscript

**Date:** pre-registered 2026-12-05; executed 2026-12-05
**Researcher:** Muntaser Syed
**Type:** computational
**Status:** complete

### Purpose
Five arms that test the robustness and shape of the EXP-002/EXP-006
bench/served divergence before the INFOTEH-JAHORINA 2027 submission:
onset shape, OS-level counters, concurrent clients, a second model
size, and a current llama.cpp version. All arms run on the EXP-006
host class (rented Lambda Cloud instance, Intel Xeon Platinum 8358,
30 vCPUs, Ubuntu 22.04) with the pinned llama.cpp commit 6fed9f6ff
except EXP-007e, which is the version arm.

### Arms, hypotheses, and analysis plans (fixed before any data)

- **EXP-007a onset sweep.** Served Q4_0 (1.5B), threads
  {8,10,12,14,16,20,24,30}, sweep protocol unchanged
  (configs/exp007_onset.yaml). Discriminator: if the cliff is an
  absolute thread-count property of the stack, served throughput
  falls to <=80% of the t8 value by t16 and stays at or below that
  level at t20, t24, and t30. If it tracks the host's core count,
  throughput recovers materially (>80% of t8) somewhere in
  t20..t30. Report the full curve either way.
- **EXP-007b profiling.** Served Q4_0 at t8 and t16, 5 sequential
  requests per condition (scripts/exp007_profiling.py). Counters
  fixed in advance: system context switches, server-process
  voluntary and nonvoluntary context switches, server CPU time,
  and perf stat (context-switches, cpu-migrations, page-faults)
  if the VM permits perf. No directional prediction is registered
  for individual counters; the arm is characterization, and any
  mechanism language in the write-up must be supported by these
  counters or labeled conjecture.
- **EXP-007c concurrency.** One llama-server, Q4_0, threads {8,16},
  concurrency {2,4} simultaneous clients, 3 rounds per cell after
  warmup (scripts/exp007_concurrency.py). Metric: aggregate
  generation throughput (total predicted tokens / batch wall
  time). Prediction: aggregate t16 < aggregate t8 at both
  concurrency levels (the collapse persists under concurrency).
- **EXP-007d second model.** Qwen2.5-7B-Instruct Q4_0, bench
  (llama-bench -p 512 -n 128, 5 invocations) and served sweep at
  t8 and t16 (configs/exp007_model7b.yaml). Prediction: same
  divergence sign (bench t16 > bench t8; served t16 < served t8).
- **EXP-007e version check.** llama.cpp at master HEAD at execution
  time (commit recorded in the artifacts), generic build, Q4_0
  1.5B, bench and served at t8 and t16 (configs/exp007_head.yaml).
  Open check, no prediction: report whether the divergence
  persists at that commit.

### Artifacts
- experiments/exp_007a_onset/, exp_007b_profiling/,
  exp_007c_concurrency/, exp_007d_model7b/, exp_007e_head/
- scripts/exp007_concurrency.py, scripts/exp007_profiling.py
- configs/exp007_onset.yaml, exp007_model7b.yaml, exp007_head.yaml

### Results (2026-12-05)

- **EXP-007a onset (CONFIRMS the absolute-threshold reading).**
  Served Q4_0 (tok/s, mean of 5): t8 57.50, t10 65.60, t12 71.73,
  t14 75.02 (peak), t16 30.55, t20 26.51, t24 23.61, t30 19.88.
  Throughput rises smoothly to t14, falls 59% at t16, and never
  recovers through t30 on a 30-vCPU host. The cliff sits between
  14 and 16 threads independent of core count. Note: EXP-006's
  "peak at t8" was the resolution of its coarse grid {1,2,4,8,16};
  the dense grid locates the true peak at t14.
- **EXP-007b profiling (characterization).** At t8 the server uses
  8.0 cores of CPU while serving (65.6 CPU-s over 8.2 s wall) and
  the system sees ~7 context switches per generated token. At t16
  the server uses 6.5 cores (100.1 CPU-s over 15.4 s wall),
  per-token CPU time rises ~1.5x, output halves, and system-wide
  context switches explode to ~22,400 per token (~0.7M/s). The
  server main thread's own voluntary switches are unchanged
  (~1/token) and nonvoluntary switches are ~0 in both conditions,
  so the churn is in the worker threads, not the client or the
  accepting thread. Consistent with thread-pool scheduling churn
  at >=16 threads; a causal chain is not claimed. perf stat was
  not permitted inside the VM, so perf counters are absent by
  environment, as the pre-registration allowed.
- **EXP-007c concurrency (prediction CONFIRMED).** Aggregate
  served throughput: 2 clients, t8 73.78 vs t16 52.84 tok/s;
  4 clients, t8 109.44 vs t16 85.32. Concurrency raises aggregate
  throughput at both thread counts, but t16 stays 22-28% below
  t8. The collapse persists under concurrent load.
- **EXP-007d second model (prediction REFUTED on the served
  side).** Qwen2.5-7B Q4_0: bench t8 15.01, t16 23.02 (scales);
  served t8 14.82, t16 15.04 (flat, no collapse). At 7B the
  divergence changes form: served throughput saturates at the
  t8 level and ignores added threads instead of collapsing.
  The cliff is a small-model phenomenon in this data: at 1.5B
  the per-token work is small enough for the serving overhead
  term to dominate.
- **EXP-007e version check.** At llama.cpp master a105b1924
  (2026-12-05), bench Q4_0 t8 60.82, t16 91.01; served t8 58.90,
  t16 86.63. Served tracks the benchmark and the collapse is
  ABSENT at HEAD. The divergence is a property of the pinned
  commit 6fed9f6ff, not of the current code; the manuscript
  scopes its claims accordingly.

### Deviations from the pre-registration

- EXP-007d: the upstream 7B Q4_0 GGUF ships as two shards; the
  sweep config path points at the first shard (llama.cpp loads
  both). Model, quant, and protocol unchanged.
- Host was a second rented instance of the same class and region
  as EXP-006; absolute rates differ ~5% between the two rentals
  (EXP-006 t8 60.70 vs EXP-007a t8 57.50), which is why all
  EXP-007 comparisons are within-instance.

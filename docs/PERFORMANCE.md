> Presentation note: historical statements about excluded artwork describe the
> checkpoint in that section. The current README includes one third-party
> verification screenshot. See [rights and distribution](RIGHTS.md).

# Emitted-tensor runtime acceleration

## Rejected guarded current-sample cache

A native experiment reuses activations for finite zero-prefix filters when
their newest input is bit-identical, while retaining every history/journal
write. It passes correctness but regresses every mean in two local reversed-
order full-memory pairs. The experiment is withdrawn; its source patch,
driver and raw comparison remain private. The prior published kernel is retained.

Both variants use the same full 1 MiB/MBC3 token coefficients. The exact prior
Python/C backend is loaded from local commit
`0f322d27251f5b590787cda43f014eba7a9e5d68`, with each class using its own C ABI.
Twenty runs compare 39,532 CPU/access records, all canonical inputs/host state,
numeric-state hashes and positions. Four completed original frames match every
C/formula pixel. Checking stays outside steady-state timing; native compilation,
construction, ROM installation and seeding are separate.

| Same full-memory workload | Prior mean CPU s | Candidate mean CPU s |
|---|---:|---:|
| Boundary / 17 records | 0.448695 | 0.465316 |
| Store/load / 5 records | 0.107214 | 0.121459 |
| Branch / 512 records | 9.752151 | 10.172937 |
| HALT / 512 records | 7.933576 | 8.799282 |
| Complete striped frame / 8,837 records | 207.339768 | 224.331435 |

Frame wall time also increases 211.938893→227.523047 s. Thus frame CPU and wall
regress 8.20% and 7.35%. This contended Darwin arm64 screen has no isolated
variance claim; it supplies no reason to adopt the extra guards. Twelve native/
journal cases pass in 10.19 s, eight enhanced exceptional-window cases in
9.60 s, eleven three-protocol process-resume cases in 163.49 s, seventeen stock
HF/vector/arithmetic cases in 362.47 s, and both packet-ISA sweeps in 333.19 s
(1,002 valid first retirements and 22 deliberate undefined traps).

## Provenance-bound frame export

Prepared-frame export now uses the existing bounded, byte-exact trace hash
functions, including direct packed-history blocks. It still checks the full
CPU/phase prefix, every existing provenance field and independent comparison;
it does not execute or replace CPU operations.

Two reversed-order pairs run complete validation/encoding against the same
immutable 5,933,954-record battle endpoint. The prior exporter is pinned at
`2b00bf7a91130d722aedb88c2f4bf6fa6e8d1064`. Each call includes both snapshot
reads and every proof check. Framework/source preparation, equality comparison
and GC are outside timing; no output files are rewritten. Every PNG byte and
every returned provenance field agree, excluding only the creation timestamp.
Input and candidate-source hashes remain unchanged throughout.

| Pair / order | Trace hashing | Complete prepare wall s | Process CPU s |
|---|---|---:|---:|
| 1 / first | scalar | 49.260720 | 48.335915 |
| 1 / second | batched | 26.392773 | 25.563254 |
| 2 / first | batched | 25.914754 | 24.662170 |
| 2 / second | scalar | 51.329879 | 49.511671 |

Mean wall time falls 50.295299→26.153763 s (48.00%); process CPU falls
48.923793→25.112712 s (48.67%). These are contended local Darwin arm64 setup/
export costs, Python 3.13.18, with existing commercial continuations and tests
active. Two pairs establish neither isolated variance nor inference/game FPS.
The private comparison report retains source/state hashes and all raw values.
Trace/history cases: 17 pass in 2.83 s. Frame/C replay/export/tamper cases:
4 pass in 81.33 s. Ruff and diff checks pass.

## Retained-event loader batches

The snapshot reader now converts validated numeric event headers through
bounded 4,096-row `tolist` batches. Source indices, token lengths, flags,
payload sizes and trailing data remain checked for every row. This avoids four
Python conversions from NumPy scalars per event. It changes no file format,
CPU coefficient, inference operation or host peripheral rule.

Two reversed-order pairs load the same immutable full-memory checked snapshot,
SHA-256 `a05f7197c909319b118036a00823893d512926c75911047fbd7dfcf4547c7854`.
The prior loader is pinned at `5ab4360c3ae035270d30c0c9c8069df6b33d10c6`.
All 8,443,670 CPU records, 18,687,430 input events, 453,248 host events,
container types/values, packed-history bytes and numeric array bits match
between variants in each pair, outside timing. Input/source hashes remain
unchanged through the run. Framework imports/source preparation and post-load
equality checks/GC are excluded; full parsing/validation is included.

| Pair / order | Loader | Complete load wall s | Process CPU s |
|---|---|---:|---:|
| 1 / first | prior | 35.015288 | 34.045194 |
| 1 / second | batched | 27.210935 | 26.957275 |
| 2 / first | batched | 27.336397 | 26.441511 |
| 2 / second | prior | 42.893427 | 40.772501 |

Mean wall time falls 38.954357→27.273666 s, 29.99%; mean process CPU falls
37.408848→26.699393 s, 28.63%. Darwin arm64, 18 logical CPUs, Python 3.13.18;
three commercial CPU jobs remain active, with private CLI tests during the
first pair. These two local pairs do not establish isolated variance, RSS
savings, inference throughput or frame-speed improvement. The private report
retains exact source hashes and raw measurements. A separate host-copy-only
screen is not adopted or included in these ratios.

Twelve checkpoint/history tests pass in 11.13 s. Two expanded type/batch-boundary
and malformed-late-row tests pass in 2.23 s. Two real process-boundary token
boot/packet linked resumes pass in 81.04 s. No validation is removed.

Latest maintained-kernel waiting-loop pairs and private prepared-program
measurement policy are recorded at the end of this document. Historical kernel
increments below remain separate measurements; their ratios are not multiplied.

Baseline and native runs use the same full-memory emitted circuit and original
program bytes, 1 MiB recurrent ROM and MBC3. Compilation, parameter emission,
executor construction (including native compilation), ROM initialization and
seed prefill are measured separately from generated-token inference.

```sh
uv run python -m qwengameboy.benchmark --backend numpy
uv run python -m qwengameboy.benchmark --backend native --repeat 2
```

Darwin arm64, Apple clang 21.0.0, Python 3.13.18; existing locked NumPy/Torch/HF.
CPU only. Concurrent local work can affect these bounded measurements.

| Workload | NumPy inference | Native inference, two runs | Exact generated tokens |
|---|---:|---:|---:|
| boundary17, 204 T-cycles | 32.8917 s | 4.9366 / 5.0640 s | 493 |
| store5, 48 T-cycles | 9.8564 s | 1.4473 / 1.4533 s | 145 |

This is about 6.5–6.8x lower inference time for these workloads. All full traces
match byte for byte and pass independent register/cycle/write comparisons:

- boundary17 SHA-256: `d5f3abda149e90c6751e600637ebc112d9e731fe44d6541785aef62835d7f2ca`
- store5 SHA-256: `7866510e1df0223b4f497550d1643ca4404993b3994a74c23fbea4a5ea494a89`

Setup: baseline compile 5.0251 s, emit 12.9542 s, executor 0.6079 s;
native compile 5.5384 s, emit 15.4075 s, executor 1.7599 s. ROM reset/init costs
0.0960–0.0964 s baseline and 0.1391–0.1419 s native; seed prefill 0.1449–0.1489 s
baseline and 0.0229–0.0255 s native. ROM initialization is excluded from inference.
No frame is produced by these workloads; no game FPS is inferred.

## Profile and boundary

An initial 100-token full-memory profile took 7.902 seconds and 11.13 million
Python calls. Sparse matrix products accounted for 3.110 cumulative seconds,
bf16 conversions for 1.231 seconds; repeated tiny array scans and reductions
added overhead. The native kernel moves these actual tensor operations into C.
It contains only sparse matrix products, RMS norms, convolution, SiLU, bf16
rounding and Gated DeltaNet recurrence. No SM83 opcode, guest address map or game
rule appears in it. It receives the emitted numeric coefficients through ctypes.

Build uses existing `cc -O3 -ffp-contract=off`, without fast-math. Sparse products
accumulate in float64 and round at fp32/bf16 boundaries. Matrix products memoize
only when every used input coefficient is bit-identical; this cache is a pure
function of weights and input, with no instruction/phase prediction. It is safe
to discard across snapshots. All authoritative recurrent/convolution state stays
in the ordinary numeric cache, shared with the Python snapshot representation.
ROM initialization updates those matrices in place, preserving native pointers.
The dynamic library is task-owned temporary scratch and removed at process exit.

The NumPy implementation stays available as an independent tensor implementation;
stock HF fidelity and the independent scalar CPU remain separate validation
surfaces. CLI defaults to the native emitted backend; `--backend numpy` selects
the earlier tensor executor. This is not pretrained Qwen language inference.


## Second native-kernel profile and exact fast paths

A process-wide opt-in C profiler separates sparse projection, RMS norm,
convolution and GDN time. It records numeric work only; no opcode or guest
address is inspected. Profiling is off by default. `bootproof --profile` stores
its counters in the private receipt, alongside separately measured model setup.
Counters are diagnostic wall time, not an instruction throughput estimate.

The first full-memory 64-instruction private cartridge profile took 26.702907 s
(26.664087 s inside tensor forward); projections consumed only 4.415359 s.
A separate 16-instruction stage profile measured 6.517472 s in forward:
4.150301 s convolution, 1.040915 s projection, 0.470183 s RMS norm and
0.133895 s GDN. These differently sized runs are not compared as speedups.

The optimized convolution visits the union of nonzero projection rows,
nonzero **bit patterns** in restored history, and nonfinite filter rows. Other
channels have a provably zero input and history with finite taps, so their
output and history remain exactly +0. This support is rebuilt on reset/restore.
It also avoids recomputing a zero four-tap window with finite taps. Signed-zero
history is retained; arbitrary restored history is not assumed zero.

SiLU shortcuts preserve the original float32 expression: for x >= 18,
`1 + expf(-x)` rounds to exactly 1; for finite x <= -104, `expf(-x)` overflows
and division gives -0. Negative infinity retains the original NaN. The generic
C helper is checked against the original expression for **all 65,536 bf16 bit
patterns**, plus float32 boundary values. No approximate activation, fast-math,
CPU instruction prediction or idle skipping is introduced. Authoritative model
state and emitted coefficients are unchanged.


Same-program before/after runs on the existing CPU-only environment:

| Full-memory workload | Native before, two runs | Native after, two runs |
|---|---:|---:|
| boundary17 / 493 tokens / 204 T | 4.989148 / 4.891110 s | 2.788347 / 2.747338 s |
| store5 / 145 tokens / 48 T | 1.338417 / 1.377264 s | 0.789856 / 0.774156 s |

Trace hashes remain the exact earlier values above; every record matches the
scalar reference. Mean steady-state improvement is 1.78x / 1.74x over the
previous native kernel. Before compile/emission/executor setup:
5.380800 / 14.098570 / 1.735445 s. After: 5.254333 / 14.373230 / 1.446246 s.
Before reset+ROM initialization: 0.126289–0.138429 s; after:
0.187501–0.198514 s. Before seed prefill: 0.022379–0.026759 s; after:
0.014653–0.016369 s. Larger derived support construction increases reset cost;
setup is not included in the steady-state speedup.

The same full-phased private 64-instruction workload improves from 26.702907 to
15.615839 s (1.71x), with both CPU and phase hashes identical and independently
timed scalar comparison passing. Generated/input work is unchanged. Setup is
3.670401 / 3.128594 s before/after, excluded from this comparison. Final forward
profile: 15.584753 s total, convolution 6.106271 s, projection 3.906997 s,
RMS norm 1.901207 s and GDN 0.520831 s. No complete commercial frame is implied.

Validation: pruned runtime, 501 legal decode timing paths, stock HF and the
independent C/formula full-frame homebrew gate pass 8 tests in 202.91 s.
The final activation change is exhaustively bit-checked, including NaN payloads,
and the final native cache/restore/activation gate passes 3 tests in 3.96 s.
The longer private scalar run checks 256 instructions / 9,273 generated tokens /
2,732 T-cycles in 63.282879 s using the intermediate pruned kernel; it is not
compared as a speedup against the differently sized 64-instruction program.


## Exact unchanged-window memoization

A convolution output can also be reused when shifting in the next coefficient
leaves all four history values bit-identical. Each channel's cached result is
computed from that exact window and unchanged weights; validity starts false on
construction/reset/restore. History and recurrence are still authoritative and
snapshot unchanged. No token/phase/opcode prediction is involved.

The same full-memory programs retain their reference comparisons and hashes:

| Workload | Prior kernel, two runs | Window cache, two runs |
|---|---:|---:|
| boundary17 | 2.788347 / 2.747338 s | 2.014809 / 2.063090 s |
| store5 | 0.789856 / 0.774156 s | 0.573533 / 0.576717 s |

Mean additional gains: 1.36x / 1.36x. Compiler/emission/executor setup:
5.057689 / 13.103381 / 1.665639 s. Reset+ROM initialization:
0.171901–0.180009 s; seed: 0.015028–0.016233 s. These costs are excluded from
steady-state times. Relative to the newly measured pre-optimization native
baseline, combined mean improvements are 2.42x / 2.36x. Historical NumPy runs
remain a separate earlier measurement, not a contemporaneous comparison.

The same private full-phased Red64 improves from 15.615839 to 12.899705 s,
setup 2.974212 s, with unchanged generated work and independently checked CPU/
bus accesses. The profiler sees 1,575,035,253 cache hits in 1,602,871,374 windows;
convolution takes 3.339091 s of 12.868470 s inside forward. Full CPU/phase hashes
are checked privately. Native/restore/all-bf16 arithmetic gate: 3 tests, 4.53 s.
A continued private Red128->512 segment checks 384 new instructions in
71.388063 s, setup+restore 3.711364 s; totals 18,489 generated tokens /
5,464 T-cycles. These differently sized runs are not a speed comparison.
Stock-HF/phase qualification passes five tests in 105.42 s; the full-phased
independent frame gate passes in 100.07 s with unchanged hashes.

## Affected rows and settled convolution histories

Sparse products now recompute only rows that depend on a bit-changed input.
Each affected row starts from zero and accumulates its original COO terms in
their original order. Cached sums are never adjusted by subtraction/addition.
Stable column adjacency locates those rows. Empty rows remain zero. A separate
validity flag prevents a first-call NaN from matching an uninitialized cache.

Convolution keeps a work list of changed projection rows and unsettled history
windows. A settled channel needs no visit until its raw projection changes;
its previously computed activation is copied. Restored arbitrary histories,
signed zero and nonfinite taps remain represented. All these derived caches
are discarded and rebuilt on reset/restore, with no guest semantic knowledge.
Profiler window totals include the settled channels reused as a batch.

A paired run uses the same compiled weights and original full-memory programs,
alternating the previous `3289c26` kernel and the new kernel three times.
The old source is compiled in task-owned temporary storage, without a checkout
or model change. A separate checked boot continued during both variants.

| Workload | Previous kernel, three runs | New kernel, three runs |
|---|---:|---:|
| boundary17 | 2.399963 / 2.272490 / 2.227638 s | 1.850710 / 1.719120 / 1.692365 s |
| store5 | 0.652440 / 0.642549 / 0.609502 s | 0.614628 / 0.460782 / 0.452186 s |

Mean additional steady-state gains: 1.31x / 1.25x. Every trace retains the
earlier exact hash and independent comparison. Shared compile/emission:
6.023240 / 15.640179 s. Previous/new executor setup: 2.141105 / 1.752181 s.
Previous reset+ROM: 0.189108–0.400942 s; new: 0.391337–0.502654 s.
Previous seed: 0.016495–0.018833 s; new: 0.021309–0.025068 s.
Adjacency/cache construction increases reset cost; none is hidden in inference.

The same private full-phased Red64 retains both CPU and bus hashes: setup
2.989865 s, checked execution 10.490564 s, compared with the preceding
12.899705-s run. This is an overlapping diagnostic rather than a controlled
paired game benchmark. Forward profile: 10.463605 s; convolution 0.744440 s,
projection 3.384240 s, norms 2.171025 s, GDN 0.600923 s. Generated work is
unchanged. No commercial frame or gameplay FPS follows.

Final native/arithmetic gate: four tests, 5.93 s, including 180 edge transitions
against the original COO expression and every bf16 activation bit pattern.
Stock HF and all 501 legal timed paths: five tests, 137.37 s. Both independent
C/formula full-frame profiles: two tests, 193.54 s, with unchanged CPU/phase/
pixel hashes. Full-phased frame setup/execution: 3.257857 / 124.159707 s;
these regression times overlap other checks and are not speed comparisons.

## Bit-proved HALT fixed points

The opt-in [idle cache](IDLE_CACHE.md) reuses only an actual emitted record whose
entire numeric state is a fixed point. It stops at every peripheral input or
bus transition. This paired benchmark uses the same original 1 MiB HALT/JR
cartridge, full DMG/MBC3 phases, and independent CPU/bus comparisons. No other
project tests ran during the pair. Order: uncached/cached/cached/uncached.

| Cost | No cache, two runs | Cache, two runs |
|---|---:|---:|
| Machine/ROM/seed setup | 2.470347 / 1.057443 s | 1.106864 / 1.100390 s |
| Two physical qualification instructions | 0.261311 / 0.226534 s | 0.258247 / 0.244499 s |
| Following 128 logical instructions | 15.770981 / 16.739016 s | 0.738010 / 0.740483 s |

Checkpoint load: 0.916520 s, shared and excluded from all rows. The first
machine setup includes cold native initialization. Mean steady-state gain:
21.99x for this waiting program. Each run executes 130 logical records / 520 T.
Cached runs reuse 122 records / 4,514 forward tokens, and physically execute
312 forwards including prefill/inputs, versus 4,826 without cache. All model
bits, logical positions, input traces and peripheral states compare exactly.
CPU hash `c0ea05824a9fde110a50aadf9c24a3fbbdceb38e8fb39e94a30b97cc20697e55`;
phase hash `6b0c397a862189a92a49e0d81c2b88fc6221d1dd124777839572ce55b820108c`.
Active instruction streams do not receive this speedup; no game FPS follows.

## Sparse consumers of normalization and MLP gates

Normalization still squares and reduces every residual input in the same order.
It computes output values only at columns consumed by the following sparse
projections; dense consumers fall back to the full output loop. MLP activation
products likewise evaluate only columns consumed by the down projection. These
are ordinary tensor dependencies, with no guest instruction/address knowledge.
Unconsumed temporary values are never state and never read by later products.

A paired run alternates the `10c9fc7` kernel and the new kernel on the same
weights and original full-memory programs. One qualification process ran during
both variants. Shared compiler/emission: 6.456780 / 16.280268 s. Previous/new
executor construction: 1.119246 / 1.018701 s. Reset+ROM costs: previous
0.409848–0.657874 s, new 0.396654–0.505363 s; seed: previous
0.020501–0.023622 s, new 0.019194–0.020841 s. All are excluded from inference.

| Workload | Previous kernel, three runs | Selected consumers, three runs |
|---|---:|---:|
| boundary17 | 1.628611 / 1.843291 / 1.649622 s | 1.043464 / 1.116831 / 1.051639 s |
| store5 | 0.474159 / 0.494703 / 0.442747 s | 0.299867 / 0.302487 / 0.295587 s |

Mean additional gains: 1.59x / 1.57x. Both exact CPU hashes and instruction/token/
T-cycle counts remain those reported above. Numerical checks include unused
normalization inputs containing large values, Inf/NaN, signed zero and sparse/
dense overlapping consumer sets. Their influence on the full reduction remains
bit-exact. Native/arithmetic: four tests, 6.37 s; added normalization test:
1.66 s. Stock HF, all legal paths in three timed profiles, and the independent
C/formula full-frame regression: six tests, 381.63 s. These concurrent regression
times are validation costs, not standalone performance benchmarks.

## Bit-proved single-instruction busy waits

The optional numeric fixed-point cache also qualifies an original `JR -2`
program, without inspecting its opcode. Repeated generated PCs only nominate
a full model-state comparison. Every peripheral T-cycle and transient bus flag
still executes; multi-instruction loops are outside this optimization.

The same full-phase 1 MiB cartridge runs uncached/cached/cached/uncached, with no
other project qualification running. Both variants share the workspace candidate
kernel. Checkpoint load is 1.999181 s, separate from all following costs.

| Cost | No cache, two runs | Cache, two runs |
|---|---:|---:|
| Machine/ROM/seed setup | 4.327627 / 1.749724 s | 3.625216 / 1.913673 s |
| Three physical qualification instructions | 0.501535 / 0.406912 s | 1.072521 / 0.493429 s |
| Following 128 logical instructions | 22.005814 / 21.065666 s | 2.868730 / 3.907997 s |

Mean steady-state gain: 6.36x for this waiting program. Each run contains 131
records / 1,572 T. Cached runs reuse 114 records / 4,560 forwards, performing
706 physical forwards including inputs/prefill versus 5,266 without cache.
Final model bits, position, complete input traces, host state and CPU/bus hashes
agree exactly, with independent scalar CPU and bus comparisons throughout.
CPU hash `23ff55e3286fdae3b2f0249f7a6dd5cce77069b3829bd1339108fe2ef938b10f`;
phase hash `682937356847701ebef08f11d9ce4b9ae8b8c5471edb672adc378806323e136d`.
Use the idle benchmark's `--wait self_branch` option. This program has different
timing from HALT; its speedup is neither a comparison against HALT nor game FPS.

## Host speculation and reproducible profiles

Idle reuse formerly deep-copied all historical peripheral events before every
attempt. Local rollback now copies current mutable state while retaining the
three append-only histories: events, frame hashes and completed-frame cycles.
Rejection truncates speculative appends. Serialized machine snapshots remain
complete and unchanged.

A host-component pair uses the same privately checked state with 896 genuine
events and two frame boundaries. Each trial performs 128 identical quiet 4-T
ticks and exact rollbacks. Full-copy costs are 1.284008 / 1.183622 s; retained-
history costs are 0.003395 / 0.003294 s. Every final host field and history agrees
exactly. Other qualification overlapped this component measurement; it is not
a CPU speedup or gameplay FPS. Full-memory execution measurements follow
separately when the current checked continuation finishes.

The original full-memory benchmark now accepts `--backend native --profile`.
Profiles cover steady-state forwards only, excluding reset/ROM initialization
and seed tokens. Profiling and ordinary execution retain identical instruction,
token, T-cycle and trace results on both original programs. The profiler itself
adds overhead; its duration is reported separately from uninstrumented pairs.

Additional paired candidates were measured and rejected: persistent workspace
allocation and exact RMS-scalar reuse did not consistently improve both original
full-memory programs. They passed numeric comparisons but are absent from the
maintained tensor kernel. Their detailed measurements remain in the private
engineering receipt; no speedup is claimed for them.

## Maintained-kernel paired waiting programs

These pairs were measured at `9083ab0`, with an eight-record periodic bound and
two prior PC cycles for nomination. They use the maintained tensor arithmetic with host rollback and
optional numeric-period cache, after the visible commercial-frame qualification
finished. No other project inference qualification overlaps them. Unrelated host
load is uncontrolled. Each program has two alternating-order trials, with the
same 1 MiB recurrent-memory coefficients and exact final numeric bits, complete
host state, input transcript, CPU trace and bus-phase trace in both variants.
Checkpoint load is shared and separate: 1.649432 s. The first machine setup
includes native-library compilation; every setup includes ROM initialization and
seed prefill. There are 128 measured steady-state records per run.

| Program | Trial / variant | Setup s | Physical qualification s | Steady s |
|---|---|---:|---:|---:|
| JR -2 | 0 / physical | 4.529148 | 0.504173 | 22.076079 |
| JR -2 | 0 / fixed point | 2.391478 | 0.586714 | 3.416185 |
| JR -2 | 1 / fixed point | 2.196111 | 0.483271 | 2.266500 |
| JR -2 | 1 / physical | 1.689989 | 0.423602 | 20.064133 |
| HRAM poll | 0 / physical | 1.950242 | 1.368877 | 19.952383 |
| HRAM poll | 0 / numeric period | 2.110149 | 1.521769 | 6.736647 |
| HRAM poll | 1 / numeric period | 1.935545 | 0.943321 | 4.963267 |
| HRAM poll | 1 / physical | 1.750467 | 1.292260 | 18.328810 |

JR uses three initial physical records: total 131 records / 1,572 T, with 114
reused records / 4,560 forwards. Actual forwards fall from 5,266 to 706. Mean
steady-state time improves 7.42x. Its CPU/phase hashes are the same as the earlier
JR benchmark. This supersedes the earlier timing measured with a shared,
subsequently rejected workspace candidate; those historical figures remain labeled.

The original HRAM poll is `LDH A,[FFB0]; AND A; JR Z` back to the read. Nine
initial records execute physically in both variants: total 137 records / 1,276 T,
88 reused records / 3,518 forwards, 5,500 versus 1,982 actual forwards. Repeated
peripheral changes still force physical requalification within the measured
steady interval. Mean improvement is 3.27x. CPU SHA-256:
`da463e4b721764ccebb2ab4c7e30eb1c981f04bd8e254423bd6c2a752b91e23a`;
phase SHA-256: `beab384f7b3fd30ae8c46aa33715d4bb71f3dd6d1d19849dc72bbbcdad55ab93`.
These are waiting programs, without an active-gameplay or FPS inference.

```sh
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --wait self_branch --instructions 128 --repeat 2
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --wait poll --periodic --instructions 128 --repeat 2
```

The separate `qwengameboy.prepared_benchmark` compares the same private prepared
program with physical inference and numeric-period reuse. Both variants perform
an identical physical warmup. Cache qualification is included in measured
execution, rather than subtracted. It checks every record/phase independently
and requires identical final numeric state, host state and transcripts across
alternating trials. Prepared-source hash, measurement source hash and exact
counts stay in a private report. It never modifies the requested screenshot.

The first prepared stats measurement covers 32 physical warmup records and 256
measured records, ending at 2,252 T. All four alternating runs agree in complete
state, 11,871 actual forwards and CPU/phase transcripts. Physical times are
40.244224 / 30.336993 s; cache-enabled times 28.721484 / 31.829500 s, with **zero
reused records in either run**. These are not evidence of a cache speedup. A
concurrent trace-inspection load also qualifies their timing. Source loading is
separate (1.475854 s); setup and physical warmup are individually reported.

The existing checked full-frame trace explains the next target: its dominant
unchanging CPU wait first appears at record 1,045 and has a nine-instruction
period, outside the initial eight-record bound. The measured first 288 records
do not reach that wait. Qualification of the longer loop remains separate from
this negative early-segment result; repeated PCs alone cannot authorize reuse.


## Actual game sound-wait continuation

The sixteen-record bound and earlier PC nomination qualify the genuine
nine-record sound wait, but the measured interval yields little reuse. A checked
1,045-record / 9,500-T prefix is restored for each run. Its CPU, bus and input
transcripts match the preceding physically checked visible-frame proof exactly.
Both modes then execute 32 physical warmup records and the same 256 measured
records, ending at record 1,333 / 11,932 T. Qualification is included in execution.

| Trial / variant | Setup s | Physical warmup s | Execution s | Measured physical forwards | Reused records |
|---|---:|---:|---:|---:|---:|
| 0 / physical | 3.315876 | 3.353768 | 27.636996 | 10,249 | 0 |
| 0 / numeric period | 1.796470 | 3.363669 | 28.493803 | 10,051 | 5 |
| 1 / numeric period | 1.762429 | 3.629509 | 27.662485 | 10,051 | 5 |
| 1 / physical | 1.867273 | 4.297663 | 27.263486 | 10,249 | 0 |

Every final model bit and complete host/input/CPU/bus transcript agrees, with
independent scalar CPU/phase checks at every measured boundary. Reuse saves
198 forwards, without repaying qualification cost. **No game-wait speedup is
claimed.** No other project inference or reference advancement overlaps these
pairs; unrelated host load remains uncontrolled. Shared checkpoint loading takes
0.900614 s, separate from setup; physical warmup costs 1,284 forwards in every run. Private source and
measurement hashes bind the report, without publishing commercial data. The
validated `--resume` path avoids repeating the checked prefix in every trial.


A peripheral lookahead filter then repeats the exact same checked continuation.
Every final numeric bit, host field and CPU/input/bus transcript agrees with
both the physical control and the preceding unfiltered-cache runs. Each cached
run rejects 25 nominations before copying model state, physically qualifies four
periods and reuses the same five records / 198 forwards.

| Trial / variant | Setup s | Physical warmup s | Execution s |
|---|---:|---:|---:|
| 0 / physical | 3.982830 | 4.518956 | 36.596484 |
| 0 / filtered numeric period | 2.008517 | 3.744023 | 26.608373 |
| 1 / filtered numeric period | 1.651300 | 2.910486 | 26.544925 |
| 1 / physical | 1.819524 | 3.899366 | 31.725652 |

Measured physical forwards remain 10,249 versus 10,051. Qualification stays
inside execution. No project inference or reference advancement overlaps these
pairs. The physical controls vary substantially from the preceding unfiltered
measurement, despite unchanged physical tensor arithmetic. These are raw wall
times with uncontrolled host load, not an isolated causal speedup or gameplay
FPS result. Runtime source hashes now accompany the measurement source hash.


## Fused residual/RMS reuse

The preceding RMS candidates copied or rescanned complete inputs and were
rejected. This candidate detects input changes inside the residual update that
already executes. It retains an RMS inverse only while every input bit remains
identical, including signed zero and first-residual rounding. A changed input
uses the original full reduction tree; learned weights and selected outputs are
reapplied. The scalar lives only within one physical token forward.

Four alternating pairs compare the published `b4a2e6b` C kernel with this
candidate on both original full-memory programs. Complete final numeric state,
position, instruction counts and CPU traces agree. No inference or reference
advancement overlaps timing. Mean costs follow; CPU time excludes descheduling,
and both CPU and wall setup/seed costs remain in the private report.

| Program / kernel | ROM reset wall s | Seed wall s | Steady wall s | Steady CPU s |
|---|---:|---:|---:|---:|
| boundary17 / published | 0.599913 | 0.026719 | 1.506263 | 1.452355 |
| boundary17 / fused residual | 0.662528 | 0.028018 | 1.400397 | 1.334971 |
| store5 / published | 0.584029 | 0.025868 | 0.430535 | 0.416846 |
| store5 / fused residual | 0.680676 | 0.025801 | 0.391979 | 0.381310 |

Mean steady CPU improvement is 1.088x for the 17-record boundary program and
1.093x for the five-record store program. Mean wall improvement is 1.076x /
1.098x. One boundary pair has a small regression; the other three improve. All
four store pairs improve. These are bounded kernel measurements, not FPS.
Circuit compilation takes 7.091408 s, emission 22.468498 s, and executor setup
1.397832 / 1.312998 s, separate from the measured program execution.

Separate instrumented passes report 34,652 actual RMS reductions / 135,088
reused scalars for 492 boundary forwards and 9,659 / 40,021 for 144 store
forwards. Profiling timings are excluded from the uninstrumented pairs. The
benchmark now reports process CPU time alongside wall time for reset, seed and
steady execution. Four native/NumPy tests pass in 6.74 s. Eight expanded tests
pass in 486.12 s: arithmetic edges, two separate stock-HF checks, all base/CB
opcode paths and both actual full-frame homebrew profiles against the unchanged
independent C renderer. The candidate is retained as the maintained kernel.


## Structural-zero residual work

The phased full-memory checkpoint has 176 executed layers with 7,168 hidden
columns. The two residual projections together address 43,532 distinct output
rows across layers, versus 2,523,136 rows in full scans. Their absent coefficient
rows are exactly +0. Once every current residual input is rounded, finite and
free of negative zero, adding +0 cannot change its bits. The kernel then visits
only structural output rows, using existing stable row adjacency. It reads the
projection cache directly, avoiding a full output copy into a transient buffer.
The first residual always scans/rounds every input. Infinity, NaN or negative
zero results disable sparse traversal until a complete pass establishes the
precondition again. Changes still invalidate the exact RMS scalar. No guest
register, instruction or address is used to choose this path.

Two alternating screening pairs compare the published `4ddf6da` kernel with
this candidate on the same original full-memory programs. All complete model
state bits, positions, instruction/token/cycle counts and CPU trace hashes agree.
The uninterrupted boot proof overlaps these measurements; unrelated host load
is uncontrolled. These are screening observations, not isolated speedup claims.

| Program / kernel | Steady wall s | Steady process CPU s |
|---|---:|---:|
| boundary17 / published | 1.595909 | 1.452022 |
| boundary17 / sparse residual | 1.179479 | 1.103488 |
| store5 / published | 0.453688 | 0.422432 |
| store5 / sparse residual | 0.313216 | 0.303588 |

Compilation takes 9.060577 s, emission 24.157342 s and executor setup
1.492896 / 1.384368 s. Each ROM reset and seed is timed separately in the
private report, outside steady execution. A new direct arithmetic fixture
compares every residual bit and input-change decision against full evaluation,
including unrounded inputs, duplicate/unsorted support, signed zero, infinity
and NaN. Thirteen qualification tests pass in 474.06 s: four native/NumPy checks,
four direct arithmetic checks, two stock-HF comparisons, every base/CB path
and both actual full-frame homebrew profiles against the independent C renderer.
The optimization is retained. The controlled comparison below follows completion
of the uninterrupted boot budget. No gameplay FPS is inferred.

A preceding four-column grouped matrix-change check is rejected: mixed pairs
and small noisy differences do not justify retaining that extra path. Its
complete states/traces match and seven focused checks pass, but the published
individual-column check remains the baseline.

## Sparse residual comparison without concurrent project execution

After the boot budget and functional tests finish, four alternating pairs compare
the exact `4ddf6da` C source with the maintained `97cb439` kernel, also present
in `7775f9e`. No other project inference or reference advancement runs during
measurement; unrelated host load remains uncontrolled. Every complete numeric
state bit, position, CPU trace hash and record/token/T-cycle count agrees in all
16 uninstrumented runs. The original programs and bus profile are unchanged.

| Program / kernel | Mean ROM reset wall s | Mean seed wall s | Mean steady wall s | Mean steady process CPU s |
|---|---:|---:|---:|---:|
| boundary17 / previous | 1.405147 | 0.070948 | 3.975163 | 2.037906 |
| boundary17 / sparse residual | 1.658429 | 0.076981 | 3.090865 | 1.726535 |
| store5 / previous | 1.262068 | 0.090194 | 1.147578 | 0.603110 |
| store5 / sparse residual | 1.377726 | 0.063258 | 0.965576 | 0.507515 |

Steady wall times by alternating pair:

| Program / kernel | Pair 1 s | Pair 2 s | Pair 3 s | Pair 4 s |
|---|---:|---:|---:|---:|
| boundary17 / previous | 3.554636 | 3.641284 | 3.936361 | 4.768371 |
| boundary17 / sparse residual | 2.979652 | 3.020125 | 3.321496 | 3.042187 |
| store5 / previous | 1.088162 | 1.092009 | 1.147930 | 1.262211 |
| store5 / sparse residual | 0.929340 | 0.791428 | 1.181841 | 0.959696 |

All eight process-CPU pairs improve. Mean steady CPU ratios are 1.180x and
1.188x; mean wall ratios 1.286x and 1.188x. One store wall pair regresses, and
wall costs vary substantially across the run. These are bounded paired results,
not a clean-machine guarantee or gameplay FPS. Earlier incremental ratios are
not multiplied together.

Shared circuit compilation/emission: 17.780572 / 54.417440 s. Native C compilation
is 0.742629 / 0.338500 s; executor setup 3.812955 / 3.275786 s (previous / sparse).
Reset and seed costs above are excluded from steady execution; their process
CPU costs, raw pairs and source hashes remain in the private report. Separate
instrumented passes preserve identical RMS reduction/hit counts: 34,652/135,088
for boundary17 and 9,659/40,021 for store5. Profiling is excluded from paired
measurements. The same stock-HF/native/reference qualification remains the
13-test gate above; this benchmark does not replace it.

## Projection cache views

The generic kernel now reads unchanged projection and convolution results
directly from their caches. Nonlinear gate products still use separate scratch;
raw projection caches are never overwritten by activations. This removes six
full output copies per layer and the unused dense double scratch allocation.
The coefficient layout, arithmetic order, bf16 boundaries and model-state ABI
are unchanged. No guest instruction or address selects this optimization.

Four alternating pairs compare exact `12ca391` C source with the candidate on
the original full-memory programs. No other project inference or reference
advancement runs; unrelated host load remains uncontrolled. All 16 complete
numeric states, positions, traces and record/token/T-cycle counts agree.

| Program / kernel | Mean ROM reset wall s | Mean seed wall s | Mean steady wall s | Mean steady process CPU s |
|---|---:|---:|---:|---:|
| boundary17 / previous | 0.457259 | 0.022478 | 0.878832 | 0.838792 |
| boundary17 / cache views | 0.536851 | 0.018310 | 0.627856 | 0.607491 |
| store5 / previous | 0.461035 | 0.020495 | 0.258323 | 0.248397 |
| store5 / cache views | 0.579921 | 0.021768 | 0.200731 | 0.191552 |

Steady wall times by alternating pair:

| Program / kernel | Pair 1 s | Pair 2 s | Pair 3 s | Pair 4 s |
|---|---:|---:|---:|---:|
| boundary17 / previous | 0.820090 | 0.743342 | 0.946728 | 1.005169 |
| boundary17 / cache views | 0.701970 | 0.594245 | 0.552187 | 0.663022 |
| store5 / previous | 0.211060 | 0.221819 | 0.311800 | 0.288614 |
| store5 / cache views | 0.256685 | 0.156407 | 0.167213 | 0.222621 |

Mean steady CPU ratios are 1.381x and 1.297x; wall ratios 1.400x and 1.287x.
All four boundary pairs improve. The first store pair regresses in both wall
and CPU time; its other three pairs improve. These bounded measurements do
not imply gameplay FPS, and ratios from earlier optimizations are not multiplied.

Shared circuit compilation/emission: 7.505482 / 21.375296 s. C compilation:
0.618891 / 0.276600 s; executor setup: 1.111527 / 0.978393 s (previous/candidate).
ROM reset and seed above are separate from steady execution. Separate profiled
passes report projection time 0.486378 to 0.229059 s for boundary17 and 0.152198
to 0.085717 s for store5; these passes are excluded from the paired means.
RMS reduction/cache-hit counts are unchanged. Source hashes and every raw
measurement remain in the private report.

Thirteen selected qualification cases pass across four scoped runs: native/
NumPy state and direct arithmetic checks (8, 9.51 s), all base/CB paths
(1, 59.79 s), stock-HF CPU and timed write/load/IRQ checks for both bus profiles
(3, 379.16 s), and the independently checked start-of-M full-frame homebrew
(1, 129.31 s). The frame retains all 23,040 C/formula pixels and all CPU/access
phases, with 2,985 records, 125,076 tokens and no reuse. The candidate is retained.

## Reproducible whole-backend comparison

```sh
uv run python -m qwengameboy.benchmark --backend compare --repeat 2
```

This command builds one common full-memory circuit and emitted coefficient set,
then alternates NumPy/native order for each pair. It independently checks each
trace against SM83 and compares all recurrent/convolution bits, next token,
position and counts across every run. It records source/model hashes and keeps
compile, emission, executor setup, ROM reset, seed and steady execution separate.
Invalid repeat counts reject before compilation. Profiling remains a separate
native-only mode.

Two alternating pairs pass with the cache-view kernel. No other project
inference or reference advancement runs; unrelated host load is uncontrolled.

| Program / backend | Steady wall pair 1 / 2 s | Steady CPU pair 1 / 2 s |
|---|---:|---:|
| boundary17 / NumPy | 63.053489 / 51.055104 | 56.832419 / 47.398700 |
| boundary17 / native | 0.982429 / 0.815439 | 0.872856 / 0.755128 |
| store5 / NumPy | 17.600275 / 13.007576 | 16.157507 / 12.359357 |
| store5 / native | 0.291572 / 0.249029 | 0.257891 / 0.229244 |

Mean wall ratios are 63.469x / 56.618x; process-CPU ratios 64.025x / 58.540x.
These directly measured whole-backend ratios replace extrapolation from
incremental optimizations. They apply to the original 17-record / five-record
full-memory programs, not the more expensive phased commercial workload or FPS.
All eight complete states and traces agree. Original trace hashes remain
`d5f3abda149e90c6751e600637ebc112d9e731fe44d6541785aef62835d7f2ca` and
`7866510e1df0223b4f497550d1643ca4404993b3994a74c23fbea4a5ea494a89`.

Shared compilation/emission: 8.537181 / 26.954462 s. NumPy/native executor
setup: 1.163428 / 3.227823 s, including any native library setup. Mean ROM
reset/seed wall costs: boundary17 NumPy 0.155373 / 0.259672 s, native
0.679098 / 0.025609 s; store5 NumPy 0.116604 / 0.199897 s, native
0.632745 / 0.025400 s. Raw process-CPU setup-stage costs and source hashes
remain private. Native reset is slower here; it is not hidden in steady timing.
The actual paired CLI run and Ruff checks pass.

## Rejected complete-normalization reuse

A subsequent candidate reuses a complete normalized vector only when the
residual input is unchanged bit for bit and normalization weights match. Nine
distinct native/arithmetic cases pass across two scoped runs, including partial
consumer sets, changing weights, invalidation, signed zero and NaN. All 16
complete states and traces in four controlled alternating pairs agree.
No other project inference or reference advancement overlaps the measurements.

Mean steady process CPU is 0.580812 to 0.566272 s for boundary17, but three of
its four CPU pairs regress. Store5 mean CPU rises 0.163924 to 0.172877 s; mean
wall rises 0.166235 to 0.176823 s. The isolated profiled normalization cost also
rises for store5. This mixed result does not justify the extra path. The
candidate and its candidate-only fixture are removed; the published cache-view
kernel remains unchanged. Raw measurements and source hashes stay private.

An immutable-embedding inverse-normalization cache is also removed after an
initial two-pair screening. Eight native/arithmetic cases pass (9.54 s), and
four warm-reuse/restore cases pass again after strengthening (7.66 s). All
eight full-memory states/traces agree. Both store5 process-CPU pairs regress:
0.231457 / 0.290665 s baseline versus 0.245243 / 0.317749 s candidate.
Boundary17 is mixed, 0.753431 / 1.099104 versus 0.896911 / 0.963649 s.
These screening runs overlap two functional compiled runs and reference
preparation; they are not an isolated performance comparison. Separate profiles
save only 422 of 34,652 and 104 of 9,659 normalization reductions. No useful
benefit is established, so the candidate and candidate-only test changes are
removed without extending qualification. The original entry point and qualified
cache-view kernel remain maintained. The ongoing commercial CPU/frame proofs
retain the qualified kernel.

An incremental RMS reduction tree also passes eight native/arithmetic cases
(10.04 s) and a direct 14-size sum/output-bit fixture (1.20 s), including
nonfinite values and unchanged queries. Eight original-program screening
states/traces and six active-cartridge states/traces agree. It reduces RMS
work but both active-cartridge process-CPU pairs regress: baseline
10.099477 / 9.441006 s versus 10.320554 / 10.803440 s for the same 128 records.
Its per-change bookkeeping does not establish a useful overall improvement.
The candidate and candidate-only test are removed. These overlapping functional
screenings are not isolated performance comparisons.

## Exact output-projection prefix sharing

Stable COO row order exposes identical double-addition prefixes. A generic
coefficient trie evaluates each identical prefix once, with the original term
order, zero-input handling and final bf16 rounding. It neither approximates
logits nor uses guest meanings. The full phased output matrix has 172,032
coefficient terms in 12,288 nonempty rows; the trie uses 24,590 non-root nodes.
Empty rows remain +0. A coefficient-count threshold keeps the ordinary sparse
operator for projections with insufficient sharing. Derived sums rebuild on
reset/restore and invalidate with other projection caches on numeric replay.

Two alternating screening pairs use both unchanged original 1 MiB programs.
All eight complete numeric states, positions, CPU traces and counts agree.
Compilation/emission take 9.399626 / 26.537418 s, and executor setup takes
1.484130 / 1.312378 s; reset/ROM initialization and seeding are also separate
in the private report. Both C variants use the same Python setup, including
trie construction; the published C ignores the added optional pointer.

| Program / kernel | Steady wall s, two runs | Steady process CPU s, two runs |
|---|---|---|
| boundary17 / published | 0.806255 / 0.820765 | 0.778272 / 0.779787 |
| boundary17 / prefix | 0.601959 / 0.901621 | 0.598839 / 0.789723 |
| store5 / published | 0.255027 / 0.224945 | 0.239886 / 0.218508 |
| store5 / prefix | 0.218804 / 0.213954 | 0.213826 / 0.201051 |

One boundary pair regresses. Separate uninstrumented active-cartridge pairs
execute the same 128 records / 5,238 forwards from an existing checked
full-memory state. All six final numeric/host states and CPU/input/phase
transcripts agree, including two separate instrumented passes.

| Kernel | Active interval wall s, two runs | Process CPU s, two runs |
|---|---|---|
| published | 12.645581 / 12.508037 | 12.009578 / 11.654913 |
| prefix | 10.322627 / 9.328384 | 9.848590 / 9.136465 |

Load/setup costs are separate: weights load 1.199767 s, machine setup
2.304023 / 2.225969 s, with each source restore measured outside execution.
The separate instrumented output projection falls from 2.128552 to 0.315865 s;
this component measurement is not a whole-runtime speedup. Uninterrupted boot,
scripted battle, reference preparation and qualification overlap these
screenings. They are not an isolated causal speedup or gameplay FPS claim.

The prefix operator is retained after qualification: eight native/arithmetic
checks pass in 10.45 s, and its new direct COO-prefix edge fixture passes in
1.30 s. Six further checks pass in 498.42 s: all 512 base/CB decode paths,
stock-HF execution, both stock-HF staged-read cases and both write/load/early-IRQ
profiles. Both actual full-frame homebrew profiles pass in 138.78 s, including
every scalar CPU/access comparison, all 23,040 independent C pixels and the
unchanged coordinate formula. No coefficient or authoritative-state format
changes are needed. The active boot and battle processes finish their current
budgets under the preceding kernel; later continuations can use this qualified
operator without replacing their current execution route.


## Native numeric-capture screening

A profile of 512 checked full-memory commercial wait records finds repeated
Python deep copies and per-array comparisons in fixed-point qualification.
The maintained native capture path packs all numeric state bytes and compares
them in C; it changes no tensor arithmetic or CPU execution. An eight-run
screen restores the same checked 106,496-record source in four alternating
Python-capture/native-capture pairs. Every run executes 512 more records,
reuses 451 proved records and physically forwards 2,345 tokens. Every final
recurrent/history bit, position, host field, controller continuation, independent
CPU/bus state and input/CPU/phase trace agrees. Final clock is 522,936 T.

| Trial | Python wall / process CPU (s) | Native capture wall / process CPU (s) |
|---|---:|---:|
| 0 | 4.862735 / 4.698882 | 4.495147 / 4.290921 |
| 1 | 4.966944 / 4.703639 | 4.667968 / 4.472526 |
| 2 | 4.552581 / 4.359341 | 5.072263 / 4.715307 |
| 3 | 4.754544 / 4.558448 | 4.662460 / 4.378594 |

Mean wall is 4.784201 versus 4.724459 s; process CPU is 4.580077 versus
4.464337 s. One pair regresses in both measures. These runs overlap functional
boot, battle, reference and qualification work: they establish exactness and
a modest screening result, not an isolated causal speedup or gameplay FPS.
Source load is 3.693604 s, model setup 4.178092 s, and each restoration
2.493277–3.723771 s, all outside the checked block. The source file is opened
once and retained by file descriptor, so ongoing atomic checkpoint replacement
cannot change the screened initial condition. Full-state equality checks and
report construction are also outside the timed block.

The private receipt SHA-256 is
`6e72042afba129e0898ad995c5e917229f7cf5acd0741174f23ddd4049e07a40`;
frozen source hash is
`98af4aed6b6896ae36903361f901e99726cc9148fc30d4bc095560d8a48428cb`.
All private source/replay paths stay outside Git. Five native cases pass in
6.93 s, including complete captured-byte and signed-zero/NaN-payload checks.
Eight no-cache/reference/stock-HF idle cases pass in 227.97 s, covering HALT,
slow/fast timer, joypad, DMA, PPU, self-branch and disk restoration.


## Exact gated-delta decay reuse

A small generic arithmetic cache retains the gated-delta decay value only while
the rounded `a + dt` operand and `A_log` are bit-identical. Its key distinguishes
signed zero and NaN payloads. Changed operands recompute the original float
expression; reset/restore rebuild derived caches. Recurrent updates, key/query
math, coefficients and bf16 boundaries are unchanged. An optional null cache
executes the original expression and provides the comparison control.

The same full-memory boundary/store programs are screened in two alternating
pairs, with eight final numeric states/positions/traces matching reference and
each other. The native kernel is the same in both controls; only its decay-cache
pointer is disabled for the baseline. Setup/reset/ROM seeding remain separate.

| Program / trial | Uncached wall / process CPU (s) | Cached wall / process CPU (s) |
|---|---:|---:|
| Boundary / 0 | 0.835104 / 0.791120 | 0.806981 / 0.778681 |
| Boundary / 1 | 0.710385 / 0.696423 | 0.632004 / 0.624448 |
| Store / 0 | 0.262179 / 0.243829 | 0.217862 / 0.208586 |
| Store / 1 | 0.250126 / 0.240682 | 0.200348 / 0.199033 |

Compile/emission are 8.133810 / 24.333283 s. Executor setup is 3.000222 /
1.688846 s; those cold/order-sensitive values do not establish a setup gain.
Each run separately records reset/ROM and seed time in its private receipt,
SHA-256 `3d20000d4c5e444c4c0607cb8855f3d04905f9aa72cecc1ca68e030987a196ec`.

A distinct active cartridge source repeats the same 128 physical records / 5,238
forwards in four alternating pairs, with no idle reuse. All eight final numeric,
host, independent CPU/bus and trace states agree. Two additional instrumented
passes agree separately.

| Trial | Uncached wall / process CPU (s) | Cached wall / process CPU (s) |
|---|---:|---:|
| 0 | 9.025828 / 8.587705 | 7.471016 / 7.310178 |
| 1 | 10.079030 / 9.175312 | 7.550172 / 7.365931 |
| 2 | 9.477391 / 8.944225 | 8.875207 / 8.625050 |
| 3 | 9.802907 / 9.290713 | 9.678510 / 9.209593 |

Mean wall is 9.596289 versus 8.393726 s, process CPU 8.999489 versus 8.127688 s.
The source load is 0.606945 s, model setup 4.198149 s and restoration outside
execution is 0.682713–0.980408 s. Separate diagnostics report gated-delta time
2.200849 versus 1.756473 s; forward totals are 12.107062 versus 10.677339 s.
These instrumented totals are not the uninstrumented measurements above.
The private active-source receipt, including diagnostics, has SHA-256
`5e168c2677ff5246097e01eb43675ef0814f32a4e0beb405be30e736a20834f2`;
source checkpoint SHA-256 is
`e93dbb21c0c1d108a48e8a6b2762a87bd9351390af60d11b974e1eec9a9da7ff`.
All screens overlap functional jobs and qualification. Gains vary substantially;
no isolated causal speedup, compounded multiplier or gameplay FPS is claimed.

## Skip unused sigmoid outputs

The runtime now evaluates beta sigmoid only for heads with nonzero output
coefficients, using its existing generic active-head list. Every active head
keeps the original float expression and bf16 boundary. The full phased model
has 3,252 active layer/head pairs out of 5,632; memory and recurrent updates are
unchanged. The baseline is the preceding published kernel with identical ABI.

Two alternating pairs of the original full-memory programs produce eight exact
final states and traces. Compile/emission take 9.670232 / 27.827204 s; baseline /
candidate executor setup takes 3.222319 / 1.711707 s, outside steady execution.
Cold/order effects prevent treating these setup values as an improvement.

| Program / trial | All heads wall / CPU (s) | Active heads wall / CPU (s) |
|---|---:|---:|
| Boundary / 0 | 0.819264 / 0.762676 | 0.814122 / 0.753948 |
| Boundary / 1 | 0.969692 / 0.849955 | 0.932996 / 0.808948 |
| Store / 0 | 0.228624 / 0.214857 | 0.223345 / 0.209063 |
| Store / 1 | 0.289060 / 0.265000 | 0.221152 / 0.209727 |

ROM reset/seed costs remain separately recorded in the private receipt,
SHA-256 `e4563507919eb40124e93d9b74288bfeb912c581598f1194a128d60a135844be`.
Original instruction/token/T-cycle counts and trace hashes remain unchanged.

Four alternating pairs repeat the checked active-cartridge 128-record / 5,238-
forward source. All eight final numeric states, CPU/bus states and traces agree,
with no memoization. Mean wall is 10.594885 versus 10.342482 s and process CPU
9.756296 versus 9.540847 s. One pair regresses in wall, another in CPU. Source
load 0.709229 s, setup 4.795560 s and per-run restoration remain outside execution.
Receipt SHA-256 is
`e91618fd6f4f20a6c59f7bbeb598d9577b343f0bfe0d1bf70199fe2ab1346eb2`.
These concurrent functional screens show only a small, variable improvement;
they do not establish isolated speedup, a combined multiplier or gameplay FPS.

## Cached key/query support

A derived per-layer/key-head cache retains only the count of nonzero key/query
coordinates and the single-key row index. Pending query/key convolution writes
invalidate it; reset, restore and numeric-state rebinding rebuild it. Value
coordinates do not affect that support. Actual key/query values, normalization,
recurrent updates and readout arithmetic remain unchanged. A null pointer
recomputes support in the original loop and serves as the comparison control.

The original full-memory programs run two alternating pairs, with all eight
complete states and traces equal and original counters/hashes unchanged.

| Program / trial | Recompute wall / CPU (s) | Cache wall / CPU (s) |
|---|---:|---:|
| Boundary / 0 | 0.972114 / 0.898302 | 0.742635 / 0.689252 |
| Boundary / 1 | 0.942354 / 0.882540 | 0.772420 / 0.721751 |
| Store / 0 | 0.303444 / 0.278509 | 0.217767 / 0.204773 |
| Store / 1 | 0.274438 / 0.255917 | 0.213945 / 0.199637 |

Compile/emission are 9.284858 / 28.161011 s; recompute/cache executor setup is
2.713137 / 1.723322 s. Cold setup, per-run ROM reset and seeding are outside
steady execution. Raw separated costs remain in the private receipt, SHA-256
`75d338f84b3a8de9c16f78d74e962aae2846f37900e2655512dfbbc70d79d373`.

Four alternating active-cartridge pairs each execute the same 128 records /
5,238 physical forwards, with no idle reuse. All eight complete numeric,
host, scalar CPU/bus and trace states agree. Mean wall is 10.736150 versus
9.128604 s, process CPU 10.174368 versus 8.449818 s. Source load 0.691582 s,
setup 4.918643 s and each restoration are outside execution. Two separate
instrumented passes also agree; gated-delta time is 2.316924 versus 0.442157 s,
with forward totals 12.048429 versus 10.051994 s. These diagnostic totals are
separate from the uninstrumented means.

The private active receipt including diagnostics has SHA-256
`c7a707763d0cd5b13ecbffedaaea74b8b129140db7aa51d6d5a867dd5fc22ae7`.
The frozen source is the same checked damage-calculation checkpoint used above.
All measurements overlap functional jobs. They are exactness and screening
evidence, not isolated causal speedups, compounded multipliers or gameplay FPS.


## Later uninterrupted boot cache screen

A frozen checkpoint at 201,061 checked records is used for four alternating
physical/periodic continuations. Each starts with the same sixteen physical
warmup records / 631 forwards, then measures 128 records / 5,038 physical
forwards, ending at 201,205 records / 1,368,436 T. Every final numeric bit,
host/input transcript, CPU record and bus phase agrees, with scalar CPU/access
checking throughout. No periodic record is reused. Nine physical qualification
attempts and 23 peripheral rejections occur in each periodic variant.

| Trial / variant | Setup s | Physical warmup s | Execution s |
|---|---:|---:|---:|
| 0 / physical | 16.158294 | 0.693126 | 5.205413 |
| 0 / periodic | 15.202035 | 0.716988 | 6.435947 |
| 1 / periodic | 15.311097 | 0.692208 | 7.452975 |
| 1 / physical | 15.347886 | 0.707285 | 5.694131 |

Shared model loading is 0.746942 s, outside those costs. Other functional runs
continue concurrently. These bounded measurements reject periodic reuse for
this segment; no speedup or gameplay FPS follows. The live boot retains its
preceding fixed-point policy. Private receipt SHA-256 is
`ce5a7a4f72900ff8c34bb29b316ab25b72d5074496ca339a7e83173d368b21a1`.

## Token-level numeric replay for asynchronous full-memory peers

An opt-in `ForwardTape` records physical inference's literal numeric writes per
input token. Two equal generated record periods only nominate a candidate. Its
whole convolution/recurrent state and next token must close bit-exactly after
another physically executed period. Only then may the tape replay. Each input
must equal the recorded token; a mismatch immediately resumes physical tensor
inference at the exact intermediate state. The ordinary scheduler still runs
every bus phase, peripheral tick and independent CPU/access comparison.

The frozen private paired cartridge wait starts at 6,496 checked records per
peer. Both use the original end-of-M full-1-MiB ROM/all-ERAM checkpoint. Four
alternating runs execute 64 combined warmup records, then the same 512 measured
records / 19,028 logical forwards. After both intervals, every model bit, next
token, position, host/controller/reference state, scheduler state and complete
input/CPU/phase traces agree across all four runs.

| Trial / policy | Setup s | Warmup s | Measured wall s | Process CPU s | Reused forwards |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 physical | 7.526784 | 3.436597 | 26.745157 | 25.832355 | 0 |
| 0 tape | 5.282645 | 2.481561 | 5.030373 | 4.881887 | 17,464 |
| 1 tape | 5.014000 | 2.721159 | 5.053228 | 4.894741 | 17,464 |
| 1 physical | 5.924703 | 3.459707 | 27.076846 | 26.431441 | 0 |

Shared file loading/hashing takes 3.848514 s outside those columns. Setup,
warmup, verification and snapshot storage are outside measured execution.
Concurrent project jobs remain active: these are bounded raw measurements,
not an isolated machine comparison or a game FPS claim. Tape runs retain 1,564
physical forwards in the measured interval. Each peer physically qualifies
12 cycles, encounters 11 changed-input misses and makes 13 qualification
attempts over warmup plus measurement. No cable edge occurs in this segment.

Final CPU trace per peer:
`d7bd3fc35fe93762f83d2060e3473e6c6a0a86c5bb3ed5d29821b203b06844c5`.
Final phase prefix per peer:
`668abc51e86a5ca2e370c98410e7aea6318086dd78fc73f725d739ea7dab98eb`.
Frozen source SHA-256:
`5aa121cdaed19d2e0d91b660aa0a403e863f84840fbe4f7736fccb882c13d740`.
Private measured receipt SHA-256:
`e6a917c8afeb8aca93884335602b4fa3fe589a004963a2f4cbb7e224d9d9e3da`.
The receipt pins the exact runtime source hashes; source and commercial inputs
remain outside Git. No commercial trade gate follows from this wait benchmark.

### Retaining admitted convolution support during literal replay

A diagnostic 512-record tape run spent 1.287436 s in twenty derived-cache
invalidations, with 2.097048 s inside 1,564 physical forwards and 4.057490 s
wall time. The nested method measurements overlap and are diagnostic only.

Journal writes target only numeric cells physically visited by that executor
binding. Its admitted convolution rows can therefore be retained during replay.
Arbitrary external numeric mutation still scans history. Such scans union new
rows with previously admitted rows, since a still-valid older journal can make
a row nonzero after its history had shifted out. Rebind/restore starts a fresh
admission set and expires all old journals. Projections, convolution values and
key/query support are still invalidated before physical inference.

The same frozen full-memory paired wait compares the three original invalidation
methods from commit `21600891be2395f90edcd530ed15e7ce133ed7ef` against retained
support. Four alternating runs again match every numeric bit and complete
host/controller/reference, input/CPU/phase and scheduler state after 64 warmup
and 512 measured combined records. Every measured row has 19,028 logical
forwards, of which 17,464 replay and 1,564 execute physically.

| Trial / invalidation | Setup s | Warmup s | Measured wall s | Process CPU s |
| --- | ---: | ---: | ---: | ---: |
| 0 full scan | 5.234226 | 2.072461 | 4.110146 | 4.103238 |
| 0 retained rows | 4.841874 | 2.090239 | 3.059900 | 2.935598 |
| 1 retained rows | 4.605218 | 2.671269 | 2.832889 | 2.802146 |
| 1 full scan | 4.766396 | 2.194211 | 4.309659 | 4.256673 |

These are separate concurrent-run measurements; do not compound their ratios
with previous experiments. File loading, setup, warmup and full-state comparison
are outside measured execution. No guest frame rate or trade completion follows.

Support-retention private receipt SHA-256:
`c66cd7b51df1fea9e7125effd3ab5936bf40fe9e713875932cd3439571a6a4a2`.

The distinct uninterrupted-boot screen has no reusable period: 16 warmup and
128 measured records / 5,038 physical forwards, with zero nominations or reuses.
All four complete states/traces agree. Idle-policy measured times are
6.555964 / 6.395242 s; tape times 6.318964 / 6.237450 s. Setup is
18.658483 / 17.437231 s versus 19.241267 / 18.187712 s; warmup is
0.805226 / 0.798387 s versus 0.939394 / 0.933169 s. Shared weight/ROM
loading is 0.910063 s. This noisy zero-reuse screen establishes no replay
benefit; retain the existing boot policy. Private receipt SHA-256:
`499d52247416b79833787caa35f6ac261d7ce749f93dd9e672379fcdb4d883a3`.

### Coalesced host IO delivery during generated HALT

A separate default-off policy coalesces DIV/STAT/LY and bus restrictions while
the emitted CPU reports HALT, then flushes before possible wake execution. It
changes the disclosed host input-delivery contract, so eager and coalesced model
bits/input streams are not compared for equality during HALT. All six bounded
runs do match CPU records, bus-phase outputs, complete host/ERAM/mapper state,
reference CPU, shared scheduling and ordinary action deadlines. The four
coalesced physical/tape runs additionally agree in every numeric bit, position,
next token and complete input/reference/controller state after warmup and
measurement. Every completed record/access is independently checked.

This repeats the same frozen full-memory paired program and 64 combined warmup /
512 measured records. Setup, warmup, verification and loading are separate.

| Trial / policy | Setup s | Warmup s | Measured wall s | Process CPU s | Physical / logical forwards |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 eager physical | 7.281264 | 3.691479 | 28.616146 | 26.867149 | 19,028 / 19,028 |
| 0 coalesced physical | 5.339756 | 2.963339 | 26.535458 | 25.581576 | 18,944 / 18,944 |
| 0 coalesced tape | 5.605936 | 0.438324 | 0.539760 | 0.524711 | 0 / 18,944 |
| 1 coalesced tape | 5.903685 | 0.510017 | 0.600074 | 0.572428 | 0 / 18,944 |
| 1 coalesced physical | 6.114553 | 3.934785 | 27.797122 | 26.812118 | 18,944 / 18,944 |
| 1 eager physical | 6.159116 | 3.486688 | 28.862684 | 27.170046 | 19,028 / 19,028 |

Physical qualification occurs during warmup; zero physical measured forwards
means exact reuse of that proved cycle, not unqualified CPU execution. These are
concurrent-run raw measurements, not a game FPS claim. CPU/phase hashes equal
the preceding frozen wait. Private receipt SHA-256:
`fa8c1d7491a9a9de454e7de3b38814b2f8c5bf5e2855daaed3ab85dadea41f93`.


### Literal whole-record closure

An additional default-off optimization admits only a one-record numeric cycle
whose six emitted bus phases occur at its boundary, with no CPU bus action.
The cycle must first execute physically and close every recurrent/history bit
and next token. Reusing the literal record has zero net numeric change; normal
host inputs, IRQ admission, scalar access checks and every peripheral T-cycle
remain active. It does not infer an opcode or calculate CPU results.

The same frozen full-memory coalesced paired wait runs for 64 warmup and 512
measured combined records. All four runs agree in every numeric bit, next token,
position, CPU/input/phase trace, pending HALT delivery, complete host, scalar
reference, scheduler, controller and action deadline. Each measured run has
18,944 logical/reused forwards and zero physical forwards. Each peer physically
qualifies one cycle during warmup. Shared loading is 3.625327 s.

| Trial / replay | Setup s | Warmup s | Measured wall s | Process CPU s |
| --- | ---: | ---: | ---: | ---: |
| 0 per token | 7.133277 | 0.580409 | 0.623854 | 0.603790 |
| 0 whole record | 5.999552 | 0.386999 | 0.013041 | 0.012066 |
| 1 whole record | 5.884159 | 0.580673 | 0.012326 | 0.011974 |
| 1 per token | 5.929167 | 0.429063 | 0.663769 | 0.649121 |

Loading, setup, warmup and comparison are outside measured execution. Concurrent
project jobs remain active. This measures a stable held-input wait; busy boot
code has not acquired reusable closure. Do not compound separate experiment
ratios or infer game FPS. Private receipt SHA-256:
`cbbbea112564e0008e64bcbc4788d0350d79a7462bb72442ed8d724b17651566`.


A separate frozen actual battle wait reaches 860,288 cumulative checked records
with the single-machine CLI. Both 128-record runs use coalesced IO and the same
source/controller. Complete checked snapshots agree bitwise after excluding
only memoized record/forward counters, including pending IO, every trace, host,
reference CPU/access state and unchanged action deadline. Each checks all newly
completed CPU records/accesses independently. Whole-record execution qualifies
one physical cycle, then reuses 125 records / 4,625 forwards.

| Policy | Setup s | 128-record execution s | Snapshot s |
| --- | ---: | ---: | ---: |
| Coalesced physical | 44.480045 | 5.427815 | 32.677088 |
| Coalesced atomic | 42.866459 | 0.160961 | 35.103575 |

These short waits expose retained-trace setup/serialization cost; the execution
ratio does not describe end-to-end resume time or whole battle completion. CPU
trace SHA-256: `fd65c184ef5176d28abf9a0ba1c185f32d8e5eec65e3aac522566d568c997dca`;
phase trace: `38bbb856d45e73acdaf363e0868bed97366c63de9bbad30c85d08dcc0bd7d9ae`.


### Consumed-column output scratch clearing

Each GDN layer previously cleared the global value-head output scratch, even
when its downstream emitted projection consumed very few columns. It now clears
exactly that projection's coefficient-column support; a dense consumer retains
the full clear. Active heads still perform the same arithmetic, including every
recurrent update, and every consumed zero-query output still starts at +0.
No recurrent storage, coefficient, reduction order or CPU operation changes.

Four alternating runs of the frozen full-memory uninterrupted-boot program agree
in all numeric bits, next token, position, CPU/input/phase traces and host/reference
state after 16 warmup and 128 measured records / 5,038 physical forwards. There
is zero replay. Shared loading: 0.845696 s.

| Trial / clear | Setup s | Warmup s | Measured wall s | Process CPU s |
| --- | ---: | ---: | ---: | ---: |
| 0 full | 18.471165 | 0.679340 | 5.794847 | 5.706162 |
| 0 consumed columns | 16.910925 | 0.825783 | 4.973812 | 4.954784 |
| 1 consumed columns | 15.590056 | 0.661461 | 5.700765 | 5.625321 |
| 1 full | 15.375572 | 0.640251 | 6.013968 | 5.927960 |

These concurrent raw runs show a modest physical-kernel improvement. Setup,
warmup and complete comparisons are outside measured execution; no game FPS or
uninterrupted boot completion is claimed. Private receipt SHA-256:
`5646ae14294e338b6476d144bbb779b153721e2a6e981b324f61ccad8c7f31c7`.
CPU trace: `e747e11f0f356cf16be7ce35e336454cc4a69b0c7bce420640e273b6d5ae5c14`;
phase trace: `5c5eb853ef936d8007283d434c23819644160d80d4b178d54386e075284f90c8`.


### Packed event snapshot storage

Four alternating saves/loads of the same 860,160-record full-memory checked
battle snapshot match all decoded values, scalar/container types, event/source
strings, trace tokens and numeric bits. No CPU execution occurs in this storage
benchmark. Full comparison and GC are outside measured save/load; project proof
jobs overlap and the filesystem is warm. Initial v2 source loading is 26.704086 s.

| Trial / storage | Save wall s | Save CPU s | Load wall s | Load CPU s | Bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 packed events | 5.055143 | 4.932567 | 5.606989 | 4.692081 | 528,474,793 |
| 0 generic v2 | 13.217756 | 13.021115 | 20.730732 | 19.854287 | 529,561,885 |
| 1 generic v2 | 13.874770 | 13.737439 | 26.214113 | 25.091169 | 529,561,885 |
| 1 packed events | 5.598337 | 5.449046 | 8.403757 | 7.443360 | 528,474,793 |

Private receipt SHA-256:
`743a8b803097dc4eb4017413e55481c99a152f55057e0f8c27ecc5d03b3d980a`.
These measurements exclude construction of the snapshot object. A separate
actual 128-record CLI continuation from v3 takes 21.373565 s setup, 0.173273 s
execution and 20.115305 s checked snapshot construction/storage. Its CPU/phase
hashes and 125 atomic records / 4,625 reused forwards match the previous frozen
battle interval. Deep-copying retained runtime histories remains an additional
snapshot cost; this is not an end-to-end 5-second resume/save claim.


### Copying immutable trace rows

A preceding component profile finds 9.235282 s in input deepcopy and 3.377421 s
in commit deepcopy, versus 0.036019 s CPU-array copy and 0.126489 s host copy.
The candidate reuses only structurally immutable rows, copies the outer list,
and retains deep copy/shared memo for mutable data. Four alternating screens
of the same 860,160-record retained prefix match every copied value. Loading
and complete comparison stay outside each measured copy. The benchmark's two
functions match the adopted function ASTs after constant-name normalization.

| Trial / copy | Inputs wall s | Inputs CPU s | Commits wall s | Commits CPU s |
| --- | ---: | ---: | ---: | ---: |
| 0 deepcopy | 10.871738 | 10.417730 | 3.618210 | 3.495535 |
| 0 immutable rows | 1.352326 | 1.315328 | 1.193788 | 1.149170 |
| 1 immutable rows | 1.468128 | 1.414796 | 1.356834 | 1.200495 |
| 1 deepcopy | 11.964778 | 11.312234 | 3.440070 | 3.285053 |

Private receipt SHA-256:
`ba37958c399eee6a7eff1b4f507210f73f7005153b2ae2fb25bec5db22e97108`.
A separate actual 128-record CLI continuation from the same v3 prefix takes
15.090826 s setup / 0.250869 s execution / 9.464227 s checked snapshot, versus
the preceding 21.373565 / 0.173273 / 20.115305 s. Every saved tensor, including
compressed event/tree payloads, has identical name, dtype, shape and bytes;
parsed container metadata also agrees. CPU/phase hashes and reuse counts are
unchanged. These are concurrent functional-run timings, not a controlled
end-to-end speed ratio or a change to tensor execution.

## Progressed busy-boot profile and rejected MLP-product cache

A newer frozen uninterrupted-boot prefix (307,557 checked records) supplies a
16-record warmup and 128-record instrumented measurement, with 5,045 actual
forwards and no replay. Load is 1.201894 s; setup/restore 20.641861 s;
measurement wall/process CPU 7.730251/7.494341 s. Native forward time is
6.919785 s: matrix operators 2.161874 s, normalization 1.357426 s,
convolution 0.745812 s and gated-delta work 0.301757 s. These nested instrumented
costs overlap concurrent project proofs and are not throughput comparisons.

A generic candidate retains each feed-forward gate product only when both
source sparse projections report no changed rows. It preserves the original
SiLU/product arithmetic whenever either source changes, with no CPU knowledge.
Four alternating original/candidate runs match every numeric bit, next token,
position, host/reference state and CPU/phase/input history after warmup and
measurement. Each checks the same 128 records / 5,045 physical forwards.

| Trial | Implementation | Setup/restore / warmup (s) | Steady wall / process CPU (s) |
|---|---|---|---|
| 0 | original | 21.136545 / 0.811915 | 7.480380 / 7.211864 |
| 0 | product cache | 14.117772 / 0.846929 | 5.885867 / 5.737714 |
| 1 | product cache | 16.335919 / 0.811813 | 6.730274 / 6.436526 |
| 1 | original | 15.240531 / 0.847026 | 5.521887 / 5.463191 |

One process-CPU pair regresses. The local language proof finishes during this
screen; the commercial proofs remain active. These mixed conditions/results do
not justify another persistent cache, so the candidate is rejected without
changing the maintained native kernel. Original/candidate source hashes and
all raw observations remain in the private receipt. No speedup is claimed.

## Lossless integer-history snapshot compression

The same frozen 860,160-record full-memory battle snapshot contains 199,557,120
bytes of commit int64 rows and 84,670,736 bytes of phase-clock/token int64 rows.
V4 compresses those arrays only when smaller. Full decoded values, types,
recurrent bits and all histories agree across four alternating round trips.
No CPU executes inside this storage-only screen.

| Trial | Storage | Save wall / process CPU (s) | Load wall / process CPU (s) | Bytes |
|---|---|---|---|---:|
| 0 | compressed v4 | 6.793815 / 6.350698 | 6.724191 / 5.886533 | 257,411,475 |
| 0 | raw integers v3 | 6.906592 / 6.503435 | 8.464214 / 7.157523 | 528,474,793 |
| 1 | raw integers v3 | 6.175916 / 5.730696 | 7.586978 / 6.404065 | 528,474,793 |
| 1 | compressed v4 | 6.998934 / 6.397138 | 7.081700 / 6.217954 | 257,411,475 |

Source decoding costs 7.878396 s, outside the measurements. Full comparisons
and GC are also outside each save/load. Both measured loads improve; save
results are mixed. This is a 271,063,318-byte reduction of this exact snapshot,
not a CPU execution speedup. Filesystem cache is warm and project proofs overlap.

An actual emitted continuation from the v4 file independently checks the same
128-record interval: 860,288 cumulative records / 3,837,752 T / 55 frames,
125 atomic records and 4,625 reuses. Setup/execution/save are
14.729353 / 0.200153 / 9.990544 s. CPU/phase hashes remain the preceding
`fd65c184ef5176d28abf9a0ba1c185f32d8e5eec65e3aac522566d568c997dca` /
`38bbb856d45e73acdaf363e0868bed97366c63de9bbad30c85d08dcc0bd7d9ae`.
The entire decoded continuation equals the preceding v3 proof after accounting
only for the disclosed host-8→9 migration: version tag and stable LYC latch.
Every other host field/event, CPU/reference/controller state and numeric bit
agrees. This functional continuation is not an isolated end-to-end speed trial.


## Bounded trace hashing

CPU/phase reporting now encodes 4,096 rows at a time, preserving the existing
little-endian uint16 CPU and uint64-clock/uint16-token phase byte contracts.
All original histories remain retained; this bounds temporary encoding work,
not total runtime memory. The same frozen 860,288-record full-memory interval
contains 24,948,352 CPU tokens and 5,292,689 phase tokens. All six measurements
produce identical digests and counts. Source decoding costs 8.313221 s outside
the screen; comparisons and GC also stay outside measured encoding.

| Trial | Encoder | Wall / process CPU (s) |
|---|---|---|
| 0 | joined byte strings | 2.378608 / 2.272754 |
| 0 | bounded NumPy blocks | 1.570665 / 1.503355 |
| 0 | scalar incremental | 2.050255 / 1.888494 |
| 1 | scalar incremental | 1.910985 / 1.797880 |
| 1 | bounded NumPy blocks | 1.538656 / 1.362255 |
| 1 | joined byte strings | 2.011392 / 1.883327 |

Commercial proofs overlap this reporting-only screen. This is not a CPU/FPS
speedup. A separate actual 128-record emitted continuation uses the same frozen
input as the preceding compressed-history CLI: setup 14.812511 s, execution
0.199921 s, save 9.262000 s. Every saved tensor name, dtype, shape and byte and
all parsed container metadata agree with that preceding run. Both CPU/phase
hashes remain `fd65c184ef5176d28abf9a0ba1c185f32d8e5eec65e3aac522566d568c997dca`
and `38bbb856d45e73acdaf363e0868bed97366c63de9bbad30c85d08dcc0bd7d9ae`.
The checked linked prefix excludes an unfinished CPU record while retaining its
phase prefix, as before. Seven hash contract cases and fourteen checked
boot/linked action/disk cases pass in 61.16 s, including block boundaries,
unsigned limits, invalid widths/types and partial prefixes. No tensor arithmetic
or guest execution rule changes.


## Lossless live CPU/phase history chunks

`--packed-histories` opts either checked proof CLI into append-only signed-int64
row storage. Sealed 4,096-row blocks are losslessly compressed; one decoded
block and an unfinished tail remain available for indexing and slices. Every
CPU/phase row remains retained. Snapshot v5 preserves this representation,
validates every chunk before admission and continues to read v1–v4. Model,
reference, peripheral and input-event storage/semantics are unchanged.

The same 860,288-record full-memory snapshot is compared four times, including
every numeric bit, scalar type, input, reference, controller and host value.
Only the two disclosed list-to-packed history container types differ. Initial
source loading is 7.080419 s; initial conversion is 4.536930 s wall / 4.265326 s
process CPU, separate from save/load/hash measurements.

| Trial | CPU/phase storage | Save wall / CPU (s) | Load wall / CPU (s) | Hash wall / CPU (s) | File bytes |
|---|---|---|---|---|---:|
| 0 | chunks | 2.955900 / 2.770282 | 4.922984 / 4.084204 | 3.317402 / 3.184568 | 257,582,690 |
| 0 | lists | 5.904632 / 5.663640 | 6.635701 / 5.846956 | 1.183697 / 1.161690 | 257,413,755 |
| 1 | lists | 5.775193 / 5.616159 | 7.600928 / 6.511383 | 1.188129 / 1.125242 | 257,413,755 |
| 1 | chunks | 2.607713 / 2.461690 | 5.469233 / 4.534122 | 2.975476 / 2.895157 | 257,582,690 |

Comparisons and GC are outside measurements; project proofs overlap, with warm
filesystem caches. Saves/loads improve in both pairs. Hashing regresses because
it decodes Python rows before re-encoding; this remains a reporting cost to
address. Files grow by 168,935 bytes because chunks compress independently.
This is not total RSS, a CPU arithmetic speedup or a steady guest FPS claim.

An actual 128-record emitted continuation from the preceding frozen source
preserves every full decoded value/type/numeric byte and both exact CPU/phase
hashes, except those two declared history container substitutions. Setup /
execution / save are 19.562068 / 0.206427 / 4.330835 s; initial conversion is
included in setup. It checks 860,288 cumulative records / 3,837,752 T / 55 frames
and 125 atomic records / 4,625 reused forwards. Thirty-nine codec/history,
checked boot and pending linked disk cases pass in 10.07 + 36.66 s; two additional
packed-controller pending-button cases pass in 15.05 s. Signed bounds, malformed
streams, block boundaries, copy isolation and legacy v4 lists are covered.


### Hashing numeric chunks directly

Read-only numeric prefix blocks remove the Python-row decode/re-encode step
while preserving the same byte contracts and bounded chunk sizes. Four
alternating screens of the same 860,288-record / 5,292,689-phase prefix agree
on both hashes and the 24,948,352 CPU-token count.

| Trial | Hash input | Wall / process CPU (s) |
|---|---|---|
| 0 | decoded Python rows | 3.190286 / 3.063285 |
| 0 | numeric chunks | 0.169782 / 0.162374 |
| 1 | numeric chunks | 0.169730 / 0.160618 |
| 1 | decoded Python rows | 3.630922 / 3.432821 |

Source decoding and GC stay outside hashing; commercial proofs overlap. This
fixes the preceding reporting regression, not CPU arithmetic or FPS. Sealed
CPU/phase payloads occupy 3,147,745 / 10,065,010 bytes, compared with
199,586,816 / 84,683,024 raw int64 bytes for all rows. Tails and container/cache
objects are additional; these are encoded sizes, not total RSS.

Nineteen bounded prefix/read-only/hash/codec and actual pending-pair disk cases
pass in 13.11 s. A same-input actual 128-record full-memory continuation matches
all 4,943 saved tensor names/dtypes/shapes/bytes and parsed metadata of the
preceding chunked-row CLI. CPU/phase hashes and all counts remain unchanged.
Setup/execution/save: 19.099978 / 0.181299 / 3.479812 s, including conversion in
setup. These functional CLI timings are separate from the encoder screen.


## Contiguous projection-input span checks

Sparse projections with at least 32 consumed columns and eight columns per
contiguous span on average now try bulk bit comparisons against their cached
inputs. Matching every span reuses the existing output; any changed bit takes
the unchanged scalar scan and original ordered COO sums. Holes are never read.
The span metadata comes only from coefficient layout and is rebuilt on bind;
invalid caches cannot hit. No CPU opcode, address or architectural rule is used.

The progressed 307,557-record commercial boot prefix supplies the same 16 warmup
and 128 measured records / 5,045 physical forwards, with no replay. Common
coefficient/ROM loading is 0.800566 s outside setup/restore and inference. All four runs
match every numeric bit, next token, logical position, host/reference state and
CPU/phase/input history at warmup and measured boundaries.

| Trial | Comparison | Setup/restore / warmup s | Steady wall / process CPU s |
|---|---|---|---|
| 0 | scalar scan | 19.059729 / 1.021903 | 6.209773 / 6.050197 |
| 0 | spans | 13.263388 / 0.770037 | 5.434792 / 5.339871 |
| 1 | spans | 15.608351 / 0.679939 | 5.565585 / 5.464065 |
| 1 | scalar scan | 15.223121 / 0.901286 | 6.733091 / 6.425051 |

The same original boundary17/store5 full-memory programs also retain all eight
complete recurrent/convolution states, next tokens, positions, trace hashes,
independent instruction counts and cycles. One common coefficient object is
emitted by `core.compile_core(core.dmg_pages(), 0x100000, "mbc3", True)`.
Shared compilation/emission: 8.806604 / 24.577492 s. Original/span executor
construction is 2.613349 / 2.522048 s wall and 1.739199 / 1.671882 s process CPU.
Reset/ROM and seed costs are separate from steady inference:

| Trial | Comparison | Program | Reset/ROM wall s | Seed wall s | Steady wall / process CPU s |
|---|---|---|---|---|---|
| 0 | original | boundary17 | 0.695314 | 0.025731 | 0.670551 / 0.646560 |
| 0 | original | store5 | 0.696697 | 0.026072 | 0.186021 / 0.180149 |
| 0 | spans | boundary17 | 0.706926 | 0.027690 | 0.669697 / 0.633986 |
| 0 | spans | store5 | 1.042802 | 0.026728 | 0.169894 / 0.165189 |
| 1 | spans | boundary17 | 0.710169 | 0.027053 | 0.633485 / 0.614267 |
| 1 | spans | store5 | 0.697431 | 0.027660 | 0.176608 / 0.171339 |
| 1 | original | boundary17 | 0.692244 | 0.027134 | 0.767930 / 0.729773 |
| 1 | original | store5 | 0.805024 | 0.029970 | 0.214819 / 0.203498 |

Both steady process-CPU pairs improve for each program. Reset costs are mixed,
including the span store5 reset at 1.042802 s. Project qualification/commercial
runs overlap; these are bounded measured comparisons, not isolated FPS or
compounded speed ratios. The original CPU trace hashes remain
`d5f3abda149e90c6751e600637ebc112d9e731fe44d6541785aef62835d7f2ca` /
`7866510e1df0223b4f497550d1643ca4404993b3994a74c23fbea4a5ea494a89`.

A separate normalization-consumer union is rejected. It would remove 6,757 of
106,819 repeated output applications per forward, with unchanged RMS reductions.
All four complete busy-boot states/traces agree, but steady process CPU rises
5.394824→6.038675 s and 5.395790→5.408685 s. Its candidate code is never adopted.

Qualification: 21 native arithmetic/cache/journal cases pass in 22.09 s; the five
span edge cases pass again in 4.61 s after strengthening invalid-cache NaN
coverage. Three selected stock-HF/literal-token/every-replayed-token cases pass
in 344.86 s. Four complete DMA/window/object frame cases pass in 76.44 s,
preserving every previous CPU/access/frame hash and count in both bus profiles.
The earlier 34-case baseline run is excluded from candidate qualification.
Span tests include sparse holes, fragmented/tiny/empty layouts, signed zero,
distinct NaN payloads, invalidation and changed final spans; cached values and
dirty flags agree bit for bit with the original scalar scan.


### Rejected normalization-output reuse

A separate temporary candidate caches each normalization's complete input bits,
output vector and inverse. A hit requires full input `memcmp`; misses keep
the original reduction and rounding order. All four complete numeric, CPU,
phase, input, host and independent-reference comparisons pass on the same
307,557-record source, 16 warmup / 128 measured records and 5,045 physical
forwards. Common load is 0.937933 s, outside these measurements:

| Trial | Normalization cache | Setup/restore / warmup s | Steady wall / process CPU s |
|---|---|---|---|
| 0 | absent | 19.723444 / 0.674911 | 5.869143 / 5.622078 |
| 0 | present | 13.549473 / 0.875120 | 7.109919 / 7.012347 |
| 1 | present | 15.115561 / 1.281222 | 8.492079 / 8.190119 |
| 1 | absent | 14.198676 / 0.853053 | 6.402114 / 6.152732 |

Both process-CPU pairs regress. The extra complete-vector comparisons/copies
are not justified by these measurements; no cache code is adopted. Native
source identities are pinned before setup at the published span implementation.
Concurrent host-only serial qualification does not change the loaded screening
runtime. These remain bounded overlapping screens, not isolated FPS claims.

## Proven-unchanged MLP downstream reuse

The native kernel now reuses an already valid MLP downstream projection when
both exact upstream projections report zero changed rows. Their pointwise SiLU
product must then be unchanged. This avoids recomputing that product and
rescanning its consumed columns. Initial binding, numeric rewind and reset
invalidate all derived caches. Misses retain the original product, bf16
boundaries and ordered COO sum. No CPU/address/opcode rule participates.

The baseline is the published contiguous-span kernel. The same progressed
307,557-record boot source, 16 warmup records and 128 measured records execute
5,045 actual forwards without replay in every run. All numeric bits, next token,
position, complete CPU/access/input histories and host/reference state agree
at warmup and measured boundaries. Shared coefficient/ROM load: 1.177331 s.

| Trial | Downstream reuse | Setup/restore / warmup s | Steady wall / process CPU s |
|---|---|---|---|
| 0 | absent | 21.774915 / 0.829549 | 6.688312 / 6.351243 |
| 0 | present | 13.262752 / 0.762878 | 6.267651 / 5.924410 |
| 1 | present | 15.294535 / 0.754501 | 5.976802 / 5.704862 |
| 1 | absent | 15.044078 / 0.795222 | 7.805798 / 7.339454 |

The same original full-memory boundary17/store5 programs also preserve all
complete numeric states, next tokens, positions, token traces and independent
instruction/cycle counts across eight runs. Both use one common emitted
1 MiB/MBC3 coefficient object. Compilation/emission: 9.025007 / 23.908271 s.
Original/reuse executor construction: 2.823170 / 2.472772 s wall and
1.720344 / 1.665979 s process CPU. Reset/ROM and seed costs stay separate:

| Trial | Comparison | Program | Reset/ROM wall s | Seed wall s | Steady wall / process CPU s |
|---|---|---|---|---|---|
| 0 | original | boundary17 | 0.759751 | 0.028317 | 0.618302 / 0.589659 |
| 0 | original | store5 | 0.693364 | 0.026450 | 0.177237 / 0.172729 |
| 0 | reuse | boundary17 | 1.018048 | 0.025733 | 0.550155 / 0.535042 |
| 0 | reuse | store5 | 0.711982 | 0.026816 | 0.160224 / 0.155589 |
| 1 | reuse | boundary17 | 0.701287 | 0.027482 | 0.570011 / 0.557028 |
| 1 | reuse | store5 | 0.692325 | 0.025048 | 0.152685 / 0.148493 |
| 1 | original | boundary17 | 0.683072 | 0.026787 | 0.642527 / 0.623284 |
| 1 | original | store5 | 0.719370 | 0.026683 | 0.191666 / 0.183277 |

Both steady process-CPU pairs improve on both original programs and the busy
prefix. Reset costs remain mixed. Original trace hashes and counts are unchanged:
boundary17 is 17 records / 493 tokens / 204 T; store5 is 5 / 145 / 48 T.
These measurements overlap other project work; they are bounded comparisons,
not gameplay FPS or compounded historical speed ratios.

Qualification under the adopted candidate: 21 arithmetic/cache/journal cases
pass in 19.50 s; a separate forced downstream-recomputation/numeric-rewind
comparison passes in 4.42 s. Three stock-HF/literal-token/every-replayed-token
cases pass in 353.42 s. Six full-frame DMA/object cases retain all independent
CPU/access/pixel hashes and counts in 99.91 s, including both DMA profiles and
both bus profiles. Two start-of-M live-OAM fresh/restart cases also retain every
independent boundary and pending disk replay in 33.27 s. The earlier DMA
qualification on the baseline kernel is not counted as candidate evidence.


## Proven-zero residual producers

The native kernel tracks the number of nonzero cached output rows only for
attention/MLP residual producers. If every output is either zero sign, and the
residual input is already bf16-rounded, finite and free of negative zero, the
addition is bit-inert. Other inputs retain the original full/sparse pass.
NaNs/infinities count as nonzero. Changed rows update the count alongside their
original ordered sum; invalidation retains the count together with its cached
row values. Binding/reset reconstruct both. No CPU-specific rule or persistent
state is added.

A broader temporary variant tracking all projections is rejected: its two
512-record busy-prefix CPU pairs are 18.565084→20.579316 s and
18.630287→16.825128 s. All four numeric/trace comparisons pass, but performance
is mixed. The adopted candidate counts only the two residual producers.

The narrower candidate uses the same 307,557-record full-memory boot source,
16 warmup / 512 measured records and 20,175 physical forwards per run, without
replay. Every numeric bit, next token, position, complete CPU/access/input
history and host/reference state agrees at warmup and measurement boundaries.
Every instruction/access is independently checked. Shared load: 0.911001 s.

| Trial | Producer zero check | Setup/restore / warmup s | Steady wall / process CPU s |
|---|---|---|---|
| 0 | absent | 19.301555 / 0.621714 | 21.366046 / 20.575077 |
| 0 | present | 13.952250 / 0.651030 | 19.718083 / 18.643534 |
| 1 | present | 16.208551 / 0.607212 | 18.332640 / 17.681032 |
| 1 | absent | 14.122454 / 0.631856 | 21.655692 / 21.068474 |

The same original full-memory boundary17/store5 programs preserve every numeric
bit, next token, position, complete token trace and independent counts/cycles
across eight alternating runs. Compilation/emission: 6.749007 / 23.321541 s.
Original/reuse construction is 2.431992 / 2.363573 s wall and 1.620197 / 1.603413 s process CPU.
Reset/ROM and seed costs remain separate from steady inference:

| Trial | Comparison | Program | Reset/ROM wall s | Seed wall s | Steady wall / process CPU s |
|---|---|---|---|---|---|
| 0 | original | boundary17 | 0.726114 | 0.025119 | 0.530153 / 0.511646 |
| 0 | original | store5 | 0.668692 | 0.024275 | 0.144607 / 0.138437 |
| 0 | reused | boundary17 | 0.959854 | 0.024913 | 0.439800 / 0.426367 |
| 0 | reused | store5 | 0.685233 | 0.024546 | 0.128305 / 0.122892 |
| 1 | reused | boundary17 | 0.698160 | 0.025291 | 0.452485 / 0.439148 |
| 1 | reused | store5 | 0.698761 | 0.024895 | 0.129875 / 0.125591 |
| 1 | original | boundary17 | 0.699564 | 0.025109 | 0.541105 / 0.518975 |
| 1 | original | store5 | 0.685248 | 0.025550 | 0.154012 / 0.147931 |

Both steady CPU pairs improve on the busy prefix and each original program;
reset costs remain mixed. Trace hashes and instruction/token/T counts are
unchanged. Concurrent project jobs overlap all measurements. These are bounded
raw comparisons, not gameplay FPS or compounded historical speedups.

Qualification: 23 native arithmetic/cache/journal/span cases pass in 20.64 s,
including zero→nonzero→zero, both zero signs, NaN payloads, infinities,
unrounded inputs and invalidation against the original dense residual operation.
Three stock-HF/literal/every-replayed-token checks pass in 340.88 s. Six complete
independent DMA/object frames pass in 92.48 s, retaining all CPU/access/pixel
hashes and counts across both bus profiles and both DMA profiles. Post-screen
source edits are Python formatting and C explanatory comments only.

A further temporary per-forward normalization-column cache is rejected. Identical
normalization weights share a binding; unchanged residual inputs allow reuse
of already computed columns without a full-input copy. All four 512-record
full-state/trace comparisons pass, but CPU pairs are mixed:
18.865841→18.526421 s and 19.616451→19.930702 s. No part of that candidate is
adopted. The qualified zero-residual runtime remains the execution route.


### Further rejected numeric screens

The qualified zero-residual runtime's separate instrumented profile checks
16 warmup / 128 measured records, 5,045 actual forwards and every CPU/access
boundary from the same frozen busy source. Load/setup/warmup are
0.780301 / 18.728263 / 0.912753 s; the measured validation interval is
4.478748 s wall / 4.458701 s process CPU. Native forward time is 3.988341 s,
including 0.999194 s normalization, 0.625865 s convolution and 0.224799 s
Gated DeltaNet. Profiling overhead and complete-history hashing are included;
these are stage attributions, not a paired speed comparison.

Two more temporary variants preserve all four complete numeric/token/host/
reference/trace comparisons each on 512 records / 20,175 actual forwards:

- Evaluate the update sigmoid only when a head has nonzero key support:
  CPU 14.494198→14.759723 s and 17.180151→15.132600 s. Mixed; rejected.
- Cache normalized values only for consumed columns, comparing each raw input
  bit and the exact inverse, with full-vector outputs available directly to
  sparse projections: CPU 17.334910→17.688253 s and
  15.278737→18.033489 s. Both pairs regress; rejected.

Neither variant enters production. Their full private measurements retain load,
setup/restore and warmup separately from inference. Concurrent project jobs
remain active, and no gameplay-FPS claim follows from these screens.


## Exact RMS reduction subtrees

Each physical forward now caches the original RMS sum tree. A changed residual
bit refreshes that squared coordinate and invalidates its leaf and ancestors.
Leaves retain the original NumPy-compatible reduction; parents add the same
left/right values in the same order. Unchanged subtrees retain their exact
float bits. This uses neither add/subtract deltas nor a constant-norm assumption.
All inputs still participate. Inverse, normalization outputs and bf16 boundaries
are unchanged. The cache is allocated/freed inside each forward, outside model
state; at hidden size 7,168 its numeric/layout buffers use 129,024 bytes.
Original helpers remain test counterfactuals. Profiling's norm-reduction count
now counts inverse requests, not a claim that every request scans all inputs.

The same full-memory busy source at 307,557 checked records executes 16 warmup /
512 measured records and 20,175 physical forwards per run, without replay.
Every instruction/access is independently checked. All complete numeric bits,
next tokens, positions, CPU/access/input histories and host/reference states
agree at warmup and measured boundaries. Common load: 0.947479 s.

| Trial | Subtree reuse | Setup/restore / warmup s | Steady wall / process CPU s |
|---|---|---|---|
| 0 | absent | 19.562509 / 0.487263 | 16.216547 / 16.010204 |
| 0 | present | 11.970363 / 0.445217 | 13.808190 / 13.760665 |
| 1 | present | 16.632752 / 0.618500 | 17.797129 / 17.232678 |
| 1 | absent | 14.627162 / 0.653602 | 20.596058 / 19.571356 |

The original full-memory boundary17/store5 programs also preserve every numeric
bit, next token, position, trace hash and independent instruction/cycle count
across eight alternating runs. Shared compilation/emission: 8.296878 / 24.323968 s.
Original/reuse construction: 2.756440 / 2.275772 s wall and 1.623731 / 1.493584 s process CPU.

| Trial | Comparison | Program | Reset/ROM wall s | Seed wall s | Steady wall / process CPU s |
|---|---|---|---|---|---|
| 0 | original | boundary17 | 0.609999 | 0.021045 | 0.381840 / 0.377040 |
| 0 | original | store5 | 0.588880 | 0.021949 | 0.104877 / 0.104118 |
| 0 | reused | boundary17 | 0.875019 | 0.021699 | 0.351248 / 0.348535 |
| 0 | reused | store5 | 0.586551 | 0.021451 | 0.097966 / 0.097316 |
| 1 | reused | boundary17 | 0.595379 | 0.021488 | 0.350243 / 0.347621 |
| 1 | reused | store5 | 0.586736 | 0.021790 | 0.098857 / 0.098178 |
| 1 | original | boundary17 | 0.583903 | 0.021156 | 0.373763 / 0.371285 |
| 1 | original | store5 | 0.568769 | 0.020605 | 0.102716 / 0.102052 |

Both steady CPU pairs improve on the busy prefix and each original program;
reset costs remain mixed. Concurrent project jobs overlap these measurements.
There is no gameplay-FPS or compounded historical speedup claim.

Qualification: 24 native/arithmetic/span/journal cases pass in 23.42 s, including
726 exact transitions at widths 1–7,168 against full original recomputation.
They cover empty/sparse residuals, leaf boundaries, invalidation, fresh-forward
resets, unrounded inputs, both zero signs, NaN payloads and infinities. Three
stock-HF/literal/every-replayed-token cases pass in 340.39 s. Six independent
DMA/object full frames pass in 94.13 s, with every CPU/access/pixel hash and count
unchanged. Two independent reload-window cases retain exact results in 14.45 s
(one pass / the existing tightly guarded TIMA-IF oracle discrepancy).
The maintained source differs from the screened C only by an explanatory comment.


### Busy-prefix cycle-replay screen

The existing physically proved forward tape was also measured on the same
307,557-record source with the qualified RMS kernel, 16 warmup records and
512 measured records per run. Both arms use identical coefficients and native
arithmetic; the tape adds no closures or reused forwards in this segment.
All complete numeric/token/position/host/reference/history comparisons pass,
and every CPU/access record remains checked.

| Order / tape | Setup / warmup s | Steady wall / CPU s |
|---|---|---|
| 0 / False | 22.928597 / 0.660825 | 16.775125 / 16.372755 |
| 0 / True | 12.315378 / 0.637464 | 20.383007 / 19.358924 |
| 1 / True | 18.689846 / 0.638210 | 18.623992 / 18.029964 |
| 1 / False | 15.695155 / 0.449960 | 17.470489 / 16.818739 |

Every run executes 20,175 physical forwards and ends at T=1,992,396.
Closure attempts, closed periods and reused forwards are zero in all four.
Both steady CPU pairs regress, so this is rejected for the busy boot prefix.
This does not negate the separately qualified HALT/idle use case.


### Complete normalized-vector reuse within a forward

Identical immutable normalization coefficients now share a binding-local
pointer only when all their bits agree. Within a physical forward, an unchanged
proved residual can reuse the existing normalized vector when the preceding
normalization filled the entire output and its coefficient pointer agrees.
Partial output support, changed coefficients or changed residual bits retain
normal computation. The cache expires with the forward's arena; no recurrent
state, checkpoint or guest CPU rule is added. This avoids the per-column checks
of the earlier rejected normalization-reuse screen.

Four alternating runs start at the same frozen 307,557-record full-memory boot
source. Every full numeric bit, next token, position, host/reference state and
complete CPU/phase/input history agrees after warmup and measurement. Every
instruction and bus access is checked; there is no replay. Each run measures
512 records / 20,175 physical forwards after 16 warmup records, ending at
T=1,992,396. Conditions include concurrent project jobs.

| Order / reuse | Setup / warmup s | Steady wall / CPU s |
|---|---|---|
| 0 / False | 19.565264 / 0.499065 | 15.154626 / 14.970733 |
| 0 / True | 12.889521 / 0.452297 | 14.594143 / 14.452266 |
| 1 / True | 15.191366 / 0.466345 | 14.566794 / 14.383580 |
| 1 / False | 13.294450 / 0.459235 | 15.094322 / 14.880875 |

The same original full-memory boundary/store programs also retain every numeric
bit, next token, position, trace and independent count/cycle in all eight runs.
Compile/emission: 7.718583 / 21.963334 s.

| Backend | Executor construction wall / CPU s |
|---|---|
| original | 2.475996 / 1.690974 |
| reused | 2.431794 / 1.637714 |

| Order / backend / program | Reset/ROM / seed s | Steady wall / CPU s |
|---|---|---|
| 0 / original / boundary17 | 0.704132 / 0.025519 | 0.425809 / 0.412935 |
| 0 / original / store5 | 0.686222 / 0.024932 | 0.122688 / 0.119349 |
| 0 / reused / boundary17 | 1.034116 / 0.025057 | 0.417772 / 0.404577 |
| 0 / reused / store5 | 0.699234 / 0.024642 | 0.117853 / 0.114711 |
| 1 / reused / boundary17 | 0.691723 / 0.024631 | 0.423752 / 0.410601 |
| 1 / reused / store5 | 0.692386 / 0.025168 | 0.121390 / 0.117512 |
| 1 / original / boundary17 | 0.713700 / 0.027687 | 0.503542 / 0.480756 |
| 1 / original / store5 | 0.807726 / 0.031043 | 0.156627 / 0.150376 |

Both steady CPU pairs improve in the busy prefix and each original program.
Reset/ROM costs remain mixed. The measurements are bounded raw observations,
not an FPS estimate or a compounded ratio with earlier kernel improvements.


Qualification for complete-vector reuse: 18 native/cache/journal/span cases
pass in 16.90 s, six direct tensor-arithmetic cases in 5.49 s and one additional
132-transition support/weight/reset/profiler case in 1.16 s. The original
726-transition RMS case remains included. Three stock-HF/literal/every-replayed-
token cases pass in 409.55 s. Six independent DMA/object frames pass in
105.78 s with unchanged full hashes/counts; two additional literal DMA/C-renderer
frames pass in 143.63 s. No dense full-capacity HF performance is implied.

A subsequent temporary Z-projection prefix screen is rejected. Static shared
prefixes compress 1,092,832 coefficient additions to 37,643 nodes across 168
eligible Z projections, but that count is not an inference speed measurement.
The baseline already recomputes only affected COO rows; prefix misses recompute
all prefix nodes. Four alternating 512-record/20,175-forward runs keep complete
numeric/token/position/host/reference/history states exact, yet steady CPU
regresses 21.299127→21.597218 s and 21.118580→21.623898 s. Setup and warmup are
separate in the private receipt. No prefix-candidate code is adopted.

### Rejected eager normalization refresh and scratch sizing

A temporary RMS scratch-capacity change sizes reduction-node arrays by the
actual tree instead of twice the hidden width. Four alternating runs of the
same frozen 307,557-record full-memory source execute 16 warmup records and
512 measured records / 20,175 physical forwards each. Complete numeric,
token, position, CPU/phase/input history and host/reference states agree.
Steady CPU pairs are 17.328909→16.357712 s and 17.622862→17.696167 s; wall
pairs are 18.013752→16.748157 s and 18.281103→18.966310 s. Construction is
1.746725–2.070872 s and restore 9.353441–15.898362 s, outside measurement.
Mixed CPU results reject this change.

A second temporary candidate updates cached normalized coordinates during
residual writes, then reuses them only if recomputing the original reduction
produces the same inverse bits and coefficient pointer. Fresh reduction resets
invalidate the cache even when their inverse is unchanged. The final guarded
implementation preserves all compared states but regresses both busy-prefix
pairs. These final results supersede an earlier promising scratch screen.

| Order / backend | Construction / restore / warmup s | Steady wall / CPU s |
|---|---|---|
| 0 / original | 2.308176 / 16.130231 / 0.633772 | 20.106898 / 19.746649 |
| 0 / candidate | 2.105777 / 10.399023 / 0.634401 | 20.913462 / 19.936104 |
| 1 / candidate | 2.171205 / 16.368653 / 0.636510 | 21.973100 / 20.848439 |
| 1 / original | 2.129665 / 15.520651 / 0.730665 | 19.282529 / 18.665341 |

The unchanged original boundary17/store5 programs also match every numeric bit,
token, position, complete trace and independent reference in all eight runs.
Compile/emission takes 9.107909 / 30.317509 s. Executor construction is
1.978883 / 1.843882 s before/after; reset/ROM and seed costs are separate.

| Order / backend / program | Reset/ROM / seed s | Steady wall / CPU s |
|---|---|---|
| 0 / original / boundary17 | 0.857798 / 0.031490 | 0.559073 / 0.506720 |
| 0 / original / store5 | 0.853983 / 0.031678 | 0.146156 / 0.139453 |
| 0 / candidate / boundary17 | 1.179320 / 0.029337 | 0.483169 / 0.462652 |
| 0 / candidate / store5 | 0.835056 / 0.028684 | 0.136252 / 0.130994 |
| 1 / candidate / boundary17 | 0.819518 / 0.029581 | 0.476557 / 0.457816 |
| 1 / candidate / store5 | 0.780126 / 0.027271 | 0.137493 / 0.133346 |
| 1 / original / boundary17 | 0.818774 / 0.029861 | 0.498053 / 0.477658 |
| 1 / original / store5 | 0.806196 / 0.029457 | 0.140775 / 0.132789 |

One predeclared 16-pair store5 follow-up resolves the mixed short screen:
median steady CPU increases 0.1308425→0.134247 s and median wall increases
0.137088916→0.140943104 s. All 32 runs retain exact states and traces.
No further repeated measurement is used to select a favorable subset.

Candidate qualification passes 16 native/cache/journal cases in 18.19 s,
12 arithmetic/residual/span cases in 9.24 s, three equal-inverse/reset cases
in 2.98 s, six independent full-frame cases in 104.83 s and three stock-HF,
literal-token and every-replayed-token cases in 389.10 s. Numerical correctness
does not establish a speed benefit: both candidates are removed. The maintained
kernel remains the qualified complete-vector implementation above. The new
equal-inverse/reset regression is retained against that kernel.

### Rejected normalized query/key vectors

Two further temporary screens reuse exact normalized query/key vectors behind
the existing convolution-support invalidation. Neither changes guest CPU
rules, recurrent state or serialization. Each uses the same frozen full-memory
source, 16 warmup records and 512 measured records / 20,175 physical forwards.
All numeric bits, tokens, positions, complete histories and host/reference
states agree in all eight runs. Concurrent project jobs remain active.

| Candidate / order / backend | Construction / restore / warmup s | Steady wall / CPU s |
|---|---|---|
| vectors / 0 / original | 3.114810 / 20.705953 / 0.615227 | 22.472993 / 20.739659 |
| vectors / 0 / candidate | 3.468264 / 16.232357 / 0.872653 | 26.134435 / 24.453063 |
| vectors / 1 / candidate | 2.067756 / 17.898162 / 0.736216 | 22.522942 / 21.669564 |
| vectors / 1 / original | 1.940680 / 16.415068 / 0.682385 | 21.865086 / 20.923521 |
| initialized-valid-only / 0 / original | 3.483700 / 22.046812 / 0.692979 | 21.799056 / 20.238176 |
| initialized-valid-only / 0 / candidate | 3.099810 / 14.226709 / 0.738585 | 22.816825 / 21.854092 |
| initialized-valid-only / 1 / candidate | 2.071299 / 18.288300 / 0.681400 | 21.516412 / 20.707224 |
| initialized-valid-only / 1 / original | 1.944071 / 16.773129 / 0.620703 | 19.881279 / 19.229017 |

Assembly inspection identifies an unconditional 1,048-byte fallback-buffer
clear per active head in the first candidate. The second initializes only its
valid flag, removing that clear without changing arithmetic. Both corrected
CPU pairs still regress. Both implementations are rejected at this early
screen; no long qualification campaign or production adoption follows.

### Rejected output-sensitive support invalidation

A temporary generic kernel retains the query/key support cache when a pending
convolution produces bit-identical output, instead of invalidating before
checking stable windows. No arithmetic or CPU semantics change. The same frozen
full-memory source runs 16 physical warmup records / 627 forwards and 512
measured records / 20,175 forwards in baseline/candidate/candidate/baseline order.
Every numeric bit, token, position, CPU/phase/input history and host/scalar state
matches. Coefficient loading takes 1.252079 s, outside all steady measurements.

| Backend / order | Construction / restore / warmup s | Steady wall / CPU s |
|---|---|---|
| original / 0 | 2.308503 / 20.481047 / 0.724186 | 23.788426 / 21.196797 |
| candidate / 0 | 2.249622 / 12.831651 / 0.657110 | 29.429635 / 20.379814 |
| candidate / 1 | 2.248451 / 17.699805 / 0.692235 | 21.928918 / 20.287463 |
| original / 1 | 2.254198 / 16.384924 / 0.667499 | 21.300457 / 19.839158 |

One CPU pair improves and the other regresses. Existing project jobs remain
active; wall times include scheduling contention. The candidate is rejected,
its temporary library is removed and production keeps the qualified kernel.
There is no new speed claim or further favorable-subset measurement.

### Generic fixed-point GDN output reuse

The next candidate retains a derived proof only when a complete recurrent
transition leaves every state bit unchanged. Decaying or dense updates decline
the proof; the single-row fast path compares all 128 float bits. Reuse also
requires unchanged query/key/value, gate, decay and beta projections, settled
convolution histories and an already valid output projection. Numeric restore,
replay and rebinding invalidate it with the existing derived caches. No CPU
operation, address, opcode or register is inspected.

The same frozen full-memory source runs 16 physical warmup records / 627
forwards and 512 measured records / 20,175 forwards in ABBA order. Every numeric
bit, token, position, complete CPU/phase/input history and host/scalar state
matches. Loading coefficients takes 1.288426 s, outside steady execution.

| Backend / order | Construction / restore / warmup s | Steady wall / CPU s |
|---|---|---|
| original / 0 | 2.345060 / 19.481198 / 1.270876 | 22.486525 / 21.056188 |
| candidate / 0 | 2.439998 / 12.288682 / 1.364575 | 21.446725 / 19.677913 |
| candidate / 1 | 2.022079 / 18.021106 / 1.250270 | 22.322809 / 20.337907 |
| original / 1 | 2.599185 / 19.595816 / 1.363233 | 25.242760 / 22.200041 |

Both steady CPU pairs improve, by 6.55% and 8.39%. This earns broader
qualification. The two original full-memory programs retain all numeric bits,
tokens, positions and independent CPU traces in eight further runs. Compile /
emission takes 10.957644 / 32.374652 s. Executor construction takes 2.113980 /
1.770501 s before/after, outside the following reset, seed and steady timings.

| Order / backend / program | Reset/ROM / seed s | Steady wall / CPU s |
|---|---|---|
| 0 / original / boundary17 | 0.804147 / 0.029032 | 0.662057 / 0.504556 |
| 0 / original / store5 | 0.779330 / 0.029401 | 0.146806 / 0.138919 |
| 0 / candidate / boundary17 | 1.150998 / 0.030816 | 0.798987 / 0.458844 |
| 0 / candidate / store5 | 0.824383 / 0.029721 | 0.134967 / 0.129673 |
| 1 / candidate / boundary17 | 0.772928 / 0.031613 | 0.705833 / 0.453779 |
| 1 / candidate / store5 | 0.755114 / 0.041570 | 0.142167 / 0.127506 |
| 1 / original / boundary17 | 0.822559 / 0.030149 | 0.597081 / 0.506023 |
| 1 / original / store5 | 0.818307 / 0.032938 | 0.149692 / 0.134458 |

CPU time improves in both pairs for both programs. Concurrent project jobs
remain active; boundary17 wall time increases, so these measurements establish
less CPU work rather than a guaranteed elapsed-time gain. The forced-GDN-output
recomputation, numeric rewind and external-mutation regression passes in 4.90 s.
Forty native/cache/journal/tape checks pass in 174.01 s. Three stock-HF,
literal-token and every-replayed-token checks pass in 410.62 s. Eight independent
DMA/object/full-frame and DMG-clock disk-continuation checks pass in 132.40 s.
The candidate is retained. Existing long-running processes keep their loaded
kernel; later safe resumes use the qualified change.

### Post-merged profile and unadopted argmax screens

The unchanged qualified kernel has SHA-256
`7f3e0b3c576172cd676880fd41c8be2c002bb81c82d9723e2d39afb2259a89eb`.
An instrumented frozen full-memory boot prefix executes 128 instructions /
5,042 physical forwards in 3.532903 s wall / 3.513284 s process CPU, after
19.110794 s setup. Forward instrumentation records 3.503768 s, with normalization
0.476860 s, convolution 0.631705 s, GDN 0.168887 s and all matrix calls
1.176157 s (head 0.250110 s). Categories can overlap and instrumentation adds
overhead. Independent checking of all retirements and bus clocks follows timing.
Three existing commercial jobs remain active; this is an operator profile, not
an isolated benchmark or gameplay FPS measurement.

Two temporary argmax variants preserve finite/unique-winner checks and every
compared trace, position and numeric state. Four alternating runs of each
original full-memory program do not establish a useful improvement:

| Variant | boundary17 mean process CPU before / after (s) | store5 mean process CPU before / after (s) |
|---|---|---|
| extracted helper | 0.24611825 / 0.24786550 | 0.07115800 / 0.06902325 |
| inline running maximum and tie flag | 0.28376800 / 0.28396675 | 0.08004950 / 0.07978225 |

The inline comparison separates compiler/emission (7.009062 / 17.150236 s),
native compile (0.244347 / 0.239166 s), executor construction, reset/ROM, seeding
and steady execution. Each boundary/store run retains 493 / 145 CPU tokens and
17 / 5 independent retirements. Checking occurs after timing. Its generic
finite/tie regression covers all 65,536 bf16 bit patterns, random float vectors
and late winners; 26 native/arithmetic/journal cases pass in 9.55 s. Mixed helper
timings and essentially flat inline timings leave both variants unadopted.
Temporary source/test changes are removed; private measurements remain retained.

### Conservative coefficient bounds for exact greedy output

A separate candidate avoids evaluating every output logit when numeric
coefficient bounds prove that a row cannot win. The head's immutable coefficients
form a binary interval tree over 32-row leaf blocks, with minimum/maximum values
per consumed input column. This is generic matrix arithmetic: no guest opcode,
address, instruction class or CPU result enters its construction or search.
Reached leaves retain the original ordered double COO accumulation, float32
cast and bf16 rounding. Only the greedy output is produced on this path; a full
head vector is not materialized and the ordinary projection cache is invalidated.

Admission requires 1–32 consumed columns, finite coefficients, unique COO
coordinates and 1,024–262,144 output rows. Other heads retain the original path.
For each interval, the maximum endpoint products bound each rounded leaf term.
The sum is enlarged by
`DBL_EPSILON * (8 * columns + 8) * (1 + sum(abs(endpoint products)))`, followed
by an outward double step and the unchanged float32/bf16 rounding. This guard
dominates the double summation error of both the interval and any admitted
leaf's at-most-32-term addition order. A node is pruned only when this rounded
upper bound is strictly below the current winner; equal bounds remain eligible
so ties still reject. Nonfinite inputs or root endpoint magnitude above
`FLT_MAX / 4` decline the optimization, leaving the original finite-output
validation intact. Near-zero cancellation gets the additive guard rather than
relying only on relative error. Derived intervals rebuild on binding/restore;
no snapshot schema, coefficient or recurrent bit changes.
The maintained build keeps round-to-nearest arithmetic without fast-math or
floating-point contraction; no reassociated leaf sum is introduced.

Four alternating pairs execute the same original full-memory programs on
Darwin arm64 with 18 observed logical CPUs, using native CPU tensor arithmetic
and unchanged bf16 boundaries/fp32 recurrent state. Every
trace, next token, position and numeric state bit matches the original kernel,
and independent scalar checking follows steady timing. Compilation/emission
take 7.538043 / 17.583471 s. Native library compilation takes 0.718311 / 1.373315 s
before/after. Executor construction takes 1.441176 / 1.369736 s wall and
1.417066 / 1.336582 s process CPU. Both arms use the common new Python binding;
the original C kernel ignores its derived bound plan.

| Pair / backend / program | Reset/ROM / seed s | Steady wall / process CPU s |
|---|---|---|
| 0 / original / boundary17 | 0.620395 / 0.021818 | 0.336511 / 0.332606 |
| 0 / bounded / boundary17 | 0.868585 / 0.022428 | 0.283323 / 0.281595 |
| 1 / bounded / boundary17 | 0.601921 / 0.021745 | 0.297244 / 0.296109 |
| 1 / original / boundary17 | 0.589149 / 0.021966 | 0.315864 / 0.314819 |
| 2 / original / boundary17 | 0.571825 / 0.021242 | 0.328935 / 0.327004 |
| 2 / bounded / boundary17 | 0.594850 / 0.021616 | 0.270777 / 0.269883 |
| 3 / bounded / boundary17 | 0.497421 / 0.019073 | 0.250364 / 0.249816 |
| 3 / original / boundary17 | 0.512774 / 0.019441 | 0.278157 / 0.277618 |
| 0 / original / store5 | 0.609563 / 0.022114 | 0.087826 / 0.087656 |
| 0 / bounded / store5 | 0.582405 / 0.022090 | 0.086338 / 0.085649 |
| 1 / bounded / store5 | 0.595154 / 0.021667 | 0.077526 / 0.077251 |
| 1 / original / store5 | 0.564870 / 0.021823 | 0.090916 / 0.090484 |
| 2 / original / store5 | 0.593659 / 0.022153 | 0.089621 / 0.089383 |
| 2 / bounded / store5 | 0.821643 / 0.019943 | 0.069760 / 0.069599 |
| 3 / bounded / store5 | 0.506940 / 0.019300 | 0.071115 / 0.070882 |
| 3 / original / store5 | 0.531033 / 0.022872 | 0.115376 / 0.108040 |

Mean steady CPU times decrease 0.313012→0.274351 s (boundary17) and
0.093891→0.075845 s (store5). All four pairs improve for both programs. Each
retains 17 / 5 retirements, 493 / 145 tokens and its original trace hash.

A frozen checked full-memory boot source also runs in ABBA order. Every run
physically warms 16 records / 627 forwards and measures 512 records / 20,175
forwards, ending at T=1,992,396. All 528 new retirements and bus clocks are
independently replayed after timing. Complete final numeric bits, position,
host state and input/CPU/phase histories agree. Coefficient loading is
0.882657 s outside the following costs.

| Order / backend | Construction / restore / warmup s | Steady wall / process CPU s |
|---|---|---|
| 0 / original | 1.769223 / 16.152309 / 0.476494 | 13.818485 / 13.702757 |
| 1 / bounded | 1.581496 / 9.671437 / 0.409540 | 12.668237 / 12.553119 |
| 2 / bounded | 1.694916 / 14.645381 / 0.455322 | 13.396568 / 13.284031 |
| 3 / original | 1.673475 / 14.176824 / 0.503688 | 15.350275 / 15.143498 |

The two busy-prefix CPU pairs improve 8.39% and 12.28%. Three existing local
commercial jobs remain active throughout both comparisons. These are matched
workload measurements with concurrent jobs, not isolated game latency or FPS.
The candidate is retained with kernel SHA-256
`a6766adaca51189dd73ac61156900e3f45795484d87eb18e7b67d6e6d9ac9a1d`.
Twenty-six native/arithmetic/journal cases pass in 19.23 s. The new
cancellation-order case and stock-HF/literal-token/every-replayed-state checks,
independent complete frames, active-LCD DMA/disk continuation, LCD power-reset
and merged-bank continuation checks pass together (15 cases, 1,005.95 s).
Two targeted full-forward fallback/admission cases also pass in 1.60 s. The
numeric regressions cover all 65,536 bf16 input patterns, nonfinite/extreme
fallback, arbitrary COO order, cancellation, late winners and exact ties.
Ruff and whitespace checks pass. Existing processes keep their loaded kernel;
new processes and later safe resumes use the qualified change.

## Opt-in generated vector feedback

The [experimental circuit](VECTOR_FEEDBACK.md) replaces 27 serialized field
forwards with one emitted embedding commit. Both matched variants below have
complete DMG memory, 1 MiB recurrent ROM, MBC3 and emitted fetch/read/write
phases. The same original boundary17/store5 programs run in alternating ABBA
order, with four pairs per program. No token tape, idle or period reuse is
attached. Independent CPU/access replay occurs after timing.

| Program | Retirements | Physical forwards, token → vector | Mean steady wall s, token → vector | Mean steady process CPU s, token → vector |
|---|---:|---:|---:|---:|
| boundary17 | 17 | 718 → 259 | 0.515987 → 0.255407 | 0.494857 → 0.250825 |
| store5 | 5 | 205 → 70 | 0.129254 → 0.065074 | 0.126044 → 0.063455 |

| Pair | boundary17 CPU s, token → vector | store5 CPU s, token → vector |
|---|---:|---:|
| 0 | 0.468991 → 0.244157 | 0.123713 → 0.063473 |
| 1 | 0.509607 → 0.246601 | 0.128755 → 0.064713 |
| 2 | 0.499400 → 0.252143 | 0.122679 → 0.062175 |
| 3 | 0.501429 → 0.260400 | 0.129027 → 0.063460 |

Every CPU pair improves: 47.94–51.61% for boundary17 and 48.69–50.82% for store5.
Canonical CPU/phase/input histories and final host state agree across variants.
Every repeated run within a variant also has identical final recurrence/history
bits, next token and position. Different circuits have different recurrent
layouts, so cross-variant internal-bit equality is not claimed.

Setup is excluded from those steady intervals. Native compile/load takes
1.108445 s wall / 0.009073 s parent-process CPU; child compiler CPU is outside
that parent measure. Token versus vector compilation takes 7.601010 / 8.260966 s
wall (7.509473 / 8.016851 s process CPU); coefficient emission takes
21.556827 / 23.592155 s wall (21.605750 / 22.418622 s process CPU).

Each machine setup includes executor construction, recurrent ROM initialization
and seed forwards. For boundary17, token wall/CPU setup spans
1.783261–2.153870 / 1.668258–2.093451 s; vector spans
1.699213–1.894037 / 1.667678–1.715987 s. For store5 the spans are
1.671267–1.775398 / 1.646972–1.683094 s and
1.692998–1.826839 / 1.628223–1.710195 s. These are combined setup costs, not
separately instrumented ROM and seed latencies.

The emitted coordinate payload estimates are 445,993,404 versus 446,007,540 bytes
(5,810,237 versus 5,811,415 nonzero parameters). Implicit zeros are not allocated
as dense projections. The native kernel SHA-256 is
`59ef81eca1ab9b1a647f416c86fc5dda11500b2ef720fbbf76e3a892433ad9a4`.
This adds generic input-vector/residual-buffer support; ordinary forwards retain
the same numeric path. Darwin arm64 reports 18 logical CPUs. Three existing
commercial jobs and scoped qualification tests are active during measurement.
These short checked workload results do not establish isolated game latency,
game FPS, pretrained merged-bank speed or commercial compatibility.

The subsequent real pretrained combined-bank vector proof at `ecb0f1e` passes
two completed frames. It removes exactly 27 physical forwards per retirement
from the same canonical token workload and preserves independent CPU/pixel
checks and all stock language logits. Its local contended frame wall times are
44.495536 / 41.398649 s, with setup excluded. The retained token full-frame
benchmark used a different host, so these are not a matched wall-time speedup.
See [MERGED_MODEL.md](MERGED_MODEL.md) for separate setup, prefill, decode,
bridge, frame, process CPU, throughput and high-water RSS measurements.

The initial four-pair execution passed its checks but its final report writer
failed on an unsupported `Path.open(opener=...)` argument. The writer was fixed;
the complete repeated run above is the retained private evidence. The earlier
console-only measurements are not mixed into these tables.

## Exact vector-cycle replay on the same full-memory workloads

The opt-in standalone `FeedbackTape` is compared with physical execution of the
same emitted vector circuit: complete DMG memory, 1 MiB recurrent ROM, MBC3 and
fetch/read/write phases. Two trials run physical/replay, then replay/physical.
All 20 runs match final numeric bits, logical position, canonical CPU/phase/input
histories and host state. Every retirement/access is checked independently after
timing. The full-frame pixels also match an independent C renderer and formula.

| Workload | Records | Physical forwards, physical → replay | Mean workload wall s, physical → replay | Mean process CPU s, physical → replay |
|---|---:|---:|---:|---:|
| boundary17 | 17 | 259 → 259 | 0.241521 → 0.238060 | 0.234761 → 0.235326 |
| store5 | 5 | 70 → 70 | 0.064726 → 0.060647 | 0.063520 → 0.060146 |
| closed branch | 512 | 6,448 → 1,053 | 4.649797 → 1.458496 | 4.467547 → 1.434708 |
| closed HALT | 512 | 5,146 → 1,386 | 2.844916 → 0.914684 | 2.733706 → 0.895955 |
| striped frame | 8,837 | 113,583 → 59,834 | 94.222404 → 71.015135 | 87.887835 → 67.730942 |

The short controls admit no reuse; their small timing differences establish no
benefit. Mean process CPU drops 67.89% / 67.23% for the closed branch/HALT loops
and 22.93% for this frame. Both paired frame CPU intervals improve:
84.967179→65.077532 s and 90.808490→70.384351 s. Their wall intervals are
87.436516→67.437529 s and 101.008292→74.592742 s. These two pairs do not establish
variance or isolated latency. Three existing commercial CPU jobs remain active;
no scoped qualification tests run concurrently on the shared Darwin arm64 host.

The frame guest retains the original striped drawing code and replaces only its
final recursive CALL with NOP/JR. Both measured variants use that identical ROM.
Its first completed host frame ends at T=70,724; all 23,040 pixels match C and
the coordinate formula, SHA-256
`314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`.
Its CPU/phase trace hashes are
`8bd6ce86ca8e50fbd70e2dec945bb997be2f839da58fd8d5723b137b511344a2` /
`15cea84108b7a8325137b8e18ebce541dfcf188378a4e74550d24575dd573331`.
The PPU remains the disclosed legacy host profile. This is actual emitted
execution with literal numeric reuse; no scalar CPU supplies execution results.

Setup is excluded. Native compile/load takes 0.779054 s wall / 0.005621 s parent
process CPU, excluding child compiler CPU. Circuit compile takes
8.386210 / 7.942541 s wall/CPU; emission takes 21.001715 / 21.286958 s.
Per-run construction, ROM initialization and seed forwards span
1.535990–2.568231 s wall / 1.515957–2.124696 s CPU. Tape attachment is outside
the workload interval and is not separately instrumented. Measured execution
includes initial drawing and tape qualification; it is not warmed-cache latency.
The cumulative process high-water RSS is 4,535,730,176 bytes, not a residency
comparison. Coordinate payload is 446,007,540 bytes; dense bf16 would require
69,106,462,720 bytes and is not allocated.

The exact model hash is
`5c34025bf7918470ec71a5d503f918c13ac8cfbc3894f6a7f75c1aeb6ed5e3bd`.
The private matched report SHA-256 is
`11bc0493e78bca7f0ba280090aae3678607b1af495eb9809cceb27038dcf1013`.
It binds source and workload hashes, all raw measurements and reuse counters.
No learned bank runs here; these ratios are not merged-model speedups or game
FPS. The earlier clean merged comparison remains separate.

```sh
uv run python -m qwengameboy.feedback_tape_benchmark --repeat 2 \
  --contention 'describe active workloads and host sharing' \
  --private-report /path/to/private/vector-replay.json
```

## Isolated full-memory emitted phase packets

The same five original programs run with field-serialized timing/ACK tokens
and the new emitted timing/ACK packet. Both circuits use vector register
feedback, full DMG memory, 1 MiB MBC3 and phased DMG I/O. Twenty runs alternate
field/packet then packet/field. They use no literal replay or pretrained language
bank. Every one of 39,532 retirements and its bus accesses is independently
checked after timing. CPU/phase/input/host traces match across circuits; numeric
state and positions repeat within each circuit. Cross-circuit positions differ
as expected. Four complete frames match all 23,040 pinned-C/formula pixels.

| Program | Field mean CPU | Packet mean CPU | CPU reduction |
|---|---:|---:|---:|
| Boundary, 17 records | 0.301225 s | 0.262741 s | 12.78% |
| Store/load, 5 records | 0.074259 s | 0.063420 s | 14.60% |
| Closed branch, 512 records | 5.561584 s | 4.684896 s | 15.76% |
| HALT, 512 records | 3.241061 s | 2.389833 s | 26.26% |
| Striped frame, 8,837 records | 99.941018 s | 85.490287 s | 14.46% |

Frame wall pairs are field 99.846376 / packet 85.896413 s, then packet
85.098622 / field 100.052524 s. Corresponding CPU pairs are 99.837765 /
85.889070 s and 85.091505 / 100.044272 s. Mean wall is 99.949450 to
85.497517 s. Each frame executes 70,724 T-cycles including initialization;
physical forwards fall from 113,583 to 78,235, exactly four per retirement.
The original striped draw guest ends in NOP/JR instead of recursive CALL,
identically in both circuits. The disclosed host PPU uses the legacy profile.

Setup is separate: native compile/load 0.956695 s wall; field/packet circuit
compilation 10.567720 / 10.797281 s, emission 30.626929 / 30.128634 s, checkpoint
saving 1.160537 / 1.150634 s. Fresh-machine construction, ROM initialization and
seeding take 2.182540–2.363474 s wall per run. Native library process-CPU timing
excludes the child C compiler. The packet checkpoint is 446,796,872 bytes,
18,804 bytes larger than the field circuit. Estimated dense bf16 size remains
69.1 GB; full dense HF loading is not performed.

The dedicated CPU box has eight logical CPUs, 16 GB RAM, AVX512, no observed
GPU, Python 3.13.15, Torch 2.15.0+cpu, NumPy 2.5.4 and Transformers 5.22.1.
No concurrent task compute runs there during measurement; bounded process/log
observations occur outside the guest's instruction loop. Cumulative process
peak RSS is 5,072,781,312 bytes, not a per-variant memory comparison. An initial
transport-disconnected attempt has no completed report and is excluded. The
qualified retry retains its process/log independently of the transport.

Private report SHA-256:
`13be08ffcdf8bfdab3593fa2768e895c334dd581f05f72d67e7ad1136cb58de2`.
CPU trace: `8bd6ce86ca8e50fbd70e2dec945bb997be2f839da58fd8d5723b137b511344a2`;
phase trace: `15cea84108b7a8325137b8e18ebce541dfcf188378a4e74550d24575dd573331`;
raw pixels: `314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`.
This is a two-pair standalone measurement, not a merged/pretrained or cartridge
FPS result. It is separate from the earlier literal-replay comparison.

```sh
uv run python -m qwengameboy.phase_feedback_benchmark --repeat 2 \
  --contention 'describe observed host sharing' \
  --private-report /path/to/private/phase-feedback.json \
  --private-checkpoints /path/to/private/new-cpu-checkpoints
```

## Isolated actual-pretrained merged phase comparison

Source `2e81be2` uses the same full-DMG/1 MiB MBC3 original closed guest,
frozen official bf16 Qwen3.5-0.8B, four Torch threads and owned literal numeric
replay in both variants. The only circuit difference is field-serialized versus
emitted-packet timing/ACK feedback. Both variants execute sequentially on the
same dedicated c7a.2xlarge box described above, with no concurrent task compute.

| Frame | Field wall / process CPU (s) | Packet wall / process CPU (s) |
|---|---:|---:|
| 1, 8,843 instructions | 96.835584 / 96.844573 | 89.207521 / 89.219246 |
| 2, 8,778 instructions | 95.992263 / 96.003991 | 88.565349 / 88.575766 |
| Mean | 96.413923 / 96.424282 | 88.886435 / 88.897506 |

Mean frame process CPU falls **7.80589%** in this one sequential matched pair.
This is neither a variance estimate nor a cartridge game-FPS result. No ratio
is compounded with the standalone measurements. Logical calls per frame fall
113,669/112,743 to 78,297/77,631, exactly four per retirement. Physical forwards
fall 63,493/62,319 to 43,961/43,123; literal reuses change from 50,176/50,424 to
34,336/34,508. Every logical call still enters its owning combined model.

All independent checking occurs after frame timing: 17,632 retirements/access
schedules per run; all 23,040 final pixels equal pinned C/formula; all 28 retained
language logit vectors equal unchanged stock pretrained Qwen bit for bit.
Safe disk rewind and a fresh combined loader preserve both banks exactly.
CPU trace is `0c5c0ac2cbd161756420204062a752705d6eb2ae80f1236473cd41fb1e7b508f`;
raw pixels are `ac6074d11ff11b47f8e6692f6a4fea483dc20d099ed979e5dc65eb29567127c9`.
The host supplies the disclosed legacy peripherals and guided RIGHT/1 bridge.

| Setup, wall seconds | Field | Packet |
|---|---:|---:|
| Total through prepared boundary | 30.477230 | 30.867901 |
| Cached CPU checkpoint load | 1.506940 | 1.509130 |
| Native compile/load | 0.961313 | 0.957237 |
| Official language-file verification | 1.078455 | 1.075230 |
| Language source load | 3.448674 | 3.475697 |
| Combined save/hash | 14.833546 | 15.330946 |
| Combined load/hash | 5.693553 | 5.670953 |
| Machine/ROM initialization | 1.994265 | 1.959079 |
| Tokenizer | 0.427723 | 0.399405 |
| Guest preparation | 0.044948 | 0.042136 |

Setup excludes Python imports and cached CPU compilation. Total setup process
CPU is 17.270586/17.211240 s; parent counters exclude the C compiler child.
Replay attachment is separately measured at 0.000033621/0.000035891 s wall.
After timing, snapshot save costs 0.830890/0.835279 s and fresh combined load
5.787138/5.776712 s. Final high-water RSS, including fresh-loader/stock checks,
is 10,896,625,664/10,858,672,128 bytes; this is not a memory-savings comparison.

| Language stage, wall seconds | Field decision 1 / 2 | Packet decision 1 / 2 |
|---|---:|---:|
| Whole decision | 2.076927 / 1.901164 | 2.191480 / 1.907303 |
| Prefill | 1.215581 / 1.043343 | 1.339551 / 1.045561 |
| First token | 1.216575 / 1.044303 | 1.340543 / 1.046514 |
| Decode | 0.821243 / 0.856751 | 0.819788 / 0.860702 |
| Bridge | 0.008416679 / 0.000093641 | 0.006747180 / 0.000099870 |

Decision process CPU is 8.194492/7.603934 s field and 8.682928/7.628056 s
packet. Both consume the same 582/485 input tokens and generate 13 tokens per
decision. Language costs are separate from CPU frame execution; no learned
generation acceleration is claimed.

The strict `qwengameboy.phase_compare` admission binds actual report/PNG bytes,
source hashes, guest, decisions, observations, hardware, counts and checks.
Ten admission/mismatch tests pass. Private comparison report SHA-256:
`b43a09cabf8994fbd8b5cde8920369c1de45cbc52cda1c5047cc5f063dbd85ff`.
Field proof: `aa892e1430b455cf96c2df2316f222a00161571b98a7ed3be89ef3814e735573`;
packet proof: `36e6a37b9dd07c76d9be36a3e5bfd28e27f48cbf551e74989f3d9371430876ff`.

```sh
python -m qwengameboy.phase_compare --field PRIVATE_FIELD/proof.json \
  --packet PRIVATE_PACKET/proof.json --field-image PRIVATE_FIELD/compiled-homebrew.png \
  --packet-image PRIVATE_PACKET/compiled-homebrew.png \
  --contention 'describe observed host sharing' --report PRIVATE_COMPARISON.json
```

## Functional pretrained MLP-only int8 run

This CPU-only Darwin arm64 run qualifies 72 MLP W8A8 projections against the
pinned bf16 baseline's actions/token prefixes, keeping exact phase-packet CPU
weights and owned replay unchanged. All CPU/pixel/continuation checks pass;
28/28 stock greedy choices agree with maximum logit error 1.765625.
It overlaps the three preserved commercial jobs on the 18-logical-CPU host,
with four Torch threads. It is not a matched timing comparison with the isolated
Linux bf16 pair, nor a language/CPU/game-FPS speedup claim.

| Measured cost | First action/frame | Second action/frame |
|---|---:|---:|
| Decision wall / process CPU (s) | 105.861139 / 290.785567 | 112.258321 / 291.457813 |
| Prefill wall / process CPU (s) | 70.193378 / 245.089323 | 70.240142 / 243.304014 |
| First token wall (s) | 70.193755 | 70.240420 |
| Decode wall / process CPU (s) | 35.636378 / 45.664485 | 42.017352 / 48.152973 |
| Bridge wall (s) | 0.006049459 | 0.000077625 |
| Frame wall / process CPU (s) | 74.063279 / 73.212124 | 75.371969 / 71.870021 |
| CPU instructions / logical calls | 8,843 / 78,297 | 8,778 / 77,631 |
| Physical forwards / literal reuses | 43,961 / 34,336 | 43,123 / 34,508 |

Both decisions have the same 582/485 input and 13 generated tokens as bf16.
Setup is 15.835052 s wall / 14.229233 s process CPU, excluding imports and cached
CPU compilation. Individual wall costs: checkpoint load 1.063747 s, native
compile/load 1.177821 s, official source verification 1.006843 s, learned load
3.018119 s, quantization 0.322252 s, combined save/hash 1.974951 s, combined
load/hash 5.233766 s, machine initialization 1.281807 s, tokenizer 0.302259 s,
guest preparation 0.040836 s. Parent CPU excludes the native compiler child.
Replay attachment costs 0.000032458 s wall. After timing, safe snapshot save
takes 0.576225 s and fresh combined load 5.102026 s. Independent CPU replay
takes 0.176846 s wall. Peak RSS after timed frames is 5,523,554,304 bytes;
final 11,064,885,248 bytes includes fresh-loader and independent stock checking.
No matched residency reduction is established.

The 1,688,155,480-byte combined file is 13.50% smaller than its otherwise
identical bf16 packet bundle. Learned tensor payload is 1,241,331,584 bytes;
all 5,291 CPU coefficient tensors remain byte-equal, totaling 446,026,320 bytes.
The exact CPU's payload/state is not quantized. See
[MERGED_MODEL.md](MERGED_MODEL.md) for retained hashes and limits. The passing
two-decision fixture does not establish broad quantized gameplay quality.


## Isolated one-tap full-memory comparison

The guarded one-tap coefficient transformation runs the same five original
1 MiB MBC3/DMG programs through the same native tensor kernel. Two reversed-order
pairs check 39,532 CPU retirements/access schedules and four full frames outside
measured execution. No numeric instruction replay or language bank is enabled.
The four/one-tap variants retain identical canonical CPU/phase/input/host and
position results, newest history samples and all recurrent/generated-buffer bits.
Removed history prefixes are explicitly outside the target representation.

| Program | Records/run | Four-tap mean CPU s | One-tap mean CPU s |
| --- | ---: | ---: | ---: |
| boundary17 | 17 | 0.564875010 | 0.456026415 |
| store5 | 5 | 0.147877760 | 0.121427790 |
| branch512 | 512 | 12.052929697 | 10.553052782 |
| halt512 | 512 | 10.105981772 | 8.925747722 |
| striped-frame | 8,837 | 243.303495967 | 202.195000448 |

Full-frame mean process CPU falls 243.303495967→202.195000448 s
(**16.895974%**); wall falls 243.324446385→202.212779589 s
(**16.895823%**). Physical forwards stay at 352,182 per frame in both variants.
All 23,040 pixels in every frame match independent pinned C and the original
coordinate formula; raw-frame SHA-256 is
`314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`.

| Trial | Width | Frame wall s | Frame CPU s | ROM/seed setup wall s |
| --- | ---: | ---: | ---: | ---: |
| 1 | 4 | 243.195855066 | 243.174320252 | 2.157420874 |
| 1 | 1 | 201.977322850 | 201.959160813 | 2.109075000 |
| 2 | 1 | 202.448236329 | 202.430840083 | 2.106958020 |
| 2 | 4 | 243.453037704 | 243.432671682 | 2.207087208 |

Separate setup: coefficient load 1.547521888 s, transformation 0.025829758 s,
native compile/load 0.887473424 s wall. Initial coefficient compilation/emission
are separate retained preparation: token 10.698912485/31.012848229 s wall.
The matched benchmark uses a cached checkpoint; no compiler runs inside timing.

The task-owned isolated CPU lease has 8 logical CPUs, 16 GiB, AVX512 and no GPU.
Runtime: Linux x86-64, Python 3.13.15, NumPy 2.5.4, Torch 2.15.0+cpu. No other
test or inference job runs on that lease; occasional read-only monitoring and
Linux system activity remain. The process high-water mark is 2,924,216 KiB
with both variants retained, not a per-variant memory comparison. This is two
pairs on one machine, with no broad variance, merged-model, cartridge-FPS or
compounded-speedup claim. Actual pretrained merged qualification is separate.

Raw comparison SHA-256: `cacf89d4104b540c0d9a0690b4304f1236f4423b8018d82a5976c463f5fe29a1`.
Reproduce with the opt-in command in [CURRENT_SAMPLE.md](CURRENT_SAMPLE.md).

## Actual merged one-tap comparison

The same dedicated 8-vCPU AVX512 CPU lease next runs the pinned original
closed-loop homebrew merged proof, sequentially with four- then one-tap CPU
weights. Learned Qwen stays bf16; both runs use four Torch threads and the same
owning-port literal replay. Each independently checks 17,632 CPU/access
records, both frames and all 23,040 final pixels against pinned C/formula,
28 byte-identical stock logit calls, and fresh combined continuation. Actions,
observations, token segments, guest traces, pixels and logical forward counts
agree. Source hashes bind checkpoint `a28895d164b1c423e52ceec9e5a6d432a5171639`.
All independent replay/checking and fresh-loader validation are outside timing.

| Width | Frame | Wall s | Process CPU s | Logical / physical / replayed forwards |
| --- | ---: | ---: | ---: | --- |
| 4 | 1 | 89.943262414 | 89.953737044 | 78,297 / 43,961 / 34,336 |
| 4 | 2 | 89.384227132 | 89.394903245 | 77,631 / 43,123 / 34,508 |
| 1 | 1 | 69.302435909 | 69.316016121 | 78,297 / 38,086 / 40,211 |
| 1 | 2 | 69.086238614 | 69.099204621 | 77,631 / 37,352 / 40,279 |

Mean frame CPU falls **89.674320145→69.207610371 s (22.823379%)**;
wall falls 89.663744773→69.194337261 s. The shorter canonical history also
admits more exact numeric cycles, so physical forwards fall 87,084→75,438.
This is the measured combined effect, not a fixed-forward kernel-only result.
The separate no-replay full-memory comparison above retains identical physical
counts. These percentages are not compounded. One pair/two frames per variant
establishes neither variance nor cartridge FPS. Load averages before the two
processes are approximately 1.19/1.04/0.79 and 1.33/1.11/0.88; only sequential
task-owned inference runs on this lease, with monitoring/system activity.

| Separate wall cost, s | Four-tap bf16 | One-tap bf16 | One-tap MLP int8 |
| --- | ---: | ---: | ---: |
| Complete setup, excluding imports | 30.064607 | 31.013974 | 27.026004 |
| CPU coefficient load | 1.502239 | 1.503449 | 1.512462 |
| Native compile/load | 0.845606 | 0.845264 | 0.845497 |
| Learned file verification | 1.074116 | 1.074895 | 1.070399 |
| Learned source load | 3.465640 | 3.408700 | 3.402603 |
| Learned quantization | — | — | 0.937890 |
| Combined bundle save/hash | 14.602823 | 15.802907 | 11.134839 |
| Combined bundle load/hash | 6.014120 | 5.894272 | 5.681759 |
| Machine initialization | 1.659105 | 1.614619 | 1.610656 |
| First prompt prefill | 1.383801 | 1.362466 | 1.125618 |
| First-token latency, including prefill | 1.384789 | 1.363448 | 1.126600 |
| First decision generation, total | 2.277196 | 2.259686 | 2.010172 |
| First decision decode | 0.861124 | 0.865576 | 0.859315 |
| First action bridge | 0.008179 | 0.006896 | 0.004923 |
| Second decision generation, total | 1.998238 | 1.979719 | 1.823272 |
| Second action bridge | 0.000097 | 0.000097 | 0.000102 |

Both decisions emit the same 13-token RIGHT/1 response, after 582/485 input
tokens respectively. Language process CPU exceeds wall because it uses four
threads; first/second decision CPU is 9.025845/7.991848 s (four-tap),
8.958137/7.916420 s (one-tap), and 7.966860/7.291937 s (MLP int8).
Compilation/emission is cached, not part of frame execution.

The additional one-tap selective MLP-int8 proof passes the same independent
CPU/pixel/continuation checks and 28/28 greedy stock choices, with maximum
absolute logit error **1.625**. Frame wall/CPU is 69.953951/69.963951 s and
69.722805/69.731291 s; logical, physical and replayed counts equal one-tap
bf16 above. Quantization is a learned-memory option, not a CPU speed claim.
Combined file sizes are 1,951,599,576 / 1,934,298,064 / 1,670,853,976 bytes.
Process high-water RSS immediately after frames is 5,642,850,304 /
5,517,737,984 / 5,368,610,816 bytes; final high-water including fresh loaders
and independent models is 10,782,371,840 / 10,579,922,944 / 10,101,166,080.
These include retained setup/output allocations and are not idle model residency.

Comparison SHA-256: `d10f2ebab682101c1b081a286534374c08a2854c947d5982261310353265adfe`.
Both one-tap combined bundles are reconstructed locally byte-identical to the
actual measured files. Reports, actual PNGs and source-bound offline demos
are retained privately; remote continuation snapshots are not retained. Node
navigation verifies all four stages, explicit replay/precision disclosures and
a private-data allowlist in both exports. Subsequent isolated headless Chrome
review checks desktop/mobile rendering and forward navigation of both unchanged
exports; see [browser qualification](MERGED_MODEL.md#retained-homebrew-demo-browser-qualification).
The task-owned lease is released and its exact status verifies `released`;
no commercial assets were transferred.

## Paired native profiling and commit dispatch

A frozen private full-memory paired wait checks 16,384 new CPU/access records
per coefficient variant from the same state and fixed held buttons. Its
controller is not executed or migrated. Canonical histories, inputs, phase
tokens, host, positions and all shared newest-history/recurrent bits agree
through T=11,182,524. Both variants perform 152,411 physical forwards.

| Profiled coefficient variant | Setup wall s | Steady wall s | Process CPU s | Native forward wall s | Convolution s |
|---|---:|---:|---:|---:|---:|
| Four taps | 15.915633 | 155.235065 | 150.178955 | 150.631401 | 33.820460 |
| One tap | 25.665677 | 127.584104 | 122.689819 | 123.066635 | 12.724629 |

Native diagnostic counters and Python cProfile are enabled, with three existing
commercial continuations active. These are stage attributions, not an isolated
speed or game-FPS comparison. Native inference dominates both intervals; a
separate exact-record tail screen supplies no evidence to widen the existing
period bound. Neither screen changes a live run.

The opt-in parallel dispatcher therefore targets isolated native commit
arithmetic while retaining owning-thread bus/clock/cable handling. It changes
no arithmetic within a CPU or snapshot format. Global native profiling rejects
overlap before mutation. Worker errors and interruptions settle both workers
before the scheduler exposes failure. Serial remains the default.

A subsequent unprofiled serial/parallel pair resumes the identical frozen
four-tap full-memory source, with its controller held inactive in both runs.
All 16,384 new records/access schedules per variant are independently checked
after execution timing. All canonical histories, inputs, phase tokens, host,
positions, next tokens and full numeric-state bits agree. Both execute 152,411
physical forwards, replay 468,494 forwards, and end at T=11,182,524. Parallel
dispatch uses 1,861 simultaneous commit batches, with identical tape counters.

| Dispatch | Machine/restore setup wall s | Execution wall s | Process CPU s | Independent CPU/access checking s |
|---|---:|---:|---:|---:|
| Serial | 14.213585 | 118.260107 | 116.357608 | 0.114098 |
| Parallel commits | 12.470753 | 84.642359 | 127.865082 | 0.116676 |

Wall time falls 28.426955%; process CPU increases 9.889748%. This Darwin arm64
screen preserves the three active commercial jobs. It is one sequential pair,
with no isolated variance, commercial FPS or trade claim. Completion metadata
collection and worker shutdown are inside timing; source/weight loading,
machine setup, independent checking and final exact-state comparisons are
outside. Input loading takes 14.450468 s; cumulative process peak RSS across
both variants is 9,971,580,928 bytes. The private report binds source state and
all working runtime hashes. Its SHA-256 is
`6c76219c75dd3932fa81da4880ea789bdec34b68979d077ac892818bb072729f`.

Qualification covers 44 distinct parallel cases across scoped runs: both bus
profiles, token/phase-packet and four/one-tap circuits, asymmetric records,
pending safe disk restoration, actual cable bytes, timer wake and IRQ stack
schedules, profiling exclusion, isolated executors and worker error/interrupt
cleanup. Six fresh-process cases switch serial/parallel in both directions
across token/field-vector/phase-packet protocols. Five existing serial/native
regressions also pass. Coefficients and live controllers remain unchanged.

## Isolated paired full-memory dispatch comparison

A task-owned AWS m7a.large lease supplies 2 vCPUs, 7,731 MiB observed RAM,
AVX512 and no GPU. Linux x86_64, Python 3.13.15, torch 2.15.0+cpu and fp32
native generated-state arithmetic run one benchmark process; ordinary OS/SSH
services remain active. Two paired trials reverse serial/parallel order. There
is no numeric replay, learned layer, stock-HF inference or reference execution
inside these timing intervals. The host PPU, timer, DMA and cable remain
external. This measurement does not establish commercial game FPS.

The source runtime is `40d8367`; the new benchmark helper is bound by its source
hash in the private receipt and unchanged when committed. Full DMG memory,
1 MiB MBC3, phased I/O and one-tap field-token coefficients have numeric model
ID `36da094fd6ab69570612e886d0d025e83aec80304aeed811984a078445b7ab36`.
The freshly emitted file is 429,461,812 bytes, SHA-256
`c23eee2b8bc638c8de33abedb55e18355687385c3ba5b02dd8dba1882c483c00`.
It shares the qualified numeric identity with the local bank; file metadata
bytes differ, so byte identity is not claimed. Preparation takes 43.291256 s
outside the comparison; coefficient loading takes 1.543974 s and native library
compile/load takes 0.844638 s separately.

Each frame case checks 8,837 completed records and 352,182 physical forwards
per peer, through T=70,724. Serial and parallel execute identical work. Both
complete 160×144 frames match pinned independent C rendering and the original
coordinate formula, SHA-256
`314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`.
All canonical histories, inputs, phases, host/scheduler/cable state, positions,
next tokens and full numeric-state hashes agree across all eight runs.

| Original paired workload | Serial wall mean s | Parallel wall mean s | Serial process CPU mean s | Parallel process CPU mean s | Wall reduction |
|---|---:|---:|---:|---:|---:|
| 1,024 combined branch-loop records | 21.731524 | 14.565397 | 21.728319 | 22.241105 | 32.975722% |
| One complete striped frame per peer | 425.775067 | 275.517067 | 425.714727 | 428.698748 | 35.290465% |

Full-frame serial wall samples are 425.831518 / 425.718617 s; parallel samples
are 275.331834 / 275.702301 s. Frame process CPU rises 0.700944%; parallel uses
8,837 simultaneous commit batches. Construction/reset/ROM seeding takes
4.357181–4.476570 s per frame run. Independent CPU/access checking is
0.185774–0.312434 s per frame run, outside execution timing. Independent C
rendering, formula comparison, complete state equality, hashing, GC and worker
shutdown also remain outside execution timing. Peak process RSS is
3,752,472,576 bytes. Two repeat pairs are the measured sample, not a general
variance or throughput guarantee.

The 1,024-record case executes 512 records and 20,272 physical forwards per
peer. Construction is 4.421984–4.914698 s; independent checking is
0.010981–0.011116 s, each outside timing. This case uses 512 parallel batches
and 2.359988% more process CPU. These wall reductions do not compound with
previous one-tap or replay measurements.

Reproduce with the qualified full-memory one-tap bank and a fresh private path:

```sh
uv run python -m qwengameboy.parallel_benchmark \
  --cpu checkpoints/dmg-1m-phased-ram-one-tap.safetensors --repeat 2 \
  --contention 'describe the actual device and other workloads here' \
  --private-report "$HOME/.local/state/qwengameboy-handoff/paired-comparison.json"
```

The private comparison receipt SHA-256 is
`5a2e6ce305690b65e6bee542888ffa3adf2e77a7a503409be6e700c34d453354`;
preparation receipt SHA-256 is
`7acbf0b31c1c3368db6d63fa23c6083da744d9c6a8034c1253ac1c0f68aee692`.
Only source, original homebrew and generated coefficients enter the lease.
Commercial inputs, saves and assets stay local; reports stay outside Git.

The exact task-owned lease is released after collecting both receipts. Its
class usage delta is 2,383 runtime seconds with zero remaining active
m7a.large leases. At the configured broker estimate of USD3/hour, this is
USD1.985833, an estimate rather than an invoice; no account policies change.
## HALT TIMA delivery contract

`qwengameboy.halt_tima.enable(machine)` explicitly upgrades the ordinary HALT
delivery contract at a complete CPU boundary. Only FF05 events with source
`timer` may wait while the last emitted CPU status remains HALT. The existing
contract synchronizes current host values before any possible wake boundary.
Timer reloads/reload writes, IF, DMA memory and serial events remain immediate.
The host timer and PPU still tick every T-cycle; all emitted CPU records and
their literal numeric replay checks remain present. This is input delivery
coalescing, with no host opcode execution.

Pending TIMA and all prior counters use a strict version2 HALT snapshot.
Version1 remains the default. Restoring version2 dispatches its own validation
before numeric mutation. `bootproof` and `linked_proof` accept the explicit
`--coalesce-halt-tima` option; already restored version2 states retain it, and
first paired admission requires complete peer boundaries.

The original full-memory `timer-wake` and `timer-frame` workloads can be rerun
with the same exact 1 MiB MBC3 emitted bank:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m qwengameboy.halt_tima_benchmark \
  --cpu checkpoints/one-tap.safetensors --repeat 2 \
  --contention 'describe the observed execution environment' \
  --private-report /private-output/comparison.json
```

Both variants use ordinary HALT IO, identical ROM/coefficients and native
physical forwards plus independently proved literal replay. Only TIMA delivery
differs. ABBA order, setup/initial seeding, steady execution and independent
CPU/access checking are separated. Canonical CPU/access/phase traces, host
state, newest convolution history and every recurrent bit must match across
all runs. Both final homebrew frames must equal independent pinned C/formula
pixels. Inputs and logical positions may differ because the declared host
delivery schedule differs; every pending value flushes before completion.
Physical/replayed/logical counts are steady deltas after constructor seeding.
Source and coefficient hashes are checked before/after; process peak RSS is
cumulative, without a variant residency comparison. No learned layers or
commercial program run in this benchmark, so its results imply no game FPS.

### Isolated full-memory TIMA measurements

One bounded task-owned AWS m7a.large lease supplies two observed vCPUs, 8 GiB
nominal RAM, AVX512 and zero GPUs. Linux x86_64, Python 3.13.15, Torch
2.15.0+cpu and NumPy 2.5.4 run one benchmark process with Torch/OMP/OpenBLAS
threads set to one; OS/SSH services remain active. No other task/inference
workload runs on that lease. Commercial data and learned weights are absent.

Both original 1 MiB MBC3 programs run twice per delivery variant in ABBA order.
All eight runs pass: 74,540 CPU/access checks, exact canonical CPU/phase traces,
host state and newest-history/all recurrent bits, and four full C/formula pixel
checks. The timer-wake guest reads TIMA after overflow/wake and stores 65;
the timer-frame guest masks timer IRQ, waits through a frame and receives an
ordinary button edge. These deliberately timer-heavy HALT workloads establish
the effect of avoiding unread TIMA inputs invalidating literal replay. Every
CPU record and peripheral T-cycle remains present.

| Workload / delivery | Steady wall, two trials s | Mean wall s | Mean process CPU s | Steady physical forwards |
| --- | --- | ---: | ---: | ---: |
| Timer wake / ordinary HALT IO | 20.190759 / 21.032966 | 20.611863 | 20.608935 | 20,351 |
| Timer wake / plus TIMA deferral | 0.498389 / 0.498399 | 0.498394 | 0.498315 | 679 |
| Timer frame / ordinary HALT IO | 341.497853 / 346.046683 | 343.772268 | 343.703351 | 341,408 |
| Timer frame / plus TIMA deferral | 2.708420 / 2.720107 | 2.714263 | 2.713907 | 3,562 |

Mean steady wall falls 97.582004% / 99.210447% for these two programs;
process CPU falls 97.582044% / 99.210393%. Results are specific to this input
delivery contract/workload, without a commercial FPS, learned-model latency or
compounded speedup claim. Each timer-wake variant checks 1,038 records through
T=4,228; each timer-frame checks 17,597 through T=70,736. Constructor seeding
is separate: 93 / 10 forwards respectively in both variants. Declared input
delivery and logical positions differ; CPU/access/phase results and final
shared numeric bits agree after pending IO synchronizes.

Compilation/emission/compaction/save/hash takes 43.253647 s outside the matched
run. Cached weight loading takes 1.535686 s; native compile/load 0.894728 s;
independent pixel preparation 0.783484 s. Per-run construction/seeding takes
2.087750–2.574268 s wall. Independent CPU/access replay takes
0.008729–0.145920 s per run; numeric hashes/equality, pixel equality and GC also
remain outside steady timing. Peak RSS is 2,911,703,040 bytes for the entire
process, including coefficients and retained histories, without a per-variant
residency comparison.

The 429,461,812-byte CPU file SHA-256 is
`c23eee2b8bc638c8de33abedb55e18355687385c3ba5b02dd8dba1882c483c00`.
All 24 recorded source-file hashes match published implementation `9be037b`;
the remote checkout HEAD remains `66e0c2d` with the explicit source overlay.
Private preparation report SHA-256:
`376afec71e0fb354aa96806b7c7a88997028ba07ab16d2f29d061b00980ad567`;
comparison report:
`e1b4ec215df509dca18cc35600decd6e001c6cee172278ed62816435d77e88df`.
Only those small reports are collected; the CPU file can be re-emitted from
source. Existing commercial continuations retain their independent evidence.
The exact task-owned lease is released; cleanup completes without a remaining
resource. Broker class-usage delta is 1,182 seconds, estimated US$0.985 at the
configured US$3/hour. This is a broker estimate, not a provider invoice; only
the task-owned capacity is changed.
## Matched private cartridge protocol work

The actual selective-MLP-int8 field-token and phase-packet merged proofs use
the same private ROM, underlying compiled frame776 boundary and two guided
RIGHT/1 actions. Their initial clocks/frame hashes, complete new CPU trace
SHA-256, record counts, final pixels and stock-language comparison results
match. Both execute every CPU forward physically, without numeric replay.
All 32,664 new CPU/access records include an eight-record fresh-loader tail.

| Measured phase | Field-token proof | Phase-packet proof |
| --- | ---: | ---: |
| Cached setup wall, s | 75.158990 | 74.732595 |
| First frame physical CPU forwards | 608,240 | 101,979 |
| Second frame physical CPU forwards | 608,029 | 101,954 |
| First frame wall / process CPU, s | 287.617911 / 280.969950 | 59.453104 / 58.982320 |
| Second frame wall / process CPU, s | 282.197358 / 277.766558 | 64.167232 / 63.153068 |

The matched two-frame physical count falls 1,216,269→203,933, or 83.232903%.
Each variant retires 16,331/16,325 records and advances 70,228 T-cycles per
frame. These are contended local functional runs at different times. Their
wall/CPU samples do not establish an isolated speedup or commercial game FPS.
The earlier isolated original-homebrew measurements remain separate evidence.

For the new packet proof, cached bundle load is 4.318269 s, machine attach
1.047182 s, validated full-prefix restore 66.796152 s and tokenizer load
0.629554 s wall. Imports/prior compilation are excluded from setup. Learned
decisions take 88.060785/84.784264 s wall and 263.132216/234.037799 s process
CPU. Prefill is 61.112145/56.089970 s wall; decode is 26.915208/28.693541 s;
button bridge is 0.014802/0.000076 s. Those language/bridge costs are outside
the timed CPU-frame intervals. Language uses four CPU threads, with the stock
PyTorch fallback layers; no GPU is involved.

Independent CPU/access replay takes 0.281420 s wall outside frame timing;
pinned C PPU checks and actual stock-language comparisons are also outside it.
Continuation save takes 60.546657 s and fresh combined file loading 4.792850 s.
Cumulative proof peak RSS is 26,331,840,512 bytes, including full prefix
histories, snapshots, fresh loader and stock model. The earlier post-frame
high-water mark is 13,626,556,416 bytes. Neither is a learned-weight-only or
steady resident comparison.

The packet proof is
`d86ee7e94a5cfc12939b8a403bfcbd68e27c401bf854ba9d8413e638cd6dbacf`;
the earlier token proof is
`2082f0e2be517a234c23a40008587a81dda23a88a63aefdfcbb7de8bccdd9bc5`.
The new runtime's 23 source hashes match `ece8b52`. The initial cartridge
state is compiled, with its four/one-tap and field/packet transitions explicitly
attributed. All commercial inputs and proof images remain private.


## Checked-document projection copying

Two reversed-order local pairs compare the original full document deepcopy
followed by CPU replacement with an isolated copy that skips the discarded CPU
and shares only structurally immutable history rows. The immutable full-memory
source retains9,608,066 checked records,24,296,097 input events and61,423,361
canonical phase rows. Both methods receive the same pre-created replacement
placeholder. Every retained value, container type and numeric array bit agrees;
inputs and candidate source bytes remain unchanged. Four alias/cycle/mutation/
discarded-CPU cases pass in0.25 s, including two peers.

| Pair / order | Copy path | Wall s | Process CPU s |
| --- | --- | ---: | ---: |
| 1 / first | deepcopy then replace | 184.885384 | 173.938023 |
| 1 / second | immutable rows | 17.681053 | 16.981472 |
| 2 / first | immutable rows | 17.875901 | 17.175049 |
| 2 / second | deepcopy then replace | 186.551613 | 179.186078 |

Mean copy wall time falls185.718499→17.778477 s (90.4272%); process CPU falls
176.562051→17.078261 s (90.3273%). These are contended Darwin arm64/Python3.13.18
copy-only setup measurements. Imports/loading, replacement CPU construction,
equality checking and GC are outside timing. They measure neither complete
projection latency nor inference speedup, game FPS or isolated variance.
Mutable containers remain independent; mutable cross-history aliases and cycles
retain their internal relationships. Replacement CPU snapshots are explicitly
owned by the caller. CPU coefficients, execution and checkpoint formats do not
change in this experiment.

The candidate was measured as uncommitted bytes, SHA-256
`45de3bb9cb433f9bcced74d0101d8a351770515d5a9c2592545027b9345ce625`,
against the source/base implementation at `4fffbff`. The private report explicitly
separates launch provenance from the later unused exporter commit observed at
completion; report SHA-256 is
`f5ed8abae0b725335bdcb7b2bd9692e7235e5b792835a827bd0224db650281f2`.
Single, paired and scripted projectors now use these measured helper bytes.
All74 projection/continuation cases pass in708.22 s, two actual full-frame C
replay/export cases pass in101.39 s and four fresh-loader proof cases pass in
37.22 s. These contended test durations are correctness evidence.


The subsequent complete commercial conversion at `e061f49` produces the exact
old serialized snapshot bytes: SHA-256
`f38df203599380f3dc71365218db1d39953220059a01e7dae837ec0a5217b13b`.
All15 recorded source hashes match that published commit. This is a separate
byte-equivalence check of the complete projected document, not an execution
benchmark or a measured full-conversion speedup. No CPU executes during it.
Its private report SHA-256 is
`7bb472f750928cc41a561ad45e0492ca74342585eee509ddc665093629da03c7`.

## Lossless event histories

`bootproof` and `linked_proof` accept opt-in `--packed-events` independently of
`--packed-histories`. Input event/token pairs and the disclosed host's raw event
history use append-only compressed chunks of4,096 rows, a bounded decoded cache
and an uncompressed tail. Every event field, source, token, order and original
pair/token list-versus-tuple distinction survives. Reads return values; changing
a returned list cannot mutate retained history. Suffix truncation supports the
host's existing speculative-tick rollback.

This changes storage, without executing either CPU, inferring events, omitting
rows or changing generated coefficients. Conversion requires an upfront pass
over the old history; normal execution appends every new event. Snapshot and
projection copies share immutable compressed bytes while retaining independent
containers. The exact accumulated input-token count avoids decoding the entire
history merely to report that count.

Numeric snapshot v6 records this opt-in representation explicitly. Readers
retain v1–v5 support and preserve their admitted list/tuple/packed-integer
representations. New event tags reject under older format declarations.
Chunk admission validates compression boundaries, source indices, signed integer
payloads, counts and container flags, with a64 MiB decoded chunk bound. Model,
host, reference and action-controller continuation contracts remain separate.

A private storage-only ABBA comparison uses the same immutable full-memory
9,608,066-record snapshot, SHA-256
`08218f1b023e9e184bf5e7d8200e92b880234cdf29192b948068457cdb03c4e3`.
It retains24,296,097 input events/24,863,309 tokens and626,215 host events.
Every row, event field, container distinction and token agrees outside timing;
source and all six candidate implementation hashes remain unchanged.

| History-container copy order | Wall s | Process CPU s |
|---|---:|---:|
| list | 19.586460 | 19.374320 |
| packed | 0.000146 | 0.000137 |
| packed | 0.000138 | 0.000131 |
| list | 20.867891 | 20.240459 |

One-time input conversion takes47.433550 wall/44.641720 CPU s; host-event
conversion takes0.877726/0.836383 s. Fixed65,536-row real-history suffix
append costs0.000975/0.000944 wall s as lists and0.127628/0.127223 s packed.
Packing adds validation/compression work to each append; the copy savings do
not make append operations faster. Complete compressed chunk payloads occupy
79,756,520 input bytes and3,391,950 host-event bytes, plus bounded tails.

The two-history safe file is83,663,752 bytes; save/load takes0.239894/28.050847
wall s with full validation. This file excludes the CPU, other host fields and
controller, so it is not compared with whole-snapshot load time. Whole-process
peak RSS is9,798,352,896 bytes with both representations retained for checking;
this measures neither steady-state residency nor a resident-memory reduction.
The local Darwin arm64 runs are contended functional/storage measurements,
without isolated variance, inference speedup or game FPS claims. Framework
imports/loading, conversion, copy, append, equality and safe serialization are
separate. Private benchmark report SHA-256:
`d95821a4e00439463205626fb3b4019dd47aca457ca79f20a80d3aab822b6d4c`.
The receipt identifies the uncommitted candidate bytes against base`dc1559a`;
that base commit itself does not contain the implementation.

Storage/snapshot/pending-peer/full-frame C replay/export checks:54 passed in
217.20 s. Five copy/alias cases pass in0.31 s, including the new packed-history
alias check. CLI help, Ruff formatting/lint and whitespace checks pass.
A separate full-memory actual-forward/fresh-loader comparison remains pending;
these storage measurements alone establish no new commercial gameplay gate.

The subsequent physical full-memory storage qualification also passes. Both
actual emitted packet streams independently check4,096 new records, then eight
more records after a fresh packed-file reload. CPU/access, input/phase, complete
host/reference/controller state and all active numeric CPU bits agree. Each
4,096-record stream makes24,576 physical forwards; each fresh tail makes48.
No numeric forward replay is used. All26 execution-source hashes match published
`74f79d8`, although the proof correctly retains its earlier launch base and
then-uncommitted candidate hashes.

Final state is9,616,266 checked records/T=50,758,896, frame723/controller90.
The interval remains in HALT; it establishes no new frame, wake, completed
battle, title or trade. Cached loading/two restores cost270.301607 wall s;
conversion costs50.795211 s. Checked execution costs21.461406 s as lists and
20.094199 s packed, including reference checks and complete-history report
hashing; these single contended observations establish no speedup. Safe saving
costs4.165710 s and fresh load/restore73.983287 s. Safe continuation SHA-256:
`ae4f17aef561f747ecad2af3f8d83c0ba80019fd54fcfc11160bd1053e8b8823`.
Private proof report SHA-256:
`f4b5876a82c3ac7ce8139be479d3c8824b01b30fce6c1f484af38904c4524605`.

Paired four-to-one-tap coefficient migration now also uses the tested isolated
copy helper, discarding replaced CPU snapshots before copying other fields.
Its24 pending-phase/controller/cable/fresh-reload cases pass in136.69 s,
including explicit no-execution and source-retention guards. This adopts the
measured copy path without claiming a newly measured whole-migration speedup.

### Bounded chunk admission

Packed event loading now validates numeric headers and aggregate token counts
without constructing Event objects that admission immediately discards. Sources,
flags, nonnegative counts, per-row upper bounds, exact token totals, compressed
stream boundaries and decoded-size bounds remain enforced before admission.
The bounded per-row count check makes the int64 sum safe from overflow. Actual
reads still reconstruct the same typed event/token values lazily.

An ABBA comparison loads the identical83,663,752-byte two-history file,
SHA-256 `8d0a185c920c86b3401ed98bd6f474ef49f6f589c07e8653f43727b685b614be`.
The original loader is pinned at`74f79d8`. Encoded bytes and tail containers
agree in each run. A separate complete reconstruction comparison checks all
24,296,097 input and626,215 host rows through both decoders outside timing.
Input and candidate source hashes remain unchanged.

| Loader order | Wall s | Process CPU s |
|---|---:|---:|
| pinned original | 29.286280 | 28.747299 |
| bounded admission | 0.686613 | 0.679193 |
| bounded admission | 0.697915 | 0.695570 |
| pinned original | 28.345445 | 28.018627 |

Imports, pinned-source preparation, GC and all equality checks are outside load
timing. This is contended local storage loading, without inference speedup,
FPS or resident-memory reduction claims. Private report SHA-256:
`7f1640a2e2bc792d5738f8cf4c4f53697e47cb375c21375ca08c076ecfbc42fe`.
The report retains base`84f3e7a` and the exact uncommitted candidate bytes.
All45 focused corruption/storage/snapshot/pending-peer continuation cases pass
in24.58 s; Ruff format/lint and whitespace checks pass.


## Clean phase-parallel comparison

Source`e3d96488f312a63ad5d7618deb20ab580ecc0f27` is checked byte-for-byte
against all21 runtime/oracle hashes in the isolated report. One task-owned AWS
c7a.2xlarge lease supplies8 logical CPUs/affinity8,16,371,769,344 bytes RAM,
AVX512, Python3.13.15 and torch2.15.0+cpu; GPU count is zero. The same emitted
DMG/1 MiB MBC3 phase-packet one-tap coefficient bank is used for both dispatches,
SHA-256`e10d66e72da5ae9211c7d58b1f81aa2eb518b6a104c28b4943fdb6b059615eef`.
No learned model, numeric replay, commercial assets or other owner jobs are on
this lease. Ordinary OS activity remains; load averages before/after are
1.000/.730/.363 and1.020/1.085/.757. There are two paired trials, not a variance
study. The second reverses dispatch order.

| Workload / trial | Serial wall s | Phase wall s | Serial process CPU s | Phase process CPU s |
|---|---:|---:|---:|---:|
| branch1024 / 0 | 8.195799 | 5.953483 | 8.195350 | 8.396641 |
| branch1024 / 1 | 8.274971 | 5.988995 | 8.273777 | 8.447010 |
| paired-striped-frame / 0 | 148.829064 | 105.460258 | 148.819487 | 146.790492 |
| paired-striped-frame / 1 | 148.301161 | 108.380962 | 148.290643 | 150.494079 |

Branch wall means8.235384647→5.971238983 s (27.492895% lower); process CPU
8.234563714→8.421825631 s (2.274096% higher). Frame wall means
148.565112581→106.920609845 s (28.031145% lower); process CPU
148.555065194→148.642285129 s (0.058712% higher). Do not compound these
percentages with earlier checkpoints or infer commercial FPS.

Every run is independently checked outside timing:74,792 completed CPU/access
records in total, exact canonical inputs/host/scheduler state, positions and all
numeric recurrent bits. Each of four paired frame runs completes one160×144
image per peer: all eight images equal the pinned independent C replay and
original formula. Each frame run checks[8,837,8,837] records with[78,235,78,235]
forwards; phase dispatch has22,122 parallel phase batches. Each branch run
checks[512,512] records with[4,400,4,400] forwards and1,280 phase batches.
No forward reduction is introduced.

Setup is separate. Compile/emit/compact/save wall times are10.734740/31.032021/
0.025504/1.150548 s (process CPU10.733985/31.029271/0.025506/1.150468 s).
Weight loading is1.547585 wall/1.547469 process CPU s; native compile/load is
0.844948/0.000864 s, whose process CPU excludes the child compiler. Per-pair
construction/ROM/seed costs4.149999793–4.744659134 wall seconds. Worker shutdown
and independent checks remain outside execution timing. Cumulative process peak
RSS is3,671,016 KiB; this is not a resident-memory reduction measurement.

Before timing,17 benchmark/actual-stock-HF tests pass in261.82 s, including
both bus-sampling profiles and serial/commit/phase dispatch. Private comparison
SHA-256`96dd29917d51768875266b0e60d6f3e10fe979dfa00ecd63808d1a8c49d80b90`;
preparation SHA-256`77084458adc8eed5bbb33a0839ac80f59dc8611830b62909f598565a266fff0d`.
Artifacts were collected and hashes checked before release. The exact task-owned
lease is released, ready=false, host absent and provisioningResourceMayExist=false.
Broker class usage increases1,138 seconds (approximately USD0.9483 at the
configured USD3/hour estimate); this is not an invoice. Reproduce with
`qwengameboy.parallel_benchmark --parallel-phases`, the same coefficient bank
and its reported fixed workloads/trials.

## Withdrawn generic qkv prefix screen

A private generic qkv prefix-sharing experiment over`e3d9648` tries two bounded
candidates. The first bulk tree ignores dirty-row locality; an incremental
revision evaluates only demanded prefix nodes with dependency generations.
Neither is adopted. The existing qualified output-projection prefix operator
is unchanged.

The incremental ABBA screen uses four original full-memory workloads, exact
same coefficients and candidate ABI with prefix caching off/on. Mean process
CPU changes are boundary17:+9.20%, store5:−1.02%, branch512:+4.14%,
halt512:−0.446%. The initial two-case screen gives branch:+0.795%,
HALT:−3.897%. These are contended bounded screens, not an isolated comparison
against the old executable or full-frame/FPS measurements. Each completed
CPU/access record and full numeric/input/phase/host state agrees; setup is
separate. They are not a broad ISA/stock-HF qualification of this rejected code.
Both production source files are restored exactly to`e3d9648`; patches/reports
remain private to explain the rejection without shipping optional complexity.
Initial report SHA-256`c05c683c816d20ff9c2daaf9edb8903f80638c90d01b55a8cd5517b210939a75`;
incremental SHA-256`8c86d7b47ed16c747f8528c37fd8e848176a7aed924d11ceadc3686ea93e4548`.


## Exact admitted-history equality

`PackedHistory.__eq__` has a positive fast path when both admitted histories
have the same width, identical immutable compressed bytes and exact tuple tails.
This implies the same rows without decoding them repeatedly. Alternate valid
encodings, changed payloads/tails or other sequence types retain the ordinary
exact row comparison. Load-time validation is unchanged. PackedEvents already
has its equivalent fast path.

A private ABBA benchmark extracts the original equality method from pinned
`e3d96488f312a63ad5d7618deb20ab580ecc0f27` and compares the same four integer
histories against independently allocated byte-identical payloads. Row counts
are2,538,416 /16,967,999 /2,512,657 /16,839,788 (widths29/2/29/2), totaling
38,858,860. Source snapshot SHA-256 is
`ce3b2ab895266f8bf25ec8dc1ac0e08e1cdac02c14bb81899e97ba1cfdfe89b2`.
Loading takes1.259530 wall/1.256031 process CPU s; loading, independent payload
allocation and full admission are all outside equality timing.

| Method in execution order | Wall s | Process CPU s |
|---|---:|---:|
| original decoded comparison | 30.990334 | 30.739663 |
| exact admitted byte/tail comparison | 0.004898 | 0.004827 |
| exact admitted byte/tail comparison | 0.004677 | 0.004668 |
| original decoded comparison | 32.227168 | 31.830435 |

Source and candidate hash guards pass. The local Darwin arm64 host has other
active task jobs; these are storage-verification measurements, without CPU
inference/FPS or residency-ratio claims. Cumulative process peak RSS is
1,624,113,152 bytes. Report SHA-256:
`ed4af9f99474fdbc953d66f55e9407f09a829eed25359b82b2ef8e7c2880aefd`.
The33 focused integer/event-history tests pass in3.91 s. Tests forbid decoding
on identical admitted chunks, exercise level9 versus level1 compression, detect
changed rows, and preserve empty/different-width equality semantics.


## Ordered coefficient locality

The native backend materializes stable per-row coefficient/column arrays for
projections with at least512 terms. Each row retains every original COO term
and its addition order; duplicates are not combined. Column adjacency still
selects dirty rows, and unchanged-row caching, zero skipping, double additions,
bf16 rounding and invalidation remain unchanged. Smaller matrices use the prior
indirect path. This is generic coefficient layout, without guest CPU operations,
new weights or changed serialized numeric state. Set the internal diagnostic
`NativeExecutor.use_ordered_rows=False` before constructing an executor to
compare the retained indirect operator. It is enabled by default after local
functional qualification.

On the same full-memory DMG/1 MiB MBC3 packet one-tap bank, this adds57,325,488
native coefficient bytes. These immutable derived arrays are rebuilt on binding;
checkpoint bytes and every recurrent bit are unchanged. The private first ABBA
screen compares the same candidate ABI with the new arrays disabled/enabled.
Mean process CPU seconds:

| Workload | Indirect | Ordered rows |
|---|---:|---:|
| boundary17 | 0.182283 | 0.156915 |
| store5 | 0.044397 | 0.037618 |
| branch512 | 3.293074 | 3.024631 |
| halt512 | 1.547805 | 1.505434 |

A subsequent final-candidate ABBA completes four full striped frames with the
same coefficients and original program. Every CPU/access record is independently
checked outside timing; each23,040-pixel image equals pinned C and the coordinate
formula. Canonical CPU/input/phase/host state, positions, next token and full
numeric hashes agree. Each run checks8,837 records and makes78,235 physical
forwards, without numeric replay.

| Frame run order | Wall s | Process CPU s | Construction/ROM/seed wall s |
|---|---:|---:|---:|
| indirect | 62.510775 | 61.680891 | 2.945133 |
| ordered | 57.663508 | 56.986146 | 1.890173 |
| ordered | 52.710402 | 52.555806 | 1.655220 |
| indirect | 52.862971 | 52.730566 | 1.758251 |

These local Darwin arm64 samples overlap scoped HF regression tests and the
original commercial jobs. The varying samples are a functional screen, without
a clean latency/FPS or old-executable claim. Setup and all independent checking
are outside steady execution. An isolated CPU-only comparison runs tests before
timing and is reported separately when complete.

Bounded screen SHA-256:
`db9d2144976969d19ecb866c2ad7a0d05c4053f52a23801ea55c40d285e2935b`;
full-frame report SHA-256:
`7f16f6117e7860af5dec04429f26c4bd3d4dcdbca0d60555c16e07b21afc54aa`.
Seven generic arithmetic cases pass in5.26 s;36 scoped native/one-tap/packet
cases pass in208.68 s; the ISA/merged-state selection passes17, skips one
inapplicable case and deselects three in126.80 s. Actual stock-HF recurrence,
all base/CB paths and combined-model state continuation remain qualified.


### Portable arithmetic edge qualification

The first isolated Linux run passes eight cases, including all base/CB paths
and actual stock-HF feedback/recurrent equality, but reports three generic
NaN edge-fixture failures before timing (3 failed/8 passed in141.67 s).
Both indirect and ordered matrix paths differ from the COO expression only in
a NaN sign; the unchanged decay helper differs only in the selected NaN operand
payload. The old`9ac3470` kernel plus its original tests reproduces both existing
fixture failures in1.96 s through single-Matrix/Decay diagnostic wrappers. This
control does not run a whole model across different native ABIs.

The repaired fixtures compare every non-NaN bit, including signed zeros and
infinities, and the entire NaN mask. Additional direct cache-hit checks require
the cached executable's own NaN bits to stay unchanged. Eighty initial finite
mutation steps strengthen cancellation/duplicate-row coverage before exceptional
inputs. The three affected local cases pass in2.74 s. No production arithmetic,
CPU trace tolerance, exact finite-state comparison or stock-HF gate is relaxed.
Only the failed Linux surfaces are rerun:all three pass in2.67 s. The prior
eight passing ISA/HF/arithmetic cases are retained. A private driver missing-import
error occurs before timing and is corrected; failed preparation is not reported
as a successful benchmark.

### Clean ordered-row comparison

After qualification, one dedicated CPU-only `m7a.large` lease runs the same
DMG/1 MiB MBC3 phase-packet one-tap coefficients and five original programs,
with ordered coefficient copies disabled/enabled/enabled/disabled. Both paths
use the candidate ABI; this measures the row layout, not an old executable.
All independent CPU/access, pixel and complete-state checks are outside timing.
No other test or inference runs overlap timing on this lease; ordinary OS
activity remains. Local commercial workers continue on their original host.

| Identical workload | Indirect mean CPU s | Ordered mean CPU s | CPU reduction |
|---|---:|---:|---:|
| Boundary /17 records | 0.200797 | 0.187639 | 6.55% |
| Store/load /5 records | 0.049101 | 0.046799 | 4.69% |
| Branch /512 records | 3.834682 | 3.644471 | 4.96% |
| HALT /512 records | 1.955913 | 1.938279 | 0.90% |
| Full striped frame /8,837 records | 69.328745 | 65.141033 | 6.040369% |

Mean full-frame wall time falls69.337618→65.149533 s. The four actual frame
samples preserve the ABBA order:

| Layout | Wall s | Process CPU s |
|---|---:|---:|
| indirect | 67.880179 | 67.871498 |
| ordered | 65.692768 | 65.683935 |
| ordered | 64.606297 | 64.598130 |
| indirect | 70.795056 | 70.785991 |

All39,532 completed records pass independent CPU and access-clock checking.
Every pixel in each of four160×144 images matches pinned C and the coordinate
formula. CPU/input/phase/host histories, positions, next token and full numeric
hashes agree. Per-run physical forwards are191/50/4,400/3,098/78,235 for the five
workloads in table order, unchanged by layout; numeric replay is disabled.
Ordered copies add57,325,488 native coefficient bytes.

Setup wall/process CPU seconds are: compile10.809553/10.808504,
emit30.632126/30.627294, compact0.025859/0.025229,
save1.139952/1.119391, and load1.371377/1.371260. Native compile/load costs
0.861885 wall/0.000792 parent-process CPU; the compiler child's CPU is excluded
from that parent figure. Per-run construction, ROM installation and seeding cost
2.072632–2.488862 wall and2.072294–2.482937 process CPU seconds, outside steady
execution. Peak RSS is2,981,600 KiB. Python3.13.15, Torch2.15.0+cpu,
Linux x86-64/AVX512, two available vCPUs,8,106,946,560 RAM bytes and no GPU are
observed; Torch/OMP/BLAS threads are one. Load averages before/after are
[0.639,0.463,0.252]/[1.000,0.841,0.498]. These are two pairs, without a variance,
commercial FPS, merged-model or compounded-optimization claim.

The41 runtime/oracle source hashes match published`e5824986`; the later test
repair changes no runtime bytes. Coefficient SHA-256 remains
`e10d66e72da5ae9211c7d58b1f81aa2eb518b6a104c28b4943fdb6b059615eef`.
Private comparison SHA-256:
`2c7724c69785fed5c481ac2eb37ca9f038bfaab3dc6e2530fb8a95b0d72a02d1`;
preparation SHA-256:
`4845a8b25b53a31103ab08c22f6c269a50bc97792446688950766114a86df7c5`.
The source-bound driver and raw reports are retained privately.

The task-owned tiny lease was bounded to30 minutes/10 minutes idle and is now
released, with no host or possible provisioning resource. The broker's class
runtime sample increases8,066→8,935 seconds after warmup:869 seconds, roughly
USD0.7242 at its configured USD3/hour estimate. The sample starts after lease
warmup, so this is a post-warmup increment, not total lease billing or a provider
invoice. All synced files were inspected source/docs/licensed homebrew-oracle
inputs; no commercial cartridge, save, image, receipt or learned weights synced.
## Rejected forward-arena sizing screen

A temporary candidate reduces the full-memory forward arena from221,312 to
88,704 bytes by sizing GDN scratch to one128-wide head and MLP scratch to the
largest downstream input width. It removes unused logits storage and leaves
all float operations, accumulation order and recurrent state unchanged. The
separate129,024-byte reduction allocation is unchanged. This is allocation
capacity, not measured peak residency or an inference improvement.

Two native C executables, with the same DMG/1 MiB MBC3 packet one-tap bank and
five original programs, complete an ABBA comparison. All39,532 CPU/access
records, full numeric bits, CPU/input/phase/host histories, positions and next
tokens match. Each of four complete160×144 images matches independent C and
the coordinate formula. Checks and setup are outside steady timing; numeric
replay is disabled. Existing local commercial jobs continue, so these are
contended screening measurements, not isolated latency or game FPS.

| Workload | Original mean CPU s | Candidate mean CPU s |
|---|---:|---:|
| boundary17 | 0.189337 | 0.198829 |
| store5 | 0.047113 | 0.047658 |
| branch512 | 3.811962 | 3.885455 |
| halt512 | 2.102788 | 2.049672 |
| striped-frame | 68.528804 | 67.113870 |

Full-frame CPU runs in order are69.453702,69.465690,64.762050 and67.603907 s;
wall runs are71.012667,72.546399,66.924235 and76.624126 s. Construction/ROM/seed
wall time ranges1.842499–2.284869 s. Weight loading takes1.187048 s; native
compile/load takes1.246798 and0.843861 s, separately. Parent compile CPU omits
the compiler child and is not a total setup CPU claim.

Three workloads regress, and the frame pairs do not establish a consistent
gain. The candidate is withdrawn; no production allocation change is adopted.
The private report SHA-256 is
`93358b4272557cf40dc9429e5ac5766d29c1410f970fa8ca2c3d4a62eb7fc52e`,
with both source hashes and the retained candidate patch. No new lease is used.
## Withdrawn owned reduction workspace spike

The temporary `NativeExecutor.use_reduction_workspace` option kept four derived
reduction buffers per executor. Only the integer leaf map was reusable: every
forward dirtied every used tree node, recomputed initial squares and reset the
normalization metadata. Float reductions and addition order stayed unchanged.
Binding owned the arrays; restore rebuilt them. No workspace result entered a
snapshot or write journal. This was per-executor scratch, without CPU operations.
The tested code remains in checkpoint`7750380`; the isolated result below
withdraws the option and restores the prior runtime byte for byte.

The full-memory candidate retained129,024 derived bytes per executor instead of four
temporary allocations and a rebuilt7,168-entry leaf map on every physical call.
The previously rejected forward-arena change remains withdrawn. Workspace reuse
was disabled by default during qualification and is now removed.

Six initial reduction/poison cases pass in8.89 s. A broader enabled selection
passes31 tests in191.95 s, with one expected vector-only case skipped for the
token fixture. It covers stock HF, native/NumPy, journals, merged routing,
selective int8 and fresh continuation. Sixteen enabled two-peer serial/parallel
cable and disk-replay cases pass in169.91 s. Poisoning old float results and
dirty flags before every tested call cannot change execution; rebind rebuilds
the leaf map. Ruff, format and diff checks pass.

The first local ABBA screen compares the published original C executable with
the candidate and the same full-memory packet one-tap coefficients/programs.
All39,532 CPU/access records, numeric bits, histories, positions and next tokens
match. Four complete images equal independent C and the coordinate formula.
Setup and checking are excluded from steady timing; no numeric replay is used.

| Workload | Original mean CPU s | Workspace mean CPU s |
|---|---:|---:|
| boundary17 | 0.171484 | 0.146083 |
| store5 | 0.040183 | 0.042408 |
| branch512 | 3.111073 | 3.010567 |
| halt512 | 1.533108 | 1.322337 |
| striped-frame | 56.278370 | 50.366124 |

The four frame CPU runs are55.563686,48.236074,52.496174 and56.993053 s;
wall runs are56.648532,48.721685,53.022724 and57.989845 s. Construction/ROM/seed
wall time ranges1.431652–1.959110 s. Existing commercial workers remain active;
this is a promising contended screen, not isolated throughput or game FPS.
The private comparison SHA-256 is
`c024f1098b499bdfa035e7f98139dcf05cdab986a10aaba2ac02dc66fde80eeb`.
It binds both C sources, the Python ABI, driver and exact coefficient file.

### Isolated result and withdrawal

A dedicated CPU-only`m7a.large` lease with two vCPUs/8 GiB regenerates the same
`e10d66e…` full-memory coefficients. Twenty ABBA runs complete39,532 independent
CPU/access checks and four complete original images. All CPU/input/phase/host
states, numeric bits, positions and next tokens agree; every image matches C
and the coordinate formula. No numeric replay or learned bank is used. Checks
and setup stay outside timing; no tests overlap inference on this lease.

| Workload | Original mean CPU s | Workspace mean CPU s |
|---|---:|---:|
| boundary17 | 0.187243 | 0.192555 |
| store5 | 0.046986 | 0.046960 |
| branch512 | 3.611310 | 3.626375 |
| halt512 | 1.930983 | 1.916612 |
| striped-frame | 65.762867 | 65.799749 |

Frame CPU runs are66.217291,66.213282,65.386217 and65.308444 s; wall runs are
66.226333,66.222482,65.394762 and65.317206 s. Mean frame time is effectively
unchanged. The positive contended local screen does not establish a portable
gain. The option, native ABI addition and experiment-only test are withdrawn;
the previously published runtime is restored exactly. Existing jobs are intact.

Setup wall/CPU seconds are10.737441/10.736150 compilation,
31.132408/31.128406 emission,0.025466/0.025468 compaction,
2.654074/1.121669 save and1.370991/1.370911 load. Original/candidate native
compile/load wall times are0.863458/0.874926 s; their parent CPU excludes the
compiler child. Peak process RSS is2,939,500 KiB. The receipt records Python
3.13.15, CPU-only torch2.15.0, NumPy2.5.4 and single-thread tensor setup.

The first Linux functional batch finishes12 native/journal cases, then the
dense expanded-stock fixture is killed by the kernel OOM path at7,319,380 KiB
anonymous RSS on a7,731 MiB/no-swap host. It is not retried unchanged. A fresh
bounded selection instead passes19 cases with one expected skip in108.30 s:
actual stock four/one-tap logits/execution, merged/int8 continuation and poisoned
scratch. The expanded-stock Darwin result remains passed; no expanded-stock
Linux pass is claimed. This is a test-capacity limit, not failed numeric equality.

All45 source/oracle/dependency hashes match checkpoint`7750380`; the original C
hash matches`c82e2bf`. Private comparison/preparation SHA-256:
`c13bd1eb5aa0c099bc710806041aa003c2938ed2410e7f31adb21ee36ace8585` /
`4943f8d24b858a8ca8fcfb16b78209fa92d826703f63f6be198d9143391a316d`.
Only283 inspected code/docs/license files were synced. Commercial inputs,
learned checkpoints and machine receipts stayed local. The exact task lease
is released after collecting and verifying both JSON reports.

## Withdrawn identity-layer reuse

An opt-in generic operator cache can omit a layer only when all its work is
proved bit-inert: settled convolution histories, a bit-fixed recurrent transition,
zero attention/MLP residual producers, valid projection caches, identical raw
consumed columns and the identical RMS inverse. The incoming residual must
already be rounded, finite and free of negative zero. Neither guest opcodes nor
addresses enter this decision. Derived per-executor cache state is excluded
from snapshots and numeric journals and invalidated on restore or numeric rewind.
The option stayed disabled by default and is withdrawn after the isolated
regression below. Its implementation remains available at checkpoint `aafca70`.

A positive-hit test compares every numeric bit to NumPy and the original native
path through restore and external history mutation, passing in 6.41 s. Seventeen
enabled native/journal/reduction cases pass in 18.30 s. Expanded stock HF,
actual one-tap stock HF and merged/int8/disk continuation coverage passes 29
cases with four expected token/vector configuration skips in 333.33 s.
The matched local ABBA screen uses the same full-memory E10 one-tap phase-packet bank and five original
homebrew workloads as the allocation screens. All 39,532 CPU/access records,
canonical/numeric states, host state, phases, positions and next tokens agree
across separate original/candidate C executables. Four complete images match
the independent C renderer and coordinate formula. Independent checking runs
outside steady execution timing; numeric replay is disabled.

| Workload | Original mean CPU s | Reuse mean CPU s |
|---|---:|---:|
| boundary17 | 0.183064 | 0.174312 |
| store5 | 0.045651 | 0.043967 |
| branch512 | 3.451445 | 3.388149 |
| halt512 | 1.844692 | 1.784745 |
| complete striped frame | 61.796882 | 60.839434 |

Frame wall means are 63.850772→63.799872 s. CPU times in actual ABBA order are
64.898115, 61.515539, 60.163329, 58.695650 s: one paired comparison improves,
the reverse pair regresses. The approximately 1.5% mean CPU difference is not
a demonstrated portable gain under the existing commercial-job contention.
Candidate frame runs each use 1,457,460 proved identity reuses. Mean frame setup
CPU is 1.640111→1.773045 s. Loading costs 1.164833 wall/1.143039 parent CPU s;
original/candidate native compilation/loading costs 0.826043/0.834189 wall s.
Compiler-child CPU is excluded from parent CPU accounting. No game-FPS claim
or default enablement follows from this screen.

Private report SHA-256:
`1e21429d1e045a2f1a8a217d70652546b10c6209795a742472e6b9d149e64d75`.
Candidate C SHA-256:
`e7ee8115e1b08d3dcce5e5a838864e37499df5b69136998baaae48456aeec95d`.
The original C is byte-identical to the published `907dbe6` kernel. The driver,
source and coefficient hashes remain bound in the private report; commercial
assets and generated model checkpoints remain outside Git.

### Isolated regression

The dedicated 2-vCPU/8 GiB CPU-only box completes 40 runs in balanced
ABBA/BAAB order. Execution has affinity to one CPU and Torch uses one thread.
All 79,064 CPU/access checks, canonical/numeric states, phases, host state and
eight original complete C/formula images agree. Each workload has four runs
per executable; checking and setup stay outside steady timing.

| Workload | Original mean CPU s | Whole-layer reuse CPU s |
|---|---:|---:|
| boundary17 | 0.192456 | 0.199682 |
| store5 | 0.048512 | 0.049442 |
| branch512 | 3.740319 | 3.936777 |
| halt512 | 1.954975 | 1.950230 |
| complete striped frame | 67.565043 | 70.115078 |

Frame wall means are 67.575606→70.125839 s. This is a regression, not an
acceleration. The whole-layer option is removed; the separately profiled MLP
input cache does not omit recurrent transitions or residual updates.

Compile/emit/compact/save wall costs are 10.815700/31.260035/0.025401/2.660742 s;
loading costs 1.401196 s. Original/candidate native compilation and loading
costs 0.866671/0.835585 wall s, excluding compiler-child CPU from parent CPU
accounting. Peak RSS is 2,997,052 KiB. Python 3.13.15, Torch 2.15.0+cpu, one
thread and zero GPUs are observed. Before timing, 36 enabled Linux
native/journal/reduction, positive-hit, bounded actual stock and merged/int8
cases pass with one expected skip in 130.28 s. The known expanded-stock Linux
OOM fixture is not retried on this 8 GiB box; the Darwin pass remains separate.

All 45 source/oracle/dependency hashes match actual source checkpoint `aafca70`.
Both collected JSON reports and the private executed driver are hash-verified;
the exact E10 coefficient bank is regenerated without commercial inputs.
Comparison/preparation SHA-256:
`5bb95c9f83c1e5fcb6faf4f09c2b8a52e1ad8e6c076c2b9a1b424df4146e93de` /
`3b437a883b84f7ba2d2768b9fde6f5ef0ec959cc8ac9521e2d595c68be71d879`.
The exact task-owned lease is released and independently confirmed unready.
Post-warmup class runtime increases 1,168 s; the rounded reported class estimate
increases $0.98. This excludes preceding warmup and is not a total invoice.

## MLP input projection reuse

The cache reuses only the MLP normalization and two input
projections. It requires an already valid RMS inverse with identical bits,
identical raw consumed columns, valid gate/up projection caches and a rounded,
finite residual without negative zero. Every hidden coordinate still contributes
to any needed RMS reduction. The recurrent path, output projection logic and
residual additions retain their existing execution. No whole layer is skipped.
The cache is owned by one executor, excluded from durable/numeric state and
invalidated on restore or numeric rewind. It contains no guest-state inspection.

A read-only 128-record paired profile motivates the narrower scope: 110,562 and
110,549 prospective MLP hits in 126,896 entries per peer, versus approximately
13,468 attention-projection opportunities. The observer changes no arithmetic;
these counts alone establish no gain. Its private report SHA-256 is
`bd2352a6bc673ef144ac1a34796e40bf6f2438d9e51bebe9084192256f0d751f`.

The final implementation's positive-hit NumPy/original-native/rewind test passes
in 4.97 s. Enabled native/journal/reduction, expanded stock HF, actual one-tap
stock HF and merged/int8/disk continuation coverage passes 46 cases with four
expected protocol-configuration skips in 331.78 s.

The final-source ABBA screen uses the same E10 full-memory one-tap phase-packet
bank and five original programs. Two separate C executables match all 39,532
independent CPU/access checks, canonical/numeric state, host state, phase/input
traces, positions and next tokens. Four complete images match the original
coordinate formula and independent C renderer. Checking stays outside steady
timing, and numeric replay is disabled. The original executable is the published
`aafca70` C kernel with its whole-layer option disabled.

| Workload | Original mean CPU s | MLP reuse CPU s |
|---|---:|---:|
| boundary17 | 0.124519 | 0.122841 |
| store5 | 0.032119 | 0.031458 |
| branch512 | 2.471526 | 2.371589 |
| halt512 | 1.285816 | 1.150601 |
| complete striped frame | 44.840655 | 41.485833 |

Actual frame CPU times in ABBA order are 45.545908, 42.081882, 40.889784 and
44.135402 s. Both pairs improve locally. Frame wall means are
45.111598→41.601593 s; setup CPU means are separately 1.326425→1.353103 s.
Loading takes 0.832559 wall/0.830598 CPU s; native original/candidate compilation
and loading take 0.955690/1.225865 wall s. Parent CPU excludes compiler-child
work. The approximately 7.5% mean steady CPU reduction is a contended local
result, without isolated latency or game-FPS claims. The option stayed off by
default for that screen; the isolated qualification below permits adoption.

Final-source private comparison SHA-256:
`2bdfdecfa21827164278e44b75f3e1904b921468f8b027d7bb380956a9add070`.
Actual candidate C/Python SHA-256:
`c1b6573bb239a1c436f792b81dcfd49a6e6032645a321b22af947891df047c51` /
`3fa4873bf24f3492e340c85b4884b9c356c806b7eb986f1eec3adf62f24f9960`.
An earlier private prototype independently passes the same records/images with
49.754028→46.155308 mean frame CPU s; it is a separate source/timing sample,
not pooled into the final-source measurement.

### Isolated qualification and default adoption

The unchanged `935a67f` C implementation is qualified on a dedicated smallest
2-vCPU/8 GiB CPU-only lease. Eight balanced ABBA/BAAB rounds run the same five
full-memory programs, with affinity to one CPU and Torch using one thread.
Setup and every independent check are outside steady timing. All 79,064
retirements/access schedules, canonical/numeric states, phases, host state and
eight complete independent C/formula images agree. Numeric replay is disabled.

| Workload | Original mean CPU s | MLP reuse CPU s |
|---|---:|---:|
| boundary17 | 0.191318 | 0.187332 |
| store5 | 0.047226 | 0.045683 |
| branch512 | 3.679470 | 3.489668 |
| halt512 | 1.950868 | 1.735045 |
| complete striped frame | 66.218326 | 62.317357 |

Frame CPU decreases 5.89%; wall means are 66.227142→62.325817 s. All four
adjacent frame pairs improve. Frame CPU sequence is 65.810443, 62.704750,
62.965574, 65.403367, 61.384136, 67.115886, 66.543608, 62.214967 s. Each candidate
frame records 12,477,009 cache hits and unchanged 78,235 physical forwards.
Frame setup CPU means are separately 2.169871→2.191706 s. This is a bounded
standalone full-memory homebrew comparison, not commercial or merged game FPS;
its ratio is not compounded with earlier comparisons.

Compile/emit/compact/save wall costs are 10.694490/30.992491/0.025588/2.456706 s.
Loading takes 1.404746 wall/1.404539 CPU s. Original/candidate native compilation
and loading take 0.877766/0.878269 wall s; parent CPU excludes compiler-child
work. Peak RSS is 3,001,664 KiB. Python 3.13.15, Torch 2.15.0+cpu, one thread
and zero GPUs are observed. Before timing, 36 enabled bounded Linux cases pass
with one expected skip in 130.11 s. The previously diagnosed expanded-stock
8 GiB OOM fixture is not retried; its separate Darwin pass remains recorded.

All 45 source/oracle/dependency hashes match `935a67f`; both reports and the
executed private driver are hash-verified. The identical E10 coefficient bank
is regenerated from original homebrew, without commercial inputs. Private
comparison/preparation SHA-256:
`674118dfc0d8a0ce42e9d8130ba24ed4e528f918934883d186d80b18d6266129` /
`eafcf7e0a689c70a516dc4da8889c7a6e32550c63289f41a0d83ff411add4224`.

The actual frozen merged/int8 proof additionally checks 17,632 CPU records,
all final pixels, stock greedy choices and fresh continuation with positive
hits. Twenty enabled parallel phase/HALT/failure-recovery cases pass in 45.62 s.
A separate paired clone checks 128 new records per variant and every numeric
bit against the disabled baseline. Its two caches observe 110,562/110,549 hits;
each peer's used-column/previous arrays occupy 491,376 bytes, plus small cache
structs. The instrumented local counters establish no performance ratio.
Private paired-profile SHA-256:
`4ec40facd250649731efb2fffc6a5a5bf8a852311fe46f6ae777a3adc32d7615`.

This evidence permits enabling `NativeExecutor.use_mlp_reuse` by default. The
kernel and arithmetic stay unchanged from measured source `935a67f`; callers
can explicitly disable this derived cache. Existing running commercial workers
retain their original loaded runtimes.

After the default switch, 21 focused native/journal/positive-hit/parallel-phase
cases pass in 29.44 s; Ruff and formatting pass. The exact task-owned lease is
released and independently confirmed unready after collecting both reports.
Post-warmup class runtime increases 1,110 s and the rounded reported class
estimate increases $0.93. This excludes the period before that usage sample and
is not a total invoice. No commercial or learned assets were synced.

### Prospective projection-tuple reuse

Read-only observers execute every original operation on a fixed checked paired
clone. At 128 new records, matrices with 1..64 consumed columns and more than
10,000 coefficients already repeat the previous QKV tuple 96.55% of the time;
32-entry LRU reaches 98.74%. The small extra opportunity does not justify an
output cache for that group. A distinct 1..512-column sample covers 161 QKV
matrices per peer: previous-tuple hit rate is 28.15%, versus 41.32/41.47% at
eight entries and 48.44/48.60% at 32. One dense output slot across the admitted
QKV matrices occupies 5,275,648 bytes per peer, before keys and cache metadata.

These are prospective numeric-input counts, not an implemented cache or a
performance result. They inspect no opcode, address or game state. Both samples
independently check 128 new CPU/access records without bypassing arithmetic;
all 37 runtime-source hashes match `2110d2c`. No live continuation is changed.
Private narrow/wide report SHA-256:
`1f68328f68b11201766613a65a7e467a6efff758c299dc2c53eb18919921c6d5` /
`e70d2801f7011a7ef9db7a373cec3a96aae5ea02e83166f5e27132406a2a2bda`.

## Opt-in ordered projection-row batches

The row-batching option was initially disabled by default; qualified default
adoption is recorded below. It groups only rows
with identical complete ordered column sequences. Different rows occupy SIMD
lanes, while each row retains the original ordered double additions, duplicate
columns, zero-input skip and bf16 boundary. There is no column reduction
reordering, contraction, opcode dispatch or architectural-state inspection.
Executor-owned immutable metadata is excluded from snapshots and rebuilt on
restore; the E10 coefficients remain unchanged. Clang confirms two-wide row
vectorization with floating-point contraction disabled.

Static analysis finds 53.68% of the large QKV matrices' coefficients and all
large Z coefficients in groups of at least four matching rows. This establishes
an implementation opportunity, not a speedup. Private static-report SHA-256:
`3ea6dafc0a8598de960e4175a2181038d0e94a5256c70c0b898ebf447ede5714`.

An initial enabled selection passes 47 cases with one expected skip in 147.74 s.
The first full-memory ABBA screen matches all 39,532 independent CPU/access
checks, canonical/numeric states and four complete C/formula images. Frame CPU
means are 40.751865→39.135144 s, but boundary/HALT means regress, so adoption is
not justified. The exact measured first kernel is retained privately. Report:
`e90d6ceddf43ac4e8246c07662af127404bd02320e8c3d7bf9c00252bc43ea5a`.

A separate scalar path moves the null-batch check outside the dirty-row loop.
Its pre-inlining selection passes 47 cases with one skip in 158.72 s. Explicit
row-helper inlining is verified at both call sites. The final source passes
three NumPy/raw projection cases in 6.12 s, including cancellation, duplicate
columns, signed zero, subnormals, infinities/NaNs and partial updates, plus 13
native/journal/actual one-tap stock HF cases in 91.50 s.

The refined ABBA screen again matches all 39,532 records, full numeric state
and four independent images. Both executables use the qualified default MLP
cache, without numeric replay. The original `52b1f1d` C receives only an unused
pointer after `Matrix.ordered_values` to match the new ABI; its arithmetic is
unchanged. Actual original/adapted baseline SHA-256:
`c1b6573bb239a1c436f792b81dcfd49a6e6032645a321b22af947891df047c51` /
`c7c19629c06c7c40b749ae08c6e1d6ce705d82f2a65029c71b210bd64aecf558`.

| Workload | Original mean CPU s | Row batching CPU s |
|---|---:|---:|
| boundary17 | 0.144328 | 0.149299 |
| store5 | 0.036342 | 0.033371 |
| branch512 | 2.776446 | 2.874868 |
| halt512 | 1.365447 | 1.760044 |
| complete striped frame | 53.115366 | 49.389492 |

Frame wall means are 53.854590→49.979927 s; separate setup CPU means are
1.530743→2.335121 s. Frame CPU sequence is 48.389000, 46.333778, 52.445205,
57.841731 s: the substantial baseline drift and small-program regressions
prevent a portable conclusion. Candidate frame metadata arrays occupy
32,077,344 bytes plus small structs, with 16,451,204 batch calls per frame.
Loading costs 0.779171 wall/0.778427 CPU s; baseline/candidate native compilation
and loading cost 1.009377/0.806729 wall s, excluding compiler-child CPU.

The local screen runs after qualification; an earlier accidentally overlapping
attempt is discarded without using its timings. These are contended local
measurements, not isolated latency, merged performance or game FPS. A bounded
smallest-class CPU-only comparison will decide whether to retain this option.
Refined private report SHA-256:
`e95be6c8e92f88c6bfe1f111f8c210988da432b0f7a24ee67c5ea9082997abeb`.
Final C/Python SHA-256:
`a456607cc2176af01c5ae29d748aef1a8580b7e05034f0e8db227656c674c4ab` /
`c13b80d06c1ef0923ed5ef686ef270f65386d920fc956c59b514f8e5b8d9c4ae`.

### Isolated row-batching comparison

The same E10 full-memory bank is regenerated byte-identically on a dedicated
AWS tiny m7a.large task lease (two vCPUs, 8 GiB, observed GPU count zero).
One Torch thread is pinned to one CPU. Functional qualification finishes
first: 47 passes, one expected skip, 188.98 s. Both executables use the
qualified MLP cache. The original `52b1f1d` C has only the ABI padding described
above; candidate sources are frozen at `47ef92c`. All 45 recorded source
hashes match that exact Git commit.

Two balanced ABBA/BAAB blocks give 40 runs, 79,064 independently checked
CPU/access records and eight complete C/formula-checked images. Every variant
matches CPU/input/phase/host state, numeric-state digest, position and token.
Setup, independent checking and hashing are outside steady-state timing.
No numeric replay or opcode interpreter executes the workload.

| Workload | MLP-cache baseline CPU s | Row batches CPU s |
|---|---:|---:|
| boundary17 | 0.186992 | 0.171285 |
| store5 | 0.045421 | 0.041737 |
| branch512 | 3.385520 | 3.241104 |
| halt512 | 1.738257 | 1.748852 |
| striped-frame | 62.007713 | 59.505981 |

The frame CPU reduction is 4.03455%; all four matched frame pairs improve.
Frame CPU sequence: 62.535161, 59.927978, 59.168780, 61.869592, 59.303033,
61.594002, 62.032097, 59.624134 s. Wall means are
62.015014→59.514093 s. HALT's mean rises 0.60955%, with two paired increases
and two decreases. This is a workload tradeoff, not a universal gain.

Separate frame setup CPU means are 2.217628→3.123721 s.
Candidate metadata arrays add 32,077,344 bytes plus small structs and execute
16,451,204 batch calls per frame. Bank loading costs 1.410467 wall/1.410290 CPU
s. Compiler/emission/compaction/save wall costs are
10.669150/31.115731/0.025258/2.652982 s; baseline/candidate native build/load
costs are 0.899070/0.914136 wall s, with compiler-child CPU excluded from the
parent counter. Peak RSS is 3,009,296 KiB; Python 3.13.15, Torch 2.15.0+cpu.

Only 286 source/configuration/license files are synced. No commercial assets,
private receipts or learned weights enter the lease. Warmup costs 43.438 s.
The benchmark program succeeds, but artifact collection fails with SSH exit
255 (wrapper exit 7). A separate read-only run on that same lease recovers
only the two JSON reports; both match the advertised hashes. The lease is
then released and independently confirmed unready. Final usage retrieval
returns Service Unavailable; the private receipt retains the observed
post-warmup class baseline and records that precise cost-reporting gap.

Row batching remains opt-in pending actual frozen merged-model and paired
continuation checks. This result does not establish commercial or merged FPS
and is not added to earlier speedup percentages from other leases.
Private comparison/preparation SHA-256:
`4afbd4f12692e50af853ab6239aa8a2ea09a2770086f6bda18113b9c7154bc2f` /
`5ddba23e69055e2fca6c7b925a31d0d10f385ffe441a118e576ac2a3a78bc001`.
Driver SHA-256:
`f07ece3176c80fb5154351e242fe358c24d813db2a4704ca8999f6d6dad2e6a6`.

### Qualified row-batching default

The actual pinned Qwen3.5-0.8B merged regression enables row batches explicitly
on source `21b81b5`. Two learned RIGHT actions generate two complete original
homebrew frames and return observations to the preserved language cache.
Every one of 17,632 CPU/access records matches independent replay; all 23,040
final pixels match C and the coordinate formula. Safe disk and fresh combined
loader continuation match language logits, every CPU numeric bit and host state.
All 16 runtime hashes verify. The unchanged quantized language comparison
retains 28/28 greedy choices, maximum logit error 1.765625: it remains lossy
relative to frozen unquantized HF. There is no numeric CPU replay.

The byte-identical combined bundle, final image and CPU trace match the prior
qualified MLP-cache proof. A read-only snapshot observer sees 32,721,781 row
batch calls, without changing returned snapshots. Private merged proof:
`da3bb9f616d16a4c720bc62b5cb35f8275711d15023c602dc9a0e702e619d5bd`.
A separate paired clone checks 128 new records per variant: all CPU numeric
bits, retired/input/phase traces, controller, host and cable states agree.
Peers record 215,750/215,998 batch calls and 32,077,344 metadata bytes each.
All 37 runtime hashes verify; live jobs remain unchanged. Paired proof:
`5e85253ff288f0a6a303d70db7882054109b4ae25cc2fe16bee9922189b08d83`.

New executors now enable row batching by default; 24 relevant default/native,
journal, row, MLP and parallel-phase cases pass in 36.61 s. Existing loaded
workers keep their own code. Set `NativeExecutor.use_row_batches = False`
before construction to select scalar rows when setup cost, metadata memory
or the small measured HALT tradeoff matters more than sustained frame latency.
No coefficient, serialized-state or checkpoint schema changes.

After the transient final usage failure, the same endpoint recovers: the
released lease's post-warmup class delta is 1,144 runtime seconds and a rounded
$0.95 estimate. This excludes allocation/startup before that sample and is
not a total invoice. Released/unready state was independently verified once.

The local merged run also identifies the next latency target: learned prefills
cost 156.424111/149.236284 wall seconds (155.816095/146.733410 CPU), while
its actual CPU frames cost 42.098510/45.477593 wall seconds. These are
contended functional costs, not an isolated row-batching comparison. The
learned-language path remains separate from the exact emitted SM83 circuit.

## Exact bounded learned-integer products

A separate opt-in learned-language optimization targets the measured prefill
bottleneck. It does not change emitted SM83 coefficients, execution, recurrence,
quantization, learned parameters or checkpoint layout. W8/A8 operands remain
int8; scales, rounding and output dtype retain their original order. Only
large CPU learned projections (both dimensions at least 512) can select it.
The ordinary integer kernel remains the default pending actual-model proof.

At most 1,024 full-range int8 products have absolute sum at most
`1024 * 128**2 == 2**24`. IEEE FP32 products and partial sums are therefore
exact integers in any addition order. Each FP32 GEMM chunk is converted to
int32; chunks accumulate under the existing 131,071-feature overflow guard.
Temporary block conversions add no persistent FP32 weight copy. This requires
the qualified CPU IEEE arithmetic path; reduced-precision/GPU GEMM is outside
the scope.

A local ABBA screen uses two actual frozen quantized Qwen MLP matrices from
the byte-identical combined bundle. All products match the original kernel;
selected rows also match int64 dot products. Casts and allocation are timed.
For 582 rows, gate CPU means are 1.660595→0.005111 s and down projection means
2.933976→0.007147 s. Rows 1/8/32/128 also improve in that screen. These are
contended macOS arm64 operator measurements, not end-to-end speedups or
portable claims. Private report SHA-256:
`8769f2ff9fb7288cf03e9cc42e5e53d36b6e99b560ad28b49aa5b78c1755d467`.

Forty-five focused cases pass in 40.11 s. They cover full-range int64 equality
at chunk/overflow boundaries, cancellation, noncontiguous inputs, invalid
shapes/dtypes, bf16/fp32 projection bit parity with bias, unchanged parameters,
and an actual mixed-attention Qwen model's cached logits, generated CPU
state and safe disk continuation. The positive projection tests reject any
accidental use of the original integer kernel. The pinned 0.8B proof is next;
no learned-model latency reduction is claimed from these operator results.

### Actual frozen learned-product regression and precision boundary

The same pinned 0.8B merged proof runs with the option explicitly enabled on
source `12bf95c`: two learned RIGHT actions, 17,632 independently replayed
CPU/access records, all C/formula pixels and exact disk/fresh-loader continuation.
All language token segments, the generated CPU trace, final frame and combined
checkpoint match the original integer-kernel proof. All 16 runtime hashes
verify; 2,232 bounded learned products execute. The lossy int8/unquantized
comparison remains 28/28 greedy choices with maximum error 1.765625.
Private report SHA-256:
`60969b51e7706854cb887bf87ef925c80ade175f1a6344eaed3de3b17690b658`.

Its learned prefill costs 13.181865/16.339340 wall seconds versus the earlier
156.424111/149.236284 s on the same fixed language segments. CPU-frame costs
vary under the protected local commercial jobs; these are functional costs,
not an isolated end-to-end comparison. A matched resident-model ABBA prompt
comparison is next, with setup and bitwise cache/logit checking outside timing.

A new outer CPU-bf16-autocast regression initially fails: dtype conversion alone
does not prevent autocast from reducing GEMM precision. The helper now disables
CPU autocast locally, preserving the caller's context, and requires highest
FP32 matmul precision. Reduced-precision callers retain the original integer
dispatch. Fifty-seven arithmetic/projection and mixed-Qwen continuation cases
pass in 12.33 s, including the new autocast and fallback regressions. The option
is still disabled by default until the matched comparison completes.

### Matched resident prefill and qualified platform default

The completed BAAB comparison on `04c18fe` uses the same resident frozen
0.8B merged bundle and identical 582-token first prompt. Each run starts a
fresh language cache. All vocabulary logit bits and every packed HF cache
field match directly; CPU numeric and host states remain unchanged. Each
candidate prefill executes 72 observed bounded projections; baseline executes
zero. All 16 implementation hashes match that commit. Private report SHA-256:
`ac5fb51dcf18550ea8830ce781102b3e7ec853b52ffd1ec1ff85ff43ccaf3e97`.
Driver SHA-256:
`44b36f2c70d15b78e0301a9fd7b1585082927b040eac08323530a5bcc9f4de86`.

| Sequence | Kernel | Wall seconds | CPU seconds |
| --- | --- | ---: | ---: |
| 1 | Bounded | 12.386346 | 12.303422 |
| 2 | Original int8 | 168.694024 | 166.796824 |
| 3 | Original int8 | 196.247804 | 190.986477 |
| 4 | Bounded | 16.226274 | 15.536190 |
| Mean | Original int8 | 182.470914 | 178.891651 |
| Mean | Bounded | 14.306310 | 13.919806 |

Resident prefill CPU decreases 92.21886% in this local comparison. Loading
is separate: 5.035231 wall / 4.055305 CPU seconds; CPU attachment is
0.857459 / 0.855972 s. Four-token warmups cost original 1.474347 / 1.406577 s
and bounded 0.240625 / 0.240106 s. Cache reset, garbage collection, equality
checks and report hashing stay outside each forward timer. One Torch thread,
CPU-only Torch 2.15.0, highest FP32 precision and disabled CPU autocast are
observed. Peak process RSS is 4,196,040,704 bytes across both variants and
retained comparison caches; it is not an incremental memory estimate.
Protected commercial workers remain active; one-minute load averages change
from 7.40 to 12.84. This is a contended local prefill comparison, not isolated
hardware performance, a game-frame speedup or a portable prediction.

An earlier attempt fails in report hashing on integer cache keys after its
first forward, without retaining a timing row. It contributes no measurement.
The corrected reporter preflights mixed key types before the measured runs
and persists each checked row. Direct recursive bit equality is the primary
cache check; the digest is additional provenance.

New learned projections now select the bounded path by default on macOS
arm64 only. Other platforms retain the original integer kernel. Small
projections, reduced FP32 precision and explicit
`Int8Linear.use_bounded_fp32 = False` retain original dispatch. Sixty-three
focused cases pass in 14.04 s, including platform default, small-projection,
opt-out and mixed-Qwen disk/cache continuation; Ruff/formatting pass. The
earlier actual-model proof explicitly enabled the same arithmetic; the matched
test also includes the subsequent autocast guard. This adoption changes
admission only, without changing learned parameters, generated CPU weights,
serialized state, or already loaded commercial workers.

## Precise palette workload: eager versus numeric replay

The power/palette compiler bank is measured on two original 1 MiB MBC3
cartridges, using all DMG memory pages. Both programs execute genuine VBlank
HALT/IRQ handling, poll LY and change BGP on line 3. Sixteen versus eighteen
NOPs move the checked raster boundary from x=30 to x=38. Each run completes
34,181 actual CPU records / 140,544 T and two full frames. The program generator
is shared with the physical-write-clock, stock-HF and disk-continuation tests.

Eight runs use per-program ABBA order: eager, coalesced/replayed,
coalesced/replayed, eager. Both variants load the identical FP32 circuit bank
`3c109141aab440a9d9a435f723bda0daa4b10d699c7be6670b5ebe8c617089ed`.
The optimized variant explicitly drives `native_tape(..., atomic=True).step()`
and enables HALT IO delivery coalescing. It replays literal numeric writes only
after a closed numeric cycle is physically proved; changed inputs invalidate
the replay. Every guest CPU record and peripheral T-cycle still executes.
There is no host opcode interpreter or reference CPU feedback.

The table gives two-run means in seconds.

| Delay NOPs | Eager wall | Replay wall | Ratio | Wall reduction | Eager CPU | Replay CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 133.446791 | 6.663933 | 20.0252x | 95.0063% | 133.435099 | 6.663104 |
| 18 | 134.322076 | 6.683278 | 20.0982x | 95.0244% | 134.309328 | 6.682392 |

The individual eager wall values are 131.861451, 135.032130 s (delay16) and
133.925411, 134.718742 s (delay18). Replay values are 6.652156, 6.675711 s and
6.704268, 6.662289 s, respectively. These are fixed original raster workloads,
not commercial game FPS or learned-model decision latency. The disclosed host
PPU supplies the frames. Observation collection remains inside timing; hashes,
independent CPU replay, scalar/access checking and pixel comparisons run after
timing. All 273,448 CPU records and all sixteen completed frames pass.

Delay16 uses 213,702 physical forwards eagerly versus 3,989 physical and 203,266
exact replayed forwards. Delay18 uses 213,706 versus 4,005 physical and 203,254
replayed. Both variants have identical CPU/phase traces and full host snapshots.
Complete numeric state repeats exactly within each profile. Cross-profile
numeric states are deliberately not called identical at this halted endpoint:
the coalesced profile still retains deferred, unobservable IO. Existing wake
tests separately require complete synchronization before any possible wake.

Setup is separate: native compile/load 4.176863 s, circuit compilation 10.797828 s,
emission plus one-tap compaction 31.487678 s, checkpoint save 1.131103 s, and
benchmark checkpoint loading 1.539729 s. Per-run machine construction and ROM
seed cost 3.079329–4.343320 s eagerly and 3.087761–3.110563 s with replay.
The first independent source/library preparation costs 3.783485 s; subsequent
preparations cost about 0.0035 s. Each post-timing independent check costs
0.777906–0.830642 s. These setup and validation costs are excluded from steady
execution, rather than hidden in its ratio.

The task-owned AWS c7a.2xlarge has eight visible/allowed logical CPUs and
16,371,777,536 bytes RAM; CUDA reports zero GPUs. Python is 3.13.15, torch is
2.15.0+cpu, and circuit arithmetic is float32. Torch and BLAS each use one
thread. Only this benchmark process and ordinary system/desktop services were
observed before timing. Peak process RSS is 3,006,038,016 bytes across all runs,
including setup. The remote bank is generated from source; no commercial ROM,
save, image or private guest snapshot is transferred.

A separate instrumented 1,024-record prefix checks CPU/phase/full host state
against both profiles and each record against SameBoy/scalar. Native physical
forwards fall from 6,399 to 150, with 6,054 exact replayed forwards. Instrumented
forward time is 3.973926 versus 0.128579 s; normalization, convolution and gated
delta counters are recorded separately. This diagnostic is outside the eight
latency runs. Its instrumented wall values are not additional benchmark samples.
The high convolution cache count does not remove per-forward layer traversal;
closed-cycle replay avoids that work while preserving generated CPU results.

SameBoy remains pinned to
`1506d8046b411bd61c10cfd23c7c5c694d16535d`. Both full 23,040-pixel frames match
its output and an independent coordinate formula, with exact CPU/status/timer/
IF/IE/raw clocks and the fixed, disclosed HALT4+IRQ20 comparison group. Existing
stock-HF token equivalence for this timing profile remains separately
qualified; this full-capacity benchmark uses the exact native emitted executor.
All fifteen captured benchmark/runtime file hashes match the committed source.
Private benchmark report SHA-256:
`0fa0a4eb477cb98b1c63232e02e40f56c12f2c01079287d7b700f1150fb9fae3`.
Separate kernel profile SHA-256:
`54f3a01c6183f15615b7628be0e951f6a7f32643ebee3156c2605ac05cce17e6`.

To reproduce with the qualified bank and explicitly acquired pinned sources:

```sh
python -m qwengameboy.palette_benchmark \
  --cpu checkpoints/dmg-1m-start-m-power-palette-packet-one-tap.safetensors \
  --sources checkpoints/sameboy-reference/1506d8046b411bd61c10cfd23c7c5c694d16535d \
  --private-report "$HOME/.local/state/qwengameboy-handoff/palette-benchmark.json" \
  --repeat 2 --contention 'describe actual observed machine contention here'
```

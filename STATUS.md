> Distribution note (2 December 2026): the current README retains one third-party
> verification screenshot. Older statements below about excluded artwork refer
> to the checkpoint being discussed. They are not current legal clearance.
> See [rights and distribution](docs/RIGHTS.md).

# Status

## Current priority and remaining gates

Merged pretrained integration is verified: frozen Qwen3.5-0.8B text layers,
selective int8 learned MLP weights and exact emitted full-memory CPU buffers run
inside one loadable routed model. Real learned actions, returned observations,
checked commercial opening frames and fresh continuation pass; language logits
are lossy under int8 while the CPU remains exact. This uses an explicit custom
runtime and disclosed host PPU. Prepared prefixes remain attributed explicitly.
[Integration boundary and evidence](docs/MERGED_MODEL.md).

Uninterrupted compiled post-firmware entry now reaches a verified Red title
frame:22,351,782 CPU/access-checked records and all23,040 final pixels match
independent PPU replay at the fixed saved clock. Hardware firmware execution and
full startup/animation/ordinal fidelity remain unqualified.
[Title evidence and private export](docs/FRAME_PROOF.md#uninterrupted-compiled-cartridge-title).

The qualified generic MLP input cache is now enabled by default. An isolated
balanced comparison reduces mean full-memory homebrew frame CPU
66.218326→62.317357 s (5.89%), with all 79,064 CPU/access checks and eight full
images exact. Actual frozen merged/int8 and paired-state regression also pass.
This does not change existing loaded cartridge workers or establish game FPS.
[Setup, steady timing and provenance](docs/PERFORMANCE.md#isolated-qualification-and-default-adoption).

The active gates are a continuous menu-selected battle turn and the full
two-instance serial trade. They remain pending; ROM inputs are verified and
available. Existing jobs and
latest checked prefixes are preserved. Faster packet execution and lossless
history storage support those continuations; storage measurements establish no
new inference speedup or game FPS. The chronological evidence below and private
progress receipt retain exact checkpoints, measurements and limitations.

The earlier menu script finishes912 frames with12,209,877 CPU/access-checked
records, but its independent C whole-game comparison fails: RNG/move choice
and682 final pixels differ, and the script has entered a further attack text.
This is retained as a failed gate, with no promoted battle screenshot.
[Diagnosis and independent DIV-edge coverage](#menu-script-completion-and-failed-c-gate).

Its replacement uses precise LCD power/palette timing and strict independent
CPU/raw-clock checking from a disclosed reference-prepared LCD-off source.
It passes 507,298 records and all sixty completed frame comparisons. Its
ordinary button continuation has since completed the 28-action script at frame
1,272 under the opt-in `audio_registers="dmg"` profile: 13,520,814 records and
all 1,272 completed frames independently equal.
[Result and limits](#strict-battle-continuation-completes-its-script). A separate
matched original full-memory benchmark measures about 20x faster literal numeric
replay on two HALT-heavy raster workloads, with setup/checking outside timing;
that ratio is not commercial FPS. [Current exact evidence](#precise-sixty-frame-battle-prefix),
[matched performance](docs/PERFORMANCE.md#precise-palette-workload-eager-versus-numeric-replay).

## Current implementation

The standalone SM83 CPU executes actual emitted Qwen3.5-compatible weights.
Registers, ALU, branches, loads/stores, stack and banking come from the circuit;
ROM/RAM are recurrent state. The generic native backend executes tensor math,
not guest opcodes. Reference CPU, IR, stock HF and optimized emitted execution
remain distinct. The host supplies disclosed PPU, DMA, timer, controller and
serial events, all logged as explicit inputs. No game ROMs, extracted asset packs,
generated checkpoints, credentials or private receipts are committed. One
contextual game screenshot is included in the README.

Frozen pretrained Qwen text layers and emitted CPU buffers also run inside one
loadable custom routed model, with distinct preserved state banks. Two actual
learned actions, returned observations, stock-logit equality, independent CPU/
pixel checks and fresh-loader continuation pass, including owned vector replay.
Distinct matched standalone full-memory frame measurements reduce mean process
CPU by 22.93% for literal replay across two contended pairs and by 14.46% for
emitted phase packets across two isolated pairs. These are separate comparisons;
their ratios are not compounded. A subsequent isolated actual-pretrained merged
pair uses 7.81% less mean frame process CPU with phase packets and the same owned
literal replay in both variants. This is two guided homebrew frames per variant,
not commercial game FPS; all CPU, pixel and stock-language checks pass.
An optional MLP-only int8 learned bank also passes those two actions and exact
CPU/pixel/continuation checks. Language logits are lossy; bf16 remains the default.

An opt-in one-tap CPU bank now passes stock HF, ISA, full-memory and actual
pretrained merged qualification. Separate matched measurements reduce mean
full-memory frame CPU by 16.90% with unchanged physical calls, and merged frame
CPU by 22.82% including additional exact numeric replay. These percentages are
not compounded. One-tap bf16 and selective MLP-int8 combined files are retained
locally byte-identical to the measured files; the task-owned lease is released.

Independent reference, expanded compiled CPU, memory/peripheral homebrew,
full-frame, serial primitive and local pretrained-controller gates below are
implemented and tested. Owner-provided Red/Blue ROMs are verified privately;
uninterrupted post-firmware execution through the final Red title frame passes.
Prepared battle rendering and an authentic HP application
pass below. Continuous prepared attack resolution through both moves and return
to FIGHT now passes, as do separate normal-evolution completion intervals.
Menu-choice-to-turn execution, full evolution animations and authentic trade
remain unverified.
This is a staged DMG implementation,
not a hardware-completeness or commercial-compatibility claim.

## CPU and memory evidence

- New opt-in emitted phase packets (`feedback=True, phase_feedback=True`)
  reduce PREPARE/ACK from six physical forwards to two without host CPU
  semantics. The generated ACK embedding retains the IF-head update. Small
  stock-HF/NumPy/native cases: 5 pass, 102.69 s; independent control/IRQ cases:
  32 pass, 34.38 s; pending-phase safe disk/fresh-weight continuation: 2 pass,
  17.88 s; paired clock/cable cases: 26 pass, 65.57 s; merged untrained fixtures:
  9 pass, 27.85 s. Both bus sampling profiles are covered. Twenty matched
  full-memory runs now check 39,532 retirements/access phases and four complete
  frames. Mean frame CPU falls 99.941018 to 85.490287 s (14.46%); forwards fall
  113,583 to 78,235. The same five programs run before/after, with setup separate
  and all independent checks outside timing. Actual pretrained full-frame
  qualification now passes as recorded below. Four added phase
  runner/preparation cases pass within a
  seven-case selection in 158.43 s, including real boot/paired process resumes.
  Proof reports and the offline exporter now disclose phase packets and their
  exact ACK boundary; 43 exporter cases pass in 2.27 s, including rejection of
  mislabeled packets. Existing checkpoints and commercial continuations retain their
  protocols. [Protocol and corrected prototype limit](docs/VECTOR_FEEDBACK.md).
  A further actual-weight ISA sweep checks all 512 base/CB first decode cases
  per bus profile: 501 valid retirements/access schedules and 11 intentional
  undefined traps. Both profiles pass in 302.53 s. This is a fixed-operand sweep,
  not exhaustive SM83 hardware conformance.

- M1: independent scalar SM83 semantics and explicit trace contract. Pinned
  Peanut-GB C checks agree on tested base/CB cases and 2,000 random ALU/DAA cases.
- M2: the initial 21-instruction emitted-weight free run matches stock HF,
  including checkpoint save/load. Expanded execution covers all 512 base/CB
  decode cases, including 11 deliberate undefined-opcode traps; registers,
  flags, cycles, ordered writes and continuation match independently. These
  are scoped differential cases, not exhaustive hardware compliance.
- Arithmetic boundaries, RAM/HRAM fetch, stack, signed SP, DAA, EI/RETI, IRQ
  priority, HALT bug and logical STOP/button wake are checked. CPU timing uses
  optional emitted fetch/read/write phases, with early IRQ ACK. The host
  follows generated schedules and never decodes the guest opcode.
- M3: packed 1 MiB recurrent ROM, full DMG address capacity, MBC3 bank masks,
  RAM enable and all four RAM banks are tested. The bounded capacity checkpoint is
  334,916,356 bytes; the full phased cartridge checkpoints are 446,763,276 bytes
  (end-of-M) / 446,800,176 bytes (start-of-M). Estimated dense bf16 size is 67.33 GB; historical measured
  peak process RSS for the bounded capacity run is 2.78 GB. Full dense HF
  loading has not been attempted; small stock-HF fidelity probes are separate.
- Safe snapshots retain recurrent/convolution state, decoder, phase latches,
  mapper and peripherals. Current schemas: machine 4 (5 with coalesced HALT IO),
  peripherals 21. Serial-idle
  peripheral-6 states migrate; active legacy serial states reject before mutation.
  Peripheral-6/7 states without the fine-scroll latch reject during active visible
  transfer; inactive states establish the latch at the next transfer.
  Peripheral-6/7/8 states without an LYC IRQ latch reject during the ambiguous
  first ten dots of line 153; other legacy states derive the stable latch.
  Other incompatible snapshots reject explicitly. Fresh-process checkpoint/CLI
  execution and mid-record disk replay pass.

See [trace](docs/TRACE.md), [architecture](docs/ARCHITECTURE.md),
[early baseline](docs/BASELINE.md), [runtime](docs/RUNTIME.md) and
[emitted bus phases](docs/READ_TIMING.md).

## Measured full-memory acceleration

The same 1 MiB/MBC3 programs retain exact trace hashes and reference comparisons.
The initial native baseline below improves steady-state execution by 6.5–6.8x;
setup, ROM initialization and seeding are measured separately. Later qualified
kernel comparisons are recorded below and in PERFORMANCE.md; their ratios are
not compounded.

| Program | NumPy steady state | Native runs | CPU records / tokens / T-cycles |
|---|---:|---:|---:|
| Boundary program | 32.891674 s | 4.936620 / 5.064036 s | 17 / 493 / 204 |
| Store/load | 9.856400 s | 1.447261 / 1.453260 s | 5 / 145 / 48 |

Native compile/emission/executor setup: 5.538376 / 15.407495 / 1.759852 s
(the last includes C compilation). The backend performs generic sparse
arithmetic, exact projection memoization and GDN recurrence, with the same
bf16 boundaries. Native/NumPy cache comparisons and stock-HF/reference token
comparisons pass. No FPS is extrapolated from these bounded programs. These
measurements preserve the original bus profile; staged full-frame profiles do
more generated work and are reported separately. [Full report](docs/PERFORMANCE.md).

## Peripheral and full-frame evidence

The disclosed host PPU emits progressive pixels with scroll/window/object
stalls, object priority, line-153 LY behavior and a latched DMG window Y
condition. Compiled gates enforce DMA/VRAM/OAM bus restrictions at generated
fetch/read/write times. Guest VRAM/OAM remain recurrent, with a render/DMA mirror.

- Original full-frame homebrew matches every independent CPU commit, pinned C
  renderer and coordinate formula: 2,985 instructions and 70,224 LCD T-cycles.
  Legacy-profile setup/execution: 3.121796 / 128.705156 s. Complete emitted bus
  profile: 3.784799 / 233.842810 s; 125,076 generated tokens (86,565 CPU + 38,511
  phases), 122,892 per LCD frame excluding initialization. No idle skipping.
- Optional DMG I/O masks and unused-address gates pass 142 selected non-audio
  Mooneye-derived hardware vectors through original emitted homebrew (67.42 s).
  Masked IF/write/IRQ stock-HF proof passes (95.37 s); an unused I/O operation
  with no backing page also matches stock HF/native (48.47 s). This is not an
  upstream test-ROM pass. Full-memory CLI with the profile passes (22.32 s).
- Hardware-derived DMA start/restart/end and FE/FF-to-DE/DF WRAM alias cases
  pass. Fresh/restarted OAM reads are blocked at +644 and allowed at +648
  T-cycles. The pending transfer survives disk replay. Immediate start/restart
  and the former second-store-blocking assumption were corrected.
- The actual compiled TIMA reload-write experiment produces C/D/E/L =
  FE/80/7F/7F. Timer/peripheral/write regressions: 15 tests, 41.39 s; pending
  DMA disk/legacy/fetch regressions: 3, 21.96 s.
- Four window-latch cases and a 114-instruction actual WY-write fixture pass.
  Every CPU commit and two scanlines match explicit expectations. Window,
  raster and button regressions: 10 tests, 15.24 s; unit checks: 12, 0.17 s.

[Frame proof and limits](docs/FRAME_PROOF.md), [DMG I/O](docs/DMG_IO.md),
[DMA/timer hardware sources](docs/DMA_TIMER.md), [provenance](PROVENANCE.md).

## Serial primitives

The older synchronous/asymmetric boundary schedulers remain separately labeled.
New full-phase drivers execute two isolated CPU caches on one common T-cycle
clock and follow generated bus schedules. They never share guest memory or
compute game logic.

- Matching-schedule driver: 394 instructions / 14,193 generated tokens per CPU,
  eight cable edges, total 4,196 T-cycles. First execution including machine
  setup and in-flight disk snapshot: 48.787986 s. Execution/replay and schedule
  rejection: 2 tests, 93.65 s. Paired IRQ and duration/legacy/stock regressions:
  9 tests, 126.11 s. Schedule mismatches fail closed.
- Independently scheduled driver: asymmetric 394/468 instructions and
  14,193/16,857 generated tokens, eight edges, common clock 4,212 T-cycles.
  Both CPUs store the opposite 69/96 byte; every commit matches its independent
  reference. First execution including machine setup/snapshot: 51.813490 s.
  Execution/replay plus independent-fetch mid-instruction disk proof: 2 tests,
  104.71 s. Both traces, phase inputs, peripherals and completion order replay
  exactly. Different workloads are not compared as speedups.
- Independent IRQ/stack and normal data-read schedules, HALT/timer wake and
  single-machine DIV-read replay: 3 tests, 8.81 s. Generated-record/clock-tail
  disk replay and undefined-opcode failure/restore: 2 tests, 5.81 s.

The asynchronous scheduler retains explicit stage/deadline/input-cursor state;
it can restore one CPU inside an instruction while the other is at a boundary.
STOP is terminal for these bounded link fixtures. No authentic evolution or
Pokémon trade is claimed. [Protocol, commands and hashes](docs/PHASED_LINK.md).

## Local pretrained controller

Public Apache-2.0 Qwen3.5-0.8B at revision
`2fc06364715b967f1860aea9cf38778875588b17` is used unchanged through stock HF,
with learned-weight SHA-256 verified before loading. Weights stay ignored locally.
The observation is a completed-screen text shade grid; language context is
separate from CPU trace/cache. Strict JSON admits only buttons and frame counts.
No network API, paid compute, vision or pretrained-weight fusion is used.

An earlier LCD-off ABI smoke passes. The additional original button-to-frame
proof executes the requested RIGHT/1 duration: STOP wake, JOYP read, guest sprite
coordinate logic and all 70,224 LCD T-cycles. All 2,994 CPU commits and the C/
formula frame match. Total generated tokens: 125,406 (86,826 CPU + 38,580 phases);
runtime inputs: 23,805. Model load 3.348290 s; compiled setup 3.573857 s;
pre-input execution 0.208677 s; language choice 25.168347 s; button-to-frame CPU
execution 251.909703 s. Integration test: 287.01 s; independent C branches: 3.01 s.
This is an explicit controller task, not autonomous strategy or commercial play.

[Player ABI](docs/PLAYER.md), [reproducible private demo, architecture and caption
 draft](docs/DEMO.md). No post or visibility change was made.

## Validation scope and remaining gates

Validation is scoped to each coherent increment; the entire slow suite is not
rerun after every checkpoint. Ruff and whitespace checks pass. Exact hashes,
commands, source pins and earlier measurements remain in the linked reports.
Commits publish incrementally through the repository's verified publisher.

Remaining accuracy limits: rapid-toggle timer IRQ/write-edge mismatch, complete
tile-fetch FIFO, WX glitches, OAM corruption,
DMA collision pixels, LCD startup cycle equivalence, silicon sub-cycle races, STOP
oscillator behavior and serial divider-phase alignment are unqualified. RTC,
CGB and audio are unsupported. Optional bit-proved idle reuse is qualified below. The completed
homebrew gates do not establish full hardware or commercial compatibility.

Owner-provided verified 1 MiB Red and Blue builds are now available privately.
Both hashes match the supplied provenance manifest; DMG/MBC3/32 KiB RAM headers
match the compiled profile. No ROM, artwork, save or private receipt is in Git.
The obsolete missing-ROM blocker is removed. Private bounded boot/reference
validation is active from a declared post-firmware cartridge entry, with no
boot firmware/logo assets seeded. It does not yet establish commercial boot,
frame, battle or trade compatibility. An ordinary-input reference session has
now produced a checksum-valid private in-game save and a disclosed battle start;
the emitted prepared-start qualification below remains bounded.
Retain the owning checkout and ignored local proof checkpoints; preserve other
checkouts, processes and tmux panes.

## Owner-cartridge validation started
Both privately verified 1 MiB builds pass the first 64 emitted cartridge-entry
instructions against the independent CPU and its bus timing checker. Each:
684 T-cycles, 2,361 generated tokens, zero complete frames. Red setup/execution:
24.857445 / 29.259406 s; Blue: 3.654760 / 28.846417 s. The first creates the
reusable full-memory phased checkpoint; the second loads it. No complete boot,
firmware, battle or title-screen claim. Initial state, private-only report rules
and limits: `docs/BOOT_PROOF.md`. The separate pinned C comparison agrees for 128 commits; qualification follows.

The independent timing/private-input regression gate passes 31 tests in 76.58 s,
including 501 legal base/CB paths and the existing C semantics oracle.


## Independent cartridge checker qualification
The longer private Red run matched the separate C CPU/peripherals for 128
commits. Instruction 129 exposes its LY sampling limitation: C reads before
instruction clock advancement and loses scanline overshoot. At T=1368 it still
has LY=2/dot=448; at T=1380 it has LY=3/dot=0 but returns the earlier value 2.
The emitted T=1380 read returns 3 and agrees with independently timed scalar
execution. An original synthetic cartridge reproduces both C behaviors without
commercial bytes. No vendor code was modified to manufacture agreement.
The private failed 256-budget run records 129 commits / 1,380 T-cycles in
52.060754 s, setup 3.795704 s and C setup 0.552085 s. Detailed failure stays private.
The reference bus now also checks every generated read/fetch time, so unchanged
read values cannot conceal a phase error. No complete commercial boot is claimed.
The strengthened timing/C-qualification gate passes 7 tests in 74.52 s,
including all 501 legal decode paths and rejection of a mistimed unchanged read.


## Second measured tensor-runtime acceleration
A new opt-in numeric profiler identified convolution as the main cost. Generic
zero-channel/window pruning and exact float32 SiLU saturation preserve all
emitted coefficients, recurrent state and history. Restored signed-zero/nonzero
history is explicitly covered; no guest opcode shortcut or idle skipping.
Same full-memory boundary workload: 4.989148/4.891110 s before,
2.788347/2.747338 s after. Store workload: 1.338417/1.377264 s before,
0.789856/0.774156 s after. Mean steady-state gains: 1.78x and 1.74x beyond the
previous native kernel, with the earlier exact trace hashes unchanged. Setup,
slightly increased reset cost and seed timings are separated in `docs/PERFORMANCE.md`.
Same full-phased private Red64: 26.702907 -> 15.615839 s, both CPU/phase hashes
identical. Red256 passes the scalar CPU and every read/write/fetch phase:
9,273 generated tokens / 2,732 T-cycles, 63.282879 s on the intermediate kernel.
No complete commercial frame, title or gameplay is claimed.
Pruned-runtime/501-path/stock-HF/independent-C full-frame gate: 8 tests, 202.91 s.
Final native cache/signed-zero restore/all-65,536-bf16 activation gate:
3 tests, 3.96 s. Private bounded boot validation continues; snapshot support is
being added to preserve independently checked progress between segments.


## Private boot continuation
Private mode-0600 atomic snapshots now retain the complete model/peripheral/
trace state and the independent reference's own CPU/RAM/bus clock. Restore
checks cartridge and model identity; reference results never seed the model.
CLI refuses snapshots/reports inside the repository and refuses C-oracle resume.
An original cartridge split/replay, wrong-ROM and private-path gate passes with
provenance/C checks: 4 tests, 6.60 s. Actual private Red64 -> disk -> Red128
matches a fresh C-checked Red128 exactly in CPU/phase hashes and counters:
4,665 generated tokens / 1,368 T-cycles / zero frames. Complete private snapshot:
238,140,280 bytes. Setup, new execution and save costs: `docs/BOOT_PROOF.md`.
The next bounded segment can continue this checked prefix without repeating it.


## Exact convolution-window cache
Numeric memoization now reuses an activation only when the next input leaves
its complete convolution window bit-identical. Its pure cache is discarded on
reset/restore; CPU and peripheral semantics remain outside the tensor kernel.
Same full-memory boundary/store programs: 2.014809/2.063090 s and
0.573533/0.576717 s, about 1.36x beyond the preceding kernel, or 2.42x/2.36x
combined against this turn's initial native baseline. Exact trace hashes and
reference checks remain unchanged. Same private Red64: 12.899705 s, versus
15.615839 s preceding, excluding setup. `docs/PERFORMANCE.md` separates costs.
Native/cache/signed-zero/all-bf16 gate: 3 tests, 4.53 s. Continued Red128->512:
384 new checked instructions in 71.388063 s; totals 18,489 generated tokens /
5,464 T-cycles. Blue512 also passes. Stock-HF/phase qualification passes five
tests in 105.42 s, including 501 legal instruction paths. The independent
actual full-frame proof passes in 100.07 s: 2,985 CPU instructions, 125,076
generated tokens, 70,724 total T-cycles / 70,224 complete-frame interval;
setup 3.229654 s and checked execution 94.695362 s. Exact CPU/phase/pixel hashes
remain unchanged. These overlapping test times are not speed comparisons.
No commercial frame/title/gameplay claim follows from these bounded segments.


## DMG STAT write interrupt fidelity
The new hardware-derived zero-write test first failed on the prior host PPU.
STAT writes now transiently enable all shared IRQ sources for one M-cycle,
including writes of zero; an already-high shared line blocks another request.
The four-T deadline and line state survive mid-transient snapshots. Requested
readback bits are retained. LCD disable cancels the transient. CGB is unsupported.
An actual emitted LDH to STAT requests IF at T=12 and the compiled CPU services
the next IRQ at vector 0048; every CPU/access phase matches independently and
mid-transient disk replay is exact. STAT/private-boot/Machine gate: 21 tests,
22.86 s. Peripheral/raster/window/DMA/timer regression: 30 tests, 40.33 s.
These test wall times overlap other project checks and are not performance
comparisons. `docs/STAT_IRQ.md` gives hardware sources and qualification limits.
Peripheral schema 6 rejects older snapshots lacking the transient; private
schema-5 Red/Blue512 proofs remain historical evidence. Fresh commercial boot
segments will use schema 6. Both old-profile builds passed 512 instructions /
18,489 generated tokens / 5,464 T-cycles; Blue setup/execution 2.933628 /
90.827571 s. No full commercial frame or title is claimed.

## Checked boot progress retention
Periodic private snapshots now preserve every requested fully checked interval;
optional guest LCD-disable stopping executes the polling loop normally. Snapshot
I/O is excluded from reported execution time. The original split/periodic-save/
guest-stop fixtures pass in the combined private-boot/player/reference gate:
9 tests, 19.72 s. A fresh schema-6 Red run is executing with 512-instruction
saved intervals and every CPU commit and bus phase independently checked.
No boot-to-title result is claimed while that run remains in progress.

## Pretrained bridge continuation and requalification
Button/frame actions can now survive bounded execution and a paired disk
checkpoint without repeating a button press or extending the frame deadline.
Exact CPU/input/host replay and stale continuation rejection pass with the
private-boot/reference gate above. Actual local Qwen3.5-0.8B -> RIGHT/1 ->
emitted full-frame requalification passes in 167.71 s: 2,994 CPU commits,
125,406 generated tokens, 70,224-T full-frame interval, unchanged CPU/phase/pixel
hashes. Language load/choice: 4.232706 / 37.668393 s; compiled setup/execution:
4.641184 / 117.506526 s. Overlapping project runs make this functional evidence,
not a controlled speed comparison. Text observation and language context remain
separate from the compiled CPU; no pretrained fusion or autonomous play claim.

## Private reference preparation frontend
A separate explicitly labeled C-reference frontend now supports strict ordinary
button inputs, private frame inspection, deterministic provenance-checked replay
and export of guest-written SRAM. It never supplies CPU results to the emitted
backend. Original stripe-frame/SRAM/replay/permission/provenance tests pass in
the nine-test gate above. Private Red reached its title and new-game menu in
this reference frontend; this is not an emitted boot-to-title result. A genuine
prepared battle save has since been produced through normal inputs, with no
party-data edits; see the later prepared-prefix evidence. See `docs/REFERENCE_PLAY.md` for the boundary and known oracle
timing limits. Commercial artwork, recipes and state remain outside Git.

## Further exact tensor-runtime acceleration
Generic sparse products now recompute affected rows in original accumulation
order. Convolution visits changed projections and unsettled histories, reusing
settled channels as a batch. No guest opcode/address logic or idle skipping.
Paired, alternating previous/new kernels on identical full-memory weights and
programs show mean additional steady-state gains of 1.31x / 1.25x; unchanged
trace hashes and separate setup/reset/seed costs are in `docs/PERFORMANCE.md`.
Native/arithmetic gate: four tests, 5.93 s. Stock HF and 501 legal timed paths:
five tests, 137.37 s. Both independent C/formula full-frame profiles: two tests,
193.54 s; complete CPU/phase/pixel hashes unchanged. No gameplay speed claim.

## First actual private boot milestone
Fresh schema-6 Red executes 6,206 instructions through its first guest LCD
disable, with every CPU commit and bus access phase independently checked.
Totals: 223,476 generated tokens / 66,196 T-cycles / zero completed frames.
Setup 2.949514 s; checked execution 1,275.313641 s; periodic/final private
snapshot I/O 4.371212 s; peak process RSS 3,564,929,024 bytes. This run uses the
preceding window-cache kernel while its successor is qualified independently.
The complete checked boundary is retained privately; a bounded post-disable
segment now continues with the new kernel. No commercial title, battle or frame
claim. ROM data is available; remaining gates concern execution and preparation,
not missing ROM input.

## Prepared-start RAM loading
The compiler now serializes declarative RAM slot coordinates without changing
its numeric coefficients. Optional paired initial RAM images populate every
ordinary/banked recurrent read replica before the first token. This avoids
replaying per-byte seed tokens; production CPU reads still execute in weights.
Checkpoint-reloaded direct initialization matches explicit seed-token states
bit for bit across ordinary RAM and all four cartridge banks. An actual guest
loads those banks, and image-provided IF/IE trigger a compiled interrupt.
Capacity/old-layout errors reject without state mutation. RAM-image/checkpoint/
Machine regression: 11 tests, 21.85 s; final image/IRQ cases: two tests, 6.90 s.
`docs/RAM_IMAGES.md` distinguishes initial conditions from complete execution
snapshots. The later restricted prepared-start gate qualifies selected initial
conditions; this RAM loader alone does not establish hardware-state restore.

## Continued boot and reference-state preparation
The checked Red snapshot continues with the new kernel for 1,024 additional
instructions: total 7,230 / 260,853 generated tokens / 74,408 T-cycles / zero
completed frames. Every CPU and bus phase agrees. Setup+restore 4.708948 s;
new checked execution 131.047417 s; snapshot I/O 0.942519 s; peak RSS
3,550,969,856 bytes. These are different boot segments, not a speed comparison.
The current private boundary remains available without replaying the prefix.

Reference preparation now has a read-only register/RAM/source-timing export,
separately labeled as an initial condition with known C timing/EI limitations.
The original execution adapter and header remain unchanged. No production
import or hardware-state equivalence is implied. Private-reference/boot gate:
six tests, 10.01 s, including read-only VRAM/ERAM extraction and safe private
disk round trip. The normal-input reference session has left the starting
house; no party edits or commercial bytes enter Git.

## Restricted prepared-start qualification
A new runner seeds a disclosed reference initial condition only at completed
HALT/VBlank with idle timer/serial. It initializes recurrent RAM and declared
host phase, then checks every actual emitted CPU/bus result independently.
The reference image and first partial VBlank tail never count as new frames.
Original stripe/IRQ/phase/disk-replay/provenance/timer-rejection qualification
passes with RAM-image/reference checks: five tests, 29.09 s. Full 1 MiB re-emission
adds 1,940 declarative RAM replicas; numeric model identity is unchanged, proved
against the preceding checkpoint. The commercial prefix is reported below.
See `docs/PREPARED_START.md` for the explicit initial-condition limits.

## First actual prepared battle prefix
The private ordinary-input reference recipe now obtains a starter, saves through
the game's own menu, and enters the rival battle without RAM/party edits. Its
32 KiB SRAM passes the original game's complemented bank-1 save-data checksum;
saved party count is one. ROM, save, recipe, frames and source hashes stay private.

Actual full-memory emitted weights start from the disclosed HALT/VBlank battle
condition and pass 64 independently checked CPU commits and every bus phase:
2,387 generated tokens / 624 T-cycles. Setup 2.960018 s; execution 8.535976 s.
Continuation now reaches 576 checked instructions / 21,299 generated tokens /
4,984 T-cycles: setup+restore 4.606632 s, new 512 execution 70.385480 s. The first
host frame counter is only the initial partial VBlank tail. No complete newly
rendered frame or attack outcome is claimed. This is a reference-
prepared initial condition, not emitted boot-to-battle or hardware-state restore.
The initial image remains explicitly reference input. IME-disabled HALT and
held-button starts now reject; original qualification passes in 21.57 s.

The separate uninterrupted-from-entry boot continues through 8,254 checked
instructions / 298,230 generated tokens / 82,604 T-cycles. Last 1,024 execution
135.601716 s, setup+restore 4.386237 s, snapshot I/O 1.357535 s. No complete
commercial frame yet. Boot and prepared-battle snapshots remain separate.

## Qualified optional idle fixed points
Actual emitted HALT records may be reused only after every recurrent/history
bit and next token repeat exactly. All four host T-cycles still execute; any
peripheral event or bus change returns to physical inference. DMA completion
without a memory event is explicitly covered. No opcode or CPU field is
computed by the cache. Default remains off; physical/reused token counters and
logical transcripts are separate. Restore invalidates the local proof.

Original timer/IRQ/joypad/DMA/disk cases: four tests, 29.17 s. PPU modes plus
boot/prepared/player regression: nine tests, 57.33 s. Stock HF physically replays
five HALT records and matches cached native outputs: one test, 92.01 s. Every
case retains exact model bits and complete input/CPU/phase/host comparisons.
The paired original 1 MiB HALT workload improves 15.770981 / 16.739016 s to
0.738010 / 0.740483 s for 128 steady-state instructions (21.99x mean). Setup and
qualification are separate in `docs/PERFORMANCE.md`. This is a waiting workload,
not gameplay FPS. See `docs/IDLE_CACHE.md` for restrictions and reproduction.
Next: checked prepared battle through one entirely new LY=0-to-LY=0 interval,
with disclosed reuse, then independent frame/game-state comparison.

## Prepared-frame reference comparison qualified
The private checker now verifies the original reference recipe and its full
exported initial condition before comparing a newly rendered frame and selected
WRAM markers. A read-only replay need not write an image or alter the recipe.
Original prepared stripe/IRQ fixture: 18,657 logical CPU records / 653,013 logical
output tokens / 74,700 T; frame cycles 4,476 and 74,700 exclude the partial tail.
It reuses 16,484 idle records / 609,908 forwards and physically performs 83,562
forwards including inputs/prefill. Every CPU/bus phase matches independently;
all 23,040 new pixels and the reference-written WRAM marker match pinned C.
Three frame/reference tests pass in 104.49 s. This qualifies prepared-state
comparison; the prior homebrew proof separately covers emitted CPU drawing.
Private commercial comparison has since passed below. C timing differences remain
disclosed; marker agreement does not establish cycle-aligned C execution.

## First privately verified commercial prepared frame
Red now executes an entire new 70,224-T LY=0-to-LY=0 interval from its disclosed
reference-prepared rival battle start. All 23,040 pixels match a separate replay
of the original button recipe and one new C-reference frame. Four selected WRAM
markers (battle flag, party count, enemy species and current battle-mon species)
agree across the emitted mirror, independent scalar CPU and C reference. Exact
commercial hashes, offsets, recipe and artifacts remain in the private receipt.

Totals: 15,999 checked logical instructions / 564,101 logical output tokens /
74,704 T. Frame boundaries are T=4,476 and T=74,700; the initial partial tail and
reference input image do not count. Idle reuse: 12,048 records / 445,776 forwards;
158,004 physical forwards include prefill/inputs. The new 15,423-record segment
takes 587.358834 s; setup+restore 5.460502 s; periodic snapshot I/O 15.779878 s.
Other qualification ran concurrently, so these are bounded execution costs,
not a controlled gameplay benchmark. CPU and every bus phase are checked.

This establishes a prepared commercial frame with stable battle markers, not
an attack outcome, emitted boot-to-battle, evolution or trade. The separate
uninterrupted cartridge-entry proof remains at 8,254 instructions. C early-I/O
and line-overshoot limitations still qualify the independent renderer comparison.

## Checked ordinary controller continuation
The private boot runner accepts a strict button/frame action, applies it once,
and checks all input/wake events against the independent CPU before its next
instruction. STOP wake is a disclosed input, never a generated CPU result.
An incomplete bounded action reports its absolute frame deadline; disk resume
continues toward that deadline without repressing the button. Fulfilled
deadlines execute no further instruction. Original STOP/joypad-read/WRAM-write/
disk replay and boot tests: five pass in 13.54 s; final deadline/input rejection
case: one pass in 5.71 s. Commercial ordinary-button continuation is qualified below.

## Active-code consumer pruning
The native kernel computes normalized outputs and MLP gate products only where
the next sparse projections consume them. Global normalization still reduces
every input in its original order. Generic unused-input Inf/NaN/large-value and
signed-zero tests retain exact output bits. No CPU or game logic is introduced.
The same two full-memory original programs retain their exact reference traces:
three alternating pairs show additional mean steady-state gains of 1.59x and
1.57x. Setup/reset/seed are separate in `docs/PERFORMANCE.md`. Native/arithmetic
checks pass (four tests, 6.37 s; new normalization edge test, 1.66 s). Stock HF,
all legal paths in three timed profiles and the independent full-frame renderer
pass six tests in 381.63 s. This optimization benefits active instructions;
the separately disclosed fixed-point cache remains optional.

## Local language controller on checked cartridge state
The existing pinned, offline Qwen3.5-0.8B player can now select one strict action
from a resumed cartridge's observable text shade grid. Its context remains
separate from CPU tokens, RAM and compiled weights. The virtual CPU clock stays
frozen during language selection; load and choice costs are recorded separately.
The checked ordinary-input runner executes the chosen action without repeating
its press across bounded resume. Default task explicitly asks for A/one frame;
this is guided controller qualification, not autonomous battle strategy or vision.
Six controller/action/boot tests pass in 10.49 s. The private actual commercial
button-to-frame run is active; its final result will be reported separately.

## Self-contained private reference replay
Prepared starts embed their complete, identity-checked reference recipe. The
frame checker can replay it entirely in memory, without depending on a mutable
external session record or writing images. Separate continuation copies the
recipe before appending actions. Four reference/controller/action tests pass
in 11.00 s. The first Red prepared-frame comparison still matches every pixel
and marker through this embedded route. This permits later ordinary-input
reference preparation while preserving the earlier proof.

## Actual local Qwen button on the commercial frame
The pinned Qwen3.5-0.8B model actually returns `{"buttons":["A"],"frames":1}`
from the completed commercial frame's text shade grid. CPU/bf16, four Torch
threads: language load 3.817158 s, selection 29.338200 s. The guided task asks
for that action; it is not autonomous strategy or pretrained-weight fusion.
The compiled runner completes the requested next-frame deadline with 16,357
new independently checked CPU records and every bus phase. New execution
352.338955 s; setup+restore 4.849020 s; snapshot I/O 11.597328 s.

Totals: 32,356 logical instructions / 1,138,253 logical output tokens /
144,924 T; 25,560 reused idle records / 945,720 reused forwards / 269,913 physical
forwards including inputs/prefill. A separate replay applies the same guided
action after its preceding reference frame: all 23,040 pixels and five selected
stable WRAM/HRAM markers agree. The intro animation remains on screen; no attack
outcome or guest acknowledgement of A is claimed. Commercial artifacts and
exact comparison receipts stay private. Language and CPU costs remain separate.

## Normal battle transition under validation
Separate ordinary-input reference preparation reaches FIGHT, selects SCRATCH,
and preserves a completed HALT/VBlank start immediately before enemy HP changes
20 to 17. No RAM/party edits or modified ROM are used. Its embedded recipe is
independent of the earlier Qwen-guided action. Actual full-memory emitted
execution of this interval now passes below.
Prepared starts now support bounded frame targets, disclosed idle reuse and
periodic checked snapshots. In-memory reference exports copy their recipe so
later actions cannot alter the initial condition. Three prepared/reference
tests pass in 28.20 s; standalone export regression: two tests, 5.27 s.

## Disconnected serial completion
Standalone internal-clock transfers now receive pulled-high bits, clear SC and
request IRQ after eight edges. External-clock transfers wait without a cable.
Standalone and linked drivers share one shifter; linked peers never double clock.
The actual emitted HALT/serial-IRQ/RETI/received-byte fixture matches every CPU
record and bus phase: 1,033 records / 4,204 T, received `FF`, 952 optional idle
reuses. Standalone/snapshot/peripheral checks: nine tests, 7.42 s. Both full-phase
link schedulers, timer, DMA and STAT regressions: 28 tests, 128.86 s.
Peripheral schema 7 admits serial-idle schema-6 states and rejects ambiguous
active legacy states before mutation. The existing SC-relative 512-T edge ABI
is retained; silicon divider phase remains unqualified. Sources and exact trace:
`docs/PHASED_LINK.md`. This is not authentic game-link qualification.

## Actual prepared battle HP application
From the ordinary-input SCRATCH start, original game code changes enemy HP
20 to 17; player HP remains 19. All 8,543 logical CPU records and bus phases
match the independent scalar CPU. A separate C replay matches all 23,040 newly
rendered pixels and eight selected WRAM bytes, including both HP values.
The prepared start already contains damage value 3: this qualifies authentic
HP application, not the preceding damage formula, RNG or a complete turn.
The frame is newly rendered but visually unchanged while battle logic advances.

Totals: 311,540 logical output tokens / 36,600 input tokens / 74,700 T;
boundaries 4,476 and 74,700 contain one full 70,224-T interval. Optional idle
reuse accounts for 911 records / 33,707 forwards; 314,451 physical forwards
include inputs/prefill. Setup 3.033676 s, execution 710.103140 s, snapshot I/O
2.224290 s. Concurrent checks make this functional evidence, not a controlled
speed comparison. Complete checked state, replay recipe and comparisons remain
private. This is a reference-prepared initial condition, not emitted boot to
battle. Normal evolution and authentic trade are still open gates.

## Explicit state-transition assertions
The prepared-frame checker can now require declared before/after WRAM bytes,
in addition to pixel and stable-marker agreement. It verifies the initial
reference-derived condition and all three final views without feeding data to
production execution. A waiting homebrew deliberately fails a requested change
while its pixels and markers still agree. This actual emitted full-frame and
argument-rejection gate passes two tests in 69.99 s. The private commercial HP
proof also passes the explicit 20-to-17 assertion. All commercial offsets and
artifacts remain private. Reference-only ordinary-input preparation has won the
rival battle and reached level 6; that result is not an emitted victory claim.

## EI-settled active preparation
An active reference CPU can now be imported in VBlank when a conservative,
read-only reference guard excludes a just-completed EI. It checks the immutable
ROM predecessor only during export, never during production execution. Missing,
ambiguous and non-ROM cases reject; completed HALT exports remain admissible.
No pending EI state is guessed. Every subsequent instruction still fetches and
executes in recurrent weights. Original EI/DI/non-ROM guard and actual active-
loop preparation checks pass with HALT/replay regressions: five tests, 46.36 s.
Independent actual full-frame/forged-guard rejection and private-boot regressions:
six tests, 71.25 s. The earlier private HP replay still matches through the
unchanged adapter identity.
An earlier ordinary-input commercial damage interval is now executing from an
admitted active boundary; no calculation result is claimed until checked.
Reference-only normal training has reached level 13 without party-data edits.

## Multiple complete prepared intervals
The independent frame checker now admits multiple full LY=0-to-LY=0 intervals,
verifies every 70,224-T spacing, and advances the separate C reference by the
same number of released-button frames. Pixel, stable-marker and explicit
transition assertions apply to the final frame. The actual two-interval original
homebrew, incorrect-period, forged-guard and waiting-guest rejection checks pass:
two tests, 166.21 s. Single-interval proofs remain supported.

Separate reference-only training now completes an ordinary level-16 starter
evolution through normal battles, move-menu buttons and blackouts. Its full
recipe and last eligible pre-change condition remain private. Actual emitted
execution from that condition is active. This prepares a bounded evolution
completion check; it does not claim emitted training or the entire animation.

## Actual prepared damage calculation
An earlier active boundary begins in the game's input routine with damage zero.
The emitted trace enters the original critical-hit, damage, type-adjustment and
randomization routines; no damage result is supplied by the host. Damage ends
at 4, matching both independent scalar execution and a separate C recipe replay.
All 23,040 newly rendered pixels and six selected state bytes agree. This is
a separate prepared interval from the earlier 20-to-17 HP proof; a continuous
complete turn is not claimed.

All 7,853 CPU records / 287,974 output tokens / 36,035 input tokens execute
physically: zero idle reuse, 324,027 forwards including prefill/inputs. Total
74,788 T; boundaries 4,560 and 74,784 contain one new 70,224-T interval.
Setup 2.949855 s; execution 757.160000 s; snapshot I/O 1.798238 s. Concurrent
qualification makes these functional costs, not a controlled speed comparison.
Exact routine-entry commits, commercial hashes, state and comparisons remain
private. The host PPU and reference-prepared start remain disclosed.

## Actual prepared normal-evolution completion
Ordinary-input reference training reaches level 16 and the game's normal starter
evolution without ROM/RAM edits. From the last eligible pre-change condition,
actual emitted code changes both the party list and party-mon species from
Charmander to Charmeleon. Level remains 16, battle flag zero and party count one.
Every CPU record and bus phase matches independent scalar execution. A separate
replay of the embedded 328,632-frame reference recipe and one further frame
matches all 23,040 newly rendered pixels and five selected state bytes, including
explicit before/after assertions for both species locations.

Totals: 11,396 logical records / 408,670 output tokens / 37,718 input tokens /
74,784 T. Boundaries 4,560 and 74,784 enclose one new 70,224-T interval.
Optional exact HALT reuse: 5,258 records / 194,546 forwards; physical execution
performs 251,860 forwards including inputs/prefill. Setup 3.719889 s; execution
877.641801 s; checked snapshot I/O 4.966013 s. Other qualification overlapped;
these are functional costs, not a controlled performance benchmark.

The initial condition follows most of the original animation. This proves a
prepared normal-evolution completion, not emitted training or execution of the
entire animation. The separate earlier sequence start and complete ordinary
button recipe remain private. Authentic Kadabra/Alakazam trade is still open;
ROM input is available and is not its blocker.

## Exact single-instruction busy-wait reuse
The optional fixed-point cache now admits an actual self-branch result when
every recurrent/history bit and next token repeat exactly. Repeated generated
PCs only nominate candidates; no opcode is inspected. Every T-cycle of the
proved duration still executes, and transient bus flags cancel reuse. A fast
16-T timer deliberately prevents branch reuse; slower timer/IRQ, joypad, DMA,
PPU and disk restore cases retain exact no-cache state and independent CPU/bus
comparisons. At this checkpoint, multi-instruction loops remained uncached.

Both waiting programs pass five-record stock-HF physical replay, without
skipping HF inference. The complete qualification covers twelve differential
cases and two HF paths across focused runs; final nine updated/remaining tests
pass in 373.90 s. The same full-phase 1 MiB `JR -2` cartridge's paired 128-record
steady-state costs fall from 22.005814 / 21.065666 s to 2.868730 / 3.907997 s
(6.36x mean). All model bits, transcripts, host state and hashes agree. Setup,
qualification and checkpoint load are separate in `docs/PERFORMANCE.md`.
The kernel is shared between variants; this is a waiting-program gain, not
active gameplay FPS. The default remains physical inference with the cache off.

## Bounded host rollback without historical copies
Speculative idle ticks now retain immutable event/frame-history prefixes instead
of deep-copying them each time. Current mutable fields are still copied; rollback
truncates speculative appends and restores all peripheral state. No T-cycle or
CPU operation is skipped by this change. Serialized snapshot schemas are unchanged.

Twelve actual emitted no-cache/cache CPU/bus/state/input/disk comparisons pass
in 154.45 s. Nine direct rollback/replay edges pass in 4.10 s, including timer
reload, serial, STAT expiry, DMA start/end, mode 3, VBlank capture and frame-list
append. Serial/prepared regressions: six tests, 91.90 s. The checked-host component
pair reduces 128 quiet tick/rollback attempts from 1.284008 / 1.183622 s to
0.003395 / 0.003294 s, with identical complete host state. This is a component
cost, not a whole-CPU performance claim. A new benchmark `--profile` option
separates inference profiling from setup; actual original-program traces match
profiled and ordinary runs.

Workspace and RMS-scalar kernel candidates were measured and discarded because
neither consistently improves both full-memory programs. The tensor kernel and
compiled coefficients retain their preceding qualified implementation.

The private compiled evolution screenshot and adjacent provenance are exported.
Its first completion frame is honestly labeled as white transition output.
The existing compiled continuation finished without interruption. A separate
ordinary-input reference post-evolution display condition supports the visible
checked frame recorded below. No reference-only title is labeled as compiled boot.

## Checked private frame export
A reusable exporter now binds the saved emitted CPU/phase traces, forward
accounting, full-frame comparison and state/transition assertions before writing
the checked host PPU's PNG and adjacent provenance. Reference preparation and
execution/export commits remain distinct. The optional nonuniform guard rejects
blank transitions before replacing an existing image. The two-interval original
emitted homebrew also checks successful export, rejection of a failed transition
and rejection of a changed trace hash without replacing the preceding PNG:
two integration tests pass in 233.55 s. The actual white transition also rejects
the nonuniform guard without replacing the existing export.

## Exact short-period numeric reuse
The new, optional `--loop-cache` qualifies two-to-eight-record periods through
physical inference and complete recurrent/history/next-token equality. It replays
literal numeric deltas and transcripts at each intermediate boundary; it computes
no guest opcode result. Every peripheral T-cycle still runs. External events,
access changes and restore invalidate reuse. Native operator caches are lazily
invalidated before physical inference resumes; coefficients and tensor arithmetic
are unchanged. `--idle-cache` retains its preceding single-record behavior and
both options remain off by default.

Six polling-program differentials cover every intermediate model bit and CPU/bus
record under timer/joypad IRQ exit, DMA, PPU, quiet waits and a fast timer that
prevents reuse. Initial tests: seven passed in 73.15 s; a changing/wrapping counter
rejects false PC-only reuse in 9.87 s. Eight-record stock-HF physical replay
passes in 228.86 s. Native numeric-cache/profile/restore checks: three in 8.71 s.

The actual 1 MiB recurrent-memory poll also matches complete state and transcripts:
41 records / 380 T, 22 reused records / 879 forwards, 772 actual forwards versus
1,651. This first functional qualification overlaps the existing commercial-frame
run; the later paired measurements below replace its timing evidence.
See `docs/IDLE_CACHE.md`.

## Verified visible post-evolution frame
A later ordinary-input reference condition displays the genuinely evolved
Charmeleon's stats. From that disclosed start, actual emitted execution completes
one entirely new 70,224-T frame. Every CPU record and bus phase matches the
independent scalar reference. A separate replay of the embedded 329,034-frame
reference recipe and one further frame matches all 23,040 pixels and seven
selected species/level/HP/battle/party bytes. The exported frame visibly contains
the Charmeleon portrait, level 16 and 48/48 HP; it replaces the white transition.
The PNG and adjacent hash-bound provenance remain private and were inspected.

All 8,773 records execute physically: 317,134 output tokens, 35,846 input tokens,
352,998 forwards including prefill/inputs, zero reuse. Total 74,788 T; frame
boundaries 4,560 and 74,784. Setup 4.041146 s; execution 1,618.294788 s; snapshot
I/O 2.380063 s. Qualification overlapped, so these are functional costs rather
than a controlled speed measurement. Exact CPU/phase/frame hashes remain private.

This is a separately prepared display interval, not continuous emitted menu
navigation from the earlier species transition. The earlier compiled interval
independently proved both Charmander-to-Charmeleon species changes. Host PPU,
reference preparation and separate execution/export commits remain explicit.
There is still no verified compiled title/boot frame or authentic trade proof.

## Maintained full-memory performance evidence
After the visible-frame run finished, alternating pairs on the maintained tensor
kernel compare the same 128 steady records with physical inference and exact
reuse. JR -2: 22.076079 / 20.064133 s physical, 3.416185 / 2.266500 s cached,
7.42x mean. Three-instruction HRAM poll: 19.952383 / 18.328810 s physical,
6.736647 / 4.963267 s periodic, 3.27x mean. Every final model bit, host state and
complete CPU/bus/input transcript agrees. Shared load, per-run setup and physical
qualification are separate in `docs/PERFORMANCE.md`; these remain waiting programs.

A reusable private prepared-program benchmark also checks the same early stats
segment in four alternating runs. All traces/state agree, but neither optimized
run reuses a record: no active-game speedup is claimed from their timing variation.
Inspection of the already checked full-frame trace finds a dominant nine-record
wait beginning at record 1,045, beyond the first cache bound and measured early
segment. This is the next measured optimization target. A disk restore explicitly
inside a reused period also passes every subsequent boundary comparison (19.36 s).


## Longer exact periods and checked-resume measurement
The optional numeric-period bound is now sixteen records. A single generated-PC
return nominates a candidate; the entire next period still executes physically
and must close every recurrent/history bit and the next token. Removing the
extra preceding PC cycle does not remove any numeric proof. All ten periodic
tests pass in 182.39 s, including the separate stock-HF physical replay, a
nine-record poll, disk restore during reuse and genuine IRQ exit.

The private benchmark can resume a validated emitted checkpoint. Its physical
warmup, measurement forwards and resumed prefix are reported separately; proof
qualification stays inside measured execution. A new physically executed seed
at the real nine-record sound wait contains 1,045 records / 9,500 T. Its complete
CPU/bus/input prefix matches the existing checked visible-frame run exactly.
Four alternating continuation runs agree in complete model bits, host state and
input/CPU/bus transcripts. For the same 32 physical warmup plus 256 measured
records, physical execution takes 27.636996 / 27.263486 s and periodic execution
28.493803 / 27.662485 s. Only five records / 198 forwards are reused: measured
physical forwards fall from 10,249 to 10,051. The small reuse does not repay
qualification overhead; no game-wait speedup is claimed. Setup, checkpoint load
and physical warmup are separate in the private report. These results motivate
filtering nominations that peripheral events will inevitably interrupt.


## Peripheral lookahead before numeric qualification
A speculative host-only lookahead now filters candidate periods before copying
full model state. It uses the previously observed period duration, ticks every
T, rejects peripheral events/access changes and rolls back every host field.
The successful path still needs complete physical numeric closure, and actual
replay still checks every T-cycle. No CPU result is supplied by lookahead.

The eleven-test periodic suite passes in 205.97 s, including stock HF replay,
all intermediate model bits, disk restore, real IRQ exit and a nomination that
would cross the next DIV change. Alternating timing on the same checked real
nine-record wait finishes with identical complete state and transcripts. Each
cached run rejects 25 doomed nominations and attempts four physical numeric
qualifications, reusing five records / 198 forwards. Cached wall times are
26.608373 / 26.544925 s; physical controls 36.596484 / 31.725652 s. The controls
vary substantially from the preceding pair, so these raw measurements do not
isolate a causal game-runtime speedup. The earlier negative timing remains
recorded; every T and full physical closure are still required.


## Fused residual/RMS qualification
The generic C kernel now retains the normalization inverse only when the
existing residual update leaves every input bit unchanged. It adds no input
copy or second scan, preserves the full reduction tree on change, and recomputes
weighted outputs on every normalization. Four native/NumPy checks pass in
6.74 s, including unrounded embeddings, signed zero and numeric-state restore.
Four alternating pairs on both original full-memory programs match complete
model state and traces. Mean steady CPU improvements are 1.088x / 1.093x;
setup, seed and wall costs are separate in `docs/PERFORMANCE.md`. This is a
maintained optimization after eight expanded tests pass in 486.12 s: arithmetic
edges, separate stock-HF CPU and write/IRQ checks, every base/CB opcode path and
both actual full-frame homebrew profiles against the independent C renderer.
No gameplay FPS is inferred.

Private ordinary-input reference preparation has legitimately completed Oak's
parcel/Pokédex cutscene, purchased one Poké Ball and restored the evolved party
at a Pokémon Center. This advances trade preparation only; no emitted trade or
new compiled boot/title proof follows from those reference-only inputs.


## TMA reload hardware observation and continued boot
An additional original emitted-CPU fixture adapts the pinned Mooneye TMA-write
experiment. Independent expected C/D/E/L values `FE / 7F / 7F / FE` agree,
distinguishing writes within and after the reload window. Both TIMA and TMA
fixtures now check fetch/read/write phases independently at every instruction.
Two tests pass in 18.55 s; the existing host behavior needs no change. MIT
attribution and exact source links remain in `docs/DMA_TIMER.md`. This is
selected hardware-observation coverage, not an upstream ROM/suite pass.

Uninterrupted private compiled boot resumes its original 8,254-record / 82,604-T
checked prefix under the published RMS kernel. Its first additional 1,024-record
checked snapshot has reached 9,278 records / 90,792 T with zero completed frames.
The bounded continuation remains running, with periodic validated snapshots.
This is independent of reference-prepared evolution/display intervals; no
compiled title or completed boot is claimed. The verified visible Charmeleon
export remains preserved outside Git.


## DIV-trigger qualification and an explicit timer gap
A new 34-record actual emitted fixture obtains D/E = `0A / 0B` from repeated
DIV writes, matching the pinned independent hardware observation. All CPU
registers, writes, cycles and fetch/read/write phases agree with the scalar
reference. TIMA/TMA reload fixtures share the same phase-checking harness.

The rapid-toggle composite probe exposes a remaining gap: actual BC = `FFD8`,
hardware = `FFD9`. The timer request arrives during the next DEC BC and the
compiled CPU subsequently acknowledges it at vector 0050. This is recorded as
a strict expected failure restricted to the hardware-result assertion, not
a pass or a changed hardware expectation. Bus-edge/IRQ timing needs further
investigation; no production behavior was patched to force agreement. The
four-case timer run reports 3 passed / 1 expected failure in 51.52 s while the
independent uninterrupted boot continuation remains active.

Ordinary-input private reference preparation has beaten Brock, obtained the
badge/TM and healed the level-18 Charmeleon. This prepares later authentic trade
inputs only; it does not claim emitted navigation or trade.


## Exact sparse residual traversal
The native tensor kernel now omits structural +0 residual rows only after a full
pass proves all current inputs rounded, finite and free of negative zero. Any
exceptional result restores full traversal. Existing matrix row adjacency
selects coefficient support; no CPU opcode, address or guest state controls the
optimization. Residual projections also avoid copying their entire output into
a disposable buffer. A direct arithmetic probe checks every output bit and
change decision, including exceptional and unrounded inputs.

All 13 qualification tests pass in 474.06 s: native/NumPy state replay, arithmetic
edges, two stock-HF paths, every base/CB path and both compiled full-frame
homebrew profiles against the independent C renderer and coordinate formula.
Two alternating full-memory screening pairs preserve complete numeric state and
CPU traces. Mean steady CPU costs are 1.452022 / 1.103488 s for boundary17 and
0.422432 / 0.303588 s for store5 (published / candidate); setup is separate. The
uninterrupted boot overlaps screening, so no isolated speedup is claimed yet.
Raw wall costs, setup and the deferred controlled comparison are in
`docs/PERFORMANCE.md`. The candidate is retained after functional qualification.

The separate uninterrupted boot still uses its frozen earlier kernel and has
passed 19,000 total checked records with zero complete frames. Its next budget
completion will permit isolated timing of the new kernel before continuation.
The verified visible Charmeleon export is unchanged.


## Consistent beginning-of-M-cycle bus sampling
An optional emitted coefficient profile now samples all fetches, data reads and
writes at their M-cycle beginnings. CPU durations, boundary IRQ selection and
host timer/DMA code are unchanged. `compile --bus-start` enables all bus phases;
old checkpoints retain their end-of-M convention and saved coefficient identity.
The independent scalar bus checks the corresponding access clock, including
internal idle cycles and final tails. Validation restores derive the mode from
the bound checkpoint rather than from unchecked scalar snapshot fields.

Actual emitted rapid-toggle execution now matches hardware BC=`FFD9` in 321
records, reaching the timer vector and generating early ACK. The old profile's
`FFD8` remains an explicitly restricted expected failure. TIMA/TMA reload and
DIV-trigger expectations pass with both profiles: 7 passed / 1 expected failure
in 108.62 s. The new profile also matches stock HF store/load/IRQ execution;
all 501 legal base/CB paths and two negative phase controls pass (3, 70.43 s).
DMA source aliases and pending disk replay pass for both profiles, and all eight
fresh/restart end-boundary cases pass (59.44 s). The initial DMA rerun exposed
an empty-ROM test harness error before inference; using the original padded
reference ROM corrects it. No hardware expected value was changed.

The start-of-M homebrew proof passes all 23,040 independent C/formula pixels and
every CPU/bus phase (1, 151.85 s). Its LCD write is T=496, complete frame T=70,720,
and interval exactly 70,224 T; 2,985 records / 125,076 generated tokens, no reuse.
Private checked-snapshot replay also passes with the new profile (1, 11.16 s).
These are scoped observations, not general silicon or commercial compatibility.
The older full-frame profile also passes the strengthened independent access
checker (1, 277.37 s); timing variation is not a profile speed comparison.
Linked scheduling currently rejects the new sampling profile explicitly;
adapting and qualifying both linked routes is the next bus integration gate.

The separate uninterrupted cartridge run has completed its next 16,384 checked
instructions: 24,638 total / 213,672 T, LCD off, zero completed frames. The CPU
and bus-phase hashes and full resumable model state are retained privately.
Execution used the earlier RMS kernel; its 2,055.602702 s execution and
29.720639 s saving overlap functional work and are not an isolated benchmark.
The sparse-residual kernel's controlled comparison is next, before continuation.
The meaningful verified compiled Charmeleon export remains unchanged.


## Controlled sparse-residual measurement
Four alternating pairs on the same two original full-memory programs run with
no other project inference or reference advancement. All 16 complete numeric
states, positions, traces and record/token/T counts agree. Boundary17 mean
steady process CPU improves 2.037906 to 1.726535 s (1.180x); store5 improves
0.603110 to 0.507515 s (1.188x). Mean wall costs are 3.975163 to 3.090865 s and
1.147578 to 0.965576 s. Every CPU pair improves; one store wall pair regresses.
Unrelated host load remains uncontrolled, and earlier incremental ratios are
not multiplied or converted to gameplay FPS.

Shared compile/emission costs are 17.780572 / 54.417440 s; C compilation,
executor setup, ROM reset, seed and instrumented profiling are separate in
`docs/PERFORMANCE.md`. Complete private raw pairs and source hashes are retained.
The maintained kernel already passed the 13-test stock-HF/native/reference and
full-frame qualification. Controlled measurement is complete; next work resumes
the uninterrupted boot and qualifies the new bus profile in linked execution.


## Linked sampling profiles and fresh-process proof
The new sampling profile now works in both serial schedulers. Matching-schedule
pairing requires equal profile edges; asynchronous pairing follows each peer's
own fetch/read/write schedule. Mixed pairing is rejected by the former before
either model advances. The common host clock relays bits and peripheral events;
every CPU result still comes from actual emitted tensors.

Twenty-four tests pass in 783.24 s across both profiles: matching/asymmetric
serial exchange and in-flight disk replay, fetch lengths, IRQ/stack, timer/HALT,
pending clock tails, failure recovery, mixed-profile DIV reads and serialized
CLI execution. The two CLI probes use full DMG address capacity and 32 KiB ROM,
not a new 1 MiB commercial proof. A stronger independent paired IRQ access
checker additionally passes both profiles (2, 28.73 s). All linked CPU access
clocks are checked independently. Mixed-profile replay compares every numeric
model-state bit and position as well as transcripts and host state.

New-profile serial results retain expected opposite bytes 69/96, eight edges,
394/394 records at 4,196 T (matching) and 394/468 at 4,212 T (asymmetric).
Different sampling profiles may have different intermediate CPU traces; exact
replay is required within each profile. No commercial trade or silicon serial
divider-phase claim follows. Details are in `docs/PHASED_LINK.md`.

Controlled residual timing and the linked gate are complete. The uninterrupted
commercial boot next resumes its original end-of-M checked state under the
maintained sparse-residual kernel; it will not silently change bus profiles.
Ordinary-input reference preparation has reached Mt. Moon's basement with the
authentically levelled party, but no Kadabra or emitted trade is claimed.

## Projection copies removed and boot continuation checked
The tensor kernel now reads projection/convolution caches directly and keeps
nonlinear products in separate scratch. No arithmetic ordering, bf16 boundary,
model-state format or CPU/host responsibility changes. Thirteen selected cases
pass: native/NumPy and arithmetic (8, 9.51 s), every base/CB path (1, 59.79 s),
stock-HF CPU and both timed bus profiles (3, 379.16 s), and the independent
full-frame homebrew (1, 129.31 s), including every pixel and CPU/access phase.

Four alternating full-memory pairs run with no other project execution. All
16 complete numeric states, positions, traces and counts agree. Boundary17
mean steady CPU falls 0.838792 to 0.607491 s; store5 falls 0.248397 to 0.191552 s.
Mean wall costs fall 0.878832 to 0.627856 s and 0.258323 to 0.200731 s. One store
pair regresses; unrelated host load is uncontrolled. Setup, reset, seed and
profiling remain separate in `docs/PERFORMANCE.md`. No FPS claim follows.

The uninterrupted Red boot separately completes another 4,096 exact CPU/access
checks under the previously published kernel: 28,734 records / 246,440 T,
PC=1F85, LCD off, zero completed frames. Setup/execution take 14.388721 /
454.706028 s; saves add about 11.94 s and functional work overlaps. Full model
state and proof hashes remain private. This is still initialization, with no
compiled title or continuous boot frame claimed. Next: complete the reusable
NumPy/native paired benchmark, then resume this state and private trade
preparation. The verified visible Charmeleon export remains unchanged.

## Current whole-backend full-memory measurement
The reusable `benchmark --backend compare --repeat 2` command passes both
alternating NumPy/native pairs, independently checks each SM83 trace and
compares all numeric-state bits, next token, position and counts. Both original
1 MiB workloads and trace hashes are unchanged. Mean steady wall is
57.054297 / 0.898934 s for boundary17 and 15.303925 / 0.270300 s for store5
(NumPy/native): measured ratios 63.469x / 56.618x. Mean process-CPU ratios
are 64.025x / 58.540x. All eight complete states and traces agree.

No other project inference or reference advancement overlaps measurement;
unrelated host load is uncontrolled. Compilation, emission, executor setup,
reset and seed are separate in `docs/PERFORMANCE.md`, including native's slower
ROM reset. Ruff checks pass. These are bounded original-program results, not
commercial phased-workload speed or gameplay FPS. The earlier 6.5–6.8x result
above remains historical evidence for its earlier kernel.

Compiled boot now resumes the same checked 28,734-record state with an 8,192
record budget. A separate full-capacity start-of-M checkpoint is being emitted;
the uninterrupted boot retains its original coefficient sampling profile.

## Full-capacity title display proof
A new beginning-of-M checkpoint covers the full 1 MiB MBC3 cartridge and DMG
memory. It has 176 layers, 5,813,310 nonzero parameters, 446,800,176 serialized
bytes and a 68,998,283,264-byte dense bf16 estimate. Local compile/emission/save
takes 31.502811 s with measured peak process RSS 3,353,362,432 bytes. Generated
coefficients and all commercial state remain ignored/private.

The first actual title transition interval passes all CPU/access checks and all
23,040 independent C pixels. A later, visibly complete title display interval
also passes: 16,820 records, 591,490 generated tokens, 39,836 input tokens and
74,708 T total. Frame boundaries are 4,476 / 74,700, exactly 70,224 T apart.
All new pixels and the stable title-Pokémon byte agree across emitted execution,
independent scalar CPU and C replay. Setup/execution/save take 3.883112 /
224.547175 / 0.963913 s during functional work, not a controlled benchmark.
There are 13,434 proved fixed-point records, 497,058 reused forward tokens and
134,286 actual forwards including input/prefill. No host opcode executes CPU
work. The disclosed host PPU supplies rendering.

This is an actual compiled title display interval from an ordinary-input,
reference-prepared start at reference frame 1,380. It is not uninterrupted
compiled boot. Private `latest-compiled-title.png` and adjacent provenance are
exported from the checked model snapshot; the visible Charmeleon export remains.
The separate uninterrupted boot reaches 36,926 records / 311,976 T, PC=1F80,
LCD off and zero completed frames after its 8,192-record budget. Every CPU/access
check passes; execution/save cost 571.657732 / 23.603106 s overlaps functional
work. Its state and exact proof hashes remain private for continuation.

Ordinary-input trade preparation has beaten both Mt. Moon exit trainers,
collected a fossil and reached Route 4 with the authentically levelled party.
No Kadabra, commercial serial exchange or Alakazam proof is claimed yet.

A complete-normalized-output cache candidate is rejected after four controlled
alternating pairs. All 16 states/traces and nine distinct numerical cases pass,
but three boundary CPU pairs regress and mean store5 CPU rises 0.163924 to
0.172877 s. Candidate code/tests are removed; the qualified cache-view kernel
is retained. Boot resumes its checked state for another bounded 8,192 records;
reference trade preparation continues from Route 4.

The next uninterrupted boot budget passes all 8,192 CPU/access checks: 45,118
records / 377,516 T, still LCD off and zero frames. Execution takes 423.012035 s
with snapshot I/O separate; full private state and proof hashes are retained.
It continues across the next budget. Reference preparation is now healed and
supplied in Cerulean, with its Rival battle underway; it remains reference-only.

## Fine scroll fidelity and uninterrupted continuation

The disclosed PPU now retains SCX's initial low three bits throughout a line,
including sprite stall alignment. A mid-line fine-scroll write affects the next
line. Both actual compiled-write profiles pass 114 exact CPU/access comparisons
and the two-line coordinate formula. Snapshot schema 8 preserves the latch;
ambiguous legacy active-transfer states reject before any model/host mutation.
LCD-off, VBlank and other inactive-transfer legacy states remain admissible.
Exact initial-discard races, coarse-scroll fetch latency and full FIFO behavior
remain unqualified. Details and pinned research are in `docs/FRAME_PROOF.md`.

Twenty-one selected raster/window/peripheral/serial cases pass (23.69 s).
Two stronger compiled snapshot cases plus the independent full-frame homebrew
pass (3 cases, 82.89 s). The latter still has 2,985 actual records / 125,076
tokens, every CPU/access check, exactly 70,224 LCD T-cycles and all 23,040 C and
formula pixels. No idle skipping is used in that homebrew proof. Ruff passes.

The preceding uninterrupted boot budget reaches 53,310 exact records / 443,048
T, PC=1F85, LCD off and zero frames. Setup/execution/save are 6.714551 /
431.307621 / 29.232491 s during functional work. Exact hashes and full state are
private; the next budget continues this checked state and the original
end-of-M coefficients. The separately verified visible Charmeleon and prepared
title exports remain unchanged; no uninterrupted compiled title is claimed.

Ordinary reference preparation has beaten the Cerulean Rival and healed the
level-23 Charmeleon normally. It now reaches Route 24. No Abra, Kadabra or
commercial trade proof is claimed. A separate read-only plan shows that 600
released reference frames from the pre-damage source reduce enemy HP 20 to 17
but wait at a dialogue prompt. A continuous full-turn proof therefore still
needs checked ordinary button acknowledgements; it is not blocked by ROM data.

## Checked controller scripts

The validator now executes ordinary button scripts across bounded budgets and
atomic private snapshots. A pending action retains its absolute frame deadline
and press/release state. Resume requires `--continue-actions`; starting another
script is allowed only after the previous one completes. No reference CPU
result, RAM edit or reference pixel supplies model execution. Every generated
CPU record and bus access remains independently checked.

Both emitted profiles pass the original RIGHT/read/release/read fixture,
including complete numeric-state, trace, phase and one-wake equality after
disk resume. A separate-process beginning-of-M CLI round trip passes (21.42 s).
Strict script guards, completed-script no-op, the existing checked STOP-wake
case and both plain snapshot profiles pass. Ruff and diff checks pass. Usage
and frame-clock boundaries are in `docs/PLAYER.md`.

A private, ordinary-input C plan now encloses Scratch damage and the enemy's
Tail Whip before returning to FIGHT: 58 actions / 464 reference frames, enemy
HP 20 to 17, player defense stage 7 to 6. Its source, action bytes and hashes
remain private. This is reference planning, not a compiled full-turn result;
C VBlank button deadlines differ from the controller's LY=0 deadlines. The
next actual compiled interval will use the declared script and preserve its
own exact scalar CPU/access proof. Trade preparation has also legitimately
cleared Nugget Bridge and the Rocket; Abra/Kadabra remain pending.

The next immutable-embedding normalization cache passes numerical tests and
all eight screening states/traces, but saves only about one percent of
normalization reductions and establishes no performance benefit. It is removed;
the qualified cache-view kernel stays in use. Screening is explicitly concurrent
with functional work, as recorded in `docs/PERFORMANCE.md`; it is not a new
controlled speed claim. Uninterrupted boot and the actual scripted battle
interval continue without interruption under the maintained kernel.

Uninterrupted execution reaches 69,694 checked records / 555,048 T-cycles
with LCD still disabled and no generated frame. The latest 16,384-record
budget takes 1,289.060678 s execution, 7.911271 s setup and 48.716805 s
snapshot writing during concurrent functional work. CPU trace SHA-256 is
`acf7860b645a58c314ce43bae2b3bc3330fb696aba12fd86a3d0148e372d2314`;
phase trace is
`e0ecd81c26dce793da7dd7d6f4dd7165d6a610a793888b8fc7559995fe15a4fd`.
The next bounded continuation retains the exact published cache-view kernel
while a separate arithmetic candidate is screened. This is continued cartridge
initialization, not a compiled boot/title-frame claim.

A separate 256-record active cartridge interval is profiled from the same
checked initial state in two alternating fixed-point/periodic-cache pairs.
All four final numeric states, positions, host fields, input records, CPU traces
and phase traces agree. Neither policy reuses a record or nominates a period;
the periodic policy supplies no benefit here. The first physical pass spends
23.326250 s in forward, including 8.972219 s projection, 3.273564 s RMS,
2.215336 s convolution and 3.498268 s gated delta. Its output projection alone
takes 3.767048 s. These are instrumented diagnostics concurrent with functional
runs, not an isolated speed comparison or gameplay throughput claim.

The next maintained native increment shares exact output-projection addition
prefixes. The full phased matrix's 172,032 coefficient terms become 24,590
shared non-root nodes without reordering a row's arithmetic or changing bf16
rounding. Original full-memory and active-cartridge screening states/traces
agree. The two active 128-record process-CPU pairs measure baseline
12.009578 / 11.654913 s versus prefix 9.848590 / 9.136465 s; these overlap
functional work and are not an isolated performance claim. Setup, source
restoration, original-program results and negative RMS experiments are recorded
separately in `docs/PERFORMANCE.md`.

Seventeen focused qualification cases pass: nine native/arithmetic checks,
six ISA/stock-HF checks and both actual full-frame homebrew profiles. The
full-frame cases retain all scalar CPU/access and independent C-pixel checks.
Existing long-running boot/battle budgets retain their already loaded kernel;
the qualified prefix operator is available for subsequent continuations.

Reference-only trade preparation has now caught an Abra through ordinary
unmodified gameplay and healed both party members. Its captured level is 10;
Kadabra training, authentic link trade and Alakazam remain pending. No compiled
capture claim or game-state edit is involved. Private source/replay receipts
remain outside Git.


The uninterrupted cartridge path now reaches 86,078 checked records / 664,272 T,
with LCD still off and no generated frame. Its latest 16,384-record budget uses
1,130.008649 s execution, 7.809298 s setup and 52.980774 s snapshot writing while
functional work overlaps. CPU trace SHA-256 is
`b691b39ede25b20788b5ae3d0442574e9bc7dcc7430259ff515232e044270d23`;
phase trace is
`bc144fb0e834d0996b94c182644a26a53be8a3a0eb670b16695eb31fb663ee1b`.
That budget retains the previous cache-view kernel. Its next continuation uses
the qualified prefix kernel. This is initialization evidence, not a compiled
boot-frame claim.

Completed checked button scripts now have an explicit independent C-frame
comparison mode. Strict saved-plan/clock/count checks reject partial or altered
scripts before reference advancement. Private frame exports bind the checked
controller, execution report and replayed plan. An original held/released RIGHT
polling guest passes all scalar CPU/access checks, all 23,040 C pixels and its
0-to-42 WRAM transition. The new scripted proof and unplanned-input rejection
pass together in 87.81 s; the existing released-frame and transition-argument
cases also passed during qualification. C VBlank and compiled-host LY=0 input
deadlines are disclosed as different clocks, not exact input-cycle equivalence.
The ongoing commercial script remains incomplete; this tool qualification does
not assert a complete cartridge turn.


Native fixed-point candidate capture now stores and compares every numeric byte
in C, reducing Python object/comparison overhead without changing tensor math
or cache eligibility. Fifteen qualification cases pass: five native, eight
no-cache/reference/stock-HF idle and both actual full-frame homebrew bus profiles
(the latter in 97.22 s, including all 23,040 C pixels and coordinate checks).
Four alternating 512-record full-memory pairs retain identical complete state
and traces. Mean wall is 4.784201 versus 4.724459 s and process CPU 4.580077 versus
4.464337 s; one pair regresses. These overlapping screens support only a modest,
noisy result, not another isolated speedup claim. Exact evidence and setup costs
are in `docs/PERFORMANCE.md`.

Both ongoing long runs encounter safetensors' bounded header limit when writing
growing exact trace metadata (`Error while serializing: header too large`).
Atomic writes preserve the previous durable states: uninterrupted boot 86,078
records and the prepared button-script run 106,496 records. The issue is snapshot
storage, with no observed CPU/phase mismatch. A trace-packing/tree-storage fix is
under qualification; neither failed save is a completed cartridge gate.


The header-limit fix now passes three checkpoint tests, including an original
120,000-record trace, exact nested sequence/scalar types and legacy loading.
New private snapshot containers store packed int64 trace tables and a compressed
JSON tree tensor; safetensors metadata stays small. No trace is dropped and model
coefficients/arithmetic are unchanged. Both real durable states migrate with
every field, container type, numeric byte and trace checked for equality before
atomic replacement. The 86,078-record boot file shrinks from 334,022,312 to
269,198,260 bytes; the 106,496-record scripted file from 332,946,488 to
274,221,301 bytes. Observed migration writes take 1.375736 / 1.278276 s;
these are functional measurements, not controlled snapshot speedup claims.
Their exact pending controller and CPU/peripheral states remain intact, ready
for continuation. The prior header failure no longer blocks snapshot storage.

The generic gated-delta decay cache is now qualified: eleven native/arithmetic
cases pass in 9.56 s, ten expanded ISA/stock-HF/phase cases in 750.52 s, and both
actual full-frame homebrew profiles in 143.84 s. Every frame retains scalar
CPU/access checks, all 23,040 independent C pixels and coordinate expectations.
The cache reuses only bit-identical rounded operands, including signed zero and
NaN payloads; it supplies no guest semantics. Sixteen uninstrumented full-state
screens and two separate diagnostic runs agree. The original full-memory programs
and active 128-record source retain separate setup/restoration measurements in
`docs/PERFORMANCE.md`. Active-source mean wall is 9.596289 versus 8.393726 s;
process CPU 8.999489 versus 8.127688 s. Concurrent load and variable gains limit
these to screening results, with no compounded speedup or FPS claim.

Both long continuations have successfully written new-format durable snapshots
past their former header failure. Uninterrupted initialization has passed 107,390
checked records / 809,276 T, LCD still off, with no generated frame. The prepared
button script has passed 212,160 records / 975,432 T and fourteen host frames;
its complete declared action plan remains pending. These are live checked
progress observations, not completed boot or full-turn proofs. Existing runs
retain their already loaded qualified kernel until their next safe continuation.

A separate paired C byte oracle now qualifies original homebrew serial exchange
without feeding either compiled CPU. Ten tests pass in 23.66 s: six byte/clock
orientations, both-external waiting, dual-master rejection, no-wake HALT rejection
and an actual emitted pair. The compiled pair executes 396 checked CPU records
per peer through 4,232 shared T-cycles, exchanges 69/96, records eight host cable
edges and matches separate C SB/SC/serial-IRQ/WRAM results. Every compiled CPU
record and bus access also matches its scalar phase reference. Reference errors
stop subsequent stepping. Byte callbacks do not establish equal edge clocks,
late-start behavior or commercial trade; those limits remain explicit.
The existing pinned CPU and preparation adapters are unchanged, preserving
private recipe identity. Authentic Kadabra preparation/trade is still pending.

The linked-byte proof now covers consecutive transfers as well: 789 emitted CPU
records per peer / 8,424 T-cycles / sixteen host cable edges, with received
sequences 69/CC and 96/11 matching the independent C pair and every scalar
CPU/access check. Eleven linked-reference cases pass in 50.64 s. This strengthens
byte sequencing evidence without claiming commercial trade or silicon timing.

The native kernel now omits sigmoid conversion for value heads whose output
coefficients are all zero, using the existing active-head support. Active heads
keep the same expression and bf16 rounding. Eleven native/arithmetic cases pass
in 14.56 s, five stock-HF phase cases in 479.72 s, and both actual full-frame
profiles in 152.62 s. The separately qualified consecutive-link suite also
passes with this kernel. Sixteen original/full-memory and active-cartridge
screening states and traces agree. Active-source mean wall is 10.594885 versus
10.342482 s, process CPU 9.756296 versus 9.540847 s, with individual regressions;
these are small, variable concurrent results. Full measurement scope and setup
costs are recorded in `docs/PERFORMANCE.md`. No isolated speedup is claimed.

The original DMA-to-frame proof now passes both emitted bus profiles, including
recurrent OAM readback through the guest CPU (two tests, 179.56 s). The guest
writes all source OAM bytes and its HRAM routine itself, executes DMA from HRAM,
reads FE05 back into WRAM as 16, then enables the LCD. Each run checks all 3,584
CPU records/access phases, 147,168 generated tokens and 26,045 explicit input
tokens. All 23,040 pixels match the independent C renderer and coordinate
formula. Each complete LCD interval is 70,224 T; end/start sampling enables at
T=5,388 / 5,384 and completes at T=75,612 / 75,608. CPU trace SHA-256 is
`92f3ace46a31ae343c95882bda4f7eeec74a3cf5985201ea3d6706ad025c5d43`;
pixel hash is
`66cf926a9839876b9d5f6d78856dc03da48cc5f6350651130480941328dc669c`.
Setup takes 5.364022 / 5.838334 s and execution 80.992075 / 83.696891 s during
concurrent work. No idle reuse is used. Stable C pixels do not independently
qualify DMA bus-edge or collision behavior; those limits remain explicit.

Uninterrupted boot completes another 32,768-record budget: 118,846 checked
records / 891,520 T, LCD now enabled but zero complete frames at that save.
Setup is 9.563488 s, execution 2,061.069985 s and exact snapshot writes 53.978535 s.
CPU trace SHA-256 is
`a505ee24d8771dbe6c802287d0aeb48814d0fea5ec04dae61f6c2511447c8d65`;
phase trace is
`83ae8b376989570dbb948d5d7b79cd216f7e0ce0f466cc8a905c2f42abf29d64`.
The next continuation pins the published active-head runtime and has produced
its first host frame with every CPU/access record checked. Independent boot
pixel comparison and meaningful uninterrupted title output remain pending.
Prepared compiled title/post-evolution exports retain their separate provenance.

The generic key/query support cache is now qualified: eleven native/arithmetic
cases pass in 13.01 s, ten expanded ISA/stock-HF/phase cases in 802.49 s, and both
actual full-frame profiles in 157.87 s. The two DMA-to-frame cases above also
pass under this candidate. Pending query/key convolution writes invalidate the
derived support; reset/restore rebuild it. Actual values and recurrent arithmetic
remain unchanged. Sixteen full-state original/full-memory and active-cartridge
screens plus two diagnostics agree exactly. Active 128-record mean wall is
10.736150 versus 9.128604 s, process CPU 10.174368 versus 8.449818 s, with setup
and restoration excluded. Separate instrumented gated-delta time is 2.316924
versus 0.442157 s. Concurrent work limits these to screening evidence; complete
costs and receipt hashes are in `docs/PERFORMANCE.md`. Existing long jobs retain
their loaded qualified runtimes until a safe continuation.

A follow-up audit finds a support-cache rewind edge: removing the last
unprojected key-history row leaves no pending convolution to invalidate that
head. A signed-zero recurrent-state fixture reproduces a bit mismatch before
the fix. Numeric invalidation now clears every head's derived support before
rebuilding convolution work. Twelve native/arithmetic tests pass in 10.60 s,
including the regression. Eight periodic physical/state/stock-HF cases also
pass in 162.42 s; all numeric state, phase inputs and outputs stay exact.
No mismatch was observed in the cartridge runs, which use fixed-point reuse
rather than in-place periodic numeric replay.

Uninterrupted initialization reaches two complete host frames at 135,525 checked
records / 986,832 T, with 4,936,812 generated tokens and 5,421,615 actual forwards
(no reuse). This continuation pins the published active-head kernel. Setup is
14.917263 s, execution 958.670349 s, saves 35.989608 s. CPU trace is
`bb586fe6bb2b56291a46695f945c4e3102f67d5557abaeb1146a448ea5844b43`;
phase trace is
`cfa4fcff380b4862ed95146e1cf5c4d4b2b6de48f430e469f8ad7bd11c3b578b`.
Both startup frames are white. A separate C replay also renders white after
its LCD enable; differing clocks and the uninformative image do not establish
a meaningful boot-image gate. Continuation toward later frames is active.
Ordinary-input reference play has reached level-16 Kadabra by normal evolution;
its private recipe/start advances preparation only, with no compiled trade claim.

The separate C byte oracle can now borrow legitimately prepared, isolated
reference contexts without installing CPU or party state. Ordinary controller
input and read-only frames are supported. Thirteen tests pass in 45.06 s,
including unchanged actual compiled one/two-byte exchanges and new original
prepared-guest/controller/frame/ownership checks. Idle ports are the default;
waiting external ports require explicit admission and do not establish prior
bit phase. Active internal clocks reject. Both owners remain open after cable
closure. Full details and byte-oracle limits are in `docs/PHASED_LINK.md`.
Two copies of the genuine ordinary-input Kadabra preparation are being replayed
privately for transport investigation; this is reference-only preparation.

The prepared compiled button script completes its latest budget at 368,640
checked records / 1,675,400 T / 24 host frames. Totals: 12,967,387 generated
tokens, 890,690 explicit inputs, 3,147,483 actual forwards, 289,476 reused idle
records. Setup is 8.696492 s, execution 3,338.897164 s, saves 304.781518 s.
CPU trace is
`78d0095551ac82a6a21af79642d5238b859032847ce1700f65c6077cef1cab66`;
phase trace is
`5973c9257f165ae7fbf6b74cd63ea13c9ea70e328a2f095393cbf510bce51bb5`.
The fourth declared action remains pending toward frame 32; the complete plan
still spans 464 frames. Continuation preserves the original end-of-M coefficients
and controller, using the qualified support-cache/rewind runtime. An incorrect
start-of-M launch is rejected by model-hash admission before execution or save;
the original snapshot and report remain intact. No complete-turn claim follows.

The private paired preparation reproduces a concrete C-byte-oracle limitation:
at relative peer clocks 6,296,236 / 6,296,244 T and 85/86 reference frames, the
game's negotiation rewrites an active transfer. The fail-closed callback reports
`cannot overlap transfers` before any byte exchange. The exact ordinary buttons,
pending action and failure receipt remain private. Neither party is edited and
no reference/compiled trade is claimed. This is an oracle engineering limit,
not an absent-asset or external blocker. A separately pinned per-bit reference
adapter is being qualified with original homebrew before commercial use.

An additional pinned SameBoy DMG-B reference now checks bit callbacks without
feeding the production CPU. Eight cases pass in 36.52 s, including two actual
emitted peer runs whose final bytes agree with SameBoy and the existing scalar
CPU/access and Peanut-byte checks. Independent one/two-byte clock orientations
use eight/sixteen internal edges; an original stripe frame and guest SRAM store
also agree. Its rapid-toggle timer ISR records `FFD9`, matching the hardware
observation and compiled start-of-M profile. The old end-of-M mismatch remains
explicit. Separate pre-execution battery admission passes in 4.06 s, rejecting
wrong size or live replacement. Source blobs, notices, clock units, acquisition
and precise limits are in `docs/SAMEBOY_REFERENCE.md`. No commercial trade or
equal edge-clock claim follows. The genuine Kadabra in-game save is now privately
checksum-verified; no party data was edited.

The optional bit reference now has bounded callback batching without Python
instruction dispatch. Ten qualification cases pass in 34.29 s, including
unchanged actual emitted-byte comparisons. Partial batches retain exact state;
connected contexts reject single-peer batching. Four callbacks match ordinary
`GB_run` stepping in clocks, all CPU-bus bytes and pixels. This exposed SameBoy
randomized power-on wave RAM; the declared oracle entry now zeroes it explicitly.
A private reference boot with the genuine game save reaches the title through
ordinary execution. It advances link preparation only; no additional compiled
boot or trade gate is claimed.

Shared bit-reference batching is also qualified: twelve SameBoy cases pass in
41.48 s. Both internal-clock orientations match manual lower-clock scheduling
for partial and complete bounded intervals, including every inspected CPU-bus
byte, rendered pixel, clock and run count. This is reference-only acceleration,
not host CPU execution in the compiled runtime. A genuine-save CONTINUE and
ordinary navigation reach the link counter with Kadabra still level 16; two
isolated replays are being attached through bit callbacks.

Longer private reference play exposed accumulated clock skew in relative batch
targets. The new skewed-attachment regression fails before the fix (104 8 MHz
units); a shared absolute horizon now bounds repeated-batch skew. All thirteen
reference cases pass in 38.51 s, including actual emitted-byte comparisons.
Replaying the same ordinary inputs with the correction reaches Trade Center
party selection; private receipts distinguish the superseded schedule. This
remains an instruction-stepped reference preparation, not compiled trade or
subcycle cable qualification.

The corrected independent bit-reference recipe completes a genuine Kadabra
trade and normal trade evolution on both isolated games. Both parties change
from `[38, 178]` to `[178, 149]` through game code; private final stats screens
show level-16 Alakazam, 49/49 HP. The ordinary-input recipe has 58 linked actions
after genuine-save CONTINUE and navigation, with 11,896 internal bit edges.
Final reference clocks are 1,365,759,552 / 1,365,759,560 in 8 MHz units. Inputs,
source hashes, reference images and receipts remain private. This establishes
a reference route and does not satisfy the compiled Kadabra trade gate. No
aggregate timing claim is inferred from replayed action durations.

Prepared execution now admits a narrowly declared zero-bit external serial
wait when its reference export proves no cable has ever been attached. A
read-only wrapper history flag cannot be reset by disconnecting. Internal
clocks, unknown history and legacy ambiguous states still reject; the byte
oracle polling counter is never imported as a bit phase. An original guest
initializes its own external port before export, then runs sixteen actual
emitted records with scalar CPU/bus agreement and no invented serial events.
That focused test passes in 21.39 s; sixteen reference-link/play tests pass
in 45.15 s. The two existing prepared tests also pass; a first draft rejected
the explicit Boolean while checking integer timing fields, corrected before
the successful focused run. Frame/export provenance qualification continues.

The final frame/export tamper regression passes separately in 62.65 s; it now
rejects a forged cable-history declaration. Six RAM/frame regressions also pass
in 113.33 s before that added tamper assertion. The genuine Kadabra preparation
is explicitly requalified under the new wrapper identity by replaying all
ordinary inputs: summary, CPU/RAM and every source pixel equal the preceding
source exactly (66.027866 s). No provenance guard is relaxed. Its private export
proves a never-connected external waiting port; a bounded actual compiled
prefix is next.

The admitted Kadabra link-counter input runs 256 actual full-memory records /
9,380 generated tokens / 2,408 T with scalar CPU/access agreement. Setup is
3.674553 s; execution 13.649018 s. CPU trace is
`389aeb654760a4ff4e2c7d027ad2f890b8e06995ccad6cf5b20660db49175541`;
phase trace is
`b00d2742f709830ec1d1f061db7f76ee5a49131df525092139f39a1acaa0b2d4`.
No new frame or transfer completes. Paired ordinary input now supports a shared
clock inside asymmetric records, without duplicate injection. Eight selected
controller/serial/IRQ/pending-tail cases pass in 50.93 s across both sampling
profiles. Four additional checked-pair tests pass in 13.05 s: pending-record
and independent-reference disk/in-memory restoration, exact numeric replay,
provenance rejection and fail-closed reference mismatch. The private paired
proof runner retains those checked cursors across bounded continuations;
its first commercial paired prefix is the next check.

Both isolated full-memory Kadabra peers complete 256 checked records each at
2,408 T, reproducing the single-peer CPU and phase hashes above. Each emits
9,380 tokens with 10,467 actual forwards and zero reuse; no cable edge or new
frame occurs. Setup/execution/snapshot costs are 5.553293 / 23.104088 /
0.673693 s. A disk continuation reaches 320 checked records per peer at 2,928 T.
The paired button controller passes seven action/checked-state cases in 18.77 s,
including exact numeric replay across a held-input disk resume, strict action
admission and rejection of a changed binding/deadline. Its clock quantization
is explicit. The private reference input sequence is next applied through this
ordinary controller; authentic compiled transfer/evolution remains pending.

Uninterrupted initialization finishes another budget at 201,061 checked records /
1,367,612 T / seven completed host frames. Totals: 7,297,136 generated tokens,
708,644 explicit inputs, 8,005,870 actual forwards, zero reuse. Setup is
10.499189 s and execution 2,529.356997 s, excluding durable saves. CPU trace is
`0fb247b3d4251554213e052762fa4106cd599a5a5b2e0cfad20bac61baa854c0`;
phase trace is
`c72b2b7baff2436422fe02dbef1c1fe5af670b601de74bae71ef626bdbdb54da`.
All seven frames remain white, with no meaningful boot-image gate. Continuation
toward 32 frames is active. Four frozen full-memory cache-screen runs also match
complete state/traces: 128 measured records each, zero periodic reuse, and slower
periodic execution. Exact separated costs are in `docs/PERFORMANCE.md`; this
candidate stays off for that segment. The paired compiled controller separately
resumes its genuine held A input and saved deadline; no transfer is claimed.

Token-level replay now removes a major paired waiting cost without replacing the
CPU. An opt-in native journal records literal physical tensor writes; reuse
requires a separately executed cycle to close every numeric bit and next token.
Every token still passes through ordinary phase scheduling, host peripherals and
the independent CPU/access checker. Changed inputs cancel replay before physical
inference; journals are bounded, local to one executor generation and absent
from saved checkpoints. The default remains physical inference.

The frozen full-memory paired wait compares four alternating exact runs, each
with 64 combined warmup records and 512 measured records / 19,028 forwards.
Physical execution is 26.745157 / 27.076846 s; tape execution is 5.030373 /
5.053228 s, with 17,464 reused forwards. All numeric bits, positions, controller,
reference/host state and input/CPU/phase traces agree. Setup and loading are
separated in PERFORMANCE.md. These concurrent-run measurements establish this
bounded improvement; no game FPS or compiled trade completion is inferred.

Qualification: native journal cases cover signed zero, dense updates, decay,
capacity overflow and stale/cross-owner rejection. Stock-HF plus phase checks
pass eight cases in 275.93 s. Sixteen tape cases pass across focused invocations
(8 in 84.51 s; 7 including stock HF in 235.48 s; one per-token comparison in
6.62 s). They include both sampling profiles, actual eight-edge cable exchange,
timer/joypad wake, bounds fallback, a changing-counter rejection, every replayed
intermediate numeric state, external numeric invalidation and partial disk
restore. Existing commercial boot, battle and genuine Kadabra pair budgets
continue under their already loaded qualified runtime; none is interrupted.

Both DMA-to-full-frame cases pass with the journal-capable native kernel in
141.01 s, including independent C/coordinate pixels and guest recurrent OAM
readback. No PPU feature is added by the numeric replay change.

Final native journal/arithmetic and checked-pair regressions pass nineteen cases
in 22.74 s. A separate 512-record instrumented paired screen identifies
1.287436 s in twenty derived-cache invalidations, versus 2.097048 s in 1,564
physical forwards (4.057490 s total wall time). These nested diagnostic times
are not a second throughput comparison. Reducing safe invalidation cost is the
next performance gate; complete numeric comparisons remain mandatory.

The next replay optimization retains the binding's conservatively admitted
convolution rows. External mutation still scans; scans retain old rows because
a valid older journal may restore their nonzero history. The new regression
covers both shifted-out history and a pending external mutation; it passes in
2.85 s. Fifteen native/journal/arithmetic cases pass in 11.72 s before that new
case. Four alternating full-memory paired runs remain exact: original full-scan
invalidation takes 4.110146 / 4.309659 s, retained rows 3.059900 / 2.832889 s for
the same 512 records / 19,028 forwards / 17,464 reuses. Setup and warmup are
separate in PERFORMANCE.md. Whole asynchronous/HF qualification and a distinct
uninterrupted boot screen continue before enabling this policy in long jobs.

The separate frozen uninterrupted-boot screen matches all four complete states
and traces but has zero nominations/reuses across 128 measured records / 5,038
forwards. It establishes no tape benefit; that active run retains its existing
policy. The paired held-input wait, by contrast, is dominated by generated HALT
records interrupted by PPU/DIV input traffic. The next candidate is explicitly
coalescing unobservable host-only IO changes during emitted HALT, with all
interrupts/cable/PPU ticks retained and a complete flush before wake execution.
It is not implemented or admitted by this checkpoint.

Final retained-support qualification passes all sixteen tape cases, including
stock HF, in 307.66 s. Native arithmetic and the additional admitted-row
regression remain exact. This qualifies the opt-in paired optimization only.

A default-off HALT delivery policy now coalesces only host DIV/STAT/LY and bus
restrictions. Every CPU record still comes from weights or proved numeric replay;
every peripheral/cable tick continues. Interrupt/serial/DMA-memory inputs remain
immediate, with queued host IO flushed before possible wake execution. Eager
and coalesced CPU/host/phase outputs agree; their IO input streams and numeric
mirrors intentionally differ during HALT. Four timer/checkpoint cases pass in
42.86 s; six joypad/serial/VBlank cases pass in 185.04 s across both sampling
profiles. Pending delivery survives disk replay; enabled machine snapshots use
version 5, while default eager snapshots retain version 4.

Six full-memory frozen wait runs match CPU/host/scheduler outputs, and all four
coalesced physical/replay runs match complete numeric and input/reference state.
For the same 512 measured records, eager physical execution is 28.616146 /
28.862684 s; coalesced physical 26.535458 / 27.797122 s; coalesced tape 0.539760 /
0.600074 s. All 18,944 measured coalesced forwards reuse a cycle physically
qualified during warmup. Loading/setup/warmup are separate in PERFORMANCE.md.
These bounded concurrent measurements establish no commercial trade completion.

The new original guest performs its tile drawing, WRAM initialization, HRAM DMA,
OAM recurrent readback, LCD enable and HALT through actual weights. Both full
70,224-T display intervals match every independent C/coordinate pixel, frame
SHA-256 `66cf926a9839876b9d5f6d78856dc03da48cc5f6350651130480941328dc669c`.
The two cases pass in 48.43 s. End-of-M: 18,214 checked records, 75,612 T,
6.061267 s setup / 15.144036 s execution, 649,350 reused / 27,358 physical
forwards. Start-of-M: 18,213 records, 75,608 T, 5.499845 / 17.264562 s,
649,313 reused / 27,358 physical forwards. Both guest-read transferred OAM byte
16 back into recurrent WRAM. The C renderer uses a larger explicit test budget
for HALT and remains a pixel oracle, not the PPU edge-timing oracle. Stock-HF
wake qualification is still running; long commercial budgets remain untouched.

Stock HF now passes the coalesced HALT/wake/IO-readback sequence (one case,
239.01 s), with exact physical/tape state and scalar access checking. Six
checked-pair/schema regressions pass in 26.59 s; three default checkpoint/boot
restores pass in 19.00 s. Two late tape-attachment cases pass in 19.98 s: an
asymmetric peer may already be inside a record; qualification starts at its
next boundary. The paired CLI exposes `--coalesce-halt-io` and `--forward-tape`,
records delivery state and reuse counters, and pins all involved runtime sources.
First coalescing admission requires complete peer boundaries; saved version-5
pending delivery then persists automatically on resume.

The private actual full-memory CLI executes two bounded 128-combined-record
budgets, reaching 6,560 then 6,624 checked records per peer / 56,464 then 56,720 T.
Each session physically requalifies a cycle and reuses 2,257 forwards per peer;
no cable edge or new commercial gate occurs. First setup/execution/snapshots:
7.240326 / 0.541013 / 1.930098 s; disk continuation:
7.912661 / 0.525112 / 2.152708 s. The held ordinary A input, original deadline and
queued DIV/STAT/LY/bus values survive without reapplying the action. The active
legacy commercial budgets continue; their next safe continuation can use this
qualified route. No uninterrupted boot-image or compiled trade is claimed.


Whole-record numeric replay now passes six asymmetric/single-machine wake and
disk-restore cases in 54.25 s (two flag/non-atomic cases passed in the preceding
run), eight timer/joypad/serial/VBlank cases in 192.50 s and unmodified stock HF
in 200.87 s. Both sampling profiles are covered. The first candidate guard
incorrectly required STEP after generated HALT; state/pixel comparisons passed
but reuse-count assertions rejected it. Admission now accepts the physically
generated STEP or HALT continuation. No failed candidate entered long runs.

Both actual guest DMA/full-frame atomic cases pass in 41.74 s, retaining all
23,040 independently checked pixels and recurrent OAM readback. End-of-M:
6.319783 s setup / 13.441206 s execution, 17,550 atomic records; start-of-M:
5.298188 / 12.555714 s, 17,549 atomic records. Record/T/token counts and frame
hash match the preceding per-token proof. The whole 70,224-T display interval
still runs the disclosed host PPU; no new hardware timing fidelity is claimed.

Four alternating frozen full-memory wait runs match all numeric, trace, host,
reference, scheduler, controller and pending-delivery state. For 512 measured
combined records / 18,944 reused forwards, per-token execution takes
0.623854 / 0.663769 s; whole-record replay takes 0.013041 / 0.012326 s.
Separate loading/setup/warmup evidence is in PERFORMANCE.md. A private actual
128-record CLI continuation physically requalifies, then reuses 61 records /
2,257 forwards per peer, reaching 6,688 checked records each / 56,976 T.
Setup/execution/snapshots: 6.665408 / 0.342399 / 1.028175 s. Ordinary input and
its original deadline persist. This frozen qualification branch is separate
from the active genuine Kadabra pair. No cable edge/trade or uninterrupted
commercial boot is established; active legacy budgets continue until safe
natural completion before upgrade.


The single-machine private validator now exposes the qualified token/atomic and
HALT-delivery flags. It rejects competing reuse policies, detached tapes and
foreign-machine tapes. Two checked original-homebrew action/restore/wake tests
pass in 11.41 s across both profiles; four existing action/CLI/default regressions
pass in 25.83 s. Initial fixture-only failures were an unpadded bus ROM followed
by a default-core ROM capacity mismatch; using a proper packed MBC3 fixture
resolves both. No runtime comparison failed.

The frozen actual battle prefix matches both entire private checked snapshots
bitwise after excluding only reuse counters: 860,288 cumulative records /
3,837,752 T / 55 host frames. Its 128-record physical versus atomic execution is
5.427815 versus 0.160961 s; setup 44.480045 versus 42.866459 s; snapshots
32.677088 versus 35.103575 s. One physical cycle qualifies before 125 literal
records / 4,625 forwards replay. These are bounded wait results, not a finished
turn. Every record/access remains independently checked. Runtime/source identity
now freezes at launch rather than budget completion. A private correction pins
the earlier atomic CLI's loaded driver hash because that file changed while its
snapshot was being serialized; no CPU, trace, timing or pixel evidence changed.

The genuine Kadabra pair naturally completes its old 65,536-combined-record
budget at 33,120 records per peer / 179,560 T, without cable edges. Old setup /
execution / snapshots: 5.902879 / 3,005.492839 / 32.045035 s. It immediately
resumes the exact current snapshot under published atomic/coalesced flags with
its original ordinary-input controller and deadline. This is the active trade
route, distinct from the frozen speed screens. Uninterrupted boot and the full
battle script also continue; neither has reached its final commercial gate.


The physical native kernel now clears only GDN output scratch columns consumed
by the emitted downstream projection, with the original full clear for dense
consumers. Four alternating frozen full-memory busy-boot runs match every
numeric bit and trace, with no replay: full clear 5.794847 / 6.013968 s;
consumed columns 4.973812 / 5.700765 s for the same 128 records / 5,038 forwards.
Setup/warmup and source/trace identities are separate in PERFORMANCE.md.
Eighteen native/journal/arithmetic/stock-HF cases pass in 280.49 s, including the
phased coalesced HALT/wake sequence through unmodified HF. Both independently
checked actual DMA/full-frame atomic cases pass under the new kernel in 35.84 s;
all counts and CPU/frame hashes remain unchanged. Their end/start-of-M setup /
execution is 4.813952 / 10.339655 s and 4.591066 / 12.462975 s. These are separate
qualification timings, not another controlled performance comparison.

The legacy full-turn budget naturally ends at 892,928 cumulative checked
records / 3,979,228 T / 57 frames, script action 7 of 58 still pending. Its last
524,288-record setup / execution / snapshots are
20.517466 / 4,929.964823 / 743.006604 s. It resumes that same checked controller
with qualified atomic/coalesced execution, without repeating any button event.
The already loaded next budget keeps its earlier kernel identity. Retained
trace serialization is measured separately; commercial boot/trade completion
and the final full-turn gate remain outstanding, not externally blocked.


Long event/input-token sequences now use lossless compressed packed storage in
generic snapshot format v3; v1/v2 remain readable. No machine/host schema or
trace contract changes. All eleven checkpoint, checked action/CLI and both
profile disk-wake cases pass in 30.17 s, including mixed container types, signed
64-bit extremes, Boolean/oversized fallback and malformed payload rejection.
Four alternating full-size 860,160-record snapshots restore every numeric bit,
value, type and trace exactly. Generic v2 save/load is 13.217756/20.730732 s and
13.874770/26.214113 s; packed v3 is 5.055143/5.606989 s and
5.598337/8.403757 s. Object construction and full comparisons are outside that
storage benchmark; PERFORMANCE.md records process CPU, bytes and receipt hash.

An actual v3 full-memory CLI continuation repeats the same frozen 128-record
battle interval: 860,288 cumulative records, identical CPU/phase hashes,
125 atomic records / 4,625 reuses. Setup/execution/checked snapshot:
21.373565 / 0.173273 / 20.115305 s. It retains every ordinary input and pending
controller deadline. Snapshot object/history copying remains material. The
active battle and pair continue, with their already loaded source identities
preserved; no commercial gate or screenshot claim changes here.


The original DMA fixture now also executes as a genuine 32 KiB homebrew
cartridge through pinned SameBoy, independently of emitted execution. Both
compiled sampling profiles check every CPU record/access, all 23,040 stable
pixels, all 160 guest-written/transferred bytes and recurrent OAM readback 16.
Two cases pass in 33.21 s. End-of-M: 18,219 records / 75,660 T; start-of-M:
18,218 / 75,656 T. Each full host display interval is exactly 70,224 T after
guest LCD enable; stable SameBoy callbacks are explicitly not a startup-edge
oracle. Frame SHA-256 remains
`66cf926a9839876b9d5f6d78856dc03da48cc5f6350651130480941328dc669c`.
FRAME_PROOF.md records counts, CPU hashes and separate setup/execution timings.
No commercial pixels/assets or reference results enter the compiled CPU.


Snapshot/restore now avoids recursively copying immutable input/commit rows.
It still isolates outer histories, numeric arrays, host and decoder state;
mutable fallback retains shared aliases/cycles. Eleven history-isolation,
both-profile checked disk/wake, paired actions and checked-link regressions pass
in 44.19 s. The generic copier contains no CPU/opcode rules. Four alternating
860,160-record trace-copy screens match all values: inputs
10.871738/11.964778 s deepcopy versus 1.352326/1.468128 s; commits
3.618210/3.440070 versus 1.193788/1.356834 s. PERFORMANCE.md separates process
CPU and excludes load/comparison from those copy timings.

An actual full-memory 128-record CLI continuation from the same v3 prefix
retains all tensor names, dtypes, shapes and bytes, including compressed
input/tree payloads, versus the preceding checked snapshot. Parsed metadata
also agrees. Setup/execution/save: 15.090826/0.250869/9.464227 s, with the same
CPU/phase hashes and 125 atomic records / 4,625 reuses. This is a functional
comparison, not an isolated end-to-end performance claim. Active long budgets
remain untouched and continue under their launch-time code.


Selected DMG-B line-153 LYC timing now separates visible LY, STAT coincidence
and the held LYC interrupt latch. The old host fails the independent LYC=0/153
IO vectors. Pinned SameBoy now supplies single-T LY/STAT/IF plus its internal
latch after genuine original guest HALT/IE=0; all 25 relative samples for
LYC=0/153/152 agree (four reference/clock cases, 5.08 s). This qualifies the
relative visible-LY anchor, not absolute LCD startup or silicon completeness.
Both actual emitted profiles read C1 before dot 10, preserve it in WRAM and
execute the IRQ vector/stack and ISR marker 42, with exact scalar phase checks
and numeric disk replay. Those cases pass in the initial six-case successful
subset (11.98 s overall, one unrelated test-exception assertion then corrected).

Sixty related STAT/timer/DMA/raster/window/storage/boot cases pass in 134.08 s,
with the existing end-of-M rapid-toggle hardware case still explicitly xfailed.
The two stale exception/schema assertions from that run are corrected and pass
in the nine-case follow-up (38.22 s), which also checks serial admission and
both independent SameBoy DMA/full-frame cases. End/start-of-M frame setup /
execution: 3.905814/10.255466 s and 4.496112/10.634365 s. All CPU/phase/frame
hashes and counts match the preceding cartridge proof. These overlapping
qualification timings are not speed comparisons.

Host schema 9 persists the Boolean LYC latch. Legacy 6–8 states without it
reject before mutation in line-153 dots 0–9 and derive the stable latch
elsewhere; prior serial/fine-scroll guards remain. No compiled arithmetic or
CPU rule changes. The active boot, full-turn and genuine Kadabra pair keep their
loaded implementations until natural budget boundaries. Remaining commercial
completion gates are still active, with no missing-ROM or external blocker.


The existing offline pretrained-controller/full-frame proof now checks every
independent CPU access phase in both sampling profiles. Pinned local Qwen
chooses RIGHT/1 in each actual run; 2,994 emitted records / 125,406 generated
tokens, all guest markers and every C-rendered pixel match. LCD enable/frame
edges are 592/70,816 T (end-of-M) and 588/70,812 (start-of-M), each exactly
70,224 T apart. An initial start-of-M assertion incorrectly used the commit
clock for LCD enable; the emitted FF40 event fixes that reporting assumption.
Only that failed case is rerun and passes in 117.93 s. CPU/access comparisons
never fail. PLAYER.md records separate language/setup/execution costs and
trace hashes. This advances the observable-text bridge, with no strategy,
vision, pretrained fusion or commercial completion claim. Long commercial
budgets keep running; a progressed busy-boot tensor profile is also captured
privately for the next bounded optimization screen.


A progressed 307,557-record uninterrupted-boot prefix supplies a new bounded
physical tensor profile: 16 warmup + 128 measured records / 5,045 forwards,
7.730251 s instrumented wall. PERFORMANCE.md separates setup and operator costs.
A derived feed-forward product-cache candidate matches every numeric bit and
complete trace in four alternating full-memory screens. Its steady process-CPU
pairs are 7.211864→5.737714 s and 5.463191→6.436526 s. This mixed evidence does
not justify adoption; production tensor code stays unchanged. The offline
controller proof finishes during the screen, while commercial runs continue.
The next independent fidelity gate checks a complete original scrolled/window
cartridge against both SameBoy pixels and actual emitted CPU/access traces.


Generic snapshot v4 adds lossless compressed integer histories, with raw storage
when compression would enlarge an array. V1–v3 remain readable. Every decoded
scalar/container type, trace and numeric bit matches in four alternating
860,160-record full-memory round trips. Exact file size falls from 528,474,793
to 257,411,475 bytes; both measured loads improve and save timings are mixed.
PERFORMANCE.md records separate wall/process CPU and source-load costs.
Ten codec/checkpoint cases pass across scoped runs (6.32 s and 2.05 s), including
signed limits, raw fallback, v3 events/integers and malformed stream/shape
rejection. Nine checked boot/paired-action/disk regressions pass in 44.42 s.

The actual compressed-file continuation retains the same 860,288 records,
3,837,752 T, 55 frames and CPU/phase hashes. Setup/execution/save:
14.729353/0.200153/9.990544 s. The complete snapshot agrees with the preceding
v3 continuation except the explicitly admitted host-8→9 version and stable LYC
latch; all other bytes/state/histories agree. This changes storage, not CPU math.

The next full-turn budget naturally completes at 1,417,216 checked records /
6,255,932 T / 90 frames. Its loaded older implementation spends 44.847425 s in
setup and 1,977.226743 s executing 524,288 new records; periodic saves are separate.
The pending ordinary-input controller continues from that exact checked snapshot
under the qualified current kernel/copy/storage implementation. The full-turn,
uninterrupted commercial boot and compiled trade gates remain incomplete.


A second original cartridge now independently qualifies complete scrolled
background/window pixels against pinned SameBoy. Its guest writes both tiles
and all 1,024 BG map entries, reads SCX/WX back as 5/10, and enables LCD with
SCX=5, SCY=3, WX=10, WY=37. All 8 KiB VRAM is recurrent. Both actual profiles
check every CPU/access and all 23,040 pixels: 20,745/20,744 records,
95,776/95,772 T, full display intervals exactly 70,224 T. Frame hash:
`3bcd8710b97f7431786057b63aa7571075965dadcc18789da929135981cb6ff1`.

The first default-address run passes in 752.53 s; selecting the existing
compact-address mode retains every CPU/phase/frame hash and all counts and
passes both profiles in 156.23 s. Setup/execution is 6.415445/67.614595 s and
5.246106/71.275062 s, versus 175.172269/195.169299 s and
176.499937/201.588442 s originally. FRAME_PROOF.md records emitted geometry,
physical/replayed forwards and scope. This adds static window/scroll fidelity,
not dynamic FIFO, silicon startup or a commercial completion claim. No running
proof was interrupted; the battle controller has resumed from its exact action
11 state under the verified storage checkpoint.


Trace reports now hash existing CPU/access histories in bounded 4,096-row
encoding blocks. Seven contract and fourteen checked boot/linked/disk cases
pass in 61.16 s. All six full-size 860,288-record encoder measurements preserve
the exact CPU/phase hashes and counts; PERFORMANCE.md separates source loading,
encoding wall/process CPU and functional continuation costs. The actual
128-record continuation has identical complete saved tensors and metadata to
the preceding v4 CLI. Setup/execution/save are 14.812511/0.199921/9.262000 s.
This reduces temporary report encoding and reporting time; full histories
remain retained and no CPU execution speedup is claimed. The active commercial
boot, pending full-turn controller and prepared Kadabra pair continue without
interruption; their completion gates remain open.


Opt-in `--packed-histories` now retains every CPU/phase row in lossless 4,096-row
chunks rather than an unbounded number of live Python row objects. Snapshot v5
preserves chunks and reads v1–v4. Input/peripheral histories remain unchanged;
this does not bound total process memory. Forty-one scoped cases pass across
three runs (10.07, 36.66 and 15.05 s), including pending linked CPU records and
ordinary-button controller disk resumes in both bus profiles. Four full-size
860,288-record storage comparisons and the actual 128-record full-memory emitted
continuation preserve all numeric bytes, CPU/phase/input/reference/host/controller
values and scalar types. Only the two declared history containers differ.

PERFORMANCE.md records initial conversion, exact file sizes and separate wall /
process CPU. Save/load times improve in both pairs; report hashing is slower
through row decoding and remains the next bounded optimization. Functional
setup/execution/save: 19.562068/0.206427/4.330835 s. No guest CPU/FPS claim.
The prior Kadabra-pair budget completes naturally at 295,264 checked records per
peer / 1,369,608 T / 20 host frames, with the second ordinary action still pending
and no cable edges yet. Its older report sampled code provenance at completion;
the private receipt now records the actual launch source and preserves the late
samples separately. CPU/traces/controller/timings are untouched. Continue that
exact controller under the qualified storage/runtime; trade is not complete.


Chunked-history hashing now reads bounded read-only numeric arrays, avoiding
Python row reconstruction. The same full-size traces hash in 0.169782/0.169730 s
versus 3.190286/3.630922 s in alternating row-decoding screens. Exact byte
contracts/hashes/counts agree; PERFORMANCE.md separates process CPU and setup.
Nineteen prefix/readonly/codec/hash and actual pending-pair disk cases pass in
13.11 s. A same-input actual full-memory continuation preserves every byte,
dtype and shape of all 4,943 tensors and all parsed metadata. Functional setup /
execution / save: 19.099978 / 0.181299 / 3.479812 s. This removes a reporting
regression; emitted CPU arithmetic remains unchanged. The Kadabra pair has
resumed its exact pending action under the published lossless-history checkpoint,
with no controller restart. A new original 8x16 object-priority full-frame
cartridge is being checked independently; no result is claimed yet.


The new original 8x16 object cartridge passes both complete emitted bus profiles
against every independent CPU/access check, all 23,040 formula pixels and six
stable pinned-SameBoy callbacks (2 tests, 30.52 s). It covers pair/odd-tile
selection, both flips, transparent overlap, lower-X/OAM priority, both palettes,
behind-BG masking and the ten-object limit including invisible X=0 entries.
Guest VRAM/OAM writes and readbacks are generated by the CPU weights. End/start
setup/execution: 4.836062/8.495175 s and 4.063149/9.085791 s; full display
intervals are 70,224 T. FRAME_PROOF.md records all counts/hashes and the host PPU
boundary. No dynamic FIFO, OAM-corruption or collision timing claim. The active
commercial boot, full-turn and Kadabra-pair budgets continue independently.


An independent serial-divider characterization now observes genuine HALT/IE=0
guests at four-T boundaries without retiring CPU instructions. Four original
NOP-aligned starts expose first bit shifts at 484/480/416/492 T from their HALT
observation, then seven further 512-T intervals. Every SB/SC/IF/raw DIV/master
latch/bit-count sample follows the independent divider/latch contract; memory
and clocks also agree with ordinary reference HALT steps. Eleven selected new
and existing reference cases pass in 5.10 s, including peer rejection before
advancement. SAMEBOY_REFERENCE.md records scope and vectors. This is reference
characterization only: production serial timing and the active compiled trade
route retain the disclosed fixed-512-T ABI until a separate profile is qualified.


Contiguous projection-input span checks now reduce unchanged-input scan work
without changing ordered tensor sums. Both alternating full-memory busy-prefix
process-CPU pairs improve: 6.050197→5.339871 s and 6.425051→5.464065 s for the
same 128 records / 5,045 physical forwards. The original boundary17/store5
programs retain all numeric bits, complete traces and reference cycles in eight
runs, with improved steady CPU in each pair; reset costs are mixed. PERFORMANCE.md
separates compilation/emission, construction, reset, seed, warmup and inference.
These overlapping project measurements are not isolated FPS or compounded ratios.

Twenty-one native arithmetic/cache/journal cases pass in 22.09 s; five stronger
span edge cases pass in 4.61 s. Three stock-HF/literal/replayed-token cases pass
in 344.86 s. Four independently checked full-frame DMA/window/object cases pass
in 76.44 s with unchanged CPU/access/pixel hashes in both profiles. An earlier
baseline test run is explicitly excluded. A normalization-consumer union is
rejected after both process-CPU comparisons regress despite exact states.
The uninterrupted commercial boot, pending full-turn controller and Kadabra pair
continue their existing checked routes; no completed boot/turn/trade is claimed.


A separate opt-in disconnected serial-divider profile now implements persistent
master-latch timing, DIV-reset edges and SC reset/old-transfer ordering. The
default fixed-512-T ABI and all active commercial routes remain unchanged.
Four host entries match 1,024 independent four-T samples each. Three actual
start-of-M cartridges match all independent raw fields and subsequent samples
after DIV reset, SC restart and SC cancellation; disk replay is exact in
numeric state and all histories. The three end-of-M alignment cases expose a
four-T DIV offset and remain explicit expected failures.

Actual emitted IRQ/read guests in both profiles check 1,023 records / 4,164 T,
receive FF, execute ACK/RETI and store FF in WRAM; serial completion is T=4,096.
Thirty-four scoped cases pass with three expected alignment failures in
56.86 s; two new admission cases pass in 1.90 s and eleven checked linked,
controller and packed-history cases pass in 39.60 s. Peripheral snapshot v10
persists the profile/latch and admits legacy fixed timing under prior guards.
Linked schedulers reject this profile before CPU/restore mutation. Cable
write-edge integration and sub-T/collision timing remain open. The uninterrupted
boot, full-turn controller and Kadabra pair continue their existing checked
profiles; no commercial completion claim.


The opt-in divider profile also preserves timer-before-serial ordering when a
DIV reset triggers both edges. A final serial bit requests IF.3 immediately;
the pending TIMA overflow reload requests IF.2 four T later, retaining both
requests. Exact mid-reload replay and thirteen related host/serial cases pass
(14 selected cases, 4.53 s). Default serial timing and active runs are unchanged.


The original emitted DIV-reset cartridge now deliberately resets DIV.7 while
high with a high master latch. Actual weights cause A5→4B/count 0→1 at the
write. Start-of-M matches all six independent fields and 1,024 following
observations with exact disk replay; the known end-of-M four-T offset remains
(1 pass, 1 expected failure, 14.87 s). This strengthens write-edge evidence;
the earlier low-bit reset was not a serial-edge proof.


Complete-input normalization-output caching is rejected after exact four-run
state/trace comparisons: steady process CPU rises 5.622078→7.012347 s and
6.152732→8.190119 s on the same full-memory busy prefix. PERFORMANCE.md records
setup, warmup, load and inference separately. The candidate stays temporary;
production retains the qualified contiguous-span implementation.


An opt-in `dma_timing="dmg"` profile now separates OAM data-copy timing from
bus release. It copies at +8 through +644 T after FF46, retains the bus through
+648 T, and cancels the old data pipeline during restart while retaining the
occupied bus. The default legacy profile and active commercial routes remain
unchanged. Peripheral schema 11 persists the profile, restart latch and bus
tail; v6–v10 snapshots retain legacy DMA under their existing serial/PPU guards.
Ambiguous prepared entries and malformed new pipeline states reject explicitly.

Original HRAM cartridges compare raw OAM at every independent SameBoy instruction
boundary, in addition to every scalar CPU/access check. Start-of-M fresh/restart
runs match all 160 bytes at every boundary: 765/796 records, 6,148/6,372 T and
81/90 independent active samples. Pending-transfer/restart disk replay preserves
all numeric state, next token, position and histories. End-of-M retains a four-T
alignment gap; legacy copy progress also remains explicitly unqualified. The
ten-case independent selection reports four passes and six guarded expected
failures in 127.55 s. No reference data is supplied to CPU execution.

Forty-nine DMA boundary/source/disk and host regression cases pass in 122.00 s;
eight strengthened malformed-state/profile cases pass in 0.31 s. Both new-profile
full-frame DMA cartridges pass every CPU/access check and all 23,040 independent
SameBoy/formula pixels in 42.85 s, with unchanged CPU/phase/frame hashes. These
are functional timings during concurrent project work. Full-frame startup,
DMA/PPU collision pixels, halted-DMA behavior and silicon sub-T edges remain
outside this qualification. The commercial boot, full-turn and Kadabra-pair
controllers continue their existing exact checked states; none is complete yet.


The generic native MLP now reuses a valid downstream projection only when both
source projections report zero changed rows. No persistent numeric state or
guest CPU rule is added; misses and invalidation retain the original arithmetic.
On the same 128-record busy prefix / 5,045 physical forwards, both process-CPU
pairs improve: 6.351243→5.924410 s and 7.339454→5.704862 s. All numeric bits,
tokens, positions and complete CPU/access/input/host/reference states agree.
Both original full-memory boundary17/store5 programs also improve in each
steady CPU pair, preserving their exact full states, hashes and counts across
eight runs. PERFORMANCE.md separates compilation, emission, construction,
reset/ROM, seed, warmup and inference; reset costs are mixed. No FPS extrapolation.

Qualification: 21 arithmetic/cache/journal cases pass in 19.50 s; the forced
downstream-recomputation/numeric-rewind comparison passes in 4.42 s. Three
stock-HF/literal/every-replayed-token cases pass in 353.42 s. Six independent
full-frame DMA/object cases pass in 99.91 s, with unchanged CPU/access/pixel
hashes; two independent start-of-M live DMA progress/restart/disk cases pass
in 33.27 s. Baseline runs are excluded from this candidate's qualification.
The existing commercial jobs retain their loaded runtime until natural budget
boundaries. Their controllers/profiles remain unchanged and gates remain open.


A new read-only pinned-SameBoy observer independently checks CPU registers,
mode flags and timer state without supplying execution input. An original
NOP-wait timer/IRQ cartridge passes all 47 emitted CPU/access and independent
register boundaries over 396 T; 35 additional timer comparisons begin after
the guest resets DIV/IF. The declared entry adapters have different initial
DIV/IF and are not claimed equivalent. A pending-reload disk replay preserves
all numeric state, token, position, host and complete histories. Visible TIMA
and the reference's internal reload register are explicitly distinguished.

The corresponding HALT-wait cartridge exposes a four-T dispatch sampling gap:
generated vector/register state agrees, but host T=212 versus independent
T=216 at record 23. It remains a tightly guarded expected failure. No blanket
wake delay is introduced; hardware NOP/HALT timing does not justify one.
Two tests pass with that one expected failure in 11.45 s, and three observer /
independent rapid-toggle regressions pass in 4.04 s. Earlier checks with no raw
timer observations are excluded. This extends independent timer/IRQ evidence
and records a real limit; production timing and all active routes are unchanged.


The generic native runtime now skips a wholly zero attention/MLP residual only
when its input is already bf16-rounded, finite and free of negative zero.
A derived count follows only those two projection producers; NaNs/infinities
force the original path. No CPU semantics, coefficients or persistent state
change. Numeric invalidation retains counts with their cached values until
recomputation; binding/reset reconstruct both.

On the same progressed full-memory boot prefix, 16 warmup / 512 measured
records execute 20,175 physical forwards without replay in every run. Steady
CPU improves 20.575077→18.643534 s and 21.068474→17.681032 s. Every numeric bit,
token, position and complete CPU/access/input/host/reference state agrees.
Both original full-memory programs also improve in both trial orders, with
all eight complete states/traces and independent counts exact. PERFORMANCE.md
separates construction, reset/ROM, seed, warmup and inference; reset is mixed.
No gameplay-FPS or compounded speedup claim.

Qualification: 23 native/cache/arithmetic/journal/span cases pass in 20.64 s;
three stock-HF/literal/every-replayed-token cases pass in 340.88 s; six independent
DMA/object full frames pass in 92.48 s with unchanged hashes/counts. A broader
all-projection counter and a per-forward normalization-column cache both pass
exact comparisons but have mixed CPU timings and are rejected. Their code
remains temporary. The commercial boot, full-turn and Kadabra pair retain their
loaded runtimes until natural budget boundaries; all three gates remain open.


The independent full-frame scrolled/window cartridge now also covers signed
tile addressing across FF/-1 at 8FF0 and 00/0 at 9000. Both signed and unsigned
cases pass every actual emitted CPU/access record, guest markers, tile/map
observations and all 23,040 SameBoy/formula pixels in both bus profiles. Four
tests pass in 168.48 s; each executes 130,360 physical forwards, with exact
70,224-T display intervals. The existing frame hash remains unchanged.
FRAME_PROOF.md records counts, actual/reused forwards and signed trace hashes.
This extends stable pixel evidence; full FIFO and LCD startup equivalence remain
unqualified. The host PPU remains disclosed and no reference pixels feed it.

The full-turn controller completes another 1,048,576-record checked budget:
2,465,792 total records, 10,898,996 T and 156 frames. Its action index is 19/58,
with the existing release pending to frame 160. Setup/execution/save take
21.213853 / 4,805.813140 / 305.572505 s under its previously loaded runtime.
It resumes the same controller, coefficient checkpoint and peripheral profiles
under the qualified zero-residual runtime, enabling lossless packed histories.
No completed battle turn, uninterrupted title boot or compiled trade is claimed.


Further profiling retains the qualified zero-residual runtime. A separate
5,045-forward instrumented busy-prefix run attributes 0.999194 s to normalization,
0.625865 s to convolution and 0.224799 s to Gated DeltaNet within 3.988341 s
native execution. PERFORMANCE.md separates load/setup/warmup and validation
costs; this is not a paired speed comparison.

Two temporary 512-record candidates retain all complete numeric/trace/host/
reference states in four runs each, but are rejected: key-supported sigmoid
CPU pairs are mixed (14.494198→14.759723 s; 17.180151→15.132600 s), while
selected-column normalized-value caching regresses both pairs
(17.334910→17.688253 s; 15.278737→18.033489 s). No candidate code is adopted.


Independent reload-write qualification now reuses the pinned hardware-derived
TIMA/TMA bodies in valid cartridges. TMA passes all CPU/access/register/clock
checks across 171 records / 972 T and all six timer fields at 162 synchronized
boundaries, including two overflows and two sampled reload windows. Its final
hardware result is FE/7F/7F/FE.

TIMA completes 161 CPU/access/register/clock checks / 884 T and obtains
FE/80/7F/7F, matching hardware. Five visible timer fields agree at 152 boundaries;
IF differs only at exactly 37 boundaries (records 84–120, T=488–664): host 0,
pinned SameBoy 4. The retained oracle does not cancel its pending IF request
when TIMA is written during overflow. The host keeps documented cancellation
behavior. A guarded expected failure is declared after all other checks and
the precise IF pattern; no broad exception or production change is introduced.

The final selection, including four unchanged hardware-observation regressions,
reports five passes / one expected failure in 29.14 s. SAMEBOY_REFERENCE.md
records source behavior, counts, timings, trace hashes and sampling limits.
Active commercial controllers and their peripheral profiles are unchanged.


The generic native kernel now reuses unchanged subtrees of its original RMS
reduction within each physical forward. Changed residual bits refresh their
squared coordinates and invalidate ancestors. Leaf/parent arithmetic and bf16
boundaries retain their original order; there is no subtract/add approximation,
constant-norm assumption, CPU rule or persistent-state addition.

On the same full-memory busy source, all four 512-record / 20,175-forward runs
retain every numeric bit, token, position, complete histories and host/reference
state. Steady CPU improves 16.010204→13.760665 s and 19.571356→17.232678 s.
Both original full-memory programs also improve in both trial orders, with all
eight complete states/traces and independent counts exact. PERFORMANCE.md keeps
construction, reset/ROM, seed, warmup and inference separate; reset remains mixed.

Qualification: 24 native/arithmetic/cache/span/journal cases pass in 23.42 s,
including 726 exact reset/exception/leaf-boundary transitions. Three stock-HF /
literal / every-replayed-token cases pass in 340.39 s. Six independent DMA/object
frames pass in 94.13 s with unchanged CPU/access/pixel hashes and counts. The
independent reload-window cases also retain their results (one pass / existing
TIMA-IF oracle expected failure, 14.45 s). Every commercial controller remains
on its existing exact state/profile and loads qualified changes only at a
natural budget boundary. No full turn, uninterrupted title or compiled trade
completion is claimed.


The HBlank window-pause homebrew exposed and now verifies the DMG disabled-
window pixel insertion. With SCX=5/WX=10, rows 41–79 insert color ID 0 at x=3
and shift the remaining BG pixels; window row 4 resumes on line 80. Both
emitted bus profiles match every scalar CPU/access record, both guest markers
and all 23,040 pinned SameBoy/formula pixels. Two tests pass in 243.94 s;
frame hash and exact counts/timings are in FRAME_PROOF.md. The host renderer
remains disclosed and is not a complete fetch FIFO.

Peripheral schema 12 persists the BG shift and rejects ambiguous legacy active
lines before mutation. Fifty window/host/DMA/snapshot cases pass in 87.01 s,
including palette mapping, object priority, aligned/nonaligned positions,
disk replay and malformed-state admission. Existing commercial jobs retain
their loaded source until natural budget boundaries.

The uninterrupted boot finishes its previous budget at 463,205 checked records,
2,897,892 T and 29 frames. Its original loaded source takes 16.421640 s setup,
12,150.102104 s execution and 582.522149 s saving. It resumes that exact state
with the qualified RMS kernel, unchanged cartridge/peripheral profiles and
lossless packed histories. No uninterrupted compiled title is claimed yet.

The four unchanged signed/unsigned window regressions also pass in 201.56 s,
with their previous complete CPU/phase/frame hashes and counts.


The native RMS path now reuses an entire normalized vector within a physical
forward only when the residual is proved unchanged, the preceding output is
complete and the immutable coefficient bits agree. Partial support or changed
coefficients fall back. The cache adds no persisted state or CPU rule.
Four full-memory busy runs remain bit/trace exact; steady CPU improves
14.970733→14.452266 s and 14.880875→14.383580 s. Both original full-memory
programs also improve in both trial orders; PERFORMANCE.md separates compile,
construction, ROM/reset, seed, warmup and steady costs without compounding ratios.

Qualification totals 25 native/arithmetic/cache cases across three selections,
including 726 RMS and 132 support/weight/reset/profiler transitions. Three
stock-HF/literal/every-replayed-token cases pass in 409.55 s. Six independent
DMA/object frames pass in 105.78 s with unchanged hashes/counts; two additional
literal DMA frames match the separate C renderer in 143.63 s. A temporary
Z-prefix arithmetic candidate preserves all exact states but regresses both
steady CPU pairs and is rejected. Existing commercial jobs load qualified
changes at natural boundaries.

The original checked evolution continuation also resumes from its prior
28,070-record / three-frame state, without a later reference-prepared jump.
Its next display intervals remain under scalar CPU/access checks. Independent
pixel replay requires the recipe's original C adapter/exporter hashes; local
history contains the exact source revision. No new screenshot or full-animation
completion is claimed before that comparison passes.


Historical reference frame replay now accepts an explicit full local Git source
pin. All three recorded C/header/exporter hashes must agree; lazy downloads,
checkout changes, recipe rewrites and inferred admission observers are excluded.
Current-source replay also verifies the exporter hash. Twelve source/guard/
original-cartridge cases pass in 7.57 s; the compiled-frame/export/provenance
regression passes in 60.01 s. The original evolution's checked three-frame
continuation now also matches all independent C pixels and five state bytes.
Its frame remains white. LCD-off synthetic C callbacks and later visible-frame
alignment need a separate observer; the current comparator retains its strict
continuous-cadence guard.

Uninterrupted boot reaches 496,675 checked records / 3,093,552 T / 32 frames,
still white. Its latest budget uses 28.468447 s setup, 1,171.311425 s execution
and 3.590989 s saving; these costs are separate, not a segment-to-segment speed
comparison. It resumes its exact state with the qualified complete-normalization
kernel and schema-12 host, preserving the coefficient checkpoint and original
bus/serial/DMA profiles. No uninterrupted title is claimed.

The independent C checker now has an opt-in read-only frame-event observer.
Two disclosed hooks count actual LCD-on VBlanks separately from synthetic
LCD-off callbacks; metadata is outside guest state and all source/transformed
hashes are recorded. Default execution and historical recipe identity remain
unchanged. Bounded visible advancement rejects overshoot instead of searching
for matching pixels. Eight reference/event tests pass in 13.82 s, including
every raw CPU/memory/ERAM/timing/pixel boundary across three off ticks and six
VBlanks. Twelve source-pin cases pass in 8.06 s, including exact historical
recipe replay with and without observation. This is reference instrumentation,
not a new compiled-frame proof; the comparator's cadence guard stays strict
until explicit LCD power-epoch alignment is independently qualified.

Two legacy raster/serial admission tests still expected schema 11 after the
window-state migration to schema 12. Their assertions now require schema 12;
the inactive migration and active-state rejection checks remain unchanged.
Eight raster/open-serial host cases pass in 3.09 s (three compiled cases are
outside this targeted test-only correction).

Explicit released-button frame comparison can now qualify one long LCD-off/on
redraw. It derives every captured VBlank and completed LY=0 edge from the known
prepared phase and ordered generated FF40 writes. An aborted LY=0 tail does not
erase its already captured display. The C event observer counts the same on
events and separately skips off ticks at the corresponding power boundary.
Default cadence checks remain strict; no pixel/offset search is introduced.
Scripts, short/multiple power cycles and first-on startup equivalence remain
outside this mode. Export revalidates the timing/event/source bindings.

An original emitted stripe guest disables LCD after VBlank, waits, reverses its
palette and writes marker 99→42 itself. Both bus profiles pass every scalar
CPU/access check, the C/formula's full 23,040 pixels and the marker transition:
152,570 / 152,569 records, eight captured VBlanks, seven new full intervals and
one aborted tail. End/start tests take 369.24 / 385.64 s; FRAME_PROOF.md separates
execution/saving, forward accounting and exact hashes. Saved results pass the
final validator/export again, including a missing-off-event negative check even
with equal pixels. Four existing frame/script/export regressions pass with the
initial 14 timing guards in 122.42 s; the final 16 guards pass in 3.53 s.

The private latest screenshot remains the checked Charmeleon level-16 stats
portrait from its explicitly separate prepared display condition. Original
evolution, uninterrupted boot, battle and paired-trade continuations remain
active; no new continuous commercial frame or full animation is claimed by the
homebrew timing proof.

The optional private frame recorder captures only new VBlank images after
successful scalar CPU/access retirement. It excludes the source image, binds
PNGs to checked records/model positions and conservative cycle bounds, and
finalizes against the saved snapshot and complete CPU/phase trace only after
validation succeeds. A bounded prefix limit does not stop CPU execution.
Failed checks retain an explicitly unfinalized manifest; independent pixel
comparison and clip assembly remain separate gates.

Five capture/API/admission cases pass across a 56.35-s four-case selection and
a 10.10-s added atomic-replay case. Actual fixed-point and atomic runs retain
every numeric bit, token/phase/input history, model position and host state
against execution without capture. The near-VBlank output fixture is disclosed
and is not a new full-frame PPU proof. Six atomic/controller/action/resume cases
also pass in 39.67 s, including the actual CLI's new capture and snapshot/hash
bindings. Existing commercial runs stay intact; capture will start at a
natural evolution budget boundary.
The final owner/corrupt-history admission case also passes in 7.10 s and rejects
missing intermediate frames without exporting guessed pixels.

An optional capture-manifest consumer now compares every recorded PNG against
the same ordinal of the separate C replay. It binds the finalized ledger to
the exact snapshot, complete CPU/phase traces, forward accounting and host
frame hashes; bounded native PNG decoding verifies every file and pixel hash.
Missing/different frames fail, and the suppressed first-on C startup draw is
excluded. Default continuous comparison/export additionally rejects a captured
display whose LY=0 tail is not complete. No production arithmetic changes.

Sixteen ledger/PNG/admission cases pass in 2.38 s. The four existing actual
frame/script/export cases pass in 82.41 s, including two newly recorded emitted
stripe frames matching all independent C pixels. After final strict type and
bounded-read guards, that actual capture/C/export case passes again in 62.85 s.

The original commercial evolution continuation reaches 290,214 checked records,
1,510,584 T, 14 captured VBlanks, 13 complete new display intervals and one
aborted LY=0 tail. All final C pixels, five state bytes and both requested
176→178 species transitions agree. The frame remains white. Independent event
counts are 14 on VBlanks plus seven off ticks, at the derived power boundary;
this is not a full-animation claim. Setup/execution/save are separately
6.556028 / 3,263.733642 / 4.761593 s. Its exact state continues under the
qualified runtime with new private frame recording; no later preparation jump
or new button input is introduced. Boot, full-turn battle and paired trade
remain active and incomplete.

Private review-GIF export now requires every captured frame to pass the separate
C replay, in addition to rechecking final CPU/access, preparation, timing,
marker, snapshot and trace bindings. Existing local FFmpeg preserves the four
DMG shades at native 160×144. A decoded round trip must retain every pixel,
frame count and order before either output is written. Metadata records a fixed
10-fps review cadence explicitly unrelated to inference throughput or guest
timing. Its `.gif.json` receipt preserves the existing PNG receipt. It is an
output consumer; no runtime or CPU arithmetic changes.

Ten codec/admission and actual compiled capture/C/PNG/GIF cases pass in 59.47 s
(one unchanged scripted-frame case deselected). Repeated identical frames,
four-shade preservation, decoded frame loss, malformed inputs, missing C frame
agreement and existing-output preservation are checked. This qualifies the
export mechanism, not a commercial clip or full evolution animation. The
original evolution's active continuation now records nonuniform overworld
images; independent comparison waits for its immutable final snapshot.

A read-only pinned-SameBoy callback observer now separates normal, LCD-off,
artificial, repeated and skipped frames and records startup-pending/LCD flags
outside guest state. An original long-off guest observes three off callbacks,
one artificial callback, then a blank normal startup frame and two stripe
frames. Polling retains every CPU, memory, clock and pixel observation against
an otherwise identical reference instance. Seven independent callback, serial,
frame/button and rapid-toggle cases pass in 5.71 s (seven slower/unrelated cases
deselected). Production PPU behavior is unchanged; startup output/timing remains
a distinct qualification gate.

The original evolution continuation now saves 570,088 checked records /
2,728,476 T / 32 completed frames, without a later reference-preparation jump
or additional buttons. The latest budget adds 279,874 records; separate setup,
execution and save costs are 6.206721 / 745.569540 / 12.349241 s. Complete CPU/
phase hashes are `69e538e004b5aae3651123bc18e1f55101575d6d41b5dab6e759b375368ad594`
and `a765c61552eb3f26bfe3c22d4fd76c40ea137a9b752d77c7fac97e57655a3f05`.
All 23,040 final pixels, five state bytes and both 176→178 species transitions
match pinned C replay. Final pixel hash:
`8de4cde15d1bdeb96b5a5fbd1b3837f97eb1e2a2a161f115eddc8426b0b0bc5f`.
The meaningful post-evolution overworld PNG and adjacent provenance are exported
privately and visually checked. This replaces the separate prepared portrait
as the latest export; it is still a prepared start, not uninterrupted boot.

Every one of the 18 new captures is CPU/access checked, but independent C
comparison fails 15 intermediate displays (absolute indices 16–30). Indices
16–22 differ at 33 pixels, index 23 at 20, and indices 24–30 at 10; final index
31 and the first two recorded frames agree. The diagnostic report retains
bounded coordinates and shade values. No offset search, reference-pixel
substitution, verified commercial GIF or full-animation claim is made. The
cause of these transient differences remains unqualified.

Final PNG metadata now carries intermediate capture results and explicitly
discloses failures while retaining its separate final-frame proof. Twenty-six
ledger/codec/admission and actual emitted capture/C/PNG/GIF regressions pass in
64.06 s (one unchanged scripted case deselected), including exact failure
counts, rejected malformed C images and final-only provenance. Commercial boot,
full-turn battle and the linked Kadabra controller remain active.

An opt-in `Machine(..., lcd_startup="dmg")` reset profile now blanks the first
captured on-frame after a generated LCD-enable write. PPU work, IRQs, timing,
VRAM and bus responses continue normally; the next frame displays its computed
pixels. The default legacy display profile and restored commercial profiles
retain their behavior. Peripheral schema 13 persists the selected profile and
pending blank latch. Older snapshots restore explicit legacy behavior, and
malformed/new-profile legacy states reject before mutation. Static `render()`
remains a diagnostic view, separate from captured LCD output.

An original emitted stripe cartridge compares both new output frames to the
pinned SameBoy callback observer and formula in both bus profiles. End/start
execute 35,173 / 35,172 checked records over 140,972 / 140,968 T, with 2,735
physical forwards each; all CPU numeric bits, positions, traces and bus inputs
agree with the legacy-output runs. A genuinely pending blank latch survives
disk replay with exact final numeric/host/input state. Two actual tests pass in
21.97 s. Four host/profile/admission cases pass in 2.98 s; 43 existing host,
window, raster, serial, DMA and timing cases pass in 3.25 s. FRAME_PROOF.md
records hashes, forwarding and separate execution/save timings. This qualifies
startup output blanking, not equal startup cycle boundaries or a full FIFO.

## Rejected normalization follow-ups

The maintained tensor kernel retains its qualified complete-vector cache. A
temporary reduction scratch-capacity change keeps every compared state exact
but has mixed steady CPU pairs (17.328909→16.357712 s and
17.622862→17.696167 s), so it is removed. A separate eager normalized-output
refresh candidate passes exact numeric/trace comparisons but its final
reset-guarded implementation regresses both 512-record busy-prefix CPU pairs
(19.746649→19.936104 s and 18.665341→20.848439 s). An unchanged store5 program's
predeclared 16-pair follow-up also regresses median CPU
0.1308425→0.134247 s. Earlier scratch-screen improvements do not qualify it.
PERFORMANCE.md records original full-memory programs, construction, restore,
warmup and steady-state timings separately.

The rejected implementation passes 16 native cases (18.19 s), 12 arithmetic/
residual/span cases (9.24 s), three equal-inverse/reset cases (2.98 s), six
independent full frames (104.83 s) and three stock-HF/literal/every-replayed-
token checks (389.10 s). Its code is removed; the equal-inverse/reset regression
is retained and checked against the maintained kernel. Uninterrupted boot,
full-turn battle and the original paired controller continue without restart.
The continuous evolution final frame is checked; 15 intermediate captures still
differ from the C renderer, so full-animation and verified-clip gates stay open.

## Independently checked palette-priority oracle limit

An original alternating-BG/behind-object cartridge isolates palette collisions
without commercial assets. Four actual emitted cases cover end/start bus
profiles and distinct/collapsed BG palettes. Every scalar CPU/access record,
all 23,040 SameBoy/formula pixels and the guest marker agree. End/start execute
17,957 / 17,956 records over 73,472 / 73,468 T, each including a complete new
70,224-T display interval. All four pass in 56.94 s; FRAME_PROOF.md records
separate setup/execution costs, hashes and physical/reused forwarding.

The unchanged older Peanut renderer has exactly 32 extra object pixels only
when raw BG IDs 0 and 1 map to the same shade. Its mapped-shade priority check
loses a distinction retained by SameBoy, the formula and the host PPU. This is
an independently reproduced oracle limitation. Read-only commercial boundary
memory diagnostics also reproduce the emitted images at captures 16 and 24
under proper color-ID priority. That is diagnostic evidence, not a substitute
for independently replaying dynamic video timing: capture 23 also has a
separate ten-pixel line discrepancy. All original commercial failures remain
recorded, and full-animation/verified-clip qualification remains open.

The observer-only compiled replay now completes 36,467 additional records to
326,681 total / 1,675,116 T. Setup/execution/save are 8.688091 / 956.566076 /
2.240652 s, recorded separately. At the first failing capture, all 8,192 VRAM
bytes, 160 OAM bytes and eight display registers equal the C boundary state;
the emitted image equals the immutable original capture. All 33 differing
pixels have the collapsed-palette/behind-BG pattern. This does not resolve the
separate line-10 discrepancy or establish equal C raster timing.

## Independent PPU replay from generated writes

A separate SameBoy checker now consumes only emitted bus-write attempts and
elapsed T-cycles. It never runs the C CPU or supplies pixels, read answers,
DMA results or state to the compiled machine. Callback identities, clocks and
pixels remain explicit; matching images are never searched for. Admission is
initially post-firmware reset entry, with bounded callback storage and strict
phase ordering. The declared-memory power-reset path is described below.

Two actual original homebrew cases each compare startup white and a complete
computed palette-priority frame to this independent PPU. End/start execute
35,513 / 35,512 checked records and replay 199 generated writes each, preserving
the independent CPU's initial registers. Both full images match by normal
callback ordinal. Two actual plus 13 parser cases pass in 35.64 s; the final
capacity/lifetime/admission/parser and existing callback/CPU/serial selection
passes 31 cases in 53.98 s. SAMEBOY_REFERENCE.md records clocks and hashes.

Two temporary normalized-query/key cache screens also retain every compared
full-memory numeric/trace/reference state but regress both steady CPU pairs.
The first is 20.739659→24.453063 s and 20.923521→21.669564 s. Assembly exposes
an unnecessary 1,048-byte fallback clear per head; removing it still regresses
20.238176→21.854092 s and 19.229017→20.707224 s. PERFORMANCE.md separates all
construction, restore, warmup and measured costs. Neither candidate is adopted.

## Declared-memory independent PPU diagnostic

The independent PPU checker now admits declared video/WRAM bytes only across a
later generated long LCD-off/on reset. It imports no CPU, source image, timer
phase or guessed PPU latch. Admission rejects missing/short/multiple resets,
insufficient post-enable time and non-WRAM DMA before advancing any C clock.
The independent DMA reads seeded WRAM itself. Sixteen parser/seed/admission
cases pass in 4.37 s; two final seed/reset/read-only-observer cases pass in
6.08 s. Production CPU and PPU profiles remain unchanged.

The actual immutable evolution trace supplies 18,529 writes through 2,728,476 T.
After 7.996069 s setup, independent peripheral replay/comparison takes 1.405682 s.
The known generated LCD epoch determines all 21 post-enable ordinals without
pixel searching. Seventeen of 18 captured frames match all pixels; only
capture 23 at (140,10) differs, emitted 1 versus SameBoy PPU 0. The separate C
CPU-preparation and scalar CPU/access proofs remain distinct. Original older
renderer mismatches remain recorded. Seven original constant-color palette
edge samples reproduce a two-pixel scanout phase gap; the remaining gate is
timing fidelity, not missing assets. Full-animation/verified-clip stays open.

## Opt-in LCD power and scanline clocks

`Machine(..., timing="reads", lcd_timing="dmg")` now admits a separate reset-entry
clock profile with generated write phases. Existing snapshots retain legacy
clocks. The first LCD-on line has no object search and starts in mode 0; its
frame wraps at enable+70,222 T. Following frame intervals are 70,224 T. LY
readback, mode changes, LYC comparison, OAM IRQ pulses and VBlank entry use
separate edges. Startup output blanking remains the independent `lcd_startup`
option; no palette-specific delay or guest opcode logic was added.

Eight original peripheral cases compare LY, STAT, IF and both IRQ latches at
every T-cycle through two frame intervals (140,449 samples each) to CPU-disabled
pinned SameBoy. Four moving palette edges match all 23,040 pixels. Transition
latch replay, admission and the explicit split-bus gap complete 24 passing
cases in 17.75 s. Eighteen unchanged legacy host cases pass in 4.04 s.
Two actual compiled cases also match both complete independent PPU images:
35,513 / 35,512 scalar-checked records, 143,696 / 143,692 T, 199 generated writes
each; this initial selection passes in 35.68 s. Exact disk continuation is
checked with all numeric state, host state, input history and CPU/phase hashes
equal after 64 further retirements; the final two cases pass in 39.11 s.

Peripheral schema 14 retains the selected clock profile, first-line state and
HBlank IRQ edge. Earlier snapshots migrate only with legacy defaults; absent or
incompatible new latches reject before mutation. This qualifies the stated
clock cases, not a complete fetch FIFO, DMA/PPU interaction, STAT-write transient
or OAM-corruption model. The existing BUS ABI still couples read/write access
to public mode; a retained independent sample shows VRAM reads blocked while
writes remain open before mode 3. Commercial runs keep their original profiles;
no evolution frame or clip is reclassified by this new homebrew evidence.

## Separate compiled PPU access gates

The optional `split_bus=True` circuit and `compile --split-bus` now give VRAM
and OAM writes their own permission bits. The host's DMG clock profile reports
read/write gate edges independently; coefficients enforce them inside actual
weights. The default circuit and active commercial runs keep the coupled ABI.
Peripheral schema 15 records the choice; machine restore rejects a checkpoint
with a different compiled ABI before numeric-state mutation.

Eight actual read/write/recovery combinations match the independent scalar CPU.
All four PPU gates match pinned CPU-disabled SameBoy at every T-cycle across
140,449 samples. Admission completes ten cases in 15.12 s. Seven further
scroll/object selections check startup, normal visible lines and frame-wrap
edges in 7.62 s. Both actual full-frame guests and 64-record exact disk
continuations pass in 35.74 s, retaining every CPU/access comparison and all
23,040 independent pixels. The small emitted checkpoint matches stock HF in
both independent read/write denial directions (one case, 163.69 s). Three
actual DMA denial/HRAM/restart cases pass in 9.89 s. Twenty-one unchanged
coupled-bus, documented base/CB phase and DMA cases pass in 239.37 s; 42 clock,
snapshot and legacy host cases pass in 17.85 s. The CLI rejects split access
with omitted bus gates (one case, 2.90 s). DMA/PPU overlap, active STAT writes and OAM
corruption remain separate fidelity gates.

## Checked inactive LCD profile admission

An existing checked run can now select the qualified clock/output profiles at
a fully reset LCD-off boundary with `configure_lcd_while_off`. Active display,
partial CPU state, pending intervals and uncleared latches/pixels reject before
mutation. Numeric CPU state, position, input and phase histories remain exact.
The returned declaration records the cycle, retirement count and prior/selected
profiles. The `bootproof --resume ... --configure-lcd-off dmg` route retains it
in both report and capture provenance; it does not retarget an active prepared
PPU or import inferred latches.

Two actual original guests switch after the fourth independently checked
retirement (T=36), then match both full independent PPU images and exact disk
continuation under the end/start compiled bus profiles: two passes in 36.58 s.
Inactive/admission checks pass in 10.94 s and the CLI requires a checked resume
(one pass, 2.77 s). Commercial evolution is separately advancing to its generated
LCD-off boundary before this option is applied; the existing export and clip
claims are unchanged.

A temporary output-sensitive support-invalidation screen also retains complete
numeric/trace/reference equality on the same 512-record full-memory interval.
CPU pairs are 21.196797→20.379814 s and 19.839158→20.287463 s: mixed, so rejected.
PERFORMANCE.md separates construction, restore, warmup and steady costs.
Production retains the previously qualified generic tensor kernel.

## Generated-write capture and segment qualification

The private `ppu_capture_compare` route now binds the prepared source, complete
checked execution and canonical captured PNGs to pinned CPU-disabled SameBoy.
The generated long LCD-off/on epoch determines callback ordinals and clocks;
pre-reset images and unexplained capture bounds reject. Every captured pixel,
including the explicitly qualified startup image, is compared independently.
Interval accounting supports the optional DMG first-line clock while preserving
the legacy receipt shape. No CPU registers, PPU latches or reference pixels enter
compiled execution through this checker.

Both original actual-weight prepared power-reset guests pass: 152,570 / 152,569
records, 647,948 / 647,944 T, seven captured images each, all 322,560 pixels
equal to independent PPU output. The final alternating pixels also match the
coordinate/palette formula. Two cases pass in 346.91 s. Clock/admission and
existing codec checks pass 38 cases in 5.27 s.

An optional PPU receipt can qualify per-frame pixels for a review GIF while
the separate whole-C preparation and final state/pixel comparison remain
mandatory. Both retained checked bundles pass that complete route, ten
corrupted-receipt rejections each, a deliberately failed final-C proof rejection,
and an exact seven-frame GIF decode round trip (3,299 bytes each). These checks
reuse the completed actual runs, without repeating CPU execution. Commercial
animation is not yet reclassified by this original-guest evidence.

The commercial evolution trace naturally reached its generated LCD-disable at
167,476 checked records / 772,996 T. Its exact saved boundary now continues with
the qualified DMG clock/output profiles and canonical PNG capture. The previous
visible, independently checked post-evolution PNG remains the technically
verified export. Publication still requires a separate rights review.
Uninterrupted boot naturally completed its last budget at 758,819 total records,
4,570,044 T / 53 frames (8,435.310497 s execution, 10.728234 s setup), and resumes
that checked state. The existing full-turn and paired Kadabra runs continue.

A temporary generic GDN fixed-point screen preserves all numeric bits and
complete traces on the same full-memory 512-record interval. Both steady CPU
pairs improve (21.056188→19.677913 s, 22.200041→20.337907 s). Original full-memory
programs retain all numeric bits and traces in eight further ABBA runs, with
lower CPU time in both pairs for both programs. Boundary17 wall time increases
under concurrent work, so this proves lower CPU work rather than a guaranteed
elapsed-time gain. PERFORMANCE.md separates all setup and steady costs.

The generic change is now retained: 40 native/cache/journal/tape checks pass in
174.01 s, and the forced-GDN-recomputation/rewind/external-mutation regression
passes in 4.90 s. Three stock-HF/literal-token/per-token checks pass in 410.62 s.
Eight independent DMA/object/full-frame and DMG-clock exact disk-continuation
checks pass in 132.40 s. Existing long-running jobs retain the kernel they
loaded; later safe resumes use the qualified change. No opcode semantics or
reference answers were added to the arithmetic backend.

## Opt-in STAT conflict and active LYC timing

A pinned independent peripheral diagnostic confirms a concrete false STAT IRQ:
the default four-T transient after a line-1/dot-251 write reaches HBlank at
dot 254, while the independent one-T conflict has already ended. The separate
`stat_timing="dmg"` option now models that shorter conflict and its final PPU
edge. Active STAT/LYC writes can evaluate HBlank immediately. The exceptional
OAM mask distinguishes visible-line starts, the last line-153 dot and frame
wrap. Default behavior and active commercial processes keep their old profile.

The CPU-disabled C adapter isolates the pinned DMG peripheral conflict, without
executing C instructions or feeding answers/pixels into the model. The STAT
matrix covers 360 old-enable/request/edge combinations: the expanded matrix
identified the last line-153 exception, then all 30 affected cases pass in the
targeted rerun (31 passes including constructor/CLI admission, 11.28 s).
Another 128 active LYC cases and transient snapshot admission pass in 24.75 s.
Sixteen existing PPU parser/mode/declared-memory checks pass in 6.87 s; three
new mode/option/CLI checks pass in 5.86 s. Legacy STAT/LYC/interval tests pass
47 cases in 24.59 s, and the clock/startup/bus/admission selection passes
48 cases in 31.46 s.

Both actual original guests match every scalar CPU/access retirement, an
independent full-C IF/marker result and visible frame, both CPU-disabled PPU
images, the coordinate formula and exact disk continuation: 35,145 / 35,144
records, 140,836 / 140,832 T (two passes, 24.97 s). Their generated guest stores
IF=`E0` and marker 42. The start-of-M case additionally selects all three
profiles after its fourth checked retirement at T=36 without changing CPU
numeric state or histories, then repeats the full proof (14.66 s).

Schema 16 serializes the new profile and transient mask, requires precise
pending-latch admission, and migrates older runs to `legacy`. The optional
`--configure-stat-off` requires the existing checked inactive LCD admission.
PPU capture receipts declare and bind the matching raw/DMG STAT replay. No
commercial frame is reclassified by this new homebrew proof. DMA/PPU overlap
and OAM corruption remain separate fidelity gates; raw peripheral DMA writes
and CPU-boundary DMA validation have different phase scopes, so the diagnostic
does not justify shifting every DMA event.

The new bounded, read-only full-C write observer records attempted bus writes
at their actual 8-MHz callback clocks, including blocked attempts and both
STAT transient writes. It never changes a write or runs in CPU-disabled PPU
mode. Four observer/admission/overflow tests pass in 5.79 s with identical
CPU state, raw DMA, memory, pixels and clocks against an unobserved control.
Two actual start-of-M HRAM guests also pass in 34.44 s: 765 / 796 records,
6,148 / 6,372 T, exact scalar traces, pending-DMA disk continuation and raw
independent OAM. Emitted DMA writes equal the C callbacks at T=5,472, or
T=5,648 and 5,696 for restart. This rules out a guessed CPU write offset as
the explanation for the remaining two-T raw-peripheral copy discrepancy.

## Per-T DMA data and STAT profile

The separate `dma_timing="dmg-cycle"` profile now copies its first/last bytes at
write+6 / +642 T and releases the final tail at +646 T. Warmup and tail suppress
public OAM mode without replacing the independent STAT IRQ mode. OAM selection
also recognizes the full active interval. Reset entry requires DMG LCD clocks,
split bus gates and start-of-M emitted phases. Peripheral schema 17 rejects
ambiguous new pipeline latches and prevents older schemas from selecting this
profile; existing `legacy` and `dmg` execution retain their timelines.

All 160 OAM bytes, active status, LY/STAT/IF and both IRQ latches match the
CPU-disabled independent peripheral at every T across 42 entry combinations
and 12 restart edges, including first/last-copy and tail boundaries. All 55
matrix/admission/replay cases pass in 8.04 s. Existing compatibility/admission
selection passes 16 cases in 3.32 s.

An original actual-weight full-memory guest supplies all tiles, WRAM source and
HRAM instructions through CPU stores, starts DMA with LCD enabled, then reads
recurrent OAM into markers `16,16,42`. It passes 35,434 scalar-checked records /
143,912 T, both independent PPU images, the full-C final markers/pixels and the
coordinate formula. The observed/emitted FF46 write is T=3,500. Exact disk
continuation from the checked pending pipeline at record 431 passes for every
numeric bit, position and complete host/input/CPU/phase history. The test passes
in 62.04 s: compile 5.446254 s, emit 20.079563 s, construct 2.623006 s; initial
execution 17.120782 s, following execution 4.672908 s. These are separate costs,
not a game FPS claim.

A separate visible-overlap diagnostic still finds eight stale object pixels
when DMA starts after OAM selection but before sprite fetch. Entry at line-1
dots 0 / 300 matches; dots 20 / 76 differ on eight pixels in row 1. This new
profile qualifies data/STAT timing and the stable actual frame, not complete
sprite-fetch collision or OAM-corruption behavior. Active commercial runs keep
their already selected profiles.

## Delayed object attributes during WRAM DMA

The per-T DMA profile now retains selected object Y/X and latches tile/flags
later during fetch. An active data pipeline redirects those reads to its
current OAM word; a coincident copy follows the attribute read. Existing
profiles retain their old renderer. Schema 18 stores pending fetch deadlines
and rejects missing/corrupt latches or an ambiguous older active fetch.
Read-only C fetch diagnostics remain outside production execution.

The expanded independent matrix passes 78 cases in 41.55 s: 72 complete visible
frames, five exact latch clocks with pending-state replay, and strict snapshot
admission. Eight multiple-object/priority frames pass in 9.57 s. All 1,843,200
pixels across those 80 visible images match the independent PPU, including
writes immediately around fetch and copy edges. Compatibility, raw DMA and
PPU-mode selection pass another 86 cases in 9.85 s.

The actual startup full-memory guest still passes 35,434 records / 143,912 T,
both PPU images, full-C markers/frame, the formula and exact pending-DMA disk
continuation (71.28 s). Compile/emission/construction are 6.152918 / 25.447930 /
3.132307 s; prefix/following execution are 17.511872 / 4.850773 s.

A second original full-memory guest executes a genuine nested delay loop and
starts DMA on the first visible frame, after old objects were selected. Its
initial assertion incorrectly expected an unblocked OAM read: the generated
mode-3 access returns `FF`, as independent C confirms. Its fully scalar-checked
pending checkpoint at record 9,625 is retained and continued, with no CPU state
replacement or repeated delay loop. The corrected current continuation passes
26,961 total records / 146,724 T, both PPU images, all 23,040 transient frame
pixels against the separate C CPU and coordinate formula, markers `FF,16,42`,
and an exact second disk continuation. C callback ordinal 2 is declared before
comparison; later settled pixels are not substituted. Emitted/C DMA write
clocks agree at T=76,980. Compile/emission/construction/restore take 5.447360 /
20.725191 / 2.613415 / 1.645239 s; following execution takes 4.301486 s. The
earlier failed test's 509.82 s total is not a separately measured prefix cost.

This closes the diagnosed stale-attribute cases. It does not qualify VRAM-source
DMA conflicts, every OAM scan-bus latch interaction, OAM corruption or the full
hardware FIFO. Commercial jobs continue their own selected profiles; their
frames are not reclassified by homebrew evidence.

## Merged-model priority: routed parameter bundle

The owner has prioritized merged pretrained integration before remaining PPU,
commercial boot, animation and trade gates. Bounded task-needed Crabbox use and
quantized learned weights are authorized; exact CPU coefficients/state remain
unchanged. Existing commercial jobs and private evidence are preserved.

`merged.py` now implements one registered model with frozen Qwen text layers,
registered emitted CPU coefficients, a joint disjoint token namespace and one
routed forward entry. The peripheral ABI enters that model for CPU forwards;
this does not invoke the existing separate external player. One safetensors
weight file contains both banks. Runtime snapshots bind to its hash and retain
both caches and pending action state. This is a custom heterogeneous runtime,
not a stock-HF dense merged checkpoint. See `docs/MERGED_MODEL.md`.

Two local tests pass in 11.82 s: matched tiny stock-HF prefill/continuation logits
are bit-identical, actual CPU retirements match the scalar reference, both
inactive banks preserve numeric state, and safe disk/fresh-loader continuation
is exact. The fixture language weights are untrained; pretrained action to
completed frame to continued language is the next gate, not an achieved claim.

Crabbox doctor/auth/capacity checks pass. One task-owned small AWS c7a.2xlarge
lease has eight observed CPUs and no observed GPU, a one-hour TTL and 20-minute
idle expiry. The inspected initial sync is 194 code/test files, 1,891,473 bytes;
commercial assets remain local. Public pinned Apache-2.0 language weights are
transferred separately. Broker usage currently reports this sole instance type
at USD 0.12 estimated / USD 3 reserved; those are observed broker figures, not
an independent provider invoice. Task-owned capacity will be released after
proof and measurements. Credentials and account policy are unchanged.

## Merged runtime continuation and offline checker

The combined file now retains Qwen's nonpersistent rotary buffer bits/dtype.
The earlier reconstruction candidate changed cached bf16 continuation and was
rejected. The official HF loader supplies the frozen text modules; vision
modules are discarded. New observation turns append to the preserved language
token prefix, avoiding the upstream full-history template's removal of earlier
thinking markers. Whole-model dtype conversion is rejected so an attempted
language quantization cannot alter exact CPU buffers.

Three bf16 routing/persistence tests pass on the Mac (13.02 s) and the isolated
Linux lease (12.46 s). Pending-action disk restore preserves its original frame
deadline, input history and all CPU numeric bits without repeating the button
edge. Two offline-checker tests pass locally in 12.17 s: every generated phased
retirement is independently replayed after a button edge; an intentionally
corrupted CPU result is rejected; all 23,040 original homebrew pixels match the
pinned C renderer. No checking result feeds production execution.

`mergedproof.py` is ready for the pinned pretrained two-decision, two-frame
acceptance. Its report separates setup, prefill, first-token, decode, bridge and
each completed frame; independent CPU, stock language and C pixel replay occurs
after timing. The public weight upload is still progressing. No completed
pretrained merged-frame or quantized-language proof is claimed at this point.

## Optional int8 learned projections, exact CPU retained

The combined runtime can now save/load per-channel int8 learned projection
weights and per-token int8 activations with actual Torch int8 matrix products
and int32 accumulation. Embeddings, the tied output head, norms, attention and
language recurrent state retain their original dtype. The exact emitted CPU
bank is not selected by this transform. No pickle, external quantized model or
retraining is used. Conversion requires a fresh language context.

Twelve targeted tests pass locally in 21.00 s and on the task-owned Linux lease
in 22.06 s. Six independent int64-product comparisons cover one-channel and
larger projections, bias and zero inputs. Safe quantized-model loading resumes
language logits and every CPU numeric bit exactly. All emitted coefficient
buffers remain unchanged by conversion. Against the seeded tiny untrained bf16
baseline, observed maximum logit error is 0.009765625, cosine similarity is
0.9998912215 and the greedy token agrees. This is a mechanics result, not a
pretrained-quality or speed claim.

The real pretrained proof runner has an explicit optional int8 mode. It records
lossy score/greedy differences against the pinned original stock model, tensor
payload sizes, actual process RSS, selected peripheral profiles and individual
latencies. Its default remains unquantized bf16 for the first acceptance.
The supplied circuit must pass full-memory/1 MiB MBC3/phased-I/O admission before
learned loading. The original public checkpoint upload continues; commercial
assets and generated proof files remain outside Git. Broker usage most recently
reports USD 1.25 estimated / USD 3 reserved for the sole task-owned instance.

## Actual pretrained combined-file action smoke

A 1,951,565,892-byte combined bf16 bundle was saved and freshly loaded locally.
Its SHA-256 is
`768cf9a9545c5948cad56e89d2f75e971a0ba244e8062c6f31d53e5a68ec6aa3`.
The pinned pretrained language bank generated `RIGHT` for one frame. Its internal
full-memory emitted CPU consumed that button edge and stored joypad nibble 14.
All seven retirements and their read/write phases match independent replay:
303 CPU forwards, 64 T cycles, 595 language tokens. Raw CPU tokens remain outside
the language context. The LCD remains off in this short smoke; no completed
frame is claimed. Other local project jobs were active, so this is functional
evidence only, not an isolated latency result. The full-frame runner will
measure native-kernel setup and total setup separately from the timed workload.

## Verified pretrained merged full-frame acceptance

The isolated bf16 run at `bc3a2ee` passes the complete merged priority's first
acceptance. One freshly loaded combined file produces two actual pretrained
`RIGHT` actions and two internally executed original homebrew frames, with a
frame observation returned to the preserved language context. Independent checks
after timing match all 5,928 retirements and their read/write phases, all 23,040
pixels against C and the coordinate formula, and every logit across 28 calls
against unchanged official stock Qwen. Safe disk rewind and fresh-loader
continuation preserve language logits, every CPU numeric bit and host state.

On the isolated eight-vCPU CPU-only c7a.2xlarge, setup takes 18.137 s, decisions
2.352 / 2.071 s, and frames 148.891 / 146.248 s. The frames execute 2,991 / 2,926
instructions and 149,074 / 146,392 CPU forwards: approximately 20 instructions
and 1,001 CPU forwards per second. Peak process RSS after frames is 5.449 GB;
the final 9.175 GB peak includes fresh-loader and independent checks. Detailed
wall/process-CPU, setup, token, hash, device/dtype and profile evidence is in
`docs/MERGED_MODEL.md`; private raw reports remain outside Git. These are actual
full-memory measurements, not a real-time FPS claim.

The CPU circuit is unchanged and exact. The host supplies the PPU and other
peripherals; this fixture retains its legacy peripheral profiles. The task is
guided and its guest polls the direction only during initial sprite setup.
No autonomous strategy, vision, uninterrupted commercial boot or trade claim is
added. A sequential matched int8 learned-projection run is in progress on the
same lease; commercial jobs remain local and preserved.

## Real int8 candidate rejected; bf16 retained

The actual 186-projection W8A8 candidate saves and freshly loads a
1,455,579,716-byte combined file. On the same first 582-token prompt it emits
`{"buttons": ["RIGHT"]}`, omitting required `frames`. The strict bridge rejects
it with no action injection or CPU state change. All 5,285 emitted CPU buffers
remain bit-identical to bf16. Stock Qwen on the actual candidate prefixes agrees
with seven of eight greedy choices; maximum logit error is 2.671875.

The invalid seven-token response takes 1.799 s versus bf16's valid thirteen-token
response at 2.352 s. Those are different outputs, not an equivalent-action
speedup. No int8 completed frame or gameplay throughput is claimed. Bf16 remains
the qualified default; the optional int8 mechanism is not pretrained control
quality. An earlier int8 save hit a RAM-backed `/tmp` quota before execution;
moving only its work directory to the existing persistent volume resolved that
storage failure. No provider or account policy changed.

The checked bf16 bundle is retained locally with exactly the remote proof's
full-file SHA-256. Its numeric payload already matched the local public tensor
payload; transferring the checked header avoided a second large weight download.
The successful report/PNG with adjacent provenance and the rejected int8 report
are retained privately. The existing meaningful commercial export is unchanged.
The sole task-owned Crabbox lease is released. Its terminal broker row reports
3,236 runtime seconds, USD 2.70 estimated/committed, USD 3 reserved and zero active
leases of this instance type; this is broker accounting, not a provider invoice.
No other leases were changed. The next priority is continuous gameplay and the
reproducible demo.

## Verified compiled evolution review segment

The previously pending DMG-clock evolution run completes at 570,088 checked
records / 2,728,476 T / 32 complete host frames. Its continuation adds 402,612
records in 3,624.397 s; local jobs were active, so this is not an isolated latency
benchmark. The original reference-prepared condition remains disclosed. The
clock/startup change occurs only at the guest's checked LCD-off boundary, without
importing later CPU state or pixels.

All 21 newly captured post-reset images now match pinned independent SameBoy
PPU-only replay: 483,840 exact pixels, zero missing or different captures. The
checker replays 18,529 generated writes at their original T-cycles and binds the
source, checked checkpoint, capture manifest, complete CPU/access hashes and LCD
power epoch. It supplies no execution results to the compiled CPU. A separate
pinned C preparation/final comparison also passes the final 23,040 pixels, five
state bytes and both species transitions from 176 to 178.

The private `latest-compiled-segment.gif` and adjacent `.gif.json` contain those
original 21 compiled-host images. A complete lossless decode round trip matches
all pixels, frame count and order. Playback is fixed at 10 fps for review; it is
unrelated to inference speed. The requested nonuniform `latest-compiled.png`
and adjacent provenance are refreshed from the same checked run. These remain
private reference-prepared segment/final-frame proofs with a disclosed host PPU;
no full-animation, uninterrupted-boot or compiled-trade claim is added. Existing
boot, continuous full-turn and paired-cable runs retain their selected profiles.

## Offline merged-model evidence replay

`python -m qwengameboy.merged_demo` now exports a self-contained HTML replay of
the passing merged proof. It binds all eight retained implementation hashes to
the declared full source commit, decodes the supplied original homebrew PNG,
checks its byte/pixel hashes and formula, and admits only the passing pinned
bf16 action/frame/stock-logit/continuation report. Failed or quantized candidates
cannot be presented as this passing run. The page includes selected measurements,
explicit custom-runtime/host boundaries and manually navigated learned decisions
and frames; it performs no inference and claims no playback throughput.

The private real export passes admission against proof source `bc3a2ee`; it
contains no commercial assets, full raw report, private paths or observations.
Thirteen export/admission/source/privacy/navigation cases plus two existing
independent-checker cases pass in 9.86 s. Ruff passes. Browser access is unavailable
on this worker, so rendered HTML visual inspection remains unverified; the
retained embedded PNG's independent pixel proof is unchanged. Actual reproduction
and replay commands are in `docs/DEMO.md`.

Post-integration profiling of a frozen checked full-memory boot prefix covers
128 retirements / 5,042 physical forwards. Every retirement and bus clock passes
independent replay after profiling. Instrumented forward time is 3.503768 s:
normalization 0.476860 s, convolution 0.631705 s, GDN 0.168887 s and matrix calls
1.176157 s. Categories can overlap; three existing commercial jobs were active.
No game-FPS or kernel improvement is inferred. Two exact argmax variants retain
all compared state bits but give mixed or essentially flat original-program
timings; both remain unadopted. The qualified kernel is unchanged. Continuous
boot, battle-turn and linked-trade jobs continue on their existing routes.

## Qualified exact output-logit pruning

The native tensor runtime now derives a binary interval tree from finite sparse
head coefficients. Conservative rounded upper bounds eliminate only rows that
cannot reach the current winner. Reached leaves retain the original ordered
COO sum and bf16 rounding; equal bounds remain eligible so ties still reject.
Nonfinite/extreme inputs, duplicate coordinates and unsupported head shapes
retain the original full projection. The backend contains no CPU opcode or
address semantics. CPU coefficients, recurrent state and snapshot schemas are
unchanged; the bounded path returns a greedy token rather than a full head
vector. Derived intervals rebuild on binding/restore.

Four alternating pairs of the original full-memory boundary/store programs
preserve every trace, next token, position and numeric bit. Mean steady process
CPU times fall 0.313012→0.274351 s and 0.093891→0.075845 s. A separate frozen
busy-prefix ABBA comparison executes 16 warmup records / 627 forwards and 512
measured records / 20,175 physical forwards per run. Both CPU pairs improve:
13.702757→12.553119 s and 15.143498→13.284031 s (8.39% / 12.28%). All 528 new
retirements and bus clocks replay independently after timing; complete CPU/
phase/input histories, final host state and all numeric bits agree. Setup,
construction, restore, seeding and steady costs are separate in PERFORMANCE.md.
These Darwin arm64 measurements have concurrent project jobs; no isolated
game-latency or FPS result is inferred.

Twenty-six native/math/journal cases pass in 19.23 s. Fifteen cancellation,
stock-HF/token/replayed-state, full-frame, active-LCD DMA/disk, LCD power/reset
and merged-bank cases pass in 1,005.95 s. Two targeted actual-forward fallback/
admission cases pass in 1.60 s. Numeric cases include every bf16 input pattern,
nonfinite/extreme fallback, arbitrary COO order, cancellation and ties. Ruff and
whitespace checks pass. The retained kernel hash is
`a6766adaca51189dd73ac61156900e3f45795484d87eb18e7b67d6e6d9ac9a1d`.
Existing commercial jobs preserve their loaded runtimes and profiles. The next
performance investigation is emitted trace/register feedback; merely dropping
serialized fields would omit register writes and is not a valid optimization.

## Actual emitted vector-feedback spike

An explicit opt-in circuit now emits its entire next commit embedding through
a frozen numeric projection. A second emitted projection supplies canonical
trace bits. Stock HF consumes that generated `inputs_embeds` vector through its
unchanged GDN layers; the native path exposes a generic vector input and residual
buffer. All CPU register updates remain in emitted heads. The host neither
interprets opcodes nor assembles register payloads from decoded CPU values.
Compiled fetch/read/write phases are mandatory. The default token compiler,
retained merged bf16 bundle and existing commercial jobs keep their routes.

The first actual stock-HF proof passes nine original stack/rotate/flag/store/load/
HALT instructions. All physical greedy outputs and every generated feedback
embedding/readout bit match the sparse tensor executor. Canonical CPU records
match independent scalar execution and the token baseline; input/phase/host
states agree. These three first-gate cases pass in 136.70 s. Three additional
native/sparse state and safe-disk/fresh-loader cases pass in 38.06 s. Every
compared recurrent/history bit and pending-vector continuation agrees. The
native admission/reuse guard case passes separately in 24.09 s.

Four alternating full-memory pairs of the same boundary17/store5 programs pass
all independent retirement/access checks after timing. Mean steady process CPU
cost falls 0.494857→0.250825 s and 0.126044→0.063455 s; physical forwards fall
718→259 and 205→70. Every pair improves by 47.94–51.61% / 48.69–50.82%.
Compilation, emission, native compile/load and construction/ROM/seed costs are
separate in PERFORMANCE.md. Cross-variant canonical CPU/phase/input/host states
agree; same-variant final numeric bits, position and next token repeat exactly.
Different circuit layouts do not claim internal-bit equality. A report-writer
failure after the first successful comparison was fixed; these figures use the
complete repeated private report. Concurrent project jobs/tests are disclosed.
No game-FPS or commercial latency improvement is inferred.

The original full-memory homebrew frame also passes: 2,985 retirements, 68,232
physical forwards, 70,724 T and all 23,040 pixels exact against independent C and
the coordinate formula. LCD enable at T=500 precedes the first completed frame
by 70,224 T. Setup takes 32.320023 s and execution plus inline checking takes
60.265226 s; the single test completes in 96.43 s. The host PPU remains disclosed.

The ordinary native math/head/journal regressions pass 27 cases in 22.69 s and
the existing machine cases pass eight in 20.82 s. Stock-HF, timed-write,
peripheral and merged-bank compatibility pass 20 cases in 393.43 s. Existing
idle/period cache regressions pass 25 cases in 377.34 s. Numeric reuse, HALT IO coalescing and linked
scheduling are rejected for the experimental mode. Prepared commercial snapshots
are not converted. Stock AutoModel loading of the extension's auxiliary buffers,
exhaustive vector-mode ISA/peripheral coverage and pretrained merged-bank feedback remain
unqualified. See `docs/VECTOR_FEEDBACK.md` for the exact custom-runtime boundary.

## Vector-feedback control and banking qualification

Nine further full-memory cases pass in 84.23 s. IRQ reassertion during service,
the HALT bug, STOP/button wake, EI delay, RETI, IF/IE stores, execution from RAM,
banked ROM fetch and distinct cartridge RAM banks all match the ordinary token
circuit. Every generated retirement and bus clock also matches an independent
scalar replay after execution. The wake is the same declared external input;
the checker supplies no CPU results. Complete CPU/phase/input histories and
final host state match across the two actual emitted-weight variants. These
cases qualify the changed register-feedback protocol; they do not add a new
pretrained, commercial-game, full-ISA or linked-vector claim.

## Graph-free stock-HF vector checkpoint loading

`stock_loader.load` now materializes actual HF layers from the safe sparse
coefficient file, with explicit auxiliary-buffer registration and no compiler
graph. The same small emitted CPU passes byte comparisons of every parameter,
buffer and all 50 physical-forward logit vectors against direct emission.
Its three retirements, bus/input histories and final host state match, and
independent CPU replay passes. The strict byte comparison and capacity/metadata
cases pass in 52.97 s; nonzero inert-layer rejection passes in 17.24 s. An earlier
numerical/dtype-only comparison passed in 54.83 s; byte checks strengthen that
evidence to include signed zero.

The default dense tensor-payload limit is 8 GiB and excludes cache/process
overhead. It rejects the full-memory dense circuit before allocation. This is
a small-model fidelity/reproduction path, not a full-memory performance route
or ordinary AutoModel extension. Default and retained pretrained merged routes
are unchanged. The next integration gate is this qualified feedback protocol
inside the registered combined model, with separate language/CPU state checks.

## Combined-file vector routing and continuation

The combined loader now selects the qualified vector adapter from its declared
CPU coefficients. Auxiliary projections remain registered inside the combined
model and every CPU forward enters that model's reserved stream. The retained
token bundle keeps its existing route. Both independent state banks, safe-file
continuation and learned-int8 mechanics pass nine tiny-language cases in
20.95 s; the token-only pending-vector fixture is correctly skipped. The new
pending-vector case preserves language logit bytes and every CPU state bit
across a language call, disk snapshot and fresh combined-file loader. No CPU
trace enters the language context.

These language fixtures are untrained. The separate real pretrained acceptance
now passes as recorded below. Its runner emits proof v2 with additional feedback
source hashes and byte-level stock-logit checks. Existing token proof v1 remains
supported. Fifteen replay/demo regressions passed in 8.22 s before the v2 export
extension. Commercial jobs retain their loaded runtimes.

## Actual pretrained vector-feedback acceptance and replay

Source checkpoint `ecb0f1e` passes the real pinned Qwen3.5-0.8B bf16 two-turn
acceptance. A fresh combined safe file produces two valid RIGHT/1 actions,
executes two completed original homebrew frames and returns a text observation
to preserved language state. All 5,928 retirements and phased accesses replay
independently after timing. All 23,040 pixels match pinned C and the coordinate
formula; all 28 retained stock pretrained logit vectors match byte for byte.
Safe disk rewind and a fresh loader preserve language, all CPU numeric bits and
host state exactly. The CPU trace and raw frame hashes equal the retained token
proof: `a434b45fd8d68c0802727a656313c16108e00ace32a3a35dd7eb866b7c55ec47`
and `ac6074d11ff11b47f8e6692f6a4fea483dc20d099ed979e5dc65eb29567127c9`.

The local Darwin arm64 CPU-only run observes 18 logical CPUs and four Torch
threads, with three existing commercial jobs active throughout. Setup is
11.534573 s wall / 10.283000 s process CPU, excluding imports and prior CPU
compilation/emission (5.969585 / 16.277557 s wall). Decisions take 31.420444 /
36.013461 s wall; compiled frames take 44.495536 / 41.398649 s wall and
44.305238 / 41.169329 s process CPU. Frames retire 2,991 / 2,926 instructions
using 68,317 / 67,390 physical forwards. Relative to the same canonical token
workload this removes exactly 27 forwards per retirement. The old benchmark ran
on different hardware; these wall times do not establish its speedup. Detailed
setup/prefill/decode/throughput/RSS evidence is in MERGED_MODEL.md.

The combined file is 1,951,580,772 bytes, SHA-256
`d83d7d7f0b45242b13dd9c6bbeaa83193dbd05e739d336c501d0b6df3a9b1ca1`.
The opt-in CPU file is 446,778,068 bytes, SHA-256
`bb6d7566b9070132c8fc017cbb29e46a28a1f1e9220522c7323e10d6e75a608b`.
Both and the report/PNG/continuation remain private and outside Git.

The offline HTML exporter now admits v2 only with its explicit vector protocol,
the two additional source hashes and passing frame/action/logit evidence. All
18 export/admission/navigation tests pass in 1.91 s. The real private export is
9,140 bytes with SHA-256
`cf92f68551d4b4c0ea03eb3c4b3508999ae20641d5f00b1a75634c4d9dd12b80`.
It performs no inference. Browser visual inspection remains unavailable; source,
pixels and scripted navigation are checked. Existing meaningful commercial PNG
and GIF exports are preserved. Host peripherals use the disclosed legacy
profiles here; no new strategy, vision, cartridge boot, battle or trade result
is claimed. Continuous commercial jobs remain active; peripheral edge fidelity
and their natural proof milestones remain the next independent work.

## Object data fetches and an actual mid-fetch guest

The opt-in `dmg-cycle` host profile now retains separate low/high sprite bytes,
read two/four T after attributes. A size change between the reads previously
produced 7–8 incorrect pixels. Forty-two new visible-frame cases now match the
independent PPU across both size directions and three alignments; all 122 new
and existing WRAM-DMA visible images match (2,810,880 pixels). Four pending-latch
cases also check distinct rows and X/Y flips. Schema 19 persists those future
reads and rows, rejects corrupt state before mutation and rejects older active
states whose already fetched bytes are unavailable. Inactive older states
migrate; default commercial renderers retain their selected behavior.

The combined host matrix has 186 passes and one rejection-message ordering
failure in 50.12 s. The guard ordering is corrected; six focused cases pass in
6.24 s. Five strengthened distinct-row/latch/STAT cases pass in 6.91 s. Another
23 legacy host/observer cases pass; updating the old schema-number assertion
then passes with two object-frame cases (three tests, 26.59 s). The existing
actual full-memory DMA/frame/disk case passes in 52.36 s.

The new original full-memory compiled guest changes LCDC size between its
sprite data reads through actual generated bus phases. All 24,630 retirements
and accesses match scalar replay. Both independent PPU images, the full-C
transient visible frame and formula agree at T=143,748. A fresh machine resumes
the pending high byte from safe disk with exact numeric/host/history state.
The test passes in 211.06 s: compile 4.423131 s, emit 14.295355 s, construct
2.342454 s, prefix 182.047368 s, following execution 0.541599 s. These contended
correctness costs are not FPS. FRAME_PROOF.md records exact hashes and the
existing one-T LCDC conflict boundary difference; no guessed clock shift is
introduced. VRAM-source DMA conflicts, sprite-enable abort edges, OAM corruption
and full BG FIFO remain unqualified. Active commercial runs are preserved.

## Bounded object-fetch aborts and continued battle script

The opt-in per-T profile now cancels unfinished object fetches when sprites
are disabled, discards those selected entries and releases the object stall.
Finished rows remain available. Clipped initial BG refill and an earlier queued
object overlay retain their existing path because complete FIFO state is absent.
No authoritative OAM or CPU register is changed by this host PPU behavior.

The strengthened selection passes 74 cases with three explicit expected
failures in 32.98 s. Seventy abort cases match pixels and scanout positions;
48 also check mode transitions through HBlank and exact snapshot replay.
All 73 visible images match the independent PPU. The three expected failures
strictly characterize the existing partially clipped initial-refill clock gap:
161 / 161 / 159 unequal samples, while pixels remain exact. Four distinct-row
pending-latch regressions also pass. A broader first attempt had nine position
failures; retaining the unsupported refill/overlay paths removes six rather
than claiming a complete FIFO. Details are in FRAME_PROOF.md.

The continuous battle run naturally completes its next budget at 3,514,368 total
checked records, T=18,751,904 and 267 frames. Its script has completed 33 of 58
actions; the pending neutral interval targets frame 272. The run reports
24,947.124827 s checked execution, 216.431802 s snapshot writes and 40.013890 s
setup under contention. Its exact saved state resumes on published `d4927a3`
with the same action controller and one further bounded instruction budget.
The first 16,384 new records pass. This is continued execution, not a completed
battle-turn result. Uninterrupted boot and paired Kadabra jobs remain active.

## Bounded merged cartridge continuation harness

The private `merged_cartridgeproof` runner reuses a qualified combined bf16
bundle and restores a frozen, independently checked compiled cartridge boundary.
It requires an explicit declaration of inherited preparation. Two guided
RIGHT/1 decisions must each complete a frame through physical CPU forwards;
language cache bytes must survive those phases. Independent scalar replay and
stock pretrained logit checks run afterward. Safe disk rewind and a fresh
combined loader must preserve CPU bits, host state and language logits.

Nine focused tests pass in 12.26 s, including actual emitted tail replay from a
nonzero checked prefix, explicit STOP wake, corrupted results/edge clocks and
cache-bit changes. Ruff passes. This tests the initial harness; actual commercial
combined-model acceptance now passes as recorded below. Its source retains the disclosed
reference-prepared normal-evolution lineage. Existing continuous jobs and
meaningful commercial exports remain preserved. Timings under their contention
are functional evidence, not an isolated latency benchmark.


## Actual merged pretrained cartridge continuation

Published source `3c349e4` passes two guided RIGHT/1 actions from the frozen,
validated compiled post-evolution state at 570,088 records, T=2,728,476 and
frame 32. Frames 33 and 34 execute 16,125 / 16,222 physical retirements and
600,862 / 604,181 CPU forwards, each spanning 70,224 T. All 32,355 new records
and accesses, including eight subsequent continuation records, match independent
replay. All 28 pretrained logit vectors match stock bytes. Language cache bytes,
all CPU numeric bits/position and host state survive CPU phases, safe disk
rewind and a fresh combined-file loader.

Setup is 15.568666 s wall / 13.213330 s process CPU, excluding imports and prior
compilation. Decisions take 41.142854 / 46.556585 s wall; compiled frames take
414.039565 / 441.291196 s wall and 400.418472 / 426.476235 s process CPU. These
local CPU-only measurements overlap the three preserved commercial jobs.
Peak RSS after frames is 4,627,021,824 bytes; final peak 8,787,558,400 bytes also
includes fresh-loader and independent stock checks. No isolated speedup follows.

The raw runner report accidentally used each final instruction's clock as the
frame start. Its invalid 8-T interval fields are retained unchanged in that raw
report. A separate corrected report derives 70,224 T per frame from saved actual
retirement bytes; their sum exactly matches the saved host clock delta. Its
SHA-256 is `052dfc867873255538c38a1c69ab0997901b4bedd47add0d737bdca9db0228aa`.
The runner now keeps the frame start separately and audits it against retirement
clocks. Both runner/comparison selections pass 20 tests in 14.07 s; Ruff passes.
Execution itself, measured wall/CPU costs and pixels were not changed or rerun.

The new CPU trace is
`d1252d02952d026fa6c6c1e74e8605c6cd63dda912601e31c368a1e84185821a`;
the visible frame is
`068f2592cdcb2bb053550e8a003413469ee14e65dc551149272ca92a75d7d18a`.
All runtime hashes match source `3c349e4`. The source keeps its disclosed
reference-prepared normal-evolution lineage; this is not cold boot or autonomous
strategy. The host uses DMG LCD timing, legacy DMA/STAT and end-of-M bus sampling.
There is no new independent commercial pixel-fidelity claim. The meaningful
compiled PNG, safe continuation and both reports remain private; earlier
independently pixel-checked exports are preserved. The clean matched merged homebrew
benchmark now passes as recorded below.


## Clean matched merged frame acceleration

The dedicated eight-CPU AVX512 lease passes one matched token/vector pair with
two guided original homebrew frames each. Token frame wall costs are
137.934826 / 135.657480 s; vector costs are 67.796443 / 66.546417 s:
2.034544x / 2.038539x measured acceleration. Process CPU costs are
137.941032 / 135.667538 s versus 67.806840 / 66.559417 s. Setup is separate at
17.411379 / 17.252935 s wall. Each variant retains 5,928 independently replayed
retirements/accesses, 28 byte-exact stock vectors, exact continuation and a
final independently checked 23,040-pixel image. Canonical traces, learned token
prefixes, observations and images match. Saved forwards are exactly 27 per
retirement; no numeric/token reuse or opcode emulator supplies CPU results.

Four alternating full-memory program repetitions separately show mean CPU costs
0.592496558 to 0.304539352 s and 0.153559697 to 0.074480623 s, 48.600655% and
51.497284% lower. Detailed setup, prefill/first-token/decode/bridge costs, CPU
throughput and cumulative process RSS are in MERGED_MODEL.md. The sequential
frame pair is not a repeated variance study or commercial-game FPS evidence.
All eight proof artifacts are collected and hash-verified outside Git, with all
runtime sources matched to published `3c349e4`. The comparison SHA-256 is
`0b07be12c49dc1a99cda2a3a45440b991da806cea5d4b4f038b28b77fe6818e7`.

The exact task-owned lease is released after 1,305 s; broker aggregate deltas
report USD1.09 estimated/committed, not a provider invoice. No commercial data
was sent there. Bf16 remains qualified; the earlier all-projection int8 action
candidate remains rejected. Existing meaningful commercial exports and the
three active commercial routes are preserved. Next: their continuous battle,
uninterrupted title/boot and paired Kadabra milestones, plus remaining bounded
peripheral fidelity work; none is claimed complete by this integration result.


## Stable safe-file packaging

A bounded check finds ten distinct file hashes/metadata orders in twelve saves
of identical tensors, despite identical numeric payloads. New CPU, combined and
runtime snapshot writes now canonicalize only the safetensors JSON header,
streaming the unchanged payload with a 1 MiB copy buffer. Writes use adjacent
temporary files and atomic replacement; failure retains the previous file.
New files are private mode 0600. No old checkpoint or snapshot is rewritten.
Existing format tags/loaders and strict snapshot-to-bundle hash bindings remain.

The initial safe-file/checkpoint/combined matrix passes 21 tests with one
expected token-only skip in 39.52 s. Strengthened actual CPU/snapshot and both
combined-protocol repeated-save cases plus two independent emission processes
with different hash seeds pass four selected tests in 38.80 s. Mixed dtype,
signed-zero and NaN bits survive exactly. Twenty proof-export/source-verification
cases pass in 2.82 s, including optional new writer hashes; older retained
proofs remain supported. Ruff passes.

A disposable copy of the retained 1,951,565,892-byte combined bf16 file produces
the same canonical SHA-256 on two independent saves,
`772adc50d5193bceb527359108e86cbe8520a8f4d7b328e8886494081e3b8318`.
All metadata/tensor descriptors and the complete numeric-payload hash match the
original; a fresh full combined loader succeeds. This check takes 14.704659 s
under existing local contention and is packaging/load evidence, not new
inference latency. The copy is removed and the original bundle remains intact.
New reports bind the writer source hashes. Rewriting a file changes its container
hash even when coefficients match, so old runtime snapshots keep their original
bundle binding. The earlier execution and benchmark results are not relabeled.

## OAM-scan checkpoint consistency and corrected abort edges

Line rollover now clears the completed-object flags together with the previous
line's selected entries, fetch queues and fetched bytes. Previously a newly
selected object during mode 2 could reuse the previous line's index while its
old completed flag remained set. The strict snapshot checker correctly rejected
that inconsistent state. All 81 boundaries across the following OAM scan now
restore and continue exactly; LY and STAT also match the independent PPU.
No CPU circuit, snapshot schema or legacy commercial timing profile changes.

The clipped-abort fixture now probes its deadline, restores its pre-fetch
snapshot and advances to the exact requested clock. Its earlier negative tick
silently exercised a later edge twice. The actual earlier edge passes, leaving
two explicitly characterized clipped-refill clock gaps, not three. All visible
images remain exact. The object-abort/data/DMA selection passes 204 tests with
two expected failures in 68.51 s; Ruff passes. Complete BG FIFO and generic
clipped-abort timing remain unqualified.

The live battle script completes another natural budget at 4,562,944 checked
records, T=23,335,364 and 333 frames. It reports 2,719.202486 s checked execution,
334.163528 s snapshot writes and 21.410162 s setup under contention. CPU and
phase trace hashes are respectively
`6d8513a55c9a4fc1f41c9f3c84b1a17b3afcb4ac5f2cc0063a6499799ce5626b` and
`53b3061fdc50be785ff57826365ef6e1821ec3dd988298ada01442e86084c74f`.
Its exact saved state continues with action 41 of 58 pending, targeting frame
336. This is progress, not a completed battle turn. Uninterrupted boot and
paired Kadabra routes remain active; the merged-model and clean benchmark
milestones above remain qualified independently.

## Explicit hidden pixels for clipped object fetches

The opt-in per-T profile now separates initial warmup from eight discarded
pixels when nonzero left-clipped sprites are selected without a window or an
SX=0 sprite. Fetches occur at their hidden positions; aborting releases the
fetch stall while retaining the remaining hidden pixels. Objects passed while
disabled are discarded from the retained selection rather than fetched again
at visible x=0. Authoritative OAM and the exact CPU graph remain unchanged.

Peripheral schema 20 retains this future progress. Missing/out-of-range active
progress rejects before mutation; old schema-19 active clipped transfers reject
when their missing state cannot be reconstructed. Inactive and pre-transfer
states migrate with zero hidden progress. LCD-off and line rollover clear it.
Existing legacy commercial timing profiles retain their execution route.

The expanded selection passes 492 cases in 177.88 s, including all seven fine
scroll values at three clipped positions. The two earlier clipped expected
failures now pass. There are 303 exact abort images with exact scanout checks
and restored continuation. One newly added completed-overlay edge exposes four
unequal pixels and 154 unequal scanout samples; its complete host/reference
image hashes and exact mismatch counts are pinned as a known expected failure.
The final targeted migration/known-edge checks pass one case with one expected
failure in 5.53 s. Ruff passes. Complete BG/object FIFO, SX=0 combinations,
window-during-fetch and generic queued-overlay aborts remain unqualified.

A new original emitted guest disables sprites during a clipped fetch, then
reenables them through ordinary instructions. All 24,627 retirements/accesses
match scalar replay through T=143,748. Both images match the independent
CPU-disabled PPU; the final visible image also matches full C and formula.
Safe disk at record 7,215 retains two
hidden pixels after the generated abort; a fresh machine reproduces exact
numeric state, host, traces and histories. The qualified literal tensor-write
replay remains disclosed. The proof passes in 225.82 s under contention;
compile/emit/construct/prefix/following costs are 3.664365 / 18.610607 / 1.890473 /
194.259512 / 0.613265 s, not FPS. The visible frame SHA-256 is
`b0cf5b8a9e4708c90c891056c30cb7cbfe297756787f76b60ab4056ee74f089f`.
The existing one-T full-C LCDC conflict boundary is unchanged and explicit.

## Independent pixels for the retained merged cartridge continuation

The new `merged_ppu_check` checks the retained combined-model snapshot without
running either CPU or language inference. It binds the unchanged raw execution
report, its clock-corrected derivative, the saved combined state, the checked
compiled prefix and the original reference-prepared memory. Inherited CPU,
phase and input histories must remain exact. Original preparation remains
328,632 reference frames; execution remains the earlier `3c349e4` result.

All 23 frame hashes after the generated long LCD reset match the independently
rendered PPU hashes: 21 inherited frames and both new Qwen-guided frames.
Comparison uses ordinal captures and logged `ppu-vblank` events, which match
the raw C callback clocks. LY=0 completion clocks are distinct and are not
shifted into capture times. The two new callbacks occur at T=2,794,135 and
2,864,359. Their common raw-frame SHA-256 is
`068f2592cdcb2bb053550e8a003413469ee14e65dc551149272ca92a75d7d18a`;
the final 23,040 pixel bytes also compare directly. No reference pixels enter
compiled execution or the exported image.

Eighteen original-fixture tests pass in 2.78 s, covering raw capture clocks,
startup flags, ordinal/pixel mismatches, packed history prefixes and changed
snapshot/report bindings. Ruff passes. The first actual comparison reaches a
report-writer type error; the fixed writer's retained check passes completely.
This supplements the earlier CPU/access, stock-logit and safe-continuation
proof; it does not rerun or relabel its contended latency measurements. The
commercial host retains its disclosed legacy DMA/STAT profiles. Uninterrupted
boot, the complete battle script and paired Kadabra remain separate active gates.

The retained PPU supplement SHA-256 is
`7b6b483818f6782845366bcfef6a3639e37b0a5331b801486d9095c9cfad3e2a`.
The rolling private PNG/provenance now show the checked merged overworld;
the prior evolution export is archived. PNG SHA-256 is
`fcbab1c932d6e25d39574299fca930dc7ad96a074609f309fcbd1ab0aaa3a650`.
Future cartridge proof reports bind their saved continuation SHA-256 directly;
the checker accepts that normal form as well as the preserved historical clock
correction chain. The harness/checker selection passes 32 tests in 10.77 s;
the final direct/corrected binding subset, including a null correction guard,
passes 11 tests in 1.54 s. Existing proof artifacts are unchanged.

The uninterrupted cartridge route naturally completes its slower budget at
1,807,395 checked records, T=9,000,284 and 116 frames. Setup / checked execution /
snapshot writes take 14.571791 / 19,779.319150 / 108.472780 s under contention.
Its exact saved state then continues with qualified atomic record/token
tensor-write replay, retaining the original coefficient checkpoint. The next
198,537 records reach 2,005,932 total, T=9,835,060 and 128 frames. Setup / checked
execution / snapshot writes take 17.597158 / 222.146912 / 30.957477 s. Different
live intervals and reuse policies make these progress costs, not a matched
before/after benchmark. The real copyright screen is retained with an explicit
CPU/access-only frame receipt; no independent boot pixel or boot-to-title claim
is made here. The same state continues toward the next natural LCD-off boundary.

## Independent pixels for the uninterrupted copyright frame

The later `retained_ppu_check` binds the frozen frame-128 checkpoint to its
successful CPU report, recomputing the complete CPU/phase trace hashes and
checking ROM, retirement, clock and frame accounting. Its CPU-disabled pinned
C PPU replays all 40,039 generated writes through T=9,835,060. The last enabled
normal C frame at that fixed end clock matches all 23,040 actual host pixels.
Selection never searches for a matching image. The final raw SHA-256 is
`c0ac0a7d52158a432c9b081a2f64bd69eac7eb05f40c7ddf93dc7367608a4040`.

Host/C capture clocks remain 9,830,496 / 9,830,495; C reports 129 normal
callbacks while the legacy host reports 128 completed frames. The report
explicitly rejects a timing-equivalence claim. Twelve original-fixture tests
pass in 2.32 s, including changed CPU/phase bindings and a later mismatching
frame that must not be skipped. Ruff passes. This is a final-image pixel
proof supplement, not a new full peripheral, firmware or title qualification.

The private `latest-compiled-boot.png/json` export uses the compiled snapshot's
copyright pixels and records the declared uninterrupted post-firmware lineage.
Its PNG SHA-256 is
`58ab6e12791c19c03fd8d5e03d2e7a8d8eef508341598e76f40d7ddce7b2697f`.
The original CPU-only receipt remains unchanged. The stronger merged overworld
export and prepared-title evidence remain separate; boot-to-title, the full
battle script and authentic trade continue independently.

## Queued object-enable boundary and continued cartridge boot

The per-T object profile now checks object enable when each queued same-X fetch
enters its loop, one T before the attribute latch. A completed preceding row
keeps its overlay; disabled queued rows are discarded before they start.
Checking during clock advancement also handles disabling midway through a
second fetch before a third is reached. No numeric CPU operation or snapshot
schema changes. The legacy profiles of the active cartridge jobs are unchanged.

The object-abort/data-fetch/DMA-fetch selection passes 536 cases in 252.53 s;
Ruff passes. Ninety-eight new queue cases cover two/three objects, fine scroll,
adjacent clocks and one/four-T disable intervals, with full independent images,
scanout samples and exact snapshot continuation. The former four-pixel and
154-sample expected failure now passes normally. Full FIFO/window/SX=0 coverage
and CPU LCDC write conflicts remain separate limits.

The uninterrupted boot completes its next 1,048,576-record budget at 3,054,508
checked records, T=14,245,860 and 190 completed frames. Setup / checked execution
/ snapshot writes take 14.962504 / 1,307.741332 / 195.412514 s under contention.
CPU/phase SHA-256 values are
`385d245a1733b7bf9bef36865e62b2e1c61a6a8741ae5d9febe490c13274129e` /
`e7acd88ef9995f3ae106bfc69c2681d6423f713612c47dd62c8012f528f8de10`.
The same saved CPU/host/reference state continues toward the next natural
LCD-off boundary or frame target. This interval does not establish title or a
matched performance comparison. The original battle and paired trade continue.

## Exact vector-feedback numeric replay

The standalone vector executor now journals both generated embedding/readout
buffers alongside its opaque native numeric writes. Fixed-point proofs compare
those buffers and every convolution/recurrent bit. The separate opt-in
`FeedbackTape` also matches generated input/readout bytes before each reuse,
counts retained buffers against its bounds and falls back to physical inference
on a changed input. Atomic HALT replay requires empty pending buffers. Snapshot
rebinding expires old journals/tapes; overflow preserves physical execution.
The kernel arithmetic, CPU projections and checkpoint layouts are unchanged.

Eight stock-HF/vector/journal cases pass in 162.72 s. Thirty tape/atomic cases
pass in 117.01 s; the corrected initial joypad-level HALT fixture passes in
5.79 s. Eleven full-memory control cases pass in 145.24 s, comparing original
token, physical vector and replayed vector traces, host states and an independent
phased CPU/bus. They include real closed HALT/branch reuse, interrupts, STOP,
RAM execution and ROM/cartridge-RAM banks. Ruff passes.

This API qualification has no new latency or FPS claim. Combined-model ports,
linked vector execution and HALT IO coalescing remain rejected by this path.
The active commercial jobs continue their existing token circuits and caches.
Next is a matched full-memory replay benchmark with checks outside timing.

## Matched full-memory replay and actual full-frame proof

The physical/replayed vector benchmark completes 20 alternating runs with full
DMG memory, 1 MiB recurrent ROM and MBC3. Every CPU/access check runs after
timing. Complete numeric bits, logical positions, CPU/phase/input histories and
host states agree. The unchanged boundary17/store5 controls admit no reuse and
establish no improvement. Closed branch/HALT mean process CPU costs fall
4.467547→1.434708 s / 2.733706→0.895955 s, or 67.89% / 67.23%.

The same 8,837-record striped-frame guest costs 87.887835→67.730942 s mean CPU
(22.93% lower), 94.222404→71.015135 s mean wall, with physical forwards falling
113,583→59,834. Both frame CPU pairs improve, 84.967179→65.077532 s and
90.808490→70.384351 s. All 23,040 pixels match independent C and formula at
T=70,724; image SHA-256 remains
`314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`.
The guest replaces the original draw program's final recursive CALL with
NOP/JR; both variants use that identical ROM. Host PPU timing remains legacy.

Native compile/load / circuit compile / emission take 0.779054 / 8.386210 /
21.001715 s wall. Per-run construction/ROM/seed setup spans
1.535990–2.568231 s wall and is excluded. Tape attachment is outside timing and
not separately measured. Workload timing includes drawing and qualification;
the three existing commercial jobs remain active. Cumulative high-water RSS is
4,535,730,176 bytes. These are two contended pairs, with no new isolated,
merged-bank or game-FPS claim. Ruff passes. The private matched report SHA-256 is
`11bc0493e78bca7f0ba280090aae3678607b1af495eb9809cceb27038dcf1013`.
Raw pairs, source/workload hashes and counters are retained privately; see
`docs/PERFORMANCE.md` for details. Continuous cartridge gates remain active.

## Owned combined-model vector replay adapter

The separate `MergedFeedbackTape` checks the owning combined model, CPU port and
explicit vector executor before attachment and execution. Complete instruction
boundaries use the qualified numeric-cycle proof. Each logical forward still
enters its owning model's reserved CPU stream; this adapter rejects atomic
record skipping. Pending phases/generated buffers complete physically and
decline cycle capture. Detach restores both wrapped methods. No active
commercial job or default route changes.

The combined-bank/vector-tape selection passes 19 cases with three protocol
skips in 60.22 s; the final merged-only selection passes five with three skips
in 28.81 s, including zero-elapsed pending HALT feedback. Tests compare every
CPU bit, exact learned-cache tensors, counted owner entrances, interleaved
language logits and safe rewind/fresh-loader continuation. Ownership, duplicate
attachment and atomic/linked misuse reject. Ruff passes. These fixtures have
tiny untrained language weights; actual pinned pretrained replay qualification
remains a separate next gate. Existing real pretrained proof artifacts and
their original execution boundaries remain intact.

The original token-tape bounds/incomplete-journal subset also passes eight cases
in 22.29 s after the explicit executor-selection hook is added.

## Closed-loop merged proof and continuous boot boundary

The opt-in original-homebrew idle loop now uses NOP/JR while the default retains
its recursive CALL. The closed-loop merged proof separates logical owner calls,
physical forwards and qualified replay, times attachment separately, and tests
safe continuation through another replay-equipped combined loader. Six proof/
homebrew helper cases pass in 13.48 s, with two explicit-local-model skips.
The offline exporter passes 38 cases in 3.90 s, including three actual Node
navigation modes, source binding, reproduction flags and rejection of false
replay/count declarations. Ruff passes. Actual pinned pretrained replay
qualification subsequently passes as recorded below.

The uninterrupted cartridge run reaches a natural guest LCD-disable boundary:
3,963,466 checked records, T=18,117,440, 245 completed frames. Its new 908,958
records cost 1,685.771266 s checked execution plus 258.725744 s snapshot writes
under contention; setup is 22.059004 s. CPU/phase SHA-256 values are
`5d5dd6b3a1b9fb72d3ae38268de5b6fc767eaf2639f3705a2359cc9ad156ce35` /
`60d463a1cf47f0fd3265b2bcb8a86445fbb54e79edbda4c963c25f0ee74cfbb1`.
The exact inactive snapshot and report are retained privately. A continuation
selects the qualified DMG LCD timing/startup and STAT profiles while genuinely
off, with CPU/reference/history preserved. This declared host-profile transition
is not a firmware or boot-to-title claim. Battle and linked trade remain active.

## Actual pretrained merged replay qualification

Source `808e88f` completes both guided RIGHT/1 actions on the explicit closed
homebrew guest. All 17,632 retirements and bus phases pass independent replay.
All 23,040 pixels match pinned C and the coordinate formula; all 28 captured
language logit vectors match official stock Qwen bit for bit. Safe disk rewind
and a fresh combined loader preserve language logits, every CPU bit and host
state. CPU trace SHA-256 is
`0c5c0ac2cbd161756420204062a752705d6eb2ae80f1236473cd41fb1e7b508f`;
frame SHA-256 remains
`ac6074d11ff11b47f8e6692f6a4fea483dc20d099ed979e5dc65eb29567127c9`.

Frame 1 / 2 retire 8,843 / 8,778 instructions, with 113,669 / 112,743 logical
owner calls, 63,493 / 62,319 physical forwards and 50,176 / 50,424 literal write
reuses. Frame wall / process CPU costs are 83.688118 / 78.992472 s and
74.450189 / 71.684139 s. Setup is 13.802694 wall / 12.148833 CPU s; replay
attachment is separately measured at 0.000023416 s wall. This functional run
shares the Mac with the three commercial continuations and scoped helper tests.
There is no workload-matched merged speedup, isolated latency or game-FPS claim.

The exact 1,951,580,772-byte combined bundle, continuation, image and report stay
private. Report SHA-256:
`669105157a41c8462da5e84d7af1cfd42532e37a7e32e1898f373843c8d6643d`.
The source-bound offline export passes an actual Node four-step navigation and
separate-forward-count check plus a private-data allowlist scan. Its 9,673-byte
HTML has SHA-256
`0a997b6794290af548cb931bcd3afea7be6bdbd9aca03b999094d9203fa82934`.
It performs no inference. Existing commercial image exports remain intact.

## Independent vector peer clocks, cable and replay

The phased link now admits explicit native vector peers and chooses the matching
literal tape per executor. The emitted CPU still generates every bus phase;
the host scheduler only aligns peer clocks and transports cable bits. Pending
commit tails, independent references and process-local requalification retain
their existing contracts. Vector HALT IO coalescing remains rejected.

Twenty-six cases pass in 74.23 s across end-/start-of-M sampling: asymmetric
cable transfer, timer wake, IRQ stack/access phases, controller input, traps,
safe disk/partial records, literal replay and atomic HALT compare against the
established independent oracles. One additional full-DMG/1 MiB MBC3 paired
ROM/RAM-bank case passes in 76.70 s against token, physical vector, replayed
vector and independent buses, including real replay and complete numeric-bit
equality. Six default-token replay/coalescing regressions pass in 47.98 s.
Ruff and diff checks pass. No commercial trade or linked performance result is
claimed; the original commercial token jobs continue without migration.

## Explicit protocol selection in private runners

`native_runtime` selects the native token or vector machine/tape from emitted
checkpoint metadata. The private boot, prepared-start and linked runners use
this shared selection and report `cpu_feedback`; launch provenance binds the
selector and vector sources. Backend overrides and nonphased construction
reject. Vector legacy idle/loop reuse and HALT IO coalescing remain rejected.
Existing token checkpoints and active jobs retain their original protocol.

Ten cases pass in 156.45 s: real process-boundary boot and paired resume for
both protocols, actual literal requalification, safe CPU/reference continuation,
declared prepared-state disk replay and early misuse guards. All cartridge
bytes in these cases are original homebrew. No commercial state is migrated,
and these tests add no speed or completed trade claim.

Six paired-vector timer/serial/atomic cases also pass in 32.44 s after the
shared tape selector is wired into the scheduler. Ruff and diff checks pass.

## Actual pretrained phase packets: matched isolated pair

Source `2e81be2` runs both field and packet checkpoints in the same merged
pretrained Qwen runtime, with owned literal numeric replay enabled in both.
Each run completes two learned RIGHT/1 actions on the identical original closed
homebrew. Each independently checks 17,632 CPU retirements/access schedules,
23,040 final pixels against pinned C/formula, and 28 stock Qwen logit vectors
bit for bit. Safe disk rewind and fresh combined-loader continuation pass.

Mean frame process CPU is 96.424282 s field versus 88.897506 s packet,
a measured 7.81% reduction. Mean wall is 96.413923 versus 88.886435 s.
This is one sequential matched pair on a dedicated eight-CPU, four-Torch-thread,
CPU-only box, without concurrent task compute. It establishes no variance,
commercial game FPS, autonomous strategy or trade result. Setup and language
generation are separate; [PERFORMANCE.md](docs/PERFORMANCE.md) records them.

The strict report/image comparison command passes on actual retained artifacts;
ten admission/mismatch tests pass in 2.04 s. The source-bound offline HTML passes
actual four-step Node navigation, final forward-count and private-data checks.
GUI visual QA remains unqualified. The exact combined packet file is retained
locally: 1,951,599,576 bytes, SHA-256
`4d56ce95a0fe5a80d6aac9215f9ba570febc7667a28a2919f600cf187f44ceb2`.
It was reconstructed locally from the already retained identical learned bank
and regenerated exact CPU weights; its bytes match the actual remote proof.
The proof reports and actual PNGs were collected before the lease was released.
Bulk transfer failed, so the remote continuation snapshots were not retained;
the successful remote continuation check is evidence, not a retained local state.

The one-hour task lease is released. Its broker-estimated cost is USD 2.96 for
3,555 seconds, not a final invoice. No commercial assets were sent there. The
original local battle and paired controllers continue their saved action plans;
uninterrupted cartridge boot also continues. No old commercial state is migrated
to the packet protocol. Meaningful post-evolution pixels and the remaining
continuous battle/boot/trade gates still require their own checked execution.

## Qualified selective learned quantization

MLP-only W8A8 now passes the actual two-frame pretrained homebrew proof:
72 learned feed-forward projections, valid RIGHT/1 responses with the same
prefixes/actions as bf16, 17,632 independently checked CPU/access records,
23,040 independent C/formula pixels, and exact disk/fresh-loader continuation.
All 28 greedy choices match stock Qwen; logits are lossy, maximum error 1.765625.
The combined file is 1,688,155,480 bytes, 13.50% below the bf16 packet bundle.
All 5,291 CPU coefficient tensors are byte-identical to bf16 and unquantized.
Bf16 remains default; the older all-projection rejection remains unchanged.

Sixteen integer/combined token-vector-phase/scope tests pass in 38.30 s; two
early invalid-policy guards pass in 7.61 s. Actual proof source hashes and
bf16 workload/trace equality pass. The actual bundle, continuation, image and
report are retained privately. Report SHA-256:
`67e4ceff7ad4611334ebe38e3fc370f0588dee41665dc3c2551a33405ddda7cb`.
This local contended functional run provides no matched speed or RSS claim;
[MERGED_MODEL.md](docs/MERGED_MODEL.md) and
[PERFORMANCE.md](docs/PERFORMANCE.md) record exact setup/generation/frame costs.
The strict bf16 offline exporter does not relabel this lossy result.

## Vector HALT IO admission and actual DMA frames

The explicit standalone/linked vector runtimes now qualify the existing host-only
HALT IO filter for both field and packet feedback. Admission requires a complete
phase boundary and consumed generated buffers. Merged vector banks still reject.
No CPU weight, arithmetic, timer, DMA, PPU or cable semantics change.

Thirty-two paired wake/disk cases pass in 237.94 s across all four wake sources,
both bus profiles, both protocols and literal/atomic reuse. Two stock-HF/NumPy/
native cases pass in 219.31 s: stock outputs/generated embeddings match both
backends, whose complete numeric state bits also match through deferred DIV and
joypad wake. Two native pending-feedback
continuation/guard cases pass in 51.78 s. Six actual private boot/paired subprocess
resumes pass in 185.96 s, including original token compatibility. Three merged
owner/wrapper guard cases pass in 25.21 s. Ruff and diff checks pass.
Two NumPy pending-feedback and one original token DMA-frame compatibility cases
also pass in 49.66 s.

Two new reduced-memory packet/DMA full frames pass in 23.57 s: 18,214/18,213
independently checked retirements, all 23,040 C/formula pixels, and a full
70,224-T LCD interval under both bus profiles. The guest performs DMA and OAM
readback before HALT. Both raw frame hashes are
`66cf926a9839876b9d5f6d78856dc03da48cc5f6350651130480941328dc669c`.
Setup is 6.815228/6.005167 s; functional execution including independent checking
is 2.463031/2.611616 s. Physical forwards are 6,774 each, with 105,300/105,294
literal reuses and 17,550/17,549 atomic records. These small-circuit functional
costs are not full-memory benchmarks or game FPS. No old commercial state is
migrated. [Delivery contract and evidence](docs/PHASED_LINK.md).

## Lossy-aware offline evidence export

The exporter now admits the separately qualified MLP-only W8A8 report with an
explicit manifest/scope and lossy stock-comparison guard. Static and rendered
labels disclose the actual 1.765625 maximum logit error and 28/28 greedy agreement.
Unmarked/inconsistent precision, all-projection/attention manifests, nonfinite
errors and incomplete checks reject. Existing bf16 reports retain exact-logit
labels. The actual matched bf16 comparison still admits with unchanged metrics.

All 65 exporter/comparison cases pass in 3.60 s, including executed Node
navigation for both precision modes. The actual retained quantized HTML also
passes all four stages, final counters, loss/precision text and private-data
checks. Its 10,243 bytes have SHA-256
`ff79574f71040fd66bb88c423a99743456cf27760906e50204909b88f3f93961`.
GUI visual QA remains unverified. The replay performs no inference and carries
only original homebrew pixels. [Reproduction and limits](docs/DEMO.md).

The uninterrupted boot naturally completes a further 4,194,304-record budget
at 8,157,770 checked retirements, T=36,039,112 and frame 496. Setup and checked
execution are 29.386291/6,993.738818 s; saves and progress accounting are outside
that execution counter. The exact saved state continues toward frame 512 with
the same token weights and saved DMG LCD/STAT profiles. Full battle and paired
trade retain their pending controllers. No title/full-turn/trade result follows.

## Enabled WY comparison and opening-frame pixel failure

Uninterrupted actual execution reaches frame 512 at 8,410,496 independently
checked retirements and T=37,115,532. Its CPU trace SHA-256 is
`04c07584cea3d836e54f7c6d2138dde6a84fc2f93f71b30c9ab8ea5feb3e00db`.
Independent CPU-disabled PPU replay rejects the saved Game Freak opening image:
64 pixels differ, all at x=0, despite equal final capture clocks of 37,110,963 T.
That historical image remains diagnostic; verified exports are preserved.

Original window-history fixtures reproduce the cause: the DMG profile latched
WY with the window disabled, causing spurious disabled-window FIFO insertion.
LCD enable and scanline comparisons now require window enable. A prior enabled
match survives disabling, retaining legitimate insertion. Legacy timing keeps
its earlier comparison contract. No CPU weights or snapshot fields change.

Sixteen WY/WX/SCX/history cases compare all 23,040 pixels and restored host state
with pinned CPU-disabled SameBoy. The wider LCD/STAT selection passes 532 cases
in 72.12 s; one stale schema-version assertion is corrected and passes its
targeted rerun. Two actual emitted packet-CPU homebrew full frames plus existing
window checks pass within a 17-case selection in 93.93 s. Two fresh-process
boot/paired packet resumes and the corrected STAT assertion pass in 50.98 s.
New boot/paired reports include the host-peripheral source hash. Ruff and diff
checks pass. Arbitrary mid-line WY rescheduling and a full FIFO remain outside
this qualification. A new compiled continuation is required before exporting
the corrected commercial image; old pixels are not repainted.

The fresh continuation now passes that gate. From the frozen frame-512 state,
33,174 further actual retirements produce frame 514 at T=37,255,988, totaling
8,443,670 independently checked records. All 23,040 Game Freak opening pixels
match the CPU-disabled pinned PPU; both final capture clocks are 37,251,411 T.
Raw frame SHA-256:
`94a0a6dba4d7cd257d842387f7d3c223a6770904f11f39bf31f0b46639e0e712`.
The new CPU prefix and all 52,185,007 generated phase/clock rows also exactly
match the original unmodified continuation at the same retained prefixes.
Thus this exercised renderer correction leaves CPU execution unchanged.

Execution source is `96d06a9812dbaa1962041d19cee16dbded64d373`; setup,
checked execution and final snapshot save are separately 45.841916, 56.852591
and 37.761596 s on the contended local host. These are correctness costs,
not a matched performance result. The private boot-progress PNG/adjacent
receipt are promoted, preserving the older copyright export and the separate
post-evolution export. PNG SHA-256:
`96685a1d17e5a701d6489f640cefde47fa960b5dfc53009cc3b2e909780075bc`.
This is uninterrupted post-firmware-entry CPU lineage with a disclosed renderer
revision, not hardware-firmware execution, title arrival or complete timing
equivalence. Original longer boot, battle and paired controllers keep running.

## Delayed window comparisons and new emitted frames

The opt-in DMG host profile now schedules WY/LCDC comparisons at the four-T
display strobe, preserves the enabled match through VBlank, and resets it at
the internal frame boundary. Snapshot schema 21 retains the pending deadline
and LCD-off phase; legacy timing remains unchanged. The pinned PPU observer is
read-only and never supplies model inputs. Older snapshots do not reconstruct
missing historic off-clock phase; later generated off/on reset is required for
that startup-phase qualification. Full FIFO behavior is still outside scope.

Seventy-nine window cases pass in 35.41 s, including 48 complete-image cases
and clock-by-clock writes around the strobe. Fifty DMA/snapshot cases pass in
32.98 s. Two enhanced pending-disk/observer admission cases pass in 4.42 s;
two fresh-process packet boot/paired resumes pass in 54.87 s.
The final-code LCD/STAT/startup/raster/window/serial selection passes another
545 cases in 157.17 s. Ruff and diff checks pass.

Four actual emitted packet-CPU homebrew runs pass in 166.61 s. Two write WY
before x=88 on line 2 of a new visible frame, using an ordinary VBlank IRQ;
their 53,834/53,833 retirements and all 23,040 C/formula pixels agree under
both bus profiles. The two never-enabled controls check 51,562/51,561 records.
No host opcode execution, CPU coefficient change or commercial artifact is
introduced. [Clock, snapshot and startup limits](docs/FRAME_PROOF.md).

## Faster retained-event loading

Snapshot loading converts validated event headers in bounded 4,096-row batches,
avoiding four NumPy-scalar conversions per event. It retains every source,
token/container flag and row/payload bound check. Checkpoint format and CPU
weights/execution are unchanged.

Two reversed-order pairs load the same immutable full-memory boot snapshot:
8,443,670 CPU records, 18,687,430 input events and 453,248 host events. Every
container type/value, packed history and numeric array bit agrees with the
pinned prior loader. Mean complete-load wall time is 38.954357→27.273666 s
(29.99% lower); process CPU is 37.408848→26.699393 s (28.63% lower).
Imports, equality checks and GC are outside timing. These are contended local
setup costs, with no inference/frame-speed or variance claim.

Twelve checkpoint/history cases pass in 11.13 s. Two expanded batch-boundary
and malformed-late-row cases pass in 2.23 s, including signed 64-bit extremes,
container flags and rejection beyond the first batch. Fresh-process token boot
and packet linked resumes pass in 81.04 s. Ruff and diff checks pass.
[Raw pairs and limits](docs/PERFORMANCE.md).

## Continuous prepared battle resolution

The original 58-action controller completes 464 frames without changing its
prepared source or splicing intervals: 5,933,954 independently checked CPU
records, 210,373,333 generated CPU/phase tokens and 32,518,276 T-cycles.
The final 322,434-record budget takes 43.569505 s setup and 6,536.773492 s
checked execution on the contended local host. This is validation wall time,
not an unchecked merged-model gameplay benchmark.

Exact historical C source replay reproduces the private preparation and all
58 ordinary button actions. Every final pixel agrees (23,040/23,040), as do
ten selected WRAM bytes across emitted memory, independent scalar CPU and C.
Enemy HP changes 20→17, Scratch PP 35→34, player HP stays 19, and both selected
moves agree. The final frame shows the returned FIGHT menu. CPU trace SHA-256
is `9cfca4f241d040493474a27e5e67cdc92b837390b65983c7c16a1eb1286a21a2`;
frame SHA-256 is
`6cd8d91a91634c2a6486762081ae53d6762b768fdf0968f71b262fb5c5029ab0`.

Preparation ends before damage calculation, after move selection. Thus this
proves one continuous prepared attack-resolution interval through Scratch,
Tail Whip and return, not compiled menu selection, uninterrupted game boot,
learned gameplay or exact C/compiled input T-cycle equality. Source, completed
state, C comparison and nonuniform PNG/provenance remain private.

The next ordinary-input C plan starts at that exact returned menu: another
56 actions / 448 frames select a move, resolve both moves and return. Reference
planning alone expects enemy HP 17→14, PP 34→33 and defense stage 6→5; those
are not yet compiled results. A checked-script extension preserves the original
source, completed input deadlines and full CPU/phase history when appending
actions at a finished boundary; pending/stale plans and size overflow reject.
Five final-code script/frame cases pass in 60.18 s, including both bus profiles,
fresh-process append/resume, unchanged numeric/phase/input state and combined
independent C replay plus provenance-bound PNG export. Five targeted CLI/size/
binding guards pass in 1.78 s. The prior ten-case frame/action/private-boot
regression selection passes in 94.02 s. Runtime reports now bind controller
and action-runner source hashes. Ruff and diff checks pass.

## Faster proof export and active menu-input continuation

Frame export reuses bounded exact CPU/phase hash functions instead of scalar
iteration. Two reversed-order complete export pairs on the immutable battle
endpoint produce identical PNG bytes and provenance (apart from timestamp).
Mean wall time falls 50.295299→26.153763 s (48.00%); process CPU falls
48.923793→25.112712 s (48.67%). Both snapshot reads and all checks are included;
imports, equality comparison and GC are excluded. This is a contended local
export measurement, with no inference/frame-throughput claim. Seventeen trace/
history cases pass in 2.83 s; four independent frame/export/tamper cases pass
in 81.33 s. [Raw pairs](docs/PERFORMANCE.md#provenance-bound-frame-export).

The compiled next-menu plan appends to the completed controller at the same
5,933,954-record source. Its first 4,096 records all pass scalar/access checks;
5,938,050 cumulative records, T=32,551,668. Native instrumentation measures
165,797 physical forwards: 147.556912 s inside a 150.063553 s checked execution,
with 36.255825 s setup and 33.039468 s final save. Native overlapping stages
include 45.340526 s sparse projections, 33.110720 s convolution, 21.027290 s
normalization and 9.253047 s gated-delta arithmetic. Profiling adds overhead;
these contended diagnostic values are not steady-state game throughput.
The unchanged pending press/deadline resumes without profiling for a larger
budget. The completed peripheral-20 source is admitted under schema 21 at this
explicit continuation boundary; CPU coefficients/recurrent state are retained.
Final menu-choice-to-turn pixels/markers remain pending, as do compiled title
and authentic trade. Original boot and paired-cable jobs keep advancing.

## Rejected native cache experiment

An additional guarded current-sample activation cache passes exact correctness
but increases mean full-memory frame process CPU 207.339768→224.331435 s (8.20%)
and wall 211.938893→227.523047 s (7.35%). All five workload means regress in two
contended reversed-order pairs. Twenty actual-weight runs check 39,532 CPU/
access records, equal canonical input/host/numeric/position results and all
23,040 pixels in four original full frames. Source/driver/report remain private;
the experiment is withdrawn and the published native kernel stays unchanged.
No extra lease is needed to reject this screen. Native, journal, exceptional-
window, fresh-process three-protocol, stock-HF/vector/arithmetic and both packet
ISA sweeps pass. [Raw means and exact qualification counts](docs/PERFORMANCE.md#rejected-guarded-current-sample-cache).

## Opt-in one-tap coefficient spike

Every admitted emitted CPU convolution has a zero three-tap prefix and a
zero/unit newest tap. A guarded opt-in transformation reduces the convolution
width from four to one while retaining all other coefficients and metadata.
Actual stock HF free-running execution produces the same 252 logit vectors
bit for bit and the independent 21-instruction / 152-T trace. Sparse NumPy
recurrent matrices and newest history samples agree after every input token;
native original, transformed and safe-reloaded execution agrees too.
Five spike/filter cases pass in 84.67 s; six cross-model snapshot/nonunit-tap
guards pass in 3.28 s. Ruff and diff checks pass.

The private full-memory transformation retains 176 layers and reduces the
coefficient file from 446,763,276 to 429,461,772 bytes. This is storage evidence,
not full-memory execution qualification or a speed result. Width-one scheduling,
full ISA/access, vector/replay, full-frame and actual pretrained merged tests
remain next. Cross-width snapshots reject; there is no state converter, default
change or migration of active commercial jobs. [Contract](docs/CURRENT_SAMPLE.md).

## One-tap native scheduling qualification

The generic tensor kernel now handles width-one convolution histories directly:
it preserves canonical writes/journals and settles each row immediately. The
four-tap arithmetic loop is retained. This dispatch depends on tensor shape,
with no guest-opcode branch, interpreter or host instruction result.

Actual one-tap field/phase packets pass 24 cases in 444.80 s: both bus profiles,
all 1,002 valid base/CB first retirements plus 22 undefined-opcode traps,
independent access clocks, nine interrupt/HALT/STOP/control cases per profile,
pending-phase safe disk/fresh weights and real stock HF generated-vector
execution with numeric journals. Five signed-zero/generic-tap/replay cases pass
in 7.10 s. Twenty-three original native/journal/weight-spike regressions pass in
95.71 s; six proof/helper cases pass in 13.28 s. Ruff and diff checks pass.

A reproducible full-memory comparison runs the same five original homebrew
programs with four/one-tap coefficients in reversed-order pairs. It separates
coefficient/library and ROM/seed setup from execution and independently checks
all CPU/access records and full-frame pixels outside timing. Numeric comparison
covers the newest history sample, every recurrent matrix and generated buffer;
the removed history prefix is explicitly outside that representation. Actual
merged reports now record the CPU convolution width. Isolated full-memory and
actual pretrained merged qualification are running on one bounded task-owned
CPU lease; no speed result, production default or commercial-state migration
is claimed yet.

## Explicit finite CPU-state projection

An opt-in CPU-only projection derives its own one-tap target coefficients,
validates the exact source model, counters, structures and finite contiguous
fp32 arrays, then retains every recurrent/generated-buffer bit and newest
history sample. It runs no tensor forward or reference CPU. Its receipt binds
both coefficient identities, both numeric hashes, the shared projected hash
and unchanged token/position. Ordinary cross-width restore still rejects.

Existing compiled trace continuation, nonzero/signed-zero discarded history,
safe disk/fresh-weight continuation and both pending vector protocols pass:
26 cases and one token-only skip in 25.79 s. Six additional no-forward and
infinite-recurrent guards pass in 12.15 s. Every resumed program record agrees
with the independent CPU; canonical accesses, inputs, host and projected numeric
bits match the four-tap execution. Ruff and diff checks pass. This API does not
migrate machines, action controllers, learned caches or historical attribution;
no active commercial job uses it. Full-memory and actual learned-model gates
remain prerequisites for operational adoption.

## Isolated one-tap full-memory result

Twenty actual-weight runs pass 39,532 independent CPU/access checks and four
complete original homebrew frames, all 23,040 pixels each against pinned C
and a coordinate formula. Same five programs, two reversed-order pairs, no
instruction replay, setup separate. Mean full-frame process CPU falls
243.303495967→202.195000448 s (16.895974%); wall
243.324446385→202.212779589 s (16.895823%). Physical forwards remain 352,182
per frame. All canonical traces, inputs, host, positions and shared newest-
history/recurrent/generated-buffer bits agree. The admitted numeric model
identities also match the privately retained original/transformed local banks.

This is a dedicated task-owned 8-vCPU/16-GiB AVX512 CPU lease, not game FPS or
a merged-model result. Actual pretrained four/one-tap proofs now run sequentially
on the same lease. [All means, frame runs and setup](docs/PERFORMANCE.md#isolated-one-tap-full-memory-comparison).

A separate local diagnostic projects the frozen compiled Red frame514 CPU
state at 8,443,670 records, then checks 256 actual new records per variant
against independent scalar CPU/access timing. Canonical traces/inputs/host/
positions and projected numeric bits agree through T=37,258,572. The immutable
source and all live jobs remain unchanged. Source host schema20 is admitted
under current schema21 in both diagnostic continuations; no historical pixel
correction or new frame claim is made. The private raw receipt is retained;
adjacent metadata explicitly distinguishes original and admitted host schemas.

The prior paired budget completes at T=11,140,728 with 1,880,798/1,855,459
checked peer records, 24 cable edges and 8/58 ordinary actions completed.
The same controller resumes for another bounded budget with its existing
four-tap weights; checkpoint cadence becomes 262,144 records. This remains
a cable/controller prefix, not a compiled trade. Boot and menu-turn runs
continue on their original coefficients.

## Actual merged one-tap qualification

The same isolated CPU lease completes the actual merged pretrained-Qwen
four/one-tap pair and a one-tap selective MLP-int8 proof. Each checks 17,632
retirements/access schedules, both original homebrew frames, all 23,040 final
pixels against pinned C/formula, and safe-disk/fresh combined continuation.
Both bf16 variants match all 28 stock logit vectors bit for bit. Actions,
observations, token segments, guest traces and pixels agree across variants.
The one-tap CPU remains exact inside the combined model; the host PPU and
custom generated-vector scheduler remain disclosed.

Mean merged frame process CPU is 89.674320145→69.207610371 s, 22.823379%
lower; wall is 89.663744773→69.194337261 s. Both execute 155,928 logical
CPU forwards across two frames. Physical forwards fall 87,084→75,438 because
the smaller canonical history also closes more exact numeric cycles. This
result includes that replay change and is separate from the no-replay 16.90%
full-memory result. One sequential pair establishes no variance or game FPS.

The 72-projection MLP-int8 option retains the exact one-tap CPU and passes
28/28 greedy comparisons against unquantized stock; maximum logit error is
1.625, so language inference remains explicitly lossy. Its bundle is
1,670,853,976 bytes versus 1,934,298,064 for one-tap bf16. Both combined files
are reconstructed locally byte-identical to the actual measured files;
reports, PNGs and source-bound offline demos stay private. Remote continuation
snapshots are not retained. [Full measurements](docs/PERFORMANCE.md#actual-merged-one-tap-comparison)
and [model boundary](docs/MERGED_MODEL.md#qualified-one-tap-merged-banks).

## Checked boot coefficient lineage

An explicit private checked-state conversion derives one-tap coefficients and
projects the finite numeric CPU state while preserving the scalar reference,
bus, host, histories and counters. It executes neither CPU and changes no host
schema. A durable ledger binds the original prefix model, checked-record count,
trace hash, token position and clock to the target model and numeric receipt.
Restore validates that ledger before destination mutation; future checked saves
and reports retain the original prefix attribution.

Existing controller/repeated-transition sources reject. A new target-bound
script can continue after conversion through read-only action-binding checks;
historical model bindings are never rewritten. Token/packet conversion, safe
disk/fresh continuation, malformed lineage rejection before mutation, no-CPU
execution guards and new-script continuation pass across scoped runs: 31 passed
and one CLI-duplication skip. Ten existing boot/action regressions pass in
46.64 s; Ruff formatting/lint and diff checks pass. Active boot, battle and
paired controllers retain their existing weights and loaded code.
[Conversion and scope](docs/CURRENT_SAMPLE.md#checked-boot-state-conversion).

A frozen private frame514 state converts through safe disk at its unchanged
8,443,670-record prefix, position 315,907,475 and T=37,255,988. Both four/one-tap
continuations independently check 128 new CPU/access records through
T=37,257,204; canonical traces, inputs, host, positions and retained numeric
bits agree exactly. Source schema20 remains unchanged in the converted file;
normal restoration admits schema21 in both continuations. The immutable source
hash is rechecked. Private report SHA-256 is recorded in the progress receipt;
the converted state stays private. This is no new pixel, frame or speed claim,
and does not migrate any live run.

## Opt-in parallel paired CPU commits

The paired driver can dispatch two isolated native tensor commits concurrently
at a shared clock. Bus phases, peripheral ticks, cable edges and completion
delivery remain on the owning thread. Per-CPU arithmetic, coefficients and
the safe snapshot format are unchanged; serial dispatch remains the default.
Native profiling overlap rejects before mutation. Errors/interruption settle
both workers before failed state is exposed; healthy restore permits recovery.

The same frozen full-memory program checks 16,384 new records per variant.
Canonical traces/inputs/host/positions and all numeric bits agree, with identical
152,411 physical forwards and 468,494 replayed forwards. Local wall time falls
118.260107→84.642359 s (28.426955%); process CPU rises
116.357608→127.865082 s (9.889748%). Setup and independent checking are separate.
This one contended sequential pair establishes no isolated variance, game FPS
or trade. All live controllers keep their original loaded runtime.

Forty-four distinct parallel cases pass across scoped runs, plus six fresh-
process serial/parallel resume cases and five existing serial/native cases.
Coverage includes both bus profiles, token/packet and four/one-tap CPUs,
asymmetric phases, real cable bytes, timer wake, IRQ stack, partial safe disk
state and worker failure/interrupt cleanup. Ruff and diff checks pass.
[Measurements and boundaries](docs/PERFORMANCE.md#paired-native-profiling-and-commit-dispatch).

## Qualified one-tap opening-animation continuation

The original boot budget completes 12,604,800 checked records at T=55,525,400,
frame774. That image fails the independent pixel check at 970 pixels and stays
unexported. An explicit one-tap conversion retains this immutable CPU/reference
prefix and coefficient lineage without executing either CPU. Source host
schema20 is unchanged during conversion; ordinary restoration admits schema21.

Actual continuation checks 30,486 new CPU/access records through T=55,654,668
and frame776. All 23,040 compiled Gengar/Nidorino opening pixels match pinned
CPU-disabled C PPU replay; both last capture clocks are 55,650,099 T. This
qualifies the new image and leaves the old failed image unqualified. The private
boot-progress PNG/receipt is updated with source commit, reference preparation,
coefficient lineage and proof status; the post-evolution export is unchanged.

Boot continues from this checked state using one-tap weights and a 262,144-
record save cadence. The prior budget spends 2,845.830523 s saving and
10,429.995465 s executing. Battle/cable controllers keep their original weights
and running processes. No hardware firmware execution, verified boot-to-title
or commercial game FPS is established.
[Exact opening evidence](docs/BOOT_PROOF.md#one-tap-opening-animation-continuation).

## Isolated paired full-memory frame benchmark

A clean two-vCPU CPU lease qualifies the opt-in parallel dispatcher using the
same full-DMG, 1 MiB MBC3 one-tap field-token bank and two original homebrew
programs. Two repeat pairs reverse dispatch order. Every completed retirement
and bus access is checked independently after timing; both complete 23,040-
pixel frames match pinned C/formula. Canonical traces, inputs, host/scheduler/
cable state, positions, next tokens and all numeric bits agree across eight
runs. No numeric replay or host opcode interpreter substitutes for inference.

Mean paired-frame wall time falls 425.775067→275.517067 s, 35.290465% lower.
Process CPU rises 425.714727→428.698748 s, 0.700944%. Each peer executes the
same 8,837 records and 352,182 physical forwards. Construction is
4.357181–4.476570 s and independent checking 0.185774–0.312434 s per run,
separate from execution. Coefficient preparation, loading, native compilation,
pixel checking, full-state comparison and worker shutdown are also outside
execution timing. The 1,024-record branch pair improves wall time 32.975722%;
its process CPU rises 2.359988%. These are paired-homebrew measurements, with
no learned layers timed, commercial FPS or trade claim.

The new rerunnable `parallel_benchmark` helper passes nine scoped cases locally
and on the isolated lease. Four additional mixed-sampling/protocol cases pass
in 33.09 s. Two actual stock-HF comparisons pass in 133.59 s: asymmetric
one-tap phase-vector peers exercise real simultaneous commits in both clock
profiles, with independent CPU/access checks. This brings parallel functional
coverage to 50 distinct cases across scoped runs, alongside the prior six CLI
resume and five serial/native regressions. Ruff and diff checks pass.

The real original 58-action cable controller separately restores and checks
16,384 new records. Its CPU traces and full numeric hashes match the serial
diagnostic through T=11,182,524; original deadlines, plan and coefficients are
retained. This bounded output does not replace the existing live cable job.
No trade is established. All three commercial continuations remain active;
latest observed boot frame833 and battle frame567 are progress, not new
independently checked image/title/complete-turn gates.

Both isolated receipts are collected privately and their source hashes match
locally. The exact task-owned m7a.large lease is released, cleanup complete,
with no provisioning resource remaining. Its 2,383-s usage delta estimates
USD1.985833 at the configured broker USD3/hour; this is not an invoice. No
commercial assets enter the lease or Git.
[Reproduction, samples and hashes](docs/PERFORMANCE.md#isolated-paired-full-memory-dispatch-comparison).

## Verified merged MLP-int8 cartridge opening

The cartridge runner now has explicit complete-MLP-int8 admission, strict
unquantized stock greedy comparisons, separate lossy-logit metrics and an
optional pinned independent final-pixel check outside execution timing. Bf16
remains the default; exact CPU blocks are unchanged. Merged safe snapshots
retain and validate existing checked coefficient lineage before restoration.
Twelve new token/packet lineage cases (including pending actions), twelve
existing merged regressions,
28 cartridge/retained-PPU contracts and 28 merged-PPU consumer cases pass
across scoped runs.

A local 1,670,820,292-byte token/one-tap combined bundle reloads with unchanged
qualified MLP-int8 learned tensors and exact CPU model identity. Actual merged
execution checks 32,664 new CPU/access records from the immutable, already
checked opening frame776. Both RIGHT/1 actions complete; safe disk rewind and
fresh combined restoration preserve exact CPU state, language continuation and
coefficient lineage. All 28 greedy choices match pinned unquantized stock;
zero logit vectors are byte-identical, with maximum absolute error 1.71875.

Every final compiled pixel matches pinned CPU-disabled C PPU replay. Both last
capture clocks are 55,790,547 T; callback ordinals differ, so this establishes
final-pixel equality without full startup/timing equivalence. The meaningful
Gengar/Nidorino opening export is updated to merged frame778 with hashes and
source preparation; the post-evolution export is preserved. The saved combined
state retains 12,667,942 checked records at T=55,795,124, including the separately
attributed 12,604,800-record four-tap prefix. This guided fork establishes no
uninterrupted title, hardware firmware execution, autonomous battle or trade.

Cached setup is 75.158990 s. The two CPU phases take 287.617911/282.197358 s
wall and 280.969950/277.766558 s process CPU; language decisions take
106.858992/94.789808 s wall. These contended local functional measurements
establish no matched speedup or commercial FPS. Report/source hashes bind the
actual implementation to published `8065fa3`; execution HEAD remains `2c6192e`.
Commercial data and proof outputs remain private. Continuous boot/battle/cable
jobs retain their processes; battle has checked 8,035,202 records through
frame611, with 76/114 actions complete and its next budget active.
[Combined cartridge proof and exact artifact hashes](docs/MERGED_MODEL.md#verified-mlp-int8-cartridge-opening).

## Paired one-tap continuation preparation

A separate explicit paired projection retains both recurrent states, shared
cable/scheduler/host, references, input history and partial instructions. Only
the proved zero-tap history is removed. Existing button controllers explicitly
rebind two model identities, retaining their original complete controller and
both coefficient prefixes in a validated ledger. Actions, input application
clocks and pending deadlines are unchanged. Both destination peers reject bad
lineage before mutation; old generated-but-not-completed records remain
attributed to their source coefficients.

Twenty new token/packet cases pass in 86.22 s; two active-cable cases and two
start-of-M pending-record cases also pass across scoped runs. Seven trace-hash
and five existing paired-action regressions pass in 14.90 s; four existing
checked-linked restore cases pass in 18.11 s.
The separate full-memory commercial projection completes in 161.195981 s
without CPU execution, preserving 2,022,212/1,976,189 checked peer records,
shared T=12,256,080 and the pending controller deadline. Both target identities
match the qualified one-tap bank. Actual differential continuation now checks
8,201 new records per variant, including exact fresh-disk continuation. Both
CPU/access streams, inputs/phases, host/cable/scheduler, references, shared
numeric bits and every controller field except its declared model identities
agree. The saved state reaches T=12,280,024 with 2,028,198/1,978,396 checked
peer records. The cable stays at 24 edges; this interval has no simultaneous
parallel commit. No new trade, pixel or isolated performance claim is made.
The qualified parallel runtime also
continues from a frozen safe commercial source with the unchanged 58-action
controller; original serial/boot/battle jobs retain their processes and files.

Reference-only ordinary-input screening finds a shorter trade recipe with
6,226 frame intervals instead of 7,826. Both final Alakazam parties and every
final pixel match the original pinned C run. Only the final conservative wait
changes, from 3,000 to 1,400 intervals. Earlier-wait cuts and a 1,200-interval
final wait fail the final party/menu/pixel gate. The tested future recipe stays
private and changes neither live controller. Compiled trade remains unverified.
[Projection contract and scoped checks](docs/CURRENT_SAMPLE.md#explicit-paired-continuation-projection).

## Opt-in TIMA delivery during emitted HALT

`HaltTIMA` extends the existing HALT IO contract with ordinary FF05 timer
increments. Reloads, interrupt flags, DMA and serial remain immediate. Every
CPU record and peripheral T-cycle still executes; pending values synchronize
before a possible wake. This changes host input delivery, without computing
guest opcodes or skipping compiled CPU transitions. Old snapshots/defaults
retain version1; explicit admission and restored pending TIMA use version2.
Single/paired runners expose `--coalesce-halt-tima` at complete CPU boundaries.

Eight new timer/button, pending-disk-restore and rejection cases pass in
28.39 s; six existing timer/admission cases pass in 59.96 s. Actual stock-HF
greedy forwards agree with the literal replay path (one case, 443.97 s).
Three benchmark admission cases pass in 2.59 s; Ruff passes. A full-memory
1 MiB MBC3 timer-wake program checks all 1,038 records/accesses through T=4,228
and ends with identical host, phase and shared numeric state. The matched
steady physical forwards fall from 20,351 to 679; both constructors use 93
seeding forwards, excluded from those counts. Local wall timing is contended
and establishes no isolated speedup or game FPS.

The opt-in full-memory original homebrew completes a frame with 17,597 checked
records through T=70,736. Every one of its 23,040 pixels matches independent
C/formula output, raw SHA-256
`314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`.
The reproducible matched benchmark now separates construction, steady execution
and outside-timing independent checks; an isolated source-only CPU lease is
preparing the reversed-order before/after measurement. No commercial assets
are transferred. Existing boot/battle/cable jobs keep their loaded contracts.
[Delivery and measurement contract](docs/PERFORMANCE.md#halt-tima-delivery-contract).

The next completed menu-turn budget retains 9,083,778 checked records at
T=47,530,648, frame677, with 84/114 ordinary-input actions complete. It checks
1,048,576 new records in 3,017.961631 s wall, with 173.433565 s of separate
saving. Its original four-tap coefficients and action plan are unchanged.
After its clean exit, a further bounded continuation explicitly enables TIMA
delivery coalescing; every new CPU result/access remains independently checked.
The single/paired and merged-cartridge source manifests now include the TIMA
implementation, including when its version2 contract arrives through restore.
The menu-choice-to-complete-turn gate remains pending.

Both retained one-tap homebrew demo exports now pass isolated headless Chrome
desktop/mobile layout review and four-stage navigation, with their original
HTML hashes unchanged. This is offline evidence replay, not new inference.
[Browser qualification](docs/MERGED_MODEL.md#retained-homebrew-demo-browser-qualification).

The isolated full-memory TIMA comparison now passes all eight ABBA runs:
74,540 CPU/access checks and four complete 23,040-pixel C/formula frame checks.
Mean steady timer-wake wall falls 20.611863→0.498394 s; timer-frame falls
343.772268→2.714263 s. Mean process CPU is 20.608935→0.498315 s and
343.703351→2.713907 s respectively. These are timer-heavy original homebrew
results with declared input deferral, not commercial FPS or learned-model
latency. Setup/initial seeding and independent checking remain separate. All
canonical CPU/phase traces, host state and shared numeric bits agree; source
and coefficients remain immutable. The two-vCPU CPU-only lease runs one
benchmark process; all 24 source hashes match `9be037b`. Peak cumulative RSS is
2,911,703,040 bytes. Both small proof reports are collected and verified.
The task-owned lease is released with cleanup complete and no remaining
resource. Broker usage attributes 1,182 seconds, estimated US$0.985 at its
configured rate; this is an estimate rather than a provider invoice.
[Measurements and exact evidence](docs/PERFORMANCE.md#isolated-full-memory-tima-measurements).

## Quiescent token-to-packet CPU projection

An opt-in adapter now derives canonical phase-packet coefficients and copies
all emitted recurrent bits from a canonical one-tap field-token CPU. It runs
neither CPU during conversion, rejects pending generated feedback and leaves
host/controller adoption and historical attribution to separate admission.
Legacy omitted false bus defaults are normalized without relaxing exact
coefficient checks. RAM address/kind metadata separates duplicate ERAM labels.
All 31 CPU-projection cases pass, including actual stock-HF greedy feedback
and recurrent-bit comparison, both bus profiles and fresh disk continuation.

The full 1 MiB MBC3 original-homebrew proof projects after 500 checked records,
retains all 3,252 active recurrent matrices and matches both future CPU/access
streams through 17,597 total records at T=70,736. Canonical phases, host and
HALT delivery state agree. Every completed-frame pixel matches independent
C/formula output. An existing saved packet bank independently matches the
derived target identity and passes eight fresh-disk tail records through
T=70,776. All recurrent bits agree at projection, frame and fresh tail.
Continuation uses 632,649/102,642 field-token/packet logical forwards; local
timings are contended functional evidence, with setup separated. This is not
a commercial speedup, production-controller migration or new merged proof.
[Contract, checks and exact private evidence](docs/PACKET_STATE.md).

## Checked protocol lineage admission

The separate boot adapter admits complete checked CPU/reference/host boundaries,
retains any earlier coefficient ledger verbatim, binds both identities and
CPU/phase prefix hashes, and refuses existing controller migration. Ordinary
old-model restoration still rejects. Boot reports and combined-model
snapshot/restore/retained-PPU checks preserve and validate protocol lineage
before destination mutation. The CLI reuses an existing packet bank only after
checking its canonical metadata/config and every stored coefficient; source
files remain immutable and private outputs must be fresh.

Thirty-four new checked-boundary cases and four tiny random-Qwen runtime/cache
cases pass across both bus profiles. The latter are not pretrained evidence.
Eight strict-artifact rejection cases cover config, layer count and inserted
unused coefficients. Existing boot/merged-lineage checks pass (43 passed,
one skipped), and 47 cartridge/PPU verifier cases pass, including three new
protocol guards. The initial combined CPU/lineage selection passes 65 cases
in 262.25 s; the merged/verifier selection passes 51 in 35.58 s. Ruff passes.
This prepares explicit future adoption without changing any live controller
or claiming a new commercial/merged execution result.

The immutable full-memory commercial frame776 state now passes protocol
projection at `ece8b52`, retaining 12,635,286 checked records, position472,335,004
and T=55,654,668 without CPU execution. Its original four-tap ledger and all
77,894,247 phase-prefix entries remain attributed to their original models.
Both immutable input banks and the existing derived packet bank pass full
config/coefficient checks. Two additional pending target-controller disk
continuation cases pass in 18.36 s, bringing checked protocol coverage to36
plus four tiny-Qwen runtime cases. The original long jobs remain intact.
A bounded actual frozen-pretrained MLP-int8 packet continuation now checks this
source separately; conversion alone establishes no new commercial execution
or pixel gate. [Exact hashes and boundary](docs/PACKET_STATE.md#immutable-private-cartridge-projection).

## Actual merged MLP-int8 packet cartridge continuation

The projected compiled frame776 state now passes actual frozen-Qwen plus
one-tap phase-packet CPU execution. Both learned RIGHT/1 actions complete
frames777/778. All 32,664 new CPU/access records, including eight fresh-loader
tail records, agree with the independent reference. CPU bits/position, host,
protocol ledger and language cache/logits survive safe-disk rewind and fresh
combined loading. All 28 stock greedy comparisons agree; learned int8 logits
remain lossy (zero byte-exact vectors, maximum error1.71875).

Every final pixel matches pinned CPU-disabled SameBoy at the same last capture
clock, T=55,790,547. Host frame778 and C callback780 still differ in ordinal
count; no full timing or hardware-startup equivalence follows. The saved state
has 12,667,942 records at T=55,795,124. Actual execution and all23 source hashes
match `ece8b52`. The boot export keeps its byte-identical meaningful opening
PNG with updated packet-proof provenance; the post-evolution latest PNG stays
unchanged. No new title, battle, evolution, trade or autonomous-play claim.

The earlier token and new packet proofs have identical initial conditions,
new CPU trace hash, record counts, final pixels and stock-language comparison.
Two-frame physical CPU forwards fall 1,216,269→203,933 (83.232903%). Their
contended frame wall samples are 287.617911/282.197358 s versus
59.453104/64.167232 s; cached setup is separate at75.158990/74.732595 s.
These samples establish no isolated commercial speedup or FPS. Learned
generation, bridge, independent checks and save/load costs remain separate.
[Actual proof](docs/MERGED_MODEL.md#verified-phase-packet-mlp-int8-cartridge-continuation),
[matched measurements](docs/PERFORMANCE.md#matched-private-cartridge-protocol-work).

Four experimental paired protocol continuations also pass in 135.72 s: both
bus profiles and serial/parallel dispatch. Actual original-homebrew CPUs reach
a common quiescent boundary during an active transfer; projected peers retain
every checked CPU/access/input/phase/host/cable result and complete-peer
recurrent bit. Eight serial edges exchange A5/3C. Safe-disk continuation with
one peer inside an instruction retains the pending controller deadline and
button application clocks. This is manual test qualification, without a
production paired protocol ledger or commercial adoption. Existing cable jobs
retain their loaded banks and unchanged action plans.

## Checked paired protocol migration

The production paired adapter now retains both checked CPU/phase prefixes and
the original controller while changing only its two declared model identities.
Both peers must be quiescent at the shared checked clock. Canonical coefficient
admission and exact recurrent copying execute neither CPU; host, cable,
scheduler, references and inputs stay unchanged. Earlier paired four-to-one-tap
lineage remains nested and is checked against its original identities. Both
ledgers and destination bank identities reject before either peer restore.
The private CLI verifies an existing packet bank and immutable input files.
`linked_proof --stop-at-quiescent` seeks a boundary through ordinary checked
execution within a bounded record budget; it cannot force one.

All18 new cases pass across scoped runs, including eight actual active-cable
continuations across both bus profiles, serial/parallel dispatch and genuine
four-tap ancestry. Eight cable bits, every future CPU/access/input/phase/host/
cable/scheduler result and completed-peer recurrent bits agree. Fresh partial
snapshots, no-forward conversion, private CLI custody, deadline completion
and17 damage variants per profile pass. Thirty-three existing linked
coefficient/controller/restore cases pass in183.15 s. Ruff and both CLI help
surfaces pass. This prepares a separately checked future commercial adoption;
existing boot, battle and cable processes keep running unchanged. No new title,
full battle, trade, commercial pixel or isolated speedup claim is added.
[Paired contract and reproduction](docs/PACKET_STATE.md#checked-paired-protocol-admission).

The separate reproducible paired proof helper now performs bounded actual
token/packet continuation against both independent CPU/access references,
with per-completion/input/phase/scheduler/cable/controller comparison. Complete
host/reference state and all active recurrent bits are compared at three real
shared quiescent gates. A fresh packet-bank loader resumes a safe numeric
snapshot for at least eight further records. Both original-homebrew bus
profiles pass in57.94 s; the stage/physical-forward/private-path check passes
in31.85 s. There is no new numeric replay, commercial execution claim or change
to live jobs. Immutable verified private cartridge qualification follows this
tested helper. Both CLI help, Ruff and whitespace checks pass.

## Full-memory paired packet qualification

The private immutable prepared Cable Club state now passes actual full-memory
token/packet differential qualification at `bb86ee2`. Both physical streams
independently check4,096 new records plus eight fresh-loader records. Final
peer counts2,030,968/1,979,730 share T=12,293,176. All CPU/access/input/phase/
scheduler/cable/controller results and complete final host/reference states
agree; all active recurrent bits match at three genuine common gates. The
saved packet CPU histories/positions/buffers restore exactly. All35 recorded
source hashes match the published implementation. The cable stays at24 edges;
there is no new byte, commercial pixel or trade claim.

The same4,096-record interval uses159,650 versus32,674 physical forwards
(79.533981% fewer), without numeric replay. Source restore/preparation,
projection/setup and contended two-stream checking remain separate at
29.010968,312.910364 and175.563254 wall seconds. Peak whole-process RSS is
17,947,475,968 bytes; neither this functional timing nor the forward count
establishes isolated speedup or game FPS. Existing commercial cable progress
is preserved and will not be replaced by this older qualification prefix.

An immutable later no-input boot source also passes pure-state projection:
18,140,310 checked records at T=79,725,720, frame1118 and position677,676,588.
Its original four-tap and subsequent field-token histories remain attributed
correctly; all seven source hashes match `bb86ee2`. This is preparation for an
accelerated uninterrupted compiled continuation, with the original process
preserved. No title or new boot-pixel claim follows from conversion.
[Exact scope, measurements and artifact hashes](docs/PACKET_STATE.md#verified-private-paired-continuation).


## Scripted packet continuation admission

The explicit four-tap-script → zero-execution one-tap intermediate → packet
adapter now retains completed historical action bindings verbatim. Only the
current controller and pending action identities change; their deadlines,
instruction counts and all checked CPU/phase/input prefixes remain anchored.
Receipt, history and instruction-accounting damage rejects before restore.
Future safe snapshots and independent frame replay/export retain the ledger.
Combined-model restore explicitly rejects this unsupported script lineage.

All10 new original-homebrew cases pass across both bus profiles, including
actual checked CPU futures, every active recurrent bit, pending deadlines,
fresh disk continuation, immutable/no-forward conversion and17 damage variants
per profile. Existing compatibility passes75/one skipped in204.23 s, plus
12 action/frame cases in130.85 s and14 combined-lineage cases in60.12 s.
Both original and migrated actual full-frame C replay/export cases pass in
80.32 s with every final pixel equal. Ruff and whitespace checks pass.
This prepares later commercial battle continuation without rewriting past
model attribution. No new commercial battle, title or trade claim is added.
The uninterrupted no-input packet boot continuation is the next actual gate;
all original long-running workers and checkpoints remain preserved.
[Contract and reproduction](docs/PACKET_STATE.md#checked-script-migration).


The reproducible physical scripted-continuation harness now passes four
original-homebrew cases in32.82 s across both bus profiles. It checks both
actual CPU/access streams, exact canonical trace arrays, complete host/reference
state and all active recurrent bits; a fresh packet loader checks eight more
records. Numeric replay is disabled. Source, projection and future execution
remain separate, with immutable input/implementation hashes and distinct setup/
functional execution costs. No new commercial claim follows from these tests.
The accelerated uninterrupted boot is now executing from frame1118 under the
published scripted-admission checkpoint, retaining its original lineage and
private VBlank captures. A frozen later battle state is undergoing projection;
all original jobs continue unchanged. [Proof command](docs/PACKET_STATE.md#physical-script-continuation-proof).


## Retained-frame ancestry admission

The retained-frame exporter now validates all supported model-transition
ledgers and their agreement with the CPU report before independent PPU replay.
It preserves active ancestry and the actual CPU execution commit in the image
receipt. Recorded runtime hashes must match the declared local Git commit;
missing historical hashes remain explicitly missing evidence. Twenty-one
existing/rejection cases pass in3.00 s, and two genuine homebrew script-ledger
admission cases pass in25.59 s using disclosed synthetic pixel metadata.
Ruff and whitespace checks pass. This closes an export provenance gap before
the eventual compiled-title check; no new commercial pixels are claimed.
The full-memory scripted physical qualification and matched copy-only setup
measurements continue separately. [Contract](docs/FRAME_PROOF.md#retained-frame-execution-ancestry).


## Qualified scripted packet state and faster projection copies

The full-memory scripted physical qualification passes at `4fffbff`:4,096
new records per bank plus eight fresh-loader records. Both independent CPU/
access streams, canonical trace arrays, full host/reference state and every
active recurrent bit agree; all31 recorded implementation hashes match that
published checkpoint. The saved packet state has9,612,162 records, with the
fresh tail reaching9,612,170/T=50,742,512. This window stays in HALT at
frame723/controller90 of114. It establishes no new frame, wake, completed
action or full battle. Actual forwards are151,552→24,576 without numeric replay;
setup and contended functional checking remain separate.

The uninterrupted field-token and packet workers also reach an identical
preserved boundary:18,402,454 retirements/T=81,019,492/frame1131. Complete CPU/
access state, exact CPU/phase arrays, inputs, full host/non-CPU machine state
and all3,252 active recurrent heads agree. Protocol scratch histories, physical
positions, HALT adapters and reuse counters remain distinct. The checker runs
neither CPU and preserves both workers; this adds no independent title/pixel
gate. [Exact scopes and hashes](docs/PACKET_STATE.md#verified-full-memory-script-and-uninterrupted-boundary).

Single, paired and scripted protocol projection now use the measured isolated
copy helper: immutable history rows may be shared, mutable containers/aliases
remain isolated, and discarded source CPU arrays are not copied. Canonical
weights, CPU execution and safe formats are unchanged. Two reversed-order
copy-only pairs on the same immutable full-memory source reduce mean wall
185.718499→17.778477 s and CPU176.562051→17.078261 s; all retained values,
container types and array bits agree. These are setup-copy measurements,
without a complete-projection, inference speedup, FPS or isolated-variance
claim. Projection CLIs now capture commit/implementation hashes before
conversion and reject changed inputs or implementation. New helper dependencies
are included in receipts. [Raw pairs and limits](docs/PERFORMANCE.md#checked-document-projection-copying).

Projection/continuation checks:74 passed in708.22 s. Both actual full-frame C replay/
export cases pass in101.39 s; four fresh-loader proof cases pass in37.22 s.
The private progress receipt retains exact artifacts and execution attribution.
Next: publish this copy-path adoption, continue the qualified packet battle,
and check the uninterrupted boot's eventual title at the fixed saved clock.
All original workers remain preserved; cable migration waits for its current
bounded worker to finish.


The published copy path also reproduces the immutable full-memory commercial
projection byte for byte at `e061f49`. Both old and new numeric snapshots have
SHA-256 `f38df203599380f3dc71365218db1d39953220059a01e7dae837ec0a5217b13b`.
All15 recorded conversion source hashes match that published checkpoint;
private report SHA-256 is
`7bb472f750928cc41a561ad45e0492ca74342585eee509ddc665093629da03c7`.
Conversion executes neither CPU. This verifies complete serialized equivalence,
without adding a full-projection latency or inference/FPS claim.

The qualified packet battle now continues under `e061f49` from its actual saved
9,612,162-record/frame723/controller90 boundary, retaining all114 actions.
A further41,216 checked records reach frame726/T=50,938,264. The original
four-tap battle process and both original cable workers remain active. The
uninterrupted packet boot reaches a further413,312 checked records, frame1141/
T=82,159,640. These are ongoing CPU/access-checked continuations, with final
battle/title pixels and completed-script gates still pending.

## Lossless peripheral and input-history storage

Opt-in `--packed-events` now keeps every exact input/token and host event in
bounded compressed chunks; `--packed-histories` remains independent. CPU
coefficients and execution are unchanged. Copies retain independent containers,
reads cannot mutate stored rows, speculative suffix rollback crosses chunk
boundaries exactly, and safe numeric v6 files preserve the representation while
readers continue to admit v1–v5 files under their original contracts.

The same immutable9,608,066-record full-memory source contains24,296,097 input
and626,215 host events. Reversed-order copy-only wall times are19.586460/
20.867891 s for lists and0.000146/0.000138 s packed. Conversion costs47.433550
input plus0.877726 host wall seconds upfront. Appending65,536 real-history rows
costs0.127628/0.127223 s packed versus0.000975/0.000944 s as lists; this is a
storage/copy tradeoff, without an inference/FPS claim. All values, container
types and tokens agree; source and six candidate source hashes remain unchanged.
[Complete setup/storage costs and limits](docs/PERFORMANCE.md#lossless-event-histories).

Storage, snapshot, pending-peer continuation and actual full-frame independent
C replay/export checks pass54 cases in217.20 s. Five copy/alias checks pass in
0.31 s, including one new packed-history alias case. CLI help, Ruff and diff
checks pass. A separate4,096-record-per-variant full-memory physical CPU proof
and eight-record fresh-loader tail are running; no commercial result is claimed
before their checks finish.

The qualified packet battle continues through253,056 new CPU/access-checked
records to frame744/T=52,191,308. Uninterrupted packet boot reaches500,544 new
checked records/frame1153/T=83,011,232. All original jobs remain preserved.
The bounded parallel cable worker is nearing its existing record limit; its
latest state will be migrated only after clean completion, retaining all58
controller actions and checked history. Completed battle/title/trade pixel
and game-state gates remain pending.

Paired physical-proof receipts now capture the execution commit and37 runtime
source hashes before loading/qualification, including packed event storage.
Changed source bytes or cartridge-manifest bytes reject before the final proof
receipt is written. A later HEAD observation cannot relabel an earlier run.
Four focused CLI provenance cases and both actual paired future/fresh-loader
cases pass:6 passed,18 unrelated cases deselected in67.23 s. Ruff, CLI help and
whitespace checks pass. This corrects attribution for future runs; it does not
retroactively alter prior commercial execution or add a gameplay claim.

The full-memory packed-event physical qualification passes:4,096 actual
emitted records per representation plus eight fresh-loader records, with exact
CPU/access/input/phase/full host/reference/controller and numeric CPU state.
Both streams make24,576 physical forwards, plus48 for each fresh tail;
there is no numeric replay or storage-induced CPU-forward reduction. All26
implementation hashes match published`74f79d8`. Final9,616,266/T=50,758,896
remains at frame723/controller90 in HALT, so no new gameplay/pixel gate is added.
[Separated costs, hashes and scope](docs/PERFORMANCE.md#lossless-event-histories).

Paired four-to-one-tap projection now reuses the tested copy helper rather than
copying CPU arrays that it immediately replaces. All24 pending-phase/controller/
cable/source-retention/no-execution/fresh-loader cases pass in136.69 s. The
parallel commercial cable worker has exited cleanly at[2,536,368,2,510,609]
checked records/T=15,738,704/controller11 of58. Its immutable latest source is
retained for the next migration; action deadline16,014,060 and all completed
bindings remain unchanged. This later prefix supersedes the earlier qualification
source for onward execution; there is no new cable byte or completed trade claim.

Packed event admission now checks compressed numeric chunks without constructing
millions of Event objects solely to discard them. Every source/count/flag/size/
stream check remains enforced, including overflow-safe exact token totals.
The identical83,663,752-byte full-history file loads in29.286280/28.345445 wall
seconds with pinned`74f79d8`, versus0.686613/0.697915 s with bounded admission.
All compressed bytes and tail containers agree per run; a separate full
24,922,312-row reconstruction agrees through both old and new decoders outside
timing. Source and candidate hashes stay unchanged. These are contended storage
measurements, without inference speedup or FPS claims. All45 focused corruption/
storage/snapshot/pending-peer continuation cases pass in24.58 s.
[Raw costs, bounds and provenance](docs/PERFORMANCE.md#bounded-chunk-admission).

The immutable latest cable state now passes zero-execution one-tap migration,
with every existing target coefficient verified. All16 conversion source hashes
match`84f3e7a`; pending deadline16,014,060, index11/all58 actions and the exact
[2,536,368,2,510,609]/T=15,738,704 prefix survive. Both peers are already at a
common instruction boundary. Next: actual packet differential continuation and
fresh-loader checks from this later source, then onward compiled cable execution.
The independent battle and uninterrupted boot continue at frame750/T=52,670,632
and frame1170/T=84,214,184 respectively; their final gates remain pending.

## Latest paired packet continuation

The later cable prefix passes actual token/packet physical qualification under
`46770fc`:4,096 combined peer records per variant plus eight fresh-loader
records, with CPU/access/input/phase/scheduler/cable/controller, complete host/
reference state and every active recurrent bit exact at three shared gates.
All37 source hashes match the execution checkpoint. Both peer recurrent hashes
change during the interval. Actual forwards total170,474→43,498; no numeric
replay is used, and this is not an isolated speedup/FPS measurement.

Final checked counts[2,538,420,2,512,661] share T=15,759,984; cable edges remain24
and controller index11/deadline16,014,060. No new byte, pixel or completed trade
is claimed. Onward compiled execution is running from the actual saved later
packet source, with all58 actions, HALT-TIMA coalescing, exact atomic replay and
packed histories/events. The original serial worker remains active. The README
and status overview now distinguish verified merged/bounded cartridge results
from pending continuous battle/title/trade gates.
[Exact costs, source/snapshot hashes and limits](docs/PACKET_STATE.md#latest-completed-cable-prefix).


## Paired phase arithmetic qualification

An opt-in owner-prepared phase dispatcher now runs independent emitted boundary,
fetch and bus commands in two native tensor workers. Host input filtering,
peripheral API writes/ticks and cable timing remain ordered on the owner.
Existing per-peer generated commit/mapper-mirror bookkeeping remains isolated.
Snapshots keep the same scheduler schema, with no pending futures. Both workers
settle on failure; profiling admission is guarded before mutation. The private
CLI retains serial as default and separates `--parallel-phases` from commit-only
`--parallel-cpu`.

The initial expanded native dispatcher regression passes 96 cases in 377.50 s;
owner-only input preparation then passes eight explicit hardware-owner/closed
HALT replay cases in 38.66 s. The current owner-prepared dispatcher passes 56 selected native cases in
207.75 s, including phase failure settling; nine fresh-process dispatch-switch
cases pass in 276.40 s. Four explicit pending-HALT interrupt flush cases pass
in 33.97 s. The clean lease additionally passes 17 benchmark/actual-stock-HF
cases in 261.82 s, covering both sampling profiles. These are implementation
checks, not a commercial trade claim. A private contended packet cable
profile of 2,048 checked records takes 30.235247 s instrumented execution plus
13.189311 s setup; feedback forward self time is 27.569515 s. Command and commit
cumulative totals overlap nested work and must not be summed. This profile
motivates concurrency; it is not an uninstrumented latency/FPS measurement.


## Clean phase-parallel measurements

The same full-memory DMG/1 MiB MBC3 packet one-tap coefficients and original
homebrew workloads run serial/phase-parallel in two reversed-order pairs on one
isolated eight-vCPU CPU-only lease. Mean paired full-frame wall time falls
148.565113→106.920610 s (28.031145%); process CPU is148.555065→148.642285 s
(+0.058712%). The branch workload falls8.235385→5.971239 s wall, with process
CPU8.234564→8.421826 s. This is concurrency, without a CPU-work saving claim.

All74,792 completed CPU/access records are independently checked outside timing.
Four paired frame workloads produce eight independently checked160×144 images;
all canonical histories, inputs, host/scheduler state and numeric CPU bits agree.
Forwards are unchanged. Setup, worker shutdown and checking are outside execution
timing. The21 recorded runtime/oracle hashes match`e3d9648`. The task-owned
lease is released with no remaining host or possible provisioning resource.
Its1,138-second class-usage increment is approximately USD0.9483 at the configured
USD3/hour estimate, not a provider invoice. No commercial assets left the host.
[Raw samples, setup, provenance and limits](docs/PERFORMANCE.md#clean-phase-parallel-comparison).

A separate commercial serial/phase differential completed512 new checked records
and saved a matching continuation. Its first fresh-loader setup rejected duplicate
HALT-TIMA admission before execution. Only that failed tail was recovered: two
fresh loaders now pass eight additional independently checked records, exact
CPU/access/input/phase/full host/reference/scheduler/controller state and every
numeric CPU bit. All37 runtime hashes match`d623166`. Final counts are
[2,538,676,2,512,917], with no new byte, frame or completed-trade claim.
[Private-proof hashes and setup](docs/PHASED_LINK.md#commercial-phase-continuation).
Existing onward battle/title/cable workers remain untouched. The latest observed
battle is frame878, uninterrupted packet boot frame1260; neither final gate is
claimed. A two-candidate generic qkv prefix experiment was withdrawn after its
bounded screens showed no consistent improvement; production arithmetic remains
unchanged. [Rejected screen](docs/PERFORMANCE.md#withdrawn-generic-qkv-prefix-screen).


## Exact packed-history equality

Integer-history equality now recognizes identical already-admitted immutable
compressed chunks and exact tuple tails. Different encodings still compare every
decoded row; admission and overflow/stream checks are unchanged. Packed events
already had this optimization. All33 focused integer/event-history cases pass
in3.91 s, including a no-decoding identical-chunk check, alternate compression,
changed tails and width differences.

An ABBA comparison of the same four full retained CPU/phase histories takes
30.990334/32.227168 s with the pinned original method versus0.004898/0.004677 s
with exact byte/tail comparison. All38,858,860 rows are represented by separately
allocated admitted payloads; loading/admission are outside timing. This removes
redundant verification decoding, without inference speedup or FPS claims.
[Scope and raw costs](docs/PERFORMANCE.md#exact-admitted-history-equality).


## Ordered native coefficient rows

Generic native sparse projections now retain an additional stable per-row copy
of column indices/coefficients for matrices with at least512 terms. Dirty-row
selection and the exact original double-addition order, duplicate coordinates,
zero handling and bf16 rounding remain unchanged. This removes a term-index
indirection without introducing guest semantics or changing weights, recurrent
storage, snapshots or host peripherals. The full-memory bank needs57,325,488
additional native coefficient bytes; small matrices retain the original path.

Seven generic arithmetic cases pass in5.26 s, including original COO comparison
with unsorted duplicates, cancellation, infinities, NaNs and signed zeros.
The36 scoped native/journal/one-tap/packet cases pass in208.68 s, including real
stock-HF generated-feedback/recurrent equality and fresh-loader continuation.
The ISA/combined-model selection passes17 cases, one inapplicable token-only
vector case skipped, three unrelated cases deselected in126.80 s. This covers
all base/CB paths, CPU edge semantics and preserved language/CPU banks including
int8 learned weights. Ruff and whitespace checks pass.

Four actual full-memory original-homebrew frames also pass independent CPU/
access and all23,040 pixels against pinned C plus the coordinate formula.
CPU/input/phase/host state, positions and full numeric hashes match. The local
ABBA timings overlap scoped tests and existing commercial jobs and are variable;
an isolated asset-free two-vCPU/8 GiB CPU lease is running sequential tests then
the matched benchmark. No clean speedup or commercial FPS is claimed yet.
[Local samples, memory cost and scope](docs/PERFORMANCE.md#ordered-coefficient-locality).


The first isolated Linux qualification stops before timing:three generic edge
fixtures differ only in NaN sign/payload, while all eight other cases pass,
including all base/CB paths and actual stock-HF recurrence. A controlled replay
of the pinned prior kernel and original tests at`9ac3470` reproduces both
pre-existing fixture failures in1.96 s; no whole-model mixed-ABI run is used.
The tests now require every finite/infinite/signed-zero result bit and the
complete NaN mask to agree, with separate exact-bit checks that cache hits retain
their computed NaN bits. An80-step finite-input interval strengthens the matrix
coverage. No production arithmetic or CPU equality tolerance changes. The three
repaired local cases pass in2.74 s; only those failed Linux surfaces are rerun
before the isolated benchmark. All three repaired Linux cases now pass in2.67 s;
passed ISA/HF cases are retained without rerunning them. A missing private
benchmark-driver import is corrected before any timing begins.

## Clean ordered-row measurements

The isolated two-vCPU/8 GiB CPU-only comparison now completes all five identical
full-memory programs in ABBA order. Every39,532 CPU/access record and four full
160×144 homebrew images pass independent checking outside timing. Canonical
histories, inputs, host state, positions and all numeric CPU bits agree; forwards
are unchanged and no numeric replay is used. The41 runtime/oracle hashes match
`e5824986`; the later arithmetic-fixture repair changes no runtime bytes.

Mean full-frame process CPU falls69.328745→65.141033 s (6.040369%); wall falls
69.337618→65.149533 s. Branch CPU falls3.834682→3.644471 s; the other three
workloads also improve, with HALT gaining only0.90%. The additional stable
coefficient copies cost57,325,488 bytes. Compile/emit/load/construction and all
independent checks are separate. Two pairs establish this bounded comparison,
without commercial/merged FPS, variance or compounded speedup claims.

The task-owned lease is released, with no host or possible provisioning resource.
The broker's post-warmup class sample increases869 seconds, about USD0.7242 at
the configured USD3/hour estimate; this excludes preceding warmup and is not a
total provider invoice. No commercial data or learned model left the host.
[Raw samples, setup and report hashes](docs/PERFORMANCE.md#clean-ordered-row-comparison).

## Menu-script completion and failed C gate

The114-action compiled continuation exits naturally at912 frames/T=63,978,624,
with12,209,877 total CPU/access-checked records and2,597,715 new records in its
last budget. Its actual execution checkpoint remains`e061f499`; current source
changes do not relabel that run. Last-budget setup is91.672278 s and checked
execution5,981.801977 s, with638.377264 s separately reported saving. These
contended validation costs are not a standalone inference benchmark.

Exact source preparation and all114 button/frame actions replay in pinned C,
but final comparison fails:682 pixels differ. Enemy HP20→14 and Scratch PP35→33
agree across emitted/scalar/C views. Emitted and scalar player HP14, enemy move
33 and defense stage6 differ from C's19/move39/stage5. The compiled endpoint
is printing another attack, so it does not meet the intended returned-menu gate.
The failed comparison is preserved privately, SHA-256
`cc269073138701121bfa7c4105d911defa3d73fa1cc72d2c9ccf807b08560b82`.

A write-only observer on the exact historical C sources reproduces preparation
and final C pixels/state unchanged. RNG already differs on the first resumed
`hRandomSub` write: compiled value6 at commit514/T=4,308 versus C value7.
C's second DIV read observes94 at its early instruction boundary; the compiled
peripheral stream changes DIV to95 at T=4,256. These clocks have the already
disclosed early-I/O/frame-deadline differences; they are not interchangeable
deterministic gameplay inputs. The diagnostic observes guest execution only,
with no state edits or input/RNG correction. Private diagnostic SHA-256:
`33f9230243c498494d83ff190db43b187609b76452c677d2b89b4346a37d5c3d`.

Three new original homebrew cases independently check paired DIV reads before,
across and after a raw256-T edge. Actual one-tap phase-packet weights and pinned
SameBoy agree on every CPU register/flag/clock and post-reset divider boundary,
with read pairs(0,0)/(0,1)/(1,1). The scalar access checker also passes each
record, and a fresh disk restore between reads preserves all CPU bits, host
state, inputs and phase history. All three pass in10.90 s; Ruff/diff checks pass.
This qualifies start-of-M sampling for these cases and does not repair or
retroactively qualify the legacy commercial interval. Next: explicit menu-stop
control and independent frame checking for onward battle execution. The existing
uninterrupted boot and paired trade continue unchanged.

## Checked observation run bounds

The private runner now accepts an explicit `--stop-memory` WRAM predicate. It
checks both emitted-mirror and scalar bytes after every independently checked
instruction, excludes the initial partial frame and requires continuous matching
through the requested complete frames. A transient value, disabled LCD or scalar
disagreement cannot satisfy it. This is read-only run control; all CPU math,
buttons and pending action deadlines remain owned by the existing execution.

Twelve admission/stability cases and the actual one-tap packet/HALT fixture pass.
The latter checks every record, stops before a future A press and preserves an
unfinished eight-frame deadline through disk restore. Its extended fresh-CLI
case passes in18.40 s; the initial13-case selection passes in13.31 s. Fifteen
existing script/append/boot/frame-admission regressions pass in41.24 s, with four
unrelated full-image cases deselected. Ruff/format/diff checks pass. An initial
CLI assertion compared JSON lists with in-memory tuples; canonical serialization
corrects that fixture without changing production behavior.

The condition file is hash-bound and checked unchanged on exit; observation
stability starts afresh on continuation. A match does not complete a script or
qualify any game pixels or C timing. Onward battle work will use an explicit
private menu predicate from the preserved latest state; no earlier prefix is
restarted. [Contract and example](docs/PLAYER.md#checked-memory-observation-stops).

The observation-stop fixture also retains both complete original captures and
finalizes their CPU/access-bound manifest before the pending-script snapshot
is resumed. This capture plus fresh-CLI case passes in17.55 s. Independent pixel
checking remains a separate gate. The onward commercial continuation starts
from the actual latest912-frame state, with a private predicate copied from the
previous verified returned-menu bytes. Its initial3,904 new CPU/access-checked
records retain the same frame912; no returned menu or new screenshot is claimed.

The uninterrupted packet worker separately exits cleanly at1,400 completed
frames,22,351,782 checked records/T=100,295,740. Its actual execution identity
remains`bfd3d6d`; no buttons or reference CPU warm start are introduced. Final
fixed-clock independent CPU-disabled PPU replay is running before any title
pixel or screenshot claim. The original paired trade route remains active.

## Verified uninterrupted compiled title

The final retained image now passes independent CPU-disabled SameBoy replay
driven solely by423,950 emitted bus writes. All23,040 pixels agree, and visual
inspection confirms the Red title, trainer and Charmander. The selected host and
independent captures both occur at T=100,291,163 within the fixed checked end
clock100,295,740. Selection is the last enabled normal callback at that clock;
there is no image search. Independent normal callbacks number1,404 versus1,400
host completed frames, so startup/ordinal/whole-animation equivalence is excluded.

All23 recorded runtime hashes match the actual`bfd3d6d` execution checkpoint.
The preserved original compiled prefix continues through exact snapshots and
disclosed coefficient/protocol projections, with no reference CPU warm start,
button input or hardware boot firmware. This standalone emitted-CPU continuation
is separate from the already verified pretrained merged-model opening proof.

The meaningful160×144 PNG and adjacent structured preparation/proof receipt are
exported privately as`latest-compiled-title.png/json`. Existing post-evolution
and merged-opening exports remain preserved. PNG SHA-256:
`48707a26b445be80c9c387c9e8e4d49029fa73e1e1ac01c9a18ccc96fa8a5f92`;
independent PPU report SHA-256:
`d299c4c366394b9228a7ae3f0cc4da81ff27ed2ca200832fe2a3d519ea2d0b2e`.
No commercial bytes or private receipts are committed. The observation-bound
battle and original paired trade continue from their existing prefixes.
## Forward-arena screen rejected

The original published kernel is retained after a matched full-memory native
ABBA allocation experiment. All39,532 independent CPU/access checks, canonical
and numeric states and four complete original images pass. Smaller temporary
capacity does not establish a consistent speedup: three small workloads regress,
while frame pairs are mixed under existing local contention. No production
arena change or game-FPS claim is adopted, and no new compute lease is used.
[Exact measurements](docs/PERFORMANCE.md#rejected-forward-arena-sizing-screen).

The checked observation-bound battle and original paired trade continue without
interruption. Their gates remain pending; the verified uninterrupted compiled
title and merged/int8 proofs remain preserved. A separate per-model reduction
workspace experiment will test allocation/tree-initialization reuse without
changing reduction order, emitted CPU semantics or serialized numeric state.
## Qualified reduction workspace experiment; subsequently withdrawn

A separately owned reduction workspace now passes stock-HF/native/NumPy,
journal, merged/int8, poison and continuation coverage:31 tests pass in191.95 s
with one expected token/vector fixture skip. Six initial reduction cases pass
in8.89 s;16 serial/parallel cable/disk cases pass in169.91 s. All39,532 records
and four complete independently rendered original frames match in a same-weight
ABBA comparison against the published C executable.

The contended frame CPU runs are55.563686→48.236074 and56.993053→52.496174 s,
with construction and checking separate. One small workload regresses, so no
isolated latency or game-FPS conclusion follows. The option stayed disabled
by default during the bounded CPU-only measurement described below.
No commercial assets or learned checkpoints enter that lease. The larger arena
is unchanged, and all existing battle/trade workers retain their original code.
[Workspace experiment and measured evidence](docs/PERFORMANCE.md#withdrawn-owned-reduction-workspace-spike).

## Isolated workspace result: no gain, runtime restored

The dedicated two-vCPU/8 GiB CPU-only comparison completes20 runs,39,532 checked
records and four independent full-frame matches. All45 source/oracle/dependency
hashes match the actual`7750380` experiment. Mean frame CPU is65.762867 s for the
published original executable and65.799749 s for workspace reuse; mean wall is
65.771769→65.808622 s. This does not demonstrate acceleration. The experimental
option, ABI fields and its test are withdrawn; both runtime files are restored
byte-identical to the previously published`c82e2bf` versions.

The initial dense expanded-stock Linux fixture reaches kernel OOM on8 GiB,
after12 native/journal cases. A bounded actual stock four/one-tap plus remaining
merged/int8/poison selection passes19 cases with one expected skip in108.30 s.
The expanded-stock Darwin pass is retained; Linux is not relabeled as passed.
No unchanged OOM retry or larger lease is used. Both JSON reports are collected,
hash-verified and checked against their source commit before the exact task
lease is released. Commercial assets and learned checkpoints remain local.

Separately, a read-only128-record checked paired clone counts9,573 conservative
identity-reuse opportunities in126,896 layer entries per peer. No layer bypass
or performance conclusion is adopted. Battle and paired trade continue from
their original prefixes; the verified merged/int8 and title exports remain intact.

## Separate static-video consistency checker

A fresh CPU-disabled pinned SameBoy can now check retained video-memory pixel
consistency with a synthetic LCD reset and fixed four-frame oracle clock. It
imports only VRAM/OAM/eight video registers, never WRAM, CPU/PPU latches or source
pixels. The actual compiled frame must match all 23,040 independent pixels.
CPU/phase/frame ancestry and execution-source provenance remain admitted before
comparison. Private exports contain the retained machine's pixels and disclose
the weaker static scope and synthetic clocks in their adjacent receipts.

The actual full-memory 1 MiB MBC3 homebrew proof passes 2,985 checked instructions
over one complete 70,224-T-cycle LCD interval. Setup is 30.915558 s; checked
execution is 54.355257 s under local contention, without a performance claim.
Seven original static/admission cases pass. The actual-frame plus two existing
generated-preparation cases pass in 90.14 s; 21 existing provenance/rejection cases
pass in 2.29 s. The original generated-bus long-off/on admission is preserved.

This supplies no temporal PPU, DMA, animation, startup or whole-game proof, and
does not pass the failed menu-selected battle reference gate. Original battle
and trade continuations remain active and unchanged. The verified merged/int8,
post-evolution and uninterrupted compiled-title exports stay preserved.
[Scope and procedure](docs/FRAME_PROOF.md#static-video-memory-consistency).

The completed prepared battle frame 912 also passes this separate static check:
12,209,877 CPU/access-checked records at T=63,978,624, actual execution commit
`e061f499709ffde5e13558f405268f5e0462fb40`, with all 23 runtime source hashes
verified against that commit. The meaningful private image shows Charmander
printing another attack, not a returned menu. Exported PNG SHA-256 is
`264b9ce7cbc6d5d0b9499f3246c68a81d0e2a60e2666bda04a0a123dba95e323`;
static comparison report SHA-256 is
`684c2a506af47080a6798f6f3154ba5f78df904c0fc4a312f91588f19ee17025`.
The fixed synthetic oracle end is T=280,896, independent of the guest clock.
The earlier 682-pixel whole-game comparison/RNG divergence remains a failure.
No private assets, reports or machine paths are committed.

## Opt-in identity-layer reuse qualification

A derived per-executor cache now recognizes a fully bit-inert layer from its
generic tensor conditions: fixed recurrent state, settled histories, zero
residual producers, exact consumed inputs and RMS inverse. Restore and numeric
rewind invalidate it; it contains no opcode/address dispatch or guest state.
The option is disabled by default pending an isolated measurement.

The positive-hit NumPy/original-native/rewind case passes in 6.41 s; 17 enabled
native/journal/reduction cases pass in 18.30 s. Expanded stock HF, actual one-tap
stock HF and merged/int8/disk continuation coverage passes 29 cases with four
expected token/vector configuration skips in 333.33 s. The private local ABBA
screen passes all 39,532 independently checked CPU/access records, full numeric
states and four complete independent C/formula images.

Local frame CPU means are 61.796882→60.839434 s and wall means
63.850772→63.799872 s. Opposite paired comparisons disagree, so this approximately
1.5% CPU difference under commercial-job contention establishes no portable
gain. Setup is separate. A bounded smallest-class CPU-only comparison will use
only inspected code/licenses and regenerated original homebrew, with eight
balanced frame runs and fixed CPU affinity. The option will be withdrawn if
that measurement is neutral. No existing cartridge worker is changed.
[Exact guards, source/report hashes and costs](docs/PERFORMANCE.md#withdrawn-identity-layer-reuse).

The completed isolated comparison rejects this whole-layer option: 79,064
independently checked records and eight original full images pass, but mean
frame CPU rises 67.565043→70.115078 s and wall rises 67.575606→70.125839 s.
All 45 source/oracle/dependency hashes match `aafca70`. The source, driver and
two JSON reports are verified, and the whole-layer path is withdrawn. Enabled
bounded Linux qualification passes 36 cases with one expected skip in 130.28 s.
The independent MLP-only prototype is a separate narrower experiment; it keeps
all recurrent transitions and residual additions and remains off by default.
The exact isolated lease is released after report collection/verification and
independently confirmed unready. No commercial assets were synced.

## Narrower MLP input cache qualified locally

The replacement cache recognizes unchanged MLP normalization/input projections
from exact consumed-column and RMS-inverse bits. It preserves the existing
recurrent/output/residual paths and skips no whole layer. Executor-owned derived
state is excluded from snapshots/journals and invalidated on restore or rewind.
No opcode, guest address or architectural state enters the reuse decision.
It remains disabled by default pending isolated measurement.

The positive-hit NumPy/baseline/rewind test passes in 4.97 s. Enabled native,
journal, reduction, expanded/one-tap stock HF, merged/int8 and disk continuation
coverage passes 46 cases with four expected protocol skips in 331.78 s. A
final-source full-memory ABBA screen passes all 39,532 independent CPU/access
checks, full numeric state and four complete C/formula images. Both frame pairs
improve locally: mean CPU 44.840655→41.485833 s, wall 45.111598→41.601593 s.
Mean frame setup CPU is separately 1.326425→1.353103 s. The contended local
approximately 7.5% steady reduction establishes no game FPS or isolated result.
Private report SHA-256:
`2bdfdecfa21827164278e44b75f3e1904b921468f8b027d7bb380956a9add070`.
[Guards, exact source hashes and workload evidence](docs/PERFORMANCE.md#mlp-input-projection-reuse).

Original battle/trade continuations and verified merged/int8, post-evolution and
uninterrupted-title exports remain preserved. The prior whole-game battle/RNG
failure is unchanged. The next gates are isolated MLP-cache measurement and a
real frozen pretrained merged-model regression, followed by the existing
commercial continuations.

## Actual frozen merged MLP-cache regression

Source checkpoint `935a67f` passes the actual pinned Qwen3.5-0.8B merged/int8
closed loop with the MLP input cache enabled. Two learned RIGHT decisions
complete two original homebrew frames; numeric replay is disabled. All 17,632
CPU/access checks, 23,040 final C/formula pixels and safe-disk/fresh-loader
continuation pass. All 28 stock greedy choices agree; learned int8 logits remain
lossy, with maximum absolute error 1.765625. Read-only snapshot observations
record 24,462,482 cache hits. All 16 runtime-source hashes match that checkpoint,
and the combined bundle is unchanged. Private proof SHA-256:
`e7effa283ea8d71b79f2fb05dc0fe4cf98a31e527c82ed007e3fa7497591eae9`.

Enabled bounded Linux qualification passes 36 cases with one expected skip in
130.11 s. The eight-frame balanced isolated comparison is running after those
tests, without overlapping remote work. The cache remains opt-in until that
result is checked. Existing commercial workers and verified exports remain
unchanged. [Actual merged proof and limits](docs/MERGED_MODEL.md#actual-merged-regression-with-mlp-input-reuse).

## Isolated MLP-cache qualification and adoption

The unchanged measured kernel passes all 79,064 independent CPU/access checks,
numeric/canonical states and eight complete C/formula images over 40 balanced
runs. Mean full-memory frame CPU is 66.218326→62.317357 s (5.89% less); wall is
66.227142→62.325817 s. All four frame pairs improve. Setup CPU is separately
2.169871→2.191706 s. All 45 source/oracle/dependency hashes match `935a67f`, the
executed driver and both collected JSON reports are verified, and the E10 bank
is unchanged. No CPU interpreter, opcode dispatch or numeric replay is added.

The cache is enabled by default after real frozen merged/int8, paired full-bit
and parallel recovery qualification. The default switch passes 21 focused
cases in 29.44 s, plus Ruff/formatting. Existing commercial workers retain
their loaded code. The exact isolated lease is released and independently
confirmed unready; no commercial or learned assets were synced. The rounded
post-warmup class estimate increases $0.93, not a total invoice.
[Measurements, hashes and cost scope](docs/PERFORMANCE.md#isolated-qualification-and-default-adoption).

Further read-only profiling identifies QKV projections as the largest measured
matrix group. A bounded wider-tuple LRU observer finds potential reuse, while
the small-column group already mostly hits the existing single-entry cache.
No multi-entry projection cache or acceleration is claimed from those counts.
The continuous battle and paired trade gates remain pending. Their unchanged
workers continue; the earlier failed whole-game battle/RNG comparison and all
verified exports remain preserved.

## Opt-in ordered row-batching spike

A separate disabled-by-default tensor option groups projection rows only when
their complete ordered input-column sequences match. Independent SIMD lanes
retain each row's original double-addition order, duplicate columns, zero-input
skip and bf16 boundary. Coefficients and row metadata remain executor-owned;
the emitted CPU bank and host boundary do not change. This contains no opcode
or guest-address dispatch.

Three focused NumPy/raw-projection cases pass in 4.29 s, including restore,
numeric rewind, cancellation, duplicate columns, signed zero and partial input
updates. An enabled native/journal/reduction, actual one-tap stock HF,
merged/int8 and parallel phase selection passes 47 cases with one expected skip
in 147.74 s. Clang confirms two-wide independent-row vectorization with
floating-point contraction disabled. No acceleration is claimed yet.

A local full-memory ABBA screen is running after qualification. Its original
kernel receives only an unused pointer field to match the new Matrix ABI;
original arithmetic is unchanged. One accidentally overlapping first screen
was discarded before completion, and none of its timings are used. Existing
commercial jobs and verified exports stay unchanged. The qualified default MLP
cache remains enabled independently of this new row-batching option.

The first corrected screen passes all 39,532 CPU/access checks, complete
numeric/canonical states and four C/formula images. Mean frame CPU is
40.751865→39.135144 s, but boundary and HALT programs regress, so this does not
justify adoption. Its exact measured source is retained privately, along with
report SHA-256
`e90d6ceddf43ac4e8246c07662af127404bd02320e8c3d7bf9c00252bc43ea5a`.
A scalar fast-path refinement first passes the same 47 enabled cases with one
skip in 158.72 s. Explicit helper inlining then passes three raw/NumPy cases,
now including infinity/NaN input vectors, in 6.12 s and 13 native/journal/actual
stock cases in 91.50 s. Its separately sequenced ABBA screen is running. No
new default, isolated speedup or commercial result is claimed.

The refined screen completes all 39,532 checks and four independent images.
Mean frame CPU is 53.115366→49.389492 s, but baseline frame CPU drifts
48.389000→57.841731 s and small-program regressions persist. This is local
contended evidence only. Report SHA-256:
`e95be6c8e92f88c6bfe1f111f8c210988da432b0f7a24ee67c5ea9082997abeb`.
The option stays disabled; a bounded smallest-class CPU-only comparison will
decide retention. The qualified default MLP cache and existing commercial
workers remain unchanged. [Exact source, ABI adaptation and costs](docs/PERFORMANCE.md#opt-in-ordered-projection-row-batches).

## Observed battle return and passive script bounds

The original observed-return worker exits successfully at its checked WRAM
condition: 17,490,989 cumulative records, 5,281,112 new records, T=91,576,656,
frame 1,305. Actual execution commit is
`f0c6e90fa9b3e728cea5c3a9555f5daa1f01cfa4`; all 25 recorded runtime files verify.
The pending released-button action retains its original frame-1,312 deadline
and all 243 planned actions. No guest RAM/RNG edits are made.

A separate static SameBoy check matches all 23,040 retained compiled/host-PPU
pixels. Source snapshot/report SHA-256:
`bad5aa685fbf3fe5297888e61b1099fc0ac89dadb0d4539ab64afdc6a4864f6e` /
`617655010a765b7cb6efb3280a0cc06e9665944f08abb24e93793ceebf0ff2f6`.
Pixel/PNG SHA-256:
`a860c7c340b83877a09e8e277c7e75e5a5874d45927130477055c6c236f0fca8` /
`a29b46ca59028002dccf34925eef95a1c287e9076d282737de15c6fa713dbaf5`.
The image shows Charmander at 9/19 HP with an empty text box. Matching FIGHT
WRAM bytes do not yet establish a visibly rendered menu. Static consistency
does not establish temporal PPU or whole-game C equivalence; the earlier
failed whole-game/RNG comparison remains unresolved. The first invocation
used the parent of the cached source revision and failed before execution;
the corrected explicit cached revision passes without a download.

The runner now admits an absolute frame bound alongside a retained script.
A new explicit completed-prefix C checker admits only fully completed actions
with exact checked interval coverage; it rejects pending actions and preserves
future inputs. Eight unchanged action/frame cases pass while two new frame
bound cases first expose and then fix a test-only NumPy array comparison;
the final two pass in 23.33 s. Both ordinary and certified model-transition
C replay paths are checked. Ruff/formatting pass. The next commercial step is
to finish the existing released-button action, without executing its next A.
[Boundary admission and limitations](docs/FRAME_PROOF.md#observed-script-boundaries).

Separately, the row-batching isolated qualification passes 47 cases with one
expected skip in 188.98 s on the smallest two-vCPU CPU-only task lease. Only
286 source/configuration/license files (3,064,130 bytes) are synced; no ROM,
save, private receipt or learned weights. The eight-frame balanced comparison
starts after qualification exits and releases workspace ownership. Row
batching remains disabled; this is not an isolated performance result yet.

## Checked visible battle menu and isolated projection result

The passive frame-bound continuation finishes its original released-button
action at frame 1,312, T=92,068,228: 56,072 new records, 17,547,061 cumulative,
execution commit `c3f3f631dfb29b397fdd43052df374da0474191f`. All 243 actions
remain in the plan; 161 are complete, none pending, next A unstarted. The
compiled/host-PPU image now visibly shows FIGHT/PKMN/ITEM/RUN and Charmander
at 9/19 HP. Independent static SameBoy rendering matches all 23,040 pixels.
Snapshot/report SHA-256:
`d38451c7205708639caa8e4b89ca154d30ac79ff498dcbb58591493992cdc1f5` /
`effcfdb7ff4ed8c69e72e84cb4375240fe301cb9c3a0af7aac6244ee06b9c3d4`.
Static report/PNG SHA-256:
`f8692d3a62ff0ebbda992f1e57e4e9203720b87268e33cb0b55685443d29245d` /
`566df7583c62b4ea86b8e9c93bc767c27d11eeed32d56e7991ea3bf8a7255612`.
The private image's adjacent receipt names the original reference preparation,
exact execution and retained controller plan. No reference pixels replace the
compiled output. Previous evolution/title exports remain preserved.

Whole-game C replay of the exact 161 completed actions still fails: 5,790
pixels and markers differ. Player HP is emitted/scalar 9 versus C 19; defense
is 6 versus 5, and C remains in attack text. Enemy HP and Scratch PP agree.
This is not an M4 pass, temporal PPU proof or an exactly-one-turn claim.
The original read-timing/RNG discrepancy remains open. C report SHA-256:
`ecfc1dd0f41537356a7837f24ae3dcf00f973552f0a870cc2b3d1147882583a9`.

The isolated row-batching comparison completes 40 runs, 79,064 checked records
and eight independent images; all 45 source hashes match frozen `47ef92c`.
Mean full-frame CPU improves 62.007713→59.505981 s (4.03455%); all four frame
pairs improve. Boundary/store/branch improve; HALT averages 0.60955% slower.
Setup adds about 0.906 s CPU and metadata arrays add 32,077,344 bytes. The
option stays disabled by default while actual frozen merged-model and paired
continuation checks proceed. No combined speedup or game FPS is inferred.

Artifact-only SSH collection fails after the successful benchmark; a separate
read-only run on the same task lease recovers both exact-hash JSON reports.
The lease is released and independently confirmed unready. Final usage API
returns Service Unavailable, recorded as a reporting gap with no invented
cost. [Exact timings, hashes, setup and tradeoff](docs/PERFORMANCE.md#isolated-row-batching-comparison).

## Row batches qualified for new executors

Actual pinned Qwen3.5-0.8B plus exact emitted CPU passes with row batching:
two learned RIGHT actions and two completed homebrew frames; 17,632
independently replayed CPU/access records, all C/formula pixels, exact safe
disk/fresh-loader language and CPU continuation. The combined bundle, CPU
trace and frame are byte-identical to the qualified MLP-cache proof. All 16
runtime hashes verify; the unchanged lossy learned int8 comparison retains
28/28 greedy choices with maximum logit error 1.765625. Read-only observers
record 32,721,781 actual row-batch calls. Merged report SHA-256:
`da3bb9f616d16a4c720bc62b5cb35f8275711d15023c602dc9a0e702e619d5bd`.

A fixed paired clone checks 128 new records per variant: all CPU numeric
bits, traces, inputs, phases, host/controller and cable states agree. All
37 runtime hashes verify; live jobs stay unchanged. Paired report SHA-256:
`5e85253ff288f0a6a303d70db7882054109b4ae25cc2fe16bee9922189b08d83`.

Row batches now default on for new executors after 24 relevant default smoke
cases pass in 36.61 s. The measured 4.03455% frame gain trades about 0.906 s
setup CPU, 32 MB metadata and a 0.60955% higher HALT mean. Scalar-row opt-out
remains available. Existing loaded workers and E10 coefficients do not change.
The final usage endpoint recovers: post-warmup class delta 1,144 seconds and
rounded $0.95 estimate, excluding earlier startup and not an invoice.
[Exact qualification and remaining latency target](docs/PERFORMANCE.md#qualified-row-batching-default).

Learned prefills cost roughly 150–156 wall seconds in the actual local merged
proof, versus 42–45 s for its CPU frames. The next independent target is to
profile that learned path while preserving exact integer-product semantics,
frozen weights, action choices and the separate generated CPU boundary.
The visible battle menu/static pass and failed whole-C timing gate remain
recorded above; no M4 or completed trade claim is added.

## Opt-in exact learned-product spike

The large learned-language int8 product is a concrete prefill bottleneck on
the local arm64 CPU. An ABBA operator screen on two actual frozen quantized
MLP matrices matches all original products and selected int64 rows. At 582
rows, gate CPU means are 1.660595→0.005111 s; down means are
2.933976→0.007147 s. These include casts/allocations and are operator-only
contended measurements. Report SHA-256:
`8769f2ff9fb7288cf03e9cc42e5e53d36b6e99b560ad28b49aa5b78c1755d467`.

A disabled-by-default learned-only option uses exact IEEE FP32 chunks of
1,024 int8 products, converts each to int32, then accumulates within the
original feature overflow guard. Weights, quantization, scales, output
rounding, snapshots and generated CPU blocks are unchanged. No persistent
expanded learned weights are introduced. Forty-five focused cases pass in
40.11 s, including int64 overflow/strided proofs, bit-exact projection outputs,
actual mixed-attention Qwen cache parity, CPU isolation and safe disk
continuation. Ruff/format checks pass after removing a test-only unused
binding. Next is the same pinned 0.8B merged proof with the option enabled;
there is no model speedup claim or default adoption yet.
[Arithmetic proof and operator scope](docs/PERFORMANCE.md#exact-bounded-learned-integer-products).

## Actual learned-product proof and autocast correction

The pinned 0.8B merged regression passes on `12bf95c`: two actual RIGHT
actions, two generated homebrew frames, 17,632 CPU/access records, all
independent C/formula pixels, exact disk/fresh-loader continuation. All
language token segments, compiled trace, final frame and combined bundle
match the original integer-kernel run. All 16 runtime hashes verify; 2,232
bounded products execute. The lossy language comparison stays 28/28 greedy
choices with maximum error 1.765625. Private report SHA-256:
`60969b51e7706854cb887bf87ef925c80ade175f1a6344eaed3de3b17690b658`.

Learned prefills take 13.181865/16.339340 wall seconds versus the earlier
156.424111/149.236284 s; these are contended functional costs. No game-FPS
or isolated model speedup is inferred. A matched resident-model ABBA prompt
comparison is next.

A separate CPU-bf16-autocast test catches reduced GEMM precision despite
explicit float32 operands. The helper now disables autocast locally without
changing the caller's context, and reduced float-matmul settings keep original
integer dispatch. Fifty-seven arithmetic/projection/mixed-Qwen cache, CPU
isolation and disk cases pass in 12.33 s. Default remains off pending the
matched comparison. [Exact source and qualification](docs/PERFORMANCE.md#actual-frozen-learned-product-regression-and-precision-boundary).

## Matched learned prefill acceleration

Four checked BAAB runs on frozen `04c18fe` compare the same resident 0.8B
merged model and 582-token prompt, with a fresh language cache each time.
Every vocabulary logit bit and HF cache field agrees; CPU numeric and host
states stay unchanged. All 16 runtime hashes match Git. Mean prefill is
182.470914→14.306310 wall seconds and 178.891651→13.919806 CPU seconds.
Loading is separate at 5.035231 wall / 4.055305 CPU seconds. Checks, cache
reset and warmup are excluded from forward timing. Report SHA-256:
`ac5fb51dcf18550ea8830ce781102b3e7ec853b52ffd1ec1ff85ff43ccaf3e97`.
These are contended local CPU costs, without a game-FPS or portable claim.
The prior failed report-hasher attempt contributes no measurement.

New macOS arm64 learned projections now default to the qualified bounded
integer-product path; other platforms retain original int8 dispatch. Small
projections, reduced precision and explicit opt-out retain the original path.
Sixty-three focused dispatch, arithmetic and mixed-Qwen disk/cache cases pass
in 14.04 s; Ruff/formatting pass. Generated CPU coefficients and existing
commercial workers are unchanged.
[Per-run evidence, setup and scope](docs/PERFORMANCE.md#matched-resident-prefill-and-qualified-platform-default).
The next independent gate compares frozen end/start-M banks against the
exact pinned C battle preparation. Whole-game battle timing and completed
trade remain open; the verified visible menu is not an M4 pass.

## Initial battle reference boundary diagnosed

The exact pinned C preparation replays successfully for frozen end/start-M
full-memory banks. Each bank's first actual interrupt retirement matches the
scalar oracle: PC `0040`, 20 T-cycles, 63 physical forwards. The unchanged
C step includes the handler jump, returns PC `2024`, and charges only 16
cycles. Its interrupt/handler boundary and peripheral timeline therefore
differ before image checking. This does not establish a host PPU defect or
repair the failed whole-game battle gate. Report SHA-256:
`9c8e3d020295565f2a5ca05c7d83a7175b9029054e54a52184ec14a546f2c688`.

An initial admission failure uses an old checkpoint without RAM metadata;
the corrected existing bank's 5,285 numeric tensors are byte-identical.
No re-emission, guest RAM edit, reference-clock adjustment or live-job change
is made. Next is comparison-only grouping to characterize the later divergence,
while precise SameBoy homebrew timing remains a separate check.
[Exact reference boundary and limits](docs/FRAME_PROOF.md#coarse-c-interrupt-boundary-in-prepared-battle-replay).

Comparison-only IRQ/handler grouping matches 508 C calls in both banks, then
DIV reads A=95 versus C A=94 at compiled record 510. Generated time is
4,276 T versus C 4,256 T; the unchanged interrupt's 20 uncharged cycles persist.
Every new retirement remains independently scalar/access checked. Grouped
report SHA-256:
`cadf0318c250c36da3f0596e9310424a6ce77149655c319b1ed5201cf979ec61`.
Frame-comparison reports now explicitly disclose the C interrupt timing limit.

A reference-only SameBoy screen replays all 441 original actions and 14,527
callback counts from deterministic post-firmware entry. It does not reach an
active battle; callback recipes cannot transfer silently between references.
No C result is injected into compiled execution. Screen report SHA-256:
`5103021cc0d158f127a8887aa57179d1e8549fc4f644b4df6c33365470c813ef`.
The next gate is a precise-reference preparation through ordinary controller
inputs. Existing compiled exports and long-running jobs remain preserved.

## Precise reference preparation foundation

The test-only SameBoy adapter now exposes read-only pending-EI/HALT, mapper,
raw PPU/DMA and serial metadata, plus a bounded copy of all 0..32 KiB cartridge
RAM. It does not step either CPU, alter mappings or set model state. Raw PPU
internal clocks are explicitly not host dot coordinates. This prepares strict
admission work without pretending a full peripheral restore exists.

An original guest writes first/last bytes in all four MBC3 RAM banks and then
disables RAM. The new observer retains exact storage, clocks and CPU state;
invalid capacity preserves an output canary. Empty/oversized storage and closed
references are checked. A test-only FF open-bus assumption is corrected against
the pinned source; reference behavior is unchanged. No commercial assets or
reference pixels enter Git or the compiled exports.
[API boundary and test scope](docs/SAMEBOY_REFERENCE.md#read-only-preparation-observations).

The final focused reference/serial/timer suite passes 19 cases in 30.95 s;
the two existing HALT-sampling/TIMA-IF expected failures remain explicit.
Ruff/formatting pass. Generated coefficients and production host timing rules
are unchanged; the precise-reference preparation/import gate remains open.

## Restricted precise-reference LCD-off handoff

The new `off_start` loader admits a declared LCD-off reset condition with complete
raw RAM/SRAM, settled CPU, inactive peripherals and released buttons. It retains
observed divider/window phase; it does not guess a running PPU clock or copy
source pixels. Actual continuation uses emitted CPU weights. The separate scalar
checker and SameBoy CPU never supply runtime CPU results.
[Admission contract and direct proof](docs/SAMEBOY_REFERENCE.md#restricted-lcd-off-preparation).

A direct physical full-memory original homebrew proof passes 11,748 records /
140,844 T and two completed frames. Six CPU register pairs, divider and clocks
match SameBoy at every record; every scalar result/access is checked. All
23,040 final pixels match both SameBoy and the coordinate formula. WRAM/SRAM
markers and complete numeric/host/CPU/phase disk continuation match. The two
initial cases pass in 512.82 s, including setup and independent checking; no
steady-state speed claim follows. Final loader/observer revision qualification
adds status/timer/interrupt comparisons and exact numeric tape accounting.

The broader focused selection has 25 passes and two unchanged expected failures
in 39.16 s, plus a stale schema-16 DMA test fixture failure. Removing its newer
window-phase field restores the intended DMA rejection; that surface passes in
2.18 s. Production snapshot and timing rules are unchanged.

Private ordinary-input reference preparation now reaches a genuine battle-entry
LCD-off boundary after an exact 22,358-callback source replay. Its reference-only
checkpoint contains no source pixels. Earlier bounded searches stop safely at
movement/dialogue/transition boundaries without importing state. The strict
capture SHA-256 is
`bdb8ccdd426bc4df56f714eade6bd3429d40e7ddc07b01ba620ac1106c1a42a5`.
This is preparation only, not commercial compiled equivalence or an M4 pass.
The next gate is exact recipe replay followed by compiled CPU/clock/frame
comparison from this admitted boundary. Existing compiled exports and protected
long-running jobs remain unchanged.

The first private compiled continuation now matches all 64 records / 780 T
against precise SameBoy and the separate scalar/access checker, after exact
replay of every source field. All 2,685 forwards are physical; zero frames
are complete. This closes only the initial commercial import/CPU boundary,
not M4 or a new screenshot gate. CPU trace SHA-256:
`496d2a9dd527eccdb8d525ddc8569f5acdb940abbadef43bbd8d807679680739`.

Final loader/observer qualification passes both cases in 523.62 s with
476,345 physical forwards and zero numeric replay. Every step additionally
checks status, timer and IF/IE against SameBoy; complete frame and disk equality
remain exact. Latest held-button/bank/checker negatives pass separately in
4.13 s. Ruff, formatting and diff checks pass. The longer private continuation
has checked 512 precise-reference records so far; no new frame/M4 claim follows.

## Precise prepared packet/DMA qualification

The original 32 KiB MBC3 full-memory guest now executes active per-T DMA in
both token and one-tap phase-packet weights. Each variant checks 400 records /
2,028 T, independent CPU/divider/clocks and all 160 OAM bytes. Canonical CPU,
phase, input and complete host states agree across protocols; pending-DMA disk
continuation is numerically exact. One test passes in 72.82 s; Ruff/format pass.
[Exact scope](docs/SAMEBOY_REFERENCE.md#prepared-packet-protocol-and-dma).

The separate 1 MiB commercial token continuation completes its 16,384-record
budget at 124,604 T, with all precise-reference/scalar/access comparisons exact.
All 658,042 forwards are physical; the first 64-record prefix is unchanged.
Zero frames are complete: this is still LCD-off loading. Report SHA-256:
`b6a775524c3fb7171bc5909d56b3e0aa027d5cf4ebe3d85227a5f1cafd4c219a`.
The next step retains this natural checkpoint while explicitly projecting exact
numeric state to the qualified packet/one-tap profile. Historical model bindings
must remain disclosed; no CPU/reference result is computed by projection.

## Exact HALT/IRQ comparison boundary

The private packet continuation reaches record 38,333 before a boundary-shape
mismatch: an emitted HALT4 returns before SameBoy's combined HALT4+IRQ20 call.
A fixed single-next-record audit matches every CPU/status/timer/IF/IE field and
raw clock at record 38,334 / T=230,820, without another C call or clock change.
No completed frame is claimed at that endpoint.

The new test-only comparator admits exactly that pair and requires an exact
endpoint; incomplete groups cannot qualify a checkpoint. Its original VBlank
guest passes 16,425 actual records / 65,772 T with one group. A separate timer
guest still rejects its known four-T gap. Two cases pass in 32.65 s; malformed
IRQ continuation is rejected without advancing C. Ruff/format pass. Production
CPU/peripheral timing is unchanged.
[Fixed grouping contract and evidence](docs/SAMEBOY_REFERENCE.md#fixed-halt-sample-and-irq-comparison-groups).

The stream resumes from the checked grouped endpoint with historical model
lineage retained, toward two complete frames. Each actual record remains
separately scalar/access checked; precise C checking uses the disclosed fixed
groups. The prior token checkpoint, divergent comparison evidence and successful
one-record audit remain private and retained.

## Compiled LCD power timing and precise replay qualification

The precise commercial stream reaches 88,764 independently checked records
before a LY-read mismatch at record 88,765 / T=450,136: A=8 versus independent
A=9, with all other observed CPU fields and clocks equal. The retained stream
has four completed host frames; the checked later frames are black transitions.
No new meaningful screenshot or whole-turn claim follows.

A new opt-in emitted rule advances pure LCDC power toggles by one T, matching
the pinned independent CPU's physical write conflict. It reads LCDC from its
own numeric storage and computes the condition and schedule in weights. Mixed
LCDC changes retain the old behavior and remain a disclosed limit. A new bank
restarts from the original precise LCD-off preparation; old banks/checkpoints
are unchanged. Bank SHA-256:
`50c692fba76d577cfe80cebe6a9ac1a8b84b21825f1776232742ef3a88bb3573`.

Original homebrew covers three LY-read alignments, an actual off/on restart,
exact numeric disk continuation and malformed declarations. Those checks plus
two existing metadata cases pass 7 cases in 31.80 s. Stock HF matches every fed
token of nine actual instructions against the native executor, including both
write slots and non-power cases: 1 case passes in 209.20 s. Separate access and
preparation rejection checks pass 6 cases in 3.87 s. Ruff/format/diff checks pass.

The precise HALT test now uses the tape's record driver; the earlier direct
instruction loop had bypassed replay qualification. Its coalesced case checks
16,425 records / 65,772 T with 165 physical and 98,460 replayed forwards. Eager
uses 101,832 physical forwards. CPU/clocks and scalar/access checks remain exact;
the known timer sampling gap is still rejected. Four cases pass in 35.53 s.
These counters and validation times are not a clean latency/FPS benchmark.

The commercial replay continues on the eager path through the former failure
point and toward a meaningful checked frame. Merged pretrained/int8 integration
remains qualified; continuous battle-turn and paired trade gates remain open.
[Exact power-edge and replay scope](docs/SAMEBOY_REFERENCE.md#compiled-lcd-power-edges).

## Exact first nonuniform precise battle-entry frame

The palette strobe profile fixes the one-pixel rendering fault without changing
CPU results or clocks. Full VRAM/WRAM/OAM/HRAM/ERAM already matched independent
replay; the fault was a palette-change edge at pixel (22,3). New full-memory
bank SHA-256:
`3c109141aab440a9d9a435f723bda0daa4b10d699c7be6670b5ebe8c617089ed`.

The commercial replay checks 95,819 actual CPU records / 516,260 T, with four
fixed HALT/IRQ groups. Every CPU/status/timer/IF/IE/clock and scalar/access
comparison passes. All five completed frames now match SameBoy. The first
nonuniform frame contains four shades; all 23,040 pixels match, SHA-256:
`ea0e91fa0e021fadc4ebdf64dbda5c4775908a1ebf4b765fc4bb53a1f54aa311`.
It is a battle-entry transition with an empty text box and an entering trainer;
no whole-turn, evolution or uninterrupted-boot claim follows from this run.

The standalone profile uses 290,776 physical and 390,402 literal numeric replay
forwards. There is no runtime reference CPU/pixel feedback. Validation elapsed
241.0935 s includes all checkers and checkpoint writes; it is not a speedup
measurement against the earlier differently configured run.

Original raster guests each check 34,181 records and two complete frames,
physical palette write clocks, a pixel formula and exact numeric disk
continuation. Four non-HF cases pass in 15.80 s. Stock HF and two guard cases
pass in 72.82 s, including both emitted store slots. Twelve separate rejection
cases pass in 18.01 s. Ruff/format/diff checks pass. The new palette profile
rejects linked scheduling until separately qualified; existing paired work
continues on its retained profile.

Next: export the checked transition privately, continue toward a clearer
battle frame/whole turn, and compare the same original full-memory raster
workloads with setup and steady execution measured separately. Independent
checking belongs outside benchmark timing; existing merged/int8 proof remains
qualified. [Palette protocol and exact scope](docs/SAMEBOY_REFERENCE.md#compiled-dmg-palette-strobes).

## Precise battle-entry continuation and private export

The same palette bank resumes its immutable five-frame snapshot and checks
52,346 additional actual records. The cumulative boundary is 148,165 records /
1,007,824 T. Every CPU/status/timer/IF/IE/raw-clock comparison and separate
scalar/access comparison remains exact. All seven new completed frames match
SameBoy, so all twelve completed frames in this stream are checked. The four
historical fixed HALT/IRQ groups remain unchanged. No reference CPU or pixel
result feeds execution.

The later frame shows trainers entering from both sides and an empty text box.
Its 23,040-pixel SHA-256 is
`510b559cca94fae68419068c7485a383218c8aec4a3a562d79e64ef6d54b97c3`.
The private `latest-compiled-battle.png` and adjacent JSON now identify this
checkpoint, original reference preparation and all 27 checked runtime sources.
The existing meaningful post-evolution `latest-compiled.png` stays retained.
This remains a prepared battle-entry transition, not a complete battle turn.

The new interval uses 49,343 physical and 449,241 literal numeric replay
forwards. Validation elapsed 521.537153 s includes checks and snapshot writes
under existing local contention; it is not an isolated performance result.
Private report SHA-256:
`32151b38578dce4e0b8d6c87b7aa7c445f99eba8790b549f61f04d5de961fe96`.
Snapshot SHA-256:
`6023a978aa13c7b0eaf165628d82673be43b7f568759c2c11534be2f4f17b6b7`.

The next bounded continuation retains this source snapshot and checks toward
frame 60, without changing guest data. An isolated original-homebrew benchmark
is separately comparing the same full-memory programs, with setup and precise
checking outside steady execution. Merged Qwen/int8 integration remains
qualified; whole-turn, continuous boot and paired trade qualification remain
open.

## Isolated full-memory precise runtime comparison

Eight matched original 1 MiB raster runs pass 273,448 actual records and sixteen
full-frame comparisons against pinned SameBoy, scalar/access replay and a pixel
formula. Per-program ABBA repeats preserve CPU/phase/full host identity, plus
complete repeated numeric state within each delivery profile. Setup, reference
preparation and independent checking are separately measured.

Mean steady wall falls from 133.446791 to 6.663933 s for delay16 and 134.322076
to 6.683278 s for delay18: 20.0252x and 20.0982x, respectively, about 95% less
time on these fixed homebrew workloads. Both use the same full-memory FP32
power/palette bank. Literal numeric replay and HALT IO coalescing preserve every
CPU record; they do not calculate guest instructions in the host. No commercial
FPS or learned-model latency claim follows.

A separate 1,024-record native kernel profile checks both variants exactly;
physical forwards fall from 6,399 to 150. The benchmark runs on one task-owned
8-vCPU CPU-only lease, with one torch/BLAS thread. Peak process RSS across all
runs/setup is 3,006,038,016 bytes. All fifteen recorded source hashes match.
The shared raster/continuation regression passes 4 cases in 20.46 s; Ruff,
format and diff checks pass. Stock-HF timing-profile qualification is retained.
[Exact samples, setup, counters, hashes and reproduction](docs/PERFORMANCE.md#precise-palette-workload-eager-versus-numeric-replay).

The later private commercial stream has passed frame14 without a CPU/clock or
pixel divergence and continues on the retained source. Whole-turn and paired
trade gates remain open; merged/int8 integration remains qualified.

## Independent battle-state snapshot audit

The immutable twelve-frame compiled snapshot also passes a read-only complete
physical RAM audit against ordinary-input replay of pinned SameBoy. All 49,439
bytes across VRAM, WRAM, OAM, HRAM and cartridge RAM match. CPU registers, visible
timer/interrupt state, raw clocks and all 23,040 last-frame pixels agree. Thirteen
build-symbol observations agree, including battle type, opponent, menu/text
state and both battle-mon HP/species/level fields. They confirm trainer battle
entry; battle-mon slots are still uninitialized, so no completed turn is claimed.

This audit executes only the independent checker against the retained actual
compiled snapshot; it writes no runtime state and feeds no values to the ongoing
execution. Private audit SHA-256:
`f2d6f83adc6bce4c723128c96a2f5adb588f6b3426c72faaf326b832b0c99a7e`.

The isolated performance lease is released; exact-ID status reports released,
no host and not ready. Per-lease pricing is unavailable because the broker's
quote preview is disabled; custody/elapsed evidence and that exact pricing
limitation remain in the private receipt. No paid capacity remains owned by
this benchmark. The battle continuation has independently checked frame21 and
continues toward its current natural budget.

## Timer conflict coverage in prepared packet weights

The new six-alignment TIMA/TMA matrix covers LDH and fast LD (C),A stores plus
immediate readback. Twenty-three original programs match independent CPU,
timer/IF/IE, raw clocks, physical write clocks and scalar/access checks. One
explicit negative verifies the already documented SameBoy cancelled-reload IF
discrepancy without normalization or a production timing change. Pending-overflow
disk continuation preserves exact numeric state/position, host and all traces.
All 24 cases pass in 17.06 s; Ruff/format/diff checks pass.
[Exact positive and negative scope](docs/SAMEBOY_REFERENCE.md#prepared-timer-write-conflict-matrix).

The commercial continuation has checked frame29 with no CPU/clock or pixel
divergence. A newer private battle export uses an immutable fully checked
periodic boundary, preserving the meaningful post-evolution export. Execution
continues toward its current natural budget; whole-turn qualification is open.

## Resumable independent button session

The new checked session keeps ordinary action deadlines, input offsets and the
fixed HALT/IRQ comparison boundary together. A restored pending action supplies
no repeated press or wake. Both scalar/access and independent CPU/raw-clock
checks remain mandatory; each new full frame is independently compared. Failed
validation prevents further execution through that session.

The original button-polling test checks 52,620 actual records in its first stream
and 52,556 more after a record64 disk restore in its second. Both compare three
full frames and finish press/release with identical numeric, host and all trace
state. Three cases pass in 13.91 s, including strict negative clock and default
mechanical-bounce cases. Ruff/format/diff checks pass. The positive input proof
explicitly selects SameBoy's public no-bounce option to match the host's ideal
digital button contract; no CPU state, clock or IRQ is normalized.
[Input policy, save boundary and exact scope](docs/SAMEBOY_REFERENCE.md#checked-ordinary-button-sessions).

The protected commercial stream has checked frame51 without a CPU/clock or pixel
divergence. A separate private reference-only recipe reaches the battle menu
after both sides act and lose HP. It remains planning evidence, not a compiled
whole-turn claim. Continue the current compiled run to its natural boundary,
then apply the checked ordinary inputs; existing merged/int8 proof is qualified.

## Precise sixty-frame battle prefix

The retained frame12 source completes another 359,133 actual checked records.
The cumulative boundary is 507,298 records / 4,378,580 T. All CPU/status/timer/
IF/IE/raw clocks and separate scalar/access checks agree. Each of the 48 new
completed frames matches all 23,040 SameBoy pixels, bringing the precise stream
to sixty checked frames. The four historical fixed HALT/IRQ groups are unchanged;
there are no new combined groups in this interval. All 27 runtime sources still
match the source recorded when execution began.

The new interval uses 2,562,566 physical and 858,797 literal numeric replay
forwards. Its 3,101.087327 s validation elapsed includes per-record checks and
periodic full snapshot writes under existing local contention. This is not a
steady performance benchmark or game-FPS measurement.

Private report SHA-256:
`e0fe43aace39bff2e762c5ec9833fbac3ac7ec2f571594e1172e38e1caf2b468`.
Immutable numeric snapshot SHA-256:
`6564e3dc08a3f32af59b8428913ff7dc2e5e021d6897de3e0f0ce539ed9d67d9`.
CPU trace SHA-256:
`1b270c25e0a4751a6a790899ff2ade19c081b30bd7aa260241917db59e3a4ec9`.
Phase trace SHA-256:
`eb160c7b49dc40998ed4c745b7b11379aa4aca2f6a4ae07d3152108fb420ef27`.

The private battle PNG/JSON now bind this immutable source and depict two
trainers passing through the entrance animation above an empty text box. The
existing meaningful post-evolution export remains retained. This is still a
prepared battle prefix, not a completed turn or uninterrupted boot.

The next driver resumes these exact numeric bits, enables lossless chunked trace
storage and checks the ordinary button recipe toward a full turn. Its independent
reference reproduces the original preparation first; only future controller
edges select the declared ideal digital input policy. No guest state is edited.
Every new record and completed frame must pass the same strict comparisons.

Publication of status-only commit `7a3ac5fb4fe7a3290fbcf9f36de86b21cb4d78c7`
fails after the trusted original-machine publisher fetches that exact main.
Its Git push returns exit128; the wrapper reports `CalledProcessError` without
the captured Git stderr, so an authentication or network cause is not established.
The local commit is retained. The last independently verified published SHA is
`3c071fb92dc6412210c42a5fdbbeaaf7bf406d61`. Independent implementation and the
strict battle continuation proceed; no authentication repair is attempted.

## Opt-in controller row settling

The disclosed host controller now has an opt-in DMG-B row-settling profile.
It retains requested and physical row latches plus the 12/24-T deadline,
including a second write during a pending transition. The pinned SameBoy
Expat adaptation is attributed. CPU coefficients and the already loaded
commercial worker are unchanged; legacy timing remains the default.

Eighty-four original emitted-weight row-transition/overwrite programs match
strict independent CPU/status/timer/IF/IE/raw clocks, scalar/access checks and
physical JOYP write clocks. Pending-switch disk continuation preserves every
numeric bit, position and all host/input/phase/CPU state. A strict negative
rejects the legacy fast read's EF80/EE80 AF discrepancy at the same clock.
Schema22 rejects invalid settling latches and keeps schema21 legacy defaults.
Constructor guards reject incompatible timing or unqualified RAM starts.

The final peripheral regression set passes 191 cases with three existing
expected end-of-M serial-clock failures in 266.47 s. A further five targeted
cases pass in 56.93 s, including both profiles through the three-frame ordinary
button/IRQ/save session: 52,620 original and 52,556 resumed actual records per
profile, with every completed frame independently equal. These are functional
test costs. Ruff/format/diff checks pass. [Exact contract and limits](docs/SAMEBOY_REFERENCE.md#dmg-joyp-row-settling).

The protected whole-turn continuation has independently checked frame78 and
638,370 records at its latest saved boundary. It still uses its original source
runtime, with no hot patch or guest state edit. Whole-turn acceptance remains
open; the verified merged/int8 and isolated homebrew benchmark gates stay closed.

Publication of tested controller checkpoint
`433ad5f7c7efe746093d8c8d028abc8f99f270b2` hits the same publisher failure:
the original machine fetches that exact main, then its GitHub push returns
exit128. The wrapper again omits captured Git stderr. The local commit is
retained; the last verified remote remains `3c071fb92dc6412210c42a5fdbbeaaf7bf406d61`.
No credential or system configuration change is attempted. Independent work
and the already running strict battle proof continue.

## Divider-driven paired serial transport

The phased schedulers now admit an opt-in paired divider cable. Generated
DIV/SC stores and DIV bit7 falling edges drive the existing serial latches;
only bits and peripheral events cross peers. The internal sender retains its
output line across an SB overwrite. The synchronized write path drains both
endpoints before either commits, including an opposite-peer edge. No CPU
coefficient or guest opcode execution moves to the host. The fixed512-T
profile stays the default; existing loaded workers are unchanged.

Twenty focused cases pass in403.34 s: eight independent four-T alignment/master
checks, eight actual paired packet streams, actual stock-HF/native agreement,
two native token cross-peer cases and snapshot/admission guards. The prepared
streams check15,944 original CPU records, all SB/SC/count and raw-clock
boundaries, then verify numeric/host/all-trace disk continuation after bit3.
The stock case checks29 retirements per CPU in each backend through one
write-induced edge and guest received-byte readback at T336. A further125
regressions pass with three existing expected failures in220.27 s. Ruff/format/
diff checks pass. These functional costs are not latency measurements.
[Exact sampling, state and independent-reference limits](docs/PHASED_LINK.md#opt-in-divider-cable).

Schema23 stores the serial output latch. An older disconnected divider source
with an unknown active output stays usable standalone and is rejected for
linking. Mixed profiles, dual masters and incompatible saved latch/clock state
fail closed. Legacy instruction-start schedulers still reject divider timing.
This is original homebrew coverage, without a new commercial trade or linked
PPU claim. The next independent gate uses the retained full-memory coefficient
bank; neither live commercial continuation changes profiles.

A newer private battle export binds the immutable1,162,658-record / T8,429,664
boundary, with every one of117 completed frames independently equal. Its source
is the actual loaded `52c5d6e80b73f8ef573069ad25a4971b79a84859` runtime, verified
against all33 recorded file hashes. The frame shows both trainers above an
empty text box. PNG SHA-256:
`22e3c0cf6106a7a61dd541303992961b7623b65c93bb5cf1e8827dcdf9fef0e8`.
Snapshot SHA-256:
`0ef113348adc98c4468017ec39ab6bdcd89ef3e74bb0c85796cfc924aa03e333`.
The meaningful post-evolution export remains retained. The stream continues
toward a whole turn; frame123 has also passed. A new provided-browser attempt
still returns host unavailable, so the retained merged/int8 HTML visual QA is
not claimed. Its existing programmatic navigation and inference proofs stand.

Publishing tested serial checkpoint
`c597ab6a7335aaf91c25868ee84ebda117ebaa02` again fetches the exact commit on the
trusted original machine, then fails in its GitHub push with exit128 and no
underlying Git stderr. The local checkpoint is retained; the last verified
remote SHA remains `3c071fb92dc6412210c42a5fdbbeaaf7bf406d61`. Independent
engineering continues without authentication or system changes.

## Full-memory divider cable qualification

Both master orientations now pass through the retained full-memory start-of-M,
split-bus power/packet one-tap bank. Each original1 MiB MBC3 homebrew includes
all388 DMG/cartridge RAM pages and overwrites SB during transfer, exercising
the retained data-line latch. The two streams check4,048 original CPU records
and reach8 cable edges each at T4080. Independent CPU/status/timer/IF/IE/raw
clocks, SB/SC/count and separate scalar/access checks pass. Another2,560 actual
retirements restore the bit3 disk sources and preserve every numeric bit,
position, host, scheduler and complete CPU/input/phase traces.

Both cases pass in40.67 s, with42.464572 s for the complete proof wrapper.
All36 runtime/test file hashes remain unchanged. These functional costs include
setup, independent checking and snapshot writes under local contention; they
are not a performance comparison. Private proof report SHA-256:
`b63563dce587bfd330f194b1b5238d5ec5e270d8cec2c53e41bcc31a73409df3`.
[Bank hash, optional reproduction and exact limits](docs/PHASED_LINK.md#full-memory-divider-qualification).
The shared test refactor also passes eight32 KiB cases in33.00 s with the two
optional cases skipped when no bank is explicitly provided. Ruff/format/diff
checks pass. LCD-off serial coverage establishes no new linked PPU image,
commercial trade or learned behavior. Existing live continuations remain on
their original loaded profiles; the battle stream's saved boundary reaches
124 exact frames and1,228,194 records, with its second release action active.

The trusted publisher fetches full-memory checkpoint
`a4f4c9a2c327b0350c2983fa3e0cd1de52995107`, then its GitHub push again returns
exit128 without underlying stderr. The local commit is retained. The last
verified remote remains `3c071fb92dc6412210c42a5fdbbeaaf7bf406d61`; no
authentication or system configuration change is attempted.

## Finite release evidence handoff

The owner's November 2 release scope supersedes open-ended hardware/gameplay
extension. The tested implementation is sufficient for an honest first technical
release with explicit limits. Article writing and technical design have a
separate owner; this worker supplies evidence only. No new gameplay campaigns,
broad optimizations or paid leases are started.

The in-progress linked palette-conflict scheduler patch is retained privately
as an unqualified, reapplicable diff against tested checkpoint `a4f4c9a`.
Its two source files are restored byte-for-byte to that tested checkpoint.
Production linked schedulers still reject the palette-conflict profile; the
standalone qualified raster proof is unchanged. This is a checkpoint of unfinished
work, not a new linked PPU result. Existing battle and paired workers, loaded
profiles and safe checkpoints remain untouched.

The private release manifest binds the prepared battle frame117, independently
checked post-firmware title, meaningful merged post-evolution image and original
merged/homebrew proofs to their own reports, hashes, runtime sources and limits.
The battle continuation's newer saved frame186 boundary is progress evidence,
not a completed menu-selected turn. Full turns, compiled trade, hardware firmware
and real-time play are backlog. ROM availability is not a blocker.

Actual native profiles already contain per-layer projection call/cache/change
counts and matrix timings plus aggregate normalization/convolution/DeltaNet
timings. They do not contain per-layer activation vectors or learned causal
attribution. A source-line handoff identifies the narrow optional trace boundary;
no new telemetry is implemented. Provided-browser visual QA remains unavailable;
the existing original-homebrew offline replay has programmatic navigation checks.

The README's closing generic boot limitation now distinguishes the verified
post-firmware title from unqualified hardware firmware and general compatibility.
The tested local checkpoints after `3c071fb` remain unpublished because the
trusted publisher's push returns exit128 without exposing underlying Git stderr.
This is the remaining checkpoint-delivery blocker, not evidence that another
gameplay campaign is required for release.

The release checkpoint passes the two targeted palette admission/constructor
tests in1.81 s. Its source rollback is byte-exact and the retained private diff
passes forward reapplication checking. All three selected actual merged-homebrew
reports pass source-commit and retained image/formula admission, and the three
commercial image receipts still match their exact saved numeric snapshot hashes.
These checks validate retained evidence; they add no gameplay or performance claim.

## Strict battle failure traced to sound-register read-back

The strict SameBoy battle continuation did not stop at the 117 frames reported
earlier. Its retained state reaches frame 393 with 3,521,954 records, every
record and completed frame independently equal. It then fails at record
3,579,941, after frame 398:
`independent CPU/clock mismatch: {'af': (52224, 65280)}` at equal raw clocks.
A read-only diagnostic rerun from the retained frame-393 state reproduces this
exactly. The record is `ld a,[hl]` at bank 8 5FDE with HL = FF11: the music
engine reads NR11. The host had left the written byte CC in place; a DMG and
SameBoy return FF because the low six bits cannot be read back. Emitted CPU
arithmetic is not at fault, and the opt-in JOYP row-settling profile is
unrelated to this failure.

The new opt-in host profile `audio_registers="dmg"` returns the DMG read-back
for FF10–FF26 as logged `io-feedback` inputs. CPU coefficients are unchanged,
legacy remains the default, and peripheral snapshots move to schema 24.
[Contract, table and limits](docs/DMG_IO.md#sound-register-read-back).

`tests/test_audio_readback.py` passes 7 cases in 7.23 s: host table, power-off
clearing and logged corrections; schema 24 admission and legacy defaults;
constructor guards; an original guest that writes and reads every register
through actual emitted weights under strict SameBoy and scalar/access checks,
both created with the profile and adopted between records; and the same guest
under the legacy profile as a strict negative. Ruff passes on the changed
files; `peripherals.py` and `machine.py` were already outside `ruff format`.

A scratch copy of the strict battle driver, changed only to write outside the
handoff directory and to call `SameBoySession.adopt_audio_readback()`, resumes
the retained frame-393 state with this code. It passes the former failure
point. Its further progress is recorded with the pull request, not here. The
retained handoff files are not modified.

Still open: sound synthesis, NR52 channel status and wave-RAM access rules are
not modelled, and a guest that depends on them fails closed under strict
checking. The earlier whole-game C comparison of the observed-return battle
(RNG/move choice, 682 pixels) is a separate, undiagnosed difference. Whole-turn
acceptance remained open until the strict continuation completed its script;
the next section records that.

## Strict battle continuation completes its script

The scratch copy of the strict battle driver described above ran to the end of
its 28-action plan on 18 November 2026. It resumed the retained frame-393 state
(3,521,954 records), adopted `audio_registers="dmg"` between records, and
stopped with status `checked_bounded_continuation` and `action_script_complete`
true:

| | |
|---|---|
| Completed frames | 1,272 |
| T-cycles | 89,490,064 |
| Records checked by the scalar reference | 13,520,814 |
| Records checked independently against SameBoy | 13,520,814 |
| Frames compared in this continuation | 879 (frames 394 to 1,272), 123 distinct images |
| Frames with compiled SHA-256 equal to SameBoy's and all pixels equal | 879 of 879 |
| Frames checked in the retained state before it | 393 |
| Completed actions | 28 of 28 |
| Physical forwards | 38,285,220, of which 37,862,843 exact numeric replay |
| Validation wall time | 21,769 s on one shared Apple M5 laptop |

No mismatch, error or failure record was written. The final frame is
`c149ab6afc90428dec76563993a1dd12731debdad910afee07ceffbe11b08374`, the compiled
snapshot `130f2be4b21b2b1f5864d6927622580e5e4eab75bf76795b227eb374f2c01e7f`, the
CPU trace `44516354830b61e09350f43e520399b295a82ea4dbec0a8d7514cb62da71d769`.

The run's record lists 33 runtime source files by SHA-256. All 33 equal the
files at 59b5666 and at 5eae1c4. Four differ from 0a57738, the four files that
59b5666 changed. The record's `source_commit` field still names 0a57738 because
it is carried over from the retained state.

Limits:

- One run. It was not repeated.
- The wall time is from a checked, instrumented run on a machine doing other
  work. It is not a speed or frame-rate figure.
- The driver is a scratch copy that writes outside the handoff directory. It is
  not in this repository, and neither are its result files. The retained
  handoff files were not modified.
- The source is the disclosed reference-prepared LCD-off state, not an
  uninterrupted boot. PPU, DMA, timer, joypad and serial remain host code.
- Frames 1 to 393 were checked under the legacy sound profile in the retained
  state. The profile was adopted at the resume point, before the first read
  that the legacy profile answers wrongly.
- This covers one scripted battle turn with fixed inputs. Sound synthesis, NR52
  channel status and wave-RAM access rules are still not modelled.
- The earlier observed-return battle and its failed whole-game C comparison
  (RNG/move choice, 682 pixels) are unchanged and still undiagnosed.

## README presentation refresh — 2 December 2026

The README now introduces the project before the technical proof inventory,
links the implementation guides, and labels the companion article as
forthcoming. The cover reuses the article illustration with its display
replaced by original homebrew output. The replay still and recorded homebrew
frame are separately captioned; no commercial game image is added.

This is a documentation-only change. Existing runtime results above are not
rerun or extended by it. GitHub Markdown rendering was checked at 390 px and
1200 px with all three images loaded and no horizontal page overflow; all 20
local document/image links resolve. Independent documentation review found no
material factual issues. Native GitHub page rendering remains unverified until
publication.

### README visual corrections

The README now uses the original 13.5-second looping guided-action GIF, with a
static fallback link and explicit retimed-playback caption. The original
homebrew frame is presented with a border and a magnified sprite detail; its
mostly white output is intentional and its source pixels are unchanged. The
cover's screen overlay now follows the original display edges without the
previous right-edge step. Local GitHub Markdown renders at 390 and 1200 px
load all three figures without overflow; sampled GIF frames differ, confirming
animation in Chromium. These are presentation checks, not new runtime proofs.

### In-game README example — 2 December 2026

At Vincent's request, the README replaces the test-sprite panel with Pokémon
Red's first rival battle and uses the final battle frame in the illustrated
cover. The gameplay-only GIF follows the existing article animation's retimed
270-frame sequence. It uses independent SameBoy replay images whose shade-byte
hashes match the compiled run; all 1,272 hashes were rechecked for this export.
The final frame hash is the one recorded in the strict battle result above.
Captions disclose the reference-prepared start, scripted inputs, host graphics,
image provenance and retimed playback. This adds no new runtime result.

### Rights-focused README review — 2 December 2026

The README now retains one contextual battle screenshot, not the battle GIF.
The illustrated cover contains original processor diagrams instead of game
content or a Qwen badge. Captions separate technical verification from rights
to distribute imagery and avoid claims of autonomous gameplay.

The review covered all 308 baseline tracked files, all 1,640 distinct reachable
blobs across 282 commits, and hosted release/artifact metadata. No tracked ROM,
save, model checkpoint, LFS pointer or common credential-pattern match was found.
Historical battle images remain reachable in Git. No history was rewritten.
The repository was private, with no releases, tags or Actions artifacts, when checked.

The original-code licence is still undecided. Third-party notices are retained,
including a packaged copy of the SameBoy notice. Combined model exports need
licence/notice sidecars before redistribution. This is a bounded rights and
distribution review, not a legal opinion or a complete security audit.

### MIT licence and boot-style cover — 2 December 2026

Vincent selected MIT for original source, homebrew fixtures and documentation,
while retaining upstream obligations. The root LICENSE and package metadata now
record MIT. THIRD_PARTY_NOTICES.md maps included Qwenputer, SameBoy, Peanut-GB
and Mooneye material to its retained notices. The wheel carries all eight
specified licence/notice files; their bytes were checked against the sources.

The exact pinned Qwen3.5-0.8B licence was rechecked upstream: Apache-2.0,
copyright 2026 Alibaba Cloud, with no separate NOTICE file in that revision.
Its complete licence is retained. No weights are distributed. Combined exports
are still tensor files, not release-ready distributions: they require the
licence, retained attribution and prominent modification disclosures described
in docs/RIGHTS.md. MIT does not relicense the learned weights or trademarks.

The README cover retains the existing Qwen badge and replaces the display with
an original dark QWEN / SM83 boot-style design, using generic monospace text.
It is concept art, not authentic firmware or a captured execution result. The
single contextual gameplay still remains separate. Git history is unchanged
at the owner's request; this does not clear historical third-party imagery.

GitHub-generated Markdown was checked at 390 px and 1200 px: three images load,
no horizontal overflow or page errors, and the guided-action GIF animates.
Package build, licence-byte checks, lockfile check and local document-link
checks pass. No execution code changed or runtime proofs were rerun.


### QWENBOY concept cover — 2 December 2026

At Vincent's request, the README now uses the approved green QWENBOY concept
illustration with two original robot characters and the Qwen badge. The cover
contains no Ash, Pokémon characters or GAME FREAK credit. It is not a gameplay
capture; the separate contextual verification still is unchanged.

The 2048 × 1152 source PNG (5,131,672 bytes) was resized to 1600 × 900 and
encoded as a 581,956-byte WebP (88.7% smaller). The previous cover PNG is
removed from the current tree, not from Git history. Image decoding, dimensions
and local document-link checks pass. No execution code changed or runtime
proofs were rerun. MIT and third-party notices remain scoped as documented;
this visual change is not legal clearance.

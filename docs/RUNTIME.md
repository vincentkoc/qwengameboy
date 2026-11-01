# Standalone runtime and host boundary

The CPU executes emitted Qwen3.5 coefficients. `Machine` reads generated fields,
not opcodes. ROM, registers, mapper state, guest RAM, VRAM and OAM are recurrent.
The host owns deterministic clocks, PPU rendering, controller inputs and the
serial cable. Its mirror receives generated writes; peripheral feedback is
logged and injected into recurrent memory before the next CPU instruction.

The native CPU's sparse output head can select its exact greedy token using
coefficient interval bounds. It prunes only provably losing rows, evaluates
eligible leaves in their original COO order, and preserves tie/nonfinite
rejection. Wide, nonfinite or extreme cases retain the full projection path.
This changes numeric logit selection, with no guest opcode/address dispatch or
CPU rule in the backend. The bounded path does not materialize a full logit
vector; its old projection cache is marked invalid. Coefficients, recurrent
state and snapshot schemas remain unchanged. See [measured qualification](PERFORMANCE.md#conservative-coefficient-bounds-for-exact-greedy-output).

An [opt-in vector-feedback experiment](VECTOR_FEEDBACK.md) emits an entire next
embedding and trace readout through two additional frozen projections. It uses
an explicit custom scheduler and requires compiled fetch/read/write phases.
The default token route and retained merged pretrained bundle do not select it.

## Checkpoints and bounded runs

```sh
uv sync --frozen --python 3.13
uv run python -m qwengameboy compile \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/cpu.safetensors
uv run python -m qwengameboy run \
  --checkpoint checkpoints/cpu.safetensors --rom /path/to/owner-cartridge.gb \
  --instructions 100
```

Create the output parent directory first. Compile refuses an existing output.
The sparse `.safetensors` file contains numeric matrices, config and declarative
ROM table locations. Loading it requires no graph compilation, executable Python
payload or opcode interpreter. This sparse format is **not** a stock HF model
directory. The smaller stock HF fidelity tests remain separate.

The ROM must exactly match the compiled capacity. These commands do not download
ROMs. Reset is PC=0, zero CPU/RAM, ROM bank 1, LCD off and no boot ROM; this is a
homebrew harness, not a supplied DMG boot ROM or post-boot Pokémon recipe. Python
callers can supply explicit initial registers and memory. Do not interpret an
instruction budget ending, HALT idle commits or a static render as successful
commercial-game boot. CLI continues HALT idle steps and stops on STOP or budget.
It reports measured time, counters and completed frame hashes; no FPS estimate
is inferred. Audio, CGB and MBC3 RTC are unsupported.

```python
from qwengameboy import checkpoint

checkpoint.save_snapshot(machine.snapshot(), "private-resume.safetensors")
machine.restore(checkpoint.load_snapshot("private-resume.safetensors"))
```

Snapshots include every recurrent matrix, convolution history, pending greedy
token, partial decoder record, mapper state, ROM image, host mirrors/clocks,
timer/DMA/serial phase and input/commit logs. They can contain cartridge assets
and must stay private. Restore requires matching emitted coefficients. Numeric
snapshot files do not use pickle. A tested disk round-trip restores execution
and the complete host state exactly.

## Verified host integration

- Original tile-writing ROM: 55 compiled instructions, 452 T-cycles, exact
  independent CPU comparison and expected 160x144 alternating shade-1/shade-2
  pixel formula. Mid-record replay reproduces commits and pixels. This checks a
  static rendered image before VBlank, not a full-frame throughput benchmark.
- Timer ROM: guest configures TIMA/TMA/TAC, enables interrupts, enters HALT and
  executes its timer ISR. Reload/interrupt is exactly T-cycle 132; generated CPU
  stack/acknowledge/ISR state matches the independent reference. ISR stores 42h.
- DMA ROM: guest starts a WRAM-to-OAM transfer from HRAM and continues executing
  HRAM code. Expected 160-byte pattern, completion and snapshot replay pass.
  Reduced configurations reject missing source or destination memory pages.
- Link ROM pair: two separate model caches send 5Ah and 3Ch, poll SC in compiled
  code, store the received byte in their own WRAM, then STOP. Only cable bits
  cross instances. Every CPU commit matches an independent reference receiving
  the same explicit peripheral events. Eight edges at 512 T-cycles each complete
  at cycle 4,124 (start cycle 28). Both instances stop at cycle 4,196.

The link run measured 184.1293 seconds, 394 instructions per instance and 22,852
combined generated tokens. Combined little-endian uint16 trace SHA-256:
`156b7accb728a26e547918f779e322c42bc197d5685c227d3f383bff747368ab`.
`PairedMachines` explicitly requires equal-duration instruction streams; unequal
cycles are rejected. This is a bounded synchronous link fixture, not a Pokémon trade.

`LinkedMachines` separately advances a common T-cycle clock to the next emitted
instruction boundary, keeping each CPU duration and pending peripheral interval
independent. An asymmetric fixture delays the internal-clock peer by three NOPs:
397 versus 394 instructions, completion at cycle 4,136, final common clock 4,208.
Both CPU streams match their independent references. A disk snapshot after seven
cable edges, while an instruction is in flight, resumes with identical commits,
input events, host state and counters. The run including tail replay measured
176.7962 seconds. Snapshots retain both caches, remaining cycles, pending fields
and cable phase/counters. STOP ends that peer in this bounded scheduler; HALT
continues timed idle commits. General hardware timing limits below still apply.

## Historical timing limits at the first runtime checkpoint

CPU writes are observed before advancing the entire instruction T-cycle count.
Peripheral events with equal timestamps retain emission order. Interrupts are
sampled at the next instruction boundary. PPU modes use fixed 80/172/204 dots,
456 dots per line and 154 lines. Rendering reads a static VRAM/OAM mirror;
variable pixel-FIFO stalls, mid-scanline effects and window timing are unqualified.
DMA copies one byte per four T-cycles; CPU bus blocking is not implemented, so
the integration fixture deliberately executes from HRAM. No idle skipping is
implemented. These limits prevent a complete hardware-compatibility claim.

## Current demonstration wording

“QwenGameBoy compiles the SM83 directly into Qwen3.5-compatible weights. Actual
emitted tensors execute homebrew, banked recurrent memory, serial tests and
bounded reference-prepared Pokémon intervals, with independent trace checks.
Rendering and peripheral timing are host-side. A separate pretrained Qwen issues
buttons from text observations. Continuous cartridge boot, full battles and
authentic trade remain unverified.”

This is a private project description, not a public posting instruction.

## Current peripheral and controller increment

See [full-frame proof](FRAME_PROOF.md) for current progressive pixel timing,
compiled DMA/PPU access gates and machine-cycle write scheduling. `Machine` now
defaults to native tensor arithmetic; pass `backend=Executor` from
`numpy_backend` for the older generic implementation. Snapshot schema version 4
retains pipeline state and rejects incompatible older whole-machine snapshots.
The text-only pretrained controller bridge is documented in `PLAYER.md`.

The optional [compiled data-read phases](READ_TIMING.md) advance timer/PPU/DMA
before the actual in-model load. Legacy boundary and final-write timing remain
available; the current read/fetch and write-permission limits are explicit there.

## Exact shared projection prefixes

The native output projection may share identical addition prefixes across its
rows. Setup builds a coefficient trie in stable COO row order. Every node
performs the same double multiplication/addition as the original row; bf16
rounding still occurs only at the final row value. Empty rows retain +0.
Selection depends only on coefficient sharing, with ordinary sparse evaluation
retained when fewer than one quarter of terms would be eliminated. No guest
instruction, address or token meaning selects this arithmetic path.

Prefix sums are derived operator caches. Reset/restore rebuild them, and
in-place numeric replay invalidates the projection before its next use.
Authoritative convolution/recurrent snapshots and emitted coefficients retain
their existing format. Measurements and qualification are in
[the performance report](PERFORMANCE.md).


Private full-machine snapshots write the `qwengameboy.snapshot.v5` container.
Rectangular integer trace tables and long integer vectors use losslessly
compressed little-endian int64 payloads when smaller, otherwise raw int64 tensors;
container, row types and compressed shapes remain explicit. Remaining tree metadata is compressed
JSON in a uint8 tensor, keeping it outside safetensors' bounded header. This
prevents long checked runs from failing at the header-size ceiling. No CPU state,
trace value or numeric model bit is discarded. Sparse coefficient checkpoints
and the inner machine/peripheral schemas are unchanged. The loader still accepts
legacy `qwengameboy.snapshot.v1`, `.v2`, `.v3` and `.v4` files; older readers
reject v5. Long
event/input-token sequences also use lossless compressed binary storage with
explicit source strings and container flags; see BOOT_PROOF.md.

Native arithmetic also reuses exact gated-delta decay operands and omits sigmoid
outputs for heads with zero output support. A derived per-key-head support cache
avoids rescanning unchanged query/key vectors; convolution writes invalidate it.
Reset, restore and in-place numeric rebinding rebuild these caches. They contain
no guest opcode, address or architectural rule, and are excluded from durable
numeric state. Complete recurrent/history bytes and generated traces remain the
qualification contract. Measurements and stock-HF checks are recorded separately
in [performance evidence](PERFORMANCE.md).


Snapshot/restore copies now reuse only structurally immutable input/commit rows:
plain scalar atoms, tuples of immutable values and frozen Events containing only
plain scalar atoms. Outer lists remain separate. Nonstandard mutable entries
still use ordinary deep copy with one shared memo, preserving mutable aliases
and cycles. Numeric payloads, host mirrors, decoder state and peripheral data
retain their existing independent copies. No runtime history can follow a
later mutation of a saved snapshot, and no event or token is discarded.


The checked boot/link CLIs accept `--packed-histories` to replace their CPU and
phase lists with lossless append-only 4,096-row integer chunks. One decoded
block and a partial tail support existing indexing/slice/append behavior;
snapshots preserve the compressed representation with isolated outer containers.
Legacy snapshots retain plain lists until explicitly converted. Input-event and
host histories are unchanged, so this does not bound total process memory.
Trace hashes stream read-only numeric blocks using the original byte contracts.
Every row remains available; no hash-only or sampled-history substitute is used.

Native projection caches can compare long contiguous spans of consumed input
columns in bulk. A complete bitwise match returns the already computed output;
any changed bit takes the original column scan and ordered COO row sums. Sparse
holes are excluded. Runs are immutable metadata derived from coefficient layout,
rebuilt at bind/reset/restore, and excluded from numeric snapshots. The generic
heuristic requires at least 32 consumed columns and eight columns per span on
average; other matrices retain the existing path. Signed zero/NaN payloads use
bit comparisons, and invalid caches always recompute. No guest opcode or
architectural state participates in this decision.

The downstream MLP projection also reuses a valid cached result when neither
of its two source projections has changed any row. Their exact SiLU/product
input is then unchanged without another dense product/column scan. This uses
existing generic projection metadata and adds no persistent numeric state.
Invalidation/reset/restore clears validity, and a miss retains the original
arithmetic. Profiling records the projection cache hit; skipped arithmetic
contributes no projection time. See PERFORMANCE.md for same-input measurements
and stock-HF/literal/replay qualification.


## Disconnected serial timing profiles

The Python `Machine` constructor accepts `serial_timing="divider"` only with a
reset entry and complete emitted read/write timing. This opt-in host profile
uses the DMG divider/master latch, DIV-reset edges and SC write ordering.
The default remains `"fixed"`; existing private snapshots retain that route.
Peripheral snapshot v10 records the selected profile and latch and reads
v6–v9 with fixed timing. Prepared RAM/VBlank entries and active initial
transfers cannot infer the new latch and reject.

Start-of-M original guests match pinned SameBoy serial observations exactly.
End-of-M DIV alignment remains four T behind in the three checked write
sequences; expected failures expose this limit. All linked drivers currently
reject the divider profile before CPU/restore mutation. See
SAMEBOY_REFERENCE.md for independent sample scope and actual received-byte/IRQ
proof. CPU instruction execution and serial peripheral simulation remain
separate.


Residual producers also maintain a derived nonzero-row count alongside their
cached numeric outputs. A wholly zero projection can skip its residual addition
only after the existing input proof establishes bf16 rounding, finiteness and
absence of negative zero. NaN/Inf outputs force the original path; unrounded or
exceptional inputs retain full handling. Only attention/MLP output projections
pay this bookkeeping cost. Invalidation retains the count with the corresponding
cached values until recomputation; reset/binding reconstructs both. Counts are
excluded from persisted numeric state. This is generic tensor arithmetic, with
no opcode, guest address or reference result involved.


RMS normalization now reuses unchanged nodes of its original reduction tree
within a physical forward. Residual updates refresh changed squared coordinates
and invalidate only their leaf/ancestor nodes. Recomputed leaves preserve the
original sum order, as do parent additions; no incremental subtraction or
constant-norm assumption participates. The cache expires at forward return and
adds no persisted state. Stock-HF/replay and exceptional-bit comparisons retain
the exact arithmetic contract; PERFORMANCE.md records separate setup/inference.


Complete normalized outputs can also be reused within that same physical
forward. Eligibility requires an unchanged residual, a previously complete
output vector and identical immutable normalization coefficient bits. Binding
interns equal coefficient vectors; partial support or a coefficient change
falls back to the original output arithmetic. The result is local scratch,
never authoritative machine state. Profiler inverse-hit counts include these
complete-output hits, preserving normalization-request accounting.

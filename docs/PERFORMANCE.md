# Performance

The compiled CPU is slow. Each instruction takes dozens of transformer forwards
through a 176-layer circuit. This page explains how the runtime removes work
without changing any result, and how to measure it.

The project makes no general speed claim. Every figure depends on the workload,
the hardware and the host load. Measure on your own machine.

Contents: [Rules](#rules) · [Backends](#backends) · [Native defaults](#native-defaults) ·
[Exact reuse](#exact-reuse) · [Numeric replay](#numeric-replay) ·
[Parallel dispatch](#parallel-dispatch) · [Vector feedback](#vector-feedback) ·
[One-tap weights](#one-tap-weights) · [Phase packets](#phase-packets) ·
[Learned int8](#learned-int8-products) · [Benchmarks](#benchmarks)

## Rules

An optimization is accepted only if it follows all four.

1. **Bit-exact.** Same generated tokens, recurrent and convolution bits and
   rounding order. No fast-math, floating-point contraction, approximate
   activation or reassociated sum.
2. **No CPU knowledge.** Generic tensor arithmetic or proven numeric repetition.
   None inspects an opcode, a guest address or a game rule.
3. **Physical fallback.** Anything not proven reusable runs normally. Derived
   caches are rebuilt on bind, reset and restore, and never serialized.
4. **Independent validation.** Stock Hugging Face, the scalar CPU and the C and
   SameBoy renderers stay separate checks, and an optimized run must match them.

## Backends

| Backend | Use |
|---|---|
| Native C (`native_backend.NativeExecutor`) | Default runtime |
| NumPy (`numpy_backend.Executor`) | Independent generic sparse implementation |
| Stock Hugging Face (`weights.py`, `stock_loader.py`) | Fidelity reference on smaller circuits |

The native kernel holds only sparse products, RMS norm, convolution, SiLU, bf16
rounding and Gated DeltaNet recurrence. It builds with `cc -O3 -ffp-contract=off`,
accumulates sparse products in float64 and rounds at the fp32 and bf16
boundaries. The library is temporary scratch. `bootproof --profile` records
per-stage kernel counters in the private report.

## Native defaults

All of these are exact and on by default. The sources are `native_backend.py` and
`tensor_kernel.c`.

- **Sparsity.** Skips exact-zero matrices, heads and unused convolution channels,
  and preserves signed-zero history.
- **Exact shortcuts.** SiLU results for x ≥ 18 and finite x ≤ −104 (checked over
  all 65,536 bf16 inputs), reused gated-delta operands, and skipped zero
  residual producers.
- **Memoized products.** Reuses a projection, convolution window or MLP result
  only when every consumed input bit is unchanged.
- **Output head.** Finds the greedy token with conservative interval bounds. It
  prunes a row only when a rounded upper bound is strictly below the winner, and
  ties and nonfinite cases use the full path.
- **Layout.** `NativeExecutor.use_row_batches = False` or `use_mlp_reuse = False`
  (set before construction) selects the simpler paths.
- **Storage.** Lossless compressed snapshot histories, `--packed-histories`,
  `--packed-events` and streaming trace hashes. No row is dropped.

## Exact reuse

Games spend much time in HALT, a one-instruction self-branch or a short polling
loop. These options reuse earlier records only after proving bit for bit that the
numeric state repeats. They never decode an opcode. Both are off by default.

- **`--idle-cache`** memoizes a HALT wait or self-branch once every recurrent bit,
  convolution-history bit and the next token repeat across one physical
  instruction. A repeated PC only nominates a candidate. The numeric comparison
  decides. It applies only to the standalone executor, whose final attention
  layer is inert. Never use it on pretrained language attention.
- **`--loop-cache`** also allows periods of 2 to 16 records. A return to an
  earlier PC nominates a period, the next period runs physically, and every bit
  must return exactly to the start. A changing counter therefore rejects.

Safety rules: the host still advances every T-cycle and checks bus flags. A
peripheral input, changed bus-access flag, external input, position change or
restore cancels reuse. Writes and enabled pending interrupts prevent
qualification. A restored runner qualifies again physically.

`generated_tokens` counts logical outputs. `memoized_instructions`,
`memoized_forward_tokens` and `actual_forward_tokens` show what was reused and
what was computed. Tests compare cached and uncached runs, and the scalar CPU,
across HALT, self-branch and polling programs with timer, joypad, DMA and PPU
events, restore and an IRQ-driven loop exit.

## Numeric replay

Opt-in for linked runs and single-machine `bootproof` runs. Results stay exact.

- **`--forward-tape`** nominates a period from a repeated record, runs one more
  physical period that must return every bit to the start, then replays recorded
  per-token writes for exact intermediate states. Any changed timer, joypad,
  serial or bus input cancels replay. Journals are bounded and never serialized.
- **`--atomic-records`** (implies forward tapes) replays a qualified one-record
  HALT period as a whole record.
- **`--coalesce-halt-io`** lets the host queue DIV, STAT, LY and bus-control
  updates during a generated HALT and flush them before any possible wake. It
  still ticks every peripheral. The CPU's mirror of those registers lags on
  purpose, so admission compares CPU records, bus outputs, host state and
  wake-time readback.
- **`--coalesce-halt-tima`** also lets timer-sourced TIMA updates wait.

Coalescing snapshots use machine snapshot version 5, and restoring version 4
disables coalescing. The scalar checker stays active throughout.

## Parallel dispatch

`--parallel-cpu` runs both linked peers' commit arithmetic on two workers when
they commit on the same clock. `--parallel-phases` also parallelizes boundary,
fetch and bus commands. Peripheral clocks, cable edges and input filtering stay
on the owning thread, and arithmetic order inside each CPU is unchanged. Saved
state does not depend on the mode. `ParallelCommitMachines` is a context manager,
so close it after use.

## Vector feedback

In the default token protocol, each instruction consumes STEP, emits 27 field
tokens, feeds each back to the register heads and consumes COMMIT. Vector
feedback replaces those 27 forwards with one model-generated embedding. CPU
results still come from emitted weights. It is opt-in and is not a drop-in
conversion of token-protocol checkpoints.

`compile_core(..., feedback=True)` emits command 14 after STEP, with two frozen
projections: `feedback_input` (the complete next input embedding) and
`feedback_trace` (canonical family and payload bits, which the host checks and
records). It requires the compiled fetch, read and write phases.
`phase_feedback=True` also folds PREPARE and the early IRQ acknowledge into one
ACK or NO_ACK embedding, which cuts six forwards to two.

| Class | Role |
|---|---|
| `FeedbackMachine` | Required machine wrapper. The default native executor rejects feedback circuits. |
| `StockExecutor` | Unmodified Hugging Face `forward(inputs_embeds=...)`. A custom scheduler, not `generate()`. |
| `NativeFeedbackExecutor` | The same layers through the generic C kernel. |
| `stock_loader.load(path)` | Loads sparse weights as stock layers. Enforces an 8 GiB dense limit, which the full-memory circuit exceeds. |
| `FeedbackTape`, `MergedFeedbackTape(model)` | Literal numeric replay of closed cycles, including generated buffers. A mismatch resumes physical inference. |

Snapshots keep a pending generated embedding and reject malformed pending state.

```sh
uv run pytest -q tests/test_feedback.py tests/test_feedback_journal.py \
  tests/test_feedback_control.py tests/test_stock_loader.py
uv run pytest -q -s tests/test_full_frame.py -k full-memory-vector
```

## One-tap weights

An opt-in transform that cuts the CPU circuit's convolution width from four to
one. Every CPU filter has three zero taps and a zero or unit newest tap, so older
samples cannot affect the ordered dot product for finite inputs.
`current_sample_weights.compact` verifies every filter before it removes the zero
prefix. Pretrained language layers are untouched.

```sh
uv run python -m qwengameboy.current_sample_weights \
  --source checkpoints/dmg-cpu.safetensors \
  --output checkpoints/dmg-cpu-one-tap.safetensors \
  --private-report "$PRIVATE/weight-transformation.json"
```

It refuses an existing output. Stock Hugging Face gives bit-identical logits at
both widths, and native and NumPy agree on every recurrent bit. The two widths
have different model hashes, so an ordinary cross-width restore rejects.

A running state cannot silently switch banks. Explicit projection APIs copy the
numeric state to the one-tap bank without executing any CPU, and record a
**lineage ledger** so earlier records stay attributed to the coefficients that
produced them: `current_sample_state.project`, `current_sample_boot` (checked boot
document) and `current_sample_linked` (linked pair with its controller). Each
validates identity, shapes and finiteness before it mutates anything. Run each
module with `--help`. Output paths must differ and be new private files.

## Phase packets

A field-token checkpoint cannot restore into a phase-packet bank. The
`packet_state` APIs derive the packet bank from the field-token bank and copy the
recurrent state at a quiescent boundary, without executing either CPU.

- The source must match a fresh emission coefficient for coefficient. Model
  identity alone is not enough.
- Every active recurrent matrix is copied bitwise. The destination's one-tap
  input histories start at zero and generated buffers start empty. This reset is
  disclosed, and the project does not claim the protocols share convolution
  history. Packet execution needs fewer forwards, so later positions differ.

Document-level commands add host, reference, controller and ledger migration:
`packet_state_boot`, `packet_state_linked` and `controlled_state`. Each needs a
fully checked boundary, nests earlier ledgers verbatim and validates them before
it restores.

```sh
uv run python -m qwengameboy.packet_state_boot \
  --source-weights checkpoints/dmg-cpu-one-tap.safetensors \
  --source-state "$PRIVATE/source.safetensors" \
  --packet-weights checkpoints/dmg-cpu-packet-one-tap.safetensors \
  --output-state "$PRIVATE/packet.safetensors" \
  --private-report "$PRIVATE/projection.json"
```

The differential proofs `packet_state_proof`, `packet_state_linked_proof` and
`controlled_state_proof` restore the source, project it, run both protocols
physically and compare every completion, input and phase. A fresh packet-bank load
then continues at least eight more checked records. They use no numeric replay.

## Learned int8 products

For the pretrained language bank only. With `--language-int8`, learned projections
use W8/A8. For large projections (both dimensions at least 512), an exact
bounded-FP32 path sums at most 1,024 int8 products (at most 2²⁴), so FP32 partial
sums are exact in any order. It is the default on macOS arm64 only.
`Int8Linear.use_bounded_fp32 = False` restores the original kernel, and logits
and cache bits match it. int8 itself is lossy relative to bf16. Scope and
qualification: [Qwen guide](QWEN.md#optional-learned-int8).

## Benchmarks

All benchmarks use original homebrew on the full MBC3 circuit and need no
commercial data. Each module takes `--help`.

```sh
uv run python -m qwengameboy.benchmark --backend compare --repeat 2
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-cpu.safetensors --instructions 128 --repeat 2
uv run python -m qwengameboy.feedback_benchmark --repeat 4 \
  --private-report "$PRIVATE/feedback.json"
```

Other comparisons: `feedback_tape_benchmark`, `phase_feedback_benchmark`,
`current_sample_benchmark`, `parallel_benchmark`, `halt_tima_benchmark` and
`palette_benchmark`. Pass `--contention 'describe host load'` and write reports
outside the checkout.

Measurement policy:

- Time compilation, emission, native build, construction, ROM setup and
  independent checking outside steady execution, and report them.
- Alternate variants (ABBA) on identical coefficients and ROMs. Require matching
  numeric state, traces, host state and pixels.
- Compare cached and uncached runs of the same program only. A waiting-loop
  speedup does not apply to an active instruction stream or gameplay.
- Never multiply ratios from different comparisons, and never read a ratio as a
  frame rate.
- Report logical and physical forward counts separately.

The CPU is not real-time. The long cartridge and battle runs were correctness
runs, including independent checking. They are not benchmarks.

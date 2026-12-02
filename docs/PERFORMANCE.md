# Performance

The compiled CPU is slow: every instruction is dozens of transformer forwards
through a 176-layer circuit. This page explains how it is made faster without
giving up exactness, how to measure it, and what the measurements mean.

## Rules every optimization follows

1. **Bit-exact.** Same generated tokens, same recurrent and convolution bits,
   same rounding order. No fast-math, floating-point contraction, approximate
   activations or reassociated sums.
2. **No CPU knowledge.** Optimizations are generic tensor arithmetic or proven
   numeric repetition. None inspects an opcode, guest address or game rule.
3. **Physical fallback.** Anything not proven reusable runs normally. Derived
   caches are rebuilt on bind/reset/restore and never serialized.
4. **Independent validation.** Stock HF, the scalar CPU and C/SameBoy renderers
   remain separate checks; optimized runs must match them.

## Backends

| Backend | Use |
|---|---|
| Stock HF (`weights.py`, `stock_loader.py`) | Fidelity reference on smaller circuits |
| NumPy (`numpy_backend.Executor`) | Independent generic sparse implementation |
| Native C (`native_backend.NativeExecutor`) | Default runtime |

The native kernel contains only sparse products, RMS norm, convolution, SiLU,
bf16 rounding and Gated DeltaNet recurrence, built with `cc -O3
-ffp-contract=off`. Sparse products accumulate in float64 and round at fp32/bf16
boundaries. The compiled library is temporary scratch, removed at exit.
`bootproof --profile` records per-stage kernel counters (projection, RMS norm,
convolution, GDN) in the private report.

## Default native optimizations

All are exact under the rules above and on by default in new executors.

- **Sparsity:** skip exact-zero matrices/heads; convolution visits only channels
  with nonzero projection rows, nonzero restored-history bit patterns or
  nonfinite filters. Signed-zero history is preserved.
- **SiLU shortcuts:** for x ≥ 18 and finite x ≤ −104 the float32 result is known
  exactly; verified against the original expression for all 65,536 bf16 inputs.
- **Memoized products:** reuse a projection, convolution window, MLP input or MLP
  downstream result only when every consumed input bit is unchanged, compared
  in bulk over contiguous column spans.
- **Recurrence shortcuts:** reuse gated-delta decay operands, skip sigmoid
  outputs with no downstream support, cache per-head key/query support.
- **Output head:** share identical row prefixes in stable COO order, and find
  the greedy token with conservative coefficient interval bounds. A row is
  pruned only when a rounded upper bound with an explicit error guard is
  strictly below the current winner; ties and nonfinite cases use the full path.
- **Residual and norm:** skip provably zero residual producers; reuse unchanged
  RMS reduction subtrees (preserving sum order) and complete normalized vectors
  within one forward.
- **Memory layout:** ordered coefficient locality and row batches.
  `NativeExecutor.use_row_batches = False` or `use_mlp_reuse = False` before
  construction selects the simpler paths.

Storage-side: lossless compressed snapshot histories, packed CPU/phase history
chunks (`--packed-histories`), packed event storage (`--packed-events`) and
streaming trace hashes over numeric blocks. No row is dropped.

## Opt-in execution policies

These change *how many* forwards are physically computed, never their results.
Each has its own page:

| Policy | Flag / API | Doc |
|---|---|---|
| Idle fixed points and short loops | `--idle-cache`, `--loop-cache` | [IDLE_CACHE.md](IDLE_CACHE.md) |
| Literal numeric replay | `--forward-tape`, `--atomic-records` | [PHASED_LINK.md](PHASED_LINK.md#numeric-replay) |
| Deferred HALT I/O delivery | `--coalesce-halt-io`, `--coalesce-halt-tima` | [PHASED_LINK.md](PHASED_LINK.md#numeric-replay) |
| Generated-embedding feedback | `feedback=True`, `phase_feedback=True` | [VECTOR_FEEDBACK.md](VECTOR_FEEDBACK.md) |
| One-tap convolution | `current_sample_weights` | [CURRENT_SAMPLE.md](CURRENT_SAMPLE.md) |
| Two-peer parallel dispatch | `--parallel-cpu`, `--parallel-phases` | [PHASED_LINK.md](PHASED_LINK.md#parallel-dispatch) |

## Learned int8 products

This applies to the pretrained language bank only. With `--language-int8`,
learned projections use W8/A8. For large CPU projections (both dimensions ≥
512), an exact bounded-FP32 path is available: at most 1,024 int8 products sum
to at most 2²⁴ in magnitude, so FP32 partial sums are exact integers in any
order. Chunks convert to int32 under the existing overflow guard. The helper
disables CPU autocast locally and requires highest FP32 matmul precision.

It is the default on macOS arm64 only; other platforms and
`Int8Linear.use_bounded_fp32 = False` keep the original integer kernel. All
logits and cache bits match the original int8 kernel. (int8 itself is lossy
relative to bf16; see [MERGED_MODEL.md](MERGED_MODEL.md#optional-learned-int8).)

## Benchmarks

```sh
# NumPy vs native on the same full-memory circuit, alternating order
uv run python -m qwengameboy.benchmark --backend compare --repeat 2

# Idle/loop reuse
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors --instructions 128 --repeat 2

# Protocol and replay comparisons (private reports outside the checkout)
uv run python -m qwengameboy.feedback_benchmark --repeat 4 --private-report PRIVATE/feedback.json
uv run python -m qwengameboy.feedback_tape_benchmark --repeat 2 \
  --contention 'describe host load' --private-report PRIVATE/tape.json
uv run python -m qwengameboy.phase_feedback_benchmark --repeat 2 \
  --contention 'describe host load' --private-report PRIVATE/packet.json
python -m qwengameboy.current_sample_benchmark --cpu FOUR_TAP_BANK --repeat 2 \
  --contention 'describe host load' --private-report PRIVATE/one-tap.json
uv run python -m qwengameboy.parallel_benchmark --cpu ONE_TAP_BANK --repeat 2 \
  --contention 'describe host load' --private-report PRIVATE/parallel.json
python -m qwengameboy.halt_tima_benchmark --cpu ONE_TAP_BANK --repeat 2 \
  --contention 'describe host load' --private-report PRIVATE/tima.json
python -m qwengameboy.palette_benchmark --cpu PALETTE_BANK --sources SAMEBOY_DIR \
  --repeat 2 --contention 'describe host load' --private-report PRIVATE/palette.json
```

Run `python -m qwengameboy.<benchmark> --help` for the exact arguments of each.
All benchmarks use original homebrew programs on the full 1 MiB MBC3 circuit;
no commercial data is needed.

Measurement policy:

- Compilation, emission, native build, construction, ROM/seed setup and
  independent checking are timed **outside** steady execution and reported.
- Variants run in alternating (ABBA) order on identical coefficients and ROMs.
- Full numeric state, traces, host state and pixels must match across variants.
- Report the machine and any concurrent load (`--contention`).
- Ratios from different comparisons do not compound, and none is a game FPS.

## Representative results

Rounded from individual matched comparisons. They illustrate magnitudes on
specific workloads and hardware, not general speedups.

| Comparison | Workload | Result |
|---|---|---|
| Native vs NumPy | 17- and 5-instruction full-memory programs | ~55–65× faster |
| Phase packets vs field tokens | One complete homebrew frame | ~14% less CPU time, ~30% fewer forwards |
| One-tap vs four-tap convolution | Same frame | ~17% less CPU time |
| Literal vector replay | Closed branch/HALT loops; full frame | ~67% / ~23% less CPU time |
| Parallel dispatch (two peers) | One frame per peer | ~28–35% less wall time, similar CPU time |
| TIMA delivery deferral | Timer-heavy HALT programs | ~40–120× faster |
| Numeric replay + HALT I/O coalescing | Palette raster, two frames | ~20× faster |
| Bounded int8 products | 582-token Qwen prefill, macOS arm64 | ~13× faster |

For scale: on an 8-vCPU x86-64 cloud VM, the serialized token protocol ran the
combined model at about 20 instructions per second (a homebrew frame in about
2.5 minutes). The scripted Pokémon battle took about six hours including all
independent checking.

## Tried and rejected

Several ideas passed correctness but were slower or not worth their cost, and
were withdrawn: guarded current-sample activation caching, eager normalization
refresh, normalized query/key caching, output-sensitive support invalidation, a
generic qkv prefix screen, forward-arena sizing, an owned reduction workspace and
identity-layer reuse. The kernel stays as simple as the measured gains allow.

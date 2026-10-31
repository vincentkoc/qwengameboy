# Emitted-tensor runtime acceleration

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

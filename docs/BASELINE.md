# Baseline: the first stock-HF proof

```sh
uv run python -m qwengameboy.validate --reload --sparse
```

This is the smallest end-to-end proof that emitted weights execute SM83 code.
An original homebrew program adds 5+4+3+2+1, stores 15 to c000, clears A, loads
the byte back from recurrent RAM and halts. It uses the v0 spike circuit
(see [ARCHITECTURE.md](ARCHITECTURE.md#the-original-spike)).

The command checks that:

- all 21 commits match the independent oracle in PC, A/B/F, HALT, T-cycles and
  ordered memory writes (152 T-cycles);
- all 252 generated tokens are identical after stock `save_pretrained` /
  `from_pretrained(local_files_only=True)`;
- the sparse executor produces the identical trace.

The temporary checkpoint is deleted afterwards; generated weights are never
committed.

## Representative figures

Measured once on an Apple-silicon laptop (CPU, bf16, one PyTorch thread). They
show orders of magnitude, not a benchmark.

| Quantity | Value |
|---|---:|
| Circuit layers / heads | 15 / 12 |
| Hidden width | 1,280 |
| Dense parameters | 436,842,592 |
| Nonzero linear coefficients | 82,627 of 431,513,600 |
| Stock HF checkpoint | ~874 MB |
| Generated tokens per instruction | 12 |
| Stock HF dense run | ~32 s |
| NumPy sparse executor | under 1 s |

## Sparse tensor backends

The NumPy executor runs the same emitted bf16 coefficients with float64 sparse
accumulation and fp32/bf16 activation boundaries. It keeps Gated DeltaNet
recurrence and convolution history, skips exact-zero matrices and heads, and has
no opcode dispatch. The native C executor (the CLI default) performs the same
arithmetic; see [PERFORMANCE.md](PERFORMANCE.md).

Sparse checkpoints are emitted through a coordinate factory and bf16-checked.
A mid-record snapshot restores every recurrent matrix, convolution window,
position, pending token and model fingerprint, and reproduces the following
tokens exactly. Host peripheral state is snapshotted separately; a CPU-only
snapshot is not a full Game Boy checkpoint.

## Full-memory checkpoint

`python -m qwengameboy compile` serializes the full-memory circuit to a sparse
safetensors file of a few hundred megabytes. A fresh process loads it without
compiling a graph and runs programs directly. Dense full-memory stock
serialization is untested. See [RUNTIME.md](RUNTIME.md).

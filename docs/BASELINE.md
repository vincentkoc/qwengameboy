# M2 measured baseline

Measured locally on Darwin 25.6.0 arm64, Python 3.13.18, Torch 2.15.0,
Transformers 5.22.1, CPU bf16 with one PyTorch thread and stock fallback kernels.
No pretrained weights, GPU, network execution dependency or paid compute.

`uv run python -m qwengameboy.validate --reload --sparse`

The original homebrew accumulates 5+4+3+2+1, stores 15 to c000, clears A,
loads the recurrent RAM byte back and halts. All 21 commits match the independent
oracle in PC, A/B/F, HALT, T-cycles and ordered memory writes (152 T-cycles total).
All 252 generated tokens are identical after stock `save_pretrained` / stock
`from_pretrained(local_files_only=True)` and with the sparse backend.

| Quantity | Measurement |
|---|---:|
| Circuit layers / heads | 15 / 12 |
| IR dimensions / FFN units | 2,944 / 3,092 |
| Hidden width | 1,280 |
| Dense parameters | 436,842,592 |
| Checkpoint files, total bytes | 873,712,165 |
| Max RSS before serialization (bytes, Darwin) | 3,294,756,864 |
| Dense run, including seed prefill | 32.0995 s |
| Sparse run, including seed prefill | 22.2082 s |
| Sparse linear coefficients / dense linear coefficients | 82,627 / 431,513,600 |
| Generated tokens / instruction | 12 |
| Tokens / frame | unmeasured; no PPU in this run |

Trace SHA-256 (little-endian uint16 tokens):
`8edaf130b822f99def9a885a07b613dd87954c17cb3db2f6c53f353587c2e643`.
The sparse run replaces only exact-zero linear coefficients; HF retains all
DeltaNet operations. This is a single bounded measurement, not a hardware
benchmark suite. Concurrent local work and startup affect timing. No FPS or
commercial-game performance is inferred. Checkpoint scratch is deleted after
the fidelity test; generated weights are never committed.

## Sparse emitted-tensor backend

A later original generic NumPy executor runs the same emitted bf16 coefficients
with float64 sparse dot accumulation and fp32/bf16 activation boundaries. It
keeps Gated DeltaNet recurrence and convolution history, skips exact-zero
matrices/heads, and contains no guest opcode dispatch. On the identical
21-instruction trace it measured 0.8982 s including seed tokens (one bounded run).
The full generated trace hash matches the stock HF baseline above. This is a
separate backend measurement, not stock HF throughput. Sparse parameter emission
uses the same emitter with a coordinate factory: 125,701 nonzero parameters,
22,295,204 bytes of coordinate/embedding payload (excluding Python object
and executor overhead). Generated sparse coefficients are bf16-checked.

A mid-record snapshot test restores all recurrent matrices, convolution windows,
position, pending next token and model fingerprint, then reproduces 80 further
tokens exactly. Host peripheral state has a separate snapshot. A CPU-only
snapshot does not constitute a full Game Boy checkpoint.

## Expanded compiler and saved full-memory checkpoint

Same local CPU environment and no paid compute. Expanded stock HF CB/stack
fixture: 7 instructions, 203 tokens, 57.2371 seconds; every token matches the
separate sparse tensor executor and independent reference commits.

Full-memory CLI compilation and safe serialization measured 20.8069 seconds;
actual standalone sparse file size **334,916,356 bytes**, peak RSS 2,838,675,456
bytes. A fresh process loaded the file without compiling a graph (1.8310-second
initialization including weights, ROM and machine state), then executed a
5-instruction original synthetic store/clear/load/STOP program: 145 generated
tokens, 48 T-cycles in 10.5434 seconds, peak RSS 2,248,179,712 bytes. No frames
completed. Scratch checkpoint and synthetic ROM were deleted by the temporary
context after verification. Dense full-memory stock serialization is untested.

The separate 17-instruction full-memory capacity test and its exact counters are
in `ARCHITECTURE.md`; the two-model serial timing is in `RUNTIME.md`. None of
these measurements is a Pokémon speed or compatibility claim.

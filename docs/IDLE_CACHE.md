# Exact emitted fixed-point reuse

`--idle-cache` is optional and off by default. It memoizes an actual emitted
HALT wait only after every recurrent and convolution-history bit, and the next
token, repeat exactly across one physical instruction. It copies that proved
record and its phase/input transcript; it never computes a CPU register, decodes
an opcode, or selects a guest address. The ordinary no-cache runner remains
available for comparison.

Reuse is restricted to the standalone linear executor with its inert final
attention layer. Position is logical token bookkeeping there. This optimization
must not be applied to pretrained language attention or arbitrary model state.

The host still advances all four peripheral T-cycles. Any emitted peripheral
input or changed bus-access flags cancels speculative reuse, restores the host,
and executes the weights normally. Host flags must also match the flags last
supplied to the circuit: DMA completion can change access without a memory
event. External input, model position changes and machine restore invalidate
the binding. Cached proofs are not serialized; a restored runner qualifies
again from physical inference.

`generated_tokens` and the saved transcripts count logical outputs, including
reused results. `memoized_instructions` and `memoized_forward_tokens` disclose
reuse. `actual_forward_tokens` subtracts reused forwards from the logical
position, and includes prefill and peripheral inputs. These counters do not
mean that a commercial boot or battle has completed.

Original no-cache/cache comparisons cover timer reload/IRQ, joypad wake,
DMA start/end, PPU modes and disk restore. They compare every CPU commit and
bus phase to an independent scalar CPU, and compare final numeric state bits,
logical position, full input/output transcripts and host state between runners.
A separate stock-HF test physically replays every token of five HALT records;
the cached native result matches its unique greedy outputs without skipping HF
inference. Commercial bytes are never test fixtures.

Reproduce the paired full-memory benchmark using the existing emitted checkpoint:

```sh
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --instructions 128 --repeat 2
```

Checkpoint load, machine/ROM/seed setup, two physical qualification records and
steady-state execution are timed separately. Ordering alternates across trials.
Both variants execute the same original 1 MiB HALT cartridge and retain exact
trace hashes, peripheral state and model bits. This is a waiting workload;
its speedup cannot be applied to active instruction streams or extrapolated to
gameplay FPS. See `PERFORMANCE.md` for measured results.

# Exact idle and loop reuse

Games spend much of their time waiting: in HALT, a one-instruction self-branch
or a short polling loop. These options reuse previously computed records **only
after proving bit-for-bit that the model's numeric state repeats**. They never
decode an opcode, compute a register or choose an address. Both are off by
default, and the ordinary physical runner is always available for comparison.

For the general token-level replay used by newer runners (forward tapes, atomic
records, HALT I/O coalescing), see [PHASED_LINK.md](PHASED_LINK.md#numeric-replay)
and [PERFORMANCE.md](PERFORMANCE.md#opt-in-execution-policies).

## `--idle-cache`: fixed points

Memoizes an emitted HALT wait or one-instruction self-branch once every recurrent
and convolution-history bit, and the next token, repeat exactly across one
physical instruction. It then copies that proved record and its phase/input
transcript. Repeated PCs only *nominate* a candidate; the numeric comparison
decides.

Reuse is restricted to the standalone executor with its inert final attention
layer, where position is logical bookkeeping. It must not be applied to
pretrained language attention.

## `--loop-cache`: short periods

Additionally permits periods of 2–16 records. A return to an earlier generated
PC nominates a period; the next full period runs physically, and every
recurrent/history bit and the next token must return exactly to the start. A
changing counter therefore rejects. Qualified periods store literal
record/input/phase templates and changed uint32 bits, so every intermediate
instruction boundary (including a mid-period snapshot) has its exact numeric
state.

## Safety rules (both modes)

- The host still advances every T-cycle and checks bus flags each cycle.
- Any peripheral input, changed bus-access flags, external input, position
  change or restore cancels reuse, restores the host and runs the weights.
- Writes, enabled pending interrupts and external inputs prevent qualification.
- A speculative peripheral lookahead rejects periods that cannot stay quiet; it
  supplies no CPU result.
- Cached proofs are never serialized; a restored runner requalifies physically.

`generated_tokens` and transcripts count logical outputs including reuse.
`memoized_instructions`, `memoized_forward_tokens` and `actual_forward_tokens`
disclose how much was reused versus computed.

Tests compare cached and uncached runs, plus the independent scalar CPU, across
HALT, self-branch and polling programs with timer, joypad, DMA and PPU events,
disk restore and genuine IRQ-driven loop exit. Stock HF physically replays
selected records and matches the cached native trace.

## Benchmark

```sh
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --instructions 128 --repeat 2                       # HALT wait
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --wait self_branch --instructions 128 --repeat 2    # JR -2
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --wait poll --periodic --instructions 128 --repeat 2
```

Load, setup, qualification and steady execution are timed separately and trial
order alternates. Compare cached and uncached runs of the same program only.
Waiting-loop speedups do not apply to active instruction streams or gameplay FPS.

## Native comparison

The native backend captures candidate states into one byte buffer and compares
them in C: every convolution history and every active recurrent matrix, as exact
bytes (signed zero and distinct NaN payloads stay distinct). This changes only
proof storage, not arithmetic or eligibility.

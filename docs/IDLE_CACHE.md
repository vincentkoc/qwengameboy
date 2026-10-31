# Exact emitted fixed-point reuse

`--idle-cache` is optional and off by default. It memoizes an actual emitted
HALT wait or one-instruction self-branch only after every recurrent and
convolution-history bit, and the next token, repeat exactly across one physical
instruction. It copies that proved
record and its phase/input transcript; it never computes a CPU register, decodes
an opcode, or selects a guest address. The ordinary no-cache runner remains
available for comparison.

Repeated generated PCs only nominate a candidate for this exact comparison.
No opcode is inspected. `--idle-cache` does not cache multi-instruction loops, and a candidate
whose numeric state has not settled always executes physically.

Reuse is restricted to the standalone linear executor with its inert final
attention layer. Position is logical token bookkeeping there. This optimization
must not be applied to pretrained language attention or arbitrary model state.

The host still advances every T-cycle of the proved record and checks bus flags
after each cycle. Any emitted peripheral
input or changed bus-access flags cancels speculative reuse, restores the host,
and executes the weights normally. Host flags must also match the flags last
supplied to the circuit: DMA completion can change access without a memory
event. External input, model position changes and machine restore invalidate
the binding. Cached proofs are not serialized; a restored runner qualifies
again from physical inference.

Speculative host ticks copy current mutable peripheral state, retaining immutable
event/frame-history prefixes by reference. A rejected tick truncates appended
history and restores all current fields. This removes repeated copying of the
entire past without skipping a T-cycle. Ordinary serialized snapshots still
include complete history and retain their existing schema.

`generated_tokens` and the saved transcripts count logical outputs, including
reused results. `memoized_instructions` and `memoized_forward_tokens` disclose
reuse. `actual_forward_tokens` subtracts reused forwards from the logical
position, and includes prefill and peripheral inputs. These counters do not
mean that a commercial boot or battle has completed.

Original no-cache/cache comparisons cover both waiting programs, timer reload/IRQ,
joypad wake, DMA start/end, PPU modes and disk restore. They compare every CPU
commit and bus phase to an independent scalar CPU, and compare final numeric state bits,
logical position, full input/output transcripts and host state between runners.
A separate stock-HF test physically replays every token of five records per program;
the cached native result matches its unique greedy outputs without skipping HF
inference. Commercial bytes are never test fixtures.
The fast timer case deliberately has no reusable branch records: a 16-T input
cadence never leaves the three quiet 12-T instructions needed to qualify one.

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

Use `--wait self_branch` for the separate original `JR -2` cartridge. It isolates
three physical qualification records before the same steady-state comparison;
each record is 12 T rather than the HALT workload's 4 T. Compare cached and
uncached runs of the same program, not the two programs against each other.

## Short numeric periods

`--loop-cache` additionally permits periods of two to sixteen records. It is also
off by default. One observed return to a generated PC nominates a period;
the next complete period executes physically. The PC return is only a cheap
nomination, not evidence that any numeric state repeats. Every recurrent/history bit and
the next token must return exactly to the starting state. A changing counter
therefore rejects even when PCs repeat. Qualified periods retain only literal
record/input/phase templates and changed uint32 bits, rather than one complete
full-memory snapshot per intermediate record. Replaying those bits preserves
the exact numeric state at every instruction boundary, including mid-period
snapshot or interruption. There is no instruction decoder or CPU arithmetic.

Every T-cycle still executes. Writes, enabled pending interrupts and external
inputs prevent qualification. Peripheral events or transient access changes
cancel reuse before the next physical instruction. Native projection and
convolution caches are then invalidated lazily, retaining coefficient adjacency
and profiling counters. These derived caches are not authoritative model state.
Before allocating numeric qualification snapshots, a speculative peripheral
lookahead rejects periods that cannot remain quiet for the previously observed
cycle duration. It rolls back every host field and history entry. This is only
a candidate filter: it supplies no CPU result and does not replace physical
closure or per-T checks when actual replay occurs. Reports count attempted
qualifications and peripheral rejections separately.
The tensor arithmetic and compiled coefficients are unchanged.

Six original polling-program cases compare every intermediate numeric state,
CPU record and bus phase with physical inference and independent scalar execution:
quiet, timer IRQ, fast timer, joypad IRQ, DMA and PPU. They include disk restore
and genuine IRQ-driven loop exit. A fast timer prevents periodic reuse. An
incrementing/wrapping counter also remains physical. Separate stock HF inference
physically replays every token of eight records of a two-instruction loop; its
unique greedy outputs match the cached/native trace. Qualification across focused
runs initially covered seven tests in 73.15 s, a changing counter in 9.87 s
and stock HF in 228.86 s; three native-cache tests passed in 8.71 s. The
sixteen-record bound and earlier nomination pass the complete ten-test periodic
suite in 182.39 s. This includes a nine-record poll, disk restore inside a
reused period, a real joypad IRQ exit and the stock-HF physical replay.

The actual full-memory 1 MiB polling fixture also agrees in every final model
bit, complete host state and input/CPU/phase transcript: 41 records, 380 T,
22 reused records / 879 reused forwards, 772 physical forwards versus 1,651.
This initial functional qualification overlapped another test; its timings are
not a controlled performance result. Reproduce a longer paired benchmark with:

```sh
uv run python -m qwengameboy.idle_benchmark \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --wait poll --periodic --instructions 128 --repeat 2
```

The original eight-record implementation reported nine initial physical records
separately from steady execution. Private prepared benchmarks instead include
qualification in measured execution after an equal physical warmup in both modes.
Use `--loop-cache` on the private prepared/boot validator to opt in; reports
identify `reuse_policy` and disclose reused versus actual forward counts. Cached
proofs remain local and must qualify again after restore. These are bounded
waiting-loop results, with no active-gameplay FPS claim.

## Native full-state comparison

The native backend captures local fixed-point candidates into one byte buffer
and compares them in C. It copies every convolution history and every active
recurrent matrix, including numerically dormant entries. Comparisons use exact
bytes: signed zero and distinct NaN payloads remain distinct. Model identity and
next token are checked; position remains separately tracked logical bookkeeping.
This changes only proof storage and comparison, not emitted arithmetic, record
eligibility, per-T peripheral advancement or input rejection. The NumPy path
retains its array snapshot comparison. Durable snapshots keep their schema and
independent arrays. Periodic delta capture retains its existing array format.

Native tests compare the captured bytes with complete array serialization,
mutate both ends of every history/matrix, reject malformed sizes, and check
restoration without aliasing. Existing no-cache/reference/HF cases qualify the
same fixed-point admission. Full-memory measurements are modest and noisy;
see the separate screening record in [performance](PERFORMANCE.md).

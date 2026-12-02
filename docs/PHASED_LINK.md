# Link cable: two compiled Game Boys

Two isolated compiled CPUs, each with its own recurrent memory and cartridge
state, can be connected by a host-relayed virtual link cable. Only serial bits,
serial MMIO and serial interrupts cross between them; every CPU instruction stays
in each peer's weights. This is the route used for Pokémon trading, which the
project owner has validated using prepared states and scripted button input
(Qwen does not drive it).

## Schedulers

| Class | Use |
|---|---|
| `PhasedPair` (`phased_link.py`) | Both CPUs on one T-cycle clock; requires matching phase schedules and durations |
| `PhasedLinkedMachines` (`async_link.py`) | Each CPU follows its own generated schedule on a shared clock; the general driver |
| `ParallelCommitMachines`, `ParallelPhaseMachines` (`parallel_link.py`) | Opt-in two-thread dispatch of the tensor work |
| `LinkedValidation` (`linked_validation.py`) | Per-peer independent scalar CPU/access checking |

Both peers must use the full emitted fetch/read/write profile
([READ_TIMING.md](READ_TIMING.md)). The host follows each CPU's generated fetch
length, read/write schedule, addresses and data; it never decodes an opcode or
supplies a result.

```python
from qwengameboy.async_link import PhasedLinkedMachines

link = PhasedLinkedMachines(left, right)
completed = link.step()  # (peer_index, generated_fields, continuation)
saved = link.snapshot()
link.restore(saved)
```

`PhasedLinkedMachines` advances a common `Link` clock to the next peer event, so
one CPU's instruction boundary can coincide with the other's operand fetch,
memory sample, write or internal-cycle tail. `step()` reports completion after an
instruction's clock tail; a model may already have generated its record but
cannot start its next instruction early. Snapshots keep the event stage,
deadlines, cursors, remaining bus schedule, pending result, both complete numeric
states and cable state, so restore can happen mid-instruction. An undefined
opcode or invalid schedule stops the driver until a healthy checkpoint is
restored. STOP ends a peer; HALT continues on the shared clock.

`set_buttons(peer, mask)` injects ordinary joypad input at the shared clock,
even while the other CPU is mid-instruction. Mixed bus sampling profiles are
supported by `PhasedLinkedMachines`; `PhasedPair` requires them to match.

## Serial timing

**Fixed cable (default).** An internal-clock transfer shifts a bit every 512 T
from SC start. `Link` samples both outgoing bits before either peer shifts. A
standalone `Machine` with no cable receives FF on an internal-clock transfer;
an external-clock transfer waits for a cable clock.

### Divider cable

Peers constructed with `serial_timing="divider"` (both endpoints must match)
use the DMG divider: serial latches toggle on DIV bit-7 falling edges, with
shifts every 512 T, and generated DIV/SC writes can produce edges. The sender's
output bit stays latched across an SB rewrite until its next shift. Rules adapt
pinned SameBoy ([PROVENANCE.md](../PROVENANCE.md)). `Link.write(peer, address, value)`
applies generated stores that can cause edges, and `Link.tick` advances both
peripherals before delivering divider edges. Legacy instruction-start
schedulers reject this profile. Dual internal masters are rejected.

The precise edge timing is matched against SameBoy under start-of-M sampling; the
end-of-M profile remains four T behind and is kept as an expected failure.

```sh
QWENGAMEBOY_DIVIDER_CHECKPOINT=FULL_MEMORY_BANK \
  python -m pytest tests/test_divider_link.py -q -s
```

Without that variable the full-memory cases skip; nothing is downloaded or
compiled.

## Independent checks

- **Scalar CPU per peer.** `LinkedValidation` checks each peer's completed
  records against its own scalar CPU and bus clock; mismatches stop execution.
- **SameBoy.** Two isolated SameBoy contexts exchange bits through their serial
  callbacks; `advance_link()` steps them to a shared horizon. Received bytes and
  divider-edge timing are compared. See [SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md).
- **Peanut-GB byte oracle.** `ReferenceLink` (`tests/oracles/peanut_link.c`)
  exchanges whole bytes between two C contexts. It requires one internal and one
  external clock and is a byte-level check only. `ReferenceLink.from_prepared(...)`
  attaches to two already-prepared contexts without modifying them.

```sh
uv run pytest -q -s tests/test_phased_link.py tests/test_async_link.py
uv run pytest -q -s tests/test_reference_link.py
```

The homebrew fixtures exchange single and consecutive bytes (for example 96/69
then 11/CC) with internal/external clocks, asymmetric start times and polling,
IRQ-driven completion and mid-byte disk restore. Every CPU commit is checked.

## Private linked runner

```sh
python -m qwengameboy.linked_proof \
  --manifest /private/path/provenance.json \
  --left-name pokered.gbc --right-name pokered.gbc \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --left-start /private/path/left-start.safetensors \
  --right-start /private/path/right-start.safetensors \
  --actions /private/path/paired-actions.json \
  --private-report /private/path/linked.json \
  --save-state /private/path/linked.safetensors --records 100000
```

It starts from two qualified prepared states or resumes its own checkpoint
(`--resume`), enforces private output paths, and separates setup, execution and
snapshot time. `--actions` supplies paired button masks with shared `t_cycles`
durations, applied at the first checked completion at or after each deadline;
`--continue-actions` resumes a saved plan. The controller supplies only joypad
input; it never reads game state or edits RAM. Other options:
`--save-every`, `--packed-histories`, `--stop-at-quiescent`, `--parallel-cpu`,
`--parallel-phases`, and the replay/coalescing flags below.

## Numeric replay

These options reduce physical forwards while keeping every result exact. They
are opt-in for both linked and single-machine (`bootproof`) runners.

- **Forward tapes** (`--forward-tape`, `link.enable_forward_tapes()`): a
  repeated record only *nominates* a period. One more physical period must return
  every history/recurrent bit and the next token to the start; then recorded
  per-token writes replay exact intermediate states, guarded by identical inputs.
  Any changed timer, joypad, serial or bus input cancels replay before that token.
  Journals are bounded, executor-owned and never serialized; overflow falls back
  to physical execution.
- **Atomic records** (`--atomic-records`, implies forward tapes): a qualified
  one-record HALT period can replay as a whole record. Requires generated HALT,
  no timed bus action or IRQ acknowledgement and a bounded cycle tail.
- **HALT I/O coalescing** (`--coalesce-halt-io`, `machine.enable_halt_io()`):
  during generated HALT, DIV/STAT/LY and bus-control updates may be queued. The
  host still ticks every peripheral, and the queue flushes before any possible
  wake. Interrupt, serial, joypad and DMA-memory inputs stay immediate. The CPU's
  numeric mirror of those registers deliberately lags during HALT, so admission
  compares CPU records, bus outputs, host state and wake-time readback rather than
  numeric state against an eager run.
- **TIMA coalescing** (`--coalesce-halt-tima`, `halt_tima.enable(machine)`):
  additionally lets timer-sourced TIMA updates wait while HALT persists.

Coalescing snapshots use machine snapshot version 5; restoring a version 4 state
disables it. Tape qualification is rebuilt after any restore. The independent
scalar checker stays active throughout. Vector-feedback peers use `FeedbackTape`
under the same rules ([VECTOR_FEEDBACK.md](VECTOR_FEEDBACK.md)).

## Parallel dispatch

`--parallel-cpu` runs both peers' commit arithmetic on two workers when they
commit on the same clock; `--parallel-phases` also parallelizes boundary, fetch
and bus commands. Peripheral clocks, cable edges and input filtering stay on the
owning thread, and arithmetic order within each CPU is unchanged. Serial dispatch
is the default. Saved state is independent of dispatch mode, so a fresh process
can resume in either. `ParallelCommitMachines` is a context manager; close it
after use. See [PERFORMANCE.md](PERFORMANCE.md#representative-results).

## Limits

The host relays bits and runs both PPUs. Silicon serial clock phase at reset,
STOP oscillator behaviour and linked PPU fidelity are not qualified. The trade
uses prepared states and scripted input on a custom runtime, and is not
real-time.

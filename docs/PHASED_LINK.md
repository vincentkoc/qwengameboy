# Paired serial through emitted bus phases

`PhasedPair` connects two isolated `Machine` tensor caches on one T-cycle clock.
Both must use the full emitted fetch/read/write profile. The host follows each
CPU's generated fetch length, read/write schedule, addresses and data; it never
decodes an opcode or supplies a register/ALU result. The cable relays serial bits
and interrupts only. Guest memory and cartridge state remain in each CPU's
recurrent cache, with the normal disclosed peripheral mirrors.

The driver advances the shared `Link` clock to a generated phase, injects each
peer's visible peripheral events and bus restrictions, and sends the corresponding
phase command to both CPUs. Write values and IRQ acknowledgements are independent
per peer. Final CPU records use the existing decoder; each instruction's remaining
clock tail advances only after both generated durations agree.

This bounded driver requires matching phase schedules and total instruction
durations. Data and CPU results may differ. A mismatch stops execution; further
steps and new snapshots are rejected until a healthy checkpoint is restored.
No fallback to the older boundary scheduler or host opcode interpreter occurs.
The older `LinkedMachines` retains its separate asymmetric boundary profile.
The independently scheduled full-phase driver below removes this matching-
schedule restriction for the tested asymmetric homebrew. Commercial-game link
compatibility remains unproved.

```python
from qwengameboy.phased_link import PhasedPair

pair = PhasedPair(left, right)
pair.instruction()
saved = pair.snapshot()
pair.restore(saved)
```

Snapshots are admitted at complete paired instruction boundaries and retain both
complete machine states and cable edge count. An in-flight serial byte can span
many such boundaries and is fully retained. This API does not promise suspension
halfway through one paired call; per-machine mid-record snapshots remain a
separate supported API.

The original test programs send 96/69 with internal/external clock selection,
poll SC, read the received SB byte, store it in recurrent WRAM and STOP. Their
instruction shapes match while data and generated I/O values differ. Every CPU
commit is checked against its own independent scalar CPU, with the same visible
phase-time inputs. The reference never supplies execution results. Disk replay
resumes an in-flight byte and must reproduce both complete commit streams,
phase tokens, inputs and peripheral states.

```sh
uv run pytest -q -s tests/test_phased_link.py
```

This proves a serial primitive, not a Pokémon trade or authentic evolution.
There is no game-state editing, ROM asset, network execution or idle skipping.

## Paired-profile evidence

Both streams contain 394 instructions / 14,193 generated tokens each. Eight
cable edges complete the byte exchange; total clock including setup/tail is
4,196 T-cycles. First execution including machine setup and the in-flight disk
snapshot took 48.787986 s; execution plus exact tail replay and schedule-mismatch
recovery tests passed in 93.65 s. Compile/emission fixture setup is outside that
first-run timer. No comparison to the old boundary runtime's speed is inferred.

- Left CPU trace: `b69b68f932f9733c328e65de1f0448e5cecc673f8717115c2da14c99e66d51ad`
- Right CPU trace: `1f26bb5e53b88746b11664f94800503ef1b16ff10ab8110eb02ecf429b506b60`

Generated-duration mismatch and paired IRQ/stack/ACK cases also pass. Selected
single-machine snapshot, timer, write/IRQ and stock HF regressions passed with
them (9 tests, 126.11 s). This qualifies the generated bus scheduling and fixed
512-T serial edge ABI; silicon serial divider-phase behavior remains unqualified.

## Independently scheduled full-phase peers

`qwengameboy.async_link.PhasedLinkedMachines` advances each CPU through its own
emitted fetch length, read/write phases and total duration. Its explicit states
schedule protocol commands, not guest opcodes. A common `Link` T-cycle clock
advances to the next peer event. An instruction boundary on one peer can coincide
with an operand fetch, memory sample, write or internal-cycle tail on the other.

```python
from qwengameboy.async_link import PhasedLinkedMachines

link = PhasedLinkedMachines(left, right)
completed = link.step()  # (peer_index, generated_fields, continuation)
saved = link.snapshot()
link.restore(saved)
```

`step()` reports instruction completion after its clock tail. A model can have
already generated its record while that tail is pending; it cannot begin its
next instruction early. Snapshots retain the event stage, future deadline,
instruction start, consumed-input cursor, remaining generated bus schedule,
pending result, both complete recurrent/convolution states and cable state.
No Python generator/thread stack needs to be reconstructed. An undefined opcode
or invalid schedule stops the driver; restoring a healthy checkpoint is required.
STOP is terminal for this bounded fixture API; HALT continues on the common
clock and can wake on a timer IRQ. Silicon STOP oscillator behavior is not proved.

The asymmetric serial fixture delays the receiver startup by four T-cycles and
adds a NOP to each polling iteration. Actual CPU streams contain 394/468
instructions and 14,193/16,857 generated tokens. Both store the opposite byte
(69/96), with eight cable edges and total common clock 4,212 T-cycles. Every
commit matches its independent CPU reference. Disk replay from a point inside
both an instruction and serial byte reproduces all commits, phase inputs,
peripheral states and cross-peer instruction completion order.

First execution including machine setup and snapshot: 51.813490 s; compile/emission
fixture setup is outside that timer. Asymmetric execution/replay plus the
independent-fetch-length mid-instruction snapshot test passed in 104.71 s.
The paired/asymmetric workloads differ; their wall times are not a speedup claim.

- Left CPU trace: `b69b68f932f9733c328e65de1f0448e5cecc673f8717115c2da14c99e66d51ad`
- Right CPU trace: `ccba04aa5c0a1befca4776795f6eb2633682cfecbf5fbb156e842a758dc6a0fa`

Independent IRQ/stack versus normal data reads, HALT/timer wake and the
single-machine DIV-read disk regression pass (3 tests, 8.81 s). The halted peer
receives the timer reload at T=20 and completes its ISR STOP at T=44 while the
other CPU continues to T=56. These qualify explicit cases under the disclosed
peripheral ABI, not arbitrary game or silicon link compatibility.

Generated-record/clock-tail disk replay and undefined-opcode failure/healthy
restore also pass (2 tests, 5.81 s). A pending generated record is neither
recomputed nor retired early on restore. All production CPU datapath logic
remains in the same emitted weights; the new scheduler only drives their ABI.

## Disconnected transfers

A standalone `Machine` now advances an internal-clock serial transfer without
requiring a `Link`. The disconnected input is high, so eight shifts receive
`FF`, clear SC's start bit and request the serial interrupt. External-clock
selection waits for a cable clock. `Link` disables the standalone clock and
uses the same shift implementation, sampling both outgoing bits before either
peer shifts. This prevents double clocking.

This retains the existing SC-relative 512-T edge ABI. It does not qualify
silicon reset/divider alignment: the pinned Mooneye boot-clock experiment
specifically distinguishes reset phase from transfer-start phase.
Pinned sources:
[Pan Docs serial](https://github.com/gbdev/pandocs/blob/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/Serial_Data_Transfer_%28Link_Cable%29.md),
[Mooneye boot clock](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/serial/boot_sclk_align-dmgABCmgb.s).
The local fixtures are original; no upstream test-ROM pass is claimed.

Peripheral snapshot schema 7 distinguishes this new standalone behavior.
Serial-idle schema-6 states remain admissible. Active schema-6 states reject
before machine or peripheral mutation because their original standalone/cable
clock ownership is ambiguous. Schema-7 in-flight bytes replay exactly.

The actual emitted standalone fixture writes SB/SC, HALTs, services serial IRQ
0058 with RETI, stores the received `FF` in recurrent WRAM and STOPs. All 1,033
CPU records and bus phases match the independent scalar checker, including
completion at T=4,136 and total T=4,204. Optional fixed-point reuse accounts for
952 records; the IRQ and post-wake instructions execute physically in weights.
CPU trace SHA-256:
`c9d9884001f0cfccc7b471aadba7df1608a9a26a2c54c230e399da49ff6067c0`.
Standalone, snapshot-admission and peripheral checks: nine tests, 7.42 s.
Both full-phase link schedulers, timer, DMA and STAT regressions: 28 tests,
128.86 s. The paired and asymmetric exchange/replay traces remain unchanged.

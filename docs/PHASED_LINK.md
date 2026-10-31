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
General asymmetric full-phase scheduling remains a follow-up, required before
claiming arbitrary commercial-game link compatibility.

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

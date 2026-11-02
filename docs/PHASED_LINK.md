# Paired serial through emitted bus phases

## Opt-in divider cable

Both phased schedulers now admit peers explicitly constructed with
`serial_timing="divider"`. Both endpoints must select the same profile. Their
free-running serial latches toggle on DIV bit7 falling edges, with normal data
shifts every512 T; generated DIV/SC writes can
also produce a cable edge. The internal sender's output bit remains latched
across an SB rewrite until its next shift or internal SC start. Only bits,
serial MMIO and IRQ events cross the cable; CPU instructions stay in weights.
The retained pinned SameBoy license and adaptation are in `PROVENANCE.md`.

`Link.write(peer, address, value)` applies generated stores with explicit
transport for write-induced edges. `Link.tick` advances both peripherals to
the same T before delivering a divider-induced edge. Transport callbacks are
local arguments, never serialized machine state. The synchronized scheduler
drains both endpoints after a write batch so an opposite-endpoint change
cannot disappear before either CPU commits. Legacy instruction-start
schedulers still reject divider timing; the existing fixed512-T cable remains
the default. Existing loaded workers keep their original behavior.

Peripheral-only comparisons cover four start alignments and both internal
master orientations, checking every four T against the pinned independent
pair. Eight actual paired emitted-weight cases additionally check every CPU,
status/timer/IF/IE and raw-clock boundary, separate scalar/access results,
SB/SC and bit count. They include normal transfer, DIV/SC rewrites and a
mid-transfer SB overwrite. Both CPU streams have matching schedules, LCD off
and interrupts disabled; the independent pair is stepped left to right and
compared only after both reach the joint instruction boundary. No clock is
fitted or CPU state adjusted.

Each actual case saves after the third cable edge and executes the restored
numeric tail with scalar/access checks. Its numeric bits/position, host,
scheduler and all CPU/input/phase traces equal the original C-checked tail.
Schema23 retains the output latch. Older active disconnected divider snapshots
remain usable standalone, but a missing line latch rejects cable admission
rather than inferring a transmitted bit. Mixed profiles, dual internal masters
and incompatible saved states reject before peripheral advancement.

These are original homebrew qualifications. They establish neither an
arbitrary asynchronous independent comparison nor a commercial trade or linked
PPU fidelity. The existing end-of-M serial comparison's four-T gap remains an
explicit expected failure; precise positives here use start-of-M sampling.

Twenty focused cases pass in 403.34 s, including actual stock-HF versus native
execution of a write-induced edge and received-byte readback. That case checks
29 retirements per CPU at T336 in each backend, with identical complete
CPU/phase/input/host state and generated positions/tokens. Two native token
synchronized cases check the opposite endpoint's received-byte delivery in both
master orientations. The eight prepared packet cases check 15,944 original CPU
records in total, plus restored tails. A further125 regressions pass with three
existing expected failures in220.27 s. Ruff/format/diff checks pass. These are
functional validation costs, with existing local jobs present, not performance
measurements.

### Full-memory divider qualification

The same original SB-overwrite proof also passes both master orientations
through the retained1 MiB MBC3 bank with all388 DMG/cartridge RAM pages. It
checks4,048 original CPU records against independent joint-boundary CPU/raw
clocks, serial bits/count and scalar/access results. A further2,560 actual
restored records preserve every numeric bit, position and complete host,
scheduler and CPU/input/phase traces. Each orientation reaches8 cable edges
at T4080. No commercial data or learned model is used; the LCD stays off.

CPU bank SHA-256:
`50c692fba76d577cfe80cebe6a9ac1a8b84b21825f1776232742ef3a88bb3573`.
Private proof report SHA-256:
`b63563dce587bfd330f194b1b5238d5ec5e270d8cec2c53e41bcc31a73409df3`.
All36 captured runtime/test files remain unchanged. Both cases pass in40.67 s;
the complete wrapper takes42.464572 s, including setup/checking/snapshots. These
are functional costs under existing local contention, not steady-state timings.

Reproduce with an explicitly supplied, compatible local emitted checkpoint:

```sh
QWENGAMEBOY_DIVIDER_CHECKPOINT=FULL_MEMORY_BANK \
  python -m pytest tests/test_divider_link.py::test_optional_full_memory_divider_pair -q -s
```

Absent that explicit bank the two optional cases skip, without downloading or
compiling one. Incompatible capacity/pages/bus profiles fail before execution.
The fixture refactor also passes all eight original32 KiB cases in33.00 s;
their ordinary run skips the two full-memory cases as declared. The previously
qualified stock-HF and token programs are unchanged.

## Existing emitted phase contract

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

## Beginning-of-M-cycle linked integration

Both schedulers now follow the checkpoint's sampling profile. Shared `Machine`
profile constants specify fetch edges and permitted generated read/write offsets.
The host still follows actual emitted schedules and never decodes instructions.
`PhasedPair` rejects mixed sampling profiles before forwarding either model;
`PhasedLinkedMachines` schedules each peer's own fetch edge independently.

Both end-of-M and start-of-M profiles pass matching and asymmetric serial
exchange, in-flight disk replay, IRQ/stack service, timer/HALT wake, pending
clock tails and failure recovery. The serial checkers now derive every access
clock from the independent scalar CPU, rather than applying all peripheral
feedback before the instruction. Two CLI profiles also serialize their
coefficient metadata and execute a four-record / 147-token / 36-T original
program in a fresh process, with full DMG address capacity and 32 KiB ROM.
The combined run passes 24 tests in 783.24 s. A strengthened paired IRQ access
checker passes both profiles separately (2, 28.73 s).

Start-of-M matching streams retain 394/394 records and 4,196 common T-cycles;
asymmetric streams retain 394/468 records and 4,212 T-cycles. Both receive
69/96 after eight cable edges. Their first execution including setup/snapshot
takes 68.309595 / 73.555475 s during concurrent functional/reference work;
these are not isolated throughput comparisons. The asymmetric receiver's
intermediate CPU trace changes with the sampling edge, as independently checked:
`6f4349b39747c2a7946e3cf49a29f4e273fb10fe5eb1c9bb158fd7c826f97a26`.
Exact replay comparisons are within each profile, not between different clocks.

An additional mixed-profile probe sets the disclosed initial DIV phase so it
changes at T=10. The two actual CPUs sample at T=8 and T=12 and store 0 and 1,
respectively, matching independent access timing in both peer orientations.
A disk snapshot taken inside the other CPU's instruction reproduces every
numeric model-state bit, position, commit, phase token, input and host state.
This qualifies selected mixed-profile scheduling, not a mixed-profile commercial
serial session or an authentic Pokémon trade. Silicon serial divider phase and
STOP oscillator behavior remain unqualified.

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

## Separate C byte oracle

`ReferenceLink` builds `tests/oracles/peanut_link.c` around the unchanged pinned
Peanut-GB CPU. Two isolated C contexts execute original guest programs, with a
callback transport exchanging only their emitted serial bytes. Neither C CPU
supplies results or bytes to a compiled CPU. The actual host-bit link and scalar
phase references run separately, then compare received SB, SC, interrupt flags
and guest WRAM markers against the C pair.

The byte transport requires one internal and one external clock and completion
on both peers before another transfer. Both-external clocks wait; dual internal
clocks reject. Unsupported reference execution or transport errors stop further
stepping. A no-wake HALT guard avoids a known pinned-reference fast-forward hang.
This is a byte-level check: the pinned CPU's per-context serial counters do not
provide shared eight-edge timing. Late-start partial bytes, silicon divider
phase, HALT timing and commercial trade remain unqualified. The production
bit transport retains its separately checked edge/time contract.

```sh
uv run pytest tests/test_reference_link.py -q -s
```

The same independent comparison also covers two consecutive guest transfers:
789 actual CPU records per peer, 8,424 shared T-cycles and sixteen host cable
edges. Received sequences are 69/CC and 96/11, with matching C byte results,
SC/IRQ flags and WRAM markers. The whole linked-reference suite passes eleven
cases in 50.64 s. Consecutive-byte coverage does not remove the timing and
commercial compatibility limits above.

## Reference-only prepared peers

`ReferenceLink.from_prepared(left_probe, right_probe)` borrows two already
executed, isolated C contexts. Attaching changes neither CPU registers nor
cartridge/party memory. The owners must remain open until the cable closes;
closing the cable disconnects callbacks without destroying those owners.
Driver clocks begin at zero relative to attachment. These are reference clocks,
not evidence of shared silicon divider phase or compiled execution.

Ports must be idle by default. Explicit `allow_external_wait=True` also admits
waiting external-clock ports, without asserting their prior bit phase. Running
internal clocks always reject. This supports disclosed preparation inspection
without silently resetting a live serial transfer. Ordinary button masks enter
the existing reference JOYP behavior, and read-only pixels/frame counts permit
separate observation. No preparation state is installed by this cable API.

Thirteen tests pass in 45.06 s. Original homebrew checks that attachment preserves
both complete exported states, RIGHT causes only its receiving guest to write a
marker, both frame observations retain the expected stripes, and cable closure
preserves the original owners. Invalid/shared/closed/active ports reject before
mutation. Existing one/two-byte actual compiled exchanges retain their separate
scalar and C-byte comparisons. This adapter remains a byte oracle with explicit
single-master/no-overlap limits; it does not establish an authentic game trade.


## Checked paired continuation and controller input

`PhasedLinkedMachines.set_buttons(peer, mask)` drains pending visible events,
then injects the ordinary joypad input at the shared clock, even when the other
CPU is inside an instruction. Its event cursor advances once; the next phase
cannot inject the same input again. Invalid peer/mask types and a failed link
reject before mutation. Both sampling profiles reproduce complete numeric,
CPU/input/phase and host state after disk restore.

`LinkedValidation` keeps a separate scalar CPU/access checker per peer. It
checks each completed record after that peer's clock tail. A generated record
that is still waiting for its tail is retained separately from the checked
count. Its checkpoint includes both emitted caches, scheduler, independent CPU
and bus states, and input/checked cursors. Reference mismatch stops execution;
reference values never become model results. A healthy checkpoint can restore
the checked route. ROM identity and boundary/cursor admission run before restore.

The private `python -m qwengameboy.linked_proof` runner accepts two qualified
prepared starts or its own checked paired resume. It enforces private output
paths and separates setup, execution and snapshot time. The record budget is
shared across completed peer records; a simultaneous completion can exceed it
by one record. Optional private `--actions` supply paired byte masks and shared `t_cycles`
durations. Inputs apply at the first checked peer completion at or after each
deadline; actual application/completion clocks are recorded. These quantized
inputs do not claim exact reference-controller timing. `--continue-actions`
requires the existing saved controller and preserves its held buttons/deadline;
it cannot restart the initial gesture. A controller-bearing checkpoint rejects
ordinary resume that would lose its plan. The controller supplies only joypad
inputs and never reads game state or edits RAM. Bounded CPU prefixes alone establish
neither a new commercial frame nor a trade outcome.

## Opt-in literal forward tapes

At any healthy phase, `link.enable_forward_tapes()` enables bounded
numeric-cycle qualification independently for each native tensor CPU. It never
skips a host phase or T-cycle. Repeated complete generated records nominate a
period; they do not prove one. An additional physical period must return every
history/recurrent bit and next token to its starting state. Captured per-token
writes then reproduce exact intermediate numeric states, guarded by identical
input tokens. A changed timer, joypad, serial or bus input cancels reuse before
that token and resumes ordinary physical inference. Derived operator caches are
invalidated before that inference.

The tape handles no guest opcode and computes no register, address or ALU result.
It applies opaque addresses and literal bit patterns recorded by the native
arithmetic. Journal capacity, total write count and token count are bounded;
overflow falls back to correct physical execution. Signed zero is preserved.
Opaque journals are executor-owned, expire on rebind/reset/restore, and are never
serialized. Generation, position, next-token and numeric-invalidation bindings
prevent stale tape use. A restored scheduler starts new qualification at its
next complete record, even if its snapshot retains an incomplete peer record.

`memoized_forwards` counts individually replayed forwards. Whole-record reuse
counters are unchanged, since a record can mix physical inference and replay.
The default scheduler still uses physical inference. Qualification covers both
sampling profiles, asymmetric partial records, disk restore, changed ordinary
input, timer IRQ, actual cable IRQ and every intermediate numeric state. A small
physical token sequence also matches unmodified stock HF. The bounded
full-memory comparison and remaining performance limits are in PERFORMANCE.md.

## Opt-in host IO delivery during emitted HALT

`machine.enable_halt_io()` enables a distinct delivery contract at a complete
phased boundary. A generated HALT status permits coalescing host DIV, STAT, LY
and bus-control updates. The host still advances every timer, DMA, pixel and
cable tick. Interrupt, serial, joypad and DMA-memory inputs keep ordinary delivery.
Before a possible interrupt wake boundary or explicit wake input, queued values
flush from the current host state. No CPU opcode, register update, address or
result is computed by this policy. Weights still generate every CPU record;
optional forward-tape reuse still requires full numeric closure.

During HALT the numeric CPU mirror of those three host-owned IO registers may
lag the live peripherals. This is deliberate and disclosed. Eager and coalesced
input traces and numeric states therefore need not agree during that interval.
The admission tests instead require identical CPU records, bus-phase outputs,
complete host state and wake-time IO readback. Physical and replayed execution
of the same coalesced input contract must agree in every numeric bit, token,
position and trace. The independent scalar CPU/access checker remains active.

Enabled machine snapshots use version 5 and retain the pending delivery set and
active mode. Older runtimes reject that version. Default eager snapshots remain
version 4; restoring one disables coalescing. Unknown pending addresses, Boolean
counters, inconsistent active state and a forged legacy version reject before
numeric restoration. This does not change PPU/timer/cable hardware fidelity.

The private paired proof CLI exposes `--coalesce-halt-io` and `--forward-tape`.
The first delivery-policy admission requires complete peer boundaries; version-5
resumes retain it without repeating that flag. Forward tapes are rebuilt locally
and can attach after an asymmetric partial-record restore. Reports distinguish
session tape qualification/reuse, total memoized forwards and pending host IO.
These flags do not establish a commercial boot, frame or trade gate by themselves.


## Opt-in literal atomic record replay

`--atomic-records` implies `--forward-tape`. After ordinary full numeric closure,
a one-record period may additionally qualify for whole-record replay. Admission
requires generated HALT status, no timed CPU bus action or IRQ acknowledgment,
two phase commands at the boundary, six zero-offset emitted phases and a bounded
literal cycle tail. An enabled host IRQ rejects atomic admission. Changed input,
partial tape position, numeric mutation, restore or rebinding expires admission.
The scheduler still drains inputs, advances all host/cable clocks and validates
every completed record/access against its independent scalar reference.

The literal record, phase tokens and command tokens come from physical inference.
Whole-record closure leaves all numeric bits unchanged; only logical position
and trace/reuse bookkeeping advance. Tape metadata is never persisted. Disk
resume must physically requalify. `session_forward_tape.atomic_records` reports
whole-record reuse separately from per-token forwards. Single-machine callers
can use `ForwardTape.step()` at complete boundaries under the same contract.


The single-machine `bootproof` CLI exposes the same `--coalesce-halt-io`,
`--forward-tape` and `--atomic-records` options. Tape replay cannot combine with
idle/periodic policies. Its validator retains the ordinary independent CPU/access
comparison, checked action controller and full private snapshot contract. Saved
pending IO persists; tape qualification is rebuilt after restore. Reports pin
execution commit/source hashes at launch, before loading the emitted executor,
so later coherent commits cannot relabel a running budget's runtime identity.

## Explicit vector-feedback peers

`PhasedLinkedMachines` also accepts independently attached `FeedbackMachine`
instances using `NativeFeedbackExecutor`. The same emitted fetch/read/write
schedules drive their common clock. Vector commit can leave generated CPU
state waiting for the scheduled clock tail, exactly as the token path does.
The scheduler selects a separate `FeedbackTape` for each explicit vector
executor. Its generated input/readout buffers participate in numeric closure
and input matching. Partial-record rebinding expires old process-local tapes.
Atomic HALT replay uses the existing literal closure guards. Vector HALT IO
coalescing is qualified separately below; combined-model ports retain their
separate admission.

Twenty-six vector cases pass in 74.23 s across both bus sampling profiles,
reusing the existing independent phased CPU/access, timer, cable, IRQ and safe
disk oracles. Physical/replayed/atomic peers agree in every numeric bit and
logical position, including external wake and mid-instruction restore. A
full-DMG/1 MiB MBC3 paired ROM/RAM-bank case passes in 76.70 s against token,
physical vector, replayed vector and independent buses. Both peers perform
actual replay; the CPU semantics stay in emitted weights. Six default token
replay/coalescing regression cases pass in 47.98 s. Ruff passes.

These are original homebrew/API qualifications, without a linked speed or
commercial trade result. The private commercial jobs retain their existing
token models, saved state and input scripts.

The private `bootproof`, `prepared` and `linked_proof` runners now select native
token/vector executors directly from their supplied emitted checkpoint. They
retain the same private asset and independent-checking contracts. Reports label
`cpu_feedback`; boot/linked launch provenance also binds `native_runtime.py`,
`feedback.py` and `feedback_tape.py`. `--forward-tape` / `--atomic-records`
select the matching literal tape. Vector legacy idle/loop policies remain
unsupported. HALT IO coalescing is qualified below. Existing token snapshots
are not converted.

Real process-boundary homebrew boot/paired resumes pass for both protocols,
including physical requalification after safe disk loading. The admitted
reference-prepared VBlank loader also passes actual vector execution and disk
continuation. Together with explicit-backend/nonphased misuse guards, this
selection passes ten cases in 156.45 s. These are API/CLI qualifications, not a
new commercial boot or trade result.

Opt-in emitted phase packets also pass the same 26 paired clock/cable cases
across both bus profiles in 65.57 s. The shared `phase_schedule()` interface
consumes compiler-generated timings and exact ACK embeddings, retaining the
canonical phase trace and early host IRQ acknowledgement. Physical, literal
and atomic replay remain equal to independent CPU/access checks. This small
homebrew qualification does not establish full-memory speed or commercial trade.

## Qualified vector HALT IO delivery

Explicit standalone and linked vector executors now admit the same coalesced
DIV/STAT/LY/bus-control delivery contract as token execution, after consuming
all generated feedback. Both serialized phase fields and emitted phase packets
are covered. A pending generated embedding/readout rejects admission; complete
phased boundaries use the existing host-only filter and version-5 snapshot.
The coefficients, exact ACK projection and native arithmetic are unchanged.
Merged vector-bank ports still reject this option pending separate qualification.

Thirty-two paired cases pass in 237.94 s: timer, joypad, serial and PPU wakes,
both bus sampling profiles, both vector protocols, literal/atomic reuse and
timer-case safe disk continuation. Eager versus coalesced execution retains
CPU/access outputs and complete host state; physical versus replayed coalesced
execution additionally retains every numeric bit, position and input trace.
The timer, interrupt, serial and DMA delivery rules remain the existing ones.

Two actual stock-HF/NumPy/native cases pass in 219.31 s. Every stock greedy output
and generated input embedding/readout matches native/NumPy. The latter pair also
matches every numeric state bit through HALT, deferred DIV and joypad wake;
emitted readback observes the current DIV after the flush.
Two native pending-feedback continuation/admission cases pass in 51.78 s.
Six private boot/paired subprocess cases pass in 185.96 s with coalescing,
including token, vector-field and vector-packet disk resumes. Three combined
owner/wrapper guard cases pass in 25.21 s; the new merged rejection is explicit.
Two NumPy pending-feedback cases and one original token DMA-frame compatibility
case additionally pass in 49.66 s.

Two reduced-memory actual packet/DMA frames also pass in 23.57 s across both
bus profiles. They check 18,214/18,213 retirements and all 23,040 pinned C/formula
pixels. The guest performs DMA, reads recurrent OAM back, then HALTs; clocks
continue for a full 70,224-T LCD interval. Both frame hashes are
`66cf926a9839876b9d5f6d78856dc03da48cc5f6350651130480941328dc669c`.
There are 17,550/17,549 literal atomic records, 105,300/105,294 reused forwards,
and 6,774 physical forwards each. Pending delivery remains in the saved host
contract. These are functional homebrew checks, not a full-memory performance
comparison, hardware-fidelity extension, cartridge migration or trade proof.

## Opt-in parallel commit arithmetic

`linked_proof --parallel-cpu` uses two isolated native tensor executors. When
both peers reach a generated-record commit at the same shared clock, two
workers consume those records concurrently. Fetch/read/write phases, peripheral
ticks, cable edges and completion delivery remain on the scheduler's owning
thread. Arithmetic order within each CPU is unchanged. Serial dispatch remains
the default; this does not provide a host opcode interpreter.

`ParallelCommitMachines` is also a context manager. Close it after use, including
exceptions. A worker failure or interruption waits for both workers to settle
before exposing a failed scheduler; continuation requires a healthy restore.
Process-global native diagnostic profiling and parallel execution exclude one
another before mutation. Distinct native executors are required; merged model
ports are not admitted through this API.

The safe snapshot format is unchanged. Serial and parallel fresh loaders can
continue one another's checked CPU/cable state. The report discloses dispatch
and session-only parallel commit batches; thread state is never serialized.
This option does not change coefficient identity, controller bindings or the
host schema admitted during ordinary restoration.

The private real-controller CLI continuation is also checked for 16,384 new
records (8,192 per peer) from the same frozen source. Its original 58-action
plan remains at index8 through T=11,182,524, with unchanged deadline and
coefficient bindings. Both CPU traces and complete numeric-state hashes equal
the serial diagnostic, including the 1,861 parallel commit batches. This
separate bounded output leaves the existing live cable job untouched and
establishes no trade.

`qwengameboy.parallel_benchmark` provides a matched original-homebrew comparison
with no numeric replay. It requires a full-DMG, 1 MiB MBC3 phased-I/O coefficient
bank. Each trial runs serial and parallel dispatch on the same branch loop and
on two complete striped frames; the second trial reverses dispatch order.
Construction and independent CPU/access/pixel checks stay outside execution
timing. Full numeric state, canonical histories, inputs, host state, scheduler
state and cable edges must agree across every run. Worker shutdown is outside
this benchmark's timing. See [measurements](PERFORMANCE.md) for the qualified
lease, counters, setup and limits.

Two direct actual-stock-HF cases additionally compare asymmetric one-tap
phase-vector peers against concurrent native dispatch in both sampling
profiles. A shared first instruction requires a real simultaneous commit; all
retirements and bus accesses are independently checked. Canonical phase/trace/
input/host state and generated positions/tokens match after every scheduler
step. Both pass in 133.59 s. Four mixed-protocol/sampling cases pass in
33.09 s; the benchmark helper's nine cases pass locally and on the lease.


## Isolated phase arithmetic

`ParallelPhaseMachines` extends opt-in commit parallelism to the generated
boundary, fetch and bus commands. The owner drains and filters host inputs
(including a pending HALT wake), logs the exact input tokens, and gathers both
peers' tensor work before dispatch. Each worker advances only its isolated
emitted CPU buffers. After both finish, the owner decodes the generated phase
fields and applies hardware writes. Peripheral clocks, cable edges, input
filtering and completion delivery stay on the owner. Existing commit workers
retain their separate per-peer generated trace/mapper-mirror bookkeeping.

Same-clock rounds stop at each reported instruction boundary; one peer does
not silently start its next instruction before the caller can inspect it.
Snapshots retain the ordinary asynchronous schema and never serialize futures.
Every worker settles before failure is exposed; failed drivers reject further
execution/snapshots until a healthy state is restored. The native profiling
exclusion also applies to phase workers.

The private runner accepts `--parallel-phases`, mutually exclusive with the
existing `--parallel-cpu` commit-only mode. Both are opt-in; serial dispatch is
the default. Reports distinguish phase/commit batches. Saved physics is
independent of dispatch, so a fresh process can resume through another mode.
No guest opcode interpreter or host CPU-result substitution is introduced.
The matched benchmark accepts `--parallel-phases` with setup, checking and
worker shutdown outside steady-state timing. Native phase dispatch, owner-thread HALT wake and fresh-process mode-switch
checks pass. Actual stock-HF cases on both sampling profiles also pass. A clean
eight-vCPU full-memory comparison measures28.031145% lower paired-frame wall
time with nearly unchanged process CPU. All eight produced homebrew images and
74,792 CPU/access records are checked independently outside timing.
[Raw measurements and setup](PERFORMANCE.md#clean-phase-parallel-comparison).


## Commercial phase continuation

The immutable packet source is privately qualified with the same full-memory
coefficients in serial and phase-parallel dispatch. The first512 new combined
peer records, complete checked host/controller/scheduler gates and every numeric
CPU bit agree. Its saved continuation is retained. The original driver then
rejects duplicate HALT-TIMA admission before executing its fresh-loader tail;
this is a setup failure, not a passing whole-driver run. Prior timings were not
retained and are not reconstructed.

Only the failed tail is recovered using two fresh loaders of that saved state,
one serial and one phase-parallel. Both retain the already-admitted HALT-TIMA
contract. Eight new combined records per variant pass independent CPU/access
checking, complete CPU/input/phase/host/reference/controller/scheduler equality
and exact full numeric CPU state. All37 recorded runtime hashes match published
`d623166e81b8fc4ab82502f76808f1795129dc75`. Setup takes24.713871 wall/
23.503846 process CPU seconds; the two checked tail streams together take
0.184064/0.219859 s. These contended combined costs are not a dispatch speedup
measurement. The phase stream uses12 parallel phase batches in this tail.

Saved pre-tail counts are[2,538,672,2,512,913]; final counts are
[2,538,676,2,512,917]. The original58-action controller remains unchanged, as do
all live onward jobs and their newer prefixes. No new cable byte, full frame or
completed trade is established. Saved-state SHA-256:
`c622600dcf282d6cf15f862c68dcfe8ada47d37c75a57cb7eb1ae0611cdd4927`;
recovered-tail report SHA-256:
`c6d37d6548a6325df677e3d8fe00334d7ef5b6cb6dbccf237cebad5a0334b3da`.

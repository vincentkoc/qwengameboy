# Status

## Verified checkpoints
- M1: independent scalar SM83 oracle and explicit trace/token contract. All
  documented base/CB paths, DAA, stack, signed SP, IME/EI/RETI, interrupt priority,
  HALT bug, MBC3 masks/enable and RAM execution are tested. A separately pinned
  Peanut-GB C oracle agrees on the tested base/CB cases and 2,000 random ALU/DAA
  cases. This is not an external ROM compliance-suite or hardware proof.
- M2: actual emitted bf16 Qwen3.5 weights free-run the original 21-instruction
  loop/store/clear/load program. Stock HF checkpoint save/load reproduces every
  generated token. See `docs/BASELINE.md` for measured early baseline.
- Expanded M2: all documented base and CB opcode paths execute in emitted tensors
  and match independent registers, flags, cycles, ordered writes and continuation.
  Arithmetic boundaries, stack/RAM fetch, IRQ/EI/RETI, HALT bug and STOP/wake pass.
  Stock unmodified HF also executes a 7-instruction expanded CB/stack program:
  203 tokens in 57.2371 seconds, identical to the sparse tensor executor.
- M3 memory: packed recurrent ROM, compiled MBC3 banking and all four RAM banks.
  A full 1 MiB ROM + DMG memory configuration runs a 17-instruction boundary
  program: 493 tokens, 204 T-cycles, 37.2640 seconds, 2.78 GB peak process RSS.
  Dense chip size would be 67.33 GB bf16; sparse coordinate payload estimate is
  334.22 MB. Full dense stock loading has not been attempted. See architecture.
- M3 staged host integration: compiled original homebrew draws independently
  expected pixels, handles a timer/HALT/IRQ/ISR, and runs an HRAM DMA transfer.
  Mid-record and disk snapshot replay pass. CPU results always come from weights.
  A new full-frame proof runs 2,985 compiled instructions across all 70,224 LCD
  T-cycles, matching the independent CPU, C renderer and explicit pixel formula.
  Setup 3.1218 s, execution 128.7052 s; see `docs/FRAME_PROOF.md`.
- M5 serial primitive: two isolated compiled CPUs exchange bytes over a host-only
  cable; both full commit streams match independent reference instances. Eight
  edges / 4,096 cable T-cycles, 22,852 generated tokens, 184.1293 seconds. The
  baseline uses synchronous streams. A second common-clock scheduler also passes
  asymmetric 397/394-instruction streams and in-flight disk snapshot replay
  (176.7962 seconds including tail replay). No game trade claim.
- Standalone safe sparse checkpoint reloads without graph compilation. Full
  memory file: 334,916,356 bytes; fresh-process CLI store/load execution passes.
  Full safe snapshots retain recurrent/convolution, decoder and peripheral state.
  See `docs/RUNTIME.md` for commands and proof boundaries.

## Runtime acceleration checkpoint
The generic native emitted-tensor kernel reduces the same full-memory boundary
program from 32.8917 s to 4.9366/5.0640 s and store/load program from 9.8564 s to
1.4473/1.4533 s. Full trace hashes and independent CPU comparisons match exactly.
Setup, ROM initialization and seed costs are separated in `docs/PERFORMANCE.md`.
Native code executes tensor arithmetic only; no CPU interpreter is substituted.
CLI selects native by default, with the NumPy backend retained for comparison.

## Validation
The full base/CB emitted path matrix passed in 544.73 seconds; the corrected
five-vector IRQ fixture passes separately. Stock expanded CPU, stock 1 MiB ROM
probe, C oracle and boundary capacity execution are separate fidelity surfaces.
Integration passes cover expected pixels, HRAM DMA with mid-record replay,
timer IRQ at cycle 132, synchronous/asymmetric serial, safe weight/snapshot
reload, and fresh-process full-memory CLI execution. Validation used scoped
runs; the full suite was not repeated after every checkpoint. No repo-wide
benchmark or commercial compatibility result is inferred from these surfaces.
`uv run ruff check qwengameboy tests` and `git diff --check` pass.

## Remaining gates and real limits
M3 now has progressive pixels, scroll/window/object timing stalls, line-153 LY
behavior, compiled DMA/PPU bus restrictions and final-M-cycle write timing. The
actual full-frame homebrew proof passes without idle skipping. An optional emitted read-phase protocol now samples data at its last read
machine cycle, preserving boundary IRQ selection. All base/CB decode cases and
a stock HF late-memory sample pass. Optional emitted fetch phases now sample opcode/operand bytes at T=4/8/12;
the optional write profile also selects permission at each write cycle. A complete
fetch FIFO, OAM corruption and DMA collision pixels remain unqualified. Guest VRAM/OAM and
CPU state remain recurrent; host mirrors serve disclosed rendering/DMA only.
RTC, CGB and audio are unsupported. No idle skipping is implemented.

No owner ROM/save has been supplied in the project. M4 Pokémon boot/battle and
M5 authentic evolution/trade require those external inputs; no commercial assets
were downloaded. Independent CPU, homebrew, recurrent capacity and compiled
serial gates above are implemented.
The next external unblock is an owner-supplied ROM/save and its intended private
location; record hash/version privately before commercial reference comparison.
A strict text-screen/button bridge and local-only pretrained Qwen adapter are
implemented. A local pretrained controller ABI smoke passes; no pretrained
gameplay result or fused-weight claim is made.
Language and machine contexts remain separate. The pinned public Qwen3.5-0.8B checkpoint was tested locally; no paid service
or commercial asset is used.
No generated checkpoint, commercial asset, secret or local receipt is committed.

## Read-phase increment
`timed_reads=True` / `timing="reads"` uses emitted READ_TIME/READ2_TIME tokens
and PREPARE/SAMPLE inputs. The host advances peripherals; the circuit captures
recurrent memory and computes all CPU results. DIV crossing a read phase, VRAM
access becoming blocked, and IRQ arrival during a load pass. The 512 base/CB
decode cases (including the 11 undefined-opcode traps) plus four targeted tests
passed in 60.33 s. Stock unmodified HF matches every generated phase and CPU
record token for a late-memory-change load (32.33 s including model setup).
Mid-record disk replay preserves the already-advanced read clock (5.13 s).
See `docs/READ_TIMING.md` for the exact contract and remaining fetch/write limits.
Whole-machine snapshots now use schema 3; older whole-machine snapshots fail
explicitly. CLI now wires its default bus gates and optional read protocol.
Fresh-process full-memory timed checkpoint/run, legacy checkpoint replay, DMA
write timing and native cache fidelity passed together (4 tests, 33.78 s).

## Local pretrained controller smoke
Public Apache-2.0 Qwen3.5-0.8B at revision
`2fc06364715b967f1860aea9cf38778875588b17`, verified learned-weight SHA-256,
chose RIGHT/1 from a text screen observation and an explicit controller-test task.
The original compiled guest woke, read JOYP and stored 14. Every CPU commit
matches the independent oracle: 7 instructions, 203 tokens, trace hash in
`docs/PLAYER.md`. CPU bf16 / 4 Torch threads: load 3.2645 s, language choice
26.8337 s, post-button CPU execution 0.16656 s. LCD stays off in this bounded
ABI smoke; frame duration, gameplay strategy and vision are not proved. An
earlier malformed duration was rejected before input. Learned weights stay
ignored locally; no network is used during the smoke.

## Fetch-phase increment
Optional compiled BOUNDARY/FETCH commands and generated FETCH_STATE/FETCH_LENGTH
tokens now schedule opcode and operand sampling from recurrent memory at
T=4/8/12. The host has no opcode decoder. Targeted timer-byte, DMA-completion,
VRAM-blocking and mid-fetch IRQ cases pass (6 tests, 6.27 s). All base/CB decode
cases and stock HF token fidelity pass for this protocol (93.41 s combined).
The read-only phase profile remains available for exact earlier comparisons.
Fetch/data latches and advanced clock are retained in mid-record snapshots.
At that checkpoint write permission could become stale before its cycle;
the write-phase increment below removes that limit in its optional profile.
Mid-record fetch replay passed in 5.11 s; fresh-process full-memory fetch/read
checkpoint compilation and CLI execution passed in 19.31 s.

## Write-phase increment
Optional emitted write-address/value phases now apply recurrent writes and
select bus permission at each write cycle. Early IRQ acknowledgement preserves
new IF assertions. IF/IE heads update in their actual phase; the final CPU record
does not repeat writes. All 512 decode cases pass (67.36 s); stock unmodified HF
matches a store/load pair and IRQ stack/ACK transition (68.92 s). Targeted VRAM,
DMA-first-write, IF/IE edge, snapshot and MBC3 cases pass; exact scoped durations
are in `docs/READ_TIMING.md`. Legacy runtime/CLI/checkpoint regressions pass
(10 tests, 50.34 s). Initial DMA mirrors now honor seeded mapper state before
the first instruction. Snapshots use schema 4 and retain already-observed phases.
The next proof runs the complete frame fixture under this new bus profile.
The final aggregate CLI counter check passed in 20.21 s: generated token
totals include bus phases and CPU records separately. DMA side-effect replay
passed in 14.14 s and does not restart the transfer.

## Full bus-profile frame proof
The full original frame passes under emitted fetch/read/write phases and early
IRQ ACK: 2,985 exact reference CPU records, 70,224 LCD T-cycles, independently
matching C renderer and coordinate formula. Setup 3.7848 s; execution including
initialization 233.8428 s. Total 125,076 generated tokens = 86,565 CPU + 38,511
bus-phase tokens; runtime input tokens 23,750. The actual LCD interval alone
uses 2,926 instructions / 122,892 generated tokens. Frame hash is unchanged;
new CPU/phase hashes and the comparison scope are in `docs/FRAME_PROOF.md`.
This is the staged bus profile, separate from the unchanged same-program
full-memory acceleration benchmark. No idle skipping or host opcode execution.

## DMG I/O qualification
Optional emitted I/O masks and unmapped read/write gates pass 142 selected
non-audio Mooneye hardware vectors via original compiled homebrew (67.42 s),
with every CPU commit checked independently. The MIT source revision and notice
are retained; this is not an upstream Mooneye ROM-pass claim. Stock HF matches
the masked IF read plus write/IRQ transitions (95.37 s). Reference/peripheral/
raster/checkpoint regressions pass (34 tests, 6.07 s), and fresh full-memory
CLI execution with the profile passes (22.32 s). Peripheral snapshot schema 3
retains the profile. See `docs/DMG_IO.md` for scope and audio exclusions.
The no-backing-page I/O no-op/read case also matches stock HF and native
(48.47 s). Next is a pretrained button-to-full-frame homebrew proof.

## Pretrained button-to-full-frame proof
Pinned local Qwen3.5-0.8B chose RIGHT/1 from the blank text screen and explicit
controller task. The actual emitted guest woke from STOP, computed the sprite
coordinate, drew it and completed all 70,224 LCD T-cycles. Every one of 2,994
CPU commits matches the independent reference; C renderer and pixel formula
match the completed image. Generated tokens: 125,406 = 86,826 CPU + 38,580 bus
phases; runtime input tokens 23,805. Model load 3.348290 s; compiled setup
3.573857 s; pre-input execution 0.208677 s; language choice 25.168347 s;
button-to-frame execution 251.909703 s. Test passed in 287.01 s; both independent
C branch checks passed in 3.01 s. Exact hashes, architecture, reproduction and
private caption draft are in `docs/DEMO.md`. No vision, autonomous strategy,
fused learned weights, commercial-game or public-post claim.
Next: hardware-derived DMA start/restart/source and timer reload qualification.

## Hardware-derived DMA/timer correction
Pinned Mooneye experiments exposed immediate DMA start/restart as incorrect.
DMA now retains the first-cycle bus access, continues the old transfer during
restart delay, activates at M=2 and matches the +644 blocked / +648 completed
OAM read cases through emitted phases. DMG FE/FF sources correctly alias DE/DF
WRAM, with effective-source capacity checks. Seven new DMA cases pass. The
actual compiled TIMA reload experiment matches C/D/E/L = FE/80/7F/7F; timer and
remaining peripheral/write regressions pass (15 tests, 41.39 s). Pending DMA
survives disk replay; legacy DMA replay and DMA-before-fetch completion also
pass (3 tests, 21.96 s). Peripheral snapshot schema 4 records pending requests.
The old immediate-blocking two-store assertion was wrong: the second write
four T-cycles after FF46 is allowed during startup. Details and source pins:
`docs/DMA_TIMER.md`. Next: latch the PPU window Y condition across scanlines.

## Window Y latch correction
The disclosed PPU now latches WY=LY at scanline start, retains the DMG condition
across WY/window-enable changes, clears it on VBlank/LCD disable, and pauses row
counting on hidden lines. Late WY writes cannot create retroactive matches.
Four direct cases plus a 114-instruction actual compiled guest pass; every CPU
commit and the first two scanlines are checked. Window/raster/button regressions:
10 tests, 15.24 s. Unit window/raster/peripheral checks: 12, 0.17 s. Peripheral
snapshot schema 5 retains both window and pending DMA state. Source and limits
are in `docs/FRAME_PROOF.md`; WX glitches/full FIFO remain unqualified.
Next: equal-schedule serial exchange through full emitted bus phases.

## Paired full-phase serial
Two isolated emitted CPUs now exchange 96/69 through generated fetch/read/write
phases on a common T-cycle clock. Both 394-instruction / 14,193-token streams
match independent CPU instances; eight cable edges, total 4,196 T-cycles. First
execution including machine setup and in-flight disk snapshot: 48.787986 s;
execution plus exact replay and schedule rejection tests: 93.65 s. Generated
schedule/duration mismatches fail closed; paired IRQ ACK/stack also passes.
Selected single-machine/stock regressions pass (9 tests, 126.11 s). Exact hashes
and bounds: `docs/PHASED_LINK.md`. This driver requires matching schedules;
asymmetric full-phase scheduling is the next independent gate, now implemented
as an explicit serializable scheduler and awaiting actual-weight tests.

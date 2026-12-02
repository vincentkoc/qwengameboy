# Optional independent bit-level reference

`sameboy_reference.py` builds pinned SameBoy Core solely as a separate test
oracle. Production `Machine` and emitted executors do not import it. Sources
must exist locally and match every public Git blob in
`tests/oracles/sameboy-source.json`; execution never downloads dependencies.
The Expat notice is preserved in `tests/oracles/sameboy.LICENSE`.

The adapter's read-only `frame_events()` distinguishes normal LCD-on, LCD-off,
artificial, repeated and skipped callbacks. It retains the callback's LCD enable
and startup-pending flags outside the guest struct; polling does not advance
clocks or modify CPU, memory or pixels. A pending startup flag while LCD is off
is not itself a visible frame. Original guest execution with a long LCD-off
delay observes three off callbacks, one artificial callback, then a normal blank
startup frame and two normal stripe frames. The two reference instances retain
identical CPU/memory/pixel/clock state whether or not this metadata is polled.

This observer prepares independent LCD-output qualification. It does not change
the production renderer or establish its startup clocks. Pan Docs specifies the
blank first on-frame in [LCD control](https://raw.githubusercontent.com/gbdev/pandocs/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/LCDC.md);
the pinned SameBoy `display.c` also blanks output in its LCD-turned-on state.

Explicit optional acquisition and qualification:

```sh
low-data status
uv run python -m qwengameboy.sameboy_reference --acquire-sources \
  checkpoints/sameboy-reference/1506d8046b411bd61c10cfd23c7c5c694d16535d
uv run pytest tests/test_sameboy_reference.py -q
```

The 51 pinned files total 993,457 bytes. They remain in the ignored cache;
no firmware, commercial cartridge, save or generated library is distributed.
Compiler scratch uses a task-owned temporary directory. Debugger, cheats,
rewind and wall-clock timekeeping are disabled. The adapter selects DMG-B,
no border, and a grey palette. It declares deterministic post-firmware registers
and empty ordinary RAM, including wave RAM; no firmware executes and no game preparation or image
is installed. Battery input must have the exact cartridge RAM size and arrive
before the first guest run. The game loads and validates its own save.

The transport follows SameBoy's separate internal-clock start/end bit callbacks
and external-clock data-bit API. Two reference contexts remain isolated. The
caller steps the lower elapsed clock; `GB_run` returns **8 MHz clock units**.
Frame callback counts include LCD-off/artificial callbacks, so a count alone
does not prove a newly rendered visible frame. Memory inspection is the CPU
bus view, including access restrictions, rather than an unrestricted RAM dump.

Eight tests pass in 36.52 s: both clock orientations and one/two-byte sequences,
an original stripe frame/guest SRAM store, the hardware-derived rapid-toggle
probe and two actual emitted-peer comparisons. Those compiled peers still check
every scalar CPU/access result and the separate Peanut byte oracle; SameBoy
supplies neither CPU results nor serial inputs to them. Received bytes match
69/96 and 69-CC/96-11, with eight/sixteen SameBoy internal bit edges. The timer
probe independently records BC=`FFD9` through guest stores, agreeing with the
hardware observation and compiled start-of-M profile. The old end-of-M timer
mismatch remains disclosed. A separate battery-admission test passes in 4.06 s.

This qualifies selected homebrew bytes, pixels and timer observations. It does
not establish cycle-aligned SameBoy/compiled traces, serial divider phase,
dual-master behavior, commercial boot, prepared trade or an evolution clip.

The optional `frame()` method batches unchanged `GB_run` calls until one
callback or a strict caller-supplied run budget. A partial result retains the
exact CPU state and reports the consumed run calls. Connected peers reject
this method because both clocks need shared scheduling. Counts are run calls,
not a claim that each call is one retired instruction.

`advance_link()` batches both connected reference CPUs, always running the
lower elapsed 8 MHz clock until both reach the same absolute horizon or the
shared run budget expires. It retains partial state and reports each peer
separately. Buttons remain ordinary controller inputs. This avoids Python
per-instruction dispatch during reference preparation; production tensor
execution is unchanged. Both internal-clock orientations match manual shared
scheduling in complete bus views, pixels, clocks and run counts.

The horizon is `max(peer clocks) + interval`, shared by both CPUs. Independent
relative targets allowed instruction overshoot to accumulate across batches.
A skewed-attachment regression first failed with a 104-unit difference; it now
rejoins and retains less than one maximum instruction duration of skew across
100 batches. Instruction-level stepping still cannot establish exact cable
edge/subcycle ordering between two different CPU instructions.


A second original cartridge frame proof now covers guest-driven WRAM/HRAM/DMA,
OAM recurrent readback and all 23,040 visible pixels. Both actual emitted sampling
profiles match independently executed SameBoy pixels and the coordinate formula;
every compiled CPU record/access also passes its separate scalar checker.
Two cases pass in 33.21 s. See FRAME_PROOF.md for counts, hashes, declared entry,
full host interval and the explicit startup/collision timing limits.


## Isolated serial-divider observation

The test-only `halted_serial_trace(1..1024)` samples SB, SC, IF, raw DIV counter,
master-clock latch and serial bit count at four-T boundaries. The guest must
have executed HALT with IE=0; connected peers, STOP, invalid counts and closed
handles reject. It advances peripherals only, leaves `run_calls` unchanged and
adds eight 8-MHz clock units per sample. A full 1,024-sample observation agrees
with 1,024 ordinary halted guest steps in complete memory and reference stats.
It cannot serve as a guest CPU executor or a linked playback accelerator.

Original guests clear LCD/IF/IE/SB/DIV, execute a chosen number of NOPs, start an
internal serial transfer and HALT. Four relative observations match every
SB/SC/IF/counter/clock/count transition under the divider-bit-7 falling-edge and
master-clock-latch contract:

| NOPs | DIV at HALT observation | First shifted bit after observation |
|---:|---:|---:|
| 0 | 28 | 484 T |
| 1 | 32 | 480 T |
| 17 | 96 | 416 T |
| 62 | 276 | 492 T |

All eight shifts are observed, subsequent edges are 512 T apart, SB becomes FF,
SC clears bit 7 and IF requests serial IRQ. This characterizes pinned SameBoy
DMG-B at M-cycle resolution, not silicon sub-T timing. The production host's
existing fixed-512-T-from-start ABI remains separate and unchanged; these data
prepare a future explicitly qualified divider/latch profile. The active
commercial link run keeps its original timing contract.

Initial five characterization cases pass in 4.59 s; adding connected-peer
rejection and checking existing line-153 reference observation gives eleven
passing selected cases in 5.10 s (two emitted line-153 cases excluded). No game
assets or guest state edits are used.


## Opt-in disconnected divider profile

`Machine(..., timing="reads", serial_timing="divider")` selects a separate
DMG divider/latch host profile for a reset entry with emitted write phases.
Prepared RAM/VBlank entries and initially active transfers reject: their
serial latch cannot be inferred. The default `"fixed"` profile retains the
existing 512-T-from-SC contract, including all active commercial proofs.

The divider profile toggles a persistent master latch on DIV bit-7 falling
edges, even while inactive. Falling master edges shift active internal
transfers; a disconnected input is pulled high. DIV reset can generate an
immediate edge. SC writes reset the count, clock the old control value if
the latch is high, then store the new control value with DMG readback bits.
Completion clears SC.7, requests serial IRQ and resets the bit count.
Host snapshot v10 retains profile and latch; v6–v9 restore to fixed timing,
subject to their existing active-serial/scroll/LYC admission guards.

Four independently prepared host entries match all 1,024 four-T observations.
Three original cartridges then execute their DIV reset, SC restart or SC
cancellation entirely in actual weights. Start-of-M matches all six raw
peripheral fields at HALT and every following independent observation; every
CPU/access is separately checked. Disk resume reproduces complete numeric
state, CPU/phase/input histories and host state. In all three end-of-M cases,
the independent DIV counter is four T ahead at HALT while the other fields
agree. Those exact alignment checks remain expected failures; no correction
is applied to either bus profile.

A separate actual guest receives FF, wakes on serial IRQ, executes ACK/RETI,
reads SB and writes FF into WRAM in both profiles: 1,023 records / 4,164 T,
966 fixed-point records, completion at T=4,096. CPU trace hash:
`a2f19d4735a82b4c6650999d1fa5b83090afa8b43fb91fac71a9bc8adaf697f2`.
This confirms CPU delivery, not end-of-M silicon alignment.

The scoped serial/raster/LYC/timer/DMA regressions pass 34 cases with three
declared alignment expected failures in 56.86 s. Two new admission cases pass
in 1.90 s; eleven checked linked/controller/packed-history disk cases pass in
39.60 s. All linked schedulers reject divider timing before CPU or restore
mutation. Cable integration, SC/DIV write-induced cable edges, dual-master
collisions and sub-T silicon timing remain unqualified. No linked clock or
commercial run is migrated.


A concurrent DIV reset now preserves the pinned core's timer-before-serial
ordering. The regression starts with both timer and serial divider signals
high, TIMA=FF and seven transmitted bits: TIMA clears first, then the last
serial bit completes and requests IF.3. Four T later TMA reloads and IF.2 joins
IF.3 without losing either request. Mid-reload snapshot replay agrees exactly.
Fourteen selected host/serial regressions pass in 4.53 s. This ordering change
affects only the opt-in divider profile.

The emitted DIV-reset fixture now delays 95 NOPs after SC, placing DIV.7 high
with a high master latch. The reset itself shifts A5→4B and count 0→1.
Start-of-M matches all six independent origin fields and every following
sample plus exact disk replay; end-of-M retains the known four-T offset
(1 pass, 1 expected failure, 14.87 s). The former 63-NOP reset exercised the
reset without producing a serial edge and is not used as edge evidence.

## Read-only CPU/timer boundary observer

The test adapter can return AF/BC/DE/HL/SP/PC, IME, HALT/STOP, the raw divider,
visible TIMA, TMA/TAC/IF/IE and the separate internal TIMA/reload state. It
advances no clocks and supplies no execution input. Repeated queries and mutated
returned dictionaries leave an independently stepped twin reference unchanged.
Visible TIMA uses the pinned core's read behavior: during reload its backing
register already holds TMA while a guest read still returns zero. Comparing
those two different representations directly would give a false mismatch.

An original cartridge resets DIV/IF, starts TIMA at FE with TMA=42, waits using
NOPs and services a genuine timer interrupt. The handler pushes/restores AF,
disables TAC, writes a marker and returns with RETI. Actual start-of-M execution
checks every CPU/access against the scalar oracle and all 47 CPU register/flag/
mode boundaries against SameBoy, with equal total clocks: 396 T. The two declared
entry adapters have different initial DIV/IF, so the additional six timer-field
comparisons begin only at the guest's DIV reset: 35 boundaries. This qualifies
that reset-based interval, not matching firmware/power-on state.

The pending reload has visible TIMA=00, internal TIMA=TMA=42 and no timer IF yet.
Disk replay from record 22 preserves every model numeric bit, next token,
position, host state and CPU/access/input history. Setup/execution, including
the functional disk checks: 3.165114 / 0.909924 s. CPU/phase SHA-256:
`b27f77e9856377ed5b90dd028936b83962f70021fd06b3bd974a7ed7ff497c20` /
`ea63c6e2bfa6d2ac50ee53ec9c5dabc6eac627a94e1aac2d104b2861f1c7d606`.

The HALT-wait variant exposes a known sampling gap. At dispatch record 23,
registers and vector 0050 agree, but the boundary-sampled host is at T=212 and
SameBoy at T=216. The test accepts only that exact four-T difference, 20-T
generated IRQ record and matching register/vector state before declaring an
expected failure. Earlier CPU/access/timer/clock errors still fail normally.
The pinned core samples the interrupt halfway through its final halted M-cycle
and folds that M-cycle into its dispatch call. This observation does not justify
adding an unconditional HALT wake delay: the hardware-derived
[NOP/HALT comparison](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/halt_ime1_timing2-GS.s)
requires equal dispatch timing. Silicon sub-T IRQ sampling remains unqualified.

The strengthened selection reports two passes and one expected failure in
11.45 s. The earlier version that omitted timer samples is excluded from this
timer proof. No compiled coefficients, production peripheral rule, active
commercial clock or controller is changed by this test adapter increment.

## Reload-window writes and the oracle's IF limit

The pinned hardware-derived TIMA/TMA bodies are shared with two additional
valid 32 KiB cartridges. Their guests reset DIV/IF and disable the LCD before
the timed body; actual start-of-M weights execute every instruction. All CPU
registers, mode flags and cumulative clocks match SameBoy at every boundary.

The TMA case passes all six visible timer fields at 162 synchronized boundaries:
171 CPU records / 972 T, with two visible overflows and two sampled reload
windows. C/D/E/L is FE/7F/7F/FE. Setup/execution: 1.938518 / 1.265057 s.
CPU/phase SHA-256:
`dee9c9c1178bfd9cac04fd6f80599ef415c0578157079a024b4afee6f7472c87` /
`1b738554b8721404ba30a23940a0b8960391708c3f57c43a353b08a07c2771e8`.

The TIMA case completes all 161 CPU records / 884 T and the hardware-derived
FE/80/7F/7F result. Five visible timer fields match at all 152 synchronized
boundaries. IF alone differs on exactly records 84–120, T=488–664: host IF=0,
SameBoy IF=4. The retained pin's TIMA write updates the register without clearing
`GB_TIMA_RELOADING`; its subsequent state advance still requests IF.2.
The host retains [documented cancellation behavior](https://raw.githubusercontent.com/gbdev/pandocs/89f82b2181dac4e335bbbdd1451534e6b3a716cf/src/Timer_Obscure_Behaviour.md#timer-overflow-behavior):
a TIMA write in the overflow window prevents reload and the timer interrupt.
Production timing is not changed to match this oracle discrepancy.

The TIMA test declares an expected failure only after checking the complete
CPU/access run, hardware result, all other timer fields, exact clocks and the
precise 37-boundary IF pattern. Earlier/different errors fail normally. No
boundary samples fall inside its reload window; that coverage is supplied by
the separate TMA case. TIMA setup/execution: 2.952052 / 1.168557 s.
CPU/phase SHA-256:
`3729a87f109e4e55b9c5cb69bc2e388777bdcb7f6e16a451c9d04a13547a15e6` /
`90400fbb5a5262d274d797cbf19fe8b05294de6295af4830bead281482b69a5d`.

The two independent cases and four unchanged hardware-observation regressions
report five passes and one guarded expected failure in 29.14 s. This qualifies
the stated sampled boundaries; sub-T write edges remain outside the claim.

## PPU-only generated-bus replay

`SameBoyPPUTrace` is a separate reset-entry peripheral checker. It decodes
emitted W1/W2 address/value families and generated interrupt acknowledgements,
then applies those bus attempts at their recorded T-cycles to pinned SameBoy.
Blocked attempts are retained so the independent PPU applies its own access
rules. Host PPU events, DMA result bytes, read answers and pixels are excluded.
`GB_advance_cycles` advances peripherals; `GB_run` is disabled in this mode.
No oracle output enters the compiled machine.

### Optional LCD clock profile

`lcd_timing="dmg"` is distinct from first-frame output blanking. It models the
short first LCD-on line, LY readback preceding mode 2, the one-T OAM IRQ pulse,
the later HBlank IRQ edge, VBlank entry and the line-153 comparison sequence.
The first wrap is enable+70,222 T and subsequent wraps are 70,224 T apart.
Normal VBlank callbacks occur at enable+65,663 T and +135,887 T. The profile is
reset-entry at construction with emitted reads/writes; snapshots retain its latches in
peripheral schema 14 (current schema 15 also retains the access ABI). Existing
states restore their legacy clocks.

An existing checked run can select clock and output profiles with
`Machine.configure_lcd_while_off(timing="dmg", startup="dmg")` after a complete
LCD-off retirement. It rejects an active LCD, partial CPU phases, pending clock
intervals or uncleared PPU latches/pixels. It changes no CPU tensor, input or
phase history, returns the cycle/retirement count and prior/selected profiles,
and invalidates idle-cache bindings. Retain that declaration in proof provenance.
`bootproof --resume ... --configure-lcd-off dmg` performs this admission and
records the declaration in its report and checked capture provenance. It never
retimes a prepared active scanline or guesses a PPU phase.

The test adapter's read-only `signals()` returns LY/STAT/IF, IRQ latches and
independent read/write bus gates. Eight original cases compare the first five
signals every T-cycle through two intervals, with separate LYC values and IRQ
enables. Four original single-color raster edges check all pixels. Neither
oracle CPU execution nor oracle output enters the machine. Actual compiled
palette-priority guests independently check all retirements/accesses and both
captured images against the PPU-only replay under each compiled bus profile.

This clock option alone does not qualify split read/write access gates: at steady
line 5, dot 77, SameBoy blocks VRAM reads but admits writes while public mode
still reads 2. The default coupled BUS ABI cannot express this difference. A
test retains that exact gap. The separate compiled `split_bus` option addresses
these edges as documented in TRACE.md. DMA/PPU overlap and OAM corruption remain
outside this profile's independent qualification. Active STAT writes require the
separate opt-in transient profile below.

The checker reports every callback's type, LCD-enable/startup flags, time and
pixels. It neither searches for matching images nor equates callback clocks
with host capture clocks. Its initial qualification uses explicit post-firmware
reset entry; it does not import a prepared CPU snapshot. Bounded callback
storage fails on overflow. Malformed, reordered, orphan and partial generated
writes fail before any C state advances; a checker cannot replay twice.

An original collapsed-palette priority cartridge supplies two actual emitted
frames in each bus profile: startup white, then the computed object/BG image.
All CPU/access retirements pass independently. The PPU-only checker consumes
199 generated writes, executes no CPU instruction, retains the initial CPU
registers and matches both complete frames by normal-callback ordinal. End/
start execute 35,513 / 35,512 records over 143,696 / 143,692 T. Callback times
are 68,911/139,135 T and 68,907/139,131 T; these are reported independently,
not claimed equal to host VBlank edges.

Generated-write SHA-256, end/start:
`573d4fbde1cc0a849d35d2bea1932097d09738a82d0710fa373cf9c0332d7150` /
`05df90c27071ccbd60e637a3c04e444fbf9a936b57188984d2f431044ba6c9db`.
Frame hashes are `46e2096b907947368d310929303a04005b39c4a278e3a7de2225c355b4522694`
and `1c84b6d12564a32ed4e68aca35263032ed2094dac0127f110c6a36d19e1c4fa6`.
The two actual cases plus 13 parser cases pass in 35.64 s. The final capacity,
lifetime, admission, parser, callback and existing CPU/serial selection reports
31 passes in 53.98 s. This qualifies the checker and original stable frames;
commercial prepared animation and dynamic raster edges remain separate gates.

### Declared memory across a generated LCD power reset

The checker can also receive a declared 65,536-byte guest memory image. It
copies only 8 KiB WRAM, 8 KiB VRAM, 160 OAM bytes and seven display registers,
with the independent LCD initially disabled. No source pixels, CPU registers,
timer phase or inferred PPU latches are installed. Before any trace advances,
admission requires one later generated LCD-off/on cycle with at least 70,224 T
off and two complete frames after enable. Only WRAM/echo DMA is admitted in
this mode; ROM/cartridge-RAM DMA would need additional mapper initialization.
Initial/pre-power and first-on images are excluded from comparison. Callback
storage and ordinal accounting remain unchanged.

Sixteen parser/seed/admission cases pass in 4.37 s. They include DMA reading the
seeded WRAM into the independent OAM, startup/second-frame formula pixels,
missing/short/multiple power resets, unsupported DMA, invalid memory and a
second seed. Two final declared-memory/reset/observation cases pass in 6.08 s.
Read-only position observation exposes pinned internal line/fetch counters and
guest-visible LY/mode; these counters are not assumed to equal hardware dots.

A private diagnostic replays the immutable continuous-evolution trace: 18,529
generated writes through 2,728,476 T, with 7.996069 s setup and 1.405682 s replay/
comparison. The original prepared-source hash is rechecked; its separate C
preparation replay remains recorded. The generated power epoch fixes all
21 post-enable normal ordinals without an image search. Seventeen of the 18
recorded captures match every pixel. Capture 23 alone differs at (140,10),
emitted shade 1 versus independent PPU shade 0. The original older-renderer
failures remain intact. This is a PPU-only diagnostic, not a passed animation
or verified-clip gate; its one-pixel timing difference remains under study.

### Captures after a checked inactive clock change

`python -m qwengameboy.ppu_capture_compare` binds a private prepared source,
checked snapshot and canonical capture manifest before replaying actual emitted
write attempts in the pinned CPU-disabled PPU. It requires the DMG clock and
startup-output profiles, one generated long LCD-off/on reset, and two complete
post-enable frames. Only declared video/WRAM bytes initialize the checker.
Pre-reset captures reject. The generated enable cycle fixes every later normal
callback at `enable + 65663 + 70224*i`; the first carries the startup flag.
Every callback must lie inside its recorded checked-retirement capture bounds.
There is no pixel search, phase fitting or reference-image import.

Pass `--source`, `--checked`, `--capture-manifest`, `--sameboy-sources`, the
verified private `--manifest`/`--name`, and `--private-report`. A failed pixel
comparison writes its private diagnostic and exits nonzero. The receipt binds
both source files, ROM, complete CPU/access hashes, emitted-write digest,
capture manifest and independent pixel hashes. This is a PPU proof; C source
preparation and final CPU/state comparison remain separate.

`clip_export --ppu-comparison` accepts that receipt while retaining every
existing final C preparation/state/pixel guard. All captured PNGs must agree
with the independent PPU. The encoded GIF uses those original compiled-host
pixels and still requires a complete lossless decode round trip. It remains
segment playback at a review cadence, rather than an uninterrupted boot or
full-animation claim. The default whole-C capture comparison route is unchanged.

The actual DMG-clock commercial continuation now passes all 21 newly captured
post-reset images, totaling 483,840 pixels. Its checkpoint retains 570,088 checked
records and 2,728,476 T; the independent PPU replays 18,529 actual generated writes.
The declared LCD-off/on epoch fixes all callback ordinals. The source checkpoint,
checked checkpoint and complete capture/CPU/access histories are hash-bound.
No missing or different captures remain in this selected run. This is new actual
execution with the checked inactive clock change; earlier failed diagnostics
remain intact.

A separate pinned C preparation/final replay passes the final pixels, five state
bytes and both 176-to-178 species transitions. The private review GIF contains the
21 original compiled-host captures. Its complete decoded frame count, order and
483,840 pixels match exactly. The 10 fps review cadence is not inference speed.
The source remains reference-prepared, and this qualifies the captured post-reset
segment rather than a full animation, uninterrupted boot or trade.

Both original prepared homebrew guests reach their own LCD-off boundary, select
the DMG profiles, and emit seven new captured frames each. All 14 frames match
the independent PPU, including startup blanking and the visible palette redraw;
both final images also match the independent coordinate formula. The two CPU
bus profiles retain 152,570 / 152,569 checked records and 647,948 / 647,944 T.

### Optional one-T STAT conflict timing

`Machine(..., lcd_timing="dmg", stat_timing="dmg")` selects a separate STAT
transient profile. The default stays `legacy`, including restored older runs.
The pinned `Core/sm83_cpu.c` DMG conflict sets transient enables for one T, then
writes the requested byte. It also suppresses the OAM enable at a particular
HBlank/OAM boundary when the old HBlank enable blocks it. A PPU-only adapter
isolates that peripheral conflict and its delayed write; it never calls the C
CPU. Select `SameBoyPPUTrace(..., stat_writes="dmg")` to replay those conflicts.
The existing `raw` checker remains available for ordinary register writes.

The host preserves requested STAT readback and records a separate transient
mask/deadline for IRQ evaluation. No CPU read can share its own write edge.
The qualified mask spans the next PPU edge and expires afterward; an active
STAT/LYC write can also evaluate a newly entered HBlank immediately. This fixes
the concrete false IRQ at line 1, dot 254 after a zero write at dot 251. The old
four-T transient remains the default compatibility behavior.

Peripheral schema 16 records `stat_timing` and `stat_write_mask`. New DMG latches
require an enabled LCD, a one-T deadline and a valid exceptional-edge position;
older schemas cannot carry guessed new latches and restore as `legacy`. A
checked inactive boundary can select the option with
`configure_lcd_while_off(..., stat_timing="dmg")`, or
`bootproof --resume ... --configure-lcd-off dmg --configure-stat-off dmg`.
The declaration binds the previous/selected profile while CPU tensors, position
and histories remain unchanged. Existing active runs are never retimed.

The independent matrix covers 360 old-enable/request/edge combinations and
eight T-cycle samples per case, including the corrected final line-153 edge.
Another 128 active LYC-write cases cover IRQ recomputation and unavailable
comparison windows. Both actual emitted original guests retain all scalar CPU
and access checks, 35,145 / 35,144 records and 140,836 / 140,832 T. Their guest
stores IF=`E0` (no STAT IRQ) and marker 42; both values and the visible frame
match the independent full C guest. Startup blanking and all 23,040 second-frame
pixels also match the CPU-disabled generated-write replay and coordinate formula.
Exact 32-retirement disk continuations pass. The start-of-M case additionally
selects the profile after its fourth checked retirement at T=36.

The capture comparison selects the STAT replay matching the recorded host
profile and rejects receipts declaring another conflict model. This does not
qualify unrelated timer, OAM-corruption or DMA/PPU-overlap behavior. Raw
peripheral DMA writes expose phase differences from the separately qualified
full-C instruction-boundary DMA tests; no blanket timing shift is applied.

`SameBoyReference.begin_write_trace(capacity=...)` enables a bounded read-only
observer before any execution. `write_trace()` returns attempted addresses,
values and absolute callback clocks in upstream 8-MHz units. The callback always
allows the upstream write; bus blocking and transient register writes remain
visible. Overflow rejects rather than returning an incomplete proof. The
observer and CPU-disabled PPU mode exclude each other.

An observed/unobserved pair has identical CPU, clocks, raw DMA, memory and
pixels on both original HRAM DMA guests. Actual emitted start-of-M writes equal
the independent write clocks at T=5,472, or T=5,648 / 5,696 with restart. Their
765 / 796 checked records and pending-DMA disk continuations still pass. This
qualifies the observation and write boundary; instruction-boundary OAM equality
alone cannot establish sub-M copy timing or complete DMA/PPU collision behavior.

## Separate per-T DMA profile

`dma_timing="dmg-cycle"` uses the independently observed first byte at +6 T,
last byte at +642 T and final bus release at +646 T after the emitted write.
The older `dmg` profile remains the qualified M-boundary timeline. The new
profile also suppresses public STAT mode 2 for the complete warmup/copy/tail
interval while keeping the IRQ mode separate. It requires reset entry, DMG LCD
clocks, split read/write gates and start-of-M emitted phases. Schema 17 validates
the pending source, deadline, data cursor and selected profiles; older snapshots
cannot silently select the new timeline.

The independent per-T matrix checks all 160 bytes and LY/STAT/IF/IRQ latches
over seven line-1 entry dots, six enable masks and twelve restart edges. Actual
full-memory execution separately produces two matching independent PPU images,
the visible coordinate-formula frame and C-checked OAM readback markers. The
pending-pipeline disk continuation preserves complete numeric state and histories.
This is still a disclosed host DMA/PPU. A visible diagnostic identifies eight
stale object pixels for DMA beginning after selection and before fetch; sprite
fetch collisions and OAM corruption remain outside this profile's qualification.

The subsequent `dmg-cycle` renderer separates selected Y/X from tile/flag fetch.
It reads the current DMA OAM word at the delayed attribute clock, before a
coincident byte copy. Pending fetch deadlines live in schema 18; older active
fetches cannot be resumed with guessed latches. Read-only independent fetch
metadata verifies five exact clocks and cannot enter compiled execution.
Eighty visible overlap frames (including multiple objects and edge writes)
match every independent pixel. This qualifies the tested WRAM-source attribute
collisions; general scan-bus latching, VRAM-source conflicts and OAM corruption
remain separate.

An original full-memory CPU guest additionally delays DMA through real nested
instructions until the first visible frame. Its checked pending checkpoint is
continued exactly; both generated-write PPU images, the transient second normal
C callback, the coordinate formula and markers `FF,16,42` match. The first
marker is a genuine blocked mode-3 OAM read, not a raw-memory observation. A
second disk continuation preserves every numeric bit and complete histories.
The complete run has 26,961 checked records / 146,724 T; the actual prefix is
reused after correcting the marker assertion, not replaced with C preparation.

## Read-only preparation observations

`SameBoyReference.boundary_state()` exposes pending EI, HALT-bug/just-halted,
mapper, raw PPU, DMA, serial-count and cartridge-RAM-size metadata. It performs
no bus operation, clock advance, CPU step or state write. The internal
`ppu_cycles_for_line` is an upstream implementation clock, not a host LCD dot
or a complete restorable PPU state. These observations support rejecting
ambiguous preparations; they do not authorize guessing absent latches.

`cartridge_ram()` copies all raw cartridge RAM, including disabled/unselected
banks, without mapper writes or a battery-file operation. The observer admits
0..32 KiB and rejects larger storage before allocation. It includes no RTC
state and cannot set reference or compiled storage. The C entry point also
checks the exact capacity before writing its output buffer.

An original guest writes distinct first/last bytes in all four MBC3 banks,
then disables RAM. Observed and unobserved references retain equal clocks and
CPU state; the copied storage matches every expected byte and does not alias
the reference. Wrong-capacity calls preserve a canary buffer. Zero-RAM,
unsupported-size and closed-reference cases are checked. The initial test
incorrectly assumes disabled RAM reads FF; pinned SameBoy returns its data
bus. The test now distinguishes that bus read from raw storage without changing
the independent oracle. Ordinary RAM preparation remains separate from runtime
CPU execution; no commercial preparation or M4 pass follows from this API.

The final reference/serial/timer selection passes 19 cases in 30.95 s with
the two existing HALT-sampling/TIMA-IF expected failures unchanged. Boundary
observation also checks pending EI, returned-copy isolation and closed-state
rejection. Ruff and formatting pass; generated coefficients and host timing
rules are unchanged.

## Restricted LCD-off preparation

`off_start.capture()` records a reference-only initial condition after ordinary
reference execution: raw 64 KiB RAM/I/O, all 32 KiB cartridge RAM, CPU registers,
mapper fields, divider and observed two-bit window-clock phase. `ram_image()`
copies storage without CPU bus reads or lazy peripheral synchronization. ROM,
selected cartridge RAM and unmapped bytes have separate owners; this avoids
using a full CPU-bus scan that can change the independent oracle's open bus.
Boundary metadata also records held buttons. Neither observer writes reference
state, advances clocks, nor supplies compiled CPU results.

The loader requires a matching MBC3-without-RTC ROM/bank, LCD off with LY/mode
zero, released buttons, inactive timer/serial/DMA and no pending EI, HALT bug,
halted/stopped CPU or timer reload. Complete RAM images are required; memory
overlays are rejected. The declared host entry uses precise LCD/startup/STAT,
per-T DMA, divider serial, split access gates and start-of-M phases. It imports
the observed divider/window phase and resets the remaining idle peripheral
latches. It does not infer an arbitrary running PPU/DMA state from upstream
internal clocks. Existing VBlank/reset-entry guards remain in force.

`off_start.create()` loads initial bytes once and executes subsequent CPU work
through emitted weights. `new_reference()` is an explicitly separate scalar
and bus checker, restricted to the unexecuted initial boundary. No reference
pixels enter the machine; its frame count and image start empty. This is a
prepared continuation, not uninterrupted cartridge boot.

The first direct physical full-memory homebrew run passes 11,748 generated
records / 140,844 T, with six CPU register pairs, divider and elapsed clocks
compared against pinned SameBoy after every record. The separate scalar checker
validates every CPU result and access phase. Two completed host frames produce
the expected alternating-shade image; all 23,040 final pixels match independently
executed SameBoy. Guest-written WRAM/SRAM markers equal 42. A safe disk snapshot
continues with equal numeric state, complete CPU/phase histories and host state.
The direct proof plus source rejection test pass in 512.82 s; this includes
compilation, emission, checking and replay under contention, not a performance
benchmark.

The initial zero-window-phase admission rejects a genuine off boundary with
phase one. The qualified representation now retains that observed phase rather
than inventing zero. A separate legacy DMA rejection fixture is corrected to
omit the later window-phase field when synthesizing schema 16; the failed
surface passes in 2.18 s. Production timing and old snapshot rejection rules are
unchanged by that fixture repair.

A private commercial preparation replays all source fields exactly, including
7,527,236 watched instructions after the ordinary callback recipe. Its first
64 actual compiled records / 780 T match both the scalar/access checker and
precise SameBoy register, status, divider, timer, IF/IE and clock observations.
All 2,685 forwards are physical; no numeric replay or source pixels are used.
The emitted bank SHA-256 is
`34e962ebfbfe0af726d3fd3273d54522d3a9338443d8339343d257cf81edaee8`;
CPU trace SHA-256 is
`496d2a9dd527eccdb8d525ddc8569f5acdb940abbadef43bbd8d807679680739`.
This bounded continuation has zero completed frames and does not qualify M4.

Final loader/observer qualification passes both cases in 523.62 s. It additionally
compares IME/HALT/STOP, TIMA/TMA/TAC and IF/IE at every record, checks the separate
reference initializer, and reports 476,345 physical forwards / zero numeric
replay. The latest held-button admission/checker/bank negatives separately pass
in 4.13 s. A press/release can legitimately change JOYP/IF without advancing
clocks; the observer test checks stability of that resulting state instead of
assuming controller input is inert. Ruff, formatting and diff checks pass.

## Prepared packet protocol and DMA

A second original full-memory guest uses a 32 KiB MBC3 cartridge. Ordinary
reference instructions store tile bytes, DMA source bytes and an HRAM routine
before the admitted LCD-off boundary. Actual execution enables LCD, starts DMA
from HRAM, waits through copying, and reads OAM back. Both the serialized token
bank and the one-tap phase-packet bank execute 400 checked records / 2,028 T.
Six register pairs, IME/HALT, divider and elapsed clocks match SameBoy at every
record. All 160 final OAM bytes match independent DMA; readback markers are
16,16,42. CPU/phase/input histories and complete host snapshots match between
protocols. A checkpoint at record four retains pending DMA; both variants resume
with exact numeric/host/history equality. One test passes in 72.82 s.

This qualifies the new prepared-entry profile through active per-T DMA in both
protocols. It does not add a full-frame or commercial packet-execution claim.
The separate 1 MiB commercial token continuation reaches 16,384 records /
124,604 T with 658,042 physical forwards, zero numeric replay, and every precise
reference/scalar/access comparison exact. Its first 64-record prefix remains
identical. It is still LCD-off loading with zero completed frames. Validation
elapsed is 421.8748 s, including checkers; this is not a steady-state benchmark.
Report SHA-256:
`b6a775524c3fb7171bc5909d56b3e0aa027d5cf4ebe3d85227a5f1cafd4c219a`.

## Fixed HALT sample and IRQ comparison groups

`SameBoyCompare` is a test-only comparator, separate from emitted execution and
the scalar/access checker. Pinned `GB_run` can return a final halted sampling
M-cycle together with interrupt dispatch. The comparator admits only that fixed
pair: an emitted 4 T idle-HALT record with a newly pending enabled IRQ, followed
by exactly one emitted 20 T IRQ record. Before the independent call, the CPU
must already be halted with IME enabled. The independent call must end at an
IRQ vector exactly 20 T beyond the first compiled record. The second record
must then match every observed CPU field and the unchanged raw 8 MHz clock.
No independent call occurs for that second record. Incomplete groups cannot
qualify a checkpoint; no repeated record search or clock offset is permitted.

The original VBlank guest passes 16,425 actual records / 65,772 T, including
one fixed group and the guest-written marker. A malformed second record is
rejected without another reference call. The separate original timer guest
still rejects its known four-T sampling gap: a compiled IRQ20 versus a C24
call has no emitted HALT4 record to group. The two cases pass in 32.65 s.
These checks change no CPU, timer or PPU timing rule and do not resolve the two
older timer expected failures.

The private commercial record 38,333 stops at T=230,800 with a 4 T HALT sample;
SameBoy returns that sample plus IRQ dispatch at T=230,820. A fixed one-record
audit emits the next IRQ20 without stepping C again. All CPU/status/timer/IF/IE
fields and raw clocks then match exactly at compiled record 38,334. The complete
emitted/scalar trace remains unchanged; this establishes comparison granularity,
not an emulator correction. Zero host frames are complete at that endpoint.
CPU trace SHA-256:
`8521ed23efa4a37668fafb8a617d3ae2157daede8b53cb341af0e11fbe870bf9`.

## Compiled LCD power edges

An optional `compile_core(..., lcd_power_edges=True)` rule advances a pure
LCDC power toggle by one T-cycle. The generated circuit reads its own LCDC
storage and requires address FF40 and exactly bit 7 changed. It emits the early
write time for either write slot. Other addresses, unchanged values and
mixed-bit LCDC changes retain the existing schedule. The host consumes emitted
addresses, values and times; it does not decode instructions or choose this
condition. The scalar/access checker independently applies the physical timing
rule to its own decoded store. The option requires start-of-M, DMG I/O and the
FF00 RAM page; the runtime also requires the precise DMG LCD profile.

Pinned SameBoy's DMG LCDC conflict writes an intermediate byte two T before
the generic edge and the final byte one T before it. For a pure power toggle,
the intermediate byte retains the old LCDC value. This gate qualifies that
power transition, not the full active-display LCDC conflict, palette conflicts
or mixed-bit writes. Existing banks retain their original timing and identity.
CPU state is not projected between the old and new timing banks.

An original 32 KiB MBC3 LY-polling guest reproduced the missing edge: a scanline
read returned 0 rather than 1 despite equal raw CPU clocks. The new bank checks
500 actual records at each of three polling alignments, plus a real off/on
restart. All CPU/status/timer/IF/IE fields and clocks match SameBoy; every access
also matches the separate scalar checker. Disk continuation preserves all
numeric bits, inputs, phases and host state, including the additional LCDC
storage head. Four polling cases, admission guards and two existing canonical
metadata cases pass in 31.80 s. A small stock-HF model additionally matches the
native executor at every fed token across nine actual instructions, including
unchanged/mixed values, a neighboring register and both store slots. That case
passes in 209.20 s. These are validation times, not performance measurements.

The original precise HALT/IRQ guest now drives the replay tape explicitly.
The earlier trial attached the tape but bypassed its record driver, explaining
its zero-replay counter. With delivery coalescing and literal numeric replay,
16,425 records / 65,772 T still match SameBoy and scalar/access checks. The
coalesced case uses 165 physical and 98,460 replayed forwards; its eager peer
uses 101,832 physical forwards. Both finish after wake synchronization. The
known timer gap remains rejected. Four cases pass in 35.53 s. Setup and latency
need a separate matched benchmark; these counters alone establish no FPS.

The earlier private commercial stream checked 88,764 CPU records, then stopped
at a LY read with compiled A=8 versus SameBoy A=9 at the same T=450,136 endpoint.
Its two subsequently completed frames were independently equal but black.
The new timing bank restarts from the retained, independently replayed LCD-off
preparation. No mismatched byte, reference pixel or reference CPU result enters
that execution. The prior failed stream remains retained as diagnostic evidence.

## Compiled DMG palette strobes

An optional `dmg_palette_edges=True` compiler rule emits the first BGP/OBP0/OBP1
strobe two T before the generic write edge, for either store slot. The standalone
host applies `old | requested`, advances peripherals by one T, then applies the
requested byte. This models the pinned DMG palette conflict without an opcode
decoder or reference feedback. The extra T belongs to the same instruction;
its remaining tail shrinks accordingly and total CPU clocks do not change.
The separate scalar/access checker derives the physical first-strobe timing
from its independently decoded store. Raw peripheral writes and existing banks
retain their old behavior. Linked schedulers reject this new profile until its
sub-T common-clock protocol is separately qualified.

An original raster guest checks two complete frames at palette split positions
x=30 and x=38 on line 3. Each case checks 34,181 actual records, all independent
CPU/clocks, exact physical reference write clocks, all 23,040 pixels against
SameBoy and a coordinate formula, and exact numeric/host/phase/input disk
continuation. The cases replay 203,266 and 203,254 numerically closed forwards.
Four non-HF cases pass in 15.80 s; stock HF additionally matches every fed token
of the palette schedules and both store slots. That case plus two admission
guards pass in 72.82 s. Twelve separate phase/preparation/link rejection cases
pass in 18.01 s. Ruff/format/diff checks pass.

The private commercial power-only bank's first nonuniform frame had exactly
one bad pixel, at (22,3): shade 3 versus 0. Full VRAM, WRAM, OAM, HRAM and
cartridge RAM were already identical to independent replay. The palette bank
restarts from the same retained LCD-off preparation and checks all 95,819 CPU
records / 516,260 T. All five completed frames now match independently; frame 5
has four shades and raw pixel SHA-256:
`ea0e91fa0e021fadc4ebdf64dbda5c4775908a1ebf4b765fc4bb53a1f54aa311`.

Execution uses 290,776 physical forwards and 390,402 literal numeric replays;
every CPU record remains separately scalar/access and precise-reference
checked, with four fixed HALT/IRQ groups. The disclosed host PPU supplies the
compiled frame, and reference pixels are only compared afterward. This is a
reference-prepared battle-entry transition, not cold boot, a complete battle
turn or trade. Validation elapsed includes all checkers and snapshot writes;
it is not a matched latency benchmark.

## Twelve consecutive precise battle-entry frames

The unchanged power/palette bank continues from its first five-frame checked
snapshot. A further 52,346 actual retirements reach 148,165 records / 1,007,824 T.
All CPU/status/timer/IF/IE/raw clocks and scalar/access checks pass. Each of the
seven newly completed frames matches SameBoy, covering every completed frame
since the original LCD-off preparation. Four historical fixed HALT/IRQ groups
remain the only comparison grouping; no clock adjustment is introduced.

The later battle-entry transition has raw pixel SHA-256
`510b559cca94fae68419068c7485a383218c8aec4a3a562d79e64ef6d54b97c3`.
Its private compiled PNG/JSON export discloses the prepared start, exact source
checkpoint and source hashes. It contains entering trainers and an empty text
box; no whole-turn or autonomous gameplay claim follows. The continued source
snapshot remains immutable while the next bounded stream runs.

## Prepared timer write conflict matrix

Twenty-four new original 32 KiB MBC3/phase-packet guests exercise TIMA and TMA
writes at six alignments using both LDH and the faster LD (C),A instruction.
Twenty-three complete programs match every checked independent CPU/status/
timer/IF/IE/raw-clock boundary, all scalar/access checks and the exact physical
write observer clocks. Immediate LD A,(C) readback checks writes suppressed
during reload before a later timer edge can hide an incorrect stored byte.

The remaining case is an explicit negative: a fast TIMA write cancels pending
reload, while pinned SameBoy retains IF.2. At the first discrepancy every other
CPU/timer field and raw clock agrees; both TIMA values are 66 hex and IF is
00 versus 04. The comparator rejects that boundary. This rechecks the existing
known oracle limitation; it does not normalize the IRQ or change the host's
hardware-backed cancellation behavior. No exact positive comparison is claimed
for the remainder of that cancelled guest.

A saved four-T pending overflow also resumes through reload, ignored/accepted
writes and readback with exact CPU numeric state/position, host, input, phase
and retirement traces. All 24 cases pass in 17.06 s; Ruff/format/diff checks pass.
These are functional validation costs, not latency measurements. Production
CPU coefficients, peripheral rules and protected running streams are unchanged.

## Checked ordinary button sessions

`SameBoySession` drives actual emitted instructions through the selected native
tape, then checks each record with the separate scalar/access reference and
strict independent CPU/raw-clock comparator. It checks each newly completed
frame against the same independent stream. Buttons are ordinary controller
events; no reference registers, RAM or pixels feed execution.

An action retains its absolute frame deadline and instruction count across a
complete numeric machine save/load. Restoring that deadline never repeats the
press or wake input. A button edge must receive a checked instruction before
checkpointing. Inputs, action snapshots and action completion wait for the
entire fixed HALT/IRQ group; no input can slip into the C oracle's combined
dispatch. External machine mutation or a failed comparison prevents continued
use of the session. The private button ledger records CPU records, T-cycles,
independent run calls and the exact input offset at each new action.

The input policy is explicit. The host supplies ideal digital buttons; upstream
SameBoy defaults to simulated mechanical key bounce. `ideal_buttons(probe)`
selects the pinned public `GB_set_emulate_joypad_bouncing(..., false)` API before
new input edges, with earlier bounce timers already settled. The adapter's
first member is its `GB_gameboy_t`, so the original context address can be
passed to that public setter without a new adapter or state import. Its CPU,
RAM and clocks are unchanged by this setting. Default oracle users retain
upstream bounce behavior. JOYP row-switch settling remains modeled upstream;
this option does not disable it or establish every electrical timing edge.

An original guest polls RIGHT after VBlank interrupts. The first actual stream
checks 52,620 records; the second restores after record64 and checks the remaining
52,556. Both finish the same press/release deadlines, read 14 then 15, compare
all three completed frames independently and preserve identical full numeric,
host, input, phase and CPU state. Negative cases reject a deliberately advanced
oracle and the default bouncing input's exact IF 00/10 discrepancy at equal raw
clocks. Three cases pass in 13.91 s, with Ruff/format/diff checks. These are
functional test costs. They do not qualify commercial button continuation or a
complete battle turn.

## DMG JOYP row settling

The opt-in `joypad_timing="dmg"` host profile separates the requested JOYP
row from the physical row while a switch settles. Requested high bits read
back immediately; physical rows pass through their AND combination for the
pinned DMG-B delay of 12 or 24 T-cycles. A second write during that interval
uses the previous target and retains the later deadline. The table and pending
write rule adapt the pinned Expat-licensed SameBoy source, with attribution in
`PROVENANCE.md`; they do not execute guest CPU instructions.

The original 32 KiB guests cover twelve row-transition/overwrite cases at seven
NOP alignments. Actual native emitted execution is checked at every CPU,
status, timer, IF/IE and raw-clock boundary, with separate scalar/access checks.
An independent physical write observer also checks the exact JOYP write clocks
and values. Saving during a pending switch and executing the restored tail
preserves full numeric state/position, host state and all CPU/phase/input traces.
The reference uses its public ideal digital input option; mechanical key bounce
is outside this profile.

A strict negative keeps the former instantaneous-row behavior visible: an
immediate fast read yields AF EF80 versus reference EE80 at the same raw clock.
The comparison rejects it. Snapshot schema22 records the selected row, requested
row and deadline; invalid pending state is rejected before mutation, and older
schema21 states retain legacy defaults. Legacy timing remains the runtime
default. The prepared LCD-off loader accepts this option only under its
restricted source contract: the source recipe must have settled its controller
rows before capture. It does not restore arbitrary hidden reference latches.
No existing loaded worker is changed or newly qualified by these tests.

The final peripheral regression set passes 191 cases with three existing
end-of-M serial-clock expected failures in 266.47 s. A further five targeted
cases pass in 56.93 s after adding reset/write admission guards and running
both legacy and settling profiles through the three-frame button/IRQ/disk
session. Each profile checks 52,620 original and 52,556 resumed actual records;
both independent frame streams match. These are functional validation costs.

## Sound-register read-back

The strict battle continuation above stopped at record 3,579,941, after frame
398: `ld a,[hl]` at bank 8 5FDE with HL = FF11 gave A = CC from the compiled
machine and FF from SameBoy at the same raw clock. The CPU result was correct
for the memory it was given; the host had left the written byte in NR11. The
opt-in [`audio_registers="dmg"` profile](DMG_IO.md#sound-register-read-back)
supplies the hardware read-back.

`tests/test_audio_readback.py` runs an original 32 KiB guest that powers sound
off and on, writes three values to each register and reads every one back.
Actual emitted execution matches SameBoy at every CPU, status, timer, IF/IE
and raw-clock boundary, with separate scalar/access checks, both when the
machine is created with the profile and when a legacy state adopts it between
records. The same guest under the legacy profile is a strict negative. Host
table, power-off clearing, logged corrections, schema 24 admission and
constructor guards are covered without a reference. NRx4 trigger writes are
left out because channel status is not modelled.

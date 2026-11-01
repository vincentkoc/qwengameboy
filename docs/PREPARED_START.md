# Restricted reference-prepared execution

`qwengameboy.prepared` starts actual emitted weights from an explicitly private
reference-derived initial condition. It does not claim an emitted boot-to-title,
a restored hardware machine, or source peripheral equivalence. CPU registers
and RAM are declared once before execution. The independent scalar CPU starts
from the same declared values, then computes every result independently; it
never supplies production CPU results. Every subsequent fetch/read/write phase
is checked against its own bus clock.

Only an EI-settled reference CPU with IME enabled, released buttons, in VBlank
(LY 144–152, dot 0–455), LCD enabled,
timer disabled and serial idle is accepted by default. A waiting external
port is also admissible only with an explicit `serial_never_connected=True`
reference export. The original wrapper records whether any cable was ever
attached; disconnecting later cannot restore this proof. The declared host
initial condition has zero received bits and no elapsed serial clock. The C
byte oracle polling counter is not a hardware bit phase and is not imported.
Active internal clocks and external ports with unknown prior edges reject. A completed HALT excludes a pending
EI delay. An active CPU additionally requires the reference export's conservative
guard: PC-1 is in immutable ROM and its byte excludes EI. EI cannot change the
mapper or branch, so a just-completed EI would fail this check. Ambiguous cases
reject; a safe state can also reject conservatively. This reference-only check
does not fetch instructions during production execution. The loader accepts
only the declared guard; independent frame replay verifies it against the same
reference state. Legacy HALT exports remain admissible without a guard.
The declared divider and PPU position initialize the host; its shared STAT line
starts at the already-held level. This does not import a C fetch FIFO, timer
reload in flight, DMA progress or a partially shifted serial transfer. Those
cases are unsupported.
The C reference's early I/O/overshoot limits still qualify the provenance.

The reference image is labeled input. The initial VBlank tail is partial and
does not qualify as a complete new frame. A complete newly executed interval
requires the following LY=0 through the next LY=0, with independently checked
CPU execution throughout. The existing original homebrew full-frame gate
remains separate; a prepared image cannot substitute for it.

```sh
uv run python -m qwengameboy.prepared \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --private-start /private/path/reference-start.safetensors \
  --private-report /private/path/prepared-proof.json \
  --save-state /private/path/prepared-checked.safetensors --instructions 64
```

Re-emit an older checkpoint to include [RAM slots](RAM_IMAGES.md). The full
1 MiB phased configuration has 1,940 RAM replicas; its regenerated numeric
model hash is identical to the preceding checkpoint. Only metadata differs.
Private source/report/snapshot destinations must stay outside Git. A checked
result can continue through the ordinary private boot snapshot runner.

An original stripe guest normally executes RAM writes, enables VBlank IRQs
and waits in HALT. A reference export starts actual full-phase weights, services
the pending IRQ and matches all CPU/bus phases. An eight-instruction disk split
replays exactly, including host state. Wrong provenance, missing EI proof and an
active timer reject. This qualifies the initialization mechanism, not Pokémon
battle compatibility or pretrained game strategy.

The first private Red battle prefix passes 64 actual emitted instructions /
2,387 generated tokens / 624 T-cycles against independent CPU and bus phases.
Setup/execution: 2.960018 / 8.535976 s. Its ordinary-button preparation obtains
a starter, performs a genuine in-game save (original complemented checksum
checked privately), then enters the rival battle. This bounded prefix produces
no complete new frame or attack outcome. It is not emitted boot-to-battle.

## Independent newly rendered frame comparison

Add `--capture-manifest /private/path/frames/capture.json` to compare every
recorded image, rather than only the final display. The manifest must be
finalized by the checked runner and bound to the exact saved snapshot, CPU/
phase traces, forward counts and host hash history. The reader checks native
PNG dimensions, file/pixel hashes, consecutive capture indices and increasing
retirement records. It never supplies pixels to execution. Missing or different
C frames fail the comparison. This offline ledger is not a cryptographic
execution attestation.

For each differing capture the report retains the differing-pixel count and
the first eight coordinates with emitted/C shade values. These diagnostics do
not change alignment or supply reference pixels to execution. A final PNG may
still qualify when its own full display and state checks pass; its adjacent
metadata carries the intermediate capture comparison and explicitly limits
the proof to that final frame. A verified review GIF requires every included
capture to agree.

Captured frames use their original VBlank ordinals in the independent replay;
there is no pixel search or inferred offset. The first LCD-on startup frame
after a power cycle cannot qualify because the C renderer suppresses that
draw. A default continuous-cadence comparison also rejects a newly captured
frame whose LY=0 tail has not completed. An explicit power-epoch comparison
retains its separately checked timing rules.

The first partial VBlank tail ends at host frame counter one. Continue a checked
snapshot with `qwengameboy.bootproof --idle-cache --stop-at-frame 2` to include
one entire new 70,224-T interval. Logical CPU/phase checks remain mandatory;
physical and reused forwards are disclosed separately.

`qwengameboy.frame_compare` replays the original private reference recipe,
verifies its exported registers/RAM/pixels, then advances ordinary released-
button C frames for the checked full intervals. It compares those newly rendered
visible lines with the emitted runner's final full interval. Optional WRAM markers compare the host mirror,
independent scalar CPU and C reference. These are stable boundary checks, not
cycle-aligned C traces; the known C early-I/O/overshoot limitations still apply.
Neither pixels nor reference CPU results are fed to the production runner.

```sh
uv run python -m qwengameboy.frame_compare \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --source /private/path/reference-start.safetensors \
  --checked /private/path/prepared-checked.safetensors \
  --private-report /private/path/frame-comparison.json --marker c000
```

The source already embeds its full reference recipe. Replay validates its
ROM/adapter/profile identity in memory and writes no recipe or image. Optional
`--recipe` checks an external copy instead. This keeps old proofs reproducible
after a separate reference session advances. In-memory continuation copies the
recipe before appending actions and does not alter the original document.

An original stripe/IRQ guest qualifies this comparison path: 18,657 checked
logical records, 653,013 logical output tokens, 74,700 T with the initial tail
excluded, and 16,484 exact idle reuses. All 23,040 pixels and the reference-
written WRAM marker agree across the separate runs. The frame hash is
`75745b48724b5ae60f71045d61711a9a4d2e384baeed3cdf4b898488f4dd67e0`.
Reference preparation plus comparison tests pass in 104.49 s (three tests).
This validates prepared-state rendering/replay; the separate original full-
frame proof establishes that the emitted CPU itself draws its initial graphics.

The first private Red prepared frame now passes the same independent check:
all 23,040 pixels and four selected battle/party WRAM markers agree. Execution
reaches 15,999 logical instructions / 74,704 T; the entirely new frame interval
is T=4,476 through T=74,700. Idle reuse is disclosed (12,048 records). This is
one prepared battle frame, with no attack outcome or emitted boot-to-battle claim.

For ordinary controller continuation, the private boot runner accepts e.g.
`--action '{"buttons":["A"],"frames":1}'` together with `--resume`, `--idle-cache`
and a bounded instruction count. It independently checks the boundary input,
including logical STOP wake. If incomplete, resume the saved snapshot with
`--stop-at-frame` set to the reported `action_target_frame`; do not apply the
action again. The held buttons and complete checked machine state are retained.

The prepared runner itself also accepts `--idle-cache --stop-at-frame 2`, plus
`--save-every` with an explicit private `--save-state`, for a bounded first full
interval from a later ordinary-input preparation. A read-only `start_document()`
copies its embedded recipe in memory; only an explicit private export writes it.
This supports selecting a reproducible initial condition before a reference
transition without editing guest state or saving a file on every frame.

A later private SCRATCH preparation qualifies an authentic HP application:
enemy 20 to 17, player unchanged at 19, with all 8,543 CPU records and phases
checked independently. A separate C replay matches every newly rendered pixel
and selected HP/battle/party bytes. The source already holds damage value 3;
the earlier formula and RNG are outside this interval. Its visible frame stays
unchanged while original battle logic advances. Execution covers 74,700 T,
including one entirely new 70,224-T interval; it is not emitted boot-to-battle
or a complete turn. Commercial recipe, initial condition, checked state and
exact comparison remain private. No state editing or synthetic battle result
is used. Measured setup/execution/snapshot costs are recorded in `STATUS.md`.

To require an actual state change, add `--transition c000:00:01` to the frame
checker. All three fields are hexadecimal: ordinary WRAM address, expected
initial byte and expected final byte. The checker verifies the source and all
three final views (emitted mirror, independent scalar CPU and separate C replay).
An unchanged guest can pass pixels and stable markers but fails this transition
gate. Duplicate addresses, unchanged expectations and non-WRAM locations reject.
These are read-only validation assertions; they never edit the running game.

Comparison also supports several complete intervals from the same declared
start. Target host frame counter `N+1` to execute `N` full new intervals after
the partial tail. The checker verifies every 70,224-T spacing, advances the
separate reference by the same `N` released-button frames, then compares the
last visible frame and requested state. It rejects incomplete or irregular
intervals. It reports both total new T-cycles and interval count; the known C
boundary-timing limits still apply. The two-interval original emitted homebrew
and waiting-guest/forged-guard rejection checks pass in 166.21 s (two tests).

A separate private active-start proof begins in ordinary input handling with
damage zero. Actual emitted execution enters the game's original critical-hit,
damage, type-adjustment and randomization routines and produces damage 4.
The independent scalar trace, six final state bytes and every newly rendered
pixel match the separate C replay. All 7,853 records execute physically, with
zero memoized forwards. The earlier HP application uses its own preparation;
these separate intervals are not presented as a continuous full turn. Exact
commercial entry counters and initial/result data remain in the private receipt.

Normal starter evolution also has a bounded prepared completion proof. Ordinary
reference battles train the starter to level 16 without editing guest data.
From a later admitted boundary, original code changes both party species bytes
from Charmander to Charmeleon. All 11,396 CPU records and phases, 23,040 new-frame
pixels and five selected state bytes agree independently; explicit transitions
require both species changes. Most of the animation precedes this initial
condition. This is not an emitted training or whole-animation claim, and it
does not qualify authentic serial trade. Exact costs are in `STATUS.md`; all
commercial inputs and proof artifacts remain private.

Export a checked frame without copying reference pixels:

```sh
uv run python -m qwengameboy.frame_export \
  --source "$PRIVATE_START" --checked "$PRIVATE_CHECKED" \
  --report "$PRIVATE_CPU_REPORT" --comparison "$PRIVATE_COMPARISON" \
  --image "$PRIVATE_IMAGE" --execution-commit "$EXECUTION_COMMIT" \
  --require-nonuniform
```

The exporter reads only the checked host PPU's newly completed frame. It binds
the CPU/phase trace hashes, execution counters, full-frame comparison, selected
state and requested transitions to their saved artifacts before writing a PNG
and adjacent JSON. Source preparation and export/execution commits are recorded
separately. This consistency check relies on the existing independent validators;
it does not add a hardware or cryptographic execution proof. All inputs and
outputs must remain outside the repository. The optional nonuniform guard
rejects a white transition before replacing an existing export; visual inspection
still determines whether a nonuniform frame is useful to show.

A separately prepared post-evolution stats condition now yields a checked,
visibly meaningful Charmeleon portrait and level-16 / 48-HP display. All 8,773
records and phases execute physically, with zero reuse; a separate replay of
the complete reference preparation matches the full new 23,040-pixel frame and
seven selected game-state bytes. The private PNG/provenance export records the
separate earlier compiled species-transition proof. Menu navigation between
those two preparations is reference-only; emitted boot or the whole animation
is not implied. Setup/execution/snapshot costs are in `STATUS.md`.

### Completed checked scripts

A checked snapshot containing a controller requires explicit
`frame_compare --completed-script`. The controller must be complete and cover
all checked instructions from the prepared source. The checker validates its
saved deadlines, model/position/clock/input binding and instruction counts
without executing a model or pressing a button. Pending, partial and inconsistent
plans reject before C advancement. Unscripted held-button or STOP-wake inputs
also reject instead of being treated as released-button runs.

The independent C replay then receives the same ordered buttons and declared
frame counts. Its VBlank deadlines differ from the compiled host's LY=0
deadlines: this does **not** assert equal input T-cycles. Every compiled CPU/access
phase still has its separate scalar comparison using the actual input events.
The returned `input_replay` records the plan and clock limitation. Frame export
binds that plan to both the checked controller and execution report, and retains
the limitation in the adjacent private JSON.

An original stripe guest polls RIGHT, stores 42 in WRAM, and waits on VBlank.
Its completed held/released script passes every compiled CPU/access check,
all 23,040 independent C pixels and the WRAM transition from 0 to 42. Metadata
and export-plan tampering reject. The pinned C oracle refreshes selected keys
on guest JOYP writes; a static-selection joypad-IRQ fixture is outside that
oracle's scope and was replaced by explicit guest polling, without changing
its adapter or substituting CPU results.

### A long LCD power-cycle redraw

`frame_compare --visible-vblanks` is an explicit, narrower alternative for
released-button continuations containing one long LCD-off/on pair. It uses the
separate read-only [C event observer](REFERENCE_PLAY.md), with optional exact
historical `--reference-revision`. Default comparisons retain their continuous
70,224-T cadence guard. Scripts, short/multiple power cycles, unknown starts
and first-on startup comparisons reject in this mode.

The checker derives every captured VBlank and completed LY=0 boundary from the
prepared LY/dot and ordered, generated FF40 write phases. A display captured
before LCD-off can lose its later LY=0 tail; it still consumes a C VBlank on
replay. The C observer skips only counted synthetic off ticks, and those ticks
must occur at the corresponding generated power boundary. No pixel search or
inferred frame offset is used. The final image must belong to a completed full
interval, after at least two complete frames since re-enable. All pixels and
requested WRAM bytes still need exact agreement. C early-I/O, initial LCD-on
blanking and input-cycle equivalence remain outside this last-frame proof.

The report separates full completed intervals, captured displays without a
LY=0 tail, C on/off event counts and raw callbacks. `frame_export` recomputes
the same host epoch admission, binds those counts and observer hashes to the
checked source/report, and exports only newly captured compiled-host pixels.

### Private checked-frame capture

At a natural resume boundary, `bootproof --private-frames /private/path/frames`
can record new VBlank images into a new private directory. It requires
`--save-state`; `--capture-limit` bounds the recorded prefix (default 600,
maximum 4,096) while CPU execution continues beyond that limit. Existing
directories reject. Keep the final checked checkpoint immutable for later
clip verification; replacing it invalidates the manifest's file hash.

The recorder runs only after an instruction's scalar CPU and bus-access checks
pass. It never supplies machine inputs or copies the prepared source image.
Each PNG is bound to its absolute capture index, checked record/model position,
pixel/file hashes and surrounding retirement-cycle bounds. Those bounds are
not invented exact VBlank timestamps. The mode-0600 manifest starts unfinalized
and gains a final snapshot hash and CPU/phase trace binding only after validation
and saving succeed. The directory is mode 0700. A failed check cannot finalize
or record that instruction's new image; missed captures reject rather than
invent intermediate pixels. This does not perform independent C pixel checks
or prove a full animation. The host PPU and initial-condition limits remain
explicit. The independent per-frame checker and review-clip exporter consume
these files separately from execution.

### Private lossless review clip

After `frame_compare --capture-manifest` passes every recorded C frame,
`qwengameboy.clip_export` can export a native-size GIF using an existing local
FFmpeg installation. It rechecks the final frame's CPU/access, preparation,
marker and timing bindings, and the capture manifest's snapshot/trace/image
hashes. Every included frame must have passed independent C comparison. It
then decodes the GIF and requires the exact original frame count, order and
all pixels before writing anything. Four DMG grayscale values are preserved;
there is no scaling, interpolation or reference-image substitution.

```sh
uv run python -m qwengameboy.clip_export \
  --source /private/path/reference-start.safetensors \
  --checked /private/path/immutable-checked.safetensors \
  --report /private/path/checked-report.json \
  --comparison /private/path/frame-comparison.json \
  --capture-manifest /private/path/frames/capture.json \
  --clip /private/path/latest-compiled.gif
```

Playback is a fixed **10 fps review**, unrelated to inference throughput or
guest cadence. Provenance is adjacent at `latest-compiled.gif.json`, preserving
any existing PNG's `latest-compiled.json`. It records execution/export commits,
reference preparation, every capture index/pixel hash, C comparison and codec
round-trip evidence. A recorded segment is not automatically a full animation,
uninterrupted boot or complete game milestone. All files remain private and
outside Git. FFmpeg is an optional output tool, not an execution dependency.

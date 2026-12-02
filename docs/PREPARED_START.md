# Prepared starts

Reaching a battle from power-on takes millions of instructions. A prepared start
lets a reference emulator do the setup with ordinary button input, then hands
the state to the emitted weights. Everything after the hand-off executes in
weights and is checked independently. Prepared runs are always labelled as
such; they are not an emitted boot-to-battle.

There are two loaders:

- `qwengameboy.prepared`: VBlank entry, from a Peanut-GB
  [reference export](REFERENCE_PLAY.md).
- `qwengameboy.off_start`: LCD-off entry, from a SameBoy capture, with precise
  peripheral profiles ([SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md#lcd-off-prepared-starts)).

## VBlank entry

```sh
uv run python -m qwengameboy.prepared \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --private-start /private/path/reference-start.safetensors \
  --private-report /private/path/prepared-proof.json \
  --save-state /private/path/prepared-checked.safetensors --instructions 64
```

CPU registers and RAM are declared once through [RAM images](RAM_IMAGES.md)
(re-emit older checkpoints to include RAM slots). The scalar reference starts
from the same values and computes everything else independently.

By default a source is admitted only if the reference CPU is EI-settled with IME
on, buttons released, LCD on in VBlank (LY 144–152), timer off and serial idle.
An active CPU additionally needs a guard proving the previous byte was not EI.
A waiting external serial port is admitted only from an export that was never
connected to a cable. Ambiguous cases reject; the loader never guesses a pending
timer reload, DMA progress, partial serial shift or pixel FIFO state.

The source image is input, not output. The initial VBlank tail is partial, so a
newly executed frame means the following LY=0 through the next LY=0. Use
`--idle-cache --stop-at-frame 2` to run exactly one new full interval, and
`--save-every` with `--save-state` for long runs. `--actions` starts a button
script ([PLAYER.md](PLAYER.md#scripted-buttons)).

## Comparing frames with the reference

`qwengameboy.frame_compare` replays the reference recipe, verifies the exported
start, advances the C reference by the same number of released-button frames,
and compares the newly rendered frame and optional WRAM markers against the
emitted run. Nothing flows back into execution.

```sh
uv run python -m qwengameboy.frame_compare \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --source /private/path/reference-start.safetensors \
  --checked /private/path/prepared-checked.safetensors \
  --private-report /private/path/frame-comparison.json --marker c000
```

| Option | Meaning |
|---|---|
| `--marker ADDR` | Compare a WRAM byte across emitted mirror, scalar CPU and C reference |
| `--transition c000:00:01` | Require that byte to change from 00 to 01 (all hex) |
| `--capture-manifest PATH` | Compare every recorded capture, not just the last frame |
| `--completed-script` | Replay a completed button script ([below](#completed-checked-scripts)) |
| `--completed-prefix` | Replay only the completed actions of an unfinished script |
| `--visible-vblanks` | Allow one long LCD-off/on cycle using the C event observer |
| `--reference-revision SHA` | Use the exact historical C sources of an older recipe |
| `--recipe PATH` | Check an external recipe copy instead of the embedded one |

Comparisons use original VBlank ordinals: no pixel search or inferred offset.
The default requires continuous 70,224-T cadence and rejects incomplete frames.
Several full intervals can be compared by targeting frame `N+1`. Differing
captures report the count and first coordinates of mismatched pixels. The C
reference's coarse early-I/O and interrupt boundary limits still apply; these
are stable-boundary checks, not cycle-aligned traces.

### Completed checked scripts

A checked snapshot that contains a button controller needs
`frame_compare --completed-script`. The controller must be complete and cover
every instruction since the prepared source; its deadlines and bindings are
validated without running a model. The C reference then receives the same
ordered buttons and frame counts.

The C reference times actions at VBlank, the compiled host at LY=0, so this
does **not** assert equal input T-cycles; the report records that limitation.
Each compiled CPU record keeps its own scalar comparison using the actual inputs.

## Exporting checked frames

```sh
uv run python -m qwengameboy.frame_export \
  --source "$PRIVATE_START" --checked "$PRIVATE_CHECKED" \
  --report "$PRIVATE_CPU_REPORT" --comparison "$PRIVATE_COMPARISON" \
  --image "$PRIVATE_IMAGE" --execution-commit "$EXECUTION_COMMIT" \
  --require-nonuniform
```

The exporter writes only the compiled host's own newly completed frame, bound to
the CPU/phase hashes, counters, comparison, state checks and transitions in an
adjacent JSON. It never copies reference pixels. `--require-nonuniform` rejects
a blank frame. All inputs and outputs stay outside the repository.

`bootproof --private-frames DIR` records checked VBlank images into a manifest
(mode 0600, finalized only after validation and save). After every capture
passes `frame_compare --capture-manifest`, `qwengameboy.clip_export` encodes a
lossless native-size GIF with a local FFmpeg and verifies the decoded frames
pixel for pixel. Playback is a fixed 10 fps review cadence, unrelated to
inference speed. `--ppu-comparison` accepts a SameBoy capture comparison
instead.

```sh
uv run python -m qwengameboy.clip_export \
  --source /private/path/reference-start.safetensors \
  --checked /private/path/immutable-checked.safetensors \
  --report /private/path/checked-report.json \
  --comparison /private/path/frame-comparison.json \
  --capture-manifest /private/path/frames/capture.json \
  --clip /private/path/latest-compiled.gif
```

## Results on Pokémon Red

Each of these starts from its own reference-prepared state; they are separate
intervals, not one continuous game:

- a battle frame, with every new pixel and selected battle/party bytes matching;
- an HP change (enemy 20 → 17) applied by the game's own battle code;
- an attack's damage calculation, through the original critical-hit, type and
  random routines, with all records executed physically;
- a normal level-16 evolution (Charmander → Charmeleon) changing both species
  bytes, and the post-evolution stats screen.

The full scripted battle turn uses the precise LCD-off route
([SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md#checked-button-sessions)).
Two-instance runs, including trading, use the linked runner in
[PHASED_LINK.md](PHASED_LINK.md). See the [README](../README.md#what-works) for
the summary. Commercial recipes, states and images stay private.

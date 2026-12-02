# Reference-only preparation

`qwengameboy.reference_play` drives the pinned Peanut-GB C reference with
ordinary buttons to reach a game state (for example a save before a battle). It
is **not emitted CPU execution**, a production backend or a compatibility proof.
Its known early-I/O, scanline-overshoot and HALT limitations apply
([BOOT_PROOF.md](BOOT_PROOF.md#what-is-checked)).

```sh
uv run python -m qwengameboy.reference_play \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --private-record /private/path/reference-play.json \
  --private-image /private/path/reference-frame.png \
  --save-ram /private/path/prepared.sav
```

Send one strict button/frame JSON object per line, the same format as the
[language bridge](PLAYER.md). Special commands:

- `{"save_ram":true}`: export the 32 KiB written by the guest. It does not edit
  party data or assert that an in-game save completed.
- `{"export_start":true}` (with `--export-start PATH`): export reference
  registers, RAM, timer/PPU counters, pixels and the recipe as a safe numeric
  file for [prepared starts](PREPARED_START.md).
- `{"quit":true}`: exit.

## Recipes

Each successful action atomically updates a mode-0600 replay record and frame
PNG outside the checkout. The record pins cartridge, upstream header, adapter
and declared post-firmware profile hashes. Reopening it replays every input from
cartridge entry and checks counters and the final pixel hash before continuing.
It is a reproducible recipe, not a model checkpoint.

An exported start is a **reference-derived initial condition**. The C oracle
cannot establish a pending EI delay or full timer/PPU phase, so loaders must
declare and qualify their own peripheral conditions.

`frame_compare --reference-revision FULL_COMMIT_SHA` replays an older recipe
against the exact C sources recorded in it: it reads those blobs from the local
commit and checks every recorded hash, without checking out history or fetching.
Without a pin, the current sources must match exactly. There is no automatic
fallback or recipe rewriting.

## Frame-event observer

`CartridgeOracle(observe_frames=True)` builds the C sources with two counter
hooks (`peanut_frame_events.c`) that separately count LCD-on VBlanks and
synthetic LCD-off ticks; Peanut-GB reports both through one raw flag.
`visible_vblank()` skips only counted off ticks and never searches pixels or
guesses offsets. Default builds are unchanged.

Original asset-free cartridges test drawing, guest SRAM writes, identical
button replay, private permissions, provenance rejection, exact exports and
rejection of an unwakeable LCD-off HALT.

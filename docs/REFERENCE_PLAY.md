# Private reference-only preparation

`qwengameboy.reference_play` runs the pinned independent Peanut-GB C reference
to prepare an ordinary game save through buttons. It is **not emitted CPU
execution**, a production backend, or a commercial-game compatibility proof.
Its known early I/O sampling, scanline overshoot and HALT limitations remain;
see [boot checker qualification](BOOT_PROOF.md).

```sh
uv run python -m qwengameboy.reference_play \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --private-record /private/path/reference-play.json \
  --private-image /private/path/reference-frame.png \
  --save-ram /private/path/prepared.sav
```

Send the same strict button/frame JSON as the [language bridge](PLAYER.md),
one command per line. `{"save_ram":true}` exports 32 KiB written by the guest;
it neither edits party data nor asserts that an in-game save has completed.
`{"quit":true}` exits. No download or external model is implicit.

Each successful action atomically updates a mode-0600 private replay record
and grayscale frame PNG. All destinations must resolve outside this checkout.
Commercial frames, save bytes and cartridge-derived records must never enter
Git. The record pins cartridge, unchanged upstream header, original adapter and
declared post-firmware profile hashes. Reopening replays the entire input list
from cartridge entry and checks counters and final pixel hash before continuing.
This is a reproducible reference recipe, not a complete model checkpoint.

An original asset-free test cartridge draws a coordinate-checked stripe frame,
writes cartridge RAM itself, replays buttons identically and verifies private
permissions, provenance rejection and exported bytes. A separate test rejects
an unwakeable LCD-off HALT rather than hanging inside the upstream reference.
No C register, memory or image result is supplied to a production executor.

`--export-start /private/path/reference-start.safetensors` enables the separate
`{"export_start":true}` read-only export. It includes reference registers,
ordinary/banked RAM, source timer/PPU counters, pixels and the replay recipe.
The pure exporter wrapper is hashed separately; the original execution adapter
and pinned upstream header remain unchanged. Reopening existing recipes still
checks their exact counters and final frame before any export.

This safe numeric private file is a **reference-derived initial condition**,
not a model checkpoint. The C oracle cannot establish pending EI delay, full
hardware timer/PPU phase or complete host-state equivalence. No importer silently
treats it as a faithful hardware save state. Any future prepared-start runner
must declare and qualify its initial peripheral conditions independently.
Original fixtures verify read-only state extraction, exact VRAM/ERAM bytes,
private disk round trip, mode 0600 and in-repository path rejection.

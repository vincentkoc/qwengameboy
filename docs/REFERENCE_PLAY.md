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

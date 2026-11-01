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

The opt-in `CartridgeOracle(observe_frames=True)` test helper separately counts
LCD-on VBlanks and synthetic LCD-off ticks. Peanut-GB signals both through its
raw frame flag; raw recipe counts are therefore not display counts across LCD
power changes. The helper copies the selected, hash-verified C sources into its
temporary build and inserts two counter hooks, leaving CPU/display decisions
unchanged. Metadata lives outside the guest structure. Original/instrumented
header and observer hashes disclose this transformation; default builds remain
untouched. `visible_vblank()` skips only counted off ticks, rejects multiple
VBlanks in one CPU call and bounds the raw wait. It never searches pixels or
guesses a frame offset. `ReferencePlay.execute_visible()` is a separate test
continuation; existing recipes still replay their original raw callback counts.
These counters alone do not establish compiled/reference frame alignment.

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


## Replaying a historical preparation

A recipe's C identity must remain exact even after the adapter gains new
observers. `frame_compare --reference-revision FULL_COMMIT_SHA` reads only the
three required C/header blobs from that local commit. It verifies all recorded
header, adapter and exporter SHA-256 values before compilation, preserving the
header's embedded license. It neither checks out history nor fetches missing
objects; Git lazy fetching is explicitly disabled. Missing history, a tag or
abbreviated revision, missing provenance, or any hash mismatch rejects.

Without a pin, the comparison verifies the current three source files and
rejects any mismatch; there is no automatic fallback or recipe rewriting.
The existing ROM/profile/recipe/counters/pixels/state and admission checks remain.
Older C exports without a newer EI or unclocked-serial observer cannot make that
admission claim. Replaying an older source does not silently grant one.

Twelve source-pin tests pass in 7.57 s, including an actual original cartridge
under the historical C sources and exact replay of its guest-written RAM,
pixels, CPU state and counters. Three unchanged reference-play regressions also
pass in the earlier 15-case selection (11.17 s). The actual compiled-frame,
marker, disk/export and provenance regression passes in 60.01 s.

The private original evolution continuation (28,070 checked records / 145,012 T)
now also matches all 23,040 C pixels and five state bytes over two newly rendered
intervals under its recorded source revision. That frame is still white and is
not exported as a meaningful result. This comparator currently requires
continuous complete display cadence; LCD power cycles still reject rather than
being hidden by a frame-number offset. Observing those transitions independently
is a separate next gate.

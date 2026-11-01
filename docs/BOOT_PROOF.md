# Private cartridge-entry proof

`bootproof.py` verifies an explicitly provided private provenance manifest, loads
its unchanged cartridge once into recurrent ROM, and compares every emitted CPU
commit against the independent scalar reference. The new reference bus derives
access timing from its own CPU access order and internal cycles. Only disclosed
peripheral inputs are replayed; model register/load/ALU values never supply the
reference result. Generated fetch, operand, data-read and write phases must agree with
independently derived access times. The checker is not imported by the tensor executor.

The declared post-firmware profile starts at PC=0100 with AF=01B0, BC=0013,
DE=00D8, HL=014D, SP=FFFE, IME off, raw IF=1 and IE=0. DIV starts at AB00; LCDC=91,
LY=0/dot=0/mode=2, with zero VRAM/WRAM and no seeded logo. This bypasses boot
firmware; it is a reproducible cartridge entry, not physical power-on or boot-ROM
execution. Initial sound-register bytes are declared state, not audio emulation.

The optional pinned Peanut-GB C checker executes the same private cartridge in
its own memory/peripheral implementation, normalized to this profile. It checks
A/F/B/C/D/E/H/L, SP, PC, instruction cycles, low IF/IE bits and mapper banks. It
has documented HALT, IME and peripheral timing differences and is not a sole
hardware oracle. Its C adapter contains no ROM bytes and is compiled only in
temporary test storage, never linked to a production executor.

```sh
uv run python -m qwengameboy.bootproof \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --checkpoint checkpoints/dmg-1m-phased.safetensors \
  --private-report /private/path/red-boot.json --instructions 64 --c-oracle
```

Manifest entries contain an explicit local `path`, `sha1` and `bytes`. Header
validation requires MBC3 without RTC, 32 KiB cartridge RAM and matching ROM
capacity. No download is implicit. The reusable emitted CPU checkpoint contains
coefficients only, not the cartridge. Hashes, raw comparison failures and
cartridge-derived receipts stay outside the repository; the CLI rejects a report
path inside this checkout. Checkpoint files remain ignored. Never commit ROM,
artwork, saves or private receipts.

## First owner-input runs

Both verified 1 MiB owner-provided Red/Blue builds pass 64 actual emitted
instructions with all CPU commits checked. Each uses 684 T-cycles and 2,361
generated tokens. No complete frame or boot-to-title is established.

| Input | Compiler/model setup | Checked execution |
|---|---:|---:|
| Red | 24.857445 s | 29.259406 s |
| Blue | 3.654760 s | 28.846417 s |

The first setup includes compiling, emitting and saving the reusable full-memory
checkpoint; the second loads it. These are end-to-end validation wall times,
not a Red-vs-Blue speed comparison or gameplay FPS. These first runs use the
independent scalar CPU/bus checker; the longer separate C comparison is
qualified below.
No idle skipping, host opcode execution or pretrained generation is used by
the emitted execution path.

The original-input and timing regression gate passes 31 tests in 76.58 s,
including all 501 legal base/CB decode cases through actual emitted phases,
private-manifest tamper rejection, the synthetic C-cartridge adapter, scalar
semantics and the existing pinned C instruction/ALU oracle. Internal IRQ ACK
now explicitly bypasses external DMA denial in the independent reference.
A longer owner-cartridge comparison passes 128 commits against the independent
C CPU and its own peripherals. Instruction 129 differs on an LY read: the C
checker starts at T=1368 with LY=2/dot=448, reads 2, then advances to T=1380 with
LY=3/dot=0. The emitted data-read phase is T=1380, after the T=1368 line boundary,
and reads 3, matching the scalar CPU with its independently derived access time.
The pinned C implementation samples I/O before advancing the instruction clock
and discards scanline overshoot. An original synthetic cartridge reproduces
both behaviors. The vendor header is unchanged. This is an oracle qualification,
not a claim of full hardware compliance; comparisons are not forced to pass by
copying model registers into either reference. Private failure detail is retained.
The attempted 256-instruction run stopped after 129 commits / 1,380 T-cycles;
setup/C-setup/execution were 3.795704 / 0.552085 / 52.060754 s.

## Private checked-boundary continuation

`--save-state /private/path/checked.safetensors` atomically saves the complete
model, host peripherals, mapper, decoder, input and generated histories together
with the **independently computed** scalar registers/RAM and bus clock. It never
seeds the production model from reference results. `--resume` verifies the ROM
hash and model identity and restores each state to its own implementation.
The numeric safetensors format does not execute pickle/code. Snapshots are
mode 0600 and rejected inside the repository, just like private reports.
They contain cartridge data and may contain commercial-derived graphics;
never commit or redistribute them.

`--instructions` is an additional instruction budget when resuming. Reports
separate the old prefix, new instructions, start cycle and total counters.
Execution time covers new checked instructions; snapshot I/O and construction/
restore are separate. A failed segment retains the preceding saved boundary.
Reusing `--save-state` with the same private path replaces it only after all
new instructions match. The C checker cannot resume its private internal state;
combining `--resume` and `--c-oracle` rejects explicitly.

An original six-instruction cartridge checks that a three-instruction split
preserves final CPU/phase/input traces, model history/recurrence and peripheral
state bit for bit. It also checks ROM mismatch and in-repository path rejection.


Actual private replay passes: Red64 -> disk -> Red128 has identical full CPU/
phase hashes, counters and frame history to a fresh C-checked Red128. Totals:
4,665 generated tokens / 1,368 T-cycles / zero frames. First64 setup/execution/
save: 3.335936 / 15.723074 / 0.191844 s. Resumed64: 4.344693 / 15.993140 /
0.128984 s. Fresh128 setup/execution: 3.132870 / 32.003053 s. The complete private
snapshot is 238,140,280 bytes. The scoped original-cartridge/provenance/C/
snapshot gate passes 4 tests in 6.60 s. This is continuation evidence, not a
commercial boot-to-title or gameplay claim.

`--save-every 512 --save-state /private/path/checked.safetensors` preserves
progress at each fully checked interval. A failed later segment leaves that
boundary available. Reports separate total snapshot I/O from checked execution;
progress messages include elapsed I/O. `--stop-on-lcd-off` stops after an actual
guest instruction transitions the LCD from enabled to disabled. It does not
skip the initial LY polling loop or supply CPU results. An original cartridge
verifies periodic saves and the guest-driven stop at four instructions / 40 T.

## Full-capacity beginning-of-M title interval

The optional beginning-of-M checkpoint now covers the complete 1 MiB MBC3
cartridge, banked RAM and DMG address space. Its 176-layer sparse serialization
is 446,800,176 bytes; dense bf16 estimate 68,998,283,264 bytes. Local compilation,
emission and saving take 31.502811 s, with peak process RSS 3,353,362,432 bytes.
The generated checkpoint stays ignored and contains no initialized cartridge.

An ordinary-input C-reference recipe reaches the title at frame 1,380. From
that explicitly prepared starting condition, actual emitted execution produces
an entire new LY=0-to-LY=0 interval. All 16,820 CPU records and ordered bus-access
phases match the independent scalar reference. Frame boundaries 4,476 / 74,700
are exactly 70,224 T apart; the final record ends at T=74,708. Every one of the
23,040 new pixels agrees with independent C replay, as does the title Pokémon
marker. The source image is excluded from this new-frame comparison.

CPU trace SHA-256:
`a0b0dd964339d20514b4cc52ee2b9bef44c969aab82b04601da82c6a082fd5e9`.
Phase trace SHA-256:
`459f12c81884d43b8c9e0fdaa7eab3fc69a516526b6212b6c0c6fda61d912ea5`.
Completed frame SHA-256:
`9e5abc9ea992de28a14f47dc49601b3952b2798b2f0d5d32a0eee07f8da0fd6c`.

There are 591,490 logical generated tokens and 39,836 input tokens; proved
fixed-point reuse covers 13,434 records / 497,058 forwards. Actual forward
count including input/prefill is 134,286. Setup/execution/save: 3.883112 /
224.547175 / 0.963913 s during functional work. No host opcode execution or
game-state edits supply CPU work. C early-I/O/line-overshoot timing is not a
cycle-aligned PPU oracle; the separate scalar access checks and pixel comparison
have distinct scopes.

The checked private snapshot exports a visible PNG with hash-bound provenance.
It is a verified compiled **reference-prepared title display interval**, with
the host PPU disclosed. It is not uninterrupted compiled boot. That separate
boot retains its original sampling coefficients and currently reaches 53,310
exact records / 443,048 T, still LCD off. A preceding logo-bounce transition
also matches all C pixels, but is not the selected visible export.

The latest uninterrupted budget adds 8,192 checked records, ending at PC=1F85
with zero completed frames. Setup/execution/save take 6.714551 / 431.307621 /
29.232491 s. Execution uses the qualified cache-view kernel and the prior
schema-7 host; functional work overlaps. CPU trace SHA-256:
`169a3c0c884b712e76f0b6a1bfb3371c5953091450f6c6d5e55b2d8ed6d84205`.
Phase trace SHA-256:
`673cf24926f4ee7283b17cf1d244ff343ca051286eeacdec09be4a17c34acffc`.
This fully checked LCD-off state is admissible under the next fine-scroll host
schema; no active pixel latch or coefficient sampling mode is inferred.


## Packed event snapshot storage

Packed event sequences were introduced in `qwengameboy.snapshot.v3` and remain
unchanged in the current v4 container.
This is separate from the machine/host schema versions. Long event sequences
and `(event, input tokens)` sequences use compressed little-endian int64 headers
and token payloads, with source strings interned in the metadata tree. Mixed
list/tuple forms and every signed integer bit survive; nonmatching data uses
the existing generic tree encoding. No trace event or CPU state is omitted.

The reader retains v1 header trees, v2 compressed trees and v3 packed events.
Packed payload admission checks shape, lengths, sources, flags, complete
zlib termination and trailing data before returning the decoded sequence.
CPU/input/phase traces still restore in their original Python container types;
numeric recurrence and replay qualification are unchanged. Both private proof
CLIs pin `checkpoint.py` among their launch-time runtime sources.

V4 also compresses rectangular integer histories and long integer vectors when
that reduces byte size. The decoded int64 values, outer/list/tuple types and
row types remain exact. Incompressible arrays retain raw storage. Admission
checks integer dimensions and size overflow, dtype/rank, exact output length,
complete zlib termination and trailing data; v3 readers do not accept the new
payload. Sparse weights and inner CPU/peripheral schemas do not change.
## Retained uninterrupted copyright frame

The uninterrupted cartridge route reaches 2,005,932 checked retirements,
T=9,835,060 and 128 frames from its declared post-firmware entry. Actual
firmware execution is not part of that entry contract. The retained visible
image is the copyright screen, not the title screen.

`retained_ppu_check` verifies the frozen successful CPU report against the
snapshot's ROM, CPU/phase hashes, clocks, retirement counts and frame hashes.
It independently replays the 40,039 generated writes into the pinned
CPU-disabled SameBoy PPU. The last completed enabled C image at the fixed end
clock matches the compiled snapshot's 23,040 pixel bytes exactly. No earlier
matching image, inferred shift or reference pixel supplies the export.

Raw host/C capture clocks are 9,830,496 / 9,830,495; normal callback/completion
counts are 129 / 128. Pixel equality does not establish full timing or startup
equivalence. Twelve original-fixture tests pass in 2.32 s; altered provenance,
truncated pixels and a later nonmatching image reject. The private rolling
boot PNG/receipt records these limits and the declared execution lineage.
Its raw image SHA-256 is
`c0ac0a7d52158a432c9b081a2f64bd69eac7eb05f40c7ddf93dc7367608a4040`.
This strengthens the real copyright-frame proof while leaving uninterrupted
boot-to-title as the next cartridge gate.

## Independently checked Game Freak opening frame

The frozen uninterrupted frame-512 state completes 8,410,496 checked CPU
retirements at T=37,115,532. Its original host image fails the independent
PPU check at 64 left-edge pixels, despite exactly equal capture clocks. The
enabled-WY comparison fix is qualified separately with original fixtures and
actual emitted homebrew; the old saved image remains diagnostic.

A fresh actual continuation under commit
`96d06a9812dbaa1962041d19cee16dbded64d373` executes 33,174 more checked
retirements, reaching frame 514 and T=37,255,988. Its new opening-logo image
matches every one of the independent CPU-disabled PPU's 23,040 pixels. Both
last capture clocks are 37,251,411 T. The checker selects the final enabled
normal callback at the fixed end clock, never by matching images.

All 8,443,670 CPU records and 52,185,007 generated phase/clock rows also match
the corresponding prefixes retained by the original longer continuation.
CPU SHA-256 is
`b1e64d37fdb8acfecf70da230adba482e9e9108ccf151acd5117b051418ae156`;
phase SHA-256 is
`86b4930b9a5f4bf7eacec86d488f42d7f7829f772e76e1191f76f69d1b91007a`.
Raw pixels have SHA-256
`94a0a6dba4d7cd257d842387f7d3c223a6770904f11f39bf31f0b46639e0e712`.
The new private boot-progress export records the exact source checkpoint,
source/report hashes, renderer revision and reference-free game-state lineage.
The prior copyright export is retained. This is the Game Freak opening, with
no hardware-firmware, verified title or full timing-equivalence claim.

## One-tap opening-animation continuation

The original four-tap budget adds 4,194,304 checked records and ends at
12,604,800 records, T=55,525,400 and frame774. Its final image differs from
the pinned C PPU at 970 pixels despite equal capture clocks. The schema20
snapshot/report stay intact and no image is exported from that failed gate.

A qualified coefficient projection preserves that CPU/reference prefix and
all source attribution while adopting the exact one-tap bank. The conversion
executes neither CPU; ordinary restoration separately admits host schema21.
New execution checks 30,486 CPU/access records through T=55,654,668 and frame776.
Every retained final pixel matches CPU-disabled pinned SameBoy replay of the
211,693 actual generated bus writes. Both last capture clocks are 55,650,099 T.
The 778 C callbacks versus 776 host completions remain a separate startup/
ordinal limit; this is final-pixel equality at the fixed clock.

CPU trace SHA-256:
`ca9cf233c8b3f02b793e81cbaa50a14b6bba53ca4a0fcfa2bc2b5210eb9679c8`.
Phase trace SHA-256:
`4a1ace31937d91f1dbbeccab2335943f1a5d98f3727330f05b8744c45ae87535`.
Raw pixel SHA-256:
`a66c94c3a8a4cc175815dcc0ab8b8bc7485450f81e876944a5db671f8a0efb9d`.
The visible Gengar/Nidorino opening PNG, its provenance and the independent
report remain private. The boot-progress receipt includes the original
12,604,800-record coefficient boundary; the post-evolution export is unchanged.

The same checked CPU state continues toward the title gate with a 262,144-
record save cadence. The preceding budget spent 2,845.830523 s saving versus
10,429.995465 s executing; the wider cadence is an operational choice, not a
measured inference speedup. No hardware firmware execution, boot-to-title,
reference pixel substitution or full timing equivalence is claimed.

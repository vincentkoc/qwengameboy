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

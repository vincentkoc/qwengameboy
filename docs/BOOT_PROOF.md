# Private cartridge-entry proof

`bootproof.py` verifies an explicitly provided private provenance manifest, loads
its unchanged cartridge once into recurrent ROM, and compares every emitted CPU
commit against the independent scalar reference. The new reference bus derives
access timing from its own CPU access order and internal cycles. Only disclosed
peripheral inputs are replayed; model register/load/ALU values never supply the
reference result. Generated write phases must agree with independently derived
write times. The checker is not imported by the tensor executor.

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
independent scalar CPU/bus checker; the separate C comparison is the next gate.
No idle skipping, host opcode execution or pretrained generation is used by
the emitted execution path.

The original-input and timing regression gate passes 31 tests in 76.58 s,
including all 501 legal base/CB decode cases through actual emitted phases,
private-manifest tamper rejection, the synthetic C-cartridge adapter, scalar
semantics and the existing pinned C instruction/ALU oracle. Internal IRQ ACK
now explicitly bypasses external DMA denial in the independent reference.
A longer owner-cartridge C comparison is running separately.

# Running a private cartridge

`python -m qwengameboy.bootproof` runs an owner-supplied cartridge on emitted
weights and checks every instruction against independent references. It loads
the unchanged cartridge once into recurrent ROM; nothing is downloaded.

```sh
uv run python -m qwengameboy.bootproof \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --checkpoint checkpoints/dmg-1m-phased.safetensors \
  --private-report /private/path/red-boot.json --instructions 64 --c-oracle
```

- **Manifest:** entries give an explicit local `path`, `sha1` and `bytes`. The
  header must be MBC3 without RTC, with 32 KiB cartridge RAM and matching ROM
  capacity.
- **Privacy:** reports, snapshots and frames must be outside the checkout (the
  CLI rejects paths inside it) and are written mode 0600. They contain cartridge
  data. Never commit ROMs, artwork, saves or receipts.
- The emitted CPU checkpoint holds coefficients only, never the cartridge.

## Declared entry state

The run starts from a declared **post-firmware** profile, not from the boot ROM:
PC=0100, AF=01B0, BC=0013, DE=00D8, HL=014D, SP=FFFE, IME off, raw IF=1, IE=0,
DIV=AB00, LCDC=91, LY=0/dot=0/mode 2, zero VRAM/WRAM and no seeded logo. Initial
sound-register bytes are declared state, not audio emulation. Hardware boot
firmware execution is outside this proof.

## What is checked

- **Scalar CPU and bus reference.** Every emitted commit is compared with the
  independent scalar CPU. Its bus derives access timing from its own access
  order and internal cycles, and generated fetch/operand/read/write phases must
  agree. Only disclosed peripheral inputs are replayed into it.
- **Optional Peanut-GB (`--c-oracle`).** Runs the same cartridge in its own
  memory and peripherals and checks registers, cycles, low IF/IE bits and mapper
  banks. It samples I/O before advancing the instruction clock and discards
  scanline overshoot, so it can disagree on LY reads at line boundaries; it is
  not a sole hardware oracle and cannot resume from a snapshot.
- **Optional pinned SameBoy PPU** for frame pixels; see below and
  [SAMEBOY_REFERENCE.md](SAMEBOY_REFERENCE.md).

Model values never feed a reference, and reference values never feed the model.

## Long runs

| Option | Purpose |
|---|---|
| `--save-state PATH` | Atomically save model, host, mapper, decoder, histories and the independent reference state |
| `--resume PATH` | Verify ROM and model identity, restore each state to its own implementation |
| `--instructions N` | Budget of *new* instructions when resuming |
| `--save-every N` | Save after every N checked instructions |
| `--stop-on-lcd-off`, `--stop-at-frame N` | Stop at a guest-driven boundary |
| `--packed-histories` | Store CPU/phase histories as lossless chunks |
| `--profile` | Record native kernel counters in the report |
| `--private-frames DIR`, `--capture-limit N` | Record checked VBlank images |
| `--configure-lcd-off dmg`, `--configure-stat-off dmg` | Adopt precise LCD/STAT profiles at an LCD-off boundary |
| `--idle-cache`, `--loop-cache` | [Exact idle reuse](IDLE_CACHE.md) |
| `--forward-tape`, `--atomic-records`, `--coalesce-halt-io`, `--coalesce-halt-tima` | [Numeric replay and HALT I/O delivery](PHASED_LINK.md#numeric-replay) |
| `--action`, `--actions`, `--continue-actions`, `--append-actions`, `--stop-memory`, `--local-player` | [Buttons and the Qwen controller](PLAYER.md) |

A failed segment leaves the previous saved boundary intact; reusing a save path
replaces it only after every new instruction matches. Reports separate the
prefix, new instructions, execution time and snapshot I/O, and pin the runtime
source hashes at launch.

## Frame checks

`python -m qwengameboy.retained_ppu_check` re-verifies a saved run's frame
without running the CPU: it checks the CPU report against the snapshot (ROM,
CPU/phase hashes, clocks, counts, frame hashes), replays the generated bus
writes into CPU-disabled pinned SameBoy, and compares the final enabled frame at
the fixed end clock with the compiled machine's 23,040 pixels. It never searches
for a matching image or applies a shift. Pixel equality at that clock does not
establish full startup timing or frame-ordinal equivalence.

`python -m qwengameboy.static_frame_check` is a narrower check: a fresh SameBoy
renders only the saved VRAM, OAM and video registers. It proves static
video-memory consistency, not temporal behaviour.

## Results on Pokémon Red

Starting from the declared entry and running uninterrupted (no reference warm
start, no button input), the compiled CPU has been checked through:

- the copyright screen, the Game Freak logo and the opening animation, each
  final frame matching independent PPU replay; and
- **the title screen**: after about 22.4 million independently checked
  instruction records, every 160×144 pixel of the title frame
  matches SameBoy's replay of the generated writes.

Partway through, the run switched to [one-tap weights](CURRENT_SAMPLE.md) and
later [phase packets](PACKET_STATE.md) via explicit, ledgered projections. The
independent PPU counts a few more frame callbacks than the host, so this proves
final title pixels, not identical startup timing or animation cadence. The
checked images stay private.

For shorter targeted intervals (a battle frame, a single attack, an evolution),
the C reference prepares a starting state and emitted weights take over from
there; see [PREPARED_START.md](PREPARED_START.md).

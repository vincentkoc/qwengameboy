# DMG I/O masks and unused addresses

The optional `dmg_io=True` compiler setting (`compile --dmg-io`) emits read
masks inside the model so unused I/O bits read as ones:

- JOYP bits 6–7, SC bits 1–6, TAC bits 3–7, IF bits 5–7 and STAT bit 7.
- IE keeps its written high bits.
- Unmapped DMG I/O reads return FF and ignore writes, even when a reduced
  circuit omits the backing page: FF03, FF08–FF0E, FF15, FF1F, FF27–FF29 and
  FF4C–FF7F. CGB registers in that last range stay unmapped.

`Machine` initializes joypad lines and STAT/coincidence through visible input
tokens. The host mirror applies the same unmapped behaviour for DMA; CPU reads
use recurrent memory and the emitted mask gates. Raw IF/IE heads keep written
bytes; only the bus read is masked.

```sh
uv run python -m qwengameboy compile --timed-writes --dmg-io \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/dmg-cpu.safetensors
```

Without `--dmg-io`, raw I/O remains available for synthetic fixtures (including
fetches from mutable I/O storage). This is not a complete DMG compatibility
profile, and no boot ROM is supplied.

## Hardware vectors

`tests/oracles/dmg_io_vectors.json` adapts 142 non-audio bit and unused-address
cases from Gekkio's hardware-verified Mooneye `acceptance/bits/unused_hwio-GS.s`
(MIT; see [PROVENANCE.md](../PROVENANCE.md)). Each vector runs a short original
homebrew program through actual weights, checks every commit against the scalar
oracle and checks the expected masked value. All 142 pass. Stock HF also matches
the masked IF load, a write/load pair and an early IRQ transition.

This is selected-vector qualification, not a pass of the upstream Mooneye ROM.

## Sound-register read-back

A DMG returns ones for sound-register bits that cannot be read back. By default
the host leaves the CPU's written byte in place. Pokémon Red's music engine
reads NR11 and keeps the duty bits, so with a written CC the hardware answer is
FF while the default host returns CC.

The opt-in host profile `audio_registers="dmg"` (on `Machine` and
`off_start.create`) models read-back for FF10–FF26:

| Register | Unreadable bits | Register | Unreadable bits |
| --- | --- | --- | --- |
| NR10 FF10 | 80 | NR30 FF1A | 7F |
| NR11 FF11 | 3F | NR31 FF1B | FF |
| NR12 FF12 | 00 | NR32 FF1C | 9F |
| NR13 FF13 | FF | NR33 FF1D | FF |
| NR14 FF14 | BF | NR34 FF1E | BF |
| NR21 FF16 | 3F | NR41 FF20 | FF |
| NR22 FF17 | 00 | NR42 FF21 | 00 |
| NR23 FF18 | FF | NR43 FF22 | 00 |
| NR24 FF19 | BF | NR44 FF23 | BF |
| NR50 FF24 | 00 | NR51 FF25 | 00 |

NR52 (FF26) keeps only its power bit and reads 70 or F0. While sound is off,
every other register reads as cleared and ignores writes; switching sound off
clears them. Values follow Pan Docs "Audio Registers".

The CPU still stores its own byte. The host then sends the read-back value as a
logged `io-feedback` input (the same route LY uses), so CPU coefficients are
unchanged and every correction is visible in the input trace. Snapshots record
the profile; older states load as `legacy`. A legacy state can adopt it between
records with `Machine.enable_audio_readback()` or, under strict checking,
`SameBoySession.adopt_audio_readback()`. Adoption treats retained bytes as the
last values written, so it cannot recover writes made while sound was off.

Not modelled: sound synthesis, NR52 channel-status bits (they read 0), wave-RAM
access rules, and length or sweep side effects. Under strict SameBoy checking
any such difference fails closed.

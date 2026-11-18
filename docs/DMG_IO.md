# DMG I/O masks and unused addresses

The optional `dmg_io=True` compiler setting (`compile --dmg-io`) emits read masks
for JOYP bits 6–7, DMG SC bits 1–6, TAC bits 3–7, IF bits 5–7 and STAT bit 7.
These unused bits read as ones inside the model. IE retains its written high
bits. Unmapped DMG I/O reads return FF and writes are ignored, including when a
reduced circuit omits a backing memory page. Non-audio unmapped locations are
FF03, FF08–FF0E, FF15, FF1F, FF27–FF29 and FF4C–FF7F. CGB registers in the latter
range remain unmapped on this DMG target. No boot ROM is supplied.

`Machine` initializes joypad lines and STAT/coincidence through visible peripheral
input tokens. The host mirror uses the same unmapped-address behavior for DMA;
CPU reads still use recurrent memory and emitted mask gates. Raw IF/IE trace
heads retain written bytes; only the documented bus read is masked. Sound
synthesis remains unimplemented; sound-register read-back is the opt-in host
profile [below](#sound-register-read-back).

```sh
uv run python -m qwengameboy compile --timed-writes --dmg-io \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/dmg-cpu.safetensors
uv run python -m qwengameboy run --timing reads \
  --checkpoint checkpoints/dmg-cpu.safetensors --rom /path/to/owner-cartridge.gb \
  --instructions 100
```

Raw I/O remains available for earlier synthetic fixtures, including controlled
fetches from mutable I/O storage. `dmg_io=True` intentionally changes those bus
semantics. It is not a complete DMG hardware-compatibility profile.

## Independent hardware vectors

`tests/oracles/dmg_io_vectors.json` adapts 142 non-audio bit/unused-address cases
from Gekkio's hardware-verified Mooneye `acceptance/bits/unused_hwio-GS.s` at
`31510e12eea6286d36eea060a6adde755e1067aa`. Its full MIT notice is preserved at
`tests/oracles/mooneye.LICENSE`. The project executes original five-instruction
homebrew for each vector through actual weights and compares every CPU commit
with the independent scalar oracle, then checks the externally sourced mask and
expected value. All 142 cases passed (67.42 s).

This is selected vector qualification, not execution or passage of the upstream
Mooneye ROM. Audio vectors are excluded. Stock unmodified HF also matches the
masked IF load, write/load pair and early IRQ transition (95.37 s). The reduced
no-backing-page case passes a separate stock HF/native comparison (48.47 s). Reference,
peripheral/raster and disk checkpoint regressions passed (34 tests, 6.07 s).
Fresh-process full-memory CLI loading/execution with I/O masks passed (22.32 s).
Peripheral snapshot schema 3 retains the I/O profile and rejects older states.

## Sound-register read-back

A DMG returns ones for the bits of a sound register that cannot be read back.
By default the host leaves the byte the CPU wrote in place, so a guest that
reads a sound register sees its own write. Pokémon Red's music engine does
this: it reads NR11 and keeps the duty bits. With the written byte CC the
hardware answer is FF.

The opt-in host profile `audio_registers="dmg"` (`Machine`, `off_start.create`)
models that read-back for FF10–FF26:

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

NR52 (FF26) keeps only its power bit and reads 70 or F0. While sound is off
every other register reads as cleared and writes to it are ignored; switching
sound off clears them. The values are the documented DMG behaviour (Pan Docs,
"Audio Registers"); no Pan Docs text is copied.

The CPU still stores its own byte. The host then returns the read-back as a
logged `io-feedback` input, the route LY already uses, so CPU coefficients are
unchanged and every correction is in the input trace. Peripheral snapshot
schema 24 records the profile and rejects a state whose registers are not in
read-back form; older states load as `legacy`. A legacy state can adopt the
profile between records with `Machine.enable_audio_readback()` or, under the
strict checker, `SameBoySession.adopt_audio_readback()`. Adoption treats the
retained bytes as the last values written, so it cannot recover writes made
while sound was off.

Not modelled: sound synthesis, the NR52 channel-status bits (they read 0, so a
guest that reads NR52 while a channel plays will differ from hardware),
wave-RAM access rules, and length or sweep side effects. Under strict SameBoy
checking any such difference fails closed.

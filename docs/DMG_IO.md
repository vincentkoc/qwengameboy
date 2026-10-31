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
heads retain written bytes; only the documented bus read is masked. Audio
register semantics and sound synthesis remain unimplemented.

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

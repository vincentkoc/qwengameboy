# Provenance

This file records every upstream source the project copies, adapts or uses as
a reference, with pinned revisions. Licence scope is summarised in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Distribution boundary

No game ROM, boot ROM, extracted asset pack, save or runtime snapshot is in the
repository. The README contains one short third-party Pokémon Red gameplay replay
(`docs/images/gameplay-step.gif`); it is not covered by any code licence below. See
[rights and distribution](docs/RIGHTS.md).

## Implementation sources

### Qwenputer (generic circuit machinery)

Adapted from
[Qwenputer](https://github.com/divagr18/qwenputer/tree/f07a0b2e38271454c4d455dc2b9bf78d3d399170),
commit `f07a0b2e38271454c4d455dc2b9bf78d3d399170`, MIT, copyright 2026
Divyansh Agrawal. Its complete notice is at `qwengameboy/vendor/q35/LICENSE`.
Copied paths: `chipformer/dsl/graph.py` → `vendor/graph.py`;
`chipformer/q35/{ir,prims,emit,tiny}.py` → `vendor/q35/`.
Package imports are relocated. Only generic expression, exact numerical,
DeltaNet and checkpoint-emission machinery is reused. No CHIP-8 or RISC-V CPU,
ROM, pretrained weights or upstream game assets are included.

Local changes to the generic emitter: an optional zero-tensor factory supports
sparse coordinate emission; its bf16 check inspects explicit coefficients.
The ordinary dense factory remains the default. The NumPy emitted-tensor
executor and host peripherals are original implementations; neither embeds an
upstream CPU. Sparse coordinate checkpoints are distinct from stock HF files.

Packed ROM row-pair/byte-column storage in `rom.py` adapts the memory construction
in Qwenputer `chipformer/rv/core.py` (same pinned commit), specifically its DROM
row-pair query and byte-half decoding. Its MIT notice above applies. No RV CPU
logic is included; SM83 fetch/address/bank selection are original circuit gates.

Qwenputer's [`chipformer/q35/merge.py`](https://github.com/divagr18/qwenputer/blob/f07a0b2e38271454c4d455dc2b9bf78d3d399170/chipformer/q35/merge.py)
was inspected when designing the routed combined model; it is not copied.

### SM83 semantics and fixtures

SM83 scalar semantics and all homebrew fixtures are original implementations.
Instruction encoding and flags are checked against Pan Docs and RGBDS's
[GBZ80 reference](https://rgbds.gbdev.io/docs/v1.0.1/gbz80.7).
Pan Docs research revision: `gbdev/pandocs`
`89f82b2181dac4e335bbbdd1451534e6b3a716cf`.
No Pan Docs prose or external compliance suite is copied.

Peripheral research at that Pan Docs revision uses `OAM_DMA_Transfer.md`,
`Timer_Obscure_Behaviour.md`, `Rendering.md`, `Window.md`, `STAT.md`,
`LCDC.md`, `Serial_Data_Transfer_(Link_Cable).md` and the timer, serial,
interrupt, joypad, STAT and audio register pages. Implementations and
coordinate fixtures are local code.

The opt-in sound-register read-back profile uses the documented DMG read masks
for FF10–FF26 (Pan Docs "Audio Registers"). These are hardware facts; no Pan
Docs text or SameBoy audio code is copied, and no sound is synthesized.

Research starting point with no copied code: `dbreunig/nesformer`
`26b1b053f826154498926892815574580dc45c24`.

### Mooneye Test Suite (adapted vectors and fixtures)

Selected non-audio DMG I/O vectors in `tests/oracles/dmg_io_vectors.json` adapt
[Mooneye Test Suite unused_hwio-GS.s](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/bits/unused_hwio-GS.s),
commit `31510e12eea6286d36eea060a6adde755e1067aa`, MIT, copyright
2014–2022 Joonas Javanainen. The full notice is in `tests/oracles/mooneye.LICENSE`.
The local homebrew harness checks 142 adapted cases, not the upstream compiled
ROM. Audio vectors are excluded.

Original DMA start/restart/duration/source, TIMA/TMA reload, DIV-trigger and
rapid-toggle timing fixtures adapt the same pinned Mooneye experiments, under
the same retained MIT notice. The pinned sources are
[DMA start](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_start.s),
[restart](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_restart.s),
[duration](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma_timing.s),
[DMG source aliases](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/oam_dma/sources-GS.s),
[TIMA writes during reload](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tima_write_reloading.s),
[TMA writes during reload](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tma_write_reloading.s),
[DIV-triggered increments](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/tim01_div_trigger.s)
and [rapid timer toggling](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/timer/rapid_toggle.s).
The same MIT-attributed TIMA/TMA reload-write bodies are also reused inside
valid original cartridges for independent SameBoy CPU/timer comparisons.
The DMA-to-frame fixture is original guest code with original expected pixels.
The original shared-line STAT blocking fixture adapts
[Mooneye stat_irq_blocking.s](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/ppu/stat_irq_blocking.s);
its hardware table qualifies DMG ABC, MGB and later models and explicitly fails
DMG 0, which is not qualified here. The pinned
`acceptance/serial/boot_sclk_align-dmgABCmgb.s` identifies an unqualified
silicon serial clock-phase limit (see [docs/REFERENCE.md](docs/REFERENCE.md#serial-and-the-link-cable)).
No upstream ROM or test binary is included.

### Qwen3.5-0.8B (optional, not distributed)

[Qwen/Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B/tree/2fc06364715b967f1860aea9cf38778875588b17),
revision `2fc06364715b967f1860aea9cf38778875588b17`, Apache-2.0, used unchanged
through stock HF. Its learned tensor file has SHA-256
`04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696`
(1,746,942,600 bytes), matching the pinned official repository's LFS metadata.
No pretrained parameters are redistributed. Controller code and the textual
observation/action ABI are original; this is separate from the compiled CPU
and does not claim pretrained Pokémon play or vision.

The routed combined model retains those official frozen text modules and their
nonpersistent rotary buffers. Its optional W8A8 adapter quantizes learned layer
projections using per-channel/per-token symmetric scales and Torch integer
matrix products. These derived learned weights retain the original Apache-2.0
licence. Exact emitted SM83 coefficients and state are outside that
transformation. Neither original nor derived learned weights are distributed.

The exact Qwen Apache-2.0 licence is retained, unchanged, at
`docs/licenses/Qwen-Apache-2.0.txt`. The pinned model file listing has no
separate NOTICE file.

## Test-only references

### Peanut-GB

`tests/oracles/peanut_gb.h` is copied unchanged from
[Peanut-GB](https://github.com/deltabeard/Peanut-GB/blob/d0bcca771c83a2638c93a9ae61f3d51f226dc905/peanut_gb.h),
commit `d0bcca771c83a2638c93a9ae61f3d51f226dc905`. Its full MIT notices
(Mahyar Koshkouei, 2018–2023, and included SameBoy code by Lior Halphon,
2015–2019) are preserved in the header. It is compiled only into pytest or
private temporary storage and never used for production execution.

The following adapters around that unchanged header are original:

- `peanut_probe.c`: scalar instruction/ALU probe.
- `peanut_frame.c`: enables the pinned renderer for homebrew image comparison.
- `peanut_frame_events.c`: test-only VBlank/LCD-off event observer; its hooks
  update a separate allocation and leave CPU and display logic unchanged.
- `peanut_cartridge.c`: read-only cartridge adapter. It embeds no cartridge
  bytes; initial registers are a declared post-firmware profile, not an included
  boot ROM or seeded logo.
- `peanut_prepare.c`: read-only export wrapper used for private declared-start
  preparation. It records whether a cable was ever attached; its EI-settled
  admission check reads only the reference's immutable ROM predecessor.
- `peanut_link.c`: byte-callback transport between two isolated C contexts.

None of these supplies CPU results to a production executor.
`qwengameboy/reference_play.py` drives the same unchanged reference only for
explicitly labelled private preparation.

### SameBoy

[SameBoy Core](https://github.com/LIJI32/SameBoy/tree/1506d8046b411bd61c10cfd23c7c5c694d16535d/Core),
revision `1506d8046b411bd61c10cfd23c7c5c694d16535d`, Expat, copyright
2015–2026 Lior Halphon. Its complete notice is retained in
`tests/oracles/sameboy.LICENSE`. Core sources are acquired on request into the
ignored `checkpoints/` directory, with each Git blob hash verified against
`tests/oracles/sameboy-source.json`. No boot ROM, cartridge, frontend or
commercial asset is acquired. Acquiring the sources implies no compatibility
claim.

The original `tests/oracles/sameboy_probe.c` adapter exposes the bit-callback
serial API, read-only CPU registers, raw divider, visible/internal TIMA and
reload metadata, and a PPU-only mode driven by generated bus writes (CPU
stepping disabled). Upstream sources are unchanged. These observations are
independent test results and never feed emitted CPU execution. Known HALT
dispatch sampling and TIMA-cancellation IF differences are documented in
[docs/VERIFICATION.md](docs/VERIFICATION.md#known-differences).

### Production adaptations of SameBoy

Two opt-in host peripheral profiles adapt pinned SameBoy rules, under the
same retained Expat notice (also shipped at `qwengameboy/vendor/sameboy.LICENSE`):

- **DMG-B JOYP row settling** adapts the row-transition delay table and
  pending-write rules from `Core/memory.c` and `Core/joypad.c`. Independent
  checks configure the reference through its public no-bounce option for ideal
  digital inputs.
- **Paired divider cable** adapts clock/count and data-line latch rules from
  `Core/timing.c`, `Core/memory.c` and `Core/gb.c`. Only single-bit transport and
  peripheral state cross endpoints.

These implement disclosed peripherals with traced MMIO responses. CPU opcodes,
registers and game logic remain executed by emitted weights.

## Validation inputs (private)

Owner-provided Red/Blue builds from pret/pokered revision
`c9181e91388686b6e8618cf6bef58506d93214f8` are used only as private validation
inputs. Their manifest and ROM hashes remain outside Git. No ROM, save, game
build output, input recipe, frame sequence or guest-written SRAM is copied here.

## Notices in package distributions

The SameBoy notice is retained at `qwengameboy/vendor/sameboy.LICENSE` so it
accompanies the adapted production peripheral code in a wheel. The Qwenputer
notice remains at `qwengameboy/vendor/q35/LICENSE`. Original project code is
licensed under the root MIT LICENSE; dependency notices remain in effect and are
included via package licence metadata.

The combined-model save operation writes a tensor file, not a distribution
package with licence and notice sidecars. Before distributing original or
quantized Qwen bundles, follow the
[model distribution checklist](docs/RIGHTS.md#distributing-a-qwen-bundle).
Do not distribute runtime state containing game data without permission.

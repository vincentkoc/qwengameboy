# Provenance

## Current distribution boundary

The README contains one third-party Pokémon Red screenshot for a technical
comparison. It is not covered by the code dependency licences below. Earlier
statements that no commercial artwork was included describe their original
checkpoints, not that screenshot. No game ROM, boot ROM, extracted asset pack,
save or runtime snapshot is included in the current tree. See
[rights and distribution](docs/RIGHTS.md) for the remaining release conditions.

## Implementation sources

Generic circuit machinery is adapted from
[Qwenputer](https://github.com/divagr18/qwenputer/tree/f07a0b2e38271454c4d455dc2b9bf78d3d399170),
commit `f07a0b2e38271454c4d455dc2b9bf78d3d399170`, MIT, copyright 2026
Divyansh Agrawal. Its complete notice is at `qwengameboy/vendor/q35/LICENSE`.
Copied paths: `chipformer/dsl/graph.py` → `vendor/graph.py`;
`chipformer/q35/{ir,prims,emit,tiny}.py` → `vendor/q35/`.
Package imports are relocated. Only generic expression, exact numerical,
DeltaNet and checkpoint-emission machinery is reused. No CHIP-8 or RISC-V CPU,
ROM, pretrained weights or upstream game assets are included.

SM83 scalar semantics and all homebrew fixtures are original implementations.
Instruction encoding and flags are checked against Pan Docs and RGBDS's
[GBZ80 reference](https://rgbds.gbdev.io/docs/v1.0.1/gbz80.7).
Pan Docs research revision: `gbdev/pandocs`
`89f82b2181dac4e335bbbdd1451534e6b3a716cf`.
No Pan Docs prose or external compliance suite is copied.

Other research starting points, no copied code:
`dbreunig/nesformer` `26b1b053f826154498926892815574580dc45c24`;
pret/pokered remains a potential commercial-game validation source.
No commercial ROMs, extracted asset packs or machine-local receipts are distributed.
The contextual screenshot is the exception described above.

Local changes to the generic emitter: an optional zero-tensor factory supports
sparse coordinate emission; its bf16 check inspects explicit coefficients.
The ordinary dense factory remains the default. The NumPy emitted-tensor
executor and host peripherals are original implementations; neither embeds an
upstream CPU. Sparse coordinate checkpoints are distinct from stock HF files.

Packed ROM row-pair/byte-column storage in `rom.py` adapts the memory construction
in Qwenputer `chipformer/rv/core.py` (same pinned commit), specifically its DROM
row-pair query and byte-half decoding. Its MIT notice above applies. No RV CPU
logic is included; SM83 fetch/address/bank selection are original circuit gates.

Test-only independent C oracle: `tests/oracles/peanut_gb.h` is copied unchanged
from [Peanut-GB](https://github.com/deltabeard/Peanut-GB/blob/d0bcca771c83a2638c93a9ae61f3d51f226dc905/peanut_gb.h),
commit `d0bcca771c83a2638c93a9ae61f3d51f226dc905`. Its full MIT notices
(Mahyar Koshkouei, 2018–2023, and included SameBoy code by Lior Halphon,
2015–2019) are preserved in the header. The C probe adapter is original.
It is compiled only into pytest temporary storage and never used for production
execution. No upstream ROM, test cartridge, commercial asset or save was copied.

The original `tests/oracles/peanut_frame.c` adapter enables the same pinned
Peanut-GB renderer solely for independent homebrew image comparison. No external
game/ROM assets are copied. Peripheral timing research uses the pinned Pan Docs
`OAM_DMA_Transfer.md`, `Timer_Obscure_Behaviour.md` and `Rendering.md`; implementation
and original coordinate fixtures are local code, with the qualified limits in
`docs/FRAME_PROOF.md`.

Optional local language-controller checkpoint:
[Qwen/Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B/tree/2fc06364715b967f1860aea9cf38778875588b17),
revision `2fc06364715b967f1860aea9cf38778875588b17`, Apache-2.0, used unchanged
through stock HF. Its complete LICENSE remains with ignored local weights.
No pretrained parameters are redistributed in this repository. Controller code
and textual observation/action ABI are original; this is separate from the
compiler-generated CPU and does not claim pretrained Pokémon play or vision.
The local smoke's unchanged learned tensor file has SHA-256
`04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696`
(1,746,942,600 bytes), matched to the pinned official repository's LFS metadata.

The routed combined model retains those same official frozen text modules and
their nonpersistent rotary buffers. Its optional original CPU W8A8 adapter
quantizes learned layer projections using per-channel/per-token symmetric
scales and Torch integer matrix products. These derived learned weights retain
the original Apache-2.0 license. Exact emitted SM83 coefficients and state are
outside that transformation. Neither original nor derived learned weights are
distributed here.

Selected non-audio DMG I/O vectors in `tests/oracles/dmg_io_vectors.json` adapt
[Mooneye Test Suite unused_hwio-GS.s](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/bits/unused_hwio-GS.s),
commit `31510e12eea6286d36eea060a6adde755e1067aa`, MIT, copyright
2014–2022 Joonas Javanainen. The full notice is in `tests/oracles/mooneye.LICENSE`.
The original local homebrew harness checks 142 adapted cases, not the upstream
compiled ROM. No commercial ROM or upstream test binary is included. I/O mask
research also uses the pinned Pan Docs timer, serial, interrupt, joypad and STAT
register documentation. Audio semantics remain outside this qualification.

Original DMA start/restart/duration/source, TIMA/TMA reload, DIV-trigger and
rapid-toggle timing fixtures adapt
the same pinned Mooneye experiments, with the same retained MIT notice. Exact
source links and the qualification scope are in `docs/DMA_TIMER.md`. These
exercise the emitted CPU rather than distributing or claiming upstream ROMs.

Window-Y latch research uses `Window.md` at the same pinned Pan Docs revision.
The progressive implementation and raster/compiled fixtures are original.

Owner-provided Red/Blue builds from pret/pokered revision
`c9181e91388686b6e8618cf6bef58506d93214f8` are now used only as private validation
inputs. The supplied manifest and independently checked ROM hashes remain in
private state outside Git. No ROM, save or game build output is copied here. The README screenshot is
the separately documented presentation exception above.
`peanut_cartridge.c` is an original test-only adapter to the already pinned
Peanut-GB header; it compiles without embedding cartridge bytes and never feeds
CPU results to a production executor. Initial register values are a declared
post-firmware test profile, not an included boot ROM or seeded logo.


DMG STAT-write transient research uses `STAT.md` at the same pinned Pan Docs
revision. The original shared-line blocking fixture adapts
[Mooneye stat_irq_blocking.s](https://github.com/Gekkio/mooneye-test-suite/blob/31510e12eea6286d36eea060a6adde755e1067aa/acceptance/ppu/stat_irq_blocking.s),
under the already retained MIT notice. Its hardware table qualifies DMG ABC,
MGB and later models, and explicitly fails DMG 0; the latter is not qualified
here. No upstream ROM or commercial bytes are copied.

The original `reference_play.py` and cartridge adapter frontend use that same
unchanged pinned C reference only for explicitly labeled private preparation.
The private input recipes, full frame sequences and guest-written SRAM remain
outside Git. One later README screenshot is included as documented above.
No new upstream source or extracted game asset pack is included.
`peanut_prepare.c` is an original read-only export wrapper around that unchanged
execution adapter. It is used only for private declared-start preparation.
Its conservative EI-settled admission check reads only the reference's immutable
ROM predecessor; it neither changes execution nor provides a production fetch.
The unchanged adapter identity keeps earlier private replay recipes reproducible.

Disconnected serial behavior is researched against `Serial_Data_Transfer_(Link_Cable).md`
at the pinned Pan Docs revision. The pinned Mooneye
`acceptance/serial/boot_sclk_align-dmgABCmgb.s` identifies an unqualified silicon
clock-phase limit. The standalone fixture and shared serial shifter are original;
no new upstream source or test binary is copied. Exact links and ABI limits are
in `docs/PHASED_LINK.md`.

`peanut_link.c` is an original test-only byte-callback transport around the same
unchanged pinned CPU and read-only cartridge adapters. It adds no upstream code
or assets. Its original homebrew checks compare separate C contexts with actual
emitted CPU execution; the byte oracle is not a production backend or independent
silicon edge-timing implementation. The adapter and fixture limitations are in
`docs/PHASED_LINK.md`.

The DMA-to-frame fixture is original guest code and original coordinate-expected
pixels. Its standalone C pixel comparison uses the existing unchanged
`peanut_frame.c`/pinned Peanut-GB renderer, with the same retained MIT notices.
No cartridge binary, upstream test ROM or commercial asset is included.

Additional test-only reference under qualification:
[SameBoy Core](https://github.com/LIJI32/SameBoy/tree/1506d8046b411bd61c10cfd23c7c5c694d16535d/Core),
revision `1506d8046b411bd61c10cfd23c7c5c694d16535d`, Expat, copyright
2015–2026 Lior Halphon. Its complete notice is retained in
`tests/oracles/sameboy.LICENSE`. Core sources are cached unchanged under ignored
`checkpoints/`, with each Git blob hash verified at acquisition. No boot ROM,
cartridge, frontend or commercial assets are acquired. Its bit callback API is
for separate validation only; production SM83 results still come from emitted
weights. No SameBoy compatibility or trade pass is implied by source acquisition.

The original private-preparation wrapper now tracks whether its reference
context has ever had a cable attached. This is export admission metadata, not
a change to the pinned CPU or byte transport. Only a never-connected external
wait can initialize a declared zero-bit waiting port; no C serial polling
counter is treated as silicon bit phase.

The local SameBoy adapter also exposes read-only CPU registers, raw divider,
visible/internal TIMA and timer reload metadata for original reset-based
homebrew comparisons. No upstream CPU/timer implementation is copied or
modified. These observations remain independent test results and never feed
emitted CPU execution. The known HALT dispatch sampling gap and the distinct
initial-condition adapters are documented in `docs/SAMEBOY_REFERENCE.md`.

The existing MIT-attributed TIMA/TMA reload-write bodies are also reused in
valid original cartridges for full independent CPU/timer boundary comparisons.
The pinned SameBoy TIMA-cancellation IF discrepancy is characterized explicitly;
neither upstream source nor production timer behavior is modified to hide it.

The original SameBoy adapter also supports a bounded PPU-only trace checker.
It calls the unchanged pinned Core's peripheral clock and memory-write APIs,
disables CPU stepping for that context, and records callback pixels/metadata.
This is independent validation driven by generated bus writes, separate from
both the scalar CPU oracle and the production host PPU. Upstream sources and
their retained Expat notice remain unchanged.

The production host's opt-in DMG-B JOYP row-settling profile adapts the row
transition delay table and pending-write rules from that pinned SameBoy
`Core/memory.c` and `Core/joypad.c`. Copyright 2015–2026 Lior Halphon, Expat;
the complete retained notice above covers this adaptation. It implements only
the disclosed controller peripheral, with traced MMIO responses. CPU opcodes,
registers and game logic remain executed by emitted weights. Independent CPU
and row-read/write-clock tests use the unchanged pinned reference, configured
through its public no-bounce option for the declared ideal digital inputs.

The opt-in paired divider cable extends the host serial profile using the
pinned SameBoy `Core/timing.c`, `Core/memory.c` and `Core/gb.c` clock/count and
data-line latch rules, under the same retained Expat notice. Only single-bit
transport and peripheral state cross endpoints. Generated CPU writes and
divider edges drive it; no reference CPU result supplies execution state.

The opt-in sound-register read-back profile uses the documented DMG read masks
for FF10–FF26 (Pan Docs "Audio Registers", research revision above). These are
hardware facts; no Pan Docs text or SameBoy audio code is copied, and no sound
is synthesized. The unchanged pinned SameBoy reference checks the result.

## Notices in package distributions

The SameBoy notice is also retained at `qwengameboy/vendor/sameboy.LICENSE`
so the notice accompanies the adapted production peripheral code in a wheel.
The Qwenputer notice remains at `qwengameboy/vendor/q35/LICENSE`.
Original project code is now licensed under the root MIT LICENSE. These
dependency notices remain in effect and are included via package licence metadata.
See THIRD_PARTY_NOTICES.md for the scope of each grant.

The combined-model save operation writes a tensor file, not a distribution
package with licence and notice sidecars. Before distributing original or
quantized Qwen bundles, supply the applicable Apache-2.0 licence, notices and
modification disclosures. Do not distribute runtime state containing game data
without the necessary permission.


The exact pinned Qwen Apache-2.0 licence is also retained, unchanged, at
`docs/licenses/Qwen-Apache-2.0.txt`. The pinned model file listing has no separate
NOTICE file. No pretrained weights were added. See `docs/RIGHTS.md` for required
attribution and modification disclosures when distributing a derived bundle.

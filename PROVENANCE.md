# Provenance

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
Peanut-GB and pret/pokered remain potential independent validation sources.
No commercial ROMs/assets or machine-local receipts are distributed.

Local changes to the generic emitter: an optional zero-tensor factory supports
sparse coordinate emission; its bf16 check inspects explicit coefficients.
The ordinary dense factory remains the default. The NumPy emitted-tensor
executor and host peripherals are original implementations; neither embeds an
upstream CPU. Sparse coordinate checkpoints are distinct from stock HF files.

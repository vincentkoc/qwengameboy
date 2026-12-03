# Third-party notices

[MIT](LICENSE) covers Vincent Koc's original source code, homebrew fixtures and
project documentation. It does not relicense upstream material, pretrained
weights, third-party imagery or trademarks. The cover illustration and replay
media are not granted a licence by the source-code licence.

## Code included in this repository

- **Qwenputer** — copyright 2026 Divyansh Agrawal, MIT. Adapted generic circuit
  code in `qwengameboy/vendor/graph.py`, `qwengameboy/vendor/q35/` and the ROM
  construction in `qwengameboy/rom.py`. Full notice:
  [Qwenputer MIT](qwengameboy/vendor/q35/LICENSE).
- **SameBoy** — copyright 2015–2026 Lior Halphon, Expat/MIT. Adapted host
  peripheral behaviour; full notice:
  [packaged SameBoy notice](qwengameboy/vendor/sameboy.LICENSE).
  The independently acquired reference Core is not bundled.
- **Peanut-GB** — copyright 2018–2023 Mahyar Koshkouei, MIT, including SameBoy
  material copyright 2015–2019 Lior Halphon. Test-only source and complete
  notices: [peanut_gb.h](tests/oracles/peanut_gb.h).
- **Mooneye Test Suite** — copyright 2014–2022 Joonas Javanainen, MIT. Adapted
  test vectors and timing fixtures; full notice:
  [Mooneye MIT](tests/oracles/mooneye.LICENSE).

Exact revisions, copied paths and changes are in [PROVENANCE.md](PROVENANCE.md).
Retain these notices when redistributing the affected code. Python dependencies
are installed separately and keep their own licences; a bundled environment
must also include the notices required by the dependency versions it contains.

## Optional Qwen weights — not included

The pinned **Qwen/Qwen3.5-0.8B** checkpoint at
`2fc06364715b967f1860aea9cf38778875588b17` is Apache-2.0, copyright 2026
Alibaba Cloud. Its [complete upstream licence](docs/licenses/Qwen-Apache-2.0.txt)
is retained here without changes. The pinned model repository contains no
separate NOTICE file. Recheck the licence and notices if changing checkpoints;
other models are not covered by this check.

MIT project code can be used with these Apache-2.0 weights. The learned weights
do **not** become MIT-licensed when combined with compiled CPU tensors or
quantized. Distributed Qwen-derived files need the Apache-2.0 licence, retained
applicable attribution, and prominent descriptions of modifications. See the
[model distribution checklist](docs/RIGHTS.md#distributing-a-qwen-bundle).
Apache-2.0 does not grant a general trademark or logo licence.

## Images and names

The short Pokémon Red gameplay replay (`docs/images/gameplay-step.gif`) is third-party game imagery, not MIT material.
The Qwen mark on the concept cover identifies the model used in this experiment;
no general right to reuse that mark or implication of endorsement is granted.
Game Boy, Pokémon and Qwen names and marks belong to their respective holders.
See [rights and distribution](docs/RIGHTS.md).

# Rights and distribution

This is an independent technical experiment. It is not a Nintendo or Qwen
product. No statement here guarantees protection from a takedown or lawsuit.
A source-code licence does not grant rights to third-party game content or marks.

## Included material

- Original implementation, homebrew fixtures and project documentation under
  [MIT](../LICENSE). Upstream code retains its own notices; pretrained weights,
  third-party imagery, trademarks and presentation media are outside this grant.
- Adapted or copied third-party code with notices recorded in
  [PROVENANCE.md](../PROVENANCE.md). Those notices retain their own scope.
- One short Pokémon Red gameplay replay in the README, selected by the owner.
  It uses a prepared state and scripted input; Qwen is idle. It is not licensed
  as source code. Attribution alone does not clear its use.
- Original homebrew captures and an AI-generated concept illustration.
  The illustration is not evidence of hardware operation or official endorsement.

Nintendo's [sharing guidelines](https://www.nintendo.co.jp/networkservice_guideline/en/index.html)
cover certain uses, not every emulator demonstration, repository or website.
Do not treat those guidelines as approval of this project or its gameplay footage.
Seek qualified legal review before relying on a legal exception or publishing
third-party imagery. Replacing the gameplay footage with original homebrew content reduces that
exposure further.

## Keep private game data outside the repository

Use only software and data you have the necessary rights to use. Supplying a
cartridge or building a reconstruction does not itself grant redistribution rights.
Do not distribute the following without the necessary permission:

- Game or boot ROMs, extracted graphics, music, or other copyrighted assets.
- Saves, RAM dumps, prepared states, traces or replays that contain game data.
- Model snapshots, caches or weights that contain or reconstruct cartridge data.

The compiler produces processor circuitry. Cartridge bytes load separately into
recurrent state. A runtime snapshot can therefore contain copyrighted ROM and
RAM data even when its filename looks like a model checkpoint. Compression,
encoding and conversion to tensors do not change the underlying rights.

Ignore rules reduce accidental commits. They are not a content scanner and can
be overridden. Inspect tracked files, Git history, release assets and build
artifacts before distribution. Deleting a file in a new commit does not remove
it from earlier commits, clones or platform caches.

## Release checks

1. Confirm rights for each included code dependency and visual asset.
2. Include MIT and all applicable [third-party notices](../THIRD_PARTY_NOTICES.md),
   without relicensing dependencies.
3. Check generated files for embedded game data and credentials.
4. Keep screenshots out of logos, badges and product branding.
5. Describe measured results and their limits, without implying endorsement or legal clearance.
6. Review the Git history and hosted assets separately from the current tree.

A rights review does not replace a security or runtime-correctness audit.

## Distributing a Qwen bundle

The pinned Qwen3.5-0.8B weights are Apache-2.0, not MIT. The combined-model save
operation still writes a tensor file, **not a release-ready distribution**. Before
sharing any original or quantized Qwen-derived export:

1. Include [the full upstream licence](licenses/Qwen-Apache-2.0.txt) alongside it.
2. Retain the attribution: "Qwen3.5-0.8B, copyright 2026 Alibaba Cloud", the
   upstream model identity and revision from [PROVENANCE.md](../PROVENANCE.md).
   The pinned upstream revision has no separate NOTICE file; include one if a
   later source does.
3. Mark each modified weight file prominently as a QwenGameBoy derivative and
   describe the changes. Also put that disclosure in an accompanying model card:
   retained Qwen text layers, added compiled SM83 circuitry, custom routing,
   omitted vision components, and quantization if used. Do not claim it is an
   official Qwen checkpoint. Retain embedded provenance; do not replace it with MIT.
4. Include the MIT licence and applicable code notices if distributing code too.
   Audit separately bundled tokenizers, libraries and other files.
5. Exclude cartridge data and runtime snapshots containing game data unless you
   have redistribution permission. A model licence does not clear game assets.

The Qwen mark remains a third-party mark, not an Apache-2.0 or MIT asset grant.
The cover's green QWENBOY display and original robot characters are concept
art, not an authentic firmware boot screen or a measured program output. Ash,
Pokémon characters and the GAME FREAK credit are absent from the cover. Its
retro title styling does not establish clearance for any third-party title art
or type treatment, or imply endorsement.

The owner chose to leave Git history unchanged. That is not clearance for the
historical media it contains; review it separately before public distribution.

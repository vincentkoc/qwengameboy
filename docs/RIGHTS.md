# Rights and distribution

QwenGameBoy is an independent technical experiment. It is not a Nintendo or Qwen
product. Nothing here guarantees protection from a takedown or a lawsuit. A
source-code licence does not grant rights to third-party game content or marks.

Contents: [Included material](#included-material) ·
[Keep private game data outside the repository](#keep-private-game-data-outside-the-repository) ·
[Images](#images) · [Release checks](#release-checks) ·
[Distributing a Qwen bundle](#distributing-a-qwen-bundle)

## Included material

- Original implementation, homebrew fixtures and project documentation fall under
  the [MIT licence](../LICENSE). Upstream code keeps its own notices. Pretrained
  weights, third-party imagery, trademarks and presentation media are outside the
  MIT grant.
- Adapted or copied third-party code has its notices recorded in
  [PROVENANCE.md](../PROVENANCE.md) and
  [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). Each notice keeps its own
  scope.
- One short Pokémon Red gameplay replay in the README, selected by the owner. It
  uses a prepared state and scripted input, and Qwen is idle. The source-code
  licence does not cover it. Attribution alone does not clear its use.
- Original homebrew captures and an AI-generated concept illustration. The
  illustration is not evidence of hardware operation or of official endorsement.

Nintendo's
[sharing guidelines](https://www.nintendo.co.jp/networkservice_guideline/en/index.html)
cover certain uses. They do not cover every emulator demonstration, repository or
website. Do not treat them as approval of this project or its gameplay footage.
Seek qualified legal review before you rely on a legal exception or publish
third-party imagery. Replacing the gameplay footage with original homebrew content
would reduce that exposure further.

## Keep private game data outside the repository

Use only software and data that you have the right to use. Supplying a cartridge
or building a reconstruction does not grant redistribution rights. Do not
distribute the following without permission:

- Game or boot ROMs, extracted graphics, music or other copyrighted assets.
- Saves, RAM dumps, prepared states, traces or replays that contain game data.
- Model snapshots, caches or weights that contain or reconstruct cartridge data.

The compiler produces processor circuitry. Cartridge bytes load separately into
recurrent state. A runtime snapshot can therefore contain copyrighted ROM and RAM
data, even when its filename looks like a model checkpoint. Compression,
encoding and conversion to tensors do not change the underlying rights.

Ignore rules reduce accidental commits. They are not a content scanner, and
someone can override them. Inspect tracked files, Git history, release assets and
build artifacts before you distribute. A commit that deletes a file does not
remove it from earlier commits, clones or platform caches.

The project's tools reject report, snapshot and frame destinations inside the
checkout. See [Getting started](GETTING_STARTED.md#compile-and-run-your-own-program).

## Images

These images illustrate the README. They are not new results. Do not use them to
imply real-time or autonomous Qwen play. Removed images can remain reachable in
Git history.

| File | What it is |
|---|---|
| `qwengameboy-cover.webp` | AI-generated concept art approved by the author (1600 × 900). The green display reads QWENBOY and shows two original pixel robots. The Qwen badge is third-party branding and not MIT-licensed. The retro title styling is a visual joke and claims no affiliation or clearance. It is not firmware output, gameplay or a hardware photo. |
| `gameplay-step.gif` | Owner-selected Pokémon Red replay, compressed to 960 × 540, 10 fps and 64 colours. One scripted RIGHT moves the player one tile from a prepared save state. The compiled CPU executes, host code renders and Qwen is idle. Playback is retimed, and the register and memory panels are explanatory, not live telemetry. It is third-party game imagery, not an MIT asset and not a grant of redistribution rights. |
| `qwen-and-cpu.gif`, `qwen-and-cpu.png` | A recorded, guided RIGHT replay (retimed) with illustrative layer highlights and an explanatory register and memory grid. |
| `homebrew-frame.png` | Enlarged 160×144 output of the original homebrew frame check. It holds no game ROM data. |

`gameplay-step.gif` is the only owner-approved third-party game visual. Do not add
other game media without the owner's approval.

## Release checks

1. Confirm the rights for each included code dependency and visual asset.
2. Include the MIT licence and all applicable
   [third-party notices](../THIRD_PARTY_NOTICES.md). Do not relicense
   dependencies.
3. Check generated files for embedded game data and credentials.
4. Keep screenshots out of logos, badges and product branding.
5. Describe measured results and their limits. Do not imply endorsement or legal
   clearance.
6. Review the Git history and the hosted assets separately from the current tree.

A rights review does not replace a security or runtime-correctness audit.

## Distributing a Qwen bundle

The pinned Qwen3.5-0.8B weights use Apache-2.0, not MIT. The combined-model save
operation writes a tensor file. It is **not a release-ready distribution**. Before
you share any original or quantized Qwen-derived export:

1. Include [the full upstream licence](licenses/Qwen-Apache-2.0.txt) with it.
2. Retain the attribution "Qwen3.5-0.8B, copyright 2026 Alibaba Cloud", and the
   upstream model identity and revision from [PROVENANCE.md](../PROVENANCE.md).
   The pinned upstream revision has no separate NOTICE file. Include one if a
   later source has it.
3. Mark each modified weight file prominently as a QwenGameBoy derivative and
   describe the changes. Put the same disclosure in an accompanying model card:
   the retained Qwen text layers, the added compiled SM83 circuitry, the custom
   routing, the omitted vision components and any quantization. Do not claim that
   it is an official Qwen checkpoint. Retain embedded provenance. Do not replace
   it with MIT.
4. Include the MIT licence and the applicable code notices if you distribute code
   too. Audit separately bundled tokenizers, libraries and other files.
5. Exclude cartridge data, and runtime snapshots that contain game data, unless
   you have redistribution permission. A model licence does not clear game
   assets.

The Qwen mark remains a third-party mark. Neither Apache-2.0 nor MIT grants it.

The owner chose to leave Git history unchanged. That does not clear the
historical media that history contains. Review it separately before public
distribution.

# Rights and distribution

This is an independent technical experiment. It is not a Nintendo or Qwen
product. No statement here guarantees protection from a takedown or lawsuit.
A source-code licence does not grant rights to third-party game content or marks.

## Included material

- Original implementation and homebrew fixtures, with no top-level licence yet
  selected for the original code. Do not describe the whole project as MIT-licensed.
- Adapted or copied third-party code with notices recorded in
  [PROVENANCE.md](../PROVENANCE.md). Those notices retain their own scope.
- One Pokémon Red screenshot in the README for a specific technical comparison.
  It is not licensed as source code. Attribution alone does not clear its use.
- Original homebrew captures and an AI-generated concept illustration.
  The illustration is not evidence of hardware operation or official endorsement.

Nintendo's [sharing guidelines](https://www.nintendo.co.jp/networkservice_guideline/en/index.html)
cover certain uses, not every emulator demonstration, repository or website.
Do not treat those guidelines as approval of this project or its screenshot.
Seek qualified legal review before relying on a legal exception or publishing
third-party imagery. Replacing the remaining screenshot with original homebrew
content reduces that exposure further.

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
2. Select an explicit licence for the original code, without relicensing dependencies.
3. Check generated files for embedded game data and credentials.
4. Keep screenshots out of logos, badges and product branding.
5. Describe measured results and their limits, without implying endorsement or legal clearance.
6. Review the Git history and hosted assets separately from the current tree.

A rights review does not replace a security or runtime-correctness audit.

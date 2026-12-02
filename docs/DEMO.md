# Demonstrations and offline replay

## Combined model on homebrew

The [combined-model proof](MERGED_MODEL.md) loads one bundle holding frozen
pretrained Qwen text layers and the full-memory compiled SM83. Qwen makes two
guided RIGHT decisions; the compiled CPU executes them through two original
homebrew frames via the disclosed host PPU; observations return to the preserved
language context. CPU records, pixels, stock language logits and disk/fresh-load
continuation are all checked independently.

```sh
python -m qwengameboy.mergedproof --language PINNED_QWEN_DIR \
  --cpu FULL_MEMORY_CPU_WEIGHTS --work PRIVATE_PROOF_DIR
```

## Offline HTML replay

Export the retained evidence to a single offline HTML file outside the repo:

```sh
python -m qwengameboy.merged_demo --report PRIVATE_PROOF_DIR/proof.json \
  --image PRIVATE_PROOF_DIR/compiled-homebrew.png \
  --source-commit FULL_PROOF_SOURCE_COMMIT --output PRIVATE_DEMO.html
```

The exporter admits only passing reports: it requires the source commit to match
every recorded implementation hash, decodes the PNG, checks its hashes against
the homebrew formula and checks the report's CPU, logit, continuation, action
and count assertions. A failed check, a different image or a missing frame
cannot be exported. Lossy (int8) reports need their own manifest and are
labelled as lossy. The report is evidence, not a signed attestation, and export
does not rerun inference.

The page embeds selected evidence and the original homebrew PNG only: no raw
observations, local paths, network resources or commercial assets. Navigating
it steps through the two recorded decisions and frames; it is a replay, not
inference or real-time play.

## Separate-controller frame proof

Before the combined bundle, the compiled CPU and a separately loaded Qwen
controller were tested together:

```mermaid
flowchart LR
    Screen[Completed screen shade grid] --> Player[Local pretrained Qwen]
    Player -->|strict button JSON| Host[Controller and peripheral ABI]
    Host -->|timestamped visible inputs| CPU[Emitted SM83 weights and recurrent memory]
    CPU -->|generated bus phases and writes| Host
    Host -->|disclosed host PPU| Screen
    CPU -. checked only .-> Ref[Independent scalar CPU oracle]
```

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
QWENGAMEBOY_PLAYER_MODEL=checkpoints/qwen3.5-0.8b-player \
uv run pytest -q -s tests/test_player_frame.py
```

See [PLAYER.md](PLAYER.md#proofs) for what this run checks. It uses a reduced
memory circuit; full-memory timing is in [PERFORMANCE.md](PERFORMANCE.md).

## Scope

These demos prove guided action-to-frame integration on original homebrew. They
do not show autonomous strategy, vision or real-time play. The host PPU is
progressive with documented stalls; a full tile-fetch FIFO, OAM corruption and
general collision timing remain outside the claim.

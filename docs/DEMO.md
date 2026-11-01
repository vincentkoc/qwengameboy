# Reproducible homebrew demonstrations

## Current combined-model proof and offline replay

The [merged-model acceptance](MERGED_MODEL.md) uses one loadable bundle containing
frozen pretrained Qwen text layers and exact emitted full-memory SM83 blocks.
Two learned actions run internally through the compiled CPU, complete original
homebrew frames through the disclosed host PPU, and return observations to the
preserved language context. All CPU/access records, pixels, retained stock
language logits and disk/fresh-loader continuation pass independent checks.
This is a custom routed runtime, not a stock-HF dense merged checkpoint.

Reproduce the actual inference proof with local pinned public weights:

```sh
python -m qwengameboy.mergedproof --language PINNED_QWEN_DIR \
  --cpu FULL_MEMORY_CPU_WEIGHTS --work PRIVATE_PROOF_DIR
```

Export its retained evidence to one offline HTML file outside the repository:

```sh
python -m qwengameboy.merged_demo --report PRIVATE_PROOF_DIR/proof.json \
  --image PRIVATE_PROOF_DIR/compiled-homebrew.png \
  --source-commit FULL_PROOF_SOURCE_COMMIT --output PRIVATE_DEMO.html
```

The complete source commit must match all eight retained implementation hashes
for token feedback, or all ten for the explicit vector-feedback proof v2.
The latter requires a CPU checkpoint emitted with `feedback=True`; the proof
runner selects its adapter from the combined file's declaration. Both actual
pretrained acceptances pass. Vector feedback uses emitted generated embeddings
and a custom scheduler, not ordinary `model.generate()` for CPU phases.
The exporter admits the passing pinned bf16 fixture and the explicitly qualified
MLP-only int8 variant described below. It decodes the actual PNG,
checks image/pixel hashes and the original homebrew formula, and checks the
report's CPU, stock-logit, continuation, action and count assertions. A rejected
int8 decision, different image, missing frame or failed check cannot be displayed
as this passing proof. Lossy reports require their separate typed manifest and
stock-comparison label. The retained report is evidence, not a signed attestation;
export does not rerun its independent models.

The HTML embeds only selected evidence and the original homebrew PNG. It omits
raw observations, machine-local paths and the full private report. There are no
network resources or commercial assets. Manual navigation shows the two actual
learned decisions, internally executed frames, observed measurements and explicit
host/model boundaries. Navigation is replay, not inference or real-time playback.
The second action advances the live machine; this guest polls direction only
during initial sprite setup. No autonomous strategy, commercial boot or trade is
established. No public posting or visibility change is implied.

The retained token export passes source/hash admission at proof source `bc3a2ee`;
the vector export passes at `ecb0f1e`. Eighteen exporter regressions cover
mismatched evidence/protocol, missing vector source hashes, private-field
omission, HTML escaping, source revision binding and execution of all four
navigation steps in a local JavaScript runtime (1.91 s). Browser access is
unavailable on the worker, so rendered
visual inspection of this HTML remains unverified. The embedded original PNG
retains its independent pixel proof.

Current private caption draft, for owner review:

> An SM83 CPU in exact compiled Qwen-compatible weights, routed alongside frozen
> pretrained Qwen in one loadable bundle. Two guided RIGHT actions produce
> independently checked original homebrew frames; both state banks resume
> exactly after disk reload. Text observations, host PPU and a custom runtime;
> no real-time or autonomous gameplay claim.

## Earlier separate-controller proof

The standalone SM83 circuit runs in actual emitted Qwen3.5-compatible weights.
A separate local pretrained Qwen text controller chooses buttons. The host
advances peripherals and renders a mirror of recurrent VRAM/OAM. It supplies
neither CPU results nor guest program logic.

```mermaid
flowchart LR
    Screen[Completed screen shade grid] --> Player[Local pretrained Qwen]
    Player -->|strict button JSON| Host[Controller and peripheral ABI]
    Host -->|timestamped visible inputs| CPU[Emitted SM83 weights and recurrent memory]
    CPU -->|generated bus phases and writes| Host
    Host -->|disclosed host PPU| Screen
    CPU -. checked only .-> Ref[Independent scalar CPU oracle]
```

The original homebrew selects direction buttons and enters STOP. The explicit
controller task requests RIGHT for one frame. After the button edge wakes it,
the guest reads JOYP, computes a sprite position, writes its original striped
tile and OAM, enables the LCD, and runs through a complete 70,224-T-cycle frame.
RIGHT places the sprite at screen X=8; no press would leave it at X=0. Neither
the controller adapter nor the host sets the coordinate directly.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
QWENGAMEBOY_PLAYER_MODEL=checkpoints/qwen3.5-0.8b-player \
uv run pytest -q -s tests/test_player_frame.py
```

The optional checkpoint and acquisition pin are in [PLAYER.md](PLAYER.md).
Without an explicit local checkpoint, the pretrained integration test skips;
the two independent C-renderer branch checks still run. The proof verifies the
learned weight hash before loading, compares every emitted CPU commit against
the independent scalar reference, and checks the completed frame against both
an explicit coordinate formula and the pinned Peanut-GB C renderer. The C
renderer checks a stable frame with the same button held; it is not an oracle
for STOP wake, startup blanking or cycle timing. The scalar reference checks the
STOP/wake CPU path separately.

No model or ROM download occurs during this command. All guest instructions,
including the frame loop, execute through emitted fetch/read/write phases and
the DMG I/O profile. There is no idle skipping. Setup, language generation and
compiled CPU execution are timed separately. This small proof uses a declared
reduced memory circuit; the unchanged 1 MiB full-memory speed benchmark is
reported separately in [PERFORMANCE.md](PERFORMANCE.md).

This is an explicit controller-task and button-to-frame integration proof.
It establishes neither autonomous game strategy nor vision, pretrained-weight
fusion, commercial compatibility, or a Pokémon battle/trade. The host PPU has
progressive pixels and timing stalls; a complete tile-fetch FIFO, OAM corruption
and collision pixels remain unqualified. No accelerated playback is presented.

Private caption draft, for owner review only:

> A Game Boy SM83 CPU compiled into Qwen-compatible weights, with recurrent
> machine memory. A separate pretrained Qwen reads a text screen and chooses
> RIGHT; the emitted CPU wakes, reads the joypad and draws an original homebrew
> frame. Independent CPU and image checks accompany the run. The PPU is on the
> host; this is not a Pokémon demo or a vision/fused-model claim.

No public post or visibility change is authorized by this document.

## Measured run

Darwin arm64, CPU bf16 pretrained inference, four Torch threads, native emitted
CPU backend. Model load 3.348290 s; compiled setup 3.573857 s; three pre-input
instructions 0.208677 s; language choice 25.168347 s; button-to-frame compiled
execution 251.909703 s. The integration test passed in 287.01 s.

The run generated 125,406 tokens: 86,826 CPU-record tokens and 38,580 bus-phase
tokens, plus 23,805 explicit runtime input tokens. All 2,994 CPU commits match
exactly. LCD enabled at T=592 and the frame completed at T=70,816: 70,224 LCD
T-cycles, 122,892 generated tokens excluding guest initialization.

- CPU trace SHA-256: `b6273b2b0dc2ddcefda0f5a3f1884ede66c5374f25dd105264d657445ea9d793`
- Timestamped phase trace: `2127c13c3da509034bf46f380144a08e285ebd7d5dab6aa69314456d541b2367`
- Completed frame: `ac6074d11ff11b47f8e6692f6a4fea483dc20d099ed979e5dc65eb29567127c9`

Both independent C-renderer branch checks passed in 3.01 s. Only RIGHT was
executed in this pretrained full-frame run; no-press is a C-renderer comparison
case. This is separate from the earlier LCD-off controller ABI smoke.

## Explicit lossy MLP-only replay

The exporter also admits the qualified 72-projection MLP-only W8A8 run at source
`c2de3c9`. It requires the exact module manifest/scope, phase-packet closed guest,
17,632 checked retirements, 28/28 matching stock greedy choices and the declared
lossy same-prefix comparison. Nonfinite errors, attention/all-projection manifests,
inconsistent bf16 labels, partial language checks or incorrect pixels reject.
The page displays the actual maximum logit error, 1.765625, in both its static
precision note and rendered check text. It claims no stock-logit byte equality.

The same command above exports the retained quantized report and actual PNG;
reproduction flags include `--language-int8 --language-int8-scope mlp`.
The source-bound private HTML is 10,243 bytes, SHA-256
`ff79574f71040fd66bb88c423a99743456cf27760906e50204909b88f3f93961`.
Actual Node navigation checks all four stages, the final physical/replayed
counts, 28/28 greedy agreement, lossy error/precision labels and private-data
omission. GUI visual QA remains unverified. This is recorded original-homebrew
evidence, without inference, commercial assets or a comparative timing claim.

All 65 exporter/matched-comparison tests pass in 3.60 s; Ruff passes.
The existing actual bf16 field/packet pair still admits unchanged at 7.80589%
lower mean frame CPU; the lossy replay adds no new speed measurement.

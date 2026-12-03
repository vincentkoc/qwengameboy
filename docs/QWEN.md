# Qwen controller and combined model

A pretrained Qwen3.5 model can choose Game Boy buttons while the compiled CPU
runs the game. This guide covers the text interface, the standalone controller
and the combined model that holds both sets of weights.

**Scope.** These features run guided tasks on original homebrew and short guided
continuations of prepared cartridge states. The project does not claim autonomous
play, vision, strategy or real-time speed. A host PPU renders the screen. The
combined model is a custom routed runtime, not a stock Hugging Face checkpoint.

Contents: [Observation and action](#observation-and-action) ·
[Get the model](#get-the-model) · [Standalone controller](#standalone-controller) ·
[Scripted buttons](#scripted-buttons) · [Combined model](#combined-model) ·
[Optional int8](#optional-learned-int8) · [Offline replay](#offline-html-replay)

## Observation and action

The observation is text: a 20×18 grid of shade averages from the last completed
screen, the screen hash, a frame counter and the held buttons. It exposes no CPU
registers, cartridge RAM, party data or instruction tokens. It is not vision.

The model must answer with exactly one JSON object:

```json
{"buttons":["RIGHT"],"frames":1}
```

The parser accepts only the eight Game Boy buttons and integer durations of 1 to
60 frames. It rejects everything else before any input applies, including extra
fields, `"frames":[1]`, commands and memory writes. It never coerces a value.
`Machine.set_buttons()` emits joypad and interrupt inputs, and a new press also
emits a wake token. The compiled CPU performs the JOYP read and all program logic.

## Get the model

The pinned checkpoint is Qwen/Qwen3.5-0.8B at revision
`2fc06364715b967f1860aea9cf38778875588b17` (Apache-2.0, about 1.75 GB). The runners
check the weight file's SHA-256 against [PROVENANCE.md](../PROVENANCE.md) and
refuse a different file. `checkpoints/` is Git-ignored.

```sh
uv run hf download Qwen/Qwen3.5-0.8B \
  --revision 2fc06364715b967f1860aea9cf38778875588b17 \
  --local-dir checkpoints/qwen3.5-0.8b-player
```

## Standalone controller

`player.py` loads an explicit local model with `local_files_only=True` and
`trust_remote_code=False`. It uses no network and no paid API, and a multimodal
checkpoint receives tokenized text only. Its language context stays separate from
the CPU trace.

```python
from qwengameboy.player import LocalQwenPlayer, apply, observe

player = LocalQwenPlayer("checkpoints/qwen3.5-0.8b-player")
action = player.choose(observe(machine))
next_observation = apply(machine, action, instruction_budget=10000)
```

Two checks:

```sh
# Controller ABI: Qwen chooses RIGHT, the CPU wakes and reads JOYP.
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python -m qwengameboy.playerproof \
  checkpoints/qwen3.5-0.8b-player --threads 4

# Button to frame: Qwen chooses RIGHT, the CPU draws a complete checked frame.
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
QWENGAMEBOY_PLAYER_MODEL=checkpoints/qwen3.5-0.8b-player \
uv run pytest -q -s tests/test_player_frame.py
```

In the second, a homebrew guest waits in STOP. The button edge wakes it, and it
reads JOYP, positions a sprite and runs a complete 70,224-T frame. RIGHT puts the
sprite at X=8, and no press leaves X=0. All 2,994 commits match the scalar
reference under both bus profiles, and the frame matches the formula and the
pinned C renderer. Without a local model the pretrained case skips. This shows one
explicit controller task. It is not autonomous strategy or vision, and says
nothing about Pokémon play.

**Interrupted actions.** `apply()` raises `ActionIncomplete` when the instruction
budget runs out. Its `.run` object keeps the button mask and absolute frame
deadline: call `run.advance(next_budget)` to continue, or save `run.snapshot()`
beside `machine.snapshot()` and call `ActionRun.restore(machine, saved_action)`.
Restore never presses the button again or extends the deadline.

**Qwen on a private cartridge.** `bootproof --local-player MODEL_DIR` takes its
next action from the player. The model sees only the `observe()` text, and the
action applies once. If the budget ends first, resume to the saved frame deadline
without asking the model again. Responses stay in the private report.
`--player-task` changes the instruction (default: one A press).

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python -m qwengameboy.bootproof \
  --manifest "$PRIVATE/manifest.json" --name pokered.gbc \
  --checkpoint checkpoints/dmg-cpu.safetensors \
  --resume "$PRIVATE/checked.safetensors" \
  --save-state "$PRIVATE/action-checked.safetensors" \
  --private-report "$PRIVATE/action-report.json" \
  --instructions 20000 --save-every 2048 --idle-cache \
  --local-player checkpoints/qwen3.5-0.8b-player
```

## Scripted buttons

A script replaces the model with a fixed action list. The CPU still runs every
instruction in weights, and the scalar reference still checks it.

- `bootproof --actions actions.json` runs an array of up to 4,096 strict
  button/frame objects. `prepared --actions` starts one from a prepared state.
- Each action has an absolute completed-frame deadline. A checked snapshot keeps
  the plan, completed deadlines and pending action.
- `--continue-actions` resumes an incomplete script, and a plain `--resume` that
  would discard it is rejected. `--append-actions` extends a finished script.
  `--continue-actions --stop-at-frame N` stops at a frame boundary.
- `--stop-memory stop.json` stops when exact WRAM bytes stay stable, for example
  `{"version":1,"bytes":[[49152,42]],"stable_frames":1}` (1 to 64 addresses in
  C000–DFFF, 1 to 120 stable frames). It is a stopping condition, not a pixel or
  gameplay check.

The compiled controller times deadlines at LY=0 and the C reference at VBlank.
[Verification](VERIFICATION.md#compare-and-export-frames) explains the comparison.

## Combined model

`merged.py` builds one bundle holding the frozen Qwen text layers and the emitted
SM83 coefficients, with one `forward` entry and two explicitly gated state banks.
It does not call `LocalQwenPlayer`, and stock Hugging Face cannot load it.

**Routing.**

- Language token IDs use Qwen's vocabulary. CPU token IDs use a disjoint range
  starting at the vocabulary size. Raw CPU tokens never enter language attention
  or chat history.
- A parsed action sets the buttons and a frame deadline. Completed host pixels
  become the next text observation.
- The language layers keep their KV, DeltaNet and convolution state across CPU
  phases. The CPU banks run on the exact native sparse kernel, and their state is
  untouched during language phases.
- The banks differ in width (Qwen 1,024, CPU 7,168), and the runtime skips the
  inactive bank exactly. Padding would not preserve bf16 arithmetic.
- The host still supplies the PPU, timer, DMA, joypad and other peripherals.

Qwen3.5-0.8B has 24 text layers, a 248,320-token vocabulary and bf16 weights. The
full-memory phased SM83 has 176 layers and a 12,288-token vocabulary. The bundle
keeps the official text modules and rejects whole-model dtype or device
conversion, and only the language bank may move or be quantized. The project
inspected Qwenputer's `merge.py`, which widens Qwen, and did not copy it
([PROVENANCE.md](../PROVENANCE.md)). The tokenizer is unchanged and supplied
separately.

**Snapshots** bind to the bundle's SHA-256 and hold the language cache bits, token
position, CPU numeric state, peripherals and any pending action deadline. A fresh
bundle load continues both banks exactly and never repeats a press. The runtime
rejects cross-vocabulary inputs, other bundles and incompatible cache API
versions.

### Run the homebrew check

```sh
uv run python -m qwengameboy compile --timed-writes --dmg-io \
  --rom-size 0x100000 --mapper mbc3 --output checkpoints/dmg-cpu.safetensors
uv run python -m qwengameboy.mergedproof \
  --language checkpoints/qwen3.5-0.8b-player \
  --cpu checkpoints/dmg-cpu.safetensors --work "$PRIVATE/merged-proof"
```

The CPU checkpoint needs full DMG memory, a 1 MiB ROM and phased DMG I/O.
`--threads N` sets the Torch thread count. Qwen makes two guided RIGHT/1
decisions, the CPU completes two frames and the first frame's observation returns
to the language context. The command then checks that:

- Every retired instruction and bus phase replays against the scalar reference.
- All 23,040 pixels match the pinned C renderer and the formula.
- All captured language logits are bit-identical to unmodified stock Qwen (bf16).
- A disk rewind and a fresh bundle load continue both banks and the host exactly.

The report hashes the CPU file, sources, token traces, pixels and bundle, and
times setup, prefill, decode, the bridge and each frame separately.

CPU protocol options keep results exact: [vector feedback and phase
packets](PERFORMANCE.md#vector-feedback), [one-tap
convolution](PERFORMANCE.md#one-tap-weights) and `--closed-loop --numeric-replay`.
The last turns the homebrew's final recursive CALL into an idle NOP/JR loop so
literal replay can qualify, and every logical CPU call still enters the owning
model. Those reports use protocol `qwengameboy.merged-proof.v3` and do not match
the recursive-CALL workload.

### Continue a cartridge state

`merged_cartridgeproof` resumes an already validated compiled cartridge state
inside the combined model. Run `--help` for all arguments.

```sh
uv run python -m qwengameboy.merged_cartridgeproof --bundle BUNDLE \
  --language checkpoints/qwen3.5-0.8b-player \
  --manifest "$PRIVATE/manifest.json" --name pokered.gbc \
  --source "$PRIVATE/checked.safetensors" \
  --source-preparation PREPARATION_JSON --work "$PRIVATE/empty-dir" \
  [--turns 2] [--sameboy-sources SAMEBOY_DIR] [--language-int8]
```

The CPU coefficient hash must match the checked source. The runtime never
translates state into a different circuit or substitutes reference results. Up to
two guided RIGHT/1 actions run physically, all new retirements replay
independently, language logits are compared with stock Qwen and fresh-load
continuation is checked. With `--sameboy-sources`, final pixels are compared with a
CPU-disabled SameBoy replay. `merged_ppu_check` re-verifies a saved continuation's
frames from its generated writes alone.

The project ran this on the Pokémon Red opening animation and on a post-evolution
overworld state. Both matched every **final** pixel independently. They are guided
two-action continuations, not autonomous play.

`merged_compare` and `phase_compare` compare existing reports without running
inference. They require matching sources, tokens, actions, CPU traces,
observations and images, and keep setup, decision and frame costs separate. One
sequential pair says nothing about variance, so disclose host contention.

## Optional learned int8

`--language-int8` converts learned projections to symmetric per-row int8 weights
with per-token int8 activations (Torch `_int_mm`). Embeddings, the tied output
head, norms, recurrent state and the CPU bank are unchanged. It is **lossy**
language inference.

- `--language-int8-scope all` is **not qualified**. On the real prompt it dropped
  the required `frames` field, and the strict bridge rejected the action.
- `--language-int8-scope mlp` (72 feed-forward projections) is qualified for the
  homebrew workload only: identical actions and token prefixes, all 28 greedy
  choices agreeing with stock Qwen, maximum logit error about 1.77 and a bundle
  about 13.5% smaller. This is not general evidence of action quality.

```sh
uv run python -m qwengameboy.mergedproof --language checkpoints/qwen3.5-0.8b-player \
  --cpu FULL_MEMORY_PHASE_PACKET_WEIGHTS --work "$PRIVATE/int8-proof" \
  --closed-loop --numeric-replay --language-int8 --language-int8-scope mlp
```

bf16 stays the default. See [Performance](PERFORMANCE.md#learned-int8-products).

## Offline HTML replay

`merged_demo` exports a passing combined-model report into one offline HTML file
outside the repository.

```sh
uv run python -m qwengameboy.merged_demo --report "$PRIVATE/merged-proof/proof.json" \
  --image "$PRIVATE/merged-proof/compiled-homebrew.png" \
  --source-commit FULL_PROOF_SOURCE_COMMIT --output "$PRIVATE/demo.html"
```

The exporter admits only passing reports whose source commit matches every
recorded implementation hash. It decodes the PNG, checks it against the homebrew
formula and checks the report's assertions. An int8 report needs its own manifest
and carries a lossy label. The report is evidence, not a signed attestation, and
export reruns no inference.

The page embeds selected evidence and the original homebrew PNG only: no raw
observations, local paths, network resources or commercial assets. You step
through two recorded decisions and frames. It is a replay, not inference or
real-time play. Before you redistribute a bundle, read
[Distributing a Qwen bundle](RIGHTS.md#distributing-a-qwen-bundle). Exported pages
cite `docs/MERGED_MODEL.md`, which remains as a short pointer to this guide.

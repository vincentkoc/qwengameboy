# Combined Qwen + SM83 model

`merged.py` builds **one loadable bundle** containing frozen pretrained Qwen
text layers and the exact emitted SM83 coefficients, with a single `forward`
entry and two explicitly gated state banks. It is a custom routed runtime: it
does not call `LocalQwenPlayer`, and it is **not a stock-HF merged dense
checkpoint**. Stock HF cannot load the bundle or run its stream gate.

## How routing works

- Language token IDs occupy Qwen's vocabulary. CPU token IDs occupy a disjoint
  range starting at that vocabulary's size.
- The CPU host port enters the same model's `forward` with its reserved IDs; the
  output goes through the normal deterministic peripheral ABI.
- A parsed learned action sets buttons and a frame deadline. Completed host
  pixels become the next text observation. Raw CPU tokens never enter language
  attention or chat history.
- Language layers run under stock HF inference and keep their KV, DeltaNet and
  convolution state across CPU phases. CPU coefficients are registered numeric
  buffers executed by the exact native sparse kernel; their state is untouched
  during language phases.
- The banks have different widths (Qwen 1,024; CPU 7,168). The inactive bank is
  skipped exactly rather than padded, which would not preserve bf16 arithmetic.
- The host still supplies PPU, timer, DMA, joypad and other peripherals.

Qwen3.5-0.8B's text configuration has 24 layers, vocabulary 248,320 and bf16
weights. The full-memory phased SM83 has 176 emitted layers and a 12,288-token
vocabulary. The routed model keeps both configurations and every CPU coefficient
unchanged. Qwenputer's `merge.py`, which widens Qwen instead, was inspected but
not copied ([PROVENANCE.md](../PROVENANCE.md)).

The bundle keeps the official text modules and their nonpersistent rotary
buffers (reconstructing them changed cached bf16 output). Chat continuation
appends new turns rather than re-rendering history. Whole-model dtype/device
conversion is rejected; only the language bank may move or be quantized. The
tokenizer is the unchanged upstream tokenizer, supplied separately.

## Snapshots

A safe numeric runtime snapshot binds to the bundle's SHA-256 and holds the
language cache bits, token position, CPU numeric state, peripherals and any
pending action deadline. Resuming from disk, including from a fresh bundle load,
continues both banks exactly without repeating a button press. Cross-vocabulary
inputs, snapshots from a different bundle and incompatible cache API versions
are rejected. Saved containers have sorted, padded headers so identical inputs
produce byte-identical files.

## Running the proof

```sh
python -m qwengameboy compile --output CPU_WEIGHTS \
  --rom-size 0x100000 --mapper mbc3 --timed-writes --dmg-io
python -m qwengameboy.mergedproof --language LANGUAGE_DIR \
  --cpu CPU_WEIGHTS --work PRIVATE_PROOF_DIR
```

The CPU checkpoint must have full DMG memory, 1 MiB ROM and phased DMG I/O. The
language weights are verified against the pinned SHA-256 before loading. The run
writes a combined bundle, a continuation snapshot, a checked PNG and a report.

On original homebrew, Qwen makes two guided RIGHT/1 decisions; the compiled CPU
completes two frames and the first frame's observation returns to the
preserved language context. Checks, all after timing:

- every retired instruction and bus phase replays against the scalar reference;
- all 23,040 pixels match the pinned C renderer and coordinate formula;
- all captured language logits are bit-identical to unmodified stock Qwen (bf16);
- disk rewind and a fresh bundle load continue both banks and host state exactly.

The report hashes the CPU file, sources, token traces, pixels and bundle, and
times setup, prefill, decode, bridge and each frame separately.

### Representative timing

One run on an 8-vCPU x86-64 cloud VM (CPU only, four Torch threads, serialized
token protocol, no numeric replay):

| | Per decision/frame |
|---|---:|
| Qwen decision (582-token prompt, 13 generated tokens) | ~2 s |
| One completed homebrew frame (~2,950 instructions) | ~147 s |
| Throughput | ~20 instructions/s, ~1,000 CPU forwards/s |

The combined bf16 bundle is about 1.95 GB. Later CPU protocols cut the forward
count substantially; see [PERFORMANCE.md](PERFORMANCE.md#representative-results).

## CPU protocol options

All options keep CPU results exact and are selected by the CPU checkpoint or
explicit flags:

- **Vector feedback** (`feedback=True`) and **phase packets**
  (`phase_feedback=True`): generated embeddings replace serialized field
  forwards. See [VECTOR_FEEDBACK.md](VECTOR_FEEDBACK.md).
- **One-tap convolution**: a verified coefficient transform from width 4 to 1.
  See [CURRENT_SAMPLE.md](CURRENT_SAMPLE.md).
- **Closed-loop numeric replay** (`--closed-loop --numeric-replay`): replaces the
  homebrew's final recursive CALL with an idle NOP/JR loop so literal numeric
  replay can qualify. Every logical CPU call still enters the owning model. These
  reports use protocol `qwengameboy.merged-proof.v3` and are not workload-matched
  with the recursive-CALL proof.

## Optional learned int8

`--language-int8` converts learned projections to symmetric per-row int8
weights and per-token int8 activations, multiplied with Torch `_int_mm`.
Embeddings, the tied output head, norms and recurrent state keep their original
representation, and the CPU bank is never touched. This is **lossy** language
inference.

- `--language-int8-scope all` (all projections) is **not qualified**: on the
  real prompt it dropped the required `frames` field, so the strict bridge
  rejected the action.
- `--language-int8-scope mlp` (72 feed-forward projections) is qualified for
  the homebrew workload: identical actions and token prefixes, all 28 greedy
  choices agree with stock Qwen, maximum logit error about 1.77, and a bundle
  about 13.5% smaller. It is not general action-quality evidence.

On macOS arm64, large learned int8 projections default to an exact bounded-FP32
product path ([PERFORMANCE.md](PERFORMANCE.md#learned-int8-products)); set
`Int8Linear.use_bounded_fp32 = False` to opt out. bf16 remains the default.

```sh
python -m qwengameboy.mergedproof --language PINNED_QWEN_DIR \
  --cpu FULL_MEMORY_PHASE_PACKET_WEIGHTS --work PRIVATE_INT8_DIR \
  --closed-loop --numeric-replay --language-int8 --language-int8-scope mlp
```

## Cartridge continuation

`python -m qwengameboy.merged_cartridgeproof` resumes an already validated
compiled cartridge state inside the combined model:

```sh
python -m qwengameboy.merged_cartridgeproof --bundle BUNDLE \
  --language PINNED_QWEN_DIR --manifest /private/path/provenance.json \
  --name pokered.gbc --source /private/path/checked.safetensors \
  --source-preparation PREPARATION_JSON --work /private/path/empty-dir \
  [--turns 2] [--sameboy-sources SAMEBOY_DIR] [--language-int8]
```

The CPU coefficient hash must match the checked source; architectural state is
never translated into a different circuit or replaced with reference results.
Up to two guided RIGHT/1 actions run physically. All new retirements replay
independently, language logits are compared with stock Qwen, and fresh-load
continuation is checked. With `--sameboy-sources`, final pixels are compared
against CPU-disabled SameBoy replay of the generated bus writes; with
`--language-int8`, only the complete MLP manifest is admitted and logits are
reported as lossy. Inherited preparation and coefficient lineage stay recorded in
the report. `merged_ppu_check` re-verifies a saved continuation's frames from
its generated writes alone.

This has been run on the Pokémon Red opening animation (continuing the
uninterrupted cartridge entry) and on a post-evolution overworld state; both
matched every final pixel independently. They are guided two-action
continuations, not autonomous play.

## Comparing runs

```sh
python -m qwengameboy.merged_compare --token TOKEN/proof.json \
  --vector VECTOR/proof.json --contention 'describe observed workloads' \
  --report PRIVATE/comparison.json
python -m qwengameboy.phase_compare --field FIELD/proof.json \
  --field-image FIELD/compiled-homebrew.png --packet PACKET/proof.json \
  --packet-image PACKET/compiled-homebrew.png \
  --contention 'describe observed workloads' --report PRIVATE/comparison.json
```

These compare existing reports only; they run no inference. They require
matching sources, environment, token prefixes, actions, CPU traces,
observations and images, and keep setup, decisions and frame costs separate.
The operator must disclose contention; one sequential pair says nothing about
variance.

## Scope

Text observations, guided tasks, a host PPU and a custom runtime. No vision,
autonomous strategy, real-time play or general hardware fidelity is claimed.

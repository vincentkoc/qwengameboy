# Routed pretrained Qwen and exact SM83 model

The integration target is one loadable model containing frozen pretrained Qwen
text layers and exact emitted SM83 coefficients. `merged.py` implements a custom
heterogeneous runtime with one numeric safetensors bundle, one `forward` entry,
and two explicitly gated state banks. It does not call `LocalQwenPlayer`.

Language IDs occupy the pretrained vocabulary. CPU IDs occupy a disjoint range
starting at that vocabulary's size. The CPU host port enters the same model's
`forward` with reserved IDs. Its output goes through the existing deterministic
peripheral ABI. An internally parsed learned action sets buttons and a frame
deadline. Completed host-rendered pixels become the next text observation.
Raw CPU tokens never enter language attention or conversation history.

The frozen language layers use stock HF inference and retain their KV, DeltaNet
and convolution state during CPU phases. CPU coefficients are registered numeric
buffers in the combined model; the exact native sparse tensor kernel executes
them. Its recurrent memory, convolution state and next token remain unchanged
during language phases. CPU semantics are never evaluated by a host interpreter.
The host still supplies PPU, timer, DMA, joypad and other disclosed peripherals.

One combined weight file contains both banks. A separate safe numeric runtime
snapshot binds to its SHA-256 and contains language cache bits, token position,
machine numeric state, peripherals and pending action deadline. The tokenizer is
the unchanged upstream tokenizer supplied separately. The official source loader
briefly loads the original checkpoint; only text modules are retained and used.

This is **not a stock-HF merged dense checkpoint**. Stock HF cannot load this
custom bundle or run its stream gate. Native tensor execution and the host ABI
remain explicit runtime dependencies. The banks have different residual widths;
the inactive bank is skipped exactly instead of densely padded and normalized.
This avoids claiming that dimension padding preserves bf16 arithmetic exactly.

## Inspected upstream and dimensions

The inspected primary source is Qwenputer's
[`chipformer/q35/merge.py`](https://github.com/divagr18/qwenputer/blob/f07a0b2e38271454c4d455dc2b9bf78d3d399170/chipformer/q35/merge.py),
at the existing pinned MIT revision. It widens Qwen, scales RMS gains, extends
the tokenizer, emits circuit layers and optionally mutes language layers on
circuit positions. That implementation is not copied into this integration.
The existing copied generic emitter's complete MIT notice remains in the vendor
directory.

The pinned Apache-2.0 Qwen3.5-0.8B text configuration has 24 layers, residual width
1,024, vocabulary 248,320, 16 key/value DeltaNet heads and bf16 learned weights.
The existing full-memory phased SM83 checkpoint has 176 active emitted layers,
residual width 7,168, vocabulary 12,288, 16 key heads and 32 value heads. Blindly
substituting these configurations would change the circuit. The routed model
retains each configuration and each exact CPU coefficient.

## Current proof

Three routing tests load a combined file and compare the language bank's
prefill and cached continuation logits bit for bit with matched stock HF calls
on an untrained tiny bf16 Qwen fixture. They pass on both Darwin arm64 and the
task-owned Linux x86-64 lease. Actual emitted CPU instructions match the
independent scalar reference. CPU phases preserve language cache tensors;
language phases preserve every CPU numeric bit. A safe on-disk snapshot resumes
both banks exactly, including after a fresh combined-model load. Cross-vocabulary
inputs, a checkpoint from a different combined file, and incompatible cache API
versions are rejected. Pending frame deadlines resume without repeating buttons.

The bundle preserves nonpersistent rotary buffers as well as parameter tensors.
Reconstructing these buffers changed cached bf16 continuation; that candidate was
rejected. The production source adapter retains the official HF text modules and
their exact buffers. Chat continuation appends the new user turn; rendering the
whole conversation again would remove earlier empty thinking markers and rewrite
the preserved prefix. Whole-model dtype/device conversions are rejected: only
the language bank may move or quantize.

Two further tests qualify the offline proof checker. It independently replays
generated retirements and read/write phases, handles an explicit button edge,
rejects a corrupted CPU result, and compares the original homebrew's full frame
to the pinned C renderer. Oracle execution is outside benchmark timing.

```sh
python -m qwengameboy compile --output CPU_WEIGHTS \
  --rom-size 0x100000 --mapper mbc3 --timed-writes --dmg-io
python -m qwengameboy.mergedproof --language LANGUAGE_DIR \
  --cpu CPU_WEIGHTS --work PRIVATE_PROOF_DIR
```

This command runs the real pretrained acceptance on original
homebrew, producing one combined weight file, safe continuation snapshot,
checked PNG and report. The supplied CPU checkpoint must contain full DMG
memory, 1 MiB ROM and phased DMG I/O. Public language weights are verified against
the existing pinned official SHA-256 before loading. The report binds the CPU
file, source files, token traces, pixels and combined bundle by hashes. It
separates source/bundle loading, prefill, first token, decode, bridge, initial
frame and following frame execution. Independent CPU, C pixel and stock
pretrained-logit checking follows the timed path.

The completed tests establish routing, persistence and checker admission. They do not yet establish the pretrained
action/frame/observation acceptance. That proof and its isolated latency
measurement are the immediate next gate. Quantizing learned weights is allowed;
no quantized-language equivalence or performance result is claimed yet.

## Optional CPU int8 learned projections

`--language-int8` converts learned layer projections to symmetric per-output-row
int8 weights and per-token int8 activations. Torch `_int_mm` performs actual
integer matrix products with int32 accumulation. Scales return results to the
original activation dtype. Embeddings, tied language output head, norms,
attention and recurrent state retain their original representation. The emitted
CPU bank is outside this conversion. This is lossy learned inference; it cannot
promise identical language logits or accelerate the CPU's instruction circuit.

The safe combined bundle records projection names, int8 tensors and scales.
Its loader constructs only those declared projection shapes. No packed Python
objects, pickle, third-party quantized checkpoints or retraining are involved.
The runtime requires a Torch build supporting CPU `_int_mm`; the current Mac
and task-owned Linux host pass that operation's independent integer checks.

Six tests compare products against independent int64 sums, including one-channel
projections, bias and zero inputs. Combined-model tests preserve all CPU
coefficient/state bits through language conversion and prove exact quantized
language and CPU continuation after a new safe bundle load. On the seeded tiny
untrained bf16 baseline, the observed prefill maximum logit error is 0.009765625,
cosine similarity is 0.9998912215 and the greedy token agrees. This qualifies
mechanics on that fixture, not general language quality or pretrained gameplay.
The proof runner compares actual int8 decisions against the pinned unquantized
official pretrained model on the same token prefixes and records disagreement.

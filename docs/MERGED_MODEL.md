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

The actual pretrained bf16 acceptance passes at source checkpoint `bc3a2ee`.
A fresh combined-file load generates two guided `RIGHT` decisions, consumes them
internally, completes two original homebrew frames and returns the first frame's
text observation to the preserved language context. Every one of 5,928 retired
instructions (including preparation and continuation) and its bus phases matches
independent replay. All 23,040 pixels match the pinned C renderer and coordinate
formula. All logits in 28 captured language calls are bit-identical to the pinned
official stock model. Safe disk rewind and a fresh combined loader continue
language logits, CPU numeric state and host state exactly.

The isolated CPU-only AWS c7a.2xlarge has eight logical CPUs, AVX512, four Torch
threads, Torch 2.14.1+cpu and Transformers 5.22.1. Language uses bf16 and HF's
fallback PyTorch recurrence kernels. CPU coefficients and fp32 recurrent state
remain exact. No competing benchmark job ran; initial load averages were
0.288 / 0.068 / 0.021. Setup through the prepared input boundary takes 18.137 s
wall / 17.328 s process CPU, excluding Python imports and transport. This includes
0.898 s native library setup, 1.656 s circuit loading, 3.471 s source-model
assembly, 2.224 s bundle writing/hashing, 6.062 s fresh bundle loading/hashing,
0.408 s tokenizer loading and 1.690 s machine initialization. The emitted CPU
checkpoint is precompiled; its compilation is outside this workload.

| Measurement | First decision/frame | Following decision/frame |
| --- | ---: | ---: |
| Decision wall / process CPU (s) | 2.352 / 9.339 | 2.071 / 8.283 |
| Input / generated language tokens | 582 / 13 | 485 / 13 |
| Prefill wall / process CPU (s) | 1.399 / 5.594 | 1.103 / 4.412 |
| First token wall (s) | 1.400 | 1.104 |
| Decode wall / process CPU (s) | 0.925 / 3.700 | 0.967 / 3.868 |
| Action bridge wall (s) | 0.007808 | 0.000091 |
| Completed frame wall / process CPU (s) | 148.891 / 148.895 | 146.248 / 146.254 |
| Actual instructions / CPU forwards | 2,991 / 149,074 | 2,926 / 146,392 |
| Instructions / CPU forwards per wall second | 20.088 / 1,001.227 | 20.007 / 1,000.981 |

Decode includes a forward caching the terminal token. The process high-water RSS
after timed frames is 5,448,560,640 bytes; the final 9,175,281,664-byte high-water
also includes fresh-loader and independent-model checks. These are not isolated
steady-resident memory measurements. Independent CPU replay takes 0.101 s after
timing. The 1,951,565,892-byte combined bundle has SHA-256
`53724db373232fa278bbd105f4df15d878cb840ce7ac91f7d449bb0132e6acc1`;
the checked retirement trace is
`a434b45fd8d68c0802727a656313c16108e00ace32a3a35dd7eb866b7c55ec47`.
The checked frame's raw shade hash is
`ac6074d11ff11b47f8e6692f6a4fea483dc20d099ed979e5dc65eb29567127c9`.
Machine-local reports/images stay outside Git.

This fixture uses the cached end-of-M coupled bus and legacy host LCD/DMA/STAT
profiles, not the later per-T DMA profile. Its second action advances the live
machine; the original guest does not repoll direction after its initial sprite
setup. This proves guided action/frame/observation continuation, not autonomous
strategy, vision, commercial boot, trading or general hardware fidelity. The
matched int8 candidate is rejected as described below. No int8 frame or speed
claim is made.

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

The actual all-projection W8A8 candidate is **not qualified for action control**.
Its fresh 1,455,579,716-byte combined file loads, but the identical first 582-token
prompt produces `{"buttons": ["RIGHT"]}`: the required `frames` field is missing.
The strict bridge rejects it, injects no action and preserves the full CPU state.
All 5,285 CPU coefficient buffers match the bf16 bundle bit for bit. The candidate
quantizes 186 learned projections; its file SHA-256 is
`b01766c4ff3d9cb22c49bdb7dba3f26f5f487b55b057eefba0ffd95f9c0f68c7`.

On those actual int8 token prefixes, unchanged stock Qwen agrees with seven of
eight greedy choices; maximum absolute logit error is 2.671875. The rejected
decision takes 1.799 s wall / 7.123 s process CPU, with 1.300 s prefill and 0.479 s
decode. It generates seven tokens instead of bf16's valid thirteen, so this is
not an equivalent-action speedup. There is no completed int8 frame or int8
gameplay throughput result. Bf16 remains the default and the passing acceptance.
Tiny-fixture quantization mechanics do not establish pretrained task quality.

The first int8 attempt failed before execution when writing to quota-limited
RAM-backed `/tmp`. The retry uses the existing lease's persistent volume; no
capacity or account-policy change was required. Its storage timings are not a
matched comparison with the bf16 RAM-backed setup. Both source checkpoints and
the checked bf16 evidence were preserved.

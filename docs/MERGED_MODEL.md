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
the unchanged upstream tokenizer supplied separately. No vision tower is loaded.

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

The initial two local tests load a combined file and compare the language bank's
prefill and cached continuation logits bit for bit with matched stock HF calls
on an untrained tiny Qwen fixture. Actual emitted CPU instructions match the
independent scalar reference. CPU phases preserve language cache tensors;
language phases preserve every CPU numeric bit. A safe on-disk snapshot resumes
both banks exactly, including after a fresh combined-model load. Cross-vocabulary
inputs and a checkpoint from a different combined file are rejected.

This tests routing and persistence. It does not yet establish the pretrained
action/frame/observation acceptance. That proof and its isolated latency
measurement are the immediate next gate. Quantizing learned weights is allowed;
no quantized-language equivalence or performance result is claimed yet.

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

## Pretrained acceptance with emitted vector feedback

Source `ecb0f1e` passes the same guided two-turn homebrew using the opt-in
[generated-embedding CPU protocol](VECTOR_FEEDBACK.md). A fresh combined safe
file generates both RIGHT/1 actions and completed frames. All 5,928 retirements
and accesses replay independently after timing; all 23,040 pixels match pinned
C and the coordinate formula. All 28 retained stock pretrained logit vectors
match byte for byte, including after language/CPU interleaving. Disk rewind and
a fresh combined loader preserve language logits, CPU numeric bits and host
state. The trace and raw pixel hashes equal the token acceptance above.

This local CPU-only Darwin arm64 run observes 18 logical CPUs, four Torch threads
and CPU capability DEFAULT. Three existing commercial proof jobs stay active
throughout. It is functional and latency evidence under contention, not an
isolated benchmark or a wall-time comparison with the earlier AWS machine.

| Measurement | First decision/frame | Following decision/frame |
| --- | ---: | ---: |
| Decision wall / process CPU (s) | 31.420444 / 52.507946 | 36.013461 / 53.954470 |
| Input / generated language tokens | 582 / 13 | 485 / 13 |
| Prefill wall / process CPU (s) | 7.730730 / 24.547028 | 7.582707 / 23.934535 |
| First token wall (s) | 7.730973 | 7.582962 |
| Decode wall / process CPU (s) | 23.668603 / 27.941031 | 28.430016 / 30.019270 |
| Action bridge wall / process CPU (s) | 0.004025 / 0.004027 | 0.000078 / 0.000078 |
| Completed frame wall / process CPU (s) | 44.495536 / 44.305238 | 41.398649 / 41.169329 |
| Actual instructions / physical CPU forwards | 2,991 / 68,317 | 2,926 / 67,390 |
| Instructions / forwards per wall second | 67.220 / 1,535.368 | 70.679 / 1,627.831 |

Setup through the three-instruction input boundary is 11.534573 s wall /
10.283000 s process CPU, excluding imports and prior CPU compilation/emission.
Compilation takes 5.969585 s and emission 16.277557 s wall. Setup components are:

| Component | Wall / process CPU s |
| --- | ---: |
| CPU coefficient load | 0.765079 / 0.759352 |
| Native compile/load | 1.021440 / 0.010287 |
| Pinned learned file verification | 0.758180 / 0.740556 |
| Source language assembly | 2.350728 / 2.331614 |
| Combined save/hash | 1.248632 / 1.131866 |
| Fresh combined load/hash | 3.849136 / 3.788038 |
| Machine initialization | 0.966162 / 0.958111 |
| Tokenizer | 0.234478 / 0.224282 |
| Guest preparation | 0.032534 / 0.032357 |

The native compiler's child CPU is excluded from parent process CPU. Subsequent
snapshot save takes 0.215328 / 0.214473 s and the continuation fresh load
3.312601 / 3.305123 s. Independent CPU/access replay takes 0.055942 / 0.055894 s
after timing. RSS high-water after frames is 5,740,609,536 bytes; final
9,452,371,968 bytes includes independent models and fresh-loader checks.
Neither is an isolated steady-resident measurement.

The combined file is 1,951,580,772 bytes, SHA-256
`d83d7d7f0b45242b13dd9c6bbeaa83193dbd05e739d336c501d0b6df3a9b1ca1`.
Its registered exact CPU payload is 446,007,540 bytes and learned parameters
1,504,786,048 bytes, with 256 learned buffer bytes. The sparse CPU source file
is 446,778,068 bytes, SHA-256
`bb6d7566b9070132c8fc017cbb29e46a28a1f1e9220522c7323e10d6e75a608b`.
The retained private report binds all ten runtime sources. No model files or
machine-local proof receipts enter Git.

Physical CPU forwards fall from 149,074 to 68,317 and 146,392 to 67,390 for the
same canonical guest workload: exactly 27 fewer per retirement. The matched
same-host short-program comparison is in [PERFORMANCE.md](PERFORMANCE.md).
This full-frame run does not supply a matched same-host wall-time baseline.
The legacy host profiles, initial-only guest direction poll and guided task
limitations above remain. This establishes no commercial boot or trade claim.

## Optional CPU int8 learned projections

`--language-int8` converts learned layer projections to symmetric per-output-row
int8 weights and per-token int8 activations. Torch `_int_mm` performs actual
integer matrix products with int32 accumulation. Scales return results to the
original activation dtype. Embeddings, tied language output head, norms,
attention and recurrent state retain their original representation. The emitted
CPU bank is outside this conversion. This is lossy learned inference; it cannot
promise identical language logits or accelerate the CPU's instruction circuit.

The optional `--language-int8-scope mlp` narrows conversion to the feed-forward
gate/up/down projections. Attention and recurrent learned projections retain
bf16. The default `all` scope preserves the earlier all-projection candidate.
Both scopes leave exact emitted CPU blocks untouched; neither promises identical
language logits. Selecting a scope without `--language-int8` rejects before I/O.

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

## Private cartridge continuation runner

`python -m qwengameboy.merged_cartridgeproof` accepts the existing combined
`--bundle`, pinned official `--language` directory, verified private `--manifest`
and cartridge `--name`, frozen validated `--source`, empty private `--work`
directory and explicit `--source-preparation`. Inputs and outputs remain outside
Git. The CPU coefficient hash must match the checked source; the runner does not
translate architectural state into a different circuit or replace it with a
reference result. The learned bank must be the qualified pinned CPU bf16 bank.

At most two guided RIGHT/1 actions execute physical emitted CPU forwards to
completed frames. The runner preserves inherited HALT-I/O delivery but enables
no numeric/token reuse. All new retirements and accesses replay independently
after timing, all retained learned logits must match stock pretrained bytes,
and packed language cache bits must survive CPU phases. Safe disk rewind and a
fresh combined loader check both state banks and host continuation. The report
binds source, runtime, cartridge and combined-file hashes and separates setup,
generation/bridge, CPU execution, snapshot and independent replay costs.

This extends integration checking to an already validated compiled commercial
boundary. Inherited reference preparation must stay visible. The actual
commercial continuation acceptance passes at source `3c349e4`; STATUS.md records
the 32,355 checked retirements, 28 exact stock vectors and measured costs. It adds
no independent commercial PPU pixel qualification, cold boot, autonomous play,
completed battle or trade claim. Active commercial jobs make its local timings
contended functional measurements. Existing homebrew and commercial exports
remain unchanged.

## Matched report comparison

Run the original homebrew proof separately with each pinned full-memory CPU file
on the same otherwise idle machine, using the same learned checkpoint and thread
count. Keep source compilation/emission outside those frame intervals:

```sh
QGB_PRIVATE=/path/to/private/output
python -m qwengameboy.mergedproof --language checkpoints/language \
  --cpu checkpoints/token.safetensors --work "$QGB_PRIVATE/token" --threads 4
python -m qwengameboy.mergedproof --language checkpoints/language \
  --cpu checkpoints/vector.safetensors --work "$QGB_PRIVATE/vector" --threads 4
python -m qwengameboy.merged_compare --token "$QGB_PRIVATE/token/proof.json" \
  --vector "$QGB_PRIVATE/vector/proof.json" --contention 'describe observed workloads' \
  --report "$QGB_PRIVATE/comparison.json"
```

Set `QGB_PRIVATE` to existing private storage outside the checkout. Report
inputs and comparison output must stay there. The comparison runs no inference.
It requires matching runtime/source/environment fields, learned token prefixes,
actions, canonical CPU traces, observations and image hashes. Both proofs must
retain all 5,928 independent instruction/access checks and 28 exact stock-language
vectors. Each frame must save exactly 27 physical forwards per retirement.
Setup, decisions, frame wall/CPU costs and peak process RSS stay separate.
Eleven focused comparison tests pass in 2.79 s. The tool does not infer isolation
from matching environment fields or turn short homebrew measurements into game
FPS. The operator must disclose contention, and a sequential pair does not
establish run-to-run variance.


## Commercial continuation evidence boundary

The frozen compiled source contains 570,088 independently checked retirements
at T=2,728,476 and frame 32. Its SHA-256 is
`00910539b3d724aeb68077bb94ff9573af58502a8db7c51da7cc17d336b56f23`.
It already inherits reference preparation for a normal evolution. Restoring its
numeric CPU state does not pass the separately saved scalar checker state into
the model. The retained combined bf16 file is the existing qualified bundle,
SHA-256 `53724db373232fa278bbd105f4df15d878cb840ce7ac91f7d449bb0132e6acc1`.
No commercial input was sent to the remote benchmark lease.

The two guided actions complete frames 33/34 with exact CPU/access replay and
stock learned logits, preserving both state banks and disk continuation. The
new saved combined runtime has 602,435 records at T=2,868,924; eight further
records qualify rewind/fresh-loader continuation. Its SHA-256 is
`b7ec21f54be6a0caccdf9ed37282205237f24dbe0bf7bd467fd65e6b9a16b84b`.
The actual private compiled PNG is visibly an overworld frame, SHA-256
`fcbab1c932d6e25d39574299fca930dc7ad96a074609f309fcbd1ab0aaa3a650`.
The host PPU is disclosed; these integration checks add no independent commercial
pixel-fidelity qualification or new boot, strategy, completed battle/trade result.

The initial report's cycle-interval field shadows the start clock. Keep that raw
report (SHA-256 `1b8ffc7384fedfad560689dd65e50479c932347ac913c6eabf3d0cac67f81ba5`)
and its explicit clock-corrected derivative. Summed saved retirement clocks give
70,224 T for each frame and exactly reach the saved host clock. The source fix
adds an independent retirement-clock audit outside the timed path; no measured
inference cost or executed CPU record is replaced by a reference result.


## Isolated matched merged frame benchmark

Published source `3c349e4` runs sequential token/vector proofs on one dedicated
AWS c7a.2xlarge: eight logical/affinity CPUs, 16 GiB class, AVX512, no observed
GPU, Linux x86-64, Python 3.13.15, Torch 2.15.0+cpu, Transformers 5.22.1 and
NumPy 2.5.4. Both learned banks are the pinned Qwen3.5-0.8B CPU bf16 source,
using four Torch threads (observed RAM 16,371,777,536 bytes). No other model,
copy or compile job overlaps the
measured frames; ordinary system daemons remain. Setup, independent replay,
stock-logit checking and snapshot work are outside these execution intervals.

| Frame | Retirements | Physical forwards token / vector | Wall seconds token / vector | Process CPU seconds token / vector | Wall ratio token/vector |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 2,991 | 149,074 / 68,317 | 137.934826 / 67.796443 | 137.941032 / 67.806840 | 2.034544 |
| 2 | 2,926 | 146,392 / 67,390 | 135.657480 / 66.546417 | 135.667538 / 66.559417 | 2.038539 |

Both runs retain all 5,928 independent retirement/access checks, 28 byte-exact
stock logit vectors, exact cache/disk/fresh-loader continuation and matching
final 23,040-pixel images against pinned C plus the coordinate formula. The
canonical trace and raw frame hashes equal the earlier accepted homebrew proof.
Token instruction throughput is 21.684154 / 21.569028 per second versus vector
44.117359 / 43.969309. Physical-forward throughput is 1,080.756790 /
1,079.129585 per second versus 1,007.678230 / 1,012.676610; each vector forward
does additional projection work, so the lower forward count supplies the gain.
The comparator also matches full learned token prefixes, observations, actions,
source hashes and runtime fields. This removes 80,757 / 79,002 physical forwards,
exactly 27 per retirement. It is one sequential pair with two original homebrew
frames per variant, not a variance study or commercial-game FPS result.

Initial setup takes 17.411379 / 17.252935 s wall and 16.549897 / 16.078296 s
process CPU for token/vector. It includes cached CPU loading, learned source
loading, combined-file save/load, host initialization, tokenizer and guest
preinput, but excludes imports and prior CPU compilation/emission. Prior file
preparation measures token compile 10.600154 s, emit 30.390749 s and save
1.021233 s; vector compile 10.493549 s, emit 31.039459 s and save 1.009352 s.
That preparation overlaps the subsequently cancelled public-model upload;
it is separate from the clean frame intervals. Direct official pinned model
download plus hash verification takes 15.771269 s.

Token decisions take 2.195386 / 1.909302 s wall; vector decisions take
2.005951 / 1.848286 s. Their prompt lengths are 582 / 485 and generated lengths
13 / 13, with identical valid JSON. Token prefill/first-token latencies are
1.378700/1.379691 and 1.088015/1.088980 s; vector values are
1.212886/1.213848 and 1.021687/1.022642 s. Decode costs are
0.783731 / 0.820270 s versus 0.783464 / 0.825606 s; bridge costs are
0.007743 / 0.000088 s versus 0.008348 / 0.000084 s. Learned inference is unchanged;
small decision-time differences are not attributed to the CPU feedback protocol.
Decision process CPU totals are 8.696915 / 7.639068 s for token and
8.008729 / 7.392019 s for vector.

Both proofs run in the same Python process, with garbage collection between
variants. Peak RSS is a cumulative process high-water mark: 5,407,965,184 bytes
after token frames, 9,172,779,008 after token checks and therefore also after
vector frames, then 9,240,731,648 after vector checks. These values include fresh
loaders and independent stock models and do not compare variant resident memory.

Four alternating repetitions of the same full-memory `boundary17` and `store5`
programs also pass, with independent replay outside timing and exact repeated
numeric states within each variant. Mean process CPU costs are
0.592496558 to 0.304539352 s (48.600655% lower), and 0.153559697 to
0.074480623 s (51.497284% lower). Physical forwards are 718 to 259 and 205 to
70. The benchmark's separate token compile/emission costs are
10.672811/30.339880 s wall; vector costs are 10.838801/30.622627 s. Microbench
and full-frame ratios are measured separately and must not be multiplied.

The token report SHA-256 is
`63503ecca04a4eb28492b96cf4a34cd2f4e9a99a18f94229fb571db7508822f1`;
vector report `da688e058a5a1922929c325b405d248b46eda9fe6596aeae546efdb8e54f6819`;
comparison `0b07be12c49dc1a99cda2a3a45440b991da806cea5d4b4f038b28b77fe6818e7`.
All eight collected artifacts match their SHA-256/size manifest and runtime
sources match `3c349e4`. The private transport archive is verified, extracted
and removed; runtime snapshots and images remain outside Git. The large
regenerated CPU/combined weight files were not copied back from this lease;
the retained runtime snapshots bind to their recorded original bundle hashes.
The earlier qualified local token/vector combined files are preserved, while
reproducing these new exact bundle bytes requires rebuilding the pinned inputs. The exact task-owned
lease is released. Broker type-row deltas report 1,305 s and USD1.09 estimated
and committed for this lease; this is not a provider invoice. Unrelated leases
and all local commercial jobs remain untouched.


## Reproducible container headers

`safetensors` 0.8.0 varies metadata-map serialization order: twelve saves of the
same synthetic tensors produce ten file hashes while payload bytes agree.
`safe_file.save_file` retains its tensor validation and storage layout, sorts
only the parsed JSON header, pads it to eight-byte alignment and copies the
payload in 1 MiB chunks. A same-filesystem atomic replacement publishes the
completed private file. This adds one streamed payload copy to save/setup work;
it changes no inference path or numeric representation. Failure leaves the
previous destination and removes task-created scratch. Existing files and
format tags remain unchanged, and no snapshot bundle-hash check is bypassed.

Repeated actual emitted CPU, runtime snapshot and tiny token/vector combined
saves agree byte for byte. Two separate reduced-memory CPU emission processes
with different Python hash seeds agree. Legacy snapshots and both combined
state-bank continuations pass. New reports include checkpoint/writer source
hashes; the exporter checks those when declared and preserves old proof support.
This qualifies the tested fixtures and stable containers for identical inputs;
it does not promise all compiler builds across toolchains are byte-identical.

The retained full bf16 source file, SHA-256
`53724db373232fa278bbd105f4df15d878cb840ce7ac91f7d449bb0132e6acc1`,
is also checked using a disposable copy. Both saves produce canonical SHA-256
`772adc50d5193bceb527359108e86cbe8520a8f4d7b328e8886494081e3b8318`.
Its complete numeric payload remains
`483fae4b336494ba750a8a887ddd35235794149c19ae9ae3b4d6188dc94b6dd0`;
all metadata and descriptors agree, and the fresh combined loader succeeds.
The 14.704659 s local correctness check includes rewrites, hash scans and loading.
The disposable file is removed. Earlier qualified files, reports and their
strict runtime snapshot bindings remain preserved; they are not silently
converted to a new container hash.
## Independent retained-cartridge PPU supplement

The later `merged_ppu_check` verifies the saved `3c349e4` commercial continuation
without running a CPU or pretrained model. Frozen raw/corrected report hashes,
the combined snapshot hash, original prepared memory and exact compiled-prefix
histories are required. The same pinned CPU-disabled SameBoy PPU consumes only
the saved generated bus writes. No C pixels supply the actual compiled image.

All 23 post-reset host frame hashes match independently rendered hashes: 21
inherited normal-evolution frames and the two new guided frames. Raw C callback
clocks equal logged host VBlank captures, at 2,794,135 and 2,864,359 T for the
new pair. No guessed shift or nearest-image selection is used. The host's later
LY=0 completion clocks retain their separate meaning. Both new frame hashes are
`068f2592cdcb2bb053550e8a003413469ee14e65dc551149272ca92a75d7d18a`,
and the final 23,040 bytes compare directly. Eighteen original-fixture tests
pass in 2.78 s; changed histories, file bindings, clocks and pixels reject.

The private PPU supplement preserves the earlier raw report and its disclosed
clock correction. It strengthens pixel evidence without changing execution or
benchmark measurements. Preparation still begins after 328,632 reference
frames. These are guided post-evolution overworld frames, not reset-to-title,
autonomous play, a completed battle turn or a trade. Commercial assets and the
checked image/provenance remain private.

New cartridge execution reports include `continuation_snapshot_sha256` directly.
For those reports the PPU checker omits `--original-report`; historical corrected
reports still require the original file and its unchanged hash chain. This is
a provenance-format extension, with no new model execution or timing result.

## Pretrained merged execution with literal vector replay

The explicit closed-loop homebrew proof at source `808e88f` passes with the same
pinned official bf16 Qwen3.5-0.8B source. Only the guest's final recursive CALL
changes to NOP/JR; the default proof retains its original guest. The loaded
combined model consumes two learned RIGHT/1 actions, completes both frames and
returns the first observation to its preserved language context. Replay occurs
inside the owned CPU port. Every logical forward still enters the combined
model; no atomic record skipping is admitted by this adapter.

All 17,632 CPU retirements and access phases pass independent replay after
timing. The final 23,040 pixels match pinned C and the original coordinate
formula. All 28 captured language logit vectors are bit-identical to unchanged
stock pretrained Qwen. Safe disk rewind and a fresh replay-equipped combined
loader continue language logits, all numeric CPU bits and host state exactly.
CPU trace SHA-256 is
`0c5c0ac2cbd161756420204062a752705d6eb2ae80f1236473cd41fb1e7b508f`;
raw pixel SHA-256 remains
`ac6074d11ff11b47f8e6692f6a4fea483dc20d099ed979e5dc65eb29567127c9`.

| Measurement | First decision/frame | Following decision/frame |
| --- | ---: | ---: |
| Decision wall / process CPU (s) | 82.313957 / 84.405404 | 69.355658 / 80.110363 |
| Prefill wall / process CPU (s) | 12.848019 / 31.929451 | 13.979328 / 34.099335 |
| First token wall (s) | 12.848310 | 13.979586 |
| Decode wall / process CPU (s) | 69.431786 / 52.444255 | 55.375031 / 46.009731 |
| Bridge wall (s) | 0.006423583 | 0.000070084 |
| Completed frame wall / process CPU (s) | 83.688118 / 78.992472 | 74.450189 / 71.684139 |
| CPU instructions | 8,843 | 8,778 |
| Logical owner CPU calls | 113,669 | 112,743 |
| Physical forwards / replayed writes | 63,493 / 50,176 | 62,319 / 50,424 |

Setup through the prepared boundary is 13.802694 s wall / 12.148833 s process
CPU, excluding Python imports. This includes source verification, cached circuit
loading, native compilation/loading, combined assembly/save/load, tokenizer and
machine setup. Replay attachment is separately measured at 0.000023416 s wall.
The checkpoint's CPU compilation is outside this workload. Parent process CPU
does not include the native compiler child. Independent CPU replay costs
0.158524 s wall after timing. High-water RSS after timed frames is 5,871,566,848
bytes; the final 10,184,261,632-byte value includes fresh-loader/stock checks.

The Mac has 18 observed logical CPUs and four Torch threads, Torch 2.15.0 and
Transformers 5.22.1, with CPU bf16 language and exact CPU coefficients/state.
Three commercial jobs and scoped helper tests share the host; initial load
averages are 9.973 / 13.963 / 16.100. These are functional qualification costs,
without an isolated or workload-matched merged speedup claim. The old proof's
different recursive guest cannot serve as its baseline. Host peripheral and
custom runtime boundaries remain unchanged.

The retained report SHA-256 is
`669105157a41c8462da5e84d7af1cfd42532e37a7e32e1898f373843c8d6643d`.
The 1,951,580,772-byte combined bundle has SHA-256
`db66a6ea7683ecd6670508d4b49a4d2b2304aee853a913ef3244fbe54155d252`.
The private offline export binds these sources and pixels, discloses literal
replay, and includes `--closed-loop --numeric-replay` in its reproduction
command. Its actual four-step Node navigation, final physical/replayed count
and allowlist checks pass. GUI visual QA remains unqualified. The page performs
no inference and makes no new cartridge, autonomous strategy or trade claim.

## Actual pretrained emitted timing/ACK packets

At source `2e81be2`, the same pinned official bf16 learned bank and original
closed guest now pass with `cpu_phase_feedback: true`. Timing and IRQ ACK are
emitted as a packet; the host consumes the schedule and feeds the generated
exact ACK embedding. CPU register packets, language context and host peripherals
remain distinct. The unchanged stock Qwen model is used only for checking after
timing, never to compute CPU results.

Both field and packet runs complete the same two guided RIGHT/1 actions:
17,632 independently replayed retirements/access schedules, 23,040 final pixels
matching pinned C/formula, 28 bit-identical stock logit vectors, and exact
safe-disk/fresh-loader continuation each. A dedicated CPU-only matched pair
measures mean frame process CPU 96.424282 to 88.897506 s, 7.81% lower.
See [PERFORMANCE.md](PERFORMANCE.md) for separate setup, language, frame, forward
and memory costs. One pair does not establish variance or game FPS.

The collected actual packet report has SHA-256
`36e6a37b9dd07c76d9be36a3e5bfd28e27f48cbf551e74989f3d9371430876ff`.
Its 1,951,599,576-byte combined file has SHA-256
`4d56ce95a0fe5a80d6aac9215f9ba570febc7667a28a2919f600cf187f44ceb2`.
After bulk transfer timed out, that file was reconstructed locally from the
previously retained identical frozen learned bank and regenerated CPU tensors:
its bytes match the actual measured remote file. Both exact generic CPU
checkpoints, the actual reports and actual PNGs are retained privately.
Remote continuation snapshots were not collected; their successful exact
continuation check is retained in the report. No new local inference is implied
by reconstructing a byte-identical model.

The source-bound 9,717-byte offline packet demo has SHA-256
`9c23ebeb1d9aa5098e04b804788775d9393d78622748de7e7fbb029b770e71e8`.
Actual Node navigation checks all four stages, the final physical/replayed
counts, protocol disclosure and a private-data allowlist. GUI visual QA remains
unqualified. The demo replays recorded evidence without inference or downloads.
It adds no commercial title, post-evolution, autonomous strategy or trade proof.
The one-hour task lease is released; no commercial assets left the local host.

## Qualified pretrained MLP-only int8 option

The narrower `--language-int8 --language-int8-scope mlp` candidate passes the
actual original closed homebrew workload with phase feedback and owned literal
replay. It quantizes 72 feed-forward projections; attention/recurrent projections,
embeddings, output head, norms and state retain bf16. Both strict RIGHT/1 actions
match the bf16 workload's exact responses and token prefixes. All 17,632 CPU
retirements/access schedules pass independently, all 23,040 final pixels match
pinned C/formula, and safe disk rewind/fresh combined loading continue both banks
exactly. All 28 greedy choices agree with pinned unchanged stock Qwen on the same
prefixes, but maximum absolute logit error is **1.765625**. This is lossy language
inference, not bit-identical stock logits or general action-quality evidence.

The actual combined file is 1,688,155,480 bytes, versus the otherwise identical
bf16 packet bundle's 1,951,599,576 bytes: 13.50% smaller. Exact CPU coefficient
payload remains 446,026,320 bytes, with all 5,291 CPU tensors byte-equal to the
bf16 bundle. All 250 protected learned tensors also compare byte for byte.
The declared learned parameters plus buffers total 1,241,331,584
bytes. The native CPU's execution copies and state are additional memory;
file/payload reduction is not a measured RSS improvement or CPU speedup.

The actual bundle, safe continuation, image and report remain private.
Bundle SHA-256:
`2e66bcfa4598553c6543fc6b232da014de6d99fc8ac2b0efd613f8dd5c51ddf7`;
report SHA-256:
`67e4ceff7ad4611334ebe38e3fc370f0588dee41665dc3c2551a33405ddda7cb`.
CPU trace, frame, observations and complete language token segments equal the
bf16 packet proof above. Runtime source hashes match the implementation files.
The offline exporter admits it through a separate explicit lossy-evidence guard;
it never presents these logits as bit-identical to stock.

Sixteen integer-product, scope-rejection and token/vector/phase combined-state
cases pass in 38.30 s. Two pre-I/O invalid-policy cases pass in 7.61 s; Ruff
passes. The run is local CPU-only under the preserved cartridge jobs, without
new downloads or paid compute. Its [separate timings](PERFORMANCE.md) do not
provide a matched language or frame speed comparison. Bf16 stays the default;
the earlier rejected all-projection W8A8 result remains rejected.

```sh
python -m qwengameboy.mergedproof --language PINNED_QWEN_DIR \
  --cpu FULL_MEMORY_PHASE_PACKET_WEIGHTS --work PRIVATE_INT8_DIR \
  --closed-loop --numeric-replay --language-int8 --language-int8-scope mlp
```

## Qualified one-tap merged banks

An opt-in [coefficient transformation](CURRENT_SAMPLE.md) reduces admitted
zero-prefix CPU convolutions from four history cells to one. The actual merged
runtime passes the same two-frame workload with both widths: 17,632 independent
CPU/access checks, 23,040 final pixels against pinned C/formula, 28 byte-exact
stock logit calls, and exact safe-disk/fresh-loader continuation per variant.
Actions, observations, complete language token segments and guest traces agree.
The learned model remains pinned unchanged Qwen3.5-0.8B; the smaller CPU bank
is still executed by generated tensors in the owning combined model. No host
opcode interpreter or reference pixels supply the execution result.

The one-tap bf16 bundle is 1,934,298,064 bytes, SHA-256
`6ae89082e217c2c9359d0e2032967383928548d575e4980c7e60729884a3a36f`.
Its exact CPU payload is 428,724,816 bytes. The selectively quantized one-tap
bundle is 1,670,853,976 bytes, SHA-256
`bc40a93a91797cb66e95b792f2bbb82bf1203a1bfc23cbde83ddead4982aa5b5`.
All 72 MLP projections use the existing W8/A8 path; protected learned layers
retain bf16 and the generated CPU stays exact. It independently passes the
same CPU/pixel/continuation checks, all 28 greedy stock comparisons and both
strict RIGHT/1 actions; maximum logit error is **1.625**. It is a qualified
lossy option for this workload, not general gameplay-quality evidence.

Actual reports have SHA-256, respectively:
`2d41f664abdaf0aa88fae22d1bde66e436d7d48d83854ffe46d36dbb2556f063`
and `e48868508853448f318d656ec70cd17a2b04f0936f07d85ca261cc37140fd740`.
All reported implementation hashes match source checkpoint
`a28895d164b1c423e52ceec9e5a6d432a5171639`. Both combined files are rebuilt
locally byte-identical to the measured remote artifacts, without downloading
another learned model. Actual reports/PNGs and validated offline exports remain
private. Remote continuation snapshots are not retained; successful fresh
continuation is recorded in each report. The existing meaningful commercial
post-evolution image is preserved separately.

The [isolated matched timing](PERFORMANCE.md#actual-merged-one-tap-comparison)
includes more exact numeric replay with the shorter history, and does not claim
cartridge FPS. The custom scheduler, text shade-grid observations, original
guided homebrew task and disclosed host PPU remain the same boundaries. Bf16
and four-tap production defaults remain unchanged; active commercial jobs have
not migrated their coefficients or state attribution.

## Cartridge MLP-int8 admission and coefficient lineage

The cartridge proof retains bf16 as its default. Explicit `--language-int8`
admits only the complete learned MLP projection manifest; partial, attention
and CPU manifests reject. Generated CPU coefficients and recurrent state keep
their exact validated representation. The proof compares every quantized
greedy choice against unchanged pinned stock Qwen on the same token prefixes,
reports maximum logit error and counts byte-identical vectors. Lossy logits
never inherit the bf16 bit-exact claim. Optional `--sameboy-sources` uses cached
pinned sources to compare every final pixel against CPU-disabled PPU replay
after timing; exports use the compiled machine's pixels. Full startup/ordinal
or hardware timing equivalence is outside this final-pixel check.

Merged snapshots now retain an existing checked coefficient-lineage ledger.
Safe disk rewind and fresh combined restoration validate its retained prefix
trace/model/count/clock before destination mutation. This carries an already
qualified projection forward; it creates no new protocol/controller conversion
and does not relabel the older compiled prefix. Ten token/packet lineage cases
pass in 39.62 s, including fresh combined CPU/language continuation and tamper
rejection. Twelve existing merged cases pass in 34.33 s. Cartridge/retained-PPU
contracts pass 28 cases in 11.05 s; the prepared merged-PPU consumer passes
25 cases in 2.34 s, admitting both report versions while retaining lineage
binding. Two additional pending-action/lineage cases pass in 23.71 s; button
edges, deadlines, CPU state and language cache survive fresh safe-disk
continuation. Three additional v2 lineage-disagreement cases pass in 1.98 s.

## Verified MLP-int8 cartridge opening

A fresh token/one-tap combined bundle reuses every qualified learned tensor
unchanged and retains exact CPU coefficients. Its 1,670,820,292-byte artifact
has SHA-256 `c2a5239d93019260d7578f33ab07ceeff9d9bb8cc16cafc39a6e02daa9399d8f`;
the exact CPU payload is 428,691,900 bytes. Preparation executes neither CPU.
The source opening frame776 has SHA-256
`b6743cc2e76ab5091cd5739d395cdab4a27ae8eb9c7f84025925ff59149b9109`.
It retains an uninterrupted post-firmware compiled prefix, with an explicit
four-to-one-tap projection after 12,604,800 checked records. No reference-
prepared commercial game state or hardware firmware execution is introduced.

Actual combined execution produces two strict RIGHT/1 actions, preserves the
language cache during CPU phases and checks 32,664 new retirements/accesses
independently, including eight fresh-continuation tail records. Safe disk
rewind and fresh combined loading reproduce all CPU bits, positions, host and
language continuation exactly. The saved state contains 12,667,942 checked
records at T=55,795,124 and completed frame778; the tail is checked separately.
All 28 greedy choices agree with pinned unquantized stock on the same token
prefixes. None of the 28 logit vectors is byte-identical; maximum absolute
error is **1.71875**. This is lossy learned MLP quantization, with exact CPU
execution and limited guided language evidence.

All 23,040 final compiled pixels equal pinned CPU-disabled SameBoy PPU replay
at revision `1506d8046b411bd61c10cfd23c7c5c694d16535d`. Both last capture
clocks equal 55,790,547 T at the fixed checked end clock, without searching
images. Host frame778 and C callback780 differ; full startup, ordinal and
timing equivalence remain unproved. The private boot-progress export contains
the compiled Gengar/Nidorino opening pixels and adjacent provenance. The
separate checked post-evolution export remains unchanged. This two-action fork
establishes no uninterrupted compiled title, autonomous battle or trade.

Cached setup takes 75.158990 s wall and 71.323793 s process CPU, excluding
imports and prior native compilation. Frame phases take 287.617911/282.197358 s
wall and 280.969950/277.766558 s process CPU, executing 16,331/16,325 records
and 608,240/608,029 physical forwards. Language decisions take
106.858992/94.789808 s wall, including 92.437220/80.131114 s prefill and
14.388281/14.657815 s decode for 13 generated tokens each. Bridge delivery
takes 0.017692/0.000064 s. Independent CPU replay takes 0.207620 s after timing;
disk save takes 49.293136 s and fresh load 4.379244 s. Peak process RSS is
25,927,024,640 bytes, including retained histories, snapshots, fresh/source
bundles and stock Qwen. It is not a steady resident-memory estimate. Existing
commercial continuations run concurrently; these functional measurements
establish no matched speedup or commercial game FPS.

The private report SHA-256 is
`2082f0e2be517a234c23a40008587a81dda23a88a63aefdfcbb7de8bccdd9bc5`;
the saved combined continuation is
`7d2f8985da77f51ffc989288e1c90fe92266e5265699c1819249bdd3cf93fc40`.
All reported runtime source hashes equal published implementation
`8065fa3bd86f9efa57d2f5ab646d16023020ca7a`. The run began before that commit;
its separately retained execution HEAD is
`2c6192eb510c820849dc3ed745a0d6429f657463`. Reports, model artifacts and
commercial images stay outside Git. The original continuous boot, battle and
cable jobs preserve their separate outputs and attribution.
## Retained homebrew demo browser qualification

Both unchanged private one-tap demo exports now navigate all four stages in
isolated headless Chrome 156.0.8078.48. Desktop 1440×1150 and mobile 390×844
layouts have no horizontal overflow; original 160×144 images load, controls
retain their endpoint states, and text/metrics remain readable. Rendered review
covers every int8 desktop stage plus its final mobile layout, and bf16 initial,
final and mobile layouts. Both exports use identical CSS.

The bf16 HTML SHA-256 remains
`f1ea9e0e25225b4292808ad51a31066c29e82f42363b2206d7cd7e2f24586c9d`;
the MLP-int8 HTML remains
`77fddc6afa63945e5631ecdf3012b211f336d50b052c26cf5fc25811c99bb270`.
The exports replay retained evidence and perform no inference. Their explicit
precision, host-renderer, guided-input and recorded-timing disclosures remain
visible. Native interactive browser access was unavailable; this qualifies the
headless layout/navigation rather than that unavailable surface. Only the two
task-created temporary profiles/render sets were removed after review; original
HTML/proof images and source receipts remain private.
## Verified phase-packet MLP-int8 cartridge continuation

The existing one-tap phase-packet combined bank now resumes the explicitly
projected compiled frame776 checkpoint. It retains the original four-tap and
one-tap field-token prefixes in a validated protocol ledger. Two real frozen
Qwen actions produce RIGHT/1; actual CPU execution completes frames777/778.
All 32,664 new retirements/accesses are independently checked, including eight
safe-disk/fresh-loader tail records. CPU bits/position, host, protocol ledger
and preserved language cache/logits survive rewind and fresh combined loading.

The 72 learned MLP projections remain selectively int8; the CPU stays exact.
Pinned unquantized stock agrees on all 28 greedy comparisons. Zero logit
vectors are byte-identical; maximum absolute error is 1.71875. This is the
same disclosed lossy language scope, not a blanket circuit quantization.

All 23,040 final pixels match CPU-disabled SameBoy
`1506d8046b411bd61c10cfd23c7c5c694d16535d` at the fixed checked end clock.
Both last capture clocks are T=55,790,547. Host frame778 and C callback780
have different ordinal counts; this establishes neither full timing nor
hardware-startup equivalence. The saved state has 12,667,942 records at
T=55,795,124; fresh tail checking reaches T=55,795,204. This is a prepared
compiled opening-animation continuation, not a title/cold-boot, battle,
evolution, trade or autonomous-strategy proof.

The bundle is 1,670,853,976 bytes, SHA-256
`bc40a93a91797cb66e95b792f2bbb82bf1203a1bfc23cbde83ddead4982aa5b5`.
The private proof SHA-256 is
`d86ee7e94a5cfc12939b8a403bfcbd68e27c401bf854ba9d8413e638cd6dbacf`;
the continuation is
`907d10673de0c8e7208636dd76c9b4cb7810ef3612fa2da5f33da8fc49bcb505`.
Actual execution and all 23 runtime hashes bind
`ece8b529cbd4c94f3f14f0655b3eb2f47c59b877`.

The compiled boot PNG remains byte-identical to the previous meaningful
opening image; its private latest-export receipt now identifies this packet
proof. The separate meaningful post-evolution latest PNG is preserved.
[Projection and source attribution](PACKET_STATE.md),
[separate setup/steady measurements](PERFORMANCE.md#matched-private-cartridge-protocol-work).

## Actual merged regression with MLP input reuse

The opt-in generic MLP input cache at source checkpoint `935a67f` also passes
the real frozen Qwen3.5-0.8B integration, using the unchanged E10 one-tap
full-memory phase-packet CPU bank. All 72 learned MLP projections use W8/A8;
the remaining learned layers retain bf16 and the CPU remains exact. The
combined bundle is byte-identical to the previously qualified one-tap MLP-int8
bundle. Its SHA-256 is
`bc40a93a91797cb66e95b792f2bbb82bf1203a1bfc23cbde83ddead4982aa5b5`.

Two actual learned RIGHT actions complete two original homebrew frames and
return observations to the preserved language context. Numeric replay is
disabled: the two frame intervals execute 78,297 and 77,631 physical CPU
forwards. Independent replay checks 17,632 instructions and every read/write
phase; all 23,040 final pixels match pinned C rendering and the original
coordinate formula. A safe disk snapshot and fresh combined loader preserve
language logits, every CPU numeric bit and host state exactly.

All 28 stock-language greedy choices agree on the same token prefixes. The
maximum absolute logit error is 1.765625, so the learned int8 path remains
explicitly lossy. Read-only sampling after ordinary native snapshots observes
24,462,482 cache hits; the observer changes neither the snapshot nor execution.
All 16 recorded runtime-source hashes match `935a67f`. Private proof SHA-256:
`e7effa283ea8d71b79f2fb05dc0fe4cf98a31e527c82ed007e3fa7497591eae9`.

This is a local functional regression under existing commercial-job contention.
Frame process CPU costs are 44.429014 and 42.150459 s; setup is separately
11.292298 wall/10.075709 CPU s. These costs do not establish an isolated gain or
commercial game FPS. The custom routed runtime, text observations and disclosed
host PPU remain the same boundary. No autonomous strategy or new commercial
battle/trade result follows from this homebrew proof.

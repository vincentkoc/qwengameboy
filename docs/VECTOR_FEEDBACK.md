# Experimental emitted vector feedback

The opt-in `compile_core(..., feedback=True)` circuit replaces 27 serialized
field-consumption forwards with one model-generated embedding. CPU results and
register writes still come from emitted weights. The normal token compiler,
published merged bf16 bundle and existing commercial jobs retain their routes.
This experiment is not a drop-in conversion of their recurrent checkpoints.

## Numeric boundary

Ordinary execution consumes a STEP, emits 27 family/payload tokens, consumes
each token to update register heads, then consumes COMMIT. Omitting those tokens
would omit the writes. The experimental circuit instead emits command 14 after
STEP. Two additional frozen linear projections read the final pre-norm residual:

- `feedback_input` produces the entire next input embedding: ballast, COMMIT and
  packet selectors, and generated register payload bits. The host neither
  reconstructs this vector from the trace nor calculates CPU values.
- `feedback_trace` emits canonical family/payload bits, including NOVAL/NO2
  families selected by compiled gates. The host checks binary values and field
  order, then records the same existing instruction trace.

At command 14, unchanged Qwen GDN layers consume the generated embedding and
write all architectural register heads. MLO/MHI receive the second write
address, matching the last unconditional field writes in ordinary serialization.
BUS remains untouched and the wake latch resets. Compiled fetch/read/write
phases are required: guest stores have already executed in recurrent memory
before this commit. There is no host opcode dispatch or register-update rule.

`StockExecutor` uses actual stock HF `forward(inputs_embeds=...)` with its normal
cache. A passive pre-final-norm hook supplies the residual to the two registered
frozen projections. This custom scheduler is not ordinary `model.generate()`.
`NativeFeedbackExecutor` executes the same tensor layers through a generic C
input-vector/residual-buffer API and projects the returned residual using the
emitted sparse matrices. It contains no SM83 instruction semantics.

## Persistence and admission

The safe sparse checkpoint includes both projections and the declarative command
ID. Its model hash covers them. A pending generated embedding and readout are
future-input state, so snapshots preserve both; missing, malformed or unexpected
pending state is rejected. A freshly loaded sparse file and complete machine
snapshot resume exactly, including every compared recurrence/history bit.

The explicit `FeedbackMachine` is required. The default native executor rejects
these circuits. The separate opt-in `FeedbackTape` admits physically closed
standalone numeric cycles, as described below. Ordinary fixed-point/period
caches remain rejected; later sections qualify linked scheduling and HALT IO.
`stock_loader.load(path)`
materializes the safe numeric sparse file as actual stock HF layers and explicitly
registers the auxiliary buffers; it requires no graph or CPU compilation rules.
Its default 8 GiB dense tensor-payload limit is checked before materialization.
That limit excludes runtime caches and process overhead; it is not an RSS cap.
The full-memory dense circuit exceeds it and is not a stock performance route.
Nonzero supplied inert-attention coefficients, missing auxiliary declarations,
unknown names and shape mismatches are rejected. Ordinary stock AutoModel loading
of the extension is not qualified. Commercial boot, battle and trade remain
unqualified for this mode.

The safe-file stock test passes byte-for-byte comparisons of every parameter and
buffer, including nonpersistent rotary state, and all 50 physical-forward logit
vectors against direct emission. Three actual compiled retirements also match
the independent CPU, canonical bus/input traces and final host state. Both cases
pass in 52.97 s; a separate nonzero-inert admission case passes in 17.24 s.
Run `uv run pytest -q tests/test_stock_loader.py` to reproduce.

## Combined-model routing

The combined safe file's CPU declaration selects the explicit vector executor
and machine adapter when auxiliary projections are present. Both projections
remain registered inside its exact CPU bank; every CPU forward still enters the
owning combined model in its reserved vocabulary. Language tokens keep their
separate cache. The old token bundle follows its existing route.

Nine tiny-language routing/continuation cases pass in 20.95 s across both modes.
The token-only fixture skips the vector-specific pending-embedding test. A
pending generated vector survives an intervening language call, safe disk
snapshot and fresh combined-file loader with exact CPU numeric bits, language
logit bytes, host/input/phase history and no repeated CPU preparation. Learned
int8 conversion mechanics also preserve the exact auxiliary coefficients.
These fixtures use untrained language weights; the separate real pretrained
acceptance below establishes guided action/frame continuation.

The real proof runner labels vector results `qwengameboy.merged-proof.v2`, binds
the additional feedback implementation hashes and checks all retained stock
pretrained logit bytes. Its old token reports retain v1. The HTML exporter admits
both protocols, requires the two additional source hashes for v2 and discloses
generated embeddings and custom scheduling. Eighteen export/admission/navigation
cases pass in 1.91 s.

At source `ecb0f1e`, the pinned pretrained bf16 bank generates two valid RIGHT/1
actions and completes both original homebrew frames through this CPU protocol.
All 5,928 retirements/accesses replay independently after timing, all 23,040
pixels match independent C and the formula, and all 28 retained stock language
logit vectors match byte for byte. Disk rewind and fresh combined-file loading
preserve both banks and host state. The trace and frame hashes also equal the
retained token-mode proof. See [MERGED_MODEL.md](MERGED_MODEL.md) for the measured
local workload and its contention; this is not an isolated cross-host speedup.

## Control and banking qualification

Nine full-memory cases pass against both the original token circuit and an
independent scalar CPU with phased bus checking: IRQ reassertion, HALT bug,
STOP/button wake, EI delay, RETI, IF/IE stores, RAM execution, banked ROM fetch
and independent cartridge RAM banks. Checking occurs after actual emitted
execution. Complete canonical CPU/phase/input histories and final host state
match; no reference result supplies execution state. These cases pass in
84.23 s. Run `uv run pytest -q tests/test_feedback_control.py` to reproduce.

## Evidence and reproduction

The first actual stock-HF proof executes nine original instructions: stack setup,
rotate/flags, PUSH/POP, XOR, store/load and HALT. Every physical forward agrees
with the sparse tensor executor; every generated feedback embedding/readout bit
matches. Canonical CPU records match the independent scalar CPU and the normal
token circuit. Host inputs, bus phases and final peripheral state also agree.
The new protocol saves exactly 27 physical forwards per retirement.

Separate native/sparse comparisons preserve all recurrence/history bits at each
instruction boundary. Pending-vector safe-disk/fresh-loader continuation also
passes for both executors. This is emitted-weight execution, not IR evaluation.

```sh
uv run pytest -q tests/test_feedback.py
uv run python -m qwengameboy.feedback_benchmark --repeat 4 \
  --private-report /path/to/private/full-memory-feedback.json
uv run pytest -q -s tests/test_full_frame.py -k full-memory-vector
```

The benchmark uses the original boundary17/store5 programs with complete DMG RAM,
1 MiB recurrent ROM and MBC3. Both variants use emitted fetch/read/write phases,
the same native kernel and the same host ABI. Compilation, emission, native
compile/load and machine construction/ROM initialization/seeding are outside the
steady interval. Every retirement and bus clock is replayed independently after
timing. Cross-variant canonical CPU/phase/input/host equality and same-variant
numeric-state equality are checked separately: different circuits do not claim
identical internal recurrent layouts. See [PERFORMANCE.md](PERFORMANCE.md).

The original full-frame guest also passes from reset with the complete DMG RAM
and 1 MiB MBC3 circuit: 2,985 checked retirements, 68,232 physical forwards and
70,724 T cycles. Its first completed frame is 70,224 T after the generated LCD
enable at T=500. All 23,040 pixels match the independent C CPU/renderer and
coordinate formula. Raw frame SHA-256:
`314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`.
Setup is 32.320023 s and execution with inline independent CPU/access checking
is 60.265226 s. Those contended validation costs are not an isolated frame-rate
benchmark. Its PPU remains the disclosed legacy host profile. Canonical trace
words are counted separately from physically generated command tokens/forwards.

## Literal vector replay

The native physical journal now retains generated embedding/readout buffers
alongside opaque convolution/recurrent writes. A fixed-point comparison includes
both buffers bit for bit. Journal overflow keeps physical execution; owner and
binding-generation checks reject foreign or expired writes. No CPU operation is
decoded or calculated by this API.

`FeedbackTape` requires that explicit native vector executor. It retains the
existing bounded physical-cycle proof and compares both generated input buffers
in addition to each command token before replay. Buffer copies and input keys
count against the retained-write limit. A mismatch discards the tape at the
exact intermediate numeric state and resumes physical tensor inference.
Optional atomic HALT records additionally require no pending generated buffers.
Rebinding a safe snapshot expires the old process-local tape.

The existing token tape still requires its original executor. Combined-model
ports require their own adapter. Later sections qualify linked vector scheduling
and HALT IO coalescing. Active commercial token jobs retain their original circuit and route.
There is no inference-speed or game-FPS claim from API qualification alone.

The stock-HF/vector/journal selection passes eight cases in 162.72 s, with
physical capture and literal replay checked throughout the original instruction
stream. Thirty tape/atomic cases pass in 117.01 s; the vector HALT wake test
passes in 5.79 s after its initial released-button level is corrected. These
check every intermediate numeric/generated-buffer bit, changed readout fallback,
capacity limits, external invalidation and safe-disk rebinding. The full-memory
control selection passes 11 cases in 145.24 s against token, physical vector,
replayed vector and independent phased CPU/bus replay. Closed HALT/branch cases
exercise actual reuse. The earlier stock/control proof artifacts remain intact.

```sh
uv run pytest -q tests/test_feedback.py tests/test_feedback_journal.py
uv run pytest -q tests/test_feedback_tape.py tests/test_forward_tape.py \
  tests/test_atomic_tape.py -k 'not stock_hf'
uv run pytest -q tests/test_feedback_control.py
```

The subsequent matched full-memory measurement completes 20 runs with all
numeric, trace, input, host and logical-position comparisons exact. Mean process
CPU drops 67.89% / 67.23% for closed branch/HALT loops and 22.93% for the
8,837-record full-frame guest. The original boundary17/store5 controls admit no
reuse. All 23,040 frame pixels also match independent C and formula. Setup,
qualification, contention, raw pairs and remaining limits are recorded in
[PERFORMANCE.md](PERFORMANCE.md). This standalone result does not admit replay
inside the combined-model port.

## Emitted phase packets

The additional opt-in `compile_core(..., feedback=True, phase_feedback=True)`
routes PREPARE through the existing generated-vector projections. Four timing
fields and the early IRQ acknowledgement retain their canonical trace tokens.
The generated input is the exact ACK/NO_ACK embedding, including the IRQ IF-head
write; it is distinct from a CPU register-commit packet. A generated mode word
rejects cross-use. The host reads the emitted schedule and supplies peripheral
events, without computing CPU instructions or constructing register feedback.

This reduces PREPARE/ACK from six physical forwards to two. The nine-instruction
stock-HF/NumPy/native proof therefore saves another 36 forwards, with literal
journal replay checked at each step. Five stock/vector cases pass in 102.69 s.
Thirty-two control, IRQ, HALT/STOP, schedule and exact ACK-embedding cases pass in
34.38 s across both bus profiles; two pending-phase disk/fresh-weight cases pass
in 17.88 s. Twenty-six paired clock/cable cases pass in 65.57 s, including literal
and atomic replay. Nine merged-model fixture cases pass in 27.85 s, preserving
language state and CPU state across their respective phases. Those language
fixtures are untrained. Full-memory latency is measured below; the separate actual
pretrained full-frame gate now passes, also recorded below. Default checkpoints
and the ongoing cartridge jobs retain their existing protocols.

An independent EI-delay case caught an early prototype that consumed a NOP-like
input instead of the emitted ACK and lost the IF-head update. The projection was
corrected before the reported checks. No native kernel changes were needed.

The private boot/paired runners and reference-prepared HALT loader also pass
four added phase-protocol cases within a seven-case selection in 158.43 s.
These include actual process-boundary disk continuation, literal replay after
loading and independent checking. Merged proof reports identify `cpu_phase_feedback` and
`phase_feedback_boundary`. The offline exporter requires the exact ACK boundary
for packet reports and displays the protocol explicitly; all 43 exporter cases
pass in 2.27 s. Existing reports without phase metadata retain their serialized
phase interpretation. The actual pretrained phase-frame report now passes.

Twenty alternating full-memory field/packet runs now check 39,532 retirements
and access schedules outside timing. Four 8,837-record frames also match all
23,040 independent C/formula pixels. Mean frame CPU falls from 99.941018 to
85.490287 s (14.46%), while physical forwards fall from 113,583 to 78,235. Both
circuits use full DMG memory, 1 MiB MBC3, the identical original draw/NOP/JR ROM
and the same disclosed legacy host PPU. No literal replay or language bank is
used in this comparison. Setup, pairs and limits are in
[PERFORMANCE.md](PERFORMANCE.md). This does not establish merged or cartridge FPS.

An additional actual-weight sweep checks all 512 base/CB first decode cases
under each bus profile: 501 valid retirements and independently replayed bus
access schedules, plus 11 deliberate undefined-opcode traps. Both pytest cases
pass in 302.53 s. The input ROMs are original 128-byte fixtures. Operands and
initial flags are fixed; this does not establish exhaustive hardware conformance
or full multi-instruction coverage for every opcode/condition combination.

## Owned combined-model replay

The distinct `MergedFeedbackTape(model)` adapter now attaches only to an owned
`CircuitPort` and its explicit vector executor. It wraps complete instruction
boundaries while each logical CPU forward still enters that combined model's
reserved stream. Atomic record skipping is rejected for this adapter. Pending
phases/generated vectors decline cycle capture and complete physically.
Detaching restores both the CPU forward and instruction methods.

The combined-bank/vector-tape selection passes 19 cases with three expected
protocol skips in 60.22 s. The final merged-only selection, including pending
vectors with zero elapsed HALT phase time, passes five cases with three protocol
skips in 28.81 s. Tests count every logical CPU entrance through the owner, retain
all CPU bits and language-cache tensors across interleaved learned calls, and
compare safe rewind and fresh combined-loader continuation. Wrong port ownership,
double attachment and atomic/linked execution reject. Ruff passes.

These language fixtures are tiny untrained models. The earlier real pretrained
proof remains unchanged; actual pretrained execution with this replay adapter
is the next separate qualification. The standalone measurement above is not
silently promoted to a merged-model speedup.

The explicit closed-loop proof replaces only the original homebrew's final
recursive CALL with NOP/JR. This permits genuine numeric-cycle qualification;
the original guest remains the default. Run it with the pinned local pretrained
source and full-memory vector checkpoint:

```sh
python -m qwengameboy.mergedproof --language PINNED_QWEN_DIR \
  --cpu FULL_MEMORY_VECTOR_WEIGHTS --work PRIVATE_PROOF_DIR \
  --closed-loop --numeric-replay
```

Closed-loop reports use `qwengameboy.merged-proof.v3`. They separate logical
reserved-stream calls from physical CPU forwards and replayed numeric writes,
and measure tape attachment outside frame execution. Omit `--numeric-replay`
to run that same guest physically. Neither variant is workload-matched to the
older recursive-CALL proof. The offline exporter admits the explicit guest,
checks the separate counts and binds the additional replay sources. Its page
discloses the idle loop and includes the correct reproduction flags.

The actual pinned pretrained run at `808e88f` passes this gate: two guided
RIGHT/1 frames, 17,632 independently checked retirements/phases, all 23,040
pixels equal to pinned C/formula and 28 stock-logit vectors bit-identical.
Safe rewind and a fresh replay-equipped combined loader preserve both banks.
The frame intervals reuse 50,176 and 50,424 forwards as literal writes, while
all 226,412 logical CPU calls still enter their owner. This contended functional
run is not a matched speed comparison. See [MERGED_MODEL.md](MERGED_MODEL.md).

Standalone vector peers now also pass the explicit phased-link admission:
26 clock/cable/snapshot/replay cases across both bus sampling profiles, plus
one full-memory paired MBC3 ROM/RAM-bank comparison against token, physical
vector and replayed vector execution. Six default-token regressions also pass.
Each peer has isolated numeric state, generated buffers and tape. The host
cable still supplies only transport. HALT IO coalescing has its separate
qualification below. This does not migrate active commercial jobs or establish trade
or a speedup; see [PHASED_LINK.md](PHASED_LINK.md).

The separate actual-pretrained packet gate now passes at source `2e81be2`.
Both field and packet circuits use the same owned replay and closed guest:
17,632 independently checked retirements/phases, 23,040 C/formula pixels,
28 bit-identical stock logit calls, and exact disk/fresh-loader continuation per
run. One isolated matched pair measures 96.424282 to 88.897506 s mean frame
process CPU (7.81% lower); standalone and merged ratios are not compounded.
See [MERGED_MODEL.md](MERGED_MODEL.md) and [PERFORMANCE.md](PERFORMANCE.md).

## Coalesced host IO during vector HALT

Standalone/linked field and phase-packet executors now qualify the existing
host-only HALT delivery filter. All generated feedback must be consumed before
admission. Eager and coalesced CPU/host behavior, physical/replayed numeric bits,
pending delivery, IRQ/cable wake and disk continuation pass 32 cases across both
bus sampling profiles. Two stock-HF cases check every generated embedding/output
against native/NumPy, whose complete numeric states also match; six private token/vector/packet subprocess
resumes pass. Two actual packet/DMA full frames match all independent pixels.
See [PHASED_LINK.md](PHASED_LINK.md) for exact counters and limits.

The combined vector-bank port still rejects coalescing; its owned literal replay
proof is unchanged. Existing cartridge jobs retain token weights and their
already selected delivery contract. This admission introduces no new speed or
commercial compatibility claim and does not change exact CPU coefficients.

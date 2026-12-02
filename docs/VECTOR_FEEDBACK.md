# Emitted vector feedback

In the default token protocol, each instruction consumes a STEP, emits 27
field tokens, feeds each token back to update register heads, then consumes
COMMIT. Vector feedback replaces those 27 field-consumption forwards with **one
model-generated embedding**. CPU results still come entirely from emitted
weights. The option is opt-in and is not a drop-in conversion of token-protocol
checkpoints.

## How it works

`compile_core(..., feedback=True)` emits command 14 after STEP. Two extra frozen
linear projections read the final pre-norm residual:

- `feedback_input` produces the complete next input embedding: ballast, COMMIT
  and packet selectors, and the generated register payload bits. The host does
  not reconstruct it from the trace or compute any CPU value.
- `feedback_trace` emits canonical family/payload bits (including NOVAL/NO2
  selected by compiled gates). The host checks them and records the usual trace.

When command 14 consumes the generated embedding, unchanged Qwen GDN layers
write all architectural register heads. Guest stores have already executed in
recurrent memory through the compiled fetch/read/write phases, which this mode
requires.

`phase_feedback=True` extends the same idea to PREPARE: the timing fields and
early IRQ acknowledgement are produced as one generated ACK/NO_ACK embedding
(including the IF-head write), cutting PREPARE/ACK from six physical forwards to
two. A generated mode word prevents mixing packet types.

## Executors

- `StockExecutor`: unmodified HF `forward(inputs_embeds=...)` with its normal
  cache; a passive pre-final-norm hook feeds the two projections. This is a
  custom scheduler, not `model.generate()`.
- `NativeFeedbackExecutor`: the same layers through the generic C kernel's
  input-vector/residual API. No SM83 semantics.
- `FeedbackMachine`: the required machine wrapper. The default native executor
  rejects feedback circuits.
- `stock_loader.load(path)`: materializes the sparse file as actual stock HF
  layers with the auxiliary buffers registered. It enforces an 8 GiB dense
  tensor limit before allocation; the full-memory circuit exceeds it, so stock
  HF is a fidelity check on smaller circuits, not a performance path.

The sparse checkpoint stores both projections and the command ID; the model hash
covers them. A pending generated embedding/readout is future input, so
snapshots keep it and reject malformed pending state.

## Replay and linking

- `FeedbackTape` adds literal numeric replay for physically closed cycles,
  comparing generated buffers as well as tokens. A mismatch resumes physical
  inference at the exact intermediate state.
- `MergedFeedbackTape(model)` attaches to a combined model's owned CPU port;
  every logical CPU forward still enters the owning model.
- `PhasedLinkedMachines` accepts `FeedbackMachine` peers, each with its own tape.
- HALT I/O coalescing is supported for standalone and linked vector executors
  once all generated feedback is consumed; the combined-model port rejects it.

See [PHASED_LINK.md](PHASED_LINK.md#numeric-replay) for the replay contract.

## Validation

- Stock HF: byte-for-byte parameter/buffer equality after loading and matching
  logits on every physical forward; compiled instructions match the scalar CPU.
- Native/NumPy/stock agree on every recurrent and generated-buffer bit at every
  instruction boundary, including pending-vector disk continuation.
- Full-memory control cases (IRQ reassertion, HALT bug, STOP wake, EI delay,
  RETI, IF/IE stores, RAM execution, banked ROM and RAM) match both the token
  circuit and the scalar CPU.
- All 512 base/CB first-decode cases under both bus profiles.
- A full homebrew frame from reset with complete DMG memory matches the C
  renderer and formula.
- The pretrained combined proof passes with vector feedback, phase packets,
  literal replay and MLP-int8; see [MERGED_MODEL.md](MERGED_MODEL.md).

```sh
uv run pytest -q tests/test_feedback.py tests/test_feedback_journal.py
uv run pytest -q tests/test_feedback_control.py tests/test_stock_loader.py
uv run pytest -q -s tests/test_full_frame.py -k full-memory-vector
uv run python -m qwengameboy.feedback_benchmark --repeat 4 \
  --private-report /path/to/private/full-memory-feedback.json
```

Matched measurements are in [PERFORMANCE.md](PERFORMANCE.md#representative-results).

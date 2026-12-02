# Moving CPU state from field tokens to phase packets

A checkpoint compiled with the serialized field-token protocol cannot simply be
restored into a [phase-packet](VECTOR_FEEDBACK.md) bank. These APIs derive the
packet bank from the field-token bank and copy the CPU's recurrent state across
at a quiescent boundary, **without executing either CPU**. Lineage ledgers keep
every earlier record attributed to the coefficients that produced it.

## Contract

`qwengameboy.packet_state.project(weights, saved)` derives a canonical one-tap
phase-packet bank from a canonical one-tap field-token bank:

- The source must match a fresh emission coefficient for coefficient, including
  full config, layer count and tensor key set (model identity alone is not
  enough). Compiler RAM-bank metadata disambiguates legacy duplicate ERAM labels.
- The CPU must be at a quiescent STEP/HALT boundary with no pending generated
  packet.
- Every active recurrent matrix is accounted for on both sides and copied
  bitwise. Position and next token survive.
- The destination's one-tap input histories start at zero (the next forward
  overwrites them before use) and generated buffers start empty. This reset is
  disclosed; the two protocols are not claimed to share convolution history.
- Packet execution needs fewer forwards, so later positions differ.

The bare API does not migrate host, controller, reference, language cache or
attribution; ordinary cross-model restore still rejects. The document-level APIs
below add that.

| API / CLI | Converts |
|---|---|
| `packet_state_boot.project_document` / `python -m qwengameboy.packet_state_boot` | A checked boot document |
| `packet_state_linked.project_document` / `python -m qwengameboy.packet_state_linked` | A checked linked pair and its controller |
| `controlled_state.project_document` / `python -m qwengameboy.controlled_state` | A checked four-tap field-token button script (via one-tap) |

Each requires a fully checked boundary (empty decoder, no pending events),
preserves host, reference, program and history, nests any earlier one-tap
ledger verbatim, and validates ledgers before restoring anything. Completed
actions keep their original model bindings; only the current script or
controller's model identities change, with deadlines intact. Combined-model
restore rejects the script ledger rather than silently reattributing history.

```sh
python -m qwengameboy.packet_state_boot \
  --source-weights checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --source-state "$PRIVATE/source.safetensors" \
  --packet-weights checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --output-state "$PRIVATE/packet.safetensors" \
  --private-report "$PRIVATE/projection.json"
```

`packet_state_linked` and `controlled_state` take the same arguments. Each CLI
verifies the existing packet bank against the derived coefficients, checks
immutable input hashes and requires fresh private outputs.
`linked_proof --stop-at-quiescent` can seek an eligible linked boundary first.

## Differential proofs

These restore the source, project, then run both protocols forward physically
and compare them:

```sh
python -m qwengameboy.packet_state_proof \
  --source checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --packet checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --private-output "$PRIVATE/proof"

python -m qwengameboy.packet_state_linked_proof \
  --manifest "$PRIVATE/verified.json" \
  --left-name pokered.gbc --right-name pokered.gbc \
  --source-weights checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --source-state "$PRIVATE/paired-source.safetensors" \
  --packet-weights checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --work "$PRIVATE/paired-proof" --records 4096 --seek-records 4096

python -m qwengameboy.controlled_state_proof \
  --source-weights checkpoints/dmg-1m-phased-ram.safetensors \
  --source-state "$PRIVATE/script-source.safetensors" \
  --packet-weights checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --projected-state "$PRIVATE/script-packet.safetensors" \
  --manifest "$PRIVATE/verified.json" --name pokered.gbc \
  --work "$PRIVATE/script-proof" --records 4096
```

Both future streams are independently CPU/access checked and compared at every
completion, input, phase and controller update; full host/reference state and
all active recurrent bits must agree at shared quiescent gates. A fresh
packet-bank load then continues at least eight more checked records. No numeric
replay is used. On a linked cartridge continuation, the packet protocol needed
about 80% fewer physical forwards for the same 4,096 records.

## Validation

Tests cover arithmetic, RAM execution, ROM banking, timer IRQ and pending
HALT-TIMA in both bus profiles; two ERAM banks sharing a legacy label; actual
stock-HF resumption from projected state; full-memory homebrew frames matching
C and the formula; active-cable linked continuations with serial and parallel
dispatch; and rejection of malformed shapes, nonfinite state, wrong identities,
pending tokens, altered coefficients and damaged ledgers before any mutation.

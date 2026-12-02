# One-tap CPU weights

This opt-in coefficient transform reduces the CPU circuit's convolution width
from four to one. It does not touch pretrained language layers.

## Why it is exact

Every compiler-admitted CPU convolution filter has three zero taps and a zero
or unit newest tap. For finite inputs, the older samples cannot affect the
ordered dot product. `current_sample_weights.compact` verifies every filter
before removing the zero prefix. All other coefficients, metadata, hidden sizes
and vocabulary stay the same; only the convolution width and tensor shapes change.

```sh
python -m qwengameboy.current_sample_weights \
  --source checkpoints/dmg-1m-phased-ram.safetensors \
  --output checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --private-report /private/path/weight-transformation.json
```

The CLI refuses existing outputs. Its private report binds both file hashes.
Stock HF produces bit-identical logits for both widths; NumPy and native
execution agree on every recurrent bit and the newest history sample. All legal
base/CB first retirements and undefined-opcode traps pass under both bus
profiles. One-tap and four-tap checkpoints have different model hashes, and
ordinary cross-width restore is rejected.

## Moving existing state

Running state cannot silently switch coefficient banks. Explicit projection
APIs copy the numeric CPU state to a one-tap bank without executing any CPU,
and record a **lineage ledger** so earlier records stay attributed to the
coefficients that produced them.

| API | Converts |
|---|---|
| `current_sample_state.project(weights, snapshot)` | A bare compiled CPU snapshot |
| `current_sample_boot.project_document(...)` | A private checked boot document (no controller) |
| `current_sample_linked.project_document(...)` | A checked linked pair, including its button controller |

Each validates source identity, position, token, array shapes, dtypes and
finiteness before restoring, keeps all recurrent and generated-buffer bits and
the newest history sample, and discards only samples behind proven zero taps.
Subsequent checked saves carry the ledger; restore validates it before mutating
anything. Linked projection rebinds only the two model identities in an
existing controller; actions, input clocks and deadlines are unchanged.

```sh
python -m qwengameboy.current_sample_boot \
  --source-weights ORIGINAL_FOUR_TAP_WEIGHTS \
  --source-state PRIVATE_CHECKED_BOOT_STATE \
  --output-weights FRESH_ONE_TAP_WEIGHTS \
  --output-state FRESH_PRIVATE_BOOT_STATE \
  --private-report FRESH_PRIVATE_RECEIPT
```

All paths must be distinct, outputs fresh and private files outside the checkout.

The uninterrupted Pokémon Red cartridge run was projected this way partway
through its opening animation and continued on one-tap weights to the title
screen; see [BOOT_PROOF.md](BOOT_PROOF.md).

## Benchmark

```sh
python -m qwengameboy.current_sample_benchmark \
  --cpu checkpoints/dmg-1m-phased-ram.safetensors \
  --repeat 2 --contention 'describe actual host contention' \
  --private-report /private/path/one-tap-comparison.json
```

Both variants run the same native kernel on five original homebrew programs
without replay; setup and independent checks are outside timing. On a complete
homebrew frame, one-tap reduced mean process CPU by roughly 17% in a matched
comparison. See [PERFORMANCE.md](PERFORMANCE.md#representative-results).

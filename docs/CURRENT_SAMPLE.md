# One-tap emitted CPU weights

This opt-in experiment changes the CPU circuit's convolution width from four
to one. It does not change pretrained language layers or provide a host CPU.
It is separate from the rejected activation-cache experiment in PERFORMANCE.md.

The compiler's admitted filters contain three zero taps and a zero/unit newest
tap. For finite convolution inputs, those older samples cannot affect the
ordered dot product. `current_sample_weights.compact` verifies every filter
before removing its zero prefix. All other coefficient objects, CPU metadata,
hidden dimensions and vocabulary remain unchanged. Only the CPU configuration's
convolution width and the corresponding convolution tensor shapes change.

Generate a new checkpoint while retaining its source:

```sh
python -m qwengameboy.current_sample_weights \
  --source checkpoints/dmg-1m-phased-ram.safetensors \
  --output checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --private-report /private/path/weight-transformation.json
```

The CLI refuses existing output files and report/checkpoint aliases. Its private
report binds both hashes/sizes and labels weight transformation separately from
execution. Generated checkpoints and receipts stay out of Git.

The initial real-weight spike runs an original 21-instruction program through
stock HF models with both widths. All 252 returned logit vectors agree bit for
bit, as do the generated trace and independent reference's 152 T-cycles.
Sparse NumPy execution agrees after every prompt/generated token: recurrent
matrices and the newest history sample have identical bits. Native execution
also agrees for original, compacted and freshly loaded compacted weights.

This is the bounded instruction/memory spike, not full-memory qualification or
a latency result. Native scheduling now settles each width-one history immediately while
retaining its exact numeric write/journal. Other widths retain their existing
arithmetic. This is tensor-shape dispatch, with no guest-opcode decoding.
Cross-width snapshots have different model hashes and must reject. There is no
runtime-state converter, automatic default change or commercial-state migration;
active boot, battle and cable controllers retain their current weights. Full-memory frame and actual pretrained merged-runtime qualification remain
required before any production adoption.


Both bus profiles pass all 1,002 valid base/CB first retirements and 22 illegal
opcode traps. Control/IRQ/HALT/STOP, pending-phase disk/fresh-weight restoration,
actual stock HF vector execution, signed-zero state and literal numeric replay
also pass. This does not yet establish full-memory or merged frame performance.

The matched comparison is reproducible with the original full-memory bank:

```sh
python -m qwengameboy.current_sample_benchmark \
  --cpu checkpoints/dmg-1m-phased-ram.safetensors \
  --repeat 2 --contention 'describe actual host contention' \
  --private-report /private/path/one-tap-comparison.json
```

Both variants execute the same native tensor kernel and the same five original
homebrew programs. No instruction replay is enabled in this comparison. Setup
is separate; independent scalar CPU/access and C/formula pixel checking run
after measured execution. Full history hashes differ by representation; the
shared newest sample, all recurrent matrices and generated buffers must match
exactly. Source and coefficient hashes bind the measurement.

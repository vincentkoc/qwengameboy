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

The initial result above is the bounded stock-HF instruction/memory spike.
Native scheduling now settles each width-one history immediately while
retaining its exact numeric write/journal. Other widths retain their existing
arithmetic. This is tensor-shape dispatch, with no guest-opcode decoding.
Cross-width snapshots have different model hashes and must reject. There is no
automatic default change. A checked boot-only continuation now adopts the bank
through explicit prefix lineage, as recorded below. Existing battle and cable
controllers retain their current weights.
Actual pretrained merged-runtime qualification now passes as recorded below;
operational state adoption still requires explicit provenance.

Both bus profiles pass all 1,002 valid base/CB first retirements and 22 illegal
opcode traps. Control/IRQ/HALT/STOP, pending-phase disk/fresh-weight restoration,
actual stock HF vector execution, signed-zero state and literal numeric replay
also pass. A separate full-memory comparison now passes all four frames and
39,532 CPU/access records with 16.895974% lower mean frame process CPU; see
[exact measurements and limits](PERFORMANCE.md#isolated-one-tap-full-memory-comparison).
The actual merged pair also passes both guided frames, all CPU/access records,
28 byte-exact stock logit calls and fresh combined continuation per variant.
Mean frame process CPU is 22.823379% lower with the shorter history and its
additional exact numeric replay; this is distinct from the fixed-forward
no-replay result. Selective MLP int8 separately passes the same workload with
28/28 greedy stock choices and maximum logit error 1.625. See
[merged measurements](PERFORMANCE.md#actual-merged-one-tap-comparison).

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

## Explicit compiled CPU-state projection

`current_sample_state.project(original_weights, compiled_cpu_snapshot)` derives
a fresh one-tap executor and a lineage receipt. It validates source identity,
position/token, exact array structure/shape/dtype, contiguity and finite values
before restoring numeric state. All recurrent/generated-buffer bits and the
newest history sample remain exact. Older finite samples behind proven zero
taps are discarded. No tensor forward or reference CPU runs during projection.

The receipt binds source/target model and numeric hashes, the shared projected
hash and unchanged position/token. Tests continue the actual compiled program
from nonzero and signed-zero older histories through safe disk/fresh weights;
pending field and phase vectors also continue exactly. Invalid hashes, arrays,
heads, counters and nonfinite state reject. A guard forbids any forward during
the projection. Ordinary cross-width restoration remains incompatible.

This is a CPU-state API, not an automatic machine or controller migration.
Past trace attribution must remain with its source coefficients. Existing
controller model bindings must never be rewritten to disguise that lineage.
A separate frozen compiled Red-state diagnostic also checks 256 new records
per variant against independent CPU/access timing, retaining all shared numeric
bits. That diagnostic makes no new frame claim. The later explicit boot-only
adoption below has its own checked continuation and pixel evidence.
The checked boot-only conversion below adds explicit prefix lineage.

## Checked boot-state conversion

The explicit `current_sample_boot.project_document` API builds a fresh private
checked boot document and one-tap coefficients. It rejects existing controller
snapshots and repeated transitions. It preserves the original scalar reference,
bus, host snapshot, CPU/access histories and counters verbatim; only the exact
numeric CPU representation changes. No CPU executes during conversion.

A durable coefficient ledger records the source/target numeric model identities,
the prefix's checked-record count, CPU trace hash, token position and host clock,
plus the finite numeric projection receipt. Checked boot restoration validates
this ledger before mutating the destination. Subsequent checked saves and
reports retain it unchanged: the earlier trace remains attributed to its source
coefficients. Ordinary cross-model restore remains incompatible.

```sh
python -m qwengameboy.current_sample_boot \
  --source-weights ORIGINAL_FOUR_TAP_WEIGHTS \
  --source-state PRIVATE_CHECKED_BOOT_STATE \
  --output-weights FRESH_ONE_TAP_WEIGHTS \
  --output-state FRESH_PRIVATE_BOOT_STATE \
  --private-report FRESH_PRIVATE_RECEIPT
```

All paths must be distinct and all outputs fresh. Source/output state and the
receipt must be outside the checkout. Source file hashes are checked again
before output. Generated coefficient files stay ignored; private state/receipts
never belong in Git. The conversion leaves the host schema unchanged; normal
restore separately admits peripheral schema changes, which require disclosure
and appropriate independent qualification.

An existing controller cannot migrate through this API. A new script started
after conversion may continue under its actual target model: read-only admission
checks every saved action binding without executing or pressing buttons. Old
bindings are never rewritten. Language/paired-state conversion is outside this
API. Conversion itself adds no frame, boot-to-title or performance evidence.

## Qualified operational boot continuation

The original four-tap uninterrupted boot budget ends at 12,604,800 checked
records, T=55,525,400 and frame774. A fresh immutable state projects its CPU
through this API at position 471,200,809. The derived target model agrees with
the existing qualified one-tap coefficient file; the source state and report
remain unchanged. Source host schema20 is preserved in the conversion, then
ordinary restoration separately admits schema21. No CPU executes during the
projection and no reference-prepared game state is introduced.

The actual one-tap continuation independently checks 30,486 new CPU/access
records through T=55,654,668 and frame776. Its saved state and report retain
the complete source/target coefficient ledger. The opening-animation frame's
23,040 compiled pixels match pinned CPU-disabled C PPU replay, with equal
capture clocks at T=55,650,099. The old frame774 image fails its separate check
at 970 pixels; no historical correction or export is made for that boundary.

The qualified frame776 PNG stays private and updates the boot-progress export.
The previous post-evolution export stays unchanged. A longer checked boot-only
continuation now uses the one-tap bank, retaining the immutable transition
source. Battle and cable controllers keep their existing coefficients. This
is an opening-animation proof, with no hardware firmware, title or commercial
FPS claim. [Frame evidence](BOOT_PROOF.md#one-tap-opening-animation-continuation).

## Explicit paired continuation projection

`current_sample_linked.project_document(original_weights, checked_linked_state)`
adds a separate paired API. It derives both one-tap numeric states and preserves
the shared scheduler, cable, host, scalar references, input cursors, generated
phases and CPU histories. Partial instructions are admitted. Each peer's ledger
distinguishes its checked prefix from any already generated record awaiting
completion: the latter also retains its source-coefficient attribution.

An existing paired button controller explicitly rebinds only its two current
numeric model identities. Every other binding component, action, actual input
clock, completed interval and pending deadline remains unchanged. The ledger
retains the complete original controller separately. Restoration validates
both source-prefix hashes, partial generated phases and the original/current
controller contracts before either destination peer changes. Subsequent private
snapshots/reports carry that ledger. There is no automatic conversion, protocol
change, new action plan, guest-state edit or CPU execution during projection.
The existing boot-only API still rejects controller migration.

Twenty token/packet cases pass in 86.22 s. Two additional actual cable cases
pass: projection after the first bit preserves all
eight edges, received bytes 69/96 hex, exact CPU/access histories, host state
and the shared newest history/recurrent bits. Two start-of-M cases pass in
19.15 s, including a source-generated but not yet independently completed
record. Seven trace-hash and five existing paired-action cases pass together
in 14.90 s. Four existing checked-linked restore cases pass in 18.11 s.

The frozen full-memory commercial source separately projects in 161.195981 s
without executing either CPU. It retains 2,022,212/1,976,189 checked records,
shared T=12,256,080, controller index9 and deadline13,345,532. Its private state
SHA-256 is `ccac3fd981d876a3c9b79d181c654cd91d7e7d62aa35955d4f8c67508eef2daf`;
the projection report is
`6be8979dfa291c90eedba602b090fa344c79696ab703fa260942d3849adc0212`.
Both target identities agree with the existing qualified one-tap bank. Every
non-CPU machine field and every controller field other than its two model
identities agrees with the immutable source. This establishes conversion only;
actual commercial continuation is checked separately below. Neither trade nor
a performance improvement follows from projection. Existing live controllers
retain their loaded coefficient banks and separate outputs.

Actual four/one-tap continuations now check 8,201 new records per variant,
including eight safe-disk/fresh-loader tail records. CPU/access traces, every
canonical input and phase, host/cable/scheduler state, references, token positions
and all shared newest-history/recurrent bits agree. The two declared numeric
model identities differ; every other controller field agrees. The saved one-tap
state has 2,028,198/1,978,396 checked records at T=12,280,024. The cable remains
at 24 edges, with no simultaneous parallel commit in this bounded window.
This establishes no completed trade or new pixel gate.

Cached setup takes 33.298598/31.636530 s wall for four/one taps. Execution with
independent checking takes 87.267946/72.416575 s wall and
85.458938/70.242419 s process CPU. Save takes 29.569698 s; fresh restoration
takes 37.765863 s. These are contended local functional measurements, without
an isolated speedup or commercial FPS claim. The common shared-clock step can
complete both peers, so the nominal 8,192-record minimum ends at 8,193 actual
new records in each variant; the exact actual endpoints are compared.

The private continuation report has SHA-256
`ef9f1182231c59cdccb7bcaebabc297872e5f511b9bd13c39d38c273db796724`;
the qualified state is
`669643e39de8016cb80d769ea2faab344de6ef363f30f0eb00be1a677644f9d4`.
Its execution checkpoint is
`48901d0e555a1358eca54088c290b72983926fa2`. Every recorded runtime source hash
matches that implementation. The original live cable controllers retain their
separate outputs; the qualified one-tap state is retained for future adoption.

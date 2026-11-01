# Explicit token-to-packet CPU state projection

`qwengameboy.packet_state.project` derives a canonical one-tap phase-packet
bank from a canonical one-tap field-token bank. It copies compiler-identified
recurrent matrices at a quiescent STEP/HALT CPU boundary. It runs neither a
reference instruction nor a numeric forward during conversion. A pending
generated packet is ineligible.

The source must match a fresh emission coefficient for coefficient. Older
banks may omit false `bus_start`/`split_bus` defaults; this does not relax the
numeric check. Compiler RAM-bank address/kind metadata distinguishes legacy
duplicate ERAM labels. Every active recurrent matrix must be accounted for on
both sides, with matching storage-channel signatures and bitwise contents.
The target coefficients are derived here, rather than supplied by a caller.
Admission also compares the full config, layer count and stored tensor key set;
native model identity alone is insufficient. An inserted final-attention
coefficient cannot slip past a backend that normally elides that blank layer.

All recurrent bits, source position and next token survive. The destination's
one-tap input histories start at zero because the next forward overwrites them
before use. Generated buffers start empty. This is a disclosed reset, not an
assertion that the different protocols have identical convolution histories.
Subsequent position counts differ because packet execution uses fewer calls.

This CPU API does not migrate a host, action controller, reference state,
language cache or historical attribution. Ordinary cross-model restoration
still rejects the old CPU identity. Production checked-boundary admission and
lineage are a separate gate.

## Execution qualification

All 31 CPU-projection cases pass, including the actual stock-HF case.

Reduced-memory arithmetic, RAM execution, ROM banking, timer IRQ and pending
HALT-TIMA cases compare each future CPU/access record, phase trace, host state
and all recurrent bits in both bus profiles. They save and reload a fresh
packet machine during continuation. Separate guest programs write different
values to two ERAM banks sharing the old compiler label, then read both back.
Malformed shapes, nonfinite state, identities, pending tokens, altered
coefficients and incorrect address gates reject. A guard forbids either CPU
from executing during projection.

The actual unchanged HF model resumes from the projected emitted recurrence.
Its greedy tokens, generated feedback/trace vectors and final active recurrent
matrices match native execution exactly; the new CPU/access records also match
the independent scalar reference. The explicit HF cache initialization is
part of checkpoint restoration, not a reference-generated CPU state.

## Full-memory original homebrew

The reproducible private proof command is:

```sh
python -m qwengameboy.packet_state_proof \
  --source checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --packet checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --private-output "$PRIVATE_PROOF_DIRECTORY"
```

The 1 MiB MBC3 guest has ROM SHA-256
`d8764f6bc42ccaedb7e4ebfb3c66f6092e6ec107fbaec2908265f8a4992e1e66`.
After 500 independently checked field-token records, projection copies all
3,252 active recurrent matrices without execution. Both continuations reach
17,597 total records at T=70,736 with equal CPU/access traces, canonical phases,
host and HALT delivery state. Every one of the 23,040 completed frame pixels
matches independent C and the original coordinate formula, raw SHA-256
`314045a8a5d6ea1661e9f7b261576167a39f973a5a32a4bf9edc3bde224ae5c9`.

An existing independently saved packet bank matches the derived target
identity. Its fresh loader restores the saved frame checkpoint and checks
eight more records through T=70,776, for 17,605 total. All recurrent bits agree
at projection, completed frame and fresh tail. This proof experimentally wraps
the copied CPU in a new test machine; it does not admit a production controller.
The PPU remains disclosed host code, and literal numeric replay is enabled.

The continuation uses 632,649 field-token versus 102,642 packet logical
forwards. Cached source loading is 1.232742 s wall, source construction
3.074606 s, canonical projection 84.627127 s and packet construction 1.698499 s.
Execution is 0.667729/0.474403 s with independent checking outside those timers.
These are contended local functional measurements, not an isolated speedup,
commercial FPS or learned-model benchmark. The private report SHA-256 is
`5dc22b6f445fb506232097503b09a8b6c7102e42792ded917af303aadeecd84a`.
Its 23 runtime hashes match implementation checkpoint
`6fcf4ebe8abb067258a6741b5c4dbf135e8898a8`. Subsequent admission hardening adds
config/unused-coefficient rejection without changing generated arithmetic.

## Checked boot and merged runtime admission

`packet_state_boot.project_document` separately requires a completely checked
CPU/reference/host boundary, with empty decoder, no pending events and zero
read elapsed time. It refuses existing action controllers and prior protocol
transitions. It preserves the host, reference, program and historical trace.
Any earlier four-to-one-tap coefficient ledger moves verbatim into the new
protocol ledger; its original model identity and checked prefix remain valid.
The new boundary binds the source/target identities, source position, clock,
checked record count and CPU/phase prefix hashes. Old attribution is unchanged.

Private boot restoration validates this ledger before machine mutation and
preserves it in later saved checkpoints and reports. Combined-model snapshots,
fresh-loader restores and retained independent PPU proof checks also preserve
and admit the protocol ledger. A newly created target-bound controller is
allowed; existing source-bound completed actions are never rewritten. Ordinary
old-model numeric restore still rejects, and this API does not migrate paired
schedulers or any learned cache across different bundles.

The CLI retains both coefficient banks and the source state. It derives the
destination, checks every coefficient/config field against the existing packet
bank, verifies immutable input-file hashes and requires fresh private outputs:

```sh
python -m qwengameboy.packet_state_boot \
  --source-weights checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --source-state "$PRIVATE_SOURCE_STATE" \
  --packet-weights checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --output-state "$PRIVATE_PACKET_STATE" \
  --private-report "$PRIVATE_PROJECTION_REPORT"
```

Thirty-four checked protocol cases pass, including actual four-tap source
execution before a chained transition, fresh disk continuation and invalid
prefix/model/phase/controller rejection before mutation. Four actual tiny
random-Qwen runtime cases pass language/CPU cache rewind, safe disk and fresh
combined-bundle continuation; these are not pretrained qualification. Eight
additional strict-artifact rejection cases pass across both bus profiles.
Existing boot/merged-lineage regressions pass (43 passed, one skipped), as do
47 cartridge/PPU verification cases including three new protocol-ledger guards.
Existing continuous jobs keep their loaded protocols. Conversion alone does
not establish commercial future execution, a new merged pretrained gate or
an isolated speedup.

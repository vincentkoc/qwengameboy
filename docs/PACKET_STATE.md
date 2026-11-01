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

## Immutable private cartridge projection

The full-memory CLI now converts the already compiled opening frame776 state
without executing either CPU. The source has 12,635,286 checked records,
position472,335,004 and T=55,654,668. Its earlier 12,604,800-record four-tap
prefix remains in the unchanged nested coefficient ledger; the remaining
30,486 records belong to the one-tap field-token CPU. The protocol ledger
retains all 77,894,247 old phase tokens and their prefix hash. Both existing
coefficient banks/configs and immutable source files pass exact admission.

The private source state SHA-256 is
`b6743cc2e76ab5091cd5739d395cdab4a27ae8eb9c7f84025925ff59149b9109`;
the projected state is
`2f2c31988f26b3e330081320fb8789db22cc8179d63bc5c35253eab748ffa35e`.
The report is
`a7542e76e925bf5da6d39056bf78c2cd943dee9fe674a6da306d27f5f3b1ea6e`,
executed at `ece8b529cbd4c94f3f14f0655b3eb2f47c59b877`. The unchanged
existing packet bank has SHA-256
`e10d66e72da5ae9211c7d58b1f81aa2eb518b6a104c28b4943fdb6b059615eef`.

Two further actual packet-CPU cases start a new target-bound action controller,
save it while pending and restore/continue it without repeating the button
edge. Both bus profiles pass in 18.36 s. This raises checked protocol coverage
to 36 cases, alongside four tiny random-Qwen runtime cases. Existing
source-bound action controllers remain ineligible for conversion.

Conversion is preparation only. A separate bounded actual frozen-pretrained
MLP-int8 packet continuation is running with independent CPU/access checking
and pinned SameBoy PPU comparison. No new title, uninterrupted boot, battle,
trade, pixel or performance claim follows from this state conversion.

The separate actual merged pretrained qualification now passes all 32,664 new
CPU/access checks, both learned actions, fresh-loader continuation and every
final SameBoy-checked pixel. Its 28 stock greedy comparisons match while
MLP-int8 logits remain lossy. [Full result and limits](MERGED_MODEL.md#verified-phase-packet-mlp-int8-cartridge-continuation).

## Experimental paired continuation

Four original-homebrew cases now reach a real common quiescent boundary during
an active serial transfer, project both actual CPUs and continue against the
unchanged field-token peers. Both bus profiles and serial/parallel arithmetic
dispatch pass in 135.72 s. Every future CPU/access record, input, canonical
phase, host/cable state and complete-peer recurrent bit agrees. Eight cable
edges exchange A5/3C correctly. A fresh safe snapshot resumes while one peer
is inside an instruction and the button controller still has a pending
deadline. Button application clocks, completed actions and that deadline agree.

This is an explicit manual test wrapper, without production paired protocol
lineage admission. Only the two declared controller identities change at
conversion; future CPU positions differ with the number of protocol calls.
The source controller remains unmodified. Existing commercial cable runs,
their plans and their coefficient banks are untouched. A production paired
admission ledger and commercial future checks remain necessary before adoption.

## Checked paired protocol admission

The production `packet_state_linked.project_document` now requires two actual
quiescent checked instruction boundaries at the same host clock. It checks
canonical source coefficients, derives the packet bank and copies every
recurrent bit without executing either CPU. Host/cable/scheduler snapshots,
independent references, inputs and completed CPU/phase histories remain intact.
An earlier paired four-to-one-tap coefficient ledger stays nested verbatim.
The new paired protocol ledger binds both source/target identities and each
checked CPU/phase prefix, position, clock, input count, cursor and button mask.

An existing paired controller explicitly changes only its two current model
identities. Its complete original controller remains in the ledger. Action
history, actual application clocks, pending deadlines and later completion
are validated against that retained source binding. The legacy coefficient
parent is admitted through a read-only metadata view; no CPU array is changed
or used for execution by this view. Both ledgers and both destination bank
identities are checked before either peer is restored. Ordinary cross-model
restoration is still forbidden. This paired contract does not relax the
single-machine adapter's refusal to migrate an existing controller.

Eighteen new cases pass across scoped runs. Eight active-cable continuations
cover both bus profiles, serial/parallel arithmetic dispatch and direct
one-tap versus genuine four-tap ancestry. Every future CPU/access/input/phase,
host/cable/scheduler and completed-peer recurrent bit agrees; eight serial
edges exchange A5/3C. Fresh safe snapshots retain a partial peer instruction
and pending controller. Other cases check no CPU execution during conversion,
immutable CLI inputs, private output permissions, completion of a retained
deadline and 17 damage variants per bus profile rejecting before either peer
restore. Thirty-three existing coefficient/controller/checked-linked cases
also pass in 183.15 s. These are functional checks, not timing benchmarks.

The private CLI verifies a separately saved existing packet bank before
publishing a fresh numeric snapshot and report outside Git:

```sh
python -m qwengameboy.packet_state_linked \
  --source-weights checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --source-state "$PRIVATE/paired-quiescent.safetensors" \
  --packet-weights checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --output-state "$PRIVATE/paired-packet.safetensors" \
  --private-report "$PRIVATE/paired-packet.json"
```

`linked_proof --stop-at-quiescent` can seek the first eligible boundary within
its explicit record budget using the unchanged actual CPU/reference/controller
route. It neither forces alignment nor supplies reference CPU state to the
compiled runtime. Budget exhaustion or a completed script may leave an
ineligible source; conversion then rejects. Existing commercial jobs are
unchanged. A commercial future differential qualification remains necessary
before adopting this protocol for their continuation.

`packet_state_linked_proof` reproduces a separate full-memory differential
qualification. It restores an immutable checked token source, seeks a genuine
quiescent boundary through independently checked execution, projects both
CPUs and verifies an existing saved packet bank. Both future physical streams
are independently CPU/access checked and compared at every completion, input,
phase, scheduler/cable transition and controller update. Complete host/reference
state and all active recurrent bits agree at three shared quiescent gates.
A numeric safe snapshot is loaded with a fresh packet bank before at least
eight more checked tail records; the report retains exact actual counts.
No numeric-forward replay is enabled. It writes only a private continuation
and proof report and checks the immutable input hashes again at completion.
Functional timings include both streams and comparisons under contention;
physical-forward counts are separated from the historical model positions.
Two original-homebrew helper cases pass in57.94 s. A further31.85 s case
checks its stage receipts, physical-forward accounting and private output guard.

```sh
python -m qwengameboy.packet_state_linked_proof \
  --manifest "$PRIVATE/verified.json" \
  --left-name pokered.gbc --right-name pokered.gbc \
  --source-weights checkpoints/dmg-1m-phased-ram-one-tap.safetensors \
  --source-state "$PRIVATE/paired-one-tap-qualified.safetensors" \
  --packet-weights checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --work "$PRIVATE/paired-packet-proof" --records 4096 --seek-records 4096
```

## Verified private paired continuation

At `bb86ee2`, the immutable prepared Cable Club continuation passes the actual
full-memory proof. The one-tap source has2,028,198/1,978,396 checked peer records
and is already at a shared quiescent boundary. Its earlier four-tap ancestry
and pending 58-action controller remain intact. Neither CPU executes during
projection; the intermediate controller identities and all historical prefixes
remain disclosed. Both physical streams independently check4,096 new records,
then eight further records after fresh saved-bank/snapshot loading. Final
counts are2,030,968/1,979,730 at T=12,293,176. The cable remains at24 edges;
this window establishes no newly completed byte, pixel or trade gate.

Every new CPU/access/input/phase/scheduler/cable/controller result agrees.
Complete final host/reference state and all active recurrent bits agree at the
projection, continuation and fresh-tail gates. Exact same-model CPU histories,
positions and buffers survive the fresh packet reload. All35 recorded source
hashes match the published implementation. The source snapshot SHA-256 is
`669643e39de8016cb80d769ea2faab344de6ef363f30f0eb00be1a677644f9d4`;
the private continuation is
`16968abfde031d27f16889ce00312cc226979193cd928c1dec000e6aee175c0c`;
the proof report is
`764577096d46615d04ced70fd631597e410af9e3c11ee0f0f3b16747179b762c`.

Physical forwards for the same4,096-record interval are159,650 token versus
32,674 packet (79.533981% fewer), with no numeric-forward replay. Source restore
and preparation take29.010968 s wall/27.223212 s CPU; projection and target
setup take312.910364/288.558038 s. The differential continuation takes
175.563254/167.665101 s, including both physical streams, references and
comparisons under local contention. These are functional-proof costs, not an
isolated speedup. Whole-process peak RSS is17,947,475,968 bytes, including both
CPU pairs, fresh loading and complete retained histories. Existing serial and
parallel commercial workers retain their current progress; adopting a later
safe source must not roll either back to this older qualification prefix.

The separate immutable no-input boot source also passes projection without
execution at `bb86ee2`:18,140,310 checked records, position677,676,588,
T=79,725,720 and host frame1118. Its12,604,800-record four-tap ancestor and
111,614,265 canonical phase tokens remain attributed to their actual models.
All seven conversion source hashes match the published implementation. Source,
projected state and private report SHA-256 values are respectively
`efa130a46d66ac5d1e6d6b7883c39a3f92ed2e2c83fe6247fc6095db22f2656d`,
`dadb3083ae73e94f801279709f8a90ea4b83e6155cea0e2f825183b1939f3ed9`,
`85e3d57b5263d009ae98288ccf17f910e08f3e5814772a5cd754e154c731b784`.
This preserves the uninterrupted compiled post-firmware lineage; conversion
alone establishes no title or new pixel gate and the original boot process
continues unchanged.


## Checked script migration

`controlled_state` projects an original checked four-tap field-token script
through a zero-execution one-tap intermediate into the canonical one-tap
packet bank. Projection executes neither CPU and leaves host, reference,
input and historical trace state unchanged. Completed action records retain
their original model bindings verbatim. Only the current script and pending
action receive the destination identity; pending frame deadlines and counted
instructions remain intact. The explicit controller lineage stores all three
identities, both projection receipts, the original controller and checked
CPU/phase prefix hashes. Ordinary cross-model restoration remains forbidden.

Admission checks the original controller against its original boundary and
requires every later instruction and completed action to match the active
packet lineage. Invalid receipts, historical bindings, pending deadlines and
instruction accounting reject before machine restore. Fresh safe snapshots
retain this contract. Appending later actions is supported. Combined-model
restoration currently rejects this script ledger explicitly; it cannot omit
or silently reattribute the history.

Ten new original-homebrew cases cover both bus profiles, actual future CPU/
access/reference comparisons, full recurrent bits, pending and completed
controllers, fresh disk continuation, immutable conversion inputs, no CPU
execution during projection and17 damaged-ledger variants per profile.
Scoped runtimes are44.03,47.87 and37.78 s. Existing action/frame cases pass
12/12 in130.85 s, combined-lineage cases14/14 in60.12 s, and boot/protocol/
frame compatibility cases75 passed/one skipped in204.23 s. Two further actual
full-frame C replay/export cases pass in80.32 s: original and migrated script.
Every final pixel agrees; the exported receipt binds the mixed historical
model lineage to the checked state and independent comparison. These are
original-homebrew tests, without a new commercial battle or title claim.

```sh
python -m qwengameboy.controlled_state \
  --source-weights checkpoints/dmg-1m-phased-ram.safetensors \
  --source-state "$PRIVATE/immutable-script-source.safetensors" \
  --packet-weights checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --output-state "$PRIVATE/script-packet-initial.safetensors" \
  --private-report "$PRIVATE/script-packet-projection.json"
```

Choose fresh private outputs. The CLI verifies the existing packet bank
against the derived coefficients and checks immutable input and implementation
hashes. Conversion alone does not qualify future commercial execution.


### Physical script continuation proof

`controlled_state_proof` checks both physical CPU streams against independent
SM83/access references, compares complete retained non-CPU machine/reference
state, exact canonical CPU/phase arrays and all active recurrent bits at three
quiescent gates. Its controller comparison preserves real snapshots and ignores
only protocol-specific model identities/positions in temporary comparison views.
A fresh packet-bank loader resumes the safe numeric snapshot for eight more
checked records. Projection and physical execution are separate commands.
The target's admitted ledger must retain the exact original source controller.
No numeric-forward replay is enabled. Four original-homebrew cases pass across
both bus profiles in32.82 s, covering actual futures, fresh continuation,
physical counts, private safe output and rejection of changed deadlines.

```sh
python -m qwengameboy.controlled_state_proof \
  --source-weights checkpoints/dmg-1m-phased-ram.safetensors \
  --source-state "$PRIVATE/immutable-script-source.safetensors" \
  --packet-weights checkpoints/dmg-1m-phase-packet-one-tap.safetensors \
  --projected-state "$PRIVATE/script-packet-initial.safetensors" \
  --manifest "$PRIVATE/verified.json" --name pokered.gbc \
  --work "$PRIVATE/script-packet-proof" --records 4096
```

Choose a fresh private work directory. The report separates cached loading,
restore and initial comparison from each stream's physical continuation.
Functional wall/CPU samples include independent checking and full-history report
hashing under contention; they establish no isolated speedup or game FPS.
Input and implementation hashes are checked before and after execution. Future
commercial qualification must retain its own exact checked counts and scope.


## Verified full-memory script and uninterrupted boundary

At `4fffbff`, both physical four-tap token and one-tap packet CPUs independently
check4,096 new records and eight fresh-loader records from the immutable
9,608,066-record battle prefix. All future CPU/access checks, canonical trace
arrays, inputs, full host/reference state and active recurrent bits agree at
three quiescent gates. All31 recorded implementation hashes match that published
checkpoint. The saved continuation has9,612,162 records; the fresh checked tail
reaches9,612,170 at T=50,742,512. Frame723 and controller index90/114 remain
unchanged. This particular window stays in HALT; it proves no new completed
frame, action, wake or full battle. Historical action bindings remain intact.

The same4,096-record interval uses151,552 versus24,576 physical forwards,
without numeric replay. Cached packet-bank loading, both restores and initial
comparison take309.976880 s wall/293.686617 s CPU; imports, preliminary snapshot
verification and source-bank loading are excluded. Source physical continuation
takes135.266239/129.263706 s, packet23.160007/22.211255 s. These contended
functional samples include independent checking and complete-history report
hashing; they establish no isolated commercial speedup or FPS. Private proof
and saved continuation SHA-256 values are respectively
`9038745ab6dcdbbe2a32a314ea7dc01248610247630f98db645b353f45de8efc`,
`d1df71c7f37423ffc8d6982259906014489b1b27a05243fedb1ed86f2923233c`.

Separately preserved uninterrupted field-token and packet boot snapshots align
at18,402,454 checked retirements, T=81,019,492 and frame1131. Their complete
independent CPU/access state, exact canonical CPU/phase arrays, inputs, full host
and other non-CPU machine state agree. Every bit in all3,252 active recurrent
heads agrees, not just selected guest registers. Protocol scratch histories,
physical positions, HALT delivery adapters and reuse counters remain distinct.
The comparison executes neither CPU and changes neither running worker.
Its eight recorded checker source hashes match `4fffbff`. It establishes
neither a new independent pixel/title gate nor old/new timing equivalence.

The token and packet snapshot SHA-256 values are respectively
`ced035c0fdadaa34a1796f6f056b7b6e7b38ab6639a17a3b1f0194de659bbee1`,
`0a9c63ab52c9bed3e72f298b840707f788758b548cf1e84663a85f1d051f9d44`;
the private comparison report is
`b008d8ec2dc80763eb5332ad8f496cbc03358a65cfd2cabb0fdb3a6f462e56c2`.

The paired physical-proof CLI captures its execution commit and runtime hashes
before setup and qualification. It rejects changed implementation bytes or
cartridge-manifest bytes before writing the final proof receipt. The dependency
manifest includes exact packed event storage. Existing proof bodies and their
historical attribution remain unchanged.

## Latest completed cable prefix

A later completed parallel field-token run retains[2,536,368,2,510,609] checked
records/T=15,738,704/controller11 of58. All18 original execution-source hashes
match its declared`0fce040` checkpoint. An immutable source is migrated without
CPU/reference execution under`84f3e7a`, retaining deadline16,014,060, all actions
and history; both peers are already at genuine instruction boundaries. Existing
one-tap coefficients match the derived target coefficient for coefficient.

Actual paired token/packet qualification under`46770fc` then checks4,096 new
combined peer records per variant, plus eight records per variant after fresh
safe loading. Every CPU/access/input/phase/scheduler/cable/controller result,
complete host/reference state and all active recurrent bits agree at three
shared checked gates. Recurrent hashes change across the tested interval; this
is a continuation of the later game state. Numeric replay is disabled. All37
runtime hashes match the published execution checkpoint, captured before work.

Token forwards are[85,237,85,237] versus[21,749,21,749] for packets. These counts
establish neither isolated speedup nor game FPS. Source restore/preparation,
projection/target setup and the combined two-stream functional check take
7.846694,149.472702 and198.880916 wall seconds respectively; independent checks
are included. Whole-process peak RSS is10,574,053,376 bytes. Final checked
counts[2,538,420,2,512,661] share T=15,759,984. Cable edges stay24 and controller
index11; there is no new byte, commercial pixel or completed trade claim.

Private proof report SHA-256:
`1668a168beb365152902539a6e8d195001348aa2f36fecf4f6fe45bc4cb58859`.
The actual saved packet source precedes its fresh tail at[2,538,416,2,512,657],
with SHA-256 `ce3b2ab895266f8bf25ec8dc1ac0e08e1cdac02c14bb81899e97ba1cfdfe89b2`.
Onward checked execution resumes that saved source, preserving all58 actions,
with HALT-TIMA coalescing, exact atomic replay and lossless CPU/phase/event
storage. It does not roll back to the older qualified prefix. Other original
workers remain preserved; complete trade validation remains pending.

# Optional independent bit-level reference

`sameboy_reference.py` builds pinned SameBoy Core solely as a separate test
oracle. Production `Machine` and emitted executors do not import it. Sources
must exist locally and match every public Git blob in
`tests/oracles/sameboy-source.json`; execution never downloads dependencies.
The Expat notice is preserved in `tests/oracles/sameboy.LICENSE`.

Explicit optional acquisition and qualification:

```sh
low-data status
uv run python -m qwengameboy.sameboy_reference --acquire-sources \
  checkpoints/sameboy-reference/1506d8046b411bd61c10cfd23c7c5c694d16535d
uv run pytest tests/test_sameboy_reference.py -q
```

The 51 pinned files total 993,457 bytes. They remain in the ignored cache;
no firmware, commercial cartridge, save or generated library is distributed.
Compiler scratch uses a task-owned temporary directory. Debugger, cheats,
rewind and wall-clock timekeeping are disabled. The adapter selects DMG-B,
no border, and a grey palette. It declares deterministic post-firmware registers
and empty ordinary RAM, including wave RAM; no firmware executes and no game preparation or image
is installed. Battery input must have the exact cartridge RAM size and arrive
before the first guest run. The game loads and validates its own save.

The transport follows SameBoy's separate internal-clock start/end bit callbacks
and external-clock data-bit API. Two reference contexts remain isolated. The
caller steps the lower elapsed clock; `GB_run` returns **8 MHz clock units**.
Frame callback counts include LCD-off/artificial callbacks, so a count alone
does not prove a newly rendered visible frame. Memory inspection is the CPU
bus view, including access restrictions, rather than an unrestricted RAM dump.

Eight tests pass in 36.52 s: both clock orientations and one/two-byte sequences,
an original stripe frame/guest SRAM store, the hardware-derived rapid-toggle
probe and two actual emitted-peer comparisons. Those compiled peers still check
every scalar CPU/access result and the separate Peanut byte oracle; SameBoy
supplies neither CPU results nor serial inputs to them. Received bytes match
69/96 and 69-CC/96-11, with eight/sixteen SameBoy internal bit edges. The timer
probe independently records BC=`FFD9` through guest stores, agreeing with the
hardware observation and compiled start-of-M profile. The old end-of-M timer
mismatch remains disclosed. A separate battery-admission test passes in 4.06 s.

This qualifies selected homebrew bytes, pixels and timer observations. It does
not establish cycle-aligned SameBoy/compiled traces, serial divider phase,
dual-master behavior, commercial boot, prepared trade or an evolution clip.

The optional `frame()` method batches unchanged `GB_run` calls until one
callback or a strict caller-supplied run budget. A partial result retains the
exact CPU state and reports the consumed run calls. Connected peers reject
this method because both clocks need shared scheduling. Counts are run calls,
not a claim that each call is one retired instruction.

`advance_link()` batches both connected reference CPUs, always running the
lower elapsed 8 MHz clock until both reach the same absolute horizon or the
shared run budget expires. It retains partial state and reports each peer
separately. Buttons remain ordinary controller inputs. This avoids Python
per-instruction dispatch during reference preparation; production tensor
execution is unchanged. Both internal-clock orientations match manual shared
scheduling in complete bus views, pixels, clocks and run counts.

The horizon is `max(peer clocks) + interval`, shared by both CPUs. Independent
relative targets allowed instruction overshoot to accumulate across batches.
A skewed-attachment regression first failed with a 104-unit difference; it now
rejoins and retains less than one maximum instruction duration of skew across
100 batches. Instruction-level stepping still cannot establish exact cable
edge/subcycle ordering between two different CPU instructions.


A second original cartridge frame proof now covers guest-driven WRAM/HRAM/DMA,
OAM recurrent readback and all 23,040 visible pixels. Both actual emitted sampling
profiles match independently executed SameBoy pixels and the coordinate formula;
every compiled CPU record/access also passes its separate scalar checker.
Two cases pass in 33.21 s. See FRAME_PROOF.md for counts, hashes, declared entry,
full host interval and the explicit startup/collision timing limits.

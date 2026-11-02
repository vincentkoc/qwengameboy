# Local pretrained text-controller bridge

`player.py` keeps language context separate from emitted machine trace/cache.
The observation is a 20×18 grid of shade averages from the last completed screen,
its hash, frame counter and held buttons. Hidden CPU registers, cartridge RAM,
party data and instruction tokens are not exposed. This is text, not vision.

A language response must be exactly JSON, for example:

```json
{"buttons":["RIGHT"],"frames":1}
```

Only the eight named Game Boy buttons and integer frame durations 1–60 are
accepted. No commands, arbitrary memory writes or CPU results are accepted.
`Machine.set_buttons()` emits explicit joypad/interrupt inputs and a wake token
for a new press. The compiled CPU performs the subsequent JOYP load and program
logic. The frame runner advances only generated instruction cycles, with a
bounded instruction budget; an LCD-off or stalled guest returns a concrete error.

```python
from qwengameboy.player import LocalQwenPlayer, apply, observe

player = LocalQwenPlayer("checkpoints/qwen3.5-0.8b-player")
action = player.choose(observe(machine))
next_observation = apply(machine, action, instruction_budget=10000)
```

The adapter loads only an explicitly supplied local model with HF
`local_files_only=True` and `trust_remote_code=False`. No network or paid API is
used during play. Qwen3.5 multimodal checkpoints receive tokenized text only;
no image tensor is provided. Generated buttons enter the normal host controller
ABI, and never replace CPU tensor execution. This is an external text controller,
not pretrained language weights fused into the compiled circuit.

Public local-test checkpoint: Qwen/Qwen3.5-0.8B, revision
`2fc06364715b967f1860aea9cf38778875588b17`, Apache-2.0. Downloaded files and their
license stay under ignored `checkpoints/`; no learned weights are committed.
The strict parser, compiled JOYP read and STOP-wake path are unit-tested.
A successful controller smoke test must be reported separately from game play.

## Measured local pretrained smoke

Optional public-checkpoint acquisition (about 1.75 GB plus tokenizer files):

```sh
uv run hf download Qwen/Qwen3.5-0.8B \
  --revision 2fc06364715b967f1860aea9cf38778875588b17 \
  --local-dir checkpoints/qwen3.5-0.8b-player
```

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python -m qwengameboy.playerproof \
  checkpoints/qwen3.5-0.8b-player --threads 4
```

The bounded original guest selects direction keys, enters STOP, reads JOYP after
wake, masks its low nibble, stores it in WRAM and stops. The language task
explicitly asks for only RIGHT for one frame. With a text observation of the
blank LCD, the pretrained model generated `{"buttons":["RIGHT"],"frames":1}`.
The compiled guest then stored `14`; all seven instruction commits (203 generated
CPU tokens) match the independent scalar oracle. Trace SHA-256:
`3048132361b2834fed4e2f4e7fba0b70b045d14c0edab088d970313d39fe60c5`.

On the same Darwin arm64 environment, CPU bf16 / four Torch threads: model load
3.2645 s, language choice 26.8337 s, four post-button compiled instructions
0.16656 s. These are separate language and CPU costs, not a gameplay FPS result.
The LCD remains off; the requested one-frame duration is parsed but not executed
by this ABI-only smoke. The general `apply()` frame runner is a separate path.
No claim of autonomous strategy, vision or pretrained-weight fusion follows.

An earlier prompt produced `"frames":[1]`; the strict parser rejected it before
any button input. The current prompt gives an explicit JSON example. Invalid
responses still fail, with no coercion to an allowed action.

The runner verifies the 1,746,942,600-byte learned weight file's SHA-256 against
the official pinned repository's LFS metadata:
`04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696`.
It refuses a different weight file rather than mislabeling the report.

## Actual button-to-frame proof

The additional [private homebrew demo](DEMO.md) executes the requested frame
duration through emitted fetch/read/write phases and DMG I/O gates. The same
pinned pretrained model chose RIGHT/1, and the original guest computed a sprite
shift before drawing a full frame. All 2,994 CPU commits match independently;
C-rendered pixels and the coordinate formula also match. Language generation
25.1683 s and compiled button-to-frame execution 251.9097 s are separate costs.
This closes the LCD-off duration limit of the ABI smoke for this fixture; it
still proves an explicit controller task, not autonomous game strategy.

## Bounded action continuation

`apply()` raises `ActionIncomplete` when its instruction budget expires. Its
`.run` retains the original button mask and absolute frame deadline. Continue
with `run.advance(next_budget)`; `False` means more actual emitted instructions
are needed. Store `run.snapshot()` alongside the same `machine.snapshot()`, then
use `ActionRun.restore(machine, saved_action)` after restoring that machine.
Restore does not press the button again or extend the deadline. A position,
clock or button mismatch rejects continuation. A completed action does no more
work. This coordination metadata is not an execution checkpoint by itself.

The original late-frame fixture verifies a disk split, exact CPU/input/host
replay, no repeated wake, invalid-budget rejection before side effects and stale
continuation rejection. It is an API fixture, not a replacement for the full
frame proof.

Requalification with the exact-window runtime and peripheral schema 6 passes
the actual local pretrained button-to-frame test in 167.71 s. Setup costs:
language load 4.232706 s and compiled construction 4.641184 s. Language choice:
37.668393 s. Compiled pre-input / button-to-frame execution: 0.088781 /
117.506526 s. The model again chose RIGHT/1; all 2,994 CPU commits and 125,406
generated tokens match the independent reference, and the complete 70,224-T
frame matches both the C renderer and coordinate formula. CPU, phase and pixel
hashes remain unchanged. This overlaps a separate checked boot run; it is
functional evidence rather than a controlled speed comparison.

## Checked private cartridge continuation

The private cartridge runner can now obtain its action from the pinned local
player and check the subsequent CPU and bus phases independently:

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run python -m qwengameboy.bootproof \
  --manifest /private/path/provenance.json --name pokered.gbc \
  --checkpoint checkpoints/dmg-1m-phased-ram.safetensors \
  --resume /private/path/checked.safetensors \
  --save-state /private/path/action-checked.safetensors \
  --private-report /private/path/action-report.json \
  --instructions 20000 --save-every 2048 --idle-cache \
  --local-player checkpoints/qwen3.5-0.8b-player
```

The default task explicitly requests one A press for one frame. This is guided
controller qualification, not autonomous strategy. `--player-task` changes the
instruction; malformed model output rejects before applying buttons. The model
receives only `observe()`'s text shade grid, completed-frame count, screen hash
and held buttons. Its language context never receives CPU trace or hidden RAM.
Language selection leaves the virtual CPU clock and tensor position unchanged.
Load/choice costs, exact response and observation are recorded privately and
separately from CPU execution. Learned and compiled weights remain separate;
the optional fixed-point cache applies only to the standalone CPU circuit.

The action is applied once. If its instruction budget expires, the checked
snapshot retains the held button; continue to the report's absolute frame
deadline without requesting or applying another action. Boundary controller and
STOP wake inputs are independently checked. Controller-boundary, checked-action
and boot regression: six tests, 10.49 s. The actual private commercial guided
button-to-frame run is in progress; no outcome is claimed by this API gate.

The actual private guided cartridge run has since completed. The same pinned
model returns A/1 (CPU bf16, four threads): load 3.817158 s, selection 29.338200 s.
The next frame completes with 16,357 new independently checked instructions in
352.338955 s, separate compiled setup+restore 4.849020 s. Exact pixels and five
stable WRAM/HRAM markers match a separate C replay of the same frame actions.
The screen remains in the battle intro animation: this qualifies the language-
to-button-to-checked-frame path, with no attack or autonomous strategy claim.
All commercial observations, responses, hashes and snapshots remain private.

## Resumable checked button scripts

`bootproof --actions /private/path/actions.json` accepts an array of strict
button/frame objects, with the same 1..60-frame contract as a single action.
`prepared --actions` starts that script from a disclosed reference-prepared
condition. The script supplies ordinary buttons only; all subsequent CPU
records and bus accesses still execute through the emitted tensor machine and
are compared against the independent scalar CPU.

Each action has an absolute host completed-frame deadline. A checked snapshot
atomically retains the action list, completed deadlines, pending action,
instruction count, held buttons and model/clock/input binding. Continue with
`bootproof --resume /private/path/checked.safetensors --continue-actions`, keeping
the usual manifest, coefficient checkpoint, report and save arguments. Do not
pass the original action file again for an incomplete script. A plain resume
rejects before changing model state if it would discard this continuation.
After a completed script, `--actions` can explicitly start another.
To retain one comparison interval from the original prepared source, use
`bootproof --resume /private/path/checked.safetensors --actions /private/path/more.json --append-actions`.
This requires a finished, position-bound controller. It retains completed
deadlines and every CPU/phase/input record, then adds new ordinary actions;
the new combined plan must still contain at most 4,096 actions. Save/resume
continues with `--continue-actions`. No guest state or original frame clock
is reset. Independent completed-script replay then checks the combined plan.

A bounded budget does not complete an action or reapply its press. Guest STOP
is reported separately, even if the script has pending actions. An already
completed script does no further model or input work. New scripts are limited
to 4,096 actions; malformed entries reject before execution. This is a declared
controller, with no game-specific policy or hidden CPU interpreter.

Both emitted bus profiles pass an original held/released-joypad fixture. Each
CPU/access phase is checked; the guest stores EE for pressed RIGHT and EF for
release. Disk resume preserves every numeric history/recurrent bit, logical
position, CPU/phase trace and exactly one wake input. A pending release keeps
its original frame deadline and does not reach a later A press. The
beginning-of-M case also passes two separate CLI processes with serialized
coefficients and checked state (21.42 s including the fixture). Existing single
checked-action and both plain snapshot regressions pass as well.

These synthetic tests declare an initial line-153 PPU condition so the first
deadline is four T away; they do not claim a full new image. C reference action
durations use VBlank boundaries, whereas the compiled controller uses LY=0
boundaries and a prepared source's first tail is partial. Script support alone
does not establish cycle-aligned C button inputs, a full commercial turn or
autonomous pretrained play.

Completed scripts can use `frame_compare --completed-script` for separate C
pixel/marker checks and `frame_export` for a bound private export. The complete
plan must cover the prepared run. C VBlank and host LY=0 input deadlines remain
different; see [prepared comparisons](PREPARED_START.md#completed-checked-scripts).

## Checked memory observation stops

`bootproof --stop-memory /private/path/stop.json` can bound an existing button
plan using exact ordinary WRAM observations. For an original homebrew marker:

```json
{"version":1,"bytes":[[49152,42]],"stable_frames":1}
```

The runner compares the specified bytes in both the host mirror and independent
scalar bus after every fully checked instruction. A disagreement rejects.
Observations must remain equal while LCD is enabled, through the next complete
frame's start and the requested number of subsequent full frame boundaries.
The initial partial frame is excluded. Any different byte or disabled LCD resets
this stability interval. Conditions admit1–64 distinct C000–DFFF addresses,
byte values and1–120 stable frames; malformed conditions reject before execution.

A match reports `checked_memory_observation`, the exact condition, checked record,
clock and completed-frame boundary. It leaves an unfinished action's original
deadline, held button and completed-history bindings intact. Save and continue
with the normal `--continue-actions` route. Stability observation starts afresh
on each validation session; it is run-control metadata, not CPU state. The
private condition file's bytes are hash-bound and checked unchanged on exit.

This provides a stopping point for a separately supplied private menu predicate.
It does not establish pixel equality, C input-clock equivalence, a completed
script or gameplay success. Commercial observations and conditions stay private;
language-player observations keep their existing screen-only contract. Actual
emitted packet/HALT, independent scalar checking, disk continuation and a fresh
CLI process cover the stop and pending-deadline behavior.

## Independent bus-phase controller qualification

The full-frame controller proof now uses the shared independent PhaseBus
checker for every generated fetch, read, write and instruction duration in
both sampling profiles. It no longer applies all IO at one inferred final
phase. The local pinned Qwen again chooses RIGHT/1 through the text-only bridge;
all 2,994 records, 125,406 generated tokens and C-rendered pixels agree.
No numeric replay is used. The full display interval is 70,224 T.

| Sampling | Model load / choose (s) | Compiled setup / button-to-frame (s) | LCD enable / complete frame (T) |
|---|---|---|---|
| end-of-M | 5.502336 / 57.969430 | 5.893215 / 63.208419 | 592 / 70,816 |
| start-of-M | 4.711745 / 42.480989 | 5.198108 / 61.241008 | 588 / 70,812 |

The end-of-M case and both original C pixel cases pass in the first run; the
start-of-M case initially passes every CPU/access check but detects that its
LCD write precedes commit by four T. The runner now anchors display duration
to the actual emitted FF40 event. That failed case alone passes again in
117.93 s. Final instruction retirement is T=70,816 for both profiles, four T
after the start-of-M frame edge. No cycle is shortened to match a screenshot.

CPU trace SHA-256 for both:
`b6273b2b0dc2ddcefda0f5a3f1884ede66c5374f25dd105264d657445ea9d793`.
Frame SHA-256:
`ac6074d11ff11b47f8e6692f6a4fea483dc20d099ed979e5dc65eb29567127c9`.
Phase SHA-256 is respectively
`2127c13c3da509034bf46f380144a08e285ebd7d5dab6aa69314456d541b2367` and
`677b806db7d3314ac18d986306228d684959803849ff723f09b5c037b08022d5`.
These qualification timings overlap ongoing project proofs and are not an
isolated speed comparison. Language choice remains separate from compiled CPU
execution; the task is explicit, without vision, strategy or weight fusion.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
QWENGAMEBOY_PLAYER_MODEL=checkpoints/qwen3.5-0.8b-player \
uv run pytest -q -s tests/test_player_frame.py
```

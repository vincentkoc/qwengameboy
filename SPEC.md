# QwenGameBoy — native Game Boy CPU compiled into Qwen-compatible weights

## Status and authorization
Owner: Vincent K / GitHub vincentkoc. Project: qwengameboy. This is an implementation specification, not a claim that a prototype exists. The owner selected Pokémon and explicitly chose the direct/native-ish Game Boy compiler route instead of a Game Boy emulator running on Qwenputer's RISC-V CPU. He requested this spec in ~/.spec on vmb5, a dedicated empty tmux cockpit, a new PRIVATE GitHub repository vincentkoc/qwengameboy, and incremental pushes as work proceeds.

Work autonomously through the milestones below. Preserve other sessions, repositories and panes. Do not deploy anything, publish the repository publicly, purchase compute, change machine-wide configuration or rewrite remote history. No new approval is needed for ordinary code, scoped project dependencies, tests, commits and pushes to this private repository. Report material blockers without abandoning independent work.

## Product objective
Build a reusable Game Boy-to-neural-weights compiler project. Execute the Game Boy SM83 CPU directly as compiler-generated Qwen3.5-compatible layers using Gated DeltaNet recurrent state for addressable machine memory. Run unmodified original Game Boy software through the compiled circuit. Pokémon Red/Blue is the flagship demonstration, not a custom Pokémon-like battle game.

Long-term demonstration: two isolated compiled Game Boy instances trade Kadabra and produce the original game's Alakazam evolution. The host relays virtual serial cable bits/bytes and draws the screen. The Pokémon and trade state live in each instance's recurrent machine state. This is a transfer between recurrent states, not a rewrite of learned language-model parameters.

First deliverable is a verified standalone compiled core. Merging that core with pretrained Qwen's language layers, using Qwen as a player, and serial trading come later. A stock-compatible circuit checkpoint alone is not a pretrained language model playing Pokémon. Describe each stage precisely.

## Research starting points and attribution
- https://github.com/divagr18/qwenputer — q35 compiler / IR / primitives / emitter; direct compiled CHIP-8 and RV cores. MIT code; inspect exact file licenses. Modified pretrained Qwen weights have their own license.
- https://github.com/dbreunig/nesformer — analogous direct 6502 circuit, checkpoint writer, sparse numpy/numba executors, host PPU split and trace-driven validation. MIT with separate chipformer attribution. Reuse generic machinery where appropriate; the 6502 CPU is not the SM83.
- https://github.com/deltabeard/Peanut-GB — portable C Game Boy emulator and serial support, useful as a reference or host peripheral source. MIT. It documents compatibility limitations; not the sole correctness oracle.
- https://github.com/pret/pokered — disassembly/build and symbol/memory layout reference. Do not assume publication of disassembly grants permission to redistribute commercial ROMs or assets.
- Pan Docs, SM83 instruction documentation, and appropriately licensed Blargg/Mooneye tests: inspect provenance before use.
Pin upstream commits in a provenance document and preserve all required notices. Do not blindly copy entire repositories into ours. Record what was copied/adapted and why.

## Non-negotiable execution contract
1. No emulator-inside-RISC-V route for production execution. The compiled SM83 datapath executes instructions directly.
2. Maintain a clear separation among (a) independent reference emulator/oracle, (b) compiler IR evaluator, (c) actual emitted model weights/executor, and (d) host peripherals/UI.
3. Production CPU register updates, ALU results, branches, loads/stores, stack and bank selection must come from compiled layers, not a Python/C opcode interpreter hidden behind the executor. Host reference code may check but never supply generated CPU results.
4. Use exact arithmetic representations compatible with the emitter's bf16 requirements. Numerical drift, approximate argmax, unsafe quantization or inferred CPU state is not acceptable.
5. Authoritative guest CPU memory and cartridge bank registers belong in recurrent state. ROM is initialized once from a provided cartridge into recurrent read-only storage; avoid fetching the next instruction from a host ROM callback while claiming full in-model execution. Pokémon needs banked ROM substantially larger than stock Qwenputer's 128 KiB DROM and banked cartridge RAM beyond its 32 KiB total RAM. Design capacity rather than assuming a config value fixes it.
6. Graphics hardware may initially be a disclosed host-side PPU, following nesformer's split. Keep VRAM/OAM state placement explicit. Prefer in-model authoritative guest-addressable storage with a host render mirror driven solely by trace writes; document any staged exception. Host I/O answers and timed interrupt events must be visible trace inputs. Do not claim a complete Game Boy in weights while the PPU is external.
7. Host may provide controller events, deterministic peripheral timing, rendering, offline storage of full snapshots, and serial transport. It must not compute Pokémon battle logic, manipulate party data to force an outcome, or generate game frames independently of executed guest software.
8. No network dependency during deterministic CPU execution. No learned model output required to validate circuit correctness. No modified ROM shortcuts presented as unmodified execution.
9. Snapshots must include all relevant recurrent state, convolution history, trace/decoder phase, interrupt/peripheral state and mapper state. A seed or guest RAM dump alone is not a complete execution checkpoint.
10. Report actual wall-clock timing and tokens/instruction, tokens/frame, memory use, checkpoint sizes and machine/backend configuration. Speedups require measured evidence. Accelerated demo playback must be labeled.

## Machine architecture
Target original DMG Game Boy first; CGB, audio fidelity and extra mappers are later scope. Implement the actual SM83 instruction set, including CB-prefixed operations; do not call it a full Z80. Cover registers A/F/B/C/D/E/H/L, SP and PC, exact Z/N/H/C flags, 8/16-bit ALU, DAA, rotates/shifts, bit ops, conditional control flow, stack, signed SP arithmetic, memory indirect modes and execution from RAM/HRAM.

Specify token families and instruction-commit boundaries before emitting weights. Consider factoring common datapaths and specializing instruction classes. Draw a circuit dependency graph and publish capacity/layer estimates from the compiler, not guesses. Model legal architectural behavior for HALT/STOP, interrupt priority, IME, EI delay, RETI and the HALT bug; test undefined opcodes deliberately. Preserve machine-cycle timing needed by timers, DMA, graphics and serial.

Address map: 16 KiB fixed cartridge ROM window; 16 KiB banked ROM window; VRAM; external cartridge RAM; WRAM and echo mapping; OAM; unusable regions; I/O; HRAM; IE. Start mapper-less test ROMs. Implement and test the MBC3 banking needed by original Red/Blue before claiming Pokémon support. Treat bank-zero behavior, RAM enable, bank masks, save state and unavailable banks explicitly. RTC is not a reason to fake support; distinguish tested cartridges and features.

Declare a host/peripheral ABI for read responses, writes, cycle advance, interrupt injection, DMA and serial. Preserve deterministic ordering when events share a cycle. Implement only justified idle-loop skipping; prove same interrupts, reads, writes and frame outputs as a no-skip run.

## Milestones and acceptance gates
### M0 — project and reproducible plan
Private repo initialized; README, this SPEC.md, AGENTS.md, provenance and lightweight test setup. Record exact current environment, supported Python/toolchain and upstream commits. Keep private machine details and worker receipts OUT of the repository. Commit and push this coherent starting point immediately.

### M1 — reference semantics and trace contract
Independent SM83 reference, exact instruction semantics, trace/token schema, memory/mapper contract and deterministic fixtures. Prefer original tiny assembled test programs with explicit expected results plus licensed compliance suites. Unit coverage targets difficult CPU semantics, not implementation-mirroring tests. Verify instruction and cycle results against an independent oracle where practical. Commit/push passing increments; track uncovered instruction classes explicitly.

### M2 — direct compiled CPU proof
Compile a minimal real instruction subset into actual Qwen-compatible weights and free-run a nontrivial program. Compare exact emitted instruction results, registers, flags and writes to the reference; inspect the executor to establish there is no CPU-emulator bypass. Verify a small emitted checkpoint with stock supported Hugging Face model loading/inference as a fidelity gate, even if the optimized backend runs most long tests. Publish a baseline capacity/speed report before expanding the ISA. Advance incrementally to complete documented SM83 support, not a monolithic untested build.

### M3 — banked memory and peripherals
Expand guest memory layout and layer/head allocation. Pass bank-switch/load/store tests, RAM execution, interrupt/timer/HALT tests and relevant DMA/PPU integration tests. A deterministic test ROM should draw an expected frame driven by compiled CPU execution; compare trace and frame hash against independent reference/peripheral implementation.

### M4 — real Pokémon boot and bounded battle
Use a lawfully available owner-supplied ROM/save only if present in explicitly relevant known locations; do not crawl private home directories or download ROMs from random sites. If missing, continue all CPU/homebrew work and report that commercial-game validation awaits the owner's ROM. Never commit ROMs, extracted commercial assets or saves containing them. The owner-authorized contextual README screenshot is the only presentation exception; it is not legal clearance. See `docs/RIGHTS.md`. Record ROM hash/version privately. Run a reproducible boot segment and then a short battle from a disclosed prepared save. Verify CPU/peripheral traces, game-state checks and rendered frames against reference on the same inputs. A displayed screenshot without provenance is insufficient.

### M5 — evolution and serial trade
First prove a normal single-instance evolution. Then verify serial primitives and link timing with small test ROMs. Connect two isolated model instances with a host-only transport relay; compare both sides to reference. Trade Kadabra and reproduce authentic Alakazam evolution. No data edits to force completion. Save replay recipe, counters and validation report; deliver an honestly labeled clip.

### M6 — language-model integration and presentation
Integrate with pretrained Qwen only after the circuit works. Have the language model consume explicit observable game state and issue button actions through a documented bridge. Keep its language context separate from machine trace tokens as needed. Do not claim vision if it receives a text observation. Produce a concise architecture explanation, reproducible demo, performance/provenance report and short caption draft. Do not publish to X or make the repository public without further instruction.

## Work and push policy
Use one integration owner and a clean main branch for this new project. Work in scoped branches/worktrees when parallel development warrants it; helpers must not compete to push. Push each coherent, tested milestone to origin regularly, including useful partial milestones with clearly documented gaps. Never force-push, commit secrets, vendor personal configuration, upload commercial ROMs, or manufacture passing results. Do not wait for project completion before the first push. Maintain STATUS.md and a compact next-step/checkpoint record after meaningful progress, including exact HEAD, tests run, current limitations and next gate.

Use project-scoped dependency environments and preserve unrelated processes, installed tooling, tmux panes and repositories. Start with existing compute; no paid GPUs/services or fleet-wide changes without owner scope. Use bounded benchmarks that establish useful facts rather than unbounded overnight inference before profiling. If the direct-memory design exceeds practical capacity, report measurements and propose alternatives; do not silently switch to host-emulated CPU or streamed instruction fetch.

## Handoff and durability
The canonical human-readable specification is in vmb5's existing ~/.spec location; a sanitized copy is committed as SPEC.md. Machine-local task directory, acceptance/progress receipt, launch PID/pane ID and origin chat routing stay outside the repository. The launched worker must read this spec and repository/ancestor instructions, record acceptance, begin M0/M1 and push incremental work. The initiating agent verifies startup and a real pushed commit; that is a handoff, not project completion.

# QwenGameBoy contributor instructions

Read SPEC.md and STATUS.md first. The owner has authorized autonomous implementation, project-scoped tests/dependencies, commits and incremental pushes to this PRIVATE repository. Do not publish to X or change visibility.

## Working contract
- Implement direct SM83 execution in Qwen-compatible compiled weights, not an emulator inside RISC-V.
- Keep reference, IR evaluation and actual emitted-weight execution separately labeled.
- The first CPU proof must free-run actual compiled weights and match an independent reference.
- External PPU/rendering is acceptable initially but must be disclosed.
- Do not commit commercial ROMs, boot ROMs, extracted game assets, saves, credentials, machine-local receipts or generated model checkpoints.
- Retain only the owner-authorized contextual screenshot at `docs/images/battle-frame.png`. Do not add other third-party game media without explicit approval. This exception is not legal clearance. Follow `docs/RIGHTS.md`.
- Pin upstream commits and preserve licenses before adapting code.
- Use one integration owner; helpers may research or use independent branches but never race pushes.
- Keep STATUS.md current with tests, real limitations and next gate. Do not claim unimplemented stages work.
- Commit small coherent, tested increments. Do not wait for the whole project to push. Never force push.
- Publish each checkpoint using `git publish-checkpoint`. This project-local alias invokes an existing trusted publisher without copying credentials. It accepts no arguments and verifies the GitHub SHA. If it fails, retain the commit, report the concrete blocker and continue independent implementation; do not dump credentials or repair system authentication.
- Stay within this new project. Preserve other tmux windows and workspaces.

## Initial gates
M1: tested independent SM83 reference and explicit trace/token contract.
M2: minimal real emitted-weight instruction subset, differential proof, bounded performance report.
Then expand ISA, memory banking and deterministic peripheral integration per SPEC.md.

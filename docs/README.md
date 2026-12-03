# Documentation

Start with the guide that matches your task.

| I want to | Read |
|---|---|
| Understand the design and its rules | [Architecture](ARCHITECTURE.md) |
| Install, run a first check, compile a CPU and run a cartridge | [Getting started](GETTING_STARTED.md) |
| Let Qwen choose buttons, or use the combined model | [Qwen controller and combined model](QWEN.md) |
| See what is checked, what results hold and where they stop | [Verification](VERIFICATION.md) |
| Run the link cable or the trade | [Link cable and trading](VERIFICATION.md#link-cable-and-trading) |
| Make runs faster without changing results, or measure them | [Performance](PERFORMANCE.md) |
| Look up token formats, bus phases, DMG I/O or host profiles | [Reference](REFERENCE.md) |
| Share files, images or model exports | [Rights and distribution](RIGHTS.md) |
| Change the code or docs | [CONTRIBUTING.md](../CONTRIBUTING.md) |

Also in the repository:

- [README](../README.md): overview, the gameplay replay and the limits.
- [PROVENANCE.md](../PROVENANCE.md): pinned upstream sources and adaptations.
- [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md): third-party licences and
  notices.
- [Apache-2.0 text for Qwen](licenses/Qwen-Apache-2.0.txt).
- [MERGED_MODEL.md](MERGED_MODEL.md): a short pointer kept for exported replay
  pages that cite its path.

## Scope in one paragraph

The compiled CPU runs SM83 code in emitted weights. The host owns the PPU, timers,
DMA, joypad and serial port. Qwen is a separate, frozen text model that can choose
buttons. The combined model is a custom routed runtime and not a stock Hugging
Face checkpoint. Independent references check results and never supply them.
The Pokémon title screen ran uninterrupted from the declared post-firmware entry. The battle and
trade results start from prepared states and use scripted buttons. No result
shows autonomous play, boot-ROM execution or general hardware compatibility.

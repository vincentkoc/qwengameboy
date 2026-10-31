# QwenGameBoy

A native SM83 Game Boy CPU compiled into Qwen-compatible neural weights.

**Status: specification/bootstrap only. No working CPU or Pokémon demo yet.**

The goal is exact guest execution in compiled model layers, not a Game Boy emulator hosted inside a virtual RISC-V CPU. See [SPEC.md](SPEC.md) for architecture, acceptance gates and the disclosed host PPU boundary.

First target: a small real emitted-weight CPU program checked against an independent reference. Pokémon and two-instance trading are later milestones.

Commercial ROMs and assets are not included.

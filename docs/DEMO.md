# Reproducible private homebrew demo

The standalone SM83 circuit runs in actual emitted Qwen3.5-compatible weights.
A separate local pretrained Qwen text controller chooses buttons. The host
advances peripherals and renders a mirror of recurrent VRAM/OAM. It supplies
neither CPU results nor guest program logic.

```mermaid
flowchart LR
    Screen[Completed screen shade grid] --> Player[Local pretrained Qwen]
    Player -->|strict button JSON| Host[Controller and peripheral ABI]
    Host -->|timestamped visible inputs| CPU[Emitted SM83 weights and recurrent memory]
    CPU -->|generated bus phases and writes| Host
    Host -->|disclosed host PPU| Screen
    CPU -. checked only .-> Ref[Independent scalar CPU oracle]
```

The original homebrew selects direction buttons and enters STOP. The explicit
controller task requests RIGHT for one frame. After the button edge wakes it,
the guest reads JOYP, computes a sprite position, writes its original striped
tile and OAM, enables the LCD, and runs through a complete 70,224-T-cycle frame.
RIGHT places the sprite at screen X=8; no press would leave it at X=0. Neither
the controller adapter nor the host sets the coordinate directly.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
QWENGAMEBOY_PLAYER_MODEL=checkpoints/qwen3.5-0.8b-player \
uv run pytest -q -s tests/test_player_frame.py
```

The optional checkpoint and acquisition pin are in [PLAYER.md](PLAYER.md).
Without an explicit local checkpoint, the pretrained integration test skips;
the two independent C-renderer branch checks still run. The proof verifies the
learned weight hash before loading, compares every emitted CPU commit against
the independent scalar reference, and checks the completed frame against both
an explicit coordinate formula and the pinned Peanut-GB C renderer. The C
renderer checks a stable frame with the same button held; it is not an oracle
for STOP wake, startup blanking or cycle timing. The scalar reference checks the
STOP/wake CPU path separately.

No model or ROM download occurs during this command. All guest instructions,
including the frame loop, execute through emitted fetch/read/write phases and
the DMG I/O profile. There is no idle skipping. Setup, language generation and
compiled CPU execution are timed separately. This small proof uses a declared
reduced memory circuit; the unchanged 1 MiB full-memory speed benchmark is
reported separately in [PERFORMANCE.md](PERFORMANCE.md).

This is an explicit controller-task and button-to-frame integration proof.
It establishes neither autonomous game strategy nor vision, pretrained-weight
fusion, commercial compatibility, or a Pokémon battle/trade. The host PPU has
progressive pixels and timing stalls; a complete tile-fetch FIFO, OAM corruption
and collision pixels remain unqualified. No accelerated playback is presented.

Private caption draft, for owner review only:

> A Game Boy SM83 CPU compiled into Qwen-compatible weights, with recurrent
> machine memory. A separate pretrained Qwen reads a text screen and chooses
> RIGHT; the emitted CPU wakes, reads the joypad and draws an original homebrew
> frame. Independent CPU and image checks accompany the run. The PPU is on the
> host; this is not a Pokémon demo or a vision/fused-model claim.

No public post or visibility change is authorized by this document.

## Measured run

Darwin arm64, CPU bf16 pretrained inference, four Torch threads, native emitted
CPU backend. Model load 3.348290 s; compiled setup 3.573857 s; three pre-input
instructions 0.208677 s; language choice 25.168347 s; button-to-frame compiled
execution 251.909703 s. The integration test passed in 287.01 s.

The run generated 125,406 tokens: 86,826 CPU-record tokens and 38,580 bus-phase
tokens, plus 23,805 explicit runtime input tokens. All 2,994 CPU commits match
exactly. LCD enabled at T=592 and the frame completed at T=70,816: 70,224 LCD
T-cycles, 122,892 generated tokens excluding guest initialization.

- CPU trace SHA-256: `b6273b2b0dc2ddcefda0f5a3f1884ede66c5374f25dd105264d657445ea9d793`
- Timestamped phase trace: `2127c13c3da509034bf46f380144a08e285ebd7d5dab6aa69314456d541b2367`
- Completed frame: `ac6074d11ff11b47f8e6692f6a4fea483dc20d099ed979e5dc65eb29567127c9`

Both independent C-renderer branch checks passed in 3.01 s. Only RIGHT was
executed in this pretrained full-frame run; no-press is a C-renderer comparison
case. This is separate from the earlier LCD-off controller ABI smoke.

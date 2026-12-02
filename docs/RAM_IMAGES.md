# Declared initial RAM images

`Machine(..., ram_image=mirror, eram_image=cartridge_ram)` accepts an explicit
64 KiB address mirror and a 32 KiB banked cartridge-RAM image **at construction
only**. The compiler records the layer/head slot of every RAM read replica, and
initialization writes the same ballast and data-bit columns that ordinary seed
tokens would, before any token is consumed. Afterwards, every CPU load, store
and mapper selection executes in weights. The mirror remains the disclosed host
PPU/DMA view, not a CPU read callback.

Rules:

- Both images are required together; capacity mismatches reject.
- IF/IE slots inherit the image unless overridden. Explicit `initial` and
  `memory` arguments take precedence.
- Only declared pages are loaded. ROM bytes in the mirror do not replace
  recurrent ROM initialization.
- Checkpoints emitted before RAM-slot metadata existed must be re-emitted to use
  this API. The metadata holds coordinates only and does not change coefficients.

An image is an **initial condition**, not an execution checkpoint. It lacks CPU
registers, convolution history, in-flight interrupts, timer/PPU/serial phase and
decoder state. Loading an SRAM save does not imply a boot or restore. Any
prepared-start validation must disclose its CPU/peripheral setup and source; see
[PREPARED_START.md](PREPARED_START.md).

An original fixture checks every row and bit of ordinary RAM and all four
cartridge banks against explicit seed tokens through a reloaded checkpoint. The
guest then reads the supplied banks, and image-provided IF/IE drive a real
interrupt. Never commit commercial RAM images, saves or snapshots.

# Declared initial RAM images

`Machine(..., ram_image=mirror, eram_image=cartridge_ram)` accepts an explicit
64 KiB address mirror and 32 KiB banked cartridge-RAM image **only during
construction**. The compiler records the emitted layer/head slots for every
RAM read replica. Initialization writes the same ballast and eight data-bit
columns as ordinary seed tokens, before any token is consumed. All subsequent
CPU loads, stores and mapper selection execute in weights. The mirror remains
the disclosed host PPU/DMA view, not a CPU read callback.

An image is an initial condition, not a complete execution checkpoint. It lacks
CPU registers, convolution history, interrupts in flight, timer/PPU/serial phase
and trace/decoder state. Loading an SRAM save does not imply boot or restore.
Prepared-start validation must also disclose its CPU/peripheral setup and
source provenance. No commercial prepared-start proof is claimed by this API.

Both images are required together; capacity errors reject. IF/IE register
slots inherit the image unless explicitly overridden. Ordinary `initial` and
`memory` constructor inputs still take precedence. Only declared pages become
available; ROM bytes in the mirror do not replace recurrent ROM initialization.
Older emitted checkpoints without RAM-slot metadata must be re-emitted for
this optional API; existing execution and full-snapshot restore remain valid.
The new metadata contains coordinates only, with no executable IR or opcode
semantics. It does not change numeric coefficients.

An original fixture checks every row/bit of ordinary RAM and all four cartridge
banks against explicit seed tokens, bit for bit, through a reloaded checkpoint
with no graph. The compiled guest then reads the supplied banks, and image-
provided IF/IE drive an actual interrupt. Wrong-capacity and missing-layout
cases reject without modifying recurrent state. Never commit commercial RAM,
saves or snapshots; private boot tools reject destinations inside Git.

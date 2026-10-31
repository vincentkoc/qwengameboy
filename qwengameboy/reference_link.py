"""Test-only paired C byte oracle; never a production CPU or bit-timing oracle."""

import ctypes as c
import subprocess
import tempfile
from pathlib import Path

from .bootproof import post_firmware


class ReferenceLink:
    """Two isolated pinned C CPUs, connected only through serial callbacks.

    This transport requires one internal and one external clock and no next
    transfer before both receivers finish. It does not establish edge timing,
    late-start partial bytes, HALT timing or commercial-trade compatibility.
    """

    def __init__(self, left, right):
        self._initialize((left, right))

    @classmethod
    def from_prepared(cls, left, right, *, allow_external_wait=False):
        """Borrow two independently prepared C probes without changing CPU state.

        Their owners must keep them open until this cable closes. Connection
        resets only this driver's elapsed counters, not either reference CPU.
        External waiting ports require explicit admission; this byte oracle
        does not establish their prior bit phase or silicon timing.
        """
        if left is right or not left.context or not right.context:
            raise ValueError("two open isolated prepared probes required")
        if type(allow_external_wait) is not bool:
            raise ValueError("external-wait admission must be explicit boolean")
        for probe in (left, right):
            sc = probe.initial_state()["memory"][0xFF02]
            if sc & 128 and (not allow_external_wait or sc & 1):
                raise ValueError(
                    "prepared connection requires idle serial ports or explicit external wait"
                )
        result = cls.__new__(cls)
        result._initialize(None, (left, right))
        return result

    def _initialize(self, programs, prepared=()):
        self.borrowed = tuple(prepared)
        self.frames = [0, 0]
        self.directory = tempfile.TemporaryDirectory(prefix="qgb-reference-link-")
        self.contexts, self.buffers = [], []
        self.clocks, self.instructions = [0, 0], [0, 0]
        self.lib = None
        self.closed = False
        self.failed = False
        try:
            source = Path(__file__).resolve().parents[1] / "tests/oracles/peanut_link.c"
            target = Path(self.directory.name) / "link.dylib"
            subprocess.run(
                ["cc", "-O2", "-shared", "-fPIC", str(source), "-o", str(target)],
                check=True,
                capture_output=True,
            )
            self.lib = c.CDLL(str(target))
            self.lib.cartridge_create.argtypes = [c.c_void_p, c.c_size_t, c.c_void_p]
            self.lib.cartridge_create.restype = c.c_void_p
            self.lib.cartridge_destroy.argtypes = [c.c_void_p]
            self.lib.cartridge_initial_state.argtypes = [c.c_void_p] * 3
            self.lib.reference_link_connect.argtypes = [c.c_void_p] * 2
            self.lib.reference_link_step.argtypes = [c.c_void_p] * 2
            self.lib.reference_link_step_frame.argtypes = [c.c_void_p] * 3
            self.lib.reference_link_buttons.argtypes = [c.c_void_p, c.c_uint8]
            self.lib.cartridge_pixels.argtypes = [c.c_void_p] * 2
            self.lib.reference_link_stats.argtypes = [c.c_void_p]
            io = bytearray(256)
            for address, value in post_firmware()[1].items():
                if address >= 0xFF00:
                    io[address - 0xFF00] = value
            io[15] = 1
            for data in programs or ():
                buffer = c.create_string_buffer(data)
                self.buffers.append(buffer)
                context = self.lib.cartridge_create(buffer, len(data), bytes(io))
                if not context:
                    raise ValueError("reference link rejected cartridge header")
                self.contexts.append(context)
            if prepared:
                self.contexts = [p.context for p in prepared]
            if self.lib.reference_link_connect(*self.contexts):
                raise RuntimeError("reference link connection failed")
        except BaseException:
            self.close()
            raise

    def stats(self):
        if self.closed:
            raise RuntimeError("reference link is closed")
        out = (c.c_uint32 * 3)()
        self.lib.reference_link_stats(out)
        return dict(zip(("exchanges", "error", "pending_mask"), out))

    def memory(self, peer):
        if self.closed:
            raise RuntimeError("reference link is closed")
        if type(peer) is not int or peer not in (0, 1):
            raise ValueError("reference peer must be 0 or 1")
        registers, memory = (c.c_uint32 * 20)(), (c.c_uint8 * 65536)()
        self.lib.cartridge_initial_state(self.contexts[peer], registers, memory)
        return bytes(memory)

    def buttons(self, peer, mask):
        """Ordinary reference-only joypad input, with no game-state writes."""
        if self.closed or self.failed:
            raise RuntimeError("reference link is closed or stopped")
        if (
            type(peer) is not int
            or peer not in (0, 1)
            or type(mask) is not int
            or not 0 <= mask <= 255
        ):
            raise ValueError("peer 0/1 and byte button mask required")
        self.lib.reference_link_buttons(self.contexts[peer], mask)

    def pixels(self, peer):
        if self.closed:
            raise RuntimeError("reference link is closed")
        if type(peer) is not int or peer not in (0, 1):
            raise ValueError("reference peer must be 0 or 1")
        out = (c.c_uint8 * (160 * 144))()
        self.lib.cartridge_pixels(self.contexts[peer], out)
        return bytes(out)

    def step(self):
        if self.closed:
            raise RuntimeError("reference link is closed")
        if self.failed:
            raise RuntimeError("reference link stopped after an unsupported transfer")
        peer = 0 if self.clocks[0] <= self.clocks[1] else 1
        out = (c.c_uint32 * 15)()
        frame = c.c_int()
        error = self.lib.reference_link_step_frame(self.contexts[peer], out, c.byref(frame))
        if error:
            self.failed = True
            raise RuntimeError(f"reference linked CPU limitation/error {error}")
        self.clocks[peer] += out[10]
        self.instructions[peer] += 1
        self.frames[peer] += frame.value
        error = self.stats()["error"]
        if error:
            self.failed = True
            detail = (
                "requires a single internal clock" if error == 2 else "cannot overlap transfers"
            )
            raise RuntimeError("reference byte callback transport " + detail)
        return peer, list(out)

    def close(self):
        if self.closed:
            return
        if self.lib is not None:
            self.lib.reference_link_disconnect()
            if not self.borrowed:
                for context in self.contexts:
                    self.lib.cartridge_destroy(context)
            self.contexts.clear()
        self.directory.cleanup()
        self.closed = True

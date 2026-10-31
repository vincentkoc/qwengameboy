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
            self.lib.reference_link_stats.argtypes = [c.c_void_p]
            io = bytearray(256)
            for address, value in post_firmware()[1].items():
                if address >= 0xFF00:
                    io[address - 0xFF00] = value
            io[15] = 1
            for data in (left, right):
                buffer = c.create_string_buffer(data)
                self.buffers.append(buffer)
                context = self.lib.cartridge_create(buffer, len(data), bytes(io))
                if not context:
                    raise ValueError("reference link rejected cartridge header")
                self.contexts.append(context)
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

    def step(self):
        if self.closed:
            raise RuntimeError("reference link is closed")
        if self.failed:
            raise RuntimeError("reference link stopped after an unsupported transfer")
        peer = 0 if self.clocks[0] <= self.clocks[1] else 1
        out = (c.c_uint32 * 15)()
        error = self.lib.reference_link_step(self.contexts[peer], out)
        if error:
            self.failed = True
            raise RuntimeError(f"reference linked CPU limitation/error {error}")
        self.clocks[peer] += out[10]
        self.instructions[peer] += 1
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
            for context in self.contexts:
                self.lib.cartridge_destroy(context)
            self.contexts.clear()
        self.directory.cleanup()
        self.closed = True

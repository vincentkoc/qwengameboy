"""Test-only pinned C checker for explicitly provided private cartridges.

It is not imported by any emitted-tensor backend or production Machine.
"""

import ctypes
import hashlib
import subprocess
import tempfile
from pathlib import Path

from . import core as k


class CartridgeOracle:
    def __init__(self, data, memory, *, source_dir=None, observe_frames=False):
        if type(observe_frames) is not bool:
            raise ValueError("observe_frames must be a boolean")
        self.directory = tempfile.TemporaryDirectory(prefix="qgb-cartridge-oracle-")
        self.context = None
        library = Path(self.directory.name) / "probe.dylib"
        source = (
            Path(source_dir)
            if source_dir
            else Path(__file__).resolve().parents[1] / "tests/oracles"
        )
        self.frame_observation = None
        flags = []
        if observe_frames:
            target = Path(self.directory.name) / "sources"
            target.mkdir()
            for name in ("peanut_gb.h", "peanut_cartridge.c", "peanut_prepare.c"):
                (target / name).write_bytes((source / name).read_bytes())
            header = (target / "peanut_gb.h").read_bytes()
            marker = b"gb->gb_frame = true;"
            if header.count(marker) != 2:
                self.directory.cleanup()
                raise ValueError("frame observation requires exactly two known C event sites")
            instrumented = header.replace(marker, marker + b" qgb_reference_frame_event(gb);")
            (target / "peanut_gb.h").write_bytes(instrumented)
            observer = Path(__file__).resolve().parents[1] / "tests/oracles/peanut_frame_events.c"
            self.frame_observation = {
                "original_header_sha256": hashlib.sha256(header).hexdigest(),
                "instrumented_header_sha256": hashlib.sha256(instrumented).hexdigest(),
                "observer_sha256": hashlib.sha256(observer.read_bytes()).hexdigest(),
                "hook_sites": 2,
                "scope": "read-only C LCD-on VBlank and synthetic LCD-off event counters",
            }
            flags = ["-I", str(target)]
            source = observer
        else:
            source = source / "peanut_prepare.c"
        subprocess.run(
            ["cc", "-O2", "-shared", "-fPIC", *flags, str(source), "-o", str(library)],
            check=True,
            capture_output=True,
        )
        self.library = ctypes.CDLL(str(library))
        self.library.cartridge_create.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
        self.library.cartridge_create.restype = ctypes.c_void_p
        self.library.cartridge_step.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.library.cartridge_clock.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.library.cartridge_frame.argtypes = [ctypes.c_void_p, ctypes.c_uint8, ctypes.c_void_p]
        self.library.cartridge_pixels.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.library.cartridge_ram.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.library.cartridge_initial_state.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        self.admission_observers = {}
        for name in ("ei_settled", "serial_never_connected"):
            observer = getattr(self.library, "cartridge_" + name, None)
            if observer is not None:
                observer.argtypes = [ctypes.c_void_p]
                observer.restype = ctypes.c_int
            self.admission_observers[name] = observer
        self.library.cartridge_destroy.argtypes = [ctypes.c_void_p]
        self.create = self.library.cartridge_create
        self.destroy = self.library.cartridge_destroy
        if observe_frames:
            self.create = self.library.cartridge_observed_create
            self.create.argtypes = self.library.cartridge_create.argtypes
            self.create.restype = ctypes.c_void_p
            self.destroy = self.library.cartridge_observed_destroy
            self.destroy.argtypes = [ctypes.c_void_p]
            self.library.cartridge_frame_events.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            self.library.cartridge_visible_vblank.argtypes = [
                ctypes.c_void_p,
                ctypes.c_uint8,
                ctypes.c_uint,
                ctypes.c_void_p,
            ]
        self.data = ctypes.create_string_buffer(data)
        io = bytearray(256)
        for address, value in memory.items():
            if address >= 0xFF00:
                io[address - 0xFF00] = value
        io[15] = 1
        self.context = self.create(self.data, len(data), bytes(io))
        if not self.context:
            raise ValueError("independent C oracle rejected cartridge header")
        self.checked = 0

    def step(self):
        out = (ctypes.c_uint32 * 15)()
        error = self.library.cartridge_step(self.context, out)
        if error:
            raise AssertionError(f"independent C cartridge error {error}")
        return list(out)

    def clock(self):
        out = (ctypes.c_uint32 * 3)()
        self.library.cartridge_clock(self.context, out)
        return dict(zip(("t_cycles", "ly", "dot"), out))

    def check(self, fields):
        out = self.step()
        expected = [fields[r] for r in (k.A, k.F, k.B, k.C, k.D, k.E, k.H, k.L)]
        expected += [
            fields[k.SPLO] + 256 * fields[k.SPHI],
            fields[k.PCLO] + 256 * fields[k.PCHI],
            fields[k.CYCLES],
            fields[k.IF] & 31,
            fields[k.IE] & 31,
            fields[k.ROMBANK],
            fields[k.RAMBANK],
        ]
        if list(out) != expected:
            raise AssertionError(
                f"C CPU/peripheral comparison differs at instruction {self.checked + 1}: "
                f"{list(out)} != {expected}; C clock {self.clock()}"
            )
        self.checked += 1

    def frame(self, buttons=0):
        """Unchecked reference-only advancement; never an emitted CPU backend."""
        if type(buttons) is not int or not 0 <= buttons <= 255:
            raise ValueError("button mask must be a byte")
        out = (ctypes.c_uint32 * 2)()
        error = self.library.cartridge_frame(self.context, buttons, out)
        if error:
            raise RuntimeError(f"independent C frame error {error}")
        pixels = (ctypes.c_uint8 * (160 * 144))()
        self.library.cartridge_pixels(self.context, pixels)
        return bytes(pixels), {"instructions": out[0], "t_cycles": out[1]}

    def ram_bytes(self):
        out = (ctypes.c_uint8 * 32768)()
        self.library.cartridge_ram(self.context, out)
        return bytes(out)

    def _observed_context(self):
        if self.frame_observation is None or not self.context:
            raise ValueError("requires an open frame-observed reference")

    def frame_events(self):
        self._observed_context()
        out = (ctypes.c_uint64 * 2)()
        error = self.library.cartridge_frame_events(self.context, out)
        if error:
            raise RuntimeError(f"independent C frame observation error {error}")
        return dict(zip(("on_vblanks", "off_ticks"), out))

    def visible_vblank(self, buttons=0, *, raw_callback_limit=1200):
        """Reference only; skip off ticks by event identity, never pixel matching."""
        self._observed_context()
        if type(buttons) is not int or not 0 <= buttons <= 255:
            raise ValueError("button mask must be a byte")
        if type(raw_callback_limit) is not int or not 1 <= raw_callback_limit <= 1200:
            raise ValueError("raw callback limit must be an integer in 1..1200")
        out = (ctypes.c_uint64 * 5)()
        error = self.library.cartridge_visible_vblank(
            self.context, buttons, raw_callback_limit, out
        )
        if error:
            raise RuntimeError(f"independent C visible VBlank error {error}")
        pixels = (ctypes.c_uint8 * (160 * 144))()
        self.library.cartridge_pixels(self.context, pixels)
        return bytes(pixels), dict(
            zip(("instructions", "t_cycles", "raw_callbacks", "on_vblanks", "off_ticks"), out)
        )

    def ei_settled(self):
        """Conservative reference-only admission check; never a CPU input."""
        return self._admission("ei_settled")

    def serial_never_connected(self):
        """No reference cable has ever been attached; not a bit-phase export."""
        return self._admission("serial_never_connected")

    def _admission(self, name):
        observer = self.admission_observers[name]
        if observer is None:
            raise ValueError(f"pinned C source predates the {name} admission observer")
        return bool(observer(self.context))

    def initial_state(self):
        """Read-only declared-start data, NOT a complete machine snapshot."""
        out = (ctypes.c_uint32 * 20)()
        memory = (ctypes.c_uint8 * 65536)()
        self.library.cartridge_initial_state(self.context, out, memory)
        registers = dict(zip((k.A, k.F, k.B, k.C, k.D, k.E, k.H, k.L), out[:8]))
        registers.update(
            {
                k.SPLO: out[8] & 255,
                k.SPHI: out[8] >> 8,
                k.PCLO: out[9] & 255,
                k.PCHI: out[9] >> 8,
                k.STATUS: out[10],
                k.ROMBANK: out[11],
                k.RAMBANK: out[12],
                k.RAMENABLE: out[13],
                k.IF: memory[0xFF0F],
                k.IE: memory[0xFFFF],
            }
        )
        return {
            "registers": registers,
            "memory": bytes(memory),
            "eram": self.ram_bytes(),
            "source_timing": dict(
                zip(
                    ("ly", "dot", "divider", "timer_counter", "serial_counter", "window_y_latch"),
                    out[14:],
                )
            ),
        }

    def close(self):
        if self.context:
            self.destroy(self.context)
            self.context = None
        self.directory.cleanup()

"""Optional independent SameBoy test oracle; never a tensor execution backend.

Sources must already be present locally and match the pinned public Git blobs.
No acquisition, firmware or game data is supplied during deterministic runs.
"""

import ctypes as c
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from .bootproof import post_firmware

REVISION = "1506d8046b411bd61c10cfd23c7c5c694d16535d"
ORACLES = Path(__file__).resolve().parents[1] / "tests/oracles"
_libraries = {}


def verify_sources(root):
    root = Path(root).resolve()
    manifest = json.loads((ORACLES / "sameboy-source.json").read_text())
    if manifest["revision"] != REVISION:
        raise ValueError("SameBoy source manifest revision mismatch")
    for name, expected in manifest["files"].items():
        data = (root / name).read_bytes()
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if len(data) != expected["bytes"] or blob != expected["git_blob_sha1"]:
            raise ValueError(f"SameBoy source blob mismatch: {name}")
    return root


def acquire_sources(root):
    """Explicit dependency acquisition, never called by an execution path."""
    import concurrent.futures
    import urllib.request

    root = Path(root)
    manifest = json.loads((ORACLES / "sameboy-source.json").read_text())
    if manifest["revision"] != REVISION:
        raise ValueError("SameBoy source manifest revision mismatch")

    def acquire(item):
        name, expected = item
        path = root / name
        if path.exists():
            data = path.read_bytes()
        else:
            url = f"https://raw.githubusercontent.com/LIJI32/SameBoy/{REVISION}/{name}"
            with urllib.request.urlopen(url, timeout=30) as response:
                data = response.read(expected["bytes"] + 1)
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if len(data) != expected["bytes"] or blob != expected["git_blob_sha1"]:
            raise ValueError(f"SameBoy source blob mismatch: {name}")
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(acquire, manifest["files"].items()))
    return verify_sources(root)


def library(root):
    root = verify_sources(root)
    if root not in _libraries:
        scratch = tempfile.TemporaryDirectory(prefix="qgb-sameboy-oracle-")
        target = Path(scratch.name) / "reference.dylib"
        excluded = {
            "cheat_search.c",
            "cheats.c",
            "debugger.c",
            "rewind.c",
            "sm83_disassembler.c",
            "symbol_hash.c",
        }
        sources = [
            root / name
            for name in json.loads((ORACLES / "sameboy-source.json").read_text())["files"]
            if name.startswith("Core/") and name.endswith(".c") and Path(name).name not in excluded
        ]
        command = [
            "cc",
            "-O2",
            "-std=gnu11",
            "-shared",
            "-fPIC",
            "-DGB_INTERNAL",
            "-DGB_DISABLE_DEBUGGER",
            "-DGB_DISABLE_CHEATS",
            "-DGB_DISABLE_CHEAT_SEARCH",
            "-DGB_DISABLE_REWIND",
            "-DGB_DISABLE_TIMEKEEPING",
            '-DGB_VERSION="pinned-reference"',
            "-I",
            str(root / "Core"),
            str(ORACLES / "sameboy_probe.c"),
            *map(str, sorted(sources)),
            "-lm",
            "-o",
            str(target),
        ]
        try:
            subprocess.run(command, check=True, capture_output=True)
            lib = c.CDLL(str(target))
            lib.qgb_sameboy_create.argtypes = [c.c_void_p, c.c_size_t, c.c_void_p]
            lib.qgb_sameboy_create.restype = c.c_void_p
            lib.qgb_sameboy_step.argtypes = [c.c_void_p]
            lib.qgb_sameboy_step.restype = c.c_uint
            lib.qgb_sameboy_writes_begin.argtypes = [c.c_void_p, c.c_uint]
            lib.qgb_sameboy_writes_begin.restype = c.c_int
            lib.qgb_sameboy_writes.argtypes = [c.c_void_p, c.c_uint, c.POINTER(c.c_uint64)]
            lib.qgb_sameboy_writes.restype = c.c_int
            for name in ("connect", "stats", "memory", "pixels"):
                getattr(lib, "qgb_sameboy_" + name).argtypes = [c.c_void_p] * 2
            lib.qgb_sameboy_cpu.argtypes = [c.c_void_p] * 2
            lib.qgb_sameboy_cpu.restype = None
            lib.qgb_sameboy_boundary.argtypes = [c.c_void_p, c.POINTER(c.c_uint32)]
            lib.qgb_sameboy_boundary.restype = None
            lib.qgb_sameboy_ram.argtypes = [c.c_void_p, c.c_uint32, c.c_void_p]
            lib.qgb_sameboy_ram.restype = c.c_int
            lib.qgb_sameboy_ram_image.argtypes = [c.c_void_p, c.c_void_p]
            lib.qgb_sameboy_ram_image.restype = c.c_int
            lib.qgb_sameboy_frame_events.argtypes = [c.c_void_p] * 2
            lib.qgb_sameboy_frame_events.restype = None
            lib.qgb_sameboy_dma.argtypes = [c.c_void_p] * 3
            lib.qgb_sameboy_dma.restype = None
            lib.qgb_sameboy_buttons.argtypes = [c.c_void_p, c.c_uint8]
            lib.qgb_sameboy_destroy.argtypes = [c.c_void_p]
            lib.qgb_sameboy_halted_ppu_trace.argtypes = [c.c_void_p, c.c_uint, c.c_void_p]
            lib.qgb_sameboy_halted_ppu_trace.restype = c.c_int
            lib.qgb_sameboy_halted_serial_trace.argtypes = [c.c_void_p, c.c_uint, c.c_void_p]
            lib.qgb_sameboy_halted_serial_trace.restype = c.c_int
            lib.qgb_sameboy_battery.argtypes = [c.c_void_p, c.c_void_p, c.c_size_t]
            lib.qgb_sameboy_frame.argtypes = [c.c_void_p, c.c_uint8, c.c_uint, c.POINTER(c.c_uint)]
            lib.qgb_sameboy_pair.argtypes = [
                c.c_void_p,
                c.c_void_p,
                c.c_uint64,
                c.c_uint,
                c.POINTER(c.c_uint64),
            ]
            lib.qgb_sameboy_ppu_begin.argtypes = [c.c_void_p, c.c_uint]
            lib.qgb_sameboy_ppu_seed.argtypes = [c.c_void_p, c.c_void_p]
            lib.qgb_sameboy_static_video.argtypes = [
                c.c_void_p,
                c.c_void_p,
                c.c_void_p,
                c.POINTER(c.c_uint64),
            ]
            lib.qgb_sameboy_static_video.restype = c.c_int
            lib.qgb_sameboy_ppu_advance.argtypes = [c.c_void_p, c.c_uint]
            lib.qgb_sameboy_ppu_write.argtypes = [c.c_void_p, c.c_uint16, c.c_uint8]
            lib.qgb_sameboy_ppu_stat_write.argtypes = [c.c_void_p, c.c_uint8]
            lib.qgb_sameboy_ppu_position.argtypes = [c.c_void_p, c.POINTER(c.c_uint16)]
            lib.qgb_sameboy_ppu_signals.argtypes = [c.c_void_p, c.POINTER(c.c_uint8)]
            lib.qgb_sameboy_ppu_object.argtypes = [c.c_void_p, c.POINTER(c.c_uint16)]
            lib.qgb_sameboy_ppu_window.argtypes = [c.c_void_p, c.POINTER(c.c_uint16)]
            lib.qgb_sameboy_ppu_frame.argtypes = [
                c.c_void_p,
                c.c_uint,
                c.POINTER(c.c_uint64),
                c.c_void_p,
            ]
        except BaseException:
            scratch.cleanup()
            raise
        _libraries[root] = lib, scratch
    return _libraries[root][0]


class SameBoyReference:
    """DMG-B oracle with explicit post-firmware entry and optional per-bit cable.

    GB_run reports 8 MHz clock units. Frame callbacks include LCD-off/artificial
    intervals; callers must distinguish a stable visible image from startup.
    This adapter installs no prepared CPU/RAM, firmware image or reference pixels.
    """

    def __init__(self, data, sources):
        self.lib = library(sources)
        self.context, self.peer = None, None
        self.run_calls = 0
        self.write_capacity = 0
        self.buffer = c.create_string_buffer(data)
        io = bytearray(256)
        for address, value in post_firmware()[1].items():
            if address >= 0xFF00:
                io[address - 0xFF00] = value
        self.context = self.lib.qgb_sameboy_create(self.buffer, len(data), bytes(io))
        if not self.context:
            raise MemoryError("SameBoy oracle allocation failed")

    def check_open(self):
        if not self.context:
            raise RuntimeError("SameBoy reference is closed")

    def connect(self, other):
        self.check_open()
        other.check_open()
        if self is other or self.lib is not other.lib or self.peer or other.peer:
            raise ValueError("two isolated, unconnected SameBoy references required")
        self.lib.qgb_sameboy_connect(self.context, other.context)
        self.peer, other.peer = other, self

    def step(self):
        self.check_open()
        cycles = self.lib.qgb_sameboy_step(self.context)
        if not cycles:
            raise RuntimeError("SameBoy reference did not advance")
        self.run_calls += 1
        return cycles

    def stats(self):
        self.check_open()
        out = (c.c_uint64 * 3)()
        self.lib.qgb_sameboy_stats(self.context, out)
        return dict(zip(("clock_8mhz", "frame_callbacks", "internal_bit_edges"), out))

    def begin_write_trace(self, *, capacity=4096):
        """Bounded read-only CPU write observer, enabled before any execution.

        Events include blocked attempts and upstream transient register writes.
        Clocks are actual callback clocks in 8 MHz units, without phase fitting.
        This observer cannot be enabled in the separate CPU-disabled PPU mode.
        """
        self.check_open()
        if type(capacity) is not int or not 1 <= capacity <= 65536:
            raise ValueError("write trace capacity must be 1..65536")
        if self.lib.qgb_sameboy_writes_begin(self.context, capacity):
            raise ValueError("write trace requires CPU mode before execution, enabled once")
        self.write_capacity = capacity

    def write_trace(self):
        """Copy recorded attempts without advancing clocks or touching the bus."""
        self.check_open()
        if not self.write_capacity:
            raise ValueError("write trace has not been enabled")
        out = (c.c_uint64 * (3 * self.write_capacity))()
        count = self.lib.qgb_sameboy_writes(self.context, self.write_capacity, out)
        if count < 0:
            raise ValueError("write trace overflow or invalid observer state")
        return [
            dict(zip(("clock_8mhz", "address", "value"), out[i * 3 : i * 3 + 3], strict=True))
            for i in range(count)
        ]

    def memory(self):
        """Read-only CPU bus view, not an unrestricted physical RAM snapshot."""
        self.check_open()
        out = (c.c_uint8 * 65536)()
        self.lib.qgb_sameboy_memory(self.context, out)
        return bytes(out)

    def frame_events(self):
        """Read-only callback identity and startup state, not PPU clocks.

        Startup may remain pending while LCD is off. Only a normal callback
        with LCD enabled identifies the first blank on-frame.
        """
        self.check_open()
        out = (c.c_uint64 * 8)()
        self.lib.qgb_sameboy_frame_events(self.context, out)
        names = ("normal", "lcd_off", "artificial", "repeat", "skipped")
        if out[5] >= len(names):
            raise ValueError("unknown pinned SameBoy frame callback type")
        return {
            "counts": dict(zip(names, out[:5], strict=True)),
            "last_type": names[out[5]] if sum(out[:5]) else None,
            "last_lcd_enabled": bool(out[6]),
            "last_startup_pending": bool(out[7]),
        }

    def pixels(self):
        self.check_open()
        out = (c.c_uint8 * (160 * 144))()
        self.lib.qgb_sameboy_pixels(self.context, out)
        return bytes(out)

    def buttons(self, mask):
        self.check_open()
        if type(mask) is not int or not 0 <= mask <= 255:
            raise ValueError("byte button mask required")
        self.lib.qgb_sameboy_buttons(self.context, mask)

    def frame(self, mask=0, *, run_limit=100000):
        """Advance one reference callback, or retain a bounded partial result.

        This cannot drive a connected pair: its other CPU must share elapsed
        scheduling. Callback completion alone does not qualify visible pixels.
        """
        self.check_open()
        if self.peer:
            raise ValueError("connected peers require shared step scheduling")
        if type(mask) is not int or not 0 <= mask <= 255:
            raise ValueError("byte button mask required")
        if type(run_limit) is not int or not 1 <= run_limit <= 1000000:
            raise ValueError("reference run limit must be 1..1000000")
        count = c.c_uint()
        result = self.lib.qgb_sameboy_frame(self.context, mask, run_limit, c.byref(count))
        self.run_calls += count.value
        if result < 0:
            raise RuntimeError("SameBoy reference did not advance")
        return {"frame_callback_complete": bool(result), "run_calls": count.value, **self.stats()}

    def halted_ppu_trace(self, t_cycles):
        """Test-only (LY, STAT, IF, internal LYC latch) after HALT with IE=0.

        This advances peripheral clocks, not CPU instructions. It cannot run a
        connected peer, an enabled interrupt or any game-play execution budget.
        """
        self.check_open()
        if self.peer or type(t_cycles) is not int or not 1 <= t_cycles <= 4096:
            raise ValueError("isolated peripheral trace requires 1..4096 T-cycles")
        out = (c.c_uint8 * (4 * t_cycles))()
        if self.lib.qgb_sameboy_halted_ppu_trace(self.context, t_cycles, out):
            raise ValueError("peripheral trace requires genuine guest HALT with IE=0")
        return [tuple(out[i * 4 : i * 4 + 4]) for i in range(t_cycles)]

    def dma_state(self):
        """Test-only raw OAM/cursors; observe without CPU bus blocking or clocks."""
        self.check_open()
        state, oam = (c.c_uint16 * 3)(), (c.c_uint8 * 160)()
        self.lib.qgb_sameboy_dma(self.context, state, oam)
        return {
            "source_cursor": int(state[0]),
            "destination_cursor": int(state[1]),
            "active": bool(state[2]),
            "oam": bytes(oam),
        }

    def cpu_state(self):
        """Read-only test observer; no clocks, bus writes or CPU execution."""
        self.check_open()
        state = (c.c_uint16 * 17)()
        self.lib.qgb_sameboy_cpu(self.context, state)
        return dict(
            zip(
                (
                    "af",
                    "bc",
                    "de",
                    "hl",
                    "sp",
                    "pc",
                    "ime",
                    "halted",
                    "stopped",
                    "divider",
                    "tima",
                    "tma",
                    "tac",
                    "if",
                    "ie",
                    "raw_tima",
                    "timer_reload_state",
                ),
                map(int, state),
                strict=True,
            )
        )

    def boundary_state(self):
        """Read-only raw oracle metadata; not an importable peripheral snapshot.

        Preparation must reject pending EI/HALT/DMA/startup state rather than
        infer missing latches. Internal PPU clocks are not host dot coordinates.
        """
        self.check_open()
        state = (c.c_uint32 * 17)()
        self.lib.qgb_sameboy_boundary(self.context, state)
        return dict(
            zip(
                (
                    "ime_pending",
                    "halt_bug",
                    "just_halted",
                    "rom_bank",
                    "ram_bank",
                    "ram_enabled",
                    "ppu_line",
                    "ppu_cycles_for_line",
                    "ppu_mode",
                    "ppu_ly",
                    "ppu_startup_pending",
                    "dma_destination",
                    "dma_restarting",
                    "serial_count",
                    "cartridge_ram_size",
                    "window_clock_phase",
                    "buttons",
                ),
                map(int, state),
                strict=True,
            )
        )

    def ram_image(self):
        """Copy raw RAM/I/O, without CPU bus reads or lazy peripheral sync.

        ROM, cartridge RAM and unmapped bytes are zero in this image. It is
        preparation data, excluding hidden peripheral latches and bus state.
        """
        self.check_open()
        data = (c.c_uint8 * 65536)()
        if self.lib.qgb_sameboy_ram_image(self.context, data):
            raise ValueError("reference RAM image requires the DMG memory layout")
        return bytes(data)

    def cartridge_ram(self):
        """Copy raw 0..32 KiB cartridge RAM without changing mapper or clocks.

        This is reference-only preparation data, excluding any RTC state.
        It never writes a battery file or mutates the reference's storage.
        """
        self.check_open()
        size = self.boundary_state()["cartridge_ram_size"]
        if not 0 <= size <= 32768:
            raise ValueError("reference RAM observation is limited to 32 KiB")
        data = (c.c_uint8 * size)()
        if self.lib.qgb_sameboy_ram(self.context, size, data):
            raise RuntimeError("reference cartridge RAM size changed")
        return bytes(data)

    def halted_serial_trace(self, m_cycles):
        """Test-only SB/SC/IF/divider/clock/count samples at four-T boundaries.

        Only genuine guest HALT with IE=0 is admitted. No CPU instruction
        retires, no state is injected and no connected peer can be advanced.
        """
        self.check_open()
        if self.peer or type(m_cycles) is not int or not 1 <= m_cycles <= 1024:
            raise ValueError("isolated serial trace requires 1..1024 M-cycles")
        out = (c.c_uint16 * (6 * m_cycles))()
        if self.lib.qgb_sameboy_halted_serial_trace(self.context, m_cycles, out):
            raise ValueError("serial trace requires genuine guest HALT with IE=0")
        return [tuple(out[i * 6 : i * 6 + 6]) for i in range(m_cycles)]

    def advance_link(self, *, clock_8mhz=140448, run_limit=1000000):
        """Step both references toward max(current clocks) + the interval.

        One absolute horizon prevents per-batch instruction overshoot from
        accumulating peer skew. Callbacks relay individual bits.
        """
        self.check_open()
        if not self.peer:
            raise ValueError("connected reference peer required")
        self.peer.check_open()
        if type(clock_8mhz) is not int or not 1 <= clock_8mhz <= 100000000:
            raise ValueError("clock interval must be 1..100000000")
        if type(run_limit) is not int or not 1 <= run_limit <= 4000000:
            raise ValueError("reference run limit must be 1..4000000")
        counts = (c.c_uint64 * 2)()
        result = self.lib.qgb_sameboy_pair(
            self.context, self.peer.context, clock_8mhz, run_limit, counts
        )
        self.run_calls += counts[0]
        self.peer.run_calls += counts[1]
        if result < 0:
            raise RuntimeError("SameBoy reference pair did not advance")
        return {
            "interval_complete": bool(result),
            "run_calls": list(counts),
            "peers": [self.stats(), self.peer.stats()],
        }

    def load_battery(self, data):
        """Owner-provided save, before execution; never a live party-state edit."""
        self.check_open()
        if self.lib.qgb_sameboy_battery(self.context, bytes(data), len(data)):
            raise ValueError("battery input requires matching RAM size before execution")

    def close(self):
        if self.context:
            self.lib.qgb_sameboy_destroy(self.context)
            self.context = None
            if self.peer:
                self.peer.peer = None
                self.peer = None


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire-sources", type=Path, required=True)
    args = parser.parse_args()
    acquire_sources(args.acquire_sources)
    print(json.dumps({"revision": REVISION, "source_blobs_verified": True}))

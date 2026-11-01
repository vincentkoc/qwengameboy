"""Validation-only display interval accounting; no execution or pixel input."""

from . import core as k


def power_epoch_frames(source, checked):
    """Qualify one long LCD-off/on redraw from an exact prepared VBlank.

    Count captured VBlanks too: a captured display can lose its later LY=0 tail
    when the guest disables LCD. It must still consume a C VBlank on replay.
    Short/multiple power cycles and first-on startup frames remain excluded.
    """
    host = checked["machine"]["host"]["state"]
    timing = source["state"]["source_timing"]
    dot = timing["dot"]
    if (
        timing["ly"] != 144
        or type(dot) is not int
        or not 0 <= dot < 456
        or not source["state"]["memory"][0xFF40] & 128
        or not host["mirror"][0xFF40] & 128
        or checked["bus"]["clock"] != host["cycle"]
        or checked["cpu"]["cycles"] != host["cycle"]
    ):
        raise ValueError("LCD power comparison requires a known enabled VBlank start and end")
    on, changes, vblank_edges = True, [], []
    write_cycle, previous_cycle = None, 0
    for event, _ in checked["machine"]["inputs"]:
        if not previous_cycle <= event.cycle <= host["cycle"]:
            raise ValueError("LCD power comparison requires ordered checked event clocks")
        previous_cycle = event.cycle
        if event.address == -3:
            write_cycle = (
                event.cycle
                if event.source == "compiled-write-phase"
                and event.value in (k.WRITE_PHASE, k.WRITE2_PHASE)
                else None
            )
        if event.source == "ppu-vblank":
            vblank_edges.append(event.cycle)
        if event.address != 0xFF40:
            continue
        if event.source != "cpu-mirror" or event.cycle != write_cycle:
            raise ValueError("LCD power write lacks a checked generated write phase")
        next_on = bool(event.value & 128)
        if next_on != on:
            changes.append({"cycle": event.cycle, "on": next_on})
            on = next_on
    if (
        len(changes) != 2
        or changes[0]["on"]
        or not changes[1]["on"]
        or changes[0]["cycle"] < 4560 - dot
        or changes[1]["cycle"] - changes[0]["cycle"] < 70224
        or host["cycle"] < changes[1]["cycle"] + 2 * 70224
    ):
        raise ValueError("requires one long LCD-off/on epoch and two complete frames after enable")
    off, enable = (entry["cycle"] for entry in changes)

    def ticks(first, last, maximum):
        count = max(0, (last - first) // 70224 + 1)
        if count > maximum:
            raise ValueError("LCD power epoch count exceeds recorded display history")
        return [first + i * 70224 for i in range(count)]

    profile = host.get("lcd_timing", "legacy")
    if profile not in ("legacy", "dmg"):
        raise ValueError("LCD power comparison requires a known clock profile")
    # The prepared source keeps its old clock until the generated off edge.
    # A DMG first line is two T shorter; its first VBlank is one T earlier.
    wrap_offset, capture_offset, tail = (
        (70222, 65663, 4559) if profile == "dmg" else (70224, 65664, 4560)
    )
    cycles = host["frame_cycles"]
    hashes = host["frame_hashes"]
    wraps = ticks(4560 - dot, off, len(cycles)) + ticks(
        enable + wrap_offset, host["cycle"], len(cycles)
    )
    before = ticks(70224 - dot, off, len(hashes))
    after = ticks(enable + capture_offset, host["cycle"], len(hashes))
    captures = before + after
    if (
        wraps != cycles
        or len(wraps) != host["completed_frames"]
        or len(captures) != len(hashes)
        or not wraps
        or not captures
        or captures[-1] != wraps[-1] - tail
        or not set(vblank_edges) <= set(captures)
    ):
        raise ValueError("LCD power epochs do not explain every captured and completed display")
    result = {
        "mode": "one_long_lcd_power_epoch",
        "power_changes": changes,
        "captured_vblanks": len(captures),
        "complete_new_frame_intervals": len(wraps) - 1,
        "captured_without_ly0_tail": len(captures) - (len(wraps) - 1),
        "reference_off_tick_boundary": len(before) + 1,
        "last_capture_cycle": captures[-1],
        "last_complete_cycle": wraps[-1],
        "scope": "last full visible interval; excludes first-on startup and C early-I/O equivalence",
    }
    if profile == "dmg":
        result["lcd_timing"] = profile
    return result

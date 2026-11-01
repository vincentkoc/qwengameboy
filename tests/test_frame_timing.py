"""Admission rejects unexplained cadence changes before independent replay."""

import copy

import pytest

from qwengameboy import core
from qwengameboy.bootproof import post_firmware
from qwengameboy.frame_compare import compare_frame
from qwengameboy.frame_timing import power_epoch_frames
from qwengameboy.peripherals import Event, Peripherals


@pytest.fixture(scope="module", params=["legacy", "dmg"])
def power_display(request):
    _, memory = post_firmware()
    image = bytearray(65536)
    for a, v in memory.items():
        image[a] = v
    image[0xFF40] = 0x91
    source = {"state": {"memory": bytes(image), "source_timing": {"ly": 144, "dot": 0}}}
    host = Peripherals(mirror=image, ly=144, lcd_dot=0, dmg_io=True)
    phases = []
    host.tick(70224 + 1000)  # Captured VBlank, then truncate its remaining tail.
    phases.append(Event(host.cycle, -3, core.WRITE_PHASE, "compiled-write-phase"))
    host.write(0xFF40, 0)
    host.lcd_timing = request.param
    host.tick(2 * 70224)
    phases.append(Event(host.cycle, -3, core.WRITE_PHASE, "compiled-write-phase"))
    host.write(0xFF40, 0x91)
    host.tick(2 * 70224)
    # Phase precedes mirror at the same edge, as in actual Machine.inject.
    events = sorted(
        phases + host.events, key=lambda e: (e.cycle, e.source != "compiled-write-phase")
    )
    checked = {
        "machine": {"host": host.snapshot(), "inputs": [(e, ()) for e in events]},
        "bus": {"clock": host.cycle},
        "cpu": {"cycles": host.cycle},
    }
    return source, checked


def test_power_epochs_count_captured_display_with_aborted_tail(power_display):
    source, checked = power_display
    counted = power_epoch_frames(source, checked)
    assert counted["captured_vblanks"] == 3
    assert counted["complete_new_frame_intervals"] == 2
    assert counted["captured_without_ly0_tail"] == 1
    assert counted["reference_off_tick_boundary"] == 2
    tail = 4559 if checked["machine"]["host"]["state"]["lcd_timing"] == "dmg" else 4560
    assert counted["last_capture_cycle"] == counted["last_complete_cycle"] - tail


@pytest.mark.parametrize(
    "mutation",
    [
        "short",
        "multiple",
        "no-phase",
        "wrong-phase",
        "wrong-source",
        "unexplained-wrap",
        "missing-capture",
        "extra-capture",
        "unknown-start",
        "clock",
        "off-end",
        "unfinished-tail",
        "new-unfinished-display",
        "first-on-only",
    ],
)
def test_unknown_power_or_display_history_rejects(power_display, mutation):
    source, checked = copy.deepcopy(power_display)
    host = checked["machine"]["host"]["state"]
    if mutation == "unknown-start":
        source["state"]["source_timing"]["ly"] = 143
    elif mutation == "clock":
        checked["bus"]["clock"] += 4
    elif mutation == "off-end":
        host["mirror"][0xFF40] = 0
    elif mutation == "unexplained-wrap":
        host["frame_cycles"][-1] += 4
    elif mutation == "missing-capture":
        host["frame_hashes"].pop()
    elif mutation == "extra-capture":
        host["frame_hashes"].append("forged")
    elif mutation == "unfinished-tail":
        host["cycle"] -= 4560
    elif mutation == "new-unfinished-display":
        host["cycle"] += 65664
        checked["bus"]["clock"] = checked["cpu"]["cycles"] = host["cycle"]
        host["frame_hashes"].append("captured but not completed")
    elif mutation == "first-on-only":
        host["cycle"] -= 70224
        checked["bus"]["clock"] = checked["cpu"]["cycles"] = host["cycle"]
        host["frame_hashes"].pop()
        host["frame_cycles"].pop()
        host["completed_frames"] -= 1
    else:
        inputs = checked["machine"]["inputs"]
        if mutation == "no-phase":
            inputs[:] = [(e, t) for e, t in inputs if e.source != "compiled-write-phase"]
        elif mutation in ("wrong-phase", "wrong-source", "short"):
            for i, (e, t) in enumerate(inputs):
                if mutation == "wrong-phase" and e.source == "compiled-write-phase":
                    inputs[i] = (Event(e.cycle, e.address, core.SAMPLE, e.source), t)
                elif mutation == "wrong-source" and e.address == 0xFF40:
                    inputs[i] = (Event(e.cycle, e.address, e.value, "ppu"), t)
                elif mutation == "short" and e.cycle == 211672:
                    inputs[i] = (Event(71228, e.address, e.value, e.source), t)
        elif mutation == "multiple":
            for cycle, value in ((300000, 0), (300004, 0x91)):
                inputs.extend(
                    [
                        (Event(cycle, -3, core.WRITE_PHASE, "compiled-write-phase"), ()),
                        (Event(cycle, 0xFF40, value, "cpu-mirror"), ()),
                    ]
                )
            inputs.sort(key=lambda pair: pair[0].cycle)
    with pytest.raises(ValueError, match="LCD power|requires one long"):
        power_epoch_frames(source, checked)


def test_script_cannot_enable_visible_vblank_mode_before_any_replay():
    with pytest.raises(ValueError, match="released buttons"):
        compare_frame(b"", {}, {"controller": {}}, None, visible_vblanks=True)

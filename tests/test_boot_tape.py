"""The private single-machine validator retains its independent checker on replay."""

import pytest

from qwengameboy import core as k
from qwengameboy.action_script import ActionScript
from qwengameboy.bootproof import validate
from qwengameboy.bootstate import restore_validated
from qwengameboy.core_validate import oracle
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.mark.parametrize("bus_start", [False, True])
def test_checked_atomic_script_requalifies_after_disk_restore(bus_start, tmp_path):
    c = k.compile_core(
        rom_size=32768,
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    weights = emit(c)
    data = b"\x76\x04\x10\0".ljust(32768, b"\0")
    machines = [
        Machine(c, weights, data, {k.IE: 16}, {0xFF00: 0x20, 0xFF40: 0x91}, timing="reads")
        for _ in range(2)
    ]
    refs, controllers = [], []
    for m in machines:
        m.host.ly, m.host.lcd_dot = 153, 280
        start = len(m.host.events)
        m.host.update_stat()
        m.inject(m.host.events[start:])
        m.enable_halt_io()
        ref = oracle(data, {k.IE: 16}, {0xFF00: 0x20, 0xFF40: 0x91}, dmg_io=True)
        ref.bus = PhaseBus(data, "mbc3", dmg_io=True, bus_start=bus_start)
        ref.bus.ram[:] = m.host.mirror
        refs.append(ref)
        controllers.append(
            ActionScript(
                m,
                [
                    {"buttons": [], "frames": 1},
                    {"buttons": ["RIGHT"], "frames": 1},
                ],
            )
        )
    tape = ForwardTape(machines[1], atomic=True)
    path = tmp_path / "checked-tape.safetensors"
    for i, (m, ref, controller) in enumerate(zip(machines, refs, controllers)):
        first = validate(
            m,
            data,
            24,
            reference=ref,
            controller=controller,
            forward_tape=tape if i else None,
            save_path=path if i else None,
        )
        assert first["new_instructions"] == 24 and first["action_script"]["index"] == 0
    assert tape.atomic_records > 0
    saved = tape.atomic_records
    for i, (m, ref, controller) in enumerate(zip(machines, refs, controllers)):
        report = validate(
            m, data, 64, reference=ref, controller=controller, forward_tape=tape if i else None
        )
        assert report["stop_reason"] == "guest_stop" and ref.b == 1
    expected = machines[0].snapshot()
    assert same_state(expected["cpu"], machines[1].backend)
    assert machines[0].commits == machines[1].commits
    assert machines[0].input_trace == machines[1].input_trace
    assert machines[0].host.snapshot() == machines[1].host.snapshot()
    ref, state = restore_validated(machines[1], data, path, include_controller=True)
    controller = ActionScript.restore(machines[1], state)
    before = tape.closed_periods
    resumed = validate(
        machines[1], data, 64, reference=ref, controller=controller, forward_tape=tape
    )
    assert resumed["stop_reason"] == "guest_stop"
    assert tape.closed_periods > before and tape.atomic_records > saved
    assert resumed["reuse_policy"] == "atomic_record_and_token_tape"
    assert resumed["halt_io_delivery"] == machines[0].halt_io.snapshot()
    assert same_state(expected["cpu"], machines[1].backend)
    assert machines[1].commits == expected["commits"]
    assert machines[1].input_trace == expected["inputs"]
    for bad in ({"idle_cache": True}, {"loop_cache": True}):
        with pytest.raises(ValueError, match="own this machine"):
            validate(machines[1], data, 1, forward_tape=tape, **bad)
    with pytest.raises(ValueError, match="own this machine"):
        validate(machines[0], data, 1, forward_tape=tape)
    tape.detach()
    with pytest.raises(ValueError, match="own this machine"):
        validate(machines[1], data, 1, forward_tape=tape)

import pytest

from qwengameboy import core
from qwengameboy.bootproof import validate, validate_action
from qwengameboy.bootstate import restore_validated
from qwengameboy.core_validate import oracle
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.player import Action
from qwengameboy.sparse_weights import emit


def test_checked_stop_wake_and_button_read_continue_without_repress(tmp_path):
    c = core.compile_core(
        rom_size=32768,
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
    )
    w = emit(c)
    data = bytes([0x10, 0, 0xF0, 0, 0xE6, 15, 0xEA, 0, 0xC0, 0x10, 0]).ljust(32768, b"\0")
    initial, memory = {core.IF: 0}, {0xFF00: 0x20}
    m = Machine(c, w, data, initial, memory, timing="reads")
    ref = oracle(data, initial, memory, mapper="mbc3", dmg_io=True)
    bus = PhaseBus(data, "mbc3", dmg_io=True)
    bus.__dict__.update(ref.bus.__dict__)
    ref.bus = bus
    for event, _ in m.input_trace:
        if event.address >= 0:
            bus.ram[event.address] = event.value
    validate(m, data, 1, reference=ref)
    assert ref.stopped
    path = tmp_path / "action.safetensors"
    action = Action.parse('{"buttons":["RIGHT"],"frames":1}')
    inputs = len(m.input_trace)
    with pytest.raises(ValueError, match="owns"):
        validate_action(m, data, action, 2, stop_at_frame=1)
    assert len(m.input_trace) == inputs
    result = validate_action(
        m,
        data,
        action,
        2,
        reference=ref,
        save_path=path,
        idle_cache=True,
    )
    assert result["action_target_frame"] == 1 and not result["action_complete"]
    assert ref.a == 14 and not ref.stopped
    assert sum(e.address == -2 for e, _ in m.input_trace) == 1
    # A fulfilled deadline must do no work, even with a positive budget. Zero
    # here means the initial frame count, not a complete-frame hardware proof.
    position = m.backend.position
    deadline = validate(m, data, 1, reference=ref, stop_at_frame=0)
    assert deadline["new_instructions"] == 0 and m.backend.position == position
    validate(m, data, 2, reference=ref, stop_at_frame=result["action_target_frame"])
    assert ref.stopped and ref.bus.ram[0xC000] == m.host.mirror[0xC000] == 14
    expected = m.snapshot()
    ref = restore_validated(m, data, path)
    validate(m, data, 2, reference=ref, stop_at_frame=result["action_target_frame"])
    assert m.host.snapshot() == expected["host"]
    assert m.commits == expected["commits"] and m.input_trace == expected["inputs"]
    assert same_state(expected["cpu"], m.backend)
    assert sum(e.address == -2 for e, _ in m.input_trace) == 1

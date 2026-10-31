import pytest

from qwengameboy import core
from qwengameboy.machine import Machine
from qwengameboy.player import Action, observe
from qwengameboy.sparse_weights import emit


def test_strict_player_actions_and_text_only_observation():
    assert Action.parse('{"buttons":["A","START"],"frames":2}').mask == 144
    for text in [
        '{"buttons":["X"],"frames":1}',
        '{"buttons":["A","A"],"frames":1}',
        '{"buttons":[],"frames":true}',
        '{"buttons":["RIGHT"],"frames":[1]}',
        '{"buttons":[],"frames":61}',
        '{"buttons":[],"frames":1,"ram":42}',
    ]:
        with pytest.raises(ValueError):
            Action.parse(text)


def test_button_bridge_reaches_compiled_joypad_read_and_wakes_stop():
    c = core.compile_core()
    w = emit(c)
    program = bytes([0x3E, 0x20, 0xE0, 0, 0x10, 0, 0xF0, 0, 0xE6, 15, 0xEA, 0, 0xC0, 0x10, 0])
    m = Machine(c, w, program)
    m.run()
    m.set_buttons(Action.parse('{"buttons":["RIGHT"],"frames":1}').mask)
    fields = m.run()
    assert fields[core.A] == 14 and m.host.mirror[0xC000] == 14
    assert any(e.source == "joypad-wake" for e, _ in m.input_trace)
    observation = observe(m)
    assert observation["modality"] == "text shade grid, not vision"
    assert len(observation["grid"].splitlines()) == 18
    assert "ram" not in observation and "registers" not in observation

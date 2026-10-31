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


def test_pending_action_disk_replay_retains_deadline_without_repressing_buttons(tmp_path):
    from qwengameboy import checkpoint
    from qwengameboy.player import ActionIncomplete, ActionRun, apply

    c = core.compile_core(
        bus_control=True, timed_reads=True, timed_fetches=True, timed_writes=True, dmg_io=True
    )
    w = emit(c)
    m = Machine(c, w, bytes(128), memory={0xFF40: 0x80}, timing="reads")
    # Explicit late-frame fixture for the continuation API, not a full CPU/frame
    # rendering proof. The separate full-frame gate supplies that qualification.
    m.inject(m.host.tick(70208))
    action = Action.parse('{"buttons":["RIGHT"],"frames":1}')
    inputs_before = len(m.input_trace)
    with pytest.raises(ValueError, match="positive"):
        apply(m, action, instruction_budget=0)
    assert len(m.input_trace) == inputs_before
    with pytest.raises(ActionIncomplete) as caught:
        apply(m, action, instruction_budget=1)
    run = caught.value.run
    assert not run.done and run.instructions == 1 and run.target_frames == 1
    path = tmp_path / "pending-action.safetensors"
    checkpoint.save_snapshot({"machine": m.snapshot(), "action": run.snapshot()}, path)
    assert run.advance(3) and run.done and run.instructions == 4
    wanted_commits, wanted_inputs = m.commits.copy(), m.input_trace.copy()
    wanted_host = m.host.snapshot()
    document = checkpoint.load_snapshot(path)
    m.restore(document["machine"])
    old_inputs = len(m.input_trace)
    resumed = ActionRun.restore(m, document["action"])
    assert len(m.input_trace) == old_inputs  # No second wake/button event.
    assert resumed.target_frames == 1 and resumed.advance(3) and resumed.instructions == 4
    assert m.commits == wanted_commits and m.input_trace == wanted_inputs
    assert m.host.snapshot() == wanted_host
    position = m.backend.position
    assert resumed.advance(1) and m.backend.position == position  # Complete means no work.
    m.instruction()
    with pytest.raises(ValueError, match="position/clock"):
        resumed.advance(1)

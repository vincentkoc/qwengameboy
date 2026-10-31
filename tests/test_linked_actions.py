import copy

import pytest
from test_async_link import checked_driver, compiled  # noqa: F401

from qwengameboy import checkpoint
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.idle_cache import same_state
from qwengameboy.linked_actions import LinkedActionScript, parse_actions
from qwengameboy.linked_validation import LinkedValidation
from qwengameboy.machine import Machine


def test_strict_paired_action_contract():
    action = {"masks": [0, 1], "t_cycles": 24}
    assert parse_actions([action]) == [action]
    for value in (
        [],
        [dict(action, extra=1)],
        [dict(action, masks=[True, 1])],
        [dict(action, masks=[1])],
        [dict(action, t_cycles=True)],
        [dict(action, t_cycles=0)],
        [dict(action, t_cycles=5)],
    ):
        with pytest.raises(ValueError):
            parse_actions(value)


@pytest.mark.parametrize("packed", [False, True], ids=("list", "packed"))
def test_paired_script_disk_continuation_keeps_pending_buttons_and_exact_state(
    compiled,  # noqa: F811
    tmp_path,
    packed,
):
    c, weights = compiled
    programs = [b"\xf0\0\xea\0\xc0\x18\xf9", b"\0\xf0\0\xea\0\xc0\x18\xf8"]
    memory = [{0xFF00: 0x20}, {0xFF00: 0x20}]
    machines = [Machine(c, weights, p, memory=m, timing="reads") for p, m in zip(programs, memory)]
    if packed:
        for m in machines:
            m.enable_packed_histories()
    scheduler = PhasedLinkedMachines(*machines)
    _, refs, _, _ = checked_driver(scheduler, programs, memories=memory)
    driver = LinkedValidation(scheduler, refs)
    actions = [{"masks": [0, 1], "t_cycles": 24}, {"masks": [0, 0], "t_cycles": 32}]
    controller = LinkedActionScript(driver, actions)
    assert controller.before_step()
    driver.step()
    controller.checked_step()
    assert machines[0].host.cycle == 4 and controller.index == 0
    saved_driver, saved_controller = driver.snapshot(), controller.snapshot()
    path = tmp_path / "paired-actions.safetensors"
    checkpoint.save_snapshot({"driver": saved_driver, "controller": saved_controller}, path)

    def finish(script):
        for _ in range(50):
            if not script.before_step():
                return
            driver.step()
            script.checked_step()
        raise AssertionError("paired action fixture budget exceeded")

    finish(controller)
    assert controller.done and len(controller.completed) == 2
    assert [m.host.buttons for m in machines] == [0, 0]
    assert sum(e.source == "joypad-wake" for e, _ in machines[1].input_trace) == 1
    expected, expected_script = driver.snapshot(), controller.snapshot()
    numeric = [m.backend.snapshot() for m in machines]
    saved = checkpoint.load_snapshot(path)
    driver.restore(saved["driver"])
    bad = copy.deepcopy(saved["controller"])
    bad["deadline"] += 4
    with pytest.raises(ValueError, match="pending interval"):
        LinkedActionScript.restore(driver, bad)
    controller = LinkedActionScript.restore(driver, saved["controller"])
    before = [len(m.input_trace) for m in machines]
    assert controller.before_step()  # Pending held input must not be applied again.
    assert [len(m.input_trace) for m in machines] == before
    finish(controller)
    assert controller.snapshot() == expected_script
    for m, old, bits in zip(machines, expected["linked"]["machines"], numeric):
        assert same_state(bits, m.backend)
        assert m.commits == old["commits"] and m.input_trace == old["inputs"]
        assert m.host.snapshot() == old["host"] and m.phase_tokens == old["phase_tokens"]
    driver.restore(saved["driver"])
    driver.set_buttons(0, 1)
    with pytest.raises(ValueError, match="binding"):
        LinkedActionScript.restore(driver, saved["controller"])

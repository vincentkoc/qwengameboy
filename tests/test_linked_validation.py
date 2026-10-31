import copy

import pytest
from test_async_link import checked_driver, compiled  # noqa: F401

from qwengameboy import checkpoint, core
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.idle_cache import same_state
from qwengameboy.linked_validation import LinkedValidation
from qwengameboy.machine import Machine


def fixture(c, weights):
    programs = [b"\x3e\x01\xea\x00\xc0\x10\0", b"\0\x3e\x02\xea\x00\xc0\x10\0"]
    machines = [Machine(c, weights, p, timing="reads") for p in programs]
    scheduler = PhasedLinkedMachines(*machines)
    _, refs, _, _ = checked_driver(scheduler, programs)
    return LinkedValidation(scheduler, refs)


def finish(driver):
    for _ in range(20):
        if not driver.step():
            return
    raise AssertionError("checked pair fixture budget exceeded")


def test_checked_pair_persists_pending_record_and_independent_references(compiled, tmp_path):  # noqa: F811
    c, weights = compiled
    driver = fixture(c, weights)
    driver.step()
    assert driver.checked == [0, 1]
    driver.set_buttons(1, 1)
    saved = driver.snapshot()
    refs = copy.deepcopy(saved["references"])
    assert [len(m["commits"]) for m in saved["linked"]["machines"]] == [
        int(c.tables["bus_start"]),
        1,
    ]
    path = tmp_path / "checked-linked.safetensors"
    checkpoint.save_snapshot(saved, path)
    finish(driver)
    assert saved["references"] == refs  # Snapshot arrays must not alias live checks.
    expected = driver.snapshot()
    numeric = [m.backend.snapshot() for m in driver.scheduler.machines]
    assert driver.checked == [3, 4]
    assert [m.host.mirror[0xC000] for m in driver.scheduler.machines] == [1, 2]
    driver.restore(checkpoint.load_snapshot(path))
    finish(driver)
    for i, m in enumerate(driver.scheduler.machines):
        old = expected["linked"]["machines"][i]
        assert same_state(numeric[i], m.backend)
        assert m.commits == old["commits"] and m.input_trace == old["inputs"]
        assert m.phase_tokens == old["phase_tokens"] and m.host.snapshot() == old["host"]
    assert driver.snapshot()["references"] == expected["references"]
    # An in-memory restore must not mutate the saved independent bus either.
    driver.restore(saved)
    finish(driver)
    assert saved["references"] == refs


def test_reference_mismatch_stops_without_supplying_cpu_results(compiled):  # noqa: F811
    c, weights = compiled
    driver = fixture(c, weights)
    saved = driver.snapshot()
    positions = [m.backend.position for m in driver.scheduler.machines]
    for mutate in (
        lambda d: d.update(rom_sha256=["wrong", "wrong"]),
        lambda d: d["references"][0]["cpu"].update(cycles=4),
        lambda d: d["checked"].__setitem__(0, True),
    ):
        bad = copy.deepcopy(saved)
        mutate(bad)
        with pytest.raises(ValueError):
            driver.restore(bad)
        assert [m.backend.position for m in driver.scheduler.machines] == positions
    driver.references[1].b ^= 1
    with pytest.raises(AssertionError):
        driver.step()
    assert driver.checked == [0, 0]
    # The real emitted NOP retains B=0; the deliberately wrong reference cannot
    # write its B value into that record or into the model's recurrent state.
    assert driver.scheduler.machines[1].commits[-1][core.FIELDS.index(core.B)] % 256 == 0
    for action in (driver.step, driver.snapshot, lambda: driver.set_buttons(0, 0)):
        with pytest.raises(RuntimeError, match="stopped"):
            action()
    driver.restore(saved)
    finish(driver)
    assert driver.checked == [3, 4]

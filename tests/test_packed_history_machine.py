import pytest
from test_async_link import compiled  # noqa: F401
from test_linked_validation import finish, fixture

from qwengameboy import checkpoint
from qwengameboy.idle_cache import same_state
from qwengameboy.packed_events import PackedEvents
from qwengameboy.packed_history import PackedHistory


@pytest.mark.parametrize("packed_events", [False, True])
def test_checked_pair_packed_disk_resume_retains_pending_peer_and_all_numeric_bits(
    compiled,  # noqa: F811
    tmp_path,
    packed_events,
):
    c, weights = compiled
    driver = fixture(c, weights)
    driver.step()
    initial = driver.snapshot()
    finish(driver)
    expected = driver.snapshot()
    bits = [m.backend.snapshot() for m in driver.scheduler.machines]
    driver.restore(initial)
    for m in driver.scheduler.machines:
        m.enable_packed_histories()
        m.enable_packed_histories()  # Repeated admission does not alter the history.
        if packed_events:
            m.enable_packed_events()
            m.enable_packed_events()
    saved = driver.snapshot()
    path = tmp_path / "pending-packed.safetensors"
    checkpoint.save_snapshot(saved, path)
    for restart in (False, True):
        if restart:
            driver.restore(checkpoint.load_snapshot(path))
        finish(driver)
        for m, old, numeric in zip(driver.scheduler.machines, expected["linked"]["machines"], bits):
            assert same_state(numeric, m.backend)
            assert type(m.commits) is type(m.phase_tokens) is PackedHistory
            assert m.commits == old["commits"] and m.phase_tokens == old["phase_tokens"]
            assert m.host.snapshot() == old["host"] and m.input_trace == old["inputs"]
            if packed_events:
                assert type(m.host.events) is type(m.input_trace) is PackedEvents
        assert driver.snapshot()["references"] == expected["references"]
        assert driver.checked == expected["checked"]
    assert [len(m["commits"]) for m in saved["linked"]["machines"]] == [
        int(c.tables["bus_start"]),
        1,
    ]

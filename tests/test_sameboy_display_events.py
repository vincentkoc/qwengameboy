"""Read-only independent LCD callback identity; no production PPU inputs."""

import pytest
from test_reference_frame_events import power_cycle_cartridge
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.sameboy_reference import SameBoyReference


def test_callback_observation_is_read_only_and_separates_startup(sources):  # noqa: F811
    data = power_cycle_cartridge()
    plain, observed = (SameBoyReference(data, sources) for _ in range(2))
    expected = bytes(1 if x % 2 == 0 else 2 for _ in range(144) for x in range(160))
    events = []
    try:
        assert observed.frame_events()["last_type"] is None
        for _ in range(7):
            assert plain.frame() == observed.frame()
            before = (observed.stats(), observed.cpu_state(), observed.memory(), observed.pixels())
            event = observed.frame_events()
            assert event == observed.frame_events()
            assert before == (
                observed.stats(),
                observed.cpu_state(),
                observed.memory(),
                observed.pixels(),
            )
            assert before == (plain.stats(), plain.cpu_state(), plain.memory(), plain.pixels())
            assert sum(event["counts"].values()) == before[0]["frame_callbacks"]
            events.append((event, before[3]))
        normal = [(event, pixels) for event, pixels in events if event["last_type"] == "normal"]
        assert len(normal) >= 3
        assert normal[0][0]["last_lcd_enabled"]
        assert normal[0][0]["last_startup_pending"]
        assert normal[0][1] == bytes(23040)
        assert all(
            not event["last_startup_pending"] and pixels == expected for event, pixels in normal[1:]
        )
        assert any(
            event["last_type"] == "lcd_off" and not event["last_lcd_enabled"] for event, _ in events
        )
        print([dict(event, pixel_shades=sorted(set(pixels))) for event, pixels in events])
    finally:
        plain.close()
        observed.close()
    with pytest.raises(RuntimeError, match="closed"):
        observed.frame_events()

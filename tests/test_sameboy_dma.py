"""Original HRAM DMA progress/restart cartridge; independent raw OAM observations."""

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.sameboy_reference import SameBoyReference


def source_bytes(page):
    return bytes((i * 37 + page + 1) & 255 for i in range(160))


def cartridge(restart):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBDMACLOCK"
    body = bytearray(b"\xf3\xaf\xe0\x40\xe0\x0f\xe0\xff")
    for page in (0xC0, 0xD0):
        body += bytes([0x21, 0, page])
        for value in source_bytes(page):
            body += bytes([0x3E, value, 0x22])
    routine = bytearray(b"\x3e\xc0\xe0\x46")
    if restart:
        routine += bytes(7) + b"\x3e\xd0\xe0\x46"
    # Ordinary HRAM instructions keep the independent DMA running. HALT is
    # reached only after the complete transfer and final idle boundary.
    routine += b"\x06\x28\x05\x20\xfd\x00\x00\xc3\x00\x20"
    body += b"\x21\x80\xff"
    for value in routine:
        body += bytes([0x3E, value, 0x22])
    body += b"\xc3\x80\xff"
    data[0x150 : 0x150 + len(body)] = body
    data[0x2000] = 0x76
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data)


@pytest.mark.parametrize("restart", [False, True])
def test_raw_oam_observer_retains_independent_clocks_and_isolates_returned_bytes(sources, restart):  # noqa: F811
    pair = [SameBoyReference(cartridge(restart), sources) for _ in range(2)]
    try:
        saw_active = False
        for n in range(1600):
            for p in pair:
                p.step()
            before = pair[0].stats(), pair[0].run_calls
            first = pair[0].dma_state()
            assert (pair[0].stats(), pair[0].run_calls) == before
            assert first == pair[1].dma_state()
            assert len(first["oam"]) == 160 and type(first["oam"]) is bytes
            saw_active |= first["active"]
            if n % 32 == 0 and saw_active and not first["active"]:
                break
        else:
            raise AssertionError("independent original DMA guest budget exceeded")
        assert saw_active
        assert first["oam"] == source_bytes(0xD0 if restart else 0xC0)
        assert pair[0].memory() == pair[1].memory() and pair[0].stats() == pair[1].stats()
    finally:
        for p in pair:
            p.close()
    with pytest.raises(RuntimeError, match="closed"):
        pair[0].dma_state()


@pytest.mark.parametrize("dma_timing", ["legacy", "dmg"])
@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
@pytest.mark.parametrize("restart", [False, True])
def test_actual_hram_dma_progress_and_restart_match_independent_oam(
    sources,  # noqa: F811
    bus_start,
    restart,
    dma_timing,
    tmp_path,
):
    import time

    from qwengameboy import checkpoint
    from qwengameboy import core as k
    from qwengameboy.bootproof import post_firmware
    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.idle_cache import same_state
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit
    from qwengameboy.trace_hash import cpu_trace, phase_trace

    data = cartridge(restart)
    start = time.perf_counter()
    compiled = k.compile_core(
        k.DEFAULT_PAGES + ((0xC080, "ram"), (0xD000, "ram"), (0xD080, "ram"), (0xFE80, "ram")),
        rom_size=len(data),
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    initial, memory = post_firmware()
    machine = Machine(
        compiled, emit(compiled), data, initial, memory, timing="reads", dma_timing=dma_timing
    )
    reference = oracle(data, initial, memory, dmg_io=True)
    old = reference.bus
    reference.bus = PhaseBus(data, dmg_io=True, bus_start=bus_start)
    reference.bus.__dict__.update(old.__dict__)
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    setup = time.perf_counter() - start
    independent = SameBoyReference(data, sources)
    independent.begin_write_trace(capacity=1024)
    mismatches = []
    active_samples = 0
    saved_count = None
    saved_path = tmp_path / "dma-pending.safetensors"
    start = time.perf_counter()
    try:
        for n in range(1600):
            offset, now = len(machine.input_trace), machine.host.cycle
            fields, _ = machine.instruction()
            reference.bus.begin(machine.input_trace[offset:], now)
            compare(list(machine.commits[-1]), reference)
            reference.bus.finish(fields[k.CYCLES])
            independent.step()
            assert independent.stats()["clock_8mhz"] == machine.host.cycle * 2
            state = independent.dma_state()
            actual = bytes(machine.host.mirror[0xFE00:0xFEA0])
            active_samples += state["active"]
            if actual != state["oam"]:
                different = sum(a != b for a, b in zip(actual, state["oam"]))
                mismatches.append(
                    (
                        n,
                        machine.host.cycle,
                        state["destination_cursor"],
                        machine.host.dma_index,
                        different,
                    )
                )
            if (
                dma_timing == "dmg"
                and saved_count is None
                and (
                    machine.host.dma_wait_active
                    if restart
                    else machine.host.dma_pending_source is not None
                )
            ):
                checkpoint.save_snapshot(machine.snapshot(), saved_path)
                saved_count = len(machine.commits)
            if fields[k.STATUS] & 4:
                break
        else:
            raise AssertionError("actual original HRAM DMA guest budget exceeded")
        assert active_samples > 0 and not state["active"] and machine.host.dma_index == 160
        assert actual == state["oam"] == source_bytes(0xD0 if restart else 0xC0)
        assert reference.bus.ram[0xC000:0xC0A0] == source_bytes(0xC0)
        assert reference.bus.ram[0xD000:0xD0A0] == source_bytes(0xD0)
        from qwengameboy.sameboy_ppu import generated_writes

        emitted_dma = [
            (cycle, value)
            for cycle, address, value in generated_writes(machine.phase_tokens, machine.host.cycle)
            if address == 0xFF46
        ]
        observed_dma = [
            (event["clock_8mhz"] // 2, event["value"])
            for event in independent.write_trace()
            if event["address"] == 0xFF46
        ]
        assert emitted_dma == [(cycle + (0 if bus_start else 4), value) for cycle, value in observed_dma]
        report = {
            "bus_start": bus_start,
            "dma_timing": dma_timing,
            "restart": restart,
            "setup_seconds": setup,
            "execution_seconds": time.perf_counter() - start,
            "instructions": len(machine.commits),
            "t_cycles": machine.host.cycle,
            "independent_active_samples": active_samples,
            "mismatches": len(mismatches),
            "first_mismatch": mismatches[:1],
            "last_mismatch": mismatches[-1:],
            "observed_dma_writes": observed_dma,
            "emitted_dma_writes": emitted_dma,
            "cpu_sha256": cpu_trace(machine.commits)[0],
            "phase_sha256": phase_trace(machine.phase_tokens),
        }
        if dma_timing == "dmg":
            assert saved_count is not None
            wanted = machine.snapshot()
            machine.restore(checkpoint.load_snapshot(saved_path))
            for _ in range(len(wanted["commits"]) - saved_count):
                machine.instruction()
            assert same_state(wanted["cpu"], machine.backend)
            assert machine.backend.position == wanted["cpu"]["position"]
            assert machine.host.snapshot() == wanted["host"]
            assert machine.commits == wanted["commits"]
            assert machine.phase_tokens == wanted["phase_tokens"]
            assert machine.input_trace == wanted["inputs"]
            report["pending_dma_disk_replay_exact"] = True
            report["saved_at_record"] = saved_count
        print(report)
        if dma_timing == "legacy":
            assert (
                len(mismatches)
                == {(False, False): 81, (False, True): 80, (True, False): 90, (True, True): 88}[
                    restart, bus_start
                ]
            )
            pytest.xfail("legacy DMA copy progress trails the independent raw OAM pipeline")
        if not bus_start:
            assert len(mismatches) == (88 if restart else 80)
            pytest.xfail("end-of-M DMA write phase leaves the independent pipeline four T ahead")
        assert not mismatches
    finally:
        independent.close()

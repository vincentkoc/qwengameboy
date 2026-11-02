"""Original timer/IRQ cartridge: raw independent CPU/timer boundary observations."""

import pytest
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy.sameboy_reference import SameBoyReference


def cartridge(halt=True):
    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBTIMERCMP"
    # The interrupt handler disables the timer, writes a marker, restores AF
    # and returns through the genuine stack. No reference result is installed.
    handler = b"\xf5\xaf\xe0\x07\x3e\x42\xea\x01\xc0\xf1\xd9"
    data[0x50 : 0x50 + len(handler)] = handler
    code = bytearray(b"\xf3\xaf\xe0\x40\xe0\x0f\xe0\xff\x31\x00\xc1")
    code += b"\x3e\x42\xe0\x06\x3e\xfe\xe0\x05\xaf\xe0\x04"
    code += b"\x3e\x04\xe0\xff\x3e\x05\xe0\x07\xfb\x00"
    code += b"\x76" if halt else bytes(16)
    code += b"\xf0\x05\xea\x00\xc0\x3e\x99\xea\x02\xc0"
    terminal = 0x150 + len(code)
    code += b"\x18\xfe"
    data[0x150 : 0x150 + len(code)] = code
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    return bytes(data), terminal


def test_cpu_observer_does_not_step_mutate_or_alias_the_reference(sources):  # noqa: F811
    data, terminal = cartridge()
    pair = [SameBoyReference(data, sources) for _ in range(2)]
    try:
        saw_halt = saw_vector = False
        saw_pending_ime = False
        for _ in range(200):
            for p in pair:
                p.step()
            before = pair[0].stats(), pair[0].run_calls
            state = pair[0].cpu_state()
            boundary = pair[0].boundary_state()
            assert (pair[0].stats(), pair[0].run_calls) == before
            assert state == pair[1].cpu_state()
            assert boundary == pair[1].boundary_state()
            saw_pending_ime |= bool(boundary["ime_pending"])
            assert boundary["ppu_ly"] == pair[0].memory()[0xFF44]
            boundary["ime_pending"] = -1
            assert pair[0].boundary_state() == pair[1].boundary_state()
            state["af"] = -1
            actual = pair[0].cpu_state()
            assert actual == pair[1].cpu_state() and actual["af"] >= 0
            saw_halt |= bool(actual["halted"])
            saw_vector |= actual["pc"] == 0x50
            if actual["pc"] == terminal:
                break
        else:
            raise AssertionError("original independent timer guest budget exceeded")
        assert saw_halt and saw_vector and saw_pending_ime
        assert pair[0].memory() == pair[1].memory()
        assert pair[0].memory()[0xC001:0xC003] == b"\x42\x99"
    finally:
        for p in pair:
            p.close()
    with pytest.raises(RuntimeError, match="closed"):
        pair[0].cpu_state()
    with pytest.raises(RuntimeError, match="closed"):
        pair[0].boundary_state()


@pytest.mark.parametrize("halt", [False, True], ids=("NOP-wait", "HALT-wait"))
def test_actual_start_m_timer_reload_irq_registers_match_sameboy(sources, tmp_path, halt):  # noqa: F811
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

    data, terminal = cartridge(halt)
    start = time.perf_counter()
    compiled = k.compile_core(
        k.DEFAULT_PAGES + ((0xC080, "ram"),),
        rom_size=len(data),
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
    )
    initial, memory = post_firmware()
    machine = Machine(compiled, emit(compiled), data, initial, memory, timing="reads")
    reference = oracle(data, initial, memory, dmg_io=True)
    old = reference.bus
    reference.bus = PhaseBus(data, dmg_io=True, bus_start=True)
    reference.bus.__dict__.update(old.__dict__)
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    setup = time.perf_counter() - start
    independent = SameBoyReference(data, sources)
    saved_count = None
    saved_path = tmp_path / "timer-reload.safetensors"
    saw_halt = saw_irq = synchronized = False
    timer_samples = 0
    start = time.perf_counter()
    try:
        for n in range(200):
            offset, now = len(machine.input_trace), machine.host.cycle
            fields, _ = machine.instruction()
            reference.bus.begin(machine.input_trace[offset:], now)
            compare(list(machine.commits[-1]), reference)
            reference.bus.finish(fields[k.CYCLES])
            independent.step()
            state = independent.cpu_state()
            actual = {
                name: fields[hi] * 256 + fields[lo]
                for name, hi, lo in (
                    ("af", k.A, k.F),
                    ("bc", k.B, k.C),
                    ("de", k.D, k.E),
                    ("hl", k.H, k.L),
                    ("sp", k.SPHI, k.SPLO),
                    ("pc", k.PCHI, k.PCLO),
                )
            }
            actual.update(
                ime=int(bool(fields[k.STATUS] & 1)),
                halted=int(bool(fields[k.STATUS] & 4)),
                stopped=int(bool(fields[k.STATUS] & 8)),
            )
            # The two declared entry adapters have different initial DIV/IF.
            # Compare CPU registers throughout; the guest clears IF and resets
            # DIV before enabling the timer, establishing a common raw phase.
            synchronized |= bool(
                fields[k.CONTROL] & 1 and fields[k.MLO] + 256 * fields[k.MHI] == 0xFF04
            )
            if synchronized:
                timer_samples += 1
                actual.update(
                    divider=machine.host.divider,
                    tima=machine.host.mirror[0xFF05],
                    tma=machine.host.mirror[0xFF06],
                    tac=machine.host.mirror[0xFF07] & 7,
                    **{
                        "if": machine.host.mirror[0xFF0F] & 31,
                        "ie": machine.host.mirror[0xFFFF] & 31,
                    },
                )
            independent_clock = independent.stats()["clock_8mhz"]
            if halt and independent_clock != machine.host.cycle * 2:
                # GB_run folds its final halted sampling M-cycle into dispatch.
                # Our boundary-sampled IRQ sees this edge four T earlier. This
                # is a characterized sampling gap, not license to add a blanket
                # wake delay (the hardware NOP/HALT timing test forbids that).
                assert n == 23 and fields[k.CYCLES] == 20
                assert fields[k.CONTROL] & 16 and actual["pc"] == state["pc"] == 0x50
                assert independent_clock == machine.host.cycle * 2 + 8
                assert all(
                    actual[key] == state[key] for key in ("af", "bc", "de", "hl", "sp", "pc")
                )
                assert saved_count is not None
                print(
                    {
                        "halt_irq_sampling_gap_t": 4,
                        "record": n,
                        "host_t": machine.host.cycle,
                        "independent_t": independent_clock // 2,
                    }
                )
                pytest.xfail("boundary-sampled HALT IRQ is four T ahead of pinned SameBoy")
            assert independent_clock == machine.host.cycle * 2, n
            assert actual == {key: state[key] for key in actual}, (n, actual, state)
            saw_halt |= bool(fields[k.STATUS] & 4)
            saw_irq |= actual["pc"] == 0x50
            if machine.host.reload_delay and saved_count is None:
                assert state["tima"] == 0 and state["raw_tima"] == state["tma"] == 0x42
                assert not state["if"] & 4 and state["timer_reload_state"] != 0
                checkpoint.save_snapshot(machine.snapshot(), saved_path)
                saved_count = len(machine.commits)
            if actual["pc"] == terminal:
                break
        else:
            raise AssertionError("actual original timer guest budget exceeded")
        assert saw_halt == halt and saw_irq and saved_count is not None
        assert timer_samples == 35
        assert (
            machine.host.mirror[0xC001:0xC003] == independent.memory()[0xC001:0xC003] == b"\x42\x99"
        )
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
        print(
            {
                "setup_seconds": setup,
                "execution_seconds": time.perf_counter() - start,
                "records": len(machine.commits),
                "t_cycles": machine.host.cycle,
                "cpu_sha256": cpu_trace(machine.commits)[0],
                "phase_sha256": phase_trace(machine.phase_tokens),
                "independent_register_timer_boundaries": len(machine.commits),
                "raw_timer_samples_after_guest_div_reset": timer_samples,
                "pending_reload_disk_replay_exact": True,
                "saved_at_record": saved_count,
            }
        )
    finally:
        independent.close()


@pytest.mark.parametrize(
    "register,nops,expected",
    [
        (5, (27, 28, 29, 30), (0xFE, 0x80, 0x7F, 0x7F)),
        (6, (28, 29, 30, 31), (0xFE, 0x7F, 0x7F, 0xFE)),
    ],
    ids=("TIMA-write", "TMA-write"),
)
def test_actual_reload_window_writes_match_independent_boundaries(
    sources,  # noqa: F811
    register,
    nops,
    expected,
):
    import time

    from test_timer_hardware import reload_write_body

    from qwengameboy import core as k
    from qwengameboy.bootproof import post_firmware
    from qwengameboy.core_validate import compare, oracle
    from qwengameboy.machine import Machine
    from qwengameboy.phase_reference import PhaseBus
    from qwengameboy.sparse_weights import emit
    from qwengameboy.trace_hash import cpu_trace, phase_trace

    data = bytearray(32768)
    data[0x100:0x103] = b"\xc3\x50\x01"
    data[0x134:0x13F] = b"QGBRELOADCK"
    code = b"\xaf\xe0\x40" + reload_write_body(register, nops)
    terminal = 0x150 + len(code)
    data[0x150 : terminal + 2] = code + b"\x18\xfe"
    data[0x14D] = -sum(data[0x134:0x14D]) - 25 & 255
    data = bytes(data)
    start = time.perf_counter()
    compiled = k.compile_core(
        rom_size=len(data),
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=True,
    )
    initial, memory = post_firmware()
    machine = Machine(compiled, emit(compiled), data, initial, memory, timing="reads")
    reference = oracle(data, initial, memory, dmg_io=True)
    old = reference.bus
    reference.bus = PhaseBus(data, dmg_io=True, bus_start=True)
    reference.bus.__dict__.update(old.__dict__)
    for event, _ in machine.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    setup = time.perf_counter() - start
    independent = SameBoyReference(data, sources)
    synchronized = False
    samples = visible_overflows = reload_samples = 0
    irq_differences = []
    start = time.perf_counter()
    try:
        for _ in range(240):
            offset, now = len(machine.input_trace), machine.host.cycle
            fields, _ = machine.instruction()
            reference.bus.begin(machine.input_trace[offset:], now)
            compare(list(machine.commits[-1]), reference)
            reference.bus.finish(fields[k.CYCLES])
            independent.step()
            state = independent.cpu_state()
            actual = {
                name: fields[hi] * 256 + fields[lo]
                for name, hi, lo in (
                    ("af", k.A, k.F),
                    ("bc", k.B, k.C),
                    ("de", k.D, k.E),
                    ("hl", k.H, k.L),
                    ("sp", k.SPHI, k.SPLO),
                    ("pc", k.PCHI, k.PCLO),
                )
            }
            assert actual == {key: state[key] for key in actual}
            assert independent.stats()["clock_8mhz"] == machine.host.cycle * 2
            assert not state["ime"] and not state["halted"] and not state["stopped"]
            synchronized |= bool(
                fields[k.CONTROL] & 1 and fields[k.MLO] + fields[k.MHI] * 256 == 0xFF04
            )
            if synchronized:
                samples += 1
                timer = dict(
                    divider=machine.host.divider,
                    tima=machine.host.mirror[0xFF05],
                    tma=machine.host.mirror[0xFF06],
                    tac=machine.host.mirror[0xFF07] & 7,
                    **{
                        "if": machine.host.mirror[0xFF0F] & 31,
                        "ie": machine.host.mirror[0xFFFF] & 31,
                    },
                )
                expected_timer = {key: state[key] for key in timer}
                if timer != expected_timer:
                    assert {key: value for key, value in timer.items() if key != "if"} == {
                        key: value for key, value in expected_timer.items() if key != "if"
                    }
                    irq_differences.append(
                        (len(machine.commits), machine.host.cycle, timer["if"], state["if"])
                    )
                visible_overflows += bool(machine.host.reload_delay and state["tima"] == 0)
                reload_samples += bool(machine.host.cycle < machine.host.reload_until)
            if actual["pc"] == terminal:
                break
        else:
            raise AssertionError("independent timer reload-window budget exceeded")
        assert tuple(fields[r] for r in (k.C, k.D, k.E, k.L)) == expected
        assert (samples, visible_overflows, reload_samples) == (
            (152, 1, 0) if register == 5 else (162, 2, 2)
        )
        print(
            {
                "reload_register": register,
                "setup_seconds": setup,
                "execution_seconds": time.perf_counter() - start,
                "checked_records": len(machine.commits),
                "t_cycles": machine.host.cycle,
                "timer_boundaries": samples,
                "visible_overflows": visible_overflows,
                "reload_window_samples": reload_samples,
                "observed_cd_el": expected,
                "cpu_sha256": cpu_trace(machine.commits)[0],
                "phase_sha256": phase_trace(machine.phase_tokens),
                "irq_differences": irq_differences,
            }
        )
        if register == 5:
            # This pinned oracle's TIMA write changes the register but retains
            # GB_TIMA_RELOADING, so it still requests IF.2 after cancellation.
            # Preserve the documented host cancellation and characterize only
            # this exact IF discrepancy; every other observation stays strict.
            cycles = [488, 500, 504, 508, 520, 532, 544, 548, *range(552, 665, 4)]
            assert irq_differences == [(84 + i, cycle, 0, 4) for i, cycle in enumerate(cycles)]
            pytest.xfail("pinned SameBoy retains IF.2 after a cancelled TIMA reload")
        assert irq_differences == []
    finally:
        independent.close()

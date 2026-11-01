import threading

import pytest
from test_async_link import checked_driver

from qwengameboy import checkpoint, core
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.native_backend import parallel_numeric_region
from qwengameboy.native_runtime import native_machine
from qwengameboy.parallel_link import ParallelCommitMachines, ParallelPhaseMachines
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module", params=[(False, False), (True, False), (False, True), (True, True)])
def circuit(request):
    bus_start, packet = request.param
    compiled = core.compile_core(
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
        feedback=packet,
        phase_feedback=packet,
    )
    return emit(compiled)


@pytest.fixture(params=[ParallelCommitMachines, ParallelPhaseMachines])
def scheduler_class(request):
    return request.param


def machines(weights, programs):
    compiled = checkpoint.descriptor(weights)
    return [native_machine(compiled, weights, p) for p in programs]


def exact(serial, parallel):
    assert serial.states == parallel.states
    assert serial.link.edges == parallel.link.edges
    for left, right in zip(serial.machines, parallel.machines, strict=True):
        assert left.commits == right.commits
        assert left.input_trace == right.input_trace
        assert left.phase_tokens == right.phase_tokens
        assert left.host.snapshot() == right.host.snapshot()
        assert left.backend.position == right.backend.position
        assert left.backend.next_token == right.backend.next_token
        assert same_state(left.backend.snapshot(), right.backend)


@pytest.mark.parametrize("one_tap", [False, True])
@pytest.mark.parametrize("asymmetric", [False, True])
def test_parallel_commits_match_serial_independent_cpu_and_safe_pending_disk(
    circuit, tmp_path, one_tap, asymmetric, scheduler_class
):
    weights = compact(circuit) if one_tap else circuit
    programs = [b"\x06\x03\x05\x20\xfd\xea\x00\xc0\x10\x00"] * 2
    if asymmetric:
        programs[1] = b"\x00\x01\x34\x12\x3e\x2a\xea\x00\xc0\x10\x00"
    serial = PhasedLinkedMachines(*machines(weights, programs))
    with scheduler_class(*machines(weights, programs)) as parallel:
        serial_step, *_ = checked_driver(serial, programs)
        parallel_step, *_ = checked_driver(parallel, programs)
        assert serial_step() == parallel_step()
        exact(serial, parallel)
        path = tmp_path / "pending.safetensors"
        checkpoint.save_snapshot(parallel.snapshot(), path)
        fresh = PhasedLinkedMachines(*machines(weights, programs))
        fresh.restore(checkpoint.load_snapshot(path))
        for _ in range(24):
            expected = serial_step()
            assert parallel_step() == fresh.step() == expected
            exact(serial, parallel)
            exact(serial, fresh)
            if not expected:
                break
        else:
            pytest.fail("finite paired CPU program did not terminate")
        if not asymmetric:
            assert parallel.parallel_commits > 0
    parallel.close()
    with pytest.raises(RuntimeError, match="closed"):
        parallel.step()


def test_parallel_profile_exclusion_precedes_any_cpu_or_host_mutation(circuit, scheduler_class):
    programs = [b"\x00\x10\x00"] * 2
    with scheduler_class(*machines(circuit, programs)) as parallel:
        backend = parallel.machines[0].backend
        saved = parallel.snapshot()
        backend.profile_start()
        try:
            with pytest.raises(ValueError, match="profiling disabled"):
                parallel.step()
        finally:
            backend.profile_stop()
        for m, original in zip(parallel.machines, saved["machines"], strict=True):
            assert same_state(original["cpu"], m.backend)
            assert m.backend.position == original["cpu"]["position"]
            assert m.host.snapshot() == original["host"]
        assert not parallel.failed
        with parallel_numeric_region():
            with pytest.raises(ValueError, match="cannot overlap"):
                backend.profile_start()
            with pytest.raises(ValueError, match="cannot overlap"):
                backend.profile_stop()
        assert parallel.step()


@pytest.mark.parametrize("error_type", [RuntimeError, KeyboardInterrupt])
def test_worker_failure_settles_other_commit_before_return_and_allows_restore(
    circuit, error_type, scheduler_class
):
    programs = [b"\x00\x10\x00"] * 2
    with scheduler_class(*machines(circuit, programs)) as parallel:
        saved = parallel.snapshot()
        original = parallel.transition
        barrier, settled = threading.Barrier(2, timeout=5), threading.Event()

        def transition(i):
            if parallel.states[i]["stage"] == "commit":
                barrier.wait()
                if i == 0:
                    raise error_type("intentional worker failure")
                result = original(i)
                settled.set()
                return result
            return original(i)

        parallel.transition = transition
        with pytest.raises(error_type, match="intentional worker failure"):
            parallel.step()
        assert settled.is_set() and parallel.failed
        with pytest.raises(RuntimeError, match="stopped"):
            parallel.step()
        parallel.transition = original
        parallel.restore(saved)
        assert parallel.step()


def test_shared_executor_rejects_without_starting_workers(circuit, scheduler_class):
    left, right = machines(circuit, [b"\x00", b"\x00"])
    right.backend = left.backend
    with pytest.raises(ValueError, match="isolated"):
        ParallelCommitMachines(left, right)


@pytest.mark.parametrize("one_tap", [False, True])
def test_actual_serial_bytes_and_pending_cable_replay_use_parallel_commits(
    circuit, tmp_path, monkeypatch, one_tap, scheduler_class
):
    import test_async_link

    weights = compact(circuit) if one_tap else circuit
    created = []

    def scheduler(left, right):
        result = scheduler_class(left, right)
        created.append(result)
        return result

    monkeypatch.setattr(test_async_link, "PhasedLinkedMachines", scheduler)
    monkeypatch.setattr(test_async_link, "Machine", native_machine)
    try:
        test_async_link.test_asymmetric_actual_serial_and_mid_instruction_cable_disk_replay(
            (checkpoint.descriptor(weights), weights), tmp_path
        )
        assert any(pair.parallel_commits for pair in created)
    finally:
        for pair in created:
            pair.close()


def test_timer_irq_and_ack_stack_schedules_retain_independent_oracles(
    circuit, monkeypatch, scheduler_class
):
    import test_async_link

    created = []

    def scheduler(left, right):
        result = scheduler_class(left, right)
        created.append(result)
        return result

    monkeypatch.setattr(test_async_link, "PhasedLinkedMachines", scheduler)
    monkeypatch.setattr(test_async_link, "Machine", native_machine)
    try:
        compiled = checkpoint.descriptor(circuit), circuit
        test_async_link.test_independent_irq_ack_stack_and_data_read_schedules(compiled)
        test_async_link.test_halted_peer_timer_irq_wakes_on_shared_clock(compiled)
    finally:
        for pair in created:
            pair.close()


def test_mixed_sampling_and_protocol_peers_keep_exact_divider_reads(
    circuit, monkeypatch, tmp_path, scheduler_class
):
    import test_async_link

    created = []

    def scheduler(left, right):
        result = scheduler_class(left, right)
        created.append(result)
        return result

    monkeypatch.setattr(test_async_link, "PhasedLinkedMachines", scheduler)
    monkeypatch.setattr(test_async_link, "Machine", native_machine)
    try:
        test_async_link.test_mixed_sampling_reads_div_edge_and_replays_complete_numeric_state(
            (checkpoint.descriptor(circuit), circuit), tmp_path
        )
    finally:
        for pair in created:
            pair.close()


@pytest.mark.parametrize("atomic", [False, True])
def test_parallel_phase_commands_keep_host_and_cable_on_owner(circuit, monkeypatch, atomic):
    owner = threading.get_ident()
    programs = [b"\x76" if atomic else b"\x3e\x2a\xea\x00\xc0\x18\xfb"] * 2
    weights = compact(circuit)
    serial = PhasedLinkedMachines(*machines(weights, programs))
    workers, hardware = set(), []
    with ParallelPhaseMachines(*machines(weights, programs)) as parallel:
        if atomic:
            serial.enable_forward_tapes(atomic=True)
            parallel.enable_forward_tapes(atomic=True)
        original = parallel.tensor_command

        def command(i, inputs):
            workers.add(threading.get_ident())
            return original(i, inputs)

        monkeypatch.setattr(parallel, "tensor_command", command)

        host_ids = {id(m.host) for m in parallel.machines}

        def owned(cls, name):
            method = getattr(cls, name)

            def call(target, *args, **kwargs):
                if id(target) in host_ids or target is parallel.link:
                    assert threading.get_ident() == owner, name
                    hardware.append(name)
                return method(target, *args, **kwargs)

            monkeypatch.setattr(cls, name, call)

        owned(type(parallel.link), "tick")
        for name in ("write", "tick", "bus_flags"):
            owned(type(parallel.machines[0].host), name)
        serial_step, *_ = checked_driver(serial, programs)
        parallel_step, *_ = checked_driver(parallel, programs)
        for _ in range(32):
            assert serial_step() == parallel_step()
            exact(serial, parallel)
        assert workers - {owner}
        assert "tick" in hardware
        if not atomic:
            assert "write" in hardware
        assert parallel.parallel_phases > 0
        if atomic:
            assert any(tape.atomic_records for tape in parallel.forward_tapes)


@pytest.mark.parametrize("error_type", [RuntimeError, KeyboardInterrupt])
def test_phase_worker_failure_joins_peer_and_restores_exactly(circuit, error_type):
    programs = [b"\x00\x18\xfd"] * 2
    with ParallelPhaseMachines(*machines(circuit, programs)) as parallel:
        saved = parallel.snapshot()
        original = parallel.tensor_command
        barrier, settled = threading.Barrier(2, timeout=5), threading.Event()

        def command(i, inputs):
            barrier.wait()
            if i == 0:
                raise error_type("intentional phase failure")
            result = original(i, inputs)
            settled.set()
            return result

        parallel.tensor_command = command
        with pytest.raises(error_type, match="intentional phase failure"):
            parallel.step()
        assert settled.is_set() and parallel.failed
        with pytest.raises(RuntimeError, match="failed"):
            parallel.snapshot()
        parallel.tensor_command = original
        parallel.restore(saved)
        serial = PhasedLinkedMachines(*machines(circuit, programs))
        assert serial.step() == parallel.step()
        exact(serial, parallel)


def test_pending_halt_io_flushes_on_owner_before_parallel_wake(circuit, monkeypatch):
    from qwengameboy.halt_tima import HaltTIMA, enable

    owner = threading.get_ident()
    weights = compact(circuit)
    programs = [b"\x3e\x01\xea\xff\xff\x76\x00\x10\x00"] * 2
    serial = PhasedLinkedMachines(*machines(weights, programs))
    with ParallelPhaseMachines(*machines(weights, programs)) as parallel:
        for scheduler in (serial, parallel):
            for machine in scheduler.machines:
                enable(machine)
        serial_step, *_ = checked_driver(serial, programs)
        parallel_step, *_ = checked_driver(parallel, programs)
        for _ in range(80):
            assert serial_step() == parallel_step()
        exact(serial, parallel)
        assert all(m.halt_io.active and m.halt_io.pending for m in parallel.machines)
        flush = HaltTIMA.flush
        observed = []

        def owned(adapter):
            assert threading.get_ident() == owner
            observed.append(adapter)
            return flush(adapter)

        monkeypatch.setattr(HaltTIMA, "flush", owned)
        for scheduler in (serial, parallel):
            for m in scheduler.machines:
                m.host.interrupt(0, "test-irq")
        for _ in range(8):
            expected = serial_step()
            assert parallel_step() == expected
            exact(serial, parallel)
            if not expected:
                break
        else:
            pytest.fail("woken peers did not reach logical STOP")
        assert len(observed) == 4
        assert all(not m.halt_io.pending for m in parallel.machines)

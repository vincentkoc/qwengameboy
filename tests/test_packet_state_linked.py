"""Experimental paired projection, without production lineage admission.

Both peers first reach actual checked quiescent boundaries. This manual test
wraps projected CPUs and explicitly rebinds only controller model identities;
it does not make a cartridge/controller migration API available.
"""

import copy

import pytest
from test_packet_state import compile_cpu

from qwengameboy import checkpoint
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.bootproof import post_firmware
from qwengameboy.core_validate import oracle
from qwengameboy.current_sample_weights import compact
from qwengameboy.linked_actions import LinkedActionScript
from qwengameboy.linked_validation import LinkedValidation
from qwengameboy.native_runtime import native_machine
from qwengameboy.packet_state import heads, project, recurrent_hash
from qwengameboy.parallel_link import ParallelCommitMachines
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.mark.parametrize("bus_start", [False, True], ids=["end-M", "start-M"])
@pytest.mark.parametrize("parallel", [False, True], ids=["serial-dispatch", "parallel-dispatch"])
def test_quiescent_paired_packet_future_keeps_real_serial_and_pending_deadline(
    bus_start, parallel, tmp_path
):
    compiled = compile_cpu(bus_start)
    weights = compact(emit(compiled))
    old_heads, new_heads = heads(compiled), heads(compile_cpu(bus_start, True))
    programs = []
    for code in (
        "f3 3ea5 e001 3e81 e002 f002 e680 20fa f001 ea00c0 1000",
        "f3 00 00 3e3c e001 3e80 e002 f002 e680 20fa f001 ea00c0 1000",
    ):
        image, code = bytearray(32768), bytes.fromhex(code)
        image[0x100 : 0x100 + len(code)] = code
        programs.append(bytes(image))
    initial, memory = post_firmware()
    owned = []

    def construct(bank):
        machines, references, cursors = [], [], []
        for image in programs:
            machine = native_machine(checkpoint.descriptor(bank), bank, image, initial, memory)
            machine.host.divider = 0
            ref = oracle(image, initial, memory, mapper="mbc3", dmg_io=True)
            old = ref.bus
            ref.bus = PhaseBus(image, "mbc3", dmg_io=True, bus_start=bus_start)
            ref.bus.__dict__.update(old.__dict__)
            for event, _ in machine.input_trace:
                if event.address >= 0:
                    ref.bus.ram[event.address] = event.value
            machines.append(machine)
            references.append(ref)
            cursors.append(len(machine.input_trace))
        cls = ParallelCommitMachines if parallel else PhasedLinkedMachines
        scheduler = cls(*machines)
        owned.append(scheduler)
        return LinkedValidation(scheduler, references, cursors=cursors)

    try:
        source = construct(weights)
        script = LinkedActionScript(
            source,
            [
                {"masks": [0, 0], "t_cycles": 32},
                {"masks": [1, 2], "t_cycles": 5000},
            ],
        )
        for _ in range(200):
            assert script.before_step()
            assert source.step()
            script.checked_step()
            if source.scheduler.machines[0].host.cycle >= 64 and all(
                state["stage"] == "boundary" for state in source.scheduler.states
            ):
                break
        else:
            pytest.fail("bounded original peers never reached a quiescent common boundary")
        assert source.scheduler.machines[0].host.cycle < 512
        assert script.index == 1 and script.deadline is not None
        original = source.snapshot()
        original["controller"] = script.snapshot()
        converted = copy.deepcopy(original)
        receipts, packet_weights = [], None
        for i, state in enumerate(original["linked"]["machines"]):
            assert (
                not state["decoder"]
                and state["pending_events"] is None
                and not state["read_elapsed"]
            )
            bank, cpu, receipt = project(weights, state["cpu"])
            packet_weights = bank
            converted["linked"]["machines"][i]["cpu"] = cpu.snapshot()
            receipts.append(receipt)
        assert receipts[0]["target_model_hash"] == receipts[1]["target_model_hash"]
        binding = list(converted["controller"]["binding"])
        for i, receipt in enumerate(receipts):
            binding[i * 6] = receipt["target_model_hash"]
        converted["controller"]["binding"] = tuple(binding)
        destination = construct(packet_weights)
        destination.restore(converted)
        other_script = LinkedActionScript.restore(destination, converted["controller"])
        assert (
            other_script.deadline == script.deadline and other_script.completed == script.completed
        )
        assert all(r["cpu_execution"] is False for r in receipts)
        reloaded = False
        for _ in range(2000):
            assert script.before_step() and other_script.before_step()
            assert source.step() == destination.step()
            script.checked_step()
            other_script.checked_step()
            assert source.checked == destination.checked and source.cursors == destination.cursors
            assert source.scheduler.states == destination.scheduler.states
            assert source.scheduler.link.edges == destination.scheduler.link.edges
            assert script.deadline == other_script.deadline
            assert script.completed == other_script.completed and script.index == other_script.index
            for i, (left, right) in enumerate(
                zip(source.scheduler.machines, destination.scheduler.machines)
            ):
                assert left.commits == right.commits and left.phase_tokens == right.phase_tokens
                assert left.input_trace == right.input_trace
                assert left.host.snapshot() == right.host.snapshot()
                if source.scheduler.states[i]["stage"] == "boundary":
                    assert recurrent_hash(left.backend, old_heads) == recurrent_hash(
                        right.backend, new_heads
                    )
            if (
                not reloaded
                and source.scheduler.machines[0].host.cycle >= 1024
                and any(s["stage"] != "boundary" for s in destination.scheduler.states)
            ):
                saved = destination.snapshot()
                saved["controller"] = other_script.snapshot()
                path = tmp_path / "packet-cable.safetensors"
                checkpoint.save_snapshot(saved, path)
                destination = construct(packet_weights)
                saved = checkpoint.load_snapshot(path)
                destination.restore(saved)
                other_script = LinkedActionScript.restore(destination, saved["controller"])
                reloaded = True
            if all(state["finished"] for state in source.scheduler.states):
                break
        else:
            pytest.fail("bounded original paired serial transfer did not finish")
        assert reloaded
        assert source.scheduler.link.edges == 8
        assert [m.host.mirror[0xC000] for m in source.scheduler.machines] == [0x3C, 0xA5]
        assert [m.host.mirror[0xC000] for m in destination.scheduler.machines] == [0x3C, 0xA5]
        assert (
            original["controller"]["binding"][0] == source.scheduler.machines[0].backend.model_hash
        )
        assert (
            original["controller"]["binding"][6] == source.scheduler.machines[1].backend.model_hash
        )
    finally:
        for scheduler in owned:
            if isinstance(scheduler, ParallelCommitMachines):
                scheduler.close()

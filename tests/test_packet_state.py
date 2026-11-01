import copy
from dataclasses import replace

import numpy as np
import pytest

from qwengameboy import checkpoint, core
from qwengameboy.bootproof import post_firmware, validate
from qwengameboy.core_validate import oracle
from qwengameboy.current_sample_weights import compact
from qwengameboy.native_runtime import native_machine
from qwengameboy.packet_state import heads, project, recurrent_hash
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


def compile_cpu(bus_start, packet=False):
    return core.compile_core(
        ((0, "rom"), (0xC000, "ram"), (0xFF00, "ram"), (0xFF80, "ram")),
        32768,
        "mbc3",
        True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
        feedback=packet,
        phase_feedback=packet,
    )


@pytest.fixture(scope="module", params=[False, True], ids=["end-M", "start-M"])
def circuit(request):
    c = compile_cpu(request.param)
    return c, compact(emit(c)), heads(c), heads(compile_cpu(request.param, True))


def prepared(circuit, case):
    _, weights, _, _ = circuit
    image = bytearray(32768)
    initial, memory = post_firmware()
    if case == "arithmetic":
        code, prefix = "3e 01 06 05 80 05 20 fc ea 00 c0 10 00", 8
    elif case == "ram":
        code, prefix = "3e 3c ea 00 c0 3e 10 ea 01 c0 af ea 02 c0 3e 07 c3 00 c0", 7
    elif case == "bank":
        code, prefix = "3e 00 ea 00 20 c3 00 40", 2
        image[0x4000:0x4008] = bytes.fromhex("3e 09 ea 00 c0 10 00 00")
    elif case == "eram":
        code = "3e0a ea0000 3e11 ea00a0 3e01 ea0040 3e22 ea00a0 3e00 ea0040 fa00a0 ea00c0 3e01 ea0040 fa00a0 ea01c0 1000"
        prefix = 8
    else:
        code, prefix = "fb 00 76 f0 05 ea 00 c0 10 00", 5 if case == "halted-timer" else 2
        image[0x50] = 0xD9
        initial[core.IE] = 4
        memory.update({0xFFFF: 4, 0xFF05: 252, 0xFF06: 42, 0xFF07: 5})
    code = bytes.fromhex(code)
    image[0x100 : 0x100 + len(code)] = code
    image = bytes(image)
    source = native_machine(checkpoint.descriptor(weights), weights, image, initial, memory)
    source.host.divider = 0
    if case == "halted-timer":
        from qwengameboy.halt_tima import enable

        enable(source)
    reference = oracle(image, initial, memory, mapper="mbc3", dmg_io=True)
    old_bus = reference.bus
    reference.bus = PhaseBus(image, "mbc3", dmg_io=True, bus_start=circuit[0].tables["bus_start"])
    reference.bus.__dict__.update(old_bus.__dict__)
    for event, _ in source.input_trace:
        if event.address >= 0:
            reference.bus.ram[event.address] = event.value
    validate(source, image, prefix, reference=reference)
    if case == "halted-timer":
        assert source.halt_io.active and 0xFF05 in source.halt_io.pending
    return source, reference, image, initial, memory


@pytest.mark.parametrize("case", ["arithmetic", "ram", "bank", "timer", "halted-timer"])
def test_projected_packet_cpu_keeps_every_access_and_recurrent_bit_then_fresh_disk(
    circuit, case, tmp_path
):
    source, reference, image, initial, memory = prepared(circuit, case)
    _, weights, old_heads, new_heads = circuit
    saved = source.snapshot()
    before = recurrent_hash(source.backend, old_heads)
    target_weights, target, receipt = project(weights, saved["cpu"])
    assert recurrent_hash(source.backend, old_heads) == before
    assert recurrent_hash(target, new_heads) == before == receipt["shared_recurrent_sha256"]
    assert all(not np.any(s["history"]) for s in target.state)
    assert receipt["cpu_execution"] is False and receipt["host_or_controller_migration"] is False
    machine = native_machine(
        checkpoint.descriptor(target_weights), target_weights, image, initial, memory
    )
    projected = copy.deepcopy(saved)
    projected["cpu"] = target.snapshot()
    machine.restore(projected)
    target_reference = copy.deepcopy(reference)
    for step in range(200):
        validate(source, image, 1, reference=reference)
        validate(machine, image, 1, reference=target_reference)
        assert source.commits == machine.commits
        assert source.phase_tokens == machine.phase_tokens
        assert source.host.snapshot() == machine.host.snapshot()
        if source.halt_io is not None:
            assert source.halt_io.snapshot() == machine.halt_io.snapshot()
        assert recurrent_hash(source.backend, old_heads) == recurrent_hash(
            machine.backend, new_heads
        )
        if step == 0:
            path = tmp_path / "packet-future.safetensors"
            checkpoint.save_snapshot(machine.snapshot(), path)
            fresh = native_machine(
                checkpoint.descriptor(target_weights), target_weights, image, initial, memory
            )
            fresh.restore(checkpoint.load_snapshot(path))
            machine = fresh
        if source.commits[-1][core.FIELDS.index(core.STATUS)] % 256 & 8:
            break
    else:
        pytest.fail("bounded projected original program did not STOP")
    assert machine.backend.position < source.backend.position
    if case == "ram":
        assert machine.host.mirror[0xC000:0xC003] == bytes.fromhex("3c 10 00")
    elif case == "eram":
        assert machine.host.mirror[0xC000:0xC002] == bytes.fromhex("11 22")
    else:
        assert machine.host.mirror[0xC000] == reference.bus.ram[0xC000]


@pytest.mark.parametrize("bus_start", [False, True], ids=["end-M", "start-M"])
def test_distinct_cartridge_ram_banks_with_shared_legacy_labels(bus_start, tmp_path):
    c = core.compile_core(
        ((0xC000, "ram"), (0xFF00, "ram"), (0xFF80, "ram"), (0xA000, "eram0"), (0xA000, "eram1")),
        32768,
        "mbc3",
        True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    target = core.compile_core(
        c.tables["pages"],
        32768,
        "mbc3",
        True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
        feedback=True,
        phase_feedback=True,
    )
    test_projected_packet_cpu_keeps_every_access_and_recurrent_bit_then_fresh_disk(
        (c, compact(emit(c)), heads(c), heads(target)), "eram", tmp_path
    )


def test_projection_runs_no_reference_or_numeric_forward(circuit, monkeypatch):
    from qwengameboy.feedback import NativeFeedbackExecutor
    from qwengameboy.native_backend import NativeExecutor
    from qwengameboy.reference import CPU

    source, _, _, _, _ = prepared(circuit, "arithmetic")

    def forbidden(*_args, **_kwargs):
        pytest.fail("state projection must not execute either CPU")

    for cls, method in (
        (CPU, "step"),
        (NativeExecutor, "forward"),
        (NativeFeedbackExecutor, "forward"),
    ):
        monkeypatch.setattr(cls, method, forbidden)
    _, target, receipt = project(circuit[1], source.backend.snapshot())
    assert target.position == source.backend.position
    assert receipt["all_recurrent_bits_retained"] is True


@pytest.mark.parametrize("damage", ["identity", "position", "pending", "nan", "dtype", "heads"])
def test_malformed_or_pending_source_rejects_without_caller_mutation(circuit, damage):
    source, _, _, _, _ = prepared(circuit, "arithmetic")
    saved = source.backend.snapshot()
    if damage == "identity":
        saved["model_hash"] = "0" * 64
    elif damage == "position":
        saved["position"] = True
    elif damage == "pending":
        saved["next_token"] = core.FEEDBACK
    elif damage == "nan":
        saved["state"][0]["history"][0, 0] = np.nan
    elif damage == "dtype":
        saved["state"][0]["history"] = saved["state"][0]["history"].astype(np.float64)
    else:
        state = next(s for s in saved["state"] if s["recurrent"])
        state["recurrent"].pop(next(iter(state["recurrent"])))
    before = recurrent_hash(source.backend, circuit[2])
    with pytest.raises(ValueError, match="projection"):
        project(circuit[1], saved)
    assert recurrent_hash(source.backend, circuit[2]) == before


def test_noncanonical_coefficients_and_wrong_address_gates_reject(circuit):
    source, _, _, _, _ = prepared(circuit, "arithmetic")
    weights = circuit[1]
    tensors = dict(weights.weights)
    value = tensors["model.norm.weight"].clone()
    value[0] += 1
    tensors["model.norm.weight"] = value
    with pytest.raises(ValueError, match="coefficients"):
        project(replace(weights, weights=tensors), source.backend.snapshot())
    with pytest.raises(ValueError, match="coefficients|metadata"):
        project(weights, source.backend.snapshot(), compact_address_gates=False)


def test_legacy_missing_false_bus_flags_keep_exact_coefficient_validation(circuit):
    source, _, _, _, _ = prepared(circuit, "arithmetic")
    weights = circuit[1]
    metadata = {
        k: v for k, v in weights.machine.items() if k not in ("bus_start", "split_bus") or v
    }
    _, target, receipt = project(replace(weights, machine=metadata), source.backend.snapshot())
    assert receipt["canonical_source_coefficients_verified"] is True
    assert target.position == source.backend.position


@pytest.mark.parametrize("damage", ["epsilon", "layers", "inert", "extra"])
def test_full_artifact_admission_includes_config_and_inert_coefficients(circuit, damage):
    source, _, _, _, _ = prepared(circuit, "arithmetic")
    weights = circuit[1]
    if damage == "epsilon":
        changed = replace(weights, config=dict(weights.config, rms_norm_eps=0.5))
    elif damage == "layers":
        changed = replace(weights, chip_layers=True)
    else:
        tensors = dict(weights.weights)
        if damage == "extra":
            tensors["unused"] = tensors["model.norm.weight"]
        else:
            name = f"model.layers.{weights.chip_layers}.input_layernorm.weight"
            # The stock loader normally creates the blank final attention
            # layer. An injected coefficient must not be ignored by native.
            tensors[name] = tensors.get(name, tensors["model.norm.weight"]).clone()
            tensors[name][0] += 1
        changed = replace(weights, weights=tensors)
    with pytest.raises(ValueError, match="configuration|coefficients"):
        project(changed, source.backend.snapshot())


def test_projected_packet_actual_stock_hf_greedy_feedback_and_recurrence():
    import torch
    from transformers.cache_utils import DynamicCache

    from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor, StockExecutor
    from qwengameboy.stock_loader import from_circuit

    torch.set_num_threads(1)
    c = compile_cpu(False)
    weights = compact(emit(c))
    source, reference, image, initial, memory = prepared((c, weights, None, None), "arithmetic")
    target_weights, target, _ = project(weights, source.backend.snapshot())

    class Recorded(NativeFeedbackExecutor):
        def forward(self, token):
            result = super().forward(token)
            self.calls.append(
                (
                    token,
                    result,
                    copy.deepcopy(self.feedback_pending),
                    copy.deepcopy(self.feedback_trace),
                )
            )
            return result

        def __init__(self, weights):
            self.calls = []
            super().__init__(weights)

    machine = FeedbackMachine(
        checkpoint.descriptor(target_weights),
        target_weights,
        image,
        initial,
        memory,
        backend=Recorded,
        timing="reads",
    )
    saved = source.snapshot()
    saved["cpu"] = target.snapshot()
    machine.restore(saved)
    machine.backend.calls.clear()
    stock = StockExecutor(from_circuit(target_weights))
    stock.cache = DynamicCache(config=stock.model.config)
    # This is explicit checkpoint restoration of actual emitted recurrence,
    # without a reference RAM image or interpreter-generated register values.
    for i, state in enumerate(target.state):
        conv = torch.from_numpy(state["history"]).unsqueeze(0).to(torch.bfloat16)
        recurrent = torch.zeros(1, stock.model.config.linear_num_value_heads, 128, 128)
        for head, value in state["recurrent"].items():
            recurrent[0, head].copy_(torch.from_numpy(value))
        layer = stock.cache.layers[i]
        layer.lazy_initialization(conv_states=conv, recurrent_states=recurrent, conv_kernel_size=1)
        layer.conv_states[0].copy_(conv)
        layer.recurrent_states[0].copy_(recurrent)
        layer.has_previous_state[0] = True
    stock.position, stock.next_token = target.position, target.next_token
    validate(machine, image, 2, reference=copy.deepcopy(reference))
    for token, expected, pending, trace in machine.backend.calls:
        assert stock.forward(token) == expected
        for actual, value in ((stock.feedback_pending, pending), (stock.feedback_trace, trace)):
            if value is None:
                assert actual is None
            else:
                assert np.array_equal(
                    actual.float().numpy().reshape(-1).view(np.uint32), value.view(np.uint32)
                )
    assert stock.position == machine.backend.position
    for i, state in enumerate(machine.backend.state):
        for head, value in state["recurrent"].items():
            actual = stock.cache.layers[i].recurrent_states[0][0, head].float().numpy()
            assert np.array_equal(actual.view(np.uint32), value.view(np.uint32))

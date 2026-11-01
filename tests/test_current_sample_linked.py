import copy

import pytest
from test_async_link import checked_driver

from qwengameboy import checkpoint, core
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.current_sample_linked import checked_lineage, project_document
from qwengameboy.current_sample_state import numeric_hash
from qwengameboy.linked_actions import LinkedActionScript
from qwengameboy.linked_proof import save_private
from qwengameboy.linked_validation import LinkedValidation
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.native_runtime import native_machine
from qwengameboy.sparse_weights import emit

PROGRAMS = [
    p.ljust(32768, b"\0") for p in (b"\xf0\0\xea\0\xc0\x18\xf9", b"\0\xf0\0\xea\0\xc0\x18\xf8")
]
MEMORY = [{0xFF00: 0x20}, {0xFF00: 0x20}]


@pytest.fixture(scope="module", params=[False, True], ids=("token", "packet"))
def circuit(request):
    return emit(
        core.compile_core(
            rom_size=32768,
            bus_control=True,
            timed_reads=True,
            timed_fetches=True,
            timed_writes=True,
            dmg_io=True,
            feedback=request.param,
            phase_feedback=request.param,
        )
    )


def driver(weights, programs=PROGRAMS, memory=MEMORY):
    machines = [
        native_machine(checkpoint.descriptor(weights), weights, p, memory=memory)
        for p, memory in zip(programs, memory, strict=True)
    ]
    scheduler = PhasedLinkedMachines(*machines)
    _, refs, *_ = checked_driver(scheduler, programs, memories=memory)
    return LinkedValidation(scheduler, refs)


@pytest.fixture
def source(circuit):
    result = driver(circuit)
    actions = [{"masks": [0, 1], "t_cycles": 48}, {"masks": [1, 0], "t_cycles": 64}]
    script = LinkedActionScript(result, actions)
    assert script.before_step()
    assert result.step()
    script.checked_step()
    saved = result.snapshot()
    saved["controller"] = script.snapshot()
    assert any(s["stage"] != "boundary" for s in result.scheduler.states)
    return result, script, saved


def finish(d, script):
    for _ in range(100):
        if not script.before_step():
            return
        assert d.step()
        script.checked_step()
    pytest.fail("bounded paired action fixture did not finish")


def equal(left, right):
    assert left.checked == right.checked and left.cursors == right.cursors
    assert left.scheduler.states == right.scheduler.states
    assert left.scheduler.link.edges == right.scheduler.link.edges
    for a, b in zip(left.scheduler.machines, right.scheduler.machines, strict=True):
        assert a.commits == b.commits and a.input_trace == b.input_trace
        assert a.phase_tokens == b.phase_tokens and a.host.snapshot() == b.host.snapshot()
        assert a.backend.position == b.backend.position
        assert a.backend.next_token == b.backend.next_token
        assert numeric_hash(a.backend, newest=True) == numeric_hash(b.backend, newest=True)


def test_projected_pending_controller_and_phases_continue_exactly_on_fresh_disk(
    circuit, source, tmp_path
):
    original, old_script, saved = source
    reduced, projected = project_document(circuit, saved)
    assert projected["linked"]["states"] == saved["linked"]["states"]
    assert projected["linked"]["edges"] == saved["linked"]["edges"]
    assert projected["references"] == saved["references"]
    assert projected["checked"] == saved["checked"]
    assert projected["cursors"] == saved["cursors"]
    for name in ("actions", "completed", "index", "deadline", "started_at", "start_checked"):
        assert projected["controller"][name] == saved["controller"][name]
    assert tuple(saved["controller"]["binding"]) == old_script.binding
    path = tmp_path / "projected.safetensors"
    checkpoint.save_snapshot(projected, path)
    fresh = driver(reduced)
    fresh.restore(checkpoint.load_snapshot(path))
    script = LinkedActionScript.restore(fresh, projected["controller"])
    before = [len(m.input_trace) for m in fresh.scheduler.machines]
    assert script.before_step()
    assert before == [len(m.input_trace) for m in fresh.scheduler.machines]
    finish(original, old_script)
    finish(fresh, script)
    equal(original, fresh)
    assert script.completed == old_script.completed
    save_private(fresh, path, script)
    continued = driver(reduced)
    saved_final = checkpoint.load_snapshot(path)
    continued.restore(saved_final)
    done = LinkedActionScript.restore(continued, saved_final["controller"])
    assert done.done
    equal(fresh, continued)
    assert continued.coefficient_lineage == projected["coefficient_lineage"]
    assert checked_lineage(saved_final) == projected["coefficient_lineage"]
    assert path.stat().st_mode & 0o777 == 0o600


def test_projection_executes_neither_cpu_and_retains_source(circuit, source, monkeypatch):
    from qwengameboy.feedback import NativeFeedbackExecutor
    from qwengameboy.reference import CPU

    original, _, saved = source
    before = [numeric_hash(m.backend) for m in original.scheduler.machines]

    def forbidden(*_args, **_kwargs):
        pytest.fail("projection must not execute either CPU")

    for cls, name in (
        (CPU, "step"),
        (NativeExecutor, "forward"),
        (NativeFeedbackExecutor, "forward"),
    ):
        monkeypatch.setattr(cls, name, forbidden)
    _, projected = project_document(circuit, saved)
    assert before == [numeric_hash(m.backend) for m in original.scheduler.machines]
    for old, new in zip(saved["linked"]["machines"], projected["linked"]["machines"]):
        assert old["cpu"]["model_hash"] != new["cpu"]["model_hash"]
        assert old["host"] == new["host"] and old["commits"] == new["commits"]
    assert projected["coefficient_lineage"]["source_controller"] == saved["controller"]


@pytest.mark.parametrize(
    "damage", ["model", "prefix", "phase", "controller", "deadline", "binding", "execution"]
)
def test_tampered_lineage_rejects_before_either_peer_restore(circuit, source, monkeypatch, damage):
    reduced, document = project_document(circuit, source[2])
    lineage = document["coefficient_lineage"]
    if damage == "model":
        lineage["peers"][1]["active_model_hash"] = "0" * 64
    elif damage == "prefix":
        lineage["peers"][0]["boundary"]["generated_trace_sha256"] = "0" * 64
    elif damage == "phase":
        lineage["peers"][0]["boundary"]["phase_prefix_sha256"] = "0" * 64
    elif damage == "controller":
        document.pop("controller")
    elif damage == "deadline":
        lineage["source_controller"]["deadline"] += 4
    elif damage == "binding":
        binding = list(lineage["source_controller"]["binding"])
        binding[5] += 1
        lineage["source_controller"]["binding"] = binding
    else:
        lineage["cpu_execution"] = True
    fresh = driver(reduced)

    def forbidden(*_args, **_kwargs):
        pytest.fail("lineage must reject before destination mutation")

    for m in fresh.scheduler.machines:
        monkeypatch.setattr(m, "restore", forbidden)
    with pytest.raises(ValueError):
        fresh.restore(document)


def test_invalid_source_controller_and_repeated_projection_reject(circuit, source):
    saved = copy.deepcopy(source[2])
    saved["controller"]["deadline"] += 4
    with pytest.raises(ValueError, match="pending interval"):
        project_document(circuit, saved)
    _, projected = project_document(circuit, source[2])
    with pytest.raises(ValueError, match="original coefficient"):
        project_document(circuit, projected)


@pytest.mark.parametrize("packet", [False, True])
def test_start_of_m_pending_old_generated_record_retains_its_attribution(packet, tmp_path):
    weights = emit(
        core.compile_core(
            rom_size=32768,
            bus_control=True,
            timed_reads=True,
            timed_fetches=True,
            timed_writes=True,
            dmg_io=True,
            bus_start=True,
            feedback=packet,
            phase_feedback=packet,
        )
    )
    programs = [p.ljust(32768, b"\0") for p in (b"\x3e\x01\xea\0\xc0\x18\xfb", b"\0\x18\xfd")]
    original = driver(weights, programs)
    script = LinkedActionScript(original, [{"masks": [1, 0], "t_cycles": 96}])
    assert script.before_step()
    original.step()
    script.checked_step()
    saved = original.snapshot()
    saved["controller"] = script.snapshot()
    assert saved["linked"]["states"][0]["stage"] == "end"
    assert saved["checked"][0] + 1 == len(saved["linked"]["machines"][0]["commits"])
    reduced, converted = project_document(weights, saved)
    path = tmp_path / "pending-old-record.safetensors"
    checkpoint.save_snapshot(converted, path)
    target = driver(reduced, programs)
    target.restore(checkpoint.load_snapshot(path))
    controller = LinkedActionScript.restore(target, converted["controller"])
    finish(original, script)
    finish(target, controller)
    equal(original, target)
    assert script.completed == controller.completed
    prefix = target.coefficient_lineage["peers"][0]["boundary"]
    assert prefix["generated_commits"] == prefix["checked_commits"] + 1


def test_inflight_bit_cable_and_pending_buttons_survive_projection(circuit, tmp_path):
    programs = [
        p.ljust(32768, b"\0")
        for p in (
            b"\0\x3e\x96\xe0\x01\x3e\x81\xe0\x02\x76\xf0\x01\xea\0\xc0\x18\xfe",
            b"\x3e\x69\xe0\x01\x3e\x80\xe0\x02\x76\xf0\x01\xea\0\xc0\x18\xfe",
        )
    ]
    memory = [{0xFFFF: 8}, {0xFFFF: 8}]
    original = driver(circuit, programs, memory)
    for m in original.scheduler.machines:
        m.enable_halt_io()
    original.scheduler.enable_forward_tapes(atomic=True)
    script = LinkedActionScript(original, [{"masks": [1, 0], "t_cycles": 4300}])
    for _ in range(200):
        assert script.before_step()
        assert original.step()
        script.checked_step()
        if original.scheduler.link.edges == 1:
            break
    else:
        pytest.fail("serial fixture did not reach its first actual bit edge")
    saved = original.snapshot()
    saved["controller"] = script.snapshot()
    reduced, converted = project_document(circuit, saved)
    path = tmp_path / "inflight-cable.safetensors"
    checkpoint.save_snapshot(converted, path)
    target = driver(reduced, programs, memory)
    target.restore(checkpoint.load_snapshot(path))
    target.scheduler.enable_forward_tapes(atomic=True)
    controller = LinkedActionScript.restore(target, converted["controller"])
    for d, s in ((original, script), (target, controller)):
        for _ in range(1200):
            if not s.before_step():
                break
            assert d.step()
            s.checked_step()
        else:
            pytest.fail("serial action exceeded bounded record budget")
        assert d.scheduler.link.edges == 8
        assert [m.host.mirror[0xC000] for m in d.scheduler.machines] == [0x69, 0x96]
    equal(original, target)
    assert script.completed == controller.completed

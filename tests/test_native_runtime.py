"""Real process-boundary token/vector selection with original cartridge data."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from test_bootproof import cartridge

from qwengameboy import checkpoint, core, peripherals
from qwengameboy.async_link import PhasedLinkedMachines
from qwengameboy.bootproof import new_reference, post_firmware, validate
from qwengameboy.feedback_tape import FeedbackTape
from qwengameboy.forward_tape import ForwardTape
from qwengameboy.linked_proof import save_private
from qwengameboy.linked_validation import LinkedValidation
from qwengameboy.native_runtime import native_machine, native_tape
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module", params=[False, True, "phase"], ids=["token", "vector", "phase"])
def compiled(request, tmp_path_factory):
    c = core.compile_core(
        core.dmg_pages(),
        0x8000,
        "mbc3",
        True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        feedback=bool(request.param),
        phase_feedback=request.param == "phase",
    )
    weights = emit(c)
    path = tmp_path_factory.mktemp("native-protocol") / "cpu.safetensors"
    checkpoint.save(weights, path)
    return c, weights, path, bool(request.param)


def inputs(tmp_path):
    data = bytearray(cartridge())
    data[0x155] = 0x76
    data = bytes(data)
    rom = tmp_path / "original.gbc"
    rom.write_bytes(data)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "original": {
                    "path": str(rom),
                    "bytes": len(data),
                    "sha1": hashlib.sha1(data).hexdigest(),
                }
            }
        )
    )
    return data, manifest


def cli(module, arguments):
    result = subprocess.run(
        [sys.executable, "-m", "qwengameboy." + module, *map(str, arguments)],
        check=False,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, result.stdout[-1200:] + result.stderr[-1200:]


def test_native_factory_and_qualified_reuse_selection(compiled):
    c, weights, _, vector = compiled
    machine = native_machine(c, weights, b"\x76".ljust(0x8000, b"\0"))
    assert machine.vector_feedback is vector and machine.timing == "reads"
    tape = native_tape(machine)
    assert type(tape) is (FeedbackTape if vector else ForwardTape)
    tape.detach()
    if vector:
        before = machine.backend.position
        with pytest.raises(ValueError, match="legacy idle/loop"):
            validate(machine, b"", 1, idle_cache=True)
        with pytest.raises(ValueError, match="legacy idle/loop"):
            validate(machine, b"", 1, loop_cache=True)
        assert machine.backend.position == before
        machine.enable_halt_io()
        assert machine.halt_io is not None and machine.snapshot()["version"] == 5


def test_private_boot_cli_restores_the_explicit_protocol(compiled, tmp_path):
    _, _, weights_path, vector = compiled
    _, manifest = inputs(tmp_path)
    state, report = tmp_path / "boot.safetensors", tmp_path / "boot.json"
    common = [
        "--manifest",
        manifest,
        "--name",
        "original",
        "--checkpoint",
        weights_path,
        "--save-state",
        state,
        "--private-report",
        report,
        "--atomic-records",
        "--packed-histories",
        "--coalesce-halt-io",
    ]
    cli("bootproof", [*common, "--instructions", 64])
    first = json.loads(report.read_text())
    assert first["instructions"] == 64 and first["cpu_feedback"] is vector
    assert first["session_forward_tape"]["reused_forwards"] > 0
    assert "native_runtime.py" in first["runtime_source_sha256"]
    assert (
        first["runtime_source_sha256"]["peripherals.py"]
        == hashlib.sha256(Path(peripherals.__file__).read_bytes()).hexdigest()
    )
    cli("bootproof", [*common, "--instructions", 32, "--resume", state])
    resumed = json.loads(report.read_text())
    assert resumed["cpu_feedback"] is vector and resumed["instructions"] == 96
    assert resumed["resumed_from_instructions"] == 64
    saved = checkpoint.load_snapshot(state)
    assert saved["bus"]["ram"][0xC000] == 42
    assert saved["machine"]["version"] == 5 and saved["machine"]["halt_io"]["active"]


@pytest.mark.parametrize("parallel", [False, True, "phase"], ids=["serial", "parallel", "phase"])
def test_private_linked_cli_requalifies_after_safe_resume(compiled, tmp_path, parallel):
    c, weights, weights_path, vector = compiled
    data, manifest = inputs(tmp_path)
    initial, memory = post_firmware()
    machines = [native_machine(c, weights, data, initial, memory) for _ in range(2)]
    driver = LinkedValidation(
        PhasedLinkedMachines(*machines), [new_reference(m, data) for m in machines]
    )
    state, report = tmp_path / "linked.safetensors", tmp_path / "linked.json"
    save_private(driver, state)
    common = [
        "--manifest",
        manifest,
        "--left-name",
        "original",
        "--right-name",
        "original",
        "--checkpoint",
        weights_path,
        "--resume",
        state,
        "--save-state",
        state,
        "--private-report",
        report,
        "--atomic-records",
        "--packed-histories",
        "--coalesce-halt-io",
    ]
    for budget, total in [(64, 64), (32, 96)]:
        # Enter through either dispatcher, then resume its safe state through
        # the other in a fresh process. Dispatch is not part of saved physics.
        dispatch = parallel if total == 64 else (False if parallel else "phase")
        use_parallel = bool(dispatch)
        flags = (
            ["--parallel-phases"]
            if dispatch == "phase"
            else (["--parallel-cpu"] if dispatch else [])
        )
        cli(
            "linked_proof",
            [*common, "--records", budget, *flags],
        )
        result = json.loads(report.read_text())
        assert (result["cpu_dispatch"] != "serial") is use_parallel
        assert (
            result["session_parallel_commit_batches"] + result["session_parallel_phase_batches"] > 0
        ) is use_parallel
        assert (result["session_parallel_phase_batches"] > 0) is (dispatch == "phase")
        assert all(p["cpu_feedback"] is vector for p in result["peers"])
        assert sum(p["checked_records"] for p in result["peers"]) == total
        assert all(p["session_forward_tape"]["reused_forwards"] > 0 for p in result["peers"])
        assert all(p["halt_io_delivery"]["active"] for p in result["peers"])
        assert "native_runtime.py" in result["runtime_source_sha256"]
        assert (
            result["runtime_source_sha256"]["peripherals.py"]
            == hashlib.sha256(Path(peripherals.__file__).read_bytes()).hexdigest()
        )


@pytest.mark.parametrize(
    "options,match",
    [
        ({"backend": object}, "explicit backend"),
        ({"timing": "boundary"}, "phased reads"),
    ],
)
def test_factory_rejects_ambiguous_backend_before_access(options, match):
    with pytest.raises(ValueError, match=match):
        native_machine(None, None, b"", **options)

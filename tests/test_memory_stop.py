"""Checked observation bounds preserve CPU execution and pending button plans."""

from types import SimpleNamespace

import pytest

from qwengameboy import core
from qwengameboy.action_script import ActionScript
from qwengameboy.bootproof import validate
from qwengameboy.bootstate import restore_validated
from qwengameboy.core_validate import oracle
from qwengameboy.current_sample_weights import compact
from qwengameboy.frame_capture import FrameCapture
from qwengameboy.memory_stop import MemoryStop
from qwengameboy.native_runtime import native_machine, native_tape
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


def specification():
    return {"version": 1, "bytes": [[0xC000, 42]], "stable_frames": 1}


@pytest.mark.parametrize(
    "change",
    [
        {"version": True},
        {"version": 2},
        {"stable_frames": 0},
        {"stable_frames": True},
        {"stable_frames": 121},
        {"bytes": []},
        {"bytes": [[0xFF00, 1]]},
        {"bytes": [[0xC000, True]]},
        {"bytes": [[0xC000, 256]]},
        {"bytes": [[0xC000, 42], [0xC000, 43]]},
        {"unknown": 1},
    ],
)
def test_invalid_observation_contract_rejects(change):
    with pytest.raises(ValueError, match="memory stop"):
        MemoryStop(specification() | change)


def test_partial_frame_transient_lcd_off_and_scalar_disagreement_do_not_match():
    memory = bytearray(65536)
    memory[0xC000], memory[0xFF40] = 42, 128
    host = SimpleNamespace(mirror=memory, completed_frames=9, cycle=100)
    machine = SimpleNamespace(host=host, commits=[()])
    reference = SimpleNamespace(bus=SimpleNamespace(ram=memory.copy(), clock=100))
    stop = MemoryStop(specification())
    stop.bind(machine)
    assert not stop.checked(machine, reference)
    host.completed_frames += 1
    assert not stop.checked(machine, reference)  # First partial frame is excluded.
    memory[0xC000] = reference.bus.ram[0xC000] = 0
    assert not stop.checked(machine, reference)
    memory[0xC000] = reference.bus.ram[0xC000] = 42
    assert not stop.checked(machine, reference)
    host.completed_frames += 2
    memory[0xFF40] = 0
    assert not stop.checked(machine, reference)
    memory[0xFF40] = 128
    assert not stop.checked(machine, reference)
    host.completed_frames += 2
    reference.bus.ram[0xC000] = 41
    with pytest.raises(AssertionError, match="emitted/scalar"):
        stop.checked(machine, reference)
    reference.bus.ram[0xC000] = 42
    assert stop.checked(machine, reference)
    with pytest.raises(ValueError, match="bound once"):
        stop.bind(machine)
    with pytest.raises(ValueError, match="checked machine"):
        stop.checked(SimpleNamespace(host=host), reference)


def test_actual_packet_stop_keeps_pending_script_deadline_and_disk_continuation(tmp_path):
    compiled = core.compile_core(
        rom_size=32768,
        mapper="mbc3",
        compact_address_gates=True,
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        feedback=True,
        phase_feedback=True,
    )
    weights = compact(emit(compiled))
    # A guest store followed by a genuine HALT; no guest STOP bypasses the gate.
    data = bytearray(b"\x3e\x2a\xea\x00\xc0\x76".ljust(32768, b"\0"))
    data[0x147], data[0x149] = 0x13, 3
    data = bytes(data)
    memory = {0xFF40: 0x91}
    machine = native_machine(compiled, weights, data, memory=memory)
    # Declared synthetic PPU entry, also used by existing script tests.
    machine.host.ly, machine.host.lcd_dot = 153, 452
    offset = len(machine.host.events)
    machine.host.update_stat()
    machine.inject(machine.host.events[offset:])
    reference = oracle(data, memory=memory, mapper="mbc3", dmg_io=True)
    reference.bus = PhaseBus(data, "mbc3", dmg_io=True)
    reference.bus.ram[:] = machine.host.mirror
    controller = ActionScript(
        machine,
        [
            {"buttons": [], "frames": 8},
            {"buttons": ["A"], "frames": 1},
        ],
    )
    path = tmp_path / "observation.safetensors"
    capture = FrameCapture(tmp_path / "frames", limit=8)
    tape = native_tape(machine, atomic=True)
    try:
        report = validate(
            machine,
            data,
            40000,
            reference=reference,
            controller=controller,
            memory_stop=MemoryStop(specification()),
            forward_tape=tape,
            save_path=path,
            frame_capture=capture,
        )
    finally:
        tape.detach()
    assert report["stop_reason"] == "checked_memory_observation"
    assert report["completed_frames"] == 3
    assert report["memory_stop"]["match"]["matching_since_frame"] == 2
    saved_controller = report["action_script"]
    assert saved_controller["index"] == 0 and not controller.done
    assert saved_controller["pending"]["target_frames"] == 8
    assert machine.host.buttons == 0
    assert capture.closed and report["frame_capture"]["frames"] == 2
    before = machine.snapshot()
    restored_reference, state = restore_validated(machine, data, path, include_controller=True)
    resumed = ActionScript.restore(machine, state)
    assert state == saved_controller
    assert machine.snapshot()["cpu"]["position"] == before["cpu"]["position"]
    next_report = validate(machine, data, 1, reference=restored_reference, controller=resumed)
    assert next_report["stop_reason"] == "instruction_budget"
    assert next_report["action_script"]["pending"]["target_frames"] == 8
    assert machine.host.buttons == 0

    # A fresh CLI process restarts only the observation's stability interval,
    # preserving the checked CPU/script prefix and the pending action deadline.
    import hashlib
    import json
    import subprocess
    import sys

    from qwengameboy import checkpoint

    rom, manifest, model, condition, output = (
        tmp_path / name
        for name in (
            "original.gbc",
            "manifest.json",
            "weights.safetensors",
            "stop.json",
            "proof.json",
        )
    )
    rom.write_bytes(data)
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
    checkpoint.save(weights, model)
    condition.write_text(json.dumps(specification()))
    subprocess.run(
        [
            sys.executable,
            "-m",
            "qwengameboy.bootproof",
            "--manifest",
            str(manifest),
            "--name",
            "original",
            "--checkpoint",
            str(model),
            "--resume",
            str(path),
            "--continue-actions",
            "--stop-memory",
            str(condition),
            "--private-report",
            str(output),
            "--instructions",
            "1",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    cli = json.loads(output.read_text())
    assert cli["stop_reason"] == "instruction_budget" and cli["memory_stop"]["match"] is None
    assert cli["memory_stop"]["source_sha256"] == hashlib.sha256(condition.read_bytes()).hexdigest()
    assert cli["instructions"] == report["instructions"] + 1
    assert cli["action_script"] == json.loads(json.dumps(next_report["action_script"]))

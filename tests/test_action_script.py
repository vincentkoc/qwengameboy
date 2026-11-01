import copy
import hashlib
import json
import subprocess
import sys

import pytest

from qwengameboy import checkpoint, core
from qwengameboy.action_script import ActionScript, parse_actions
from qwengameboy.bootproof import validate
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.core_validate import oracle
from qwengameboy.idle_cache import same_state
from qwengameboy.machine import Machine
from qwengameboy.phase_reference import PhaseBus
from qwengameboy.sparse_weights import emit


@pytest.mark.parametrize("bus_start", [False, True])
def test_checked_script_resumes_released_action_without_repress_or_new_deadline(
    tmp_path, bus_start
):
    c = core.compile_core(
        rom_size=32768,
        mapper="mbc3",
        bus_control=True,
        timed_reads=True,
        timed_fetches=True,
        timed_writes=True,
        dmg_io=True,
        bus_start=bus_start,
    )
    w = emit(c)
    # Original fixture: read RIGHT, save it, read the released pad, save it, STOP.
    data = bytearray(
        bytes([0xF0, 0, 0xEA, 0, 0xC0, 0xF0, 0, 0xEA, 1, 0xC0, 0x10, 0]).ljust(32768, b"\0")
    )
    data[0x147], data[0x149] = 0x13, 3
    data = bytes(data)
    memory = {0xFF00: 0x20, 0xFF40: 0x91}

    def create():
        m = Machine(c, w, data, memory=memory, timing="reads")
        # Declared synthetic PPU condition: the next line wrap is four T away.
        m.host.ly, m.host.lcd_dot = 153, 452
        offset = len(m.host.events)
        m.host.update_stat()
        m.inject(m.host.events[offset:])
        ref = oracle(data, memory=memory, mapper="mbc3", dmg_io=True)
        bus = PhaseBus(data, "mbc3", dmg_io=True, bus_start=bus_start)
        bus.ram[:] = m.host.mirror
        ref.bus = bus
        return m, ref

    m, ref = create()
    source = tmp_path / "start.safetensors"
    if bus_start:
        save_validated(m, ref, data, source)
    actions = [
        {"buttons": ["RIGHT"], "frames": 1},
        {"buttons": [], "frames": 1},
        {"buttons": ["A"], "frames": 1},
    ]
    controller = ActionScript(m, actions)
    path = tmp_path / "checked.safetensors"
    first = validate(m, data, 2, reference=ref, controller=controller, save_path=path, save_every=1)
    saved = first["action_script"]
    assert first["stop_reason"] == "instruction_budget"
    assert saved["index"] == 1 and saved["completed"][0]["target_frames"] == 1
    assert saved["pending"]["target_frames"] == 2 and saved["pending"]["instructions"] == 1
    assert m.host.buttons == 0 and ref.bus.ram[0xC000] == 0xEE
    # A plain resume must reject before changing model state or losing the plan.
    position, host = m.backend.position, m.host.snapshot()
    with pytest.raises(ValueError, match="--continue-actions"):
        restore_validated(m, data, path)
    assert m.backend.position == position and m.host.snapshot() == host
    for bad in (dict(saved, index=True), dict(saved, start_frames=-1)):
        with pytest.raises(ValueError, match="inconsistent"):
            ActionScript.restore(m, bad)
    bad = copy.deepcopy(saved)
    bad["binding"] = list(bad["binding"])
    bad["binding"][-1] += 1
    with pytest.raises(ValueError, match="does not match"):
        ActionScript.restore(m, bad)
    assert m.backend.position == position and m.host.snapshot() == host

    end = validate(m, data, 3, reference=ref, controller=controller)
    assert end["stop_reason"] == "guest_stop" and not controller.done
    assert ref.bus.ram[0xC000:0xC002] == bytes([0xEE, 0xEF])
    assert m.host.mirror[0xC000:0xC002] == bytes([0xEE, 0xEF])
    expected = m.snapshot()
    assert sum(e.address == -2 for e, _ in m.input_trace) == 1
    ref, state = restore_validated(m, data, path, include_controller=True)
    resumed = ActionScript.restore(m, state)
    result = validate(m, data, 3, reference=ref, controller=resumed)
    assert result["action_script"] == end["action_script"]
    assert m.host.snapshot() == expected["host"]
    assert m.commits == expected["commits"] and m.input_trace == expected["inputs"]
    assert m.phase_tokens == expected["phase_tokens"]
    assert same_state(expected["cpu"], m.backend)
    assert result["action_script"]["pending"]["target_frames"] == 2

    complete, ref = create()
    script = ActionScript(complete, actions[:1])
    result = validate(complete, data, 5, reference=ref, controller=script)
    assert result["stop_reason"] == "action_script_complete" and result["new_instructions"] == 1
    assert script.done and ActionScript.restore(complete, result["action_script"]).done
    position, inputs = complete.backend.position, len(complete.input_trace)
    again = validate(complete, data, 5, reference=ref, controller=script)
    assert again["new_instructions"] == 0
    assert (complete.backend.position, len(complete.input_trace)) == (position, inputs)

    if bus_start:
        # The real CLI round trip must preserve the same script, model bits and
        # phase trace across separate processes, not merely an in-memory object.
        rom, manifest, plan, weights = (
            tmp_path / n
            for n in ("homebrew.gbc", "manifest.json", "actions.json", "weights.safetensors")
        )
        rom.write_bytes(data)
        manifest.write_text(
            json.dumps(
                {
                    "homebrew.gbc": {
                        "path": str(rom),
                        "bytes": len(data),
                        "sha1": hashlib.sha1(data).hexdigest(),
                    }
                }
            )
        )
        plan.write_text(json.dumps(actions))
        checkpoint.save(w, weights)
        cli_state, cli_report = tmp_path / "cli.safetensors", tmp_path / "cli.json"
        common = [
            sys.executable,
            "-m",
            "qwengameboy.bootproof",
            "--manifest",
            str(manifest),
            "--name",
            "homebrew.gbc",
            "--checkpoint",
            str(weights),
            "--private-report",
            str(cli_report),
            "--save-state",
            str(cli_state),
            "--coalesce-halt-io",
            "--atomic-records",
        ]
        subprocess.run(
            common + ["--resume", str(source), "--actions", str(plan), "--instructions", "2"],
            check=True,
            capture_output=True,
            timeout=60,
        )
        assert json.loads(cli_report.read_text())["action_script"] == json.loads(json.dumps(saved))
        subprocess.run(
            common
            + [
                "--resume",
                str(cli_state),
                "--continue-actions",
                "--instructions",
                "3",
                "--private-frames",
                str(tmp_path / "cli-frames"),
            ],
            check=True,
            capture_output=True,
            timeout=60,
        )
        assert json.loads(cli_report.read_text())["action_script"] == json.loads(
            json.dumps(end["action_script"])
        )
        capture = json.loads((tmp_path / "cli-frames/capture.json").read_text())
        assert capture["status"] == "cpu_and_access_checked_frames" and capture["frames"] == []
        assert capture["provenance"]["resume_source_sha256"]
        assert (
            capture["provenance"]["coefficient_checkpoint_sha256"]
            == hashlib.sha256(weights.read_bytes()).hexdigest()
        )
        assert (
            capture["source_checkpoint_sha256"]
            == hashlib.sha256(cli_state.read_bytes()).hexdigest()
        )
        ref, state = restore_validated(m, data, cli_state, include_controller=True)
        assert json.loads(json.dumps(ActionScript.restore(m, state).snapshot())) == json.loads(
            json.dumps(end["action_script"])
        )
        assert m.host.snapshot() == expected["host"] and m.phase_tokens == expected["phase_tokens"]
        assert same_state(expected["cpu"], m.backend)


def test_action_script_strict_input_contract():
    for value in (
        None,
        {},
        [],
        [{}] * 4097,
        [{"buttons": [], "frames": True}],
        [{"buttons": ["A", "A"], "frames": 1}],
        [{"buttons": [], "frames": 0}],
        [{"buttons": [], "frames": 1, "ram": {}}],
    ):
        with pytest.raises(ValueError):
            parse_actions(value)

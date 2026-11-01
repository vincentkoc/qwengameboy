"""CLI provenance orchestration only; the actual CPU harness has separate tests."""

import hashlib
import json

import pytest

from qwengameboy import checkpoint
from qwengameboy import packet_state_linked_proof as proof


@pytest.mark.parametrize("damage", [None, "implementation", "manifest"])
def test_cli_captures_execution_before_work_and_rejects_changed_inputs(
    tmp_path, monkeypatch, damage
):
    paths = {
        name: tmp_path / name
        for name in ("source-weights", "source-state", "packet-weights", "manifest")
    }
    for name, path in paths.items():
        path.write_bytes(name.encode())
    work = tmp_path / "proof"
    programs = [b"original left fixture", b"original right fixture"]
    saved = {"linked": {"machines": [{"program": p} for p in programs]}}
    monkeypatch.setattr(checkpoint, "load_snapshot", lambda path: saved)
    monkeypatch.setattr(checkpoint, "load", lambda path: object())
    monkeypatch.setattr(
        "qwengameboy.bootproof.verified_input", lambda path, name: programs[int(name)]
    )
    state = {"started": False}
    hashes = {"packed_events.py": "a" * 64, "packet_state_linked_proof.py": "b" * 64}
    monkeypatch.setattr(proof, "implementation_hashes", lambda: hashes.copy())

    def git(*args, **kwargs):
        assert not state["started"], "execution commit must be captured before qualification"
        return "1" * 40 + "\n"

    monkeypatch.setattr("subprocess.check_output", git)

    def qualify(*args, **kwargs):
        state["started"] = True
        if damage == "implementation":
            hashes["packed_events.py"] = "c" * 64
        if damage == "manifest":
            paths["manifest"].write_bytes(b"changed provenance")
        return {
            "succeeded": True,
            "new_checked_records_per_variant": 12,
            "fresh_tail_checked_records_per_variant": 8,
            "final_checked": [12, 12],
            "final_t_cycles": 80,
            "final_cable_edges": [],
        }

    monkeypatch.setattr(proof, "qualify", qualify)
    argv = ["paired-proof"]
    for name, path in paths.items():
        argv.extend(("--" + name, str(path)))
    argv.extend(("--work", str(work), "--left-name", "0", "--right-name", "1"))
    monkeypatch.setattr("sys.argv", argv)
    if damage:
        with pytest.raises(
            ValueError,
            match="implementation changed"
            if damage == "implementation"
            else "source files changed",
        ):
            proof.main()
        assert not (work / "proof.json").exists()
    else:
        proof.main()
        report = json.loads((work / "proof.json").read_text())
        assert report["execution_commit"] == "1" * 40
        assert report["source_sha256"] == hashes
        assert (
            report["verified_manifest_sha256"]
            == hashlib.sha256(paths["manifest"].read_bytes()).hexdigest()
        )


def test_actual_provenance_includes_lossless_storage_dependency():
    hashes = proof.implementation_hashes()
    assert "packed_events.py" in hashes
    assert all(len(value) == 64 for value in hashes.values())

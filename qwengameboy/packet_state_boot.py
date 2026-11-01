"""Opt-in checked token-to-packet transition with immutable prefix lineage.

Existing action controllers cannot migrate. A newly started packet-bound
controller may continue later; previous coefficient lineage remains nested
verbatim and is independently admitted against its original model identity.
"""

import copy
import re

from . import core
from .bootstate import check_document
from .checked_copy import replace_cpu
from .current_sample_boot import checked_lineage
from .packet_state import project
from .trace_hash import cpu_trace, phase_trace

FORMAT = "qwengameboy.checked-protocol-lineage.v1"


def checked_protocol_lineage(document):
    value = document.get("protocol_lineage")
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or value.get("format") != FORMAT
        or "coefficient_lineage" in document
        or "source_coefficient_lineage" not in value
        or not isinstance(value.get("boundary"), dict)
        or not isinstance(value.get("projection"), dict)
    ):
        raise ValueError("invalid checked protocol lineage")
    machine = document["machine"]
    boundary, receipt = value["boundary"], value["projection"]
    source, target = value.get("prefix_model_hash"), value.get("active_model_hash")
    count, position, cycle, phases = (
        boundary.get(k) for k in ("checked_commits", "position", "t_cycles", "phase_tokens")
    )
    if (
        any(
            not isinstance(h, str) or not re.fullmatch(r"[0-9a-f]{64}", h) for h in (source, target)
        )
        or source == target
        or target != machine["cpu"]["model_hash"]
        or type(count) is not int
        or not 0 <= count <= len(machine["commits"])
        or type(position) is not int
        or not 0 <= position <= machine["cpu"]["position"]
        or type(cycle) is not int
        or not 0 <= cycle <= machine["host"]["state"]["cycle"]
        or type(phases) is not int
        or not 0 <= phases <= len(machine["phase_tokens"])
        or boundary.get("cpu_trace_sha256") != cpu_trace(machine["commits"], count)[0]
        or boundary.get("phase_sha256") != phase_trace(machine["phase_tokens"], phases)
        or receipt.get("format") != "qwengameboy.packet-state-projection.v1"
        or receipt.get("source_model_hash") != source
        or receipt.get("target_model_hash") != target
        or receipt.get("position") != position
        or type(receipt.get("next_token")) is not int
        or receipt["next_token"] not in (core.STEP, core.HALT)
        or receipt.get("source_protocol") != "field-tokens"
        or receipt.get("target_protocol") != "emitted-register-and-timing-ack-packets"
        or type(receipt.get("source_kernel")) is not int
        or receipt["source_kernel"] != 1
        or type(receipt.get("target_kernel")) is not int
        or receipt["target_kernel"] != 1
        or receipt.get("cpu_execution") is not False
        or receipt.get("host_or_controller_migration") is not False
        or receipt.get("historical_trace_attribution_changed") is not False
        or receipt.get("canonical_source_coefficients_verified") is not True
        or receipt.get("target_coefficients_derived") is not True
        or receipt.get("all_recurrent_bits_retained") is not True
    ):
        raise ValueError("checked protocol lineage differs from retained prefix/model")
    parent = value.get("source_coefficient_lineage")
    if parent is not None:
        # Thin, read-only admission view. No array is changed or used to run
        # another CPU. The old ledger is checked against the token boundary.
        view = dict(machine)
        view["cpu"] = dict(machine["cpu"], model_hash=source, position=position)
        view["host"] = dict(machine["host"], state=dict(machine["host"]["state"], cycle=cycle))
        checked_lineage({"machine": view, "coefficient_lineage": parent})
        if parent["boundary"]["checked_commits"] > count:
            raise ValueError("protocol lineage coefficient parent exceeds the token prefix")
    if "controller" in document:
        from .action_script import ActionScript, snapshot_boundary

        try:
            ActionScript.restore(snapshot_boundary(machine), document["controller"])
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(
                "protocol lineage requires an unchanged target-bound controller"
            ) from error
    return copy.deepcopy(value)


def project_document(weights, document, *, compact_address_gates=True):
    """Derive a new bank and private checked document without running either CPU."""
    if "controller" in document or "protocol_lineage" in document:
        raise ValueError(
            "protocol projection cannot migrate a controller or another protocol lineage"
        )
    machine = document["machine"]
    check_document(document, machine["program"])
    parent = checked_lineage(document)
    if machine["pending_events"] is not None or machine["decoder"] or machine["read_elapsed"]:
        raise ValueError("protocol projection requires a complete checked instruction boundary")
    weights, target, receipt = project(
        weights, machine["cpu"], compact_address_gates=compact_address_gates
    )
    result = replace_cpu(document, {id(machine["cpu"]): target.snapshot()})
    result.pop("coefficient_lineage", None)
    result["protocol_lineage"] = {
        "format": FORMAT,
        "prefix_model_hash": receipt["source_model_hash"],
        "active_model_hash": receipt["target_model_hash"],
        "boundary": {
            "checked_commits": document["checked_commits"],
            "position": receipt["position"],
            "t_cycles": machine["host"]["state"]["cycle"],
            "cpu_trace_sha256": cpu_trace(machine["commits"])[0],
            "phase_tokens": len(machine["phase_tokens"]),
            "phase_sha256": phase_trace(machine["phase_tokens"]),
        },
        "source_coefficient_lineage": parent,
        "projection": receipt,
    }
    checked_protocol_lineage(result)
    return weights, result


def main():
    import argparse
    import hashlib
    import json
    import subprocess
    from pathlib import Path

    import torch

    from . import checkpoint
    from .bootstate import private_path
    from .feedback import NativeFeedbackExecutor
    from .packet_state import check_artifact
    from .reference_play import write_private

    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "source-weights",
        "source-state",
        "packet-weights",
        "output-state",
        "private-report",
    ):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    paths = [
        getattr(args, k).resolve()
        for k in (
            "source_weights",
            "source_state",
            "packet_weights",
            "output_state",
            "private_report",
        )
    ]
    for path in (paths[1], *paths[3:]):
        private_path(path)
    if len(set(paths)) != len(paths) or any(p.exists() for p in paths[3:]):
        parser.error("retain source/packet banks; choose distinct fresh state and report outputs")

    def digest(path):
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()

    torch.set_num_threads(1)
    source_paths = [
        Path(__file__).with_name(name)
        for name in (
            "packet_state_boot.py",
            "packet_state.py",
            "current_sample_boot.py",
            "current_sample_weights.py",
            "bootstate.py",
            "checkpoint.py",
            "trace_hash.py",
            "checked_copy.py",
            "history.py",
            "packed_history.py",
            "peripherals.py",
        )
    ]
    source_hashes = {path.name: digest(path) for path in source_paths}
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    before = [digest(path) for path in paths[:3]]
    weights, document = project_document(
        checkpoint.load(paths[0]), checkpoint.load_snapshot(paths[1])
    )
    existing = checkpoint.load(paths[2])
    ledger = document["protocol_lineage"]

    check_artifact(existing, weights)
    if NativeFeedbackExecutor(existing).model_hash != ledger["active_model_hash"]:
        raise ValueError("existing packet bank differs from the canonical derived destination")
    if [digest(path) for path in paths[:3]] != before or {
        path.name: digest(path) for path in source_paths
    } != source_hashes:
        raise ValueError("source files or implementation changed during protocol projection")
    paths[3].parent.mkdir(parents=True, exist_ok=True)
    checkpoint.save_snapshot(document, paths[3])
    report = {
        "format": "qwengameboy.checked-packet-projection.v1",
        "execution_commit": commit,
        "source_weights_sha256": before[0],
        "source_state_sha256": before[1],
        "packet_weights_sha256": before[2],
        "output_state_sha256": digest(paths[3]),
        "protocol_lineage": ledger,
        "existing_packet_bank_verified": True,
        "host_snapshot_unchanged": True,
        "host_schema_conversion": False,
        "cpu_execution": False,
        "controller_migration": False,
        "proof_status": "checked state conversion; future actual execution requires independent validation",
        "source_sha256": source_hashes,
    }
    write_private(paths[4], (json.dumps(report, indent=2) + "\n").encode())
    print(json.dumps({"boundary": ledger["boundary"], "cpu_execution": False}), flush=True)


if __name__ == "__main__":
    main()

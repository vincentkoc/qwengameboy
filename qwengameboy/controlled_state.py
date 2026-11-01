"""Explicit four-tap token to one-tap packet projection of a checked script.

Completed action bindings remain attributed to their actual historical model.
Only the current script and pending action identities change. The intermediate
one-tap token CPU executes no records, and neither projection executes a CPU.
"""

import copy
import re

from . import core
from .action_script import ActionScript, snapshot_boundary
from .bootstate import check_document
from .checked_copy import replace_cpu
from .current_sample_boot import FORMAT as COEFFICIENT_FORMAT
from .current_sample_boot import checked_lineage as checked_coefficient_lineage
from .current_sample_state import project as project_coefficients
from .current_sample_weights import compact
from .packet_state import project as project_protocol
from .trace_hash import cpu_trace, phase_trace

FORMAT = "qwengameboy.checked-script-model-lineage.v1"


def instructions(controller):
    rows = controller["completed"] + (
        [controller["pending"]] if controller["pending"] is not None else []
    )
    if any(type(row.get("instructions")) is not int or row["instructions"] < 0 for row in rows):
        raise ValueError("checked script instruction counts must be nonnegative integers")
    return sum(record["instructions"] for record in rows)


def checked_lineage(document):
    """Admit immutable historical bindings without rewriting their attribution."""
    value = document.get("controller_lineage")
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or value.get("format") != FORMAT
        or any(k in document for k in ("coefficient_lineage", "protocol_lineage"))
        or not isinstance(value.get("boundary"), dict)
        or not isinstance(value.get("source_controller"), dict)
        or not isinstance(value.get("coefficient_projection"), dict)
        or not isinstance(value.get("protocol_projection"), dict)
        or value.get("cpu_execution_during_projection") is not False
        or value.get("intermediate_cpu_execution") is not False
        or value.get("historical_bindings_unchanged") is not True
        or value.get("host_reference_inputs_unchanged") is not True
    ):
        raise ValueError("invalid checked script model lineage")
    machine = document["machine"]
    check_document(document, machine["program"])
    if machine["pending_events"] is not None or machine["decoder"] or machine["read_elapsed"]:
        raise ValueError("checked script lineage requires a quiescent CPU boundary")
    boundary = value["boundary"]
    source, intermediate, target = (
        value.get(k) for k in ("prefix_model_hash", "intermediate_model_hash", "active_model_hash")
    )
    if (
        any(
            not isinstance(h, str) or not re.fullmatch(r"[0-9a-f]{64}", h)
            for h in (source, intermediate, target)
        )
        or len({source, intermediate, target}) != 3
        or target != machine["cpu"]["model_hash"]
        or any(
            type(boundary.get(k)) is not int
            for k in (
                "checked_commits",
                "position",
                "t_cycles",
                "frames",
                "buttons",
                "input_events",
                "phase_tokens",
            )
        )
        or not 0 <= boundary["checked_commits"] <= len(machine["commits"])
        or not 0 <= boundary["position"] <= machine["cpu"]["position"]
        or not 0 <= boundary["t_cycles"] <= machine["host"]["state"]["cycle"]
        or not 0 <= boundary["frames"] <= machine["host"]["state"]["completed_frames"]
        or not 0 <= boundary["buttons"] <= 255
        or not 0 <= boundary["input_events"] <= len(machine["inputs"])
        or not 0 <= boundary["phase_tokens"] <= len(machine["phase_tokens"])
        or boundary.get("cpu_trace_sha256")
        != cpu_trace(machine["commits"], boundary["checked_commits"])[0]
        or boundary.get("phase_sha256")
        != phase_trace(machine["phase_tokens"], boundary["phase_tokens"])
    ):
        raise ValueError("checked script lineage differs from its retained prefix/model")
    # Validate the earlier coefficient projection using its genuine four-tap
    # prefix and zero-execution intermediate identity. This is a metadata view;
    # no CPU array is changed or executed by it.
    view = dict(machine)
    view["cpu"] = dict(machine["cpu"], model_hash=intermediate)
    if any(
        type(value["coefficient_projection"].get(k)) is not int
        for k in ("source_kernel", "target_kernel")
    ):
        raise ValueError("checked script coefficient kernel types differ")
    checked_coefficient_lineage(
        {
            "machine": view,
            "coefficient_lineage": {
                "format": COEFFICIENT_FORMAT,
                "prefix_model_hash": source,
                "active_model_hash": intermediate,
                "boundary": boundary,
                "projection": value["coefficient_projection"],
            },
        }
    )
    receipt = value["protocol_projection"]
    required = {
        "format": "qwengameboy.packet-state-projection.v1",
        "source_model_hash": intermediate,
        "target_model_hash": target,
        "position": boundary["position"],
        "source_protocol": "field-tokens",
        "target_protocol": "emitted-register-and-timing-ack-packets",
        "source_kernel": 1,
        "target_kernel": 1,
        "cpu_execution": False,
        "host_or_controller_migration": False,
        "historical_trace_attribution_changed": False,
        "canonical_source_coefficients_verified": True,
        "target_coefficients_derived": True,
        "all_recurrent_bits_retained": True,
    }
    if (
        any(type(receipt.get(k)) is not type(v) or receipt[k] != v for k, v in required.items())
        or type(receipt.get("next_token")) is not int
        or receipt["next_token"] not in (core.STEP, core.HALT)
        or receipt["next_token"] != value["coefficient_projection"].get("next_token")
        or value["coefficient_projection"].get("position") != boundary["position"]
    ):
        raise ValueError("checked script protocol projection receipt differs")
    original = value["source_controller"]
    old_view = snapshot_boundary(machine)
    old_view.backend.model_hash = source
    old_view.backend.position = boundary["position"]
    old_view.host.cycle = boundary["t_cycles"]
    old_view.host.completed_frames = boundary["frames"]
    old_view.host.buttons = boundary["buttons"]
    old_view.commits = range(boundary["checked_commits"])
    old_view.input_trace = range(boundary["input_events"])
    ActionScript.restore(old_view, original)
    current = document.get("controller")
    if (
        not isinstance(current, dict)
        or current.get("start_frames") != original["start_frames"]
        or type(current.get("index")) is not int
        or current["index"] < original["index"]
        or current.get("actions", [])[: len(original["actions"])] != original["actions"]
        or current.get("completed", [])[: original["index"]] != original["completed"]
    ):
        raise ValueError("checked script lineage changed its original action history")
    target_view = snapshot_boundary(machine)
    target_view.controller_history = copy.deepcopy(original["completed"])
    ActionScript.restore(target_view, current)
    if instructions(original) > boundary["checked_commits"] or len(machine["commits"]) - boundary[
        "checked_commits"
    ] != instructions(current) - instructions(original):
        raise ValueError("checked script lineage instruction accounting differs")
    if original["pending"] is not None:
        pending = (
            current["pending"]
            if current["index"] == original["index"]
            else current["completed"][original["index"]]
        )
        if (
            any(
                pending.get(k) != original["pending"].get(k)
                for k in ("action", "start_frames", "target_frames")
            )
            or pending["instructions"] < original["pending"]["instructions"]
        ):
            raise ValueError("checked script lineage changed its retained pending deadline")
    return copy.deepcopy(value)


def project_document(weights, document):
    """Derive exact packet state; preserve historical controller records verbatim."""
    if (
        any(
            k in document for k in ("controller_lineage", "coefficient_lineage", "protocol_lineage")
        )
        or "controller" not in document
    ):
        raise ValueError("script projection requires an original checked controller lineage")
    machine = document["machine"]
    check_document(document, machine["program"])
    if machine["pending_events"] is not None or machine["decoder"] or machine["read_elapsed"]:
        raise ValueError("script projection requires a quiescent checked CPU boundary")
    ActionScript.restore(snapshot_boundary(machine), document["controller"])
    intermediate, coefficient = project_coefficients(weights, machine["cpu"])
    packet, target, protocol = project_protocol(compact(weights), intermediate.snapshot())
    result = replace_cpu(document, {id(machine["cpu"]): target.snapshot()})
    for binding in (result["controller"], result["controller"]["pending"]):
        if binding is not None:
            original = list(binding["binding"])
            original[0] = target.model_hash
            binding["binding"] = tuple(original)
    result["controller_lineage"] = {
        "format": FORMAT,
        "prefix_model_hash": coefficient["source_model_hash"],
        "intermediate_model_hash": coefficient["target_model_hash"],
        "active_model_hash": protocol["target_model_hash"],
        "boundary": {
            "checked_commits": document["checked_commits"],
            "position": coefficient["position"],
            "t_cycles": machine["host"]["state"]["cycle"],
            "frames": machine["host"]["state"]["completed_frames"],
            "buttons": machine["host"]["state"]["buttons"],
            "input_events": len(machine["inputs"]),
            "cpu_trace_sha256": cpu_trace(machine["commits"])[0],
            "phase_tokens": len(machine["phase_tokens"]),
            "phase_sha256": phase_trace(machine["phase_tokens"]),
        },
        "source_controller": copy.deepcopy(document["controller"]),
        "coefficient_projection": coefficient,
        "protocol_projection": protocol,
        "cpu_execution_during_projection": False,
        "intermediate_cpu_execution": False,
        "historical_bindings_unchanged": True,
        "host_reference_inputs_unchanged": True,
    }
    checked_lineage(result)
    return packet, result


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
        getattr(args, name).resolve()
        for name in (
            "source_weights",
            "source_state",
            "packet_weights",
            "output_state",
            "private_report",
        )
    ]
    for path in (paths[1], *paths[3:]):
        private_path(path)
    if len(set(paths)) != len(paths) or any(path.exists() for path in paths[3:]):
        parser.error("retain source/packet banks; choose distinct fresh state and report outputs")

    def digest(path):
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()

    source_paths = [
        Path(__file__).with_name(name)
        for name in (
            "controlled_state.py",
            "checked_copy.py",
            "history.py",
            "packed_history.py",
            "peripherals.py",
            "action_script.py",
            "player.py",
            "current_sample_boot.py",
            "current_sample_state.py",
            "current_sample_weights.py",
            "packet_state.py",
            "bootstate.py",
            "checkpoint.py",
            "safe_file.py",
            "trace_hash.py",
        )
    ]
    source_hashes = {path.name: digest(path) for path in source_paths}
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    torch.set_num_threads(1)
    before = [digest(path) for path in paths[:3]]
    weights, document = project_document(
        checkpoint.load(paths[0]), checkpoint.load_snapshot(paths[1])
    )
    existing = checkpoint.load(paths[2])
    check_artifact(existing, weights)
    ledger = document["controller_lineage"]
    if NativeFeedbackExecutor(existing).model_hash != ledger["active_model_hash"]:
        raise ValueError("existing packet bank differs from the canonical scripted destination")
    if [digest(path) for path in paths[:3]] != before or {
        path.name: digest(path) for path in source_paths
    } != source_hashes:
        raise ValueError("script projection inputs or implementation changed during conversion")
    paths[3].parent.mkdir(parents=True, exist_ok=True)
    checkpoint.save_snapshot(document, paths[3])
    report = {
        "format": "qwengameboy.checked-script-projection.v1",
        "execution_commit": commit,
        "source_weights_sha256": before[0],
        "source_state_sha256": before[1],
        "packet_weights_sha256": before[2],
        "output_state_sha256": digest(paths[3]),
        "controller_lineage": ledger,
        "existing_packet_bank_verified": True,
        "host_snapshot_unchanged": True,
        "host_schema_conversion": False,
        "cpu_execution_during_projection": False,
        "intermediate_cpu_execution": False,
        "historical_bindings_unchanged": True,
        "controller_rebinding": "current script and pending action identities only; completed bindings retained verbatim",
        "source_sha256": source_hashes,
        "proof_status": "checked scripted state conversion; future actual execution requires independent qualification",
    }
    write_private(paths[4], (json.dumps(report, indent=2) + "\n").encode())
    print(
        json.dumps({"boundary": ledger["boundary"], "cpu_execution_during_projection": False}),
        flush=True,
    )


if __name__ == "__main__":
    main()

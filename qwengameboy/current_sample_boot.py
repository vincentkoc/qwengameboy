"""Opt-in checked boot-state projection with immutable prefix attribution.

No controller migration, CPU execution or host-schema conversion occurs here.
Ordinary boot restoration separately admits the retained peripheral schema.
"""

import copy
import re

from .bootstate import check_document
from .current_sample_state import project
from .current_sample_weights import compact
from .trace_hash import cpu_trace

FORMAT = "qwengameboy.checked-coefficient-lineage.v1"


def checked_lineage(document):
    """Bind an explicit transition to its retained prefix before restore mutates."""
    value = document.get("coefficient_lineage")
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or value.get("format") != FORMAT
        or not isinstance(value.get("boundary"), dict)
        or not isinstance(value.get("projection"), dict)
    ):
        raise ValueError("invalid checked coefficient lineage")
    boundary, projection = value["boundary"], value["projection"]
    machine = document["machine"]
    source, target = value.get("prefix_model_hash"), value.get("active_model_hash")
    count, position, cycle = (boundary.get(k) for k in ("checked_commits", "position", "t_cycles"))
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
        or projection.get("format") != "qwengameboy.current-sample-state-projection.v1"
        or projection.get("source_model_hash") != source
        or projection.get("target_model_hash") != target
        or projection.get("position") != position
        or projection.get("source_kernel") != 4
        or projection.get("target_kernel") != 1
        or projection.get("execution_during_projection") is not False
        or projection.get("historical_trace_attribution_changed") is not False
        or projection.get("controller_migration") is not False
        or projection.get("all_other_coefficients_retained") is not True
        or projection.get("all_recurrent_and_generated_buffer_bits_retained") is not True
        or boundary.get("cpu_trace_sha256") != cpu_trace(machine["commits"], count)[0]
    ):
        raise ValueError("checked coefficient lineage differs from retained prefix/model")
    if "controller" in document:
        from .action_script import ActionScript, snapshot_boundary

        # A newly started target-bound script is valid. Existing controllers
        # with historical source-model bindings are never rewritten/admitted.
        try:
            ActionScript.restore(snapshot_boundary(machine), document["controller"])
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(
                "coefficient lineage requires an unchanged target-bound controller"
            ) from error
    return copy.deepcopy(value)


def project_document(weights, document):
    """Return fresh coefficients/document; preserve the checked source verbatim."""
    if "controller" in document or "coefficient_lineage" in document:
        raise ValueError("projection requires an original checked boot state without a controller")
    machine = document["machine"]
    check_document(document, machine["program"])
    if machine["pending_events"] is not None or machine["decoder"]:
        raise ValueError("projection requires a completely checked instruction boundary")
    target, receipt = project(weights, machine["cpu"])
    result = copy.deepcopy(document)
    result["machine"]["cpu"] = target.snapshot()
    result["coefficient_lineage"] = {
        "format": FORMAT,
        "prefix_model_hash": receipt["source_model_hash"],
        "active_model_hash": receipt["target_model_hash"],
        "boundary": {
            "checked_commits": document["checked_commits"],
            "position": receipt["position"],
            "t_cycles": machine["host"]["state"]["cycle"],
            "cpu_trace_sha256": cpu_trace(machine["commits"])[0],
        },
        "projection": receipt,
    }
    checked_lineage(result)
    return compact(weights), result


def main():
    import argparse
    import hashlib
    import json
    import os
    from pathlib import Path

    from . import checkpoint
    from .bootstate import private_path
    from .reference_play import write_private

    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "source-weights",
        "source-state",
        "output-weights",
        "output-state",
        "private-report",
    ):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    private_path(args.source_state)
    private_path(args.output_state)
    private_path(args.private_report)
    paths = [
        getattr(args, n).resolve()
        for n in (
            "source_weights",
            "source_state",
            "output_weights",
            "output_state",
            "private_report",
        )
    ]
    if len(set(paths)) != len(paths) or any(p.exists() for p in paths[2:]):
        parser.error("source files are retained; choose three distinct fresh output paths")

    def digest(path):
        with path.open("rb") as source:
            return hashlib.file_digest(source, "sha256").hexdigest()

    before = [digest(p) for p in paths[:2]]
    weights, document = project_document(
        checkpoint.load(paths[0]), checkpoint.load_snapshot(paths[1])
    )
    if [digest(p) for p in paths[:2]] != before:
        raise ValueError("source files changed during projection")
    for path in paths[2:4]:
        path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint.save(weights, paths[2])
    checkpoint.save_snapshot(document, paths[3])
    os.chmod(paths[3], 0o600)
    report = {
        "format": "qwengameboy.checked-boot-projection.v1",
        "source_weights_sha256": before[0],
        "source_state_sha256": before[1],
        "output_weights_sha256": digest(paths[2]),
        "output_state_sha256": digest(paths[3]),
        "coefficient_lineage": document["coefficient_lineage"],
        "host_snapshot_unchanged": True,
        "host_schema_conversion": False,
        "cpu_execution": False,
        "controller_migration": False,
        "proof_status": "explicit state conversion; future execution requires independent checking",
    }
    write_private(paths[4], (json.dumps(report, indent=2) + "\n").encode())
    print(json.dumps(report))


if __name__ == "__main__":
    main()

"""Checked paired token-to-packet projection at a shared quiescent boundary.

Both emitted CPUs retain every recurrent bit. The host, cable, scheduler and
independent references are unchanged. An existing paired script changes only
its two model identities, with its original binding retained for admission.
"""

import copy

from .checked_copy import replace_cpu
from .current_sample_linked import check_boundary, check_controller_history
from .current_sample_linked import checked_lineage as checked_coefficient_lineage
from .packet_state import project
from .packet_state_boot import FORMAT as PEER_FORMAT
from .packet_state_boot import checked_protocol_lineage as checked_peer_lineage
from .trace_hash import cpu_trace, phase_trace

FORMAT = "qwengameboy.checked-linked-protocol-lineage.v1"


def is_quiescent(driver):
    """Inspect an actual checked boundary; never advance or modify either CPU."""
    driver.check_running()
    return all(
        state["stage"] == "boundary"
        and machine.pending_events is None
        and not machine.decoder
        and not machine.read_elapsed
        and reference.cycles == machine.host.cycle
        and cursor == len(machine.input_trace)
        for machine, state, reference, cursor in zip(
            driver.scheduler.machines,
            driver.scheduler.states,
            driver.references,
            driver.cursors,
            strict=True,
        )
    )


def checked_protocol_lineage(document):
    """Admit retained peer/controller prefixes before either peer can mutate."""
    value = document.get("protocol_lineage")
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value)
        != {
            "format",
            "peers",
            "source_coefficient_lineage",
            "source_controller",
            "controller_model_rebinding",
            "cpu_execution",
            "scheduler_cable_host_reference_unchanged",
        }
        or value.get("format") != FORMAT
        or "coefficient_lineage" in document
        or not isinstance(value.get("peers"), list)
        or len(value["peers"]) != 2
        or value.get("cpu_execution") is not False
        or value.get("scheduler_cable_host_reference_unchanged") is not True
    ):
        raise ValueError("invalid paired protocol lineage")
    check_boundary(document)
    for i, peer in enumerate(value["peers"]):
        if not isinstance(peer, dict) or peer.get("format") != PEER_FORMAT:
            raise ValueError("invalid paired protocol peer lineage")
        state = document["linked"]["machines"][i]
        checked_peer_lineage({"machine": state, "protocol_lineage": peer})
        boundary = peer["boundary"]
        if (
            peer.get("source_coefficient_lineage") is not None
            or boundary["checked_commits"] > document["checked"][i]
            or type(boundary.get("generated_commits")) is not int
            or boundary["generated_commits"] != boundary["checked_commits"]
            or type(boundary.get("input_events")) is not int
            or not 0 <= boundary["input_events"] <= len(state["inputs"])
            or type(boundary.get("reference_cursor")) is not int
            or boundary["reference_cursor"] != boundary["input_events"]
            or boundary["reference_cursor"] > document["cursors"][i]
            or type(boundary.get("buttons")) is not int
            or not 0 <= boundary["buttons"] <= 255
        ):
            raise ValueError("paired protocol lineage differs from retained checked prefix")
    if any(
        value["peers"][0][key] != value["peers"][1][key]
        for key in ("prefix_model_hash", "active_model_hash")
    ):
        raise ValueError("paired protocol lineage requires one source and destination bank")
    parent = value["source_coefficient_lineage"]
    if parent is not None:
        # This is only a metadata admission view. No tensor is modified or used
        # to execute a CPU with a different identity.
        view = dict(document)
        view.pop("protocol_lineage")
        view["coefficient_lineage"] = parent
        view["linked"] = dict(document["linked"])
        view["linked"]["machines"] = []
        for state, peer in zip(document["linked"]["machines"], value["peers"], strict=True):
            machine = dict(state)
            machine["cpu"] = dict(state["cpu"], model_hash=peer["prefix_model_hash"])
            view["linked"]["machines"].append(machine)
        if "controller" in document:
            view["controller"] = copy.deepcopy(document["controller"])
            binding = list(view["controller"]["binding"])
            for i, peer in enumerate(value["peers"]):
                binding[i * 6] = peer["prefix_model_hash"]
            view["controller"]["binding"] = tuple(binding)
        checked_coefficient_lineage(view)
        for old, peer in zip(parent["peers"], value["peers"], strict=True):
            if old["active_model_hash"] != peer["prefix_model_hash"] or any(
                old["boundary"][key] > peer["boundary"][key]
                for key in (
                    "checked_commits",
                    "generated_commits",
                    "position",
                    "t_cycles",
                    "phase_tokens",
                    "input_events",
                    "reference_cursor",
                )
            ):
                raise ValueError("paired protocol coefficient parent exceeds its token prefix")
    check_controller_history(document, value)
    return copy.deepcopy(value)


def project_document(weights, document, *, compact_address_gates=True):
    """Return new coefficients/state, executing neither CPU nor a scheduler step."""
    if "protocol_lineage" in document:
        raise ValueError("paired protocol projection requires an original token lineage")
    check_boundary(document)
    parent = checked_coefficient_lineage(document)
    for i, machine in enumerate(document["linked"]["machines"]):
        if (
            document["linked"]["states"][i]["stage"] != "boundary"
            or machine["pending_events"] is not None
            or machine["decoder"]
            or machine["read_elapsed"]
            or document["references"][i]["cpu"]["cycles"] != machine["host"]["state"]["cycle"]
            or document["cursors"][i] != len(machine["inputs"])
        ):
            raise ValueError("paired protocol projection requires two quiescent checked boundaries")
    peers, target_weights, projected_cpus = [], None, []
    for i, machine in enumerate(document["linked"]["machines"]):
        bank, target, receipt = project(
            weights, machine["cpu"], compact_address_gates=compact_address_gates
        )
        if target_weights is None:
            target_weights = bank
        projected_cpus.append(target.snapshot())
        peers.append(
            {
                "format": PEER_FORMAT,
                "prefix_model_hash": receipt["source_model_hash"],
                "active_model_hash": receipt["target_model_hash"],
                "boundary": {
                    "checked_commits": document["checked"][i],
                    "generated_commits": len(machine["commits"]),
                    "position": receipt["position"],
                    "t_cycles": machine["host"]["state"]["cycle"],
                    "cpu_trace_sha256": cpu_trace(machine["commits"])[0],
                    "phase_tokens": len(machine["phase_tokens"]),
                    "phase_sha256": phase_trace(machine["phase_tokens"]),
                    "input_events": len(machine["inputs"]),
                    "reference_cursor": document["cursors"][i],
                    "buttons": machine["host"]["state"]["buttons"],
                },
                "source_coefficient_lineage": None,
                "projection": receipt,
            }
        )
    result = replace_cpu(document, {id(m["cpu"]): None for m in document["linked"]["machines"]})
    result.pop("coefficient_lineage", None)
    for machine, cpu in zip(result["linked"]["machines"], projected_cpus, strict=True):
        machine["cpu"] = cpu
    if peers[0]["active_model_hash"] != peers[1]["active_model_hash"]:
        raise ValueError("paired protocol projection derived different destination identities")
    if "controller" in result:
        binding = list(result["controller"]["binding"])
        for i, peer in enumerate(peers):
            binding[i * 6] = peer["active_model_hash"]
        result["controller"]["binding"] = tuple(binding)
    result["protocol_lineage"] = {
        "format": FORMAT,
        "peers": peers,
        "source_coefficient_lineage": parent,
        "source_controller": copy.deepcopy(document.get("controller")),
        "controller_model_rebinding": "controller" in document,
        "cpu_execution": False,
        "scheduler_cable_host_reference_unchanged": True,
    }
    checked_protocol_lineage(result)
    return target_weights, result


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
    if len(set(paths)) != len(paths) or any(p.exists() for p in paths[3:]):
        parser.error("retain source/packet banks; choose distinct fresh state and report outputs")

    def digest(path):
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()

    torch.set_num_threads(1)
    source_paths = [
        Path(__file__).with_name(name)
        for name in (
            "packet_state_linked.py",
            "packet_state_boot.py",
            "packet_state.py",
            "current_sample_linked.py",
            "current_sample_boot.py",
            "current_sample_weights.py",
            "linked_validation.py",
            "linked_actions.py",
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
    target = NativeFeedbackExecutor(existing).model_hash
    if any(peer["active_model_hash"] != target for peer in ledger["peers"]):
        raise ValueError("existing packet bank differs from the canonical derived destination")
    if [digest(path) for path in paths[:3]] != before or {
        path.name: digest(path) for path in source_paths
    } != source_hashes:
        raise ValueError("source files or implementation changed during paired protocol projection")
    paths[3].parent.mkdir(parents=True, exist_ok=True)
    checkpoint.save_snapshot(document, paths[3])
    report = {
        "format": "qwengameboy.checked-linked-packet-projection.v1",
        "execution_commit": commit,
        "source_weights_sha256": before[0],
        "source_state_sha256": before[1],
        "packet_weights_sha256": before[2],
        "output_state_sha256": digest(paths[3]),
        "protocol_lineage": ledger,
        "existing_packet_bank_verified": True,
        "host_schema_conversion": False,
        "cpu_execution": False,
        "scheduler_cable_host_reference_unchanged": True,
        "controller_model_rebinding": ledger["controller_model_rebinding"],
        "proof_status": "checked paired state conversion; future actual execution needs independent validation",
        "source_sha256": source_hashes,
    }
    write_private(paths[4], (json.dumps(report, indent=2) + "\n").encode())
    print(
        json.dumps(
            {"boundaries": [peer["boundary"] for peer in ledger["peers"]], "cpu_execution": False}
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()

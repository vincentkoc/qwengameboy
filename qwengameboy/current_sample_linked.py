"""Explicit paired zero-tap projection, including pending phases and deadlines.

Only convolution history behind proved zero coefficients is discarded. An
existing paired controller changes its two model identities explicitly; its
buttons, action history, clocks and deadlines are retained verbatim.
"""

import copy
import hashlib
from types import SimpleNamespace

from .checked_copy import replace_cpu
from .current_sample_boot import FORMAT as PEER_FORMAT
from .current_sample_boot import checked_lineage as checked_peer_lineage
from .current_sample_state import project
from .current_sample_weights import compact
from .linked_actions import LinkedActionScript
from .trace_hash import cpu_trace, phase_trace

FORMAT = "qwengameboy.checked-linked-coefficient-lineage.v1"


def script_boundary(document):
    """Read-only controller validation view; no execution or input methods."""
    machines = []
    for state in document["linked"]["machines"]:
        cpu, host = state["cpu"], state["host"]["state"]
        machines.append(
            SimpleNamespace(
                backend=SimpleNamespace(model_hash=cpu["model_hash"], position=cpu["position"]),
                host=SimpleNamespace(cycle=host["cycle"], buttons=host["buttons"]),
                commits=state["commits"],
                input_trace=state["inputs"],
            )
        )
    return SimpleNamespace(
        scheduler=SimpleNamespace(machines=machines),
        checked=document["checked"],
        cursors=document["cursors"],
        check_running=lambda: None,
    )


def check_boundary(document):
    from .linked_validation import FORMAT as LINKED_FORMAT

    if (
        document.get("format") != LINKED_FORMAT
        or len(document.get("linked", {}).get("machines", [])) != 2
        or len(document["linked"].get("states", [])) != 2
        or any(
            len(document.get(k, [])) != 2
            for k in ("checked", "cursors", "references", "rom_sha256")
        )
    ):
        raise ValueError("paired projection requires a checked linked boundary")
    clocks = []
    for i, state in enumerate(document["linked"]["machines"]):
        checked, cursor = document["checked"][i], document["cursors"][i]
        reference = document["references"][i]
        stage = document["linked"]["states"][i]
        clock = state["host"]["state"]["cycle"]
        if (
            hashlib.sha256(state["program"]).hexdigest() != document["rom_sha256"][i]
            or type(checked) is not int
            or checked < 0
            or checked + int(stage["stage"] == "end") != len(state["commits"])
            or type(cursor) is not int
            or not 0 <= cursor <= len(state["inputs"])
            or reference["cpu"]["cycles"] != reference["bus"]["clock"]
            or reference["cpu"]["cycles"] > clock
            or not stage["finished"]
            and stage["due"] < clock
        ):
            raise ValueError("paired projection checked phase/count/clock mismatch")
        clocks.append(clock)
    if clocks[0] != clocks[1]:
        raise ValueError("paired projection requires the same shared clock")
    if "controller" in document:
        LinkedActionScript.restore(script_boundary(document), document["controller"])


def checked_lineage(document):
    """Validate both retained prefixes and the explicitly rebound controller."""
    value = document.get("coefficient_lineage")
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value)
        != {
            "format",
            "peers",
            "source_controller",
            "controller_model_rebinding",
            "cpu_execution",
            "scheduler_cable_host_reference_unchanged",
        }
        or value.get("format") != FORMAT
        or not isinstance(value.get("peers"), list)
        or len(value["peers"]) != 2
        or value.get("cpu_execution") is not False
        or value.get("scheduler_cable_host_reference_unchanged") is not True
    ):
        raise ValueError("invalid paired coefficient lineage")
    check_boundary(document)
    for i, peer in enumerate(value["peers"]):
        state = document["linked"]["machines"][i]
        checked_peer_lineage({"machine": state, "coefficient_lineage": peer})
        boundary = peer["boundary"]
        generated, phases = (boundary.get(k) for k in ("generated_commits", "phase_tokens"))
        if (
            boundary["checked_commits"] > document["checked"][i]
            or type(generated) is not int
            or generated not in (boundary["checked_commits"], boundary["checked_commits"] + 1)
            or generated > len(state["commits"])
            or boundary.get("generated_trace_sha256") != cpu_trace(state["commits"], generated)[0]
            or type(phases) is not int
            or not 0 <= phases <= len(state["phase_tokens"])
            or boundary.get("phase_prefix_sha256") != phase_trace(state["phase_tokens"], phases)
            or type(boundary.get("input_events")) is not int
            or not 0 <= boundary["input_events"] <= len(state["inputs"])
            or type(boundary.get("reference_cursor")) is not int
            or not 0 <= boundary["reference_cursor"] <= document["cursors"][i]
            or boundary["reference_cursor"] > boundary["input_events"]
            or type(boundary.get("buttons")) is not int
            or not 0 <= boundary["buttons"] <= 255
        ):
            raise ValueError("paired coefficient lineage differs from retained phase/prefix")
    check_controller_history(document, value)
    return copy.deepcopy(value)


def check_controller_history(document, value):
    """Validate an explicitly rebound controller against its retained boundary."""
    source = value.get("source_controller")
    if source is not None:
        current = document.get("controller")
        if not isinstance(source, dict) or not isinstance(current, dict):
            raise ValueError("paired coefficient lineage requires its retained controller")
        index = source.get("index")
        if (
            type(index) is not int
            or not 0 <= index <= current["index"]
            or source.get("actions") != current["actions"]
            or source.get("completed") != current["completed"][:index]
            or value.get("controller_model_rebinding") is not True
        ):
            raise ValueError("paired coefficient lineage controller history differs")
        original = {"linked": {"machines": []}, "checked": [], "cursors": []}
        for peer in value["peers"]:
            b = peer["boundary"]
            original["linked"]["machines"].append(
                {
                    "cpu": {"model_hash": peer["prefix_model_hash"], "position": b["position"]},
                    "host": {"state": {"cycle": b["t_cycles"], "buttons": b["buttons"]}},
                    "commits": range(b["generated_commits"]),
                    "inputs": range(b["input_events"]),
                }
            )
            original["checked"].append(b["checked_commits"])
            original["cursors"].append(b["reference_cursor"])
        LinkedActionScript.restore(script_boundary(original), source)
        if current["index"] == index:
            if any(
                source.get(k) != current.get(k) for k in ("deadline", "started_at", "start_checked")
            ):
                raise ValueError("paired coefficient lineage pending deadline differs")
        elif source.get("deadline") is not None:
            completed = current["completed"][index]
            if (
                completed["started_at"] != source["started_at"]
                or completed["completed_at"] < source["deadline"]
            ):
                raise ValueError("paired coefficient lineage completed deadline differs")
    elif value.get("controller_model_rebinding") is not False:
        raise ValueError("paired coefficient lineage has no controller to rebind")


def project_document(weights, document):
    """Return a new paired state; execute neither CPU and preserve the source."""
    if "coefficient_lineage" in document:
        raise ValueError("paired projection requires an original coefficient lineage")
    check_boundary(document)
    result = replace_cpu(
        document, {id(source["cpu"]): None for source in document["linked"]["machines"]}
    )
    peers = []
    for i, source in enumerate(document["linked"]["machines"]):
        target, receipt = project(weights, source["cpu"])
        result["linked"]["machines"][i]["cpu"] = target.snapshot()
        peers.append(
            {
                "format": PEER_FORMAT,
                "prefix_model_hash": receipt["source_model_hash"],
                "active_model_hash": receipt["target_model_hash"],
                "boundary": {
                    "checked_commits": document["checked"][i],
                    "generated_commits": len(source["commits"]),
                    "generated_trace_sha256": cpu_trace(source["commits"])[0],
                    "position": receipt["position"],
                    "t_cycles": source["host"]["state"]["cycle"],
                    "cpu_trace_sha256": cpu_trace(source["commits"], document["checked"][i])[0],
                    "phase_tokens": len(source["phase_tokens"]),
                    "phase_prefix_sha256": phase_trace(source["phase_tokens"]),
                    "input_events": len(source["inputs"]),
                    "reference_cursor": document["cursors"][i],
                    "buttons": source["host"]["state"]["buttons"],
                },
                "projection": receipt,
            }
        )
    if "controller" in result:
        # Only these two model identities change; preserve every other field.
        binding = list(result["controller"]["binding"])
        for i, peer in enumerate(peers):
            binding[i * 6] = peer["active_model_hash"]
        result["controller"]["binding"] = tuple(binding)
    result["coefficient_lineage"] = {
        "format": FORMAT,
        "peers": peers,
        "source_controller": copy.deepcopy(document.get("controller")),
        "controller_model_rebinding": "controller" in document,
        "cpu_execution": False,
        "scheduler_cable_host_reference_unchanged": True,
    }
    checked_lineage(result)
    return compact(weights), result

"""Private checked-boundary snapshots; scalar state is never a model input."""

import copy
import hashlib
import os
import tempfile
from dataclasses import fields
from pathlib import Path

from . import checkpoint
from .phase_reference import PhaseBus
from .reference import CPU

FORMAT = "qwengameboy.private-boot.v1"
BUS_FIELDS = ("ram", "eram", "bank", "ram_bank", "ram_enabled", "control", "clock")


def private_path(path):
    path = Path(path).resolve()
    if path.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("private cartridge state and receipts must be outside the repository")
    return path


def save_validated(machine, reference, data, path, controller=None):
    path = private_path(path)
    bus = reference.bus
    if (
        machine.pending_events is not None
        or machine.decoder
        or bus.clock != machine.host.cycle
        or reference.cycles != bus.clock
        or bus.cursor != len(bus.inputs)
        or bus.read_cursor != len(bus.read_times)
    ):
        raise ValueError("validation snapshot requires a completely checked instruction boundary")
    document = {
        "format": FORMAT,
        "rom_sha256": hashlib.sha256(data).hexdigest(),
        "checked_commits": len(machine.commits),
        "machine": machine.snapshot(),
        "cpu": {f.name: getattr(reference, f.name) for f in fields(CPU) if f.name != "bus"},
        "bus": {name: getattr(bus, name) for name in BUS_FIELDS},
    }
    if getattr(machine, "coefficient_lineage", None) is not None:
        document["coefficient_lineage"] = copy.deepcopy(machine.coefficient_lineage)
    if getattr(machine, "protocol_lineage", None) is not None:
        document["protocol_lineage"] = copy.deepcopy(machine.protocol_lineage)
    if getattr(machine, "controller_lineage", None) is not None:
        if controller is None:
            raise ValueError("script model lineage requires its retained checked controller")
        document["controller_lineage"] = copy.deepcopy(machine.controller_lineage)
    if controller is not None:
        if controller.machine is not machine:
            raise ValueError("controller belongs to a different machine")
        document["controller"] = controller.snapshot()
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, scratch = tempfile.mkstemp(prefix=".qgb-boot-", dir=path.parent)
    os.close(descriptor)
    try:
        checkpoint.save_snapshot(document, scratch)
        os.chmod(scratch, 0o600)
        os.replace(scratch, path)
    finally:
        Path(scratch).unlink(missing_ok=True)


def check_document(document, data):
    """Check the retained scalar/compiled boundary without executing either CPU."""
    if (
        document["format"] != FORMAT
        or document["rom_sha256"] != hashlib.sha256(data).hexdigest()
        or document["machine"]["program"] != data
        or document["checked_commits"] != len(document["machine"]["commits"])
        or document["cpu"]["cycles"] != document["bus"]["clock"]
        or document["bus"]["clock"] != document["machine"]["host"]["state"]["cycle"]
    ):
        raise ValueError("private validation snapshot provenance/boundary mismatch")


def restore_validated(machine, data, path, *, include_controller=False):
    document = checkpoint.load_snapshot(private_path(path))
    check_document(document, data)
    if document["machine"]["cpu"]["model_hash"] != machine.backend.model_hash:
        raise ValueError("incompatible checked snapshot model identity")
    from .current_sample_boot import checked_lineage

    lineage = checked_lineage(document)
    from .packet_state_boot import checked_protocol_lineage

    protocol_lineage = checked_protocol_lineage(document)
    from .controlled_state import checked_lineage as checked_controller_lineage

    controller_lineage = checked_controller_lineage(document)
    if "controller" in document and not include_controller:
        raise ValueError("snapshot contains an action script; use --continue-actions")
    bus = PhaseBus(
        data,
        "mbc3",
        dmg_io=True,
        bus_start=machine.compiled.tables.get("bus_start", False),
        lcd_power_edges=machine.compiled.tables.get("lcd_power_edges", False),
        dmg_palette_edges=machine.compiled.tables.get("dmg_palette_edges", False),
    )
    for name in BUS_FIELDS:
        setattr(bus, name, document["bus"][name])
    reference = CPU(bus=bus, **document["cpu"])
    machine.restore(document["machine"])
    machine.coefficient_lineage = lineage
    machine.protocol_lineage = protocol_lineage
    machine.controller_lineage = controller_lineage
    machine.controller_history = (
        copy.deepcopy(controller_lineage["source_controller"]["completed"])
        if controller_lineage is not None
        else None
    )
    return (reference, document.get("controller")) if include_controller else reference

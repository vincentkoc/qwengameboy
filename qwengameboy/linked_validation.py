"""Independent CPU/access checking around two actual emitted peer streams.

References consume disclosed peripheral inputs only and never supply execution
results. Checkpoints distinguish a generated record awaiting its clock tail
from a completed and independently checked record.
"""

import copy
import hashlib
from dataclasses import fields

from .bootstate import BUS_FIELDS
from .core import CYCLES
from .core_validate import compare
from .phase_reference import PhaseBus
from .reference import CPU

FORMAT = "qwengameboy.checked-linked.v1"


class LinkedValidation:
    def __init__(self, scheduler, references, *, cursors=None):
        if len(references) != 2:
            raise ValueError("two independent CPU references required")
        if any(s["stage"] != "boundary" for s in scheduler.states):
            raise ValueError("attach at completed linked CPU boundaries")
        self.scheduler = scheduler
        self.references = list(references)
        self.cursors = list(cursors) if cursors is not None else [0, 0]
        self.checked = [len(m.commits) for m in scheduler.machines]
        self.failed = False
        self.coefficient_lineage = None
        self.protocol_lineage = None
        if len(self.cursors) != 2:
            raise ValueError("two input cursors required")
        for m, ref, cursor in zip(scheduler.machines, self.references, self.cursors):
            if (
                not isinstance(ref.bus, PhaseBus)
                or ref.cycles != ref.bus.clock
                or ref.cycles != m.host.cycle
                or type(cursor) is not int
                or not 0 <= cursor <= len(m.input_trace)
            ):
                raise ValueError("attach checked references at completed CPU boundaries")

    def check_running(self):
        if self.failed:
            raise RuntimeError("linked validation stopped; restore a healthy checkpoint")

    def step(self):
        self.check_running()
        try:
            completed = self.scheduler.step()
            for i, generated, _ in completed:
                m, ref = self.scheduler.machines[i], self.references[i]
                if len(m.commits) != self.checked[i] + 1:
                    raise ValueError("linked checked-record cursor differs")
                ref.bus.begin(m.input_trace[self.cursors[i] :], ref.cycles)
                compare(list(m.commits[-1]), ref)
                ref.bus.finish(generated[CYCLES])
                if ref.cycles != m.host.cycle:
                    raise ValueError("linked checked CPU clock differs")
                self.cursors[i] = len(m.input_trace)
                self.checked[i] += 1
            return completed
        except Exception:
            self.failed = True
            raise

    def set_buttons(self, peer, mask):
        self.check_running()
        self.scheduler.set_buttons(peer, mask)

    def snapshot(self):
        self.check_running()
        document = {
            "format": FORMAT,
            "rom_sha256": [hashlib.sha256(m.program).hexdigest() for m in self.scheduler.machines],
            "linked": self.scheduler.snapshot(),
            "cursors": self.cursors.copy(),
            "checked": self.checked.copy(),
            "references": copy.deepcopy(
                [
                    {
                        "cpu": {
                            f.name: getattr(ref, f.name) for f in fields(CPU) if f.name != "bus"
                        },
                        "bus": {name: getattr(ref.bus, name) for name in BUS_FIELDS},
                    }
                    for ref in self.references
                ]
            ),
        }
        if self.coefficient_lineage is not None:
            document["coefficient_lineage"] = copy.deepcopy(self.coefficient_lineage)
        if self.protocol_lineage is not None:
            document["protocol_lineage"] = copy.deepcopy(self.protocol_lineage)
        return document

    def restore(self, saved):
        from .current_sample_linked import checked_lineage
        from .packet_state_linked import checked_protocol_lineage

        lineage = checked_lineage(saved)
        protocol = checked_protocol_lineage(saved)
        machines = self.scheduler.machines
        if (
            saved.get("format") != FORMAT
            or saved.get("rom_sha256") != [hashlib.sha256(m.program).hexdigest() for m in machines]
            or any(len(saved.get(k, [])) != 2 for k in ("cursors", "checked", "references"))
            or len(saved.get("linked", {}).get("machines", [])) != 2
            or len(saved["linked"].get("states", [])) != 2
        ):
            raise ValueError("checked linked snapshot provenance mismatch")
        references = []
        for i, m in enumerate(machines):
            state, ref = saved["linked"]["machines"][i], saved["references"][i]
            cursor, checked = saved["cursors"][i], saved["checked"][i]
            pending = int(saved["linked"]["states"][i]["stage"] == "end")
            if (
                state["program"] != m.program
                or state["cpu"]["model_hash"] != m.backend.model_hash
                or type(cursor) is not int
                or not 0 <= cursor <= len(state["inputs"])
                or type(checked) is not int
                or checked < 0
                or checked + pending != len(state["commits"])
                or ref["cpu"]["cycles"] != ref["bus"]["clock"]
                or ref["cpu"]["cycles"] > state["host"]["state"]["cycle"]
            ):
                raise ValueError("checked linked snapshot boundary mismatch")
            bus = PhaseBus(
                m.program.ljust(32768, b"\0"),
                m.compiled.tables.get("mapper", "none"),
                dmg_io=bool(m.compiled.tables.get("dmg_io")),
                bus_start=bool(m.compiled.tables.get("bus_start")),
            )
            for name in BUS_FIELDS:
                setattr(bus, name, copy.deepcopy(ref["bus"][name]))
            references.append(CPU(bus=bus, **ref["cpu"]))
        try:
            self.scheduler.restore(saved["linked"])
        except Exception:
            self.failed = True
            raise
        self.references = references
        self.cursors, self.checked = saved["cursors"].copy(), saved["checked"].copy()
        self.coefficient_lineage = lineage
        self.protocol_lineage = protocol
        self.failed = False

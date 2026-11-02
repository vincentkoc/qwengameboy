"""Read-only run bounds over independently checked ordinary WRAM observations."""


class MemoryStop:
    def __init__(self, specification):
        if (
            not isinstance(specification, dict)
            or set(specification) != {"version", "bytes", "stable_frames"}
            or type(specification["version"]) is not int
            or specification["version"] != 1
            or type(specification["stable_frames"]) is not int
            or not 1 <= specification["stable_frames"] <= 120
            or not isinstance(specification["bytes"], list)
            or not 1 <= len(specification["bytes"]) <= 64
            or any(
                not isinstance(row, list)
                or len(row) != 2
                or type(row[0]) is not int
                or not 0xC000 <= row[0] < 0xE000
                or type(row[1]) is not int
                or not 0 <= row[1] <= 255
                for row in specification["bytes"]
            )
        ):
            raise ValueError(
                "memory stop requires distinct WRAM byte expectations and stable frames"
            )
        self.expected = tuple(tuple(row) for row in specification["bytes"])
        if len({a for a, _ in self.expected}) != len(self.expected):
            raise ValueError("memory stop requires distinct WRAM byte expectations")
        self.stable_frames = specification["stable_frames"]
        self.machine = None
        self.since = self.match = None

    def bind(self, machine):
        if self.machine is not None:
            raise ValueError("memory stop is bound once per validation session")
        self.machine = machine

    def checked(self, machine, reference):
        if machine is not self.machine or reference.bus.clock != machine.host.cycle:
            raise ValueError("memory stop requires its completely checked machine boundary")
        observed = tuple((a, machine.host.mirror[a]) for a, _ in self.expected)
        if any(reference.bus.ram[a] != v for a, v in observed):
            raise AssertionError("memory stop emitted/scalar WRAM observations differ")
        if observed != self.expected or not machine.host.mirror[0xFF40] & 128:
            self.since = None
            return False
        frame = machine.host.completed_frames
        if self.since is None:
            # Exclude the partial display containing the first matching write.
            self.since = frame + 1
        if frame - self.since < self.stable_frames:
            return False
        self.match = {
            "t_cycles": machine.host.cycle,
            "checked_records": len(machine.commits),
            "completed_frames": frame,
            "matching_since_frame": self.since,
        }
        return True

    def report(self):
        return {
            "specification": {
                "version": 1,
                "bytes": [list(row) for row in self.expected],
                "stable_frames": self.stable_frames,
            },
            "match": self.match,
            "scope": "read-only checked WRAM run bound; no pixel/menu, C timing or gameplay proof; "
            "stability restarts on resume; pending controller deadlines remain unchanged",
        }

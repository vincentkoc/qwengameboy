from qwengameboy import checkpoint, core
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.numpy_backend import Executor
from qwengameboy.sparse_weights import emit


def test_reload_standalone_sparse_checkpoint_without_ir(tmp_path):
    compiled = core.compile_core(pages=((0, "rom"), (0xC000, "ram")), rom_size=0x8000)
    weights = emit(compiled)
    path = tmp_path / "cpu.safetensors"
    checkpoint.save(weights, path)
    restored = checkpoint.load(path)
    assert Executor(weights).model_hash == Executor(restored).model_hash
    program = bytes([0x31, 0x40, 0xC0, 0x3E, 42, 0xF5, 0xAF, 0xF1, 0x76]).ljust(32768, b"\0")
    machine = Machine(checkpoint.descriptor(restored), restored, program)
    for _ in range(2):
        machine.instruction()
    snapshot_path = tmp_path / "snapshot.safetensors"
    checkpoint.save_snapshot(machine.snapshot(), snapshot_path)
    assert machine.run()[core.A] == 42
    replay = Machine(checkpoint.descriptor(restored), restored, bytes(32768))
    replay.restore(checkpoint.load_snapshot(snapshot_path))
    assert replay.run()[core.A] == 42
    assert replay.commits == machine.commits
    assert replay.host.snapshot() == machine.host.snapshot()
    assert compare([t for r in machine.commits for t in r], oracle(program)) == 6
    assert path.stat().st_size < weights.capacity()["dense_bf16_bytes"] // 10


def test_large_trace_tree_and_sequence_types_round_trip_outside_header(tmp_path):
    import json

    import numpy as np
    from safetensors import safe_open

    from qwengameboy.peripherals import Event

    rows = [tuple(range(35))] * 120000
    original = {
        "commits": rows,
        "phases": [(i * 4, i % 1000) for i in range(120000)],
        "inputs": [(Event(i, -3, 1, "compiled-read-phase"), [1, 2]) for i in range(2000)],
        "vector": tuple(range(64)),
        "list_rows": [list(range(5)) for _ in range(8)],
        "tuple_rows": tuple(tuple(range(5)) for _ in range(8)),
        "mixed": [[0, True]] * 8,
        "ragged": [[0], [0, 1], (), (True,)],
        "large_int": [2**80] * 32,
        "empty": [[], (), set()],
        "raw": bytearray(b"abc"),
        "array": np.array([0x80000000, 0x7FC01234], dtype=np.uint32).view(np.float32),
    }
    path = tmp_path / "long.safetensors"
    checkpoint.save_snapshot(original, path)
    with safe_open(str(path), framework="pt") as f:
        assert f.metadata() == {
            "format": checkpoint.SNAPSHOT_FORMAT,
            "tree_encoding": "zlib-json.v1",
        }
        assert len(json.dumps(f.metadata())) < 128
        assert len(list(f.keys())) < 12
    restored = checkpoint.load_snapshot(path)
    expected_bits = original.pop("array").view(np.uint32)
    assert np.array_equal(restored.pop("array").view(np.uint32), expected_bits)
    assert restored == original
    assert type(restored["commits"]) is list and type(restored["commits"][0]) is tuple
    assert type(restored["vector"]) is tuple and type(restored["vector"][0]) is int
    assert type(restored["list_rows"][0]) is list and type(restored["tuple_rows"]) is tuple
    assert type(restored["mixed"][0][1]) is bool and type(restored["raw"]) is bytearray


def test_legacy_header_tree_remains_readable(tmp_path):
    import json

    import torch
    from safetensors.torch import save_file

    path = tmp_path / "legacy.safetensors"
    tree = {
        "type": "dict",
        "items": [["number", 42], ["data", {"type": "bytes", "tensor": "array0"}]],
    }
    save_file(
        {"array0": torch.tensor([0, 1, 255], dtype=torch.uint8)},
        str(path),
        metadata={"format": checkpoint.LEGACY_SNAPSHOT_FORMAT, "tree": json.dumps(tree)},
    )
    assert checkpoint.load_snapshot(path) == {"number": 42, "data": bytes([0, 1, 255])}


def test_packed_event_sequences_preserve_all_types_and_integer_bits(tmp_path):
    from qwengameboy.peripherals import Event

    trace = []
    for i in range(68):
        e = Event(-(1 << 63) + i, (1 << 63) - 1 - i, i, ("", "phase", "λ\0")[i % 3])
        tokens = [-(1 << 63), (1 << 63) - 1] if i % 5 else []
        if i & 1:
            tokens = tuple(tokens)
        trace.append((e, tokens) if i & 2 else [e, tokens])
    original = {
        "trace": tuple(trace),
        "events": [row[0] for row in trace],
        "small": trace[:31],
        "bool": [(Event(True, 1, 2, "x"), [False])] * 40,
        "large": [(Event(1 << 80, 1, 2, "x"), [1 << 80])] * 40,
    }
    path = tmp_path / "events.safetensors"
    checkpoint.save_snapshot(original, path)
    actual = checkpoint.load_snapshot(path)
    assert actual == original
    assert type(actual["trace"]) is tuple and type(actual["events"]) is list
    for a, b in zip(actual["trace"], trace):
        assert type(a) is type(b) and type(a[1]) is type(b[1])
        assert all(type(v) is int for v in a[1])
    assert actual["bool"][0][0].cycle is True and actual["bool"][0][1][0] is False


def test_packed_event_payload_rejects_malformed_metadata_and_rows(tmp_path):
    import json
    import zlib

    import numpy as np
    import pytest
    import torch
    from safetensors.torch import load_file, save_file

    from qwengameboy.peripherals import Event

    path = tmp_path / "bad.safetensors"
    checkpoint.save_snapshot([(Event(i, -3, i, "phase"), [i]) for i in range(40)], path)
    saved = load_file(path)
    tree = json.loads(zlib.decompress(saved["snapshot_tree"].numpy().tobytes()))
    assert tree["type"] == "event_token_sequence"

    def check(change=None, payload=None, version=checkpoint.SNAPSHOT_FORMAT):
        current = dict(tree)
        if change:
            current.update(change)
        tensors = dict(saved)
        if payload is not None:
            tensors[tree["tensor"]] = torch.tensor(list(payload), dtype=torch.uint8)
        encoded = zlib.compress(json.dumps(current).encode())
        tensors["snapshot_tree"] = torch.tensor(list(encoded), dtype=torch.uint8)
        save_file(tensors, str(path), metadata={"format": version, "tree_encoding": "zlib-json.v1"})
        with pytest.raises(ValueError, match="packed event"):
            checkpoint.load_snapshot(path)

    for change in (
        {"rows": True},
        {"rows": 31},
        {"rows": 1 << 80},
        {"tokens": False},
        {"tokens": 0},
        {"sources": ["phase", "phase"]},
        {"outer": "set"},
    ):
        check(change)
    raw = zlib.decompress(saved[tree["tensor"]].numpy().tobytes())
    for column, value in ((3, -1), (3, 1), (4, -1), (4, 2), (5, 4)):
        modified = np.frombuffer(raw, dtype="<i8").copy()
        modified[column] = value
        check(payload=zlib.compress(modified.tobytes()))
    check(payload=zlib.compress(raw[:-8]))
    check(payload=zlib.compress(raw) + b"trailing")
    check(version=checkpoint.PREVIOUS_SNAPSHOT_FORMAT)


def test_previous_v2_event_tree_remains_readable(tmp_path):
    import json
    import zlib

    import torch
    from safetensors.torch import save_file

    from qwengameboy.peripherals import Event

    events = [Event(i, -3, 1, "phase") for i in range(40)]
    tree = {
        "type": "list",
        "items": [
            {"type": "event", "value": [e.cycle, e.address, e.value, e.source]} for e in events
        ],
    }
    encoded = zlib.compress(json.dumps(tree).encode())
    path = tmp_path / "v2.safetensors"
    save_file(
        {"snapshot_tree": torch.tensor(list(encoded), dtype=torch.uint8)},
        str(path),
        metadata={"format": checkpoint.PREVIOUS_SNAPSHOT_FORMAT, "tree_encoding": "zlib-json.v1"},
    )
    assert checkpoint.load_snapshot(path) == events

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

"""Separate access gates are circuit inputs, not host-side CPU execution."""

import copy
from types import SimpleNamespace

import pytest
from test_lcd_timing import powered
from test_sameboy_ppu_trace import (
    test_actual_two_frames_match_cpu_disabled_sameboy_ppu as actual_two_frames,
)
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.circuit import STEP, token
from qwengameboy.core_validate import compare, oracle
from qwengameboy.machine import Machine
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.peripherals import Peripherals
from qwengameboy.sparse_weights import emit


@pytest.fixture(scope="module")
def executor():
    return NativeExecutor(
        emit(
            k.compile_core(
                k.DEFAULT_PAGES + ((0xFE80, "ram"),),
                bus_control=True,
                split_bus=True,
            )
        )
    )


@pytest.mark.parametrize(
    "address,reads,writes",
    [
        (address, reads, writes)
        for address in (0x8000, 0xFE00)
        for reads in (False, True)
        for writes in (False, True)
    ],
)
def test_actual_compiled_read_write_gates_and_recovery(executor, address, reads, writes):
    vram = address == 0x8000
    flags = 128 | (int(reads) << (1 if vram else 2)) | (int(writes) << (3 if vram else 4))
    program = bytes(
        [
            0x3E,
            42,
            0xEA,
            address & 255,
            address >> 8,
            0xFA,
            address & 255,
            address >> 8,
            0x10,
            0,
            0xFA,
            address & 255,
            address >> 8,
            0x76,
        ]
    )
    memory = {address: 1} | dict(enumerate(program, 0xFF80))
    initial = {k.BUS: flags, k.PCLO: 0x80, k.PCHI: 0xFF}
    reference = oracle(b"", initial, memory)
    executor.reset()
    assert compare(executor.run(k.seed(b"", initial, memory)), reference) == 4
    assert reference.a == (255 if reads else 1 if writes else 42)
    assert reference.bus.ram[address] == (1 if writes else 42)
    reference.bus.control = 128
    reference.stopped = False
    assert compare(executor.run([token(k.BUS, 128), k.WAKE, STEP]), reference) == 2
    assert reference.a == (1 if writes else 42)


@pytest.mark.parametrize("address", [0xC000, 0xFF90, 0xFF46])
def test_split_dma_keeps_hram_and_restart_exceptions(executor, address):
    program = bytes(
        [0x3E, 42, 0xEA, address & 255, address >> 8, 0xFA, address & 255, address >> 8, 0x76]
    )
    memory = {address: 1} | dict(enumerate(program, 0xFF80))
    initial = {k.BUS: 129, k.PCLO: 0x80, k.PCHI: 0xFF}
    reference = oracle(b"", initial, memory)
    executor.reset()
    assert compare(executor.run(k.seed(b"", initial, memory)), reference) == 4
    assert reference.a == (42 if address == 0xFF90 else 255)
    assert reference.bus.ram[address] == (1 if address == 0xC000 else 42)


def test_split_ppu_read_write_gates_match_independent_oracle_every_t(sources):  # noqa: F811
    p, checker = powered(sources)
    p.split_bus = True
    try:
        for elapsed in range(140449):
            observed = checker.signals()
            flags = p.bus_flags()
            actual = [bool(flags & mask) for mask in (4, 16, 2, 8)]
            assert actual == [
                bool(observed[name])
                for name in (
                    "oam_read_blocked",
                    "oam_write_blocked",
                    "vram_read_blocked",
                    "vram_write_blocked",
                )
            ], (elapsed, actual, observed)
            p.tick(1)
            checker._advance(p.cycle)
    finally:
        checker.close()


def test_split_snapshot_and_compiled_profile_admission(executor):
    p = Peripherals(split_bus=True)
    saved = p.snapshot()
    for value in (None, 1, "split"):
        bad = copy.deepcopy(saved)
        bad["state"]["split_bus"] = value
        with pytest.raises(ValueError, match="split bus"):
            p.restore(bad)
        assert p.snapshot() == saved
    bad = copy.deepcopy(saved)
    del bad["state"]["split_bus"]
    with pytest.raises(ValueError, match="split bus"):
        p.restore(bad)
    saved["version"] = 14
    with pytest.raises(ValueError, match="legacy snapshot"):
        p.restore(saved)
    saved["state"].pop("split_bus")
    p.restore(saved)
    assert not p.split_bus
    for options in ({"split_bus": True}, {"split_bus": 1, "bus_control": True}):
        with pytest.raises(ValueError, match="split bus"):
            k.compile_core(**options)
    with pytest.raises(ValueError, match="compiled split bus"):
        Machine(SimpleNamespace(tables={"split_bus": "false"}), None, b"")
    compiled = k.compile_core(((0, "rom"),), bus_control=True, split_bus=True)
    machine = Machine(compiled, emit(compiled), b"")
    snapshot = machine.snapshot()
    snapshot["host"]["state"]["split_bus"] = False
    before = machine.snapshot()
    with pytest.raises(ValueError, match="split bus profile"):
        machine.restore(snapshot)
    assert machine.host.snapshot() == before["host"]
    assert machine.backend.position == before["cpu"]["position"]


def test_split_bus_small_weights_match_stock_hf():
    import torch

    from qwengameboy.weights import emit as dense
    from qwengameboy.weights import free_run

    torch.set_num_threads(1)
    compiled = k.compile_core(((0, "rom"), (0xFE00, "ram")), bus_control=True, split_bus=True)
    program = bytes([0x3E, 42, 0xEA, 0, 0xFE, 0xFA, 0, 0xFE, 0x76])
    model, _ = dense(compiled)
    for flags in (132, 144):
        initial, memory = {k.BUS: flags}, {0xFE00: 1}
        actual, _ = free_run(model, k.seed(program, initial, memory), limit=200)
        reference = oracle(program, initial, memory)
        assert compare(actual, reference) == 4
        assert reference.a == (255 if flags == 132 else 1)
        assert NativeExecutor(model).run(k.seed(program, initial, memory)) == actual


def test_cli_rejects_split_with_omitted_bus_gates(monkeypatch, tmp_path):
    from qwengameboy.__main__ import main

    output = tmp_path / "unused.safetensors"
    monkeypatch.setattr(
        "sys.argv",
        [
            "qwengameboy",
            "compile",
            "--split-bus",
            "--legacy-bus",
            "--output",
            str(output),
        ],
    )
    with pytest.raises(SystemExit) as raised:
        main()
    assert raised.value.code == 2 and not output.exists()


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_actual_split_bus_full_frames_and_disk_replay(sources, tmp_path, bus_start):  # noqa: F811
    actual_two_frames(sources, tmp_path, bus_start, "dmg", split_bus=True)


@pytest.mark.parametrize(
    "scx,objects", [(0, False), (1, False), (3, False), (7, False), (0, True), (2, True), (7, True)]
)
def test_split_gate_scrolling_and_object_stalls(sources, scx, objects):  # noqa: F811
    p, checker = powered(sources)
    p.split_bus = True
    write = checker._probe.lib.qgb_sameboy_ppu_write
    try:
        values = [(0xFF40, 0x11), (0xFF43, scx)]
        values += list(enumerate(bytes([0xAA, 0] * 8 + [0, 255] * 8), 0x8000))
        values += list(enumerate(bytes([36, 48, 1, 128]) + bytes(156), 0xFE00))
        for address, value in values:
            p.write(address, value)
            assert write(checker._probe.context, address, value) == 0
        p.tick(75000)
        checker._advance(p.cycle)
        p.write(0xFF40, 0x93 if objects else 0x91)
        assert write(checker._probe.context, 0xFF40, 0x93 if objects else 0x91) == 0
        enable = p.cycle
        for low, high in ((0, 950), (9100, 9550), (70210, 71170), (79330, 79780)):
            for elapsed in range(low, high):
                p.tick(enable + elapsed - p.cycle)
                checker._advance(p.cycle)
                observed = checker.signals()
                flags = p.bus_flags()
                actual = [bool(flags & mask) for mask in (4, 16, 2, 8)]
                assert actual == [
                    bool(observed[name])
                    for name in (
                        "oam_read_blocked",
                        "oam_write_blocked",
                        "vram_read_blocked",
                        "vram_write_blocked",
                    )
                ], (elapsed, actual, observed)
    finally:
        checker.close()

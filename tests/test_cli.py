import json
import subprocess
import sys

import pytest

from qwengameboy import checkpoint


@pytest.mark.parametrize("bus_start", [False, True], ids=("end-of-M", "start-of-M"))
def test_cli_timed_checkpoint_and_actual_full_memory_run(tmp_path, bus_start):
    target = tmp_path / "cpu.safetensors"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "qwengameboy",
            "compile",
            "--rom-size",
            "0x8000",
            "--mapper",
            "none",
            "--bus-start" if bus_start else "--timed-writes",
            "--dmg-io",
            "--output",
            str(target),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    )
    assert json.loads(result.stdout)["checkpoint_bytes"] == target.stat().st_size
    tables = checkpoint.descriptor(checkpoint.load(target)).tables
    assert tables["bus_control"] and tables["timed_reads"] and tables["timed_fetches"]
    assert tables["timed_writes"]
    assert tables["dmg_io"]
    assert tables["bus_start"] is bus_start
    rom = tmp_path / "original.gb"
    rom.write_bytes(bytes([0x21, 0, 0xC0, 0x36, 42, 0x7E, 0x10, 0]).ljust(0x8000, b"\0"))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "qwengameboy",
            "run",
            "--checkpoint",
            str(target),
            "--rom",
            str(rom),
            "--instructions",
            "10",
            "--timing",
            "reads",
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    )
    report = json.loads(result.stdout)
    assert report["stopped"] and report["instructions"] == 4
    assert report["generated_tokens"] == 147 and report["generated_bus_phase_tokens"] == 31
    assert report["cpu_record_tokens"] == 116
    assert report["t_cycles"] == 36

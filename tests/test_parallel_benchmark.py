import pytest
from test_parallel_link import circuit  # noqa: F401

from qwengameboy.current_sample_weights import compact
from qwengameboy.parallel_benchmark import one, run


@pytest.mark.parametrize("phase_parallel", [False, True])
def test_asymmetric_original_programs_match_all_states_with_post_execution_check(
    circuit,  # noqa: F811
    phase_parallel,
):
    weights = compact(circuit)
    programs = [b"\x00\x18\xfd", b"\x04\x18\xfd"]
    serial, original, _ = one(weights, programs, parallel=False, records=32)
    parallel, changed, _ = one(
        weights, programs, parallel=True, records=32, phase_parallel=phase_parallel
    )
    assert original == changed
    for key in (
        "checked_records",
        "physical_forwards",
        "t_cycles",
        "cpu_trace_sha256",
        "phase_trace_sha256",
        "numeric_state_sha256",
    ):
        assert serial[key] == parallel[key]
    assert sum(serial["checked_records"]) == 32
    assert serial["parallel_commit_batches"] == 0
    assert parallel["parallel_phase_batches" if phase_parallel else "parallel_commit_batches"] > 0
    assert all(r["independent_check"]["wall_seconds"] > 0 for r in (serial, parallel))


@pytest.mark.parametrize(
    "options", [{}, {"records": True}, {"frames": 0}, {"records": 1, "frames": 1}]
)
def test_target_admission_precedes_any_model_access(options):
    with pytest.raises(ValueError, match="positive"):
        one(None, [b"", b""], parallel=False, **options)


def test_run_admission_precedes_any_file_access():
    with pytest.raises(ValueError, match="repeat"):
        run(None, 1, "declared")
    with pytest.raises(ValueError, match="contention"):
        run(None, 2, " ")

"""CPU replay enters the combined model and never advances the language bank."""

import copy

import pytest
import torch
from test_merged import assert_numeric_equal, combined  # noqa: F401

from qwengameboy import checkpoint, core
from qwengameboy.feedback import FeedbackMachine, NativeFeedbackExecutor
from qwengameboy.merged import MergedQwenSM83
from qwengameboy.merged_feedback_tape import MergedFeedbackTape


def equal_cache(before, after):
    for a, b in zip(before.layers, after.layers, strict=True):
        if hasattr(a, "keys"):
            assert torch.equal(a.keys, b.keys) and torch.equal(a.values, b.values)
        else:
            for old, new in ((a.conv_states, b.conv_states), (a.recurrent_states, b.recurrent_states)):
                assert old.keys() == new.keys()
                assert all(torch.equal(value, new[key]) for key, value in old.items())


def test_owned_port_replay_preserves_calls_language_and_fresh_disk_continuation(combined, tmp_path):  # noqa: F811
    path, _ = combined
    slow, fast = [MergedQwenSM83.load(str(path)) for _ in range(2)]
    if not fast.cpu_feedback:
        pytest.skip("vector replay deliberately rejects the token model")
    for model in (slow, fast):
        model.attach(b"\0\x18\xfd")
    assert torch.equal(slow([7, 13]), fast([7, 13]))
    tape = MergedFeedbackTape(fast)
    calls = []

    def routed(_model, args, kwargs):
        if kwargs.get("stream") == "cpu":
            calls.append(args[0])

    hook = fast.register_forward_pre_hook(routed, with_kwargs=True)
    start_position = fast.executor.position
    for i in range(24):
        if i in (8, 16):
            before = fast.executor.snapshot()
            assert torch.equal(slow([37 + i]), fast([37 + i]))
            assert_numeric_equal(before, fast.executor.snapshot())
        language = copy.deepcopy(fast.language_cache)
        assert slow.machine.instruction() == fast.machine.instruction()
        equal_cache(language, fast.language_cache)
        assert_numeric_equal(slow.executor.snapshot(), fast.executor.snapshot())
        assert slow.machine.snapshot()["host"] == fast.machine.snapshot()["host"]
        assert slow.machine.commits == fast.machine.commits
        assert slow.machine.phase_tokens == fast.machine.phase_tokens
        assert slow.machine.input_trace == fast.machine.input_trace
    assert tape.closed_periods > 0 and tape.reused_forwards > 0 and tape.atomic_records == 0
    assert len(calls) == fast.executor.position - start_position
    assert all(fast.cpu_offset <= token < fast.cpu_offset + fast.cpu_vocab for token in calls)
    hook.remove()
    snapshot = tmp_path / "merged-vector-tape.safetensors"
    checkpoint.save_snapshot(fast.snapshot(), snapshot)
    saved = checkpoint.load_snapshot(snapshot)
    wanted_logits = fast([71])
    fast.machine.instruction()
    wanted = fast.machine.snapshot()
    for model in (fast, MergedQwenSM83.load(str(path))):
        if model.machine is None:
            model.attach(b"\0\x18\xfd")
            fresh_tape = MergedFeedbackTape(model)
        else:
            fresh_tape = tape
        model.restore(saved)
        assert torch.equal(model([71]).view(torch.uint8), wanted_logits.view(torch.uint8))
        model.machine.instruction()
        assert_numeric_equal(wanted["cpu"], model.executor.snapshot())
        assert model.machine.snapshot()["host"] == wanted["host"]
        assert model.machine.commits == wanted["commits"]
        assert model.machine.phase_tokens == wanted["phase_tokens"]
        assert model.machine.input_trace == wanted["inputs"]
        fresh_tape.detach()
        assert model.executor.forward.__func__ is NativeFeedbackExecutor.forward
        assert model.machine.instruction.__func__ is FeedbackMachine.instruction


def test_merged_replay_rejects_wrong_owner_atomic_or_existing_wrapper(combined):  # noqa: F811
    path, _ = combined
    model = MergedQwenSM83.load(str(path))
    with pytest.raises(ValueError, match="attach"):
        MergedFeedbackTape(model)
    model.attach(b"\0\x18\xfd")
    if not model.cpu_feedback:
        with pytest.raises(ValueError, match="attach"):
            MergedFeedbackTape(model)
        return
    with pytest.raises(ValueError, match="merged-bank HALT IO"):
        model.machine.enable_halt_io()
    with pytest.raises(ValueError, match="every logical CPU forward"):
        MergedFeedbackTape(model, atomic=True)
    tape = MergedFeedbackTape(model)
    with pytest.raises(ValueError, match="instruction wrapper"):
        MergedFeedbackTape(model)
    foreign = MergedQwenSM83.load(str(path))
    object.__setattr__(model.machine.backend, "owner", foreign)
    with pytest.raises(ValueError, match="declared owner"):
        model.machine.instruction()
    object.__setattr__(model.machine.backend, "owner", model)
    with pytest.raises(ValueError, match="single-machine"):
        model.machine.instruction(False)
    tape.detach()


@pytest.mark.parametrize("image", [b"\0\x18\xfd", b"\x76"], ids=["branch", "zero-elapsed-halt"])
def test_pending_vector_resume_declines_cycle_capture_until_complete(combined, image):  # noqa: F811
    path, _ = combined
    model = MergedQwenSM83.load(str(path))
    if not model.cpu_feedback:
        pytest.skip("pending vectors require vector protocol")
    machine = model.attach(image)
    tape = MergedFeedbackTape(model)
    for _ in range(12):
        machine.instruction()
    assert tape.reused_forwards > 0
    machine.prepare_reads()
    assert machine.backend.forward(core.STEP) == core.FEEDBACK
    saved = model.snapshot()
    before = len(machine.commits)
    model([11, 17])
    machine.instruction()
    wanted = machine.snapshot()
    model.restore(saved)
    machine.instruction()
    assert len(machine.commits) == before + 1
    assert_numeric_equal(wanted["cpu"], model.executor.snapshot())
    assert machine.commits == wanted["commits"]
    tape.detach()

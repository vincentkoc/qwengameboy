import numpy as np

from qwengameboy.circuit import STEP, compile_spike, seed_tokens
from qwengameboy.native_backend import NativeExecutor
from qwengameboy.numpy_backend import Executor
from qwengameboy.sparse_weights import emit
from qwengameboy.validate import HOME_BREW


def test_native_actual_tensors_match_numpy_tokens_and_cache():
    weights = emit(compile_spike())
    numpy = Executor(weights)
    native = NativeExecutor(weights)
    native.profile_start()
    prompt = seed_tokens(HOME_BREW) + [STEP]
    for i in range(len(prompt) + 251):
        token = prompt[i] if i < len(prompt) else numpy.next_token
        assert native.forward(token) == numpy.forward(token)
    profile = native.profile_stop()
    assert profile["forward_calls"] == len(prompt) + 251
    assert profile["norm_reductions"] > 0 and profile["norm_cache_hits"] > 0
    assert 0 < profile["convolution_seconds"] < profile["forward_seconds"]
    assert sum(m["calls"] for m in profile["matrices"]) > 0
    assert 0 < profile["convolution_cache_hits"] < profile["convolution_windows"]
    for a, b in zip(numpy.state, native.state):
        assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
        for head in a["recurrent"]:
            assert np.array_equal(
                a["recurrent"][head].view(np.uint32), b["recurrent"][head].view(np.uint32)
            )
    snapshot = native.snapshot()
    wanted = [native.forward(native.next_token) for _ in range(31)]
    native.restore(snapshot)
    assert [native.forward(native.next_token) for _ in range(31)] == wanted


def test_pruned_convolution_restores_unprojected_history_including_signed_zero():
    weights = emit(compile_spike())
    numpy, native = Executor(weights), NativeExecutor(weights)
    for executor in (numpy, native):
        for layer, state in zip(executor.layers, executor.state):
            absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
            row = int(absent[0])
            state["history"][row] = [1, -0.0, -2, 3]
            state["history"][int(absent[1])] = -0.0
            layer["conv"][row] = [0.5, -0.25, 0.75, 1]
    native.restore(native.snapshot())  # Rebuild support from restored history.
    for token in seed_tokens(HOME_BREW)[:8]:
        assert native.forward(token) == numpy.forward(token)
        for a, b in zip(numpy.state, native.state):
            assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))


def test_mlp_cache_matches_forced_recomputation_across_tokens_and_numeric_rewind():
    weights = emit(compile_spike())
    reused, recomputed = NativeExecutor(weights), NativeExecutor(weights)
    prompt = seed_tokens(HOME_BREW) + [STEP]
    unchanged_sources = 0

    def advance(token):
        nonlocal unchanged_sources
        # Invalidating only the downstream projection forces the original
        # pointwise product and ordered COO sum, independent of reuse guards.
        for layer in recomputed.c_layers:
            layer.maps[7].valid = 0
        assert reused.forward(token) == recomputed.forward(token)
        assert np.array_equal(
            reused.capture_numeric_state()["numeric_bits"],
            recomputed.capture_numeric_state()["numeric_bits"],
        )
        for a, b in zip(reused.c_layers, recomputed.c_layers, strict=True):
            unchanged_sources += not a.maps[5].changed_rows and not a.maps[6].changed_rows
            for i in (5, 6, 7):
                left, right = a.maps[i], b.maps[i]
                assert np.array_equal(
                    np.ctypeslib.as_array(left.cached, shape=(left.height,)).view(np.uint32),
                    np.ctypeslib.as_array(right.cached, shape=(right.height,)).view(np.uint32),
                )
        assert reused.position == recomputed.position

    for i in range(len(prompt) + 64):
        advance(prompt[i] if i < len(prompt) else reused.next_token)
        if i == len(prompt) + 8:
            saved = reused.snapshot()
    assert unchanged_sources > 0
    # Later derived values must never survive a numeric rewind, even when the
    # restored forward's source projections themselves have no changed rows.
    for executor in (reused, recomputed):
        executor.restore(saved)
        executor.numeric_state_changed()
    for _ in range(32):
        advance(reused.next_token)


def test_gdn_output_reuse_matches_forced_update_after_rewind_and_external_mutation():
    weights = emit(compile_spike())
    reused, forced = NativeExecutor(weights), NativeExecutor(weights)
    fixed = 0

    def advance(token):
        nonlocal fixed
        # Remove only the downstream proof. The other executor must execute
        # the full recurrent update and output projection on every token.
        for layer in forced.c_layers:
            layer.maps[4].valid = 0
        assert reused.forward(token) == forced.forward(token)
        assert np.array_equal(
            reused.capture_numeric_state()["numeric_bits"],
            forced.capture_numeric_state()["numeric_bits"],
        )
        assert reused.position == forced.position
        fixed += sum(layer.maps[4].valid == 2 for layer in reused.c_layers)
        for left, right in zip(reused.c_layers, forced.c_layers, strict=True):
            a, b = left.maps[4], right.maps[4]
            assert np.array_equal(
                np.ctypeslib.as_array(a.cached, shape=(a.height,)).view(np.uint32),
                np.ctypeslib.as_array(b.cached, shape=(b.height,)).view(np.uint32),
            )

    for token in seed_tokens(HOME_BREW) + [STEP]:
        advance(token)
    saved = reused.snapshot()
    for _ in range(64):
        advance(reused.next_token)
    for executor in (reused, forced):
        executor.restore(saved)
    for _ in range(16):
        advance(reused.next_token)
    for executor in (reused, forced):
        # An out-of-band numeric mutation invalidates all derived proofs. It
        # must not be concealed by an unchanged downstream source projection.
        head = next(iter(executor.state[0]["recurrent"]))
        executor.state[0]["recurrent"][head][0, 0] = np.float32(0.25)
        executor.numeric_state_changed()
    for _ in range(16):
        advance(reused.next_token)
    assert fixed > 0


def test_in_place_numeric_replay_invalidates_derived_caches_without_losing_profile():
    weights = emit(compile_spike())
    replay, rebuilt = NativeExecutor(weights), NativeExecutor(weights)
    replay.profile_start()
    prompt = seed_tokens(HOME_BREW) + [STEP]
    for token in prompt:
        replay.forward(token)
    saved = replay.snapshot()
    for _ in range(31):
        replay.forward(replay.next_token)
    # Rewind numeric arrays in place, leaving cached projections/convolutions
    # from the later state deliberately stale. Include previously absent rows.
    for layer, state in zip(replay.layers, saved["state"], strict=True):
        absent = np.setdiff1d(np.arange(len(layer["conv"])), layer["maps"]["in_proj_qkv"].rows)
        state["history"][absent[0]] = [1, -0.0, -2, 3]
        state["history"][absent[1]] = -0.0
    rebuilt.restore(saved)
    for target, source in zip(replay.state, saved["state"], strict=True):
        np.copyto(target["history"], source["history"])
        for h in target["recurrent"]:
            np.copyto(target["recurrent"][h], source["recurrent"][h])
    replay.position, replay.next_token = saved["position"], saved["next_token"]
    replay.numeric_state_changed()
    assert replay.state_dirty
    for _ in range(8):
        token = replay.next_token
        assert replay.forward(token) == rebuilt.forward(token)
        assert not replay.state_dirty
        for a, b in zip(replay.state, rebuilt.state, strict=True):
            assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
            for h in a["recurrent"]:
                assert np.array_equal(
                    a["recurrent"][h].view(np.uint32), b["recurrent"][h].view(np.uint32)
                )
    # Profiling is process-global; both physical executors contributed eight
    # calls, and invalidation must retain the earlier physical-call counters.
    profile = replay.profile_stop()
    assert profile["forward_calls"] == len(prompt) + 31 + 16
    assert next(m for m in profile["matrices"] if m["name"] == "head")["calls"] == len(prompt) + 39


def test_residual_norm_reuse_matches_numpy_with_unrounded_embeddings():
    weights = emit(compile_spike())
    numpy, native = Executor(weights), NativeExecutor(weights)
    for executor in (numpy, native):
        # First residual rounding can change input bits even with zero delta.
        # Signed zero also participates in exact input-change detection.
        embedding = executor.embedding
        used = embedding != 0
        embedding[used] = np.nextafter(embedding[used], np.float32(np.inf))
        embedding[:, -1] = -0.0
    for token in seed_tokens(HOME_BREW)[:8]:
        assert native.forward(token) == numpy.forward(token)
        for a, b in zip(numpy.state, native.state, strict=True):
            assert np.array_equal(a["history"].view(np.uint32), b["history"].view(np.uint32))
            for head in a["recurrent"]:
                assert np.array_equal(
                    a["recurrent"][head].view(np.uint32),
                    b["recurrent"][head].view(np.uint32),
                )


def test_compact_numeric_capture_covers_all_bits_without_aliasing():
    import copy

    import pytest

    weights = emit(compile_spike())
    native = NativeExecutor(weights)
    before = native.snapshot()
    captured = native.capture_numeric_state()
    expected = b"".join(
        state["history"].tobytes()
        + b"".join(state["recurrent"][head].tobytes() for head in layer["active"])
        for layer, state in zip(native.layers, native.state, strict=True)
    )
    assert captured["numeric_bits"].tobytes() == expected
    assert native.matches_numeric_state(captured)
    # The comparator covers every history and active recurrent matrix, even
    # entries whose current projection is zero. Signed zeros and NaN payloads
    # compare as bits, never approximately or with NaN equality exceptions.
    for state in native.state:
        for array in (state["history"], *state["recurrent"].values()):
            flat = array.view(np.uint32).reshape(-1)
            for index in (0, len(flat) - 1):
                old = flat[index].copy()
                for bits in (0x80000000, 0x7FC01234, 0x7FC05678):
                    flat[index] = bits
                    assert not native.matches_numeric_state(captured)
                flat[index] = old
                assert native.matches_numeric_state(captured)
    assert captured["numeric_bits"].tobytes() == expected
    native.next_token = 1
    assert not native.matches_numeric_state(captured)
    native.next_token = before["next_token"]
    native.position += 1  # Position is logical bookkeeping, not recurrence.
    assert native.matches_numeric_state(captured)
    broken = copy.copy(captured)
    broken["numeric_bits"] = captured["numeric_bits"][:-1]
    with pytest.raises(ValueError, match="shape mismatch"):
        native.matches_numeric_state(broken)
    assert native.matches_numeric_state(captured)
    # Durable restoration keeps its independent arrays and unchanged schema.
    native.restore(before)
    assert native.matches_numeric_state(captured)
    native.state[0]["history"].view(np.uint32).reshape(-1)[0] = 0x80000000
    assert not native.matches_numeric_state(captured)
    assert before["state"][0]["history"].view(np.uint32).reshape(-1)[0] == 0


def test_numeric_rewind_removes_unprojected_key_history():
    weights = emit(compile_spike())
    prefix = "model.layers.0.linear_attn."
    projection = weights.weights[prefix + "in_proj_qkv.weight"]
    nk = weights.config["linear_num_key_heads"]
    # A generic weight fixture has no projected queries or keys. Its temporary
    # key comes only from restored convolution history, then disappears.
    projection.data = {k: v for k, v in projection.data.items() if k[0] >= 2 * nk * 128}
    replay, rebuilt = NativeExecutor(weights), NativeExecutor(weights)
    head = replay.layers[0]["active"][0]
    row = nk * 128 + head // (replay.nv // replay.nk) * 128
    for executor in (replay, rebuilt):
        executor.layers[0]["conv"][row] = [1, 0, 0, 0]
    replay.state[0]["history"][row] = [0, 1, 0, 0]
    replay.bind()
    token = seed_tokens(HOME_BREW)[0]
    replay.forward(token)
    saved = replay.snapshot()
    saved["state"][0]["history"].fill(0)
    # A zero key must leave signed-zero recurrent bits untouched. A stale
    # nonzero support would execute an unnecessary rank-one update.
    saved["state"][0]["recurrent"][head].fill(-0.0)
    rebuilt.restore(saved)
    for target, source in zip(replay.state, saved["state"], strict=True):
        np.copyto(target["history"], source["history"])
        for h in target["recurrent"]:
            np.copyto(target["recurrent"][h], source["recurrent"][h])
    replay.numeric_state_changed()
    for _ in range(4):
        assert replay.forward(token) == rebuilt.forward(token)
        assert np.array_equal(
            replay.capture_numeric_state()["numeric_bits"],
            rebuilt.capture_numeric_state()["numeric_bits"],
        )

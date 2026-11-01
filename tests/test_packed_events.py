import copy
import struct
import zlib

import numpy as np
import pytest

from qwengameboy import checkpoint
from qwengameboy.history import copy_history
from qwengameboy.packed_events import MAX_TOKENS, ROWS, PackedEvents
from qwengameboy.peripherals import Event


def rows(count, paired=True):
    for i in range(count):
        event = Event(i * 4, 0xFF04 + i % 4, i % 256, ("timer", "ppu", "serial")[i % 3])
        if not paired:
            yield event
        else:
            tokens = (i, -i) if i % 2 else [i, -i]
            yield (event, tokens) if i % 4 < 2 else [event, tokens]


@pytest.mark.parametrize("paired", [False, True])
@pytest.mark.parametrize("length", [0, 1, ROWS - 1, ROWS, ROWS + 1, 2 * ROWS + 7])
def test_exact_rows_containers_slices_and_independent_copies(tmp_path, length, paired):
    original = list(rows(length, paired))
    history = PackedEvents(original, paired=paired)
    assert len(history) == length and history == original and list(history) == original
    assert history.token_count == length * (2 if paired else 0)
    for interval in (slice(None), slice(3, -1), slice(-9, None), slice(None, None, -3)):
        assert history[interval] == original[interval]
    for index in (length, -length - 1):
        with pytest.raises(IndexError):
            _ = history[index]
    if length:
        for index in (0, -1, length // 2):
            assert history[index] == original[index]
            if paired:
                assert type(history[index]) is type(original[index])
                assert type(history[index][1]) is type(original[index][1])
    for clone in (
        history.copy(),
        copy.deepcopy(history),
        copy_history(history),
        PackedEvents.from_encoded(*history.encoded()),
    ):
        assert clone == history
        clone.append(next(rows(1, paired)))
        assert clone[:-1] == original and history == original
    path = tmp_path / "events.safetensors"
    checkpoint.save_snapshot(history, path)
    restored = checkpoint.load_snapshot(path)
    assert type(restored) is PackedEvents and restored.paired is paired and restored == history
    assert restored.token_count == history.token_count
    assert len(history._tail) < ROWS and len(history._chunks) == length // ROWS


@pytest.mark.parametrize("paired", [False, True])
def test_suffix_rollback_across_chunk_boundaries_and_self_extend(paired):
    original = list(rows(ROWS * 2 + 5, paired))
    history = PackedEvents(original, paired=paired)
    for count in (len(original), len(original) - 1, ROWS * 2, ROWS + 3, ROWS, 1, 0):
        clone = history.copy()
        del clone[count:]
        assert clone == original[:count]
        assert clone.token_count == count * (2 if paired else 0)
        clone.extend(original[count:])
        assert clone == history
    clone = PackedEvents(original[:3], paired=paired)
    clone.extend(clone)
    assert clone == original[:3] * 2
    del clone[-2:]
    assert clone == (original[:3] * 2)[:-2]
    for bad in (slice(1, 2), slice(None, None, -1), 0):
        with pytest.raises(TypeError):
            del clone[bad]
    for count in (True, -1, len(clone) + 1):
        with pytest.raises(ValueError):
            clone.truncate(count)


def test_mutable_input_and_read_values_never_change_stored_or_cached_rows():
    original = list(rows(ROWS + 3))
    history = PackedEvents(original)
    expected = copy.deepcopy(original)
    original[0][1].append(123)
    original[2].clear()
    assert history == expected
    for index in (0, 2, ROWS, ROWS + 2):
        value = history[index]
        if type(value[1]) is list:
            value[1].clear()
        if type(value) is list:
            value.clear()
        assert history[index] == expected[index]
    encoded = history.encoded()
    encoded[1].clear()
    encoded[2].clear()
    encoded[3].clear()
    assert history == expected


def test_strict_inputs_and_declared_tail_sources():
    event = Event(-(1 << 63), (1 << 63) - 1, 0, "edge")
    history = PackedEvents([(event, (-(1 << 63), (1 << 63) - 1))])
    for value in (
        (event,),
        (event, [True]),
        (event, [1.0]),
        (event, [1 << 63]),
        (Event(True, 0, 0, "bad"), ()),
        (Event(0, 0, 0, 1), ()),
        (object(), ()),
    ):
        with pytest.raises(ValueError):
            history.append(value)
        assert len(history) == 1
    with pytest.raises(ValueError):
        PackedEvents(paired=1)
    with pytest.raises(ValueError, match="source"):
        PackedEvents.from_encoded(True, [], [], [(event, ())])
    with pytest.raises(ValueError):
        PackedEvents.from_encoded(True, ["edge", "edge"], [], [])
    with pytest.raises(ValueError):
        PackedEvents.from_encoded(True, [], (), [])
    with pytest.raises(ValueError):
        PackedEvents.from_encoded(True, ["edge"], [], [(event, ())] * ROWS)


@pytest.mark.parametrize("paired", [False, True])
def test_damaged_compression_counts_sources_and_flags_reject(paired):
    history = PackedEvents(rows(ROWS, paired), paired=paired)
    mode, sources, chunks, tail = history.encoded()
    payload = chunks[0]
    raw = zlib.decompress(payload[8:])
    malformed = [
        b"bad",
        payload[:-1],
        payload + b"trailing",
        payload + payload,
        payload[:8] + zlib.compress(raw[:-8]),
        payload[:8] + zlib.compress(raw + bytes(8)),
        struct.pack("<Q", MAX_TOKENS + 1) + payload[8:],
        bytearray(payload),
    ]
    for column, number in (
        (3, -1),
        (3, len(sources)),
        *([(4, -1), (4, 0), (4, 1 << 62), (5, 4)] if paired else []),
    ):
        words = np.frombuffer(raw, dtype="<i8").copy()
        words[column] = number
        malformed.append(payload[:8] + zlib.compress(words.tobytes()))
    for damaged in malformed:
        with pytest.raises(ValueError, match="event history"):
            PackedEvents.from_encoded(mode, sources, [damaged], tail)


def test_old_snapshot_versions_keep_their_admitted_storage(tmp_path):
    from safetensors.torch import load_file, save_file

    from qwengameboy.packed_history import PackedHistory

    path = tmp_path / "history.safetensors"
    history = PackedHistory(2, [(i, -i) for i in range(ROWS + 1)])
    checkpoint.save_snapshot(history, path)
    tensors = load_file(path)
    save_file(
        tensors,
        path,
        metadata={
            "format": checkpoint.CHUNKED_INTEGER_SNAPSHOT_FORMAT,
            "tree_encoding": "zlib-json.v1",
        },
    )
    restored = checkpoint.load_snapshot(path)
    assert type(restored) is PackedHistory and restored == history
    history = PackedEvents(rows(ROWS + 1))
    checkpoint.save_snapshot(history, path)
    tensors = load_file(path)
    for old in (
        checkpoint.CHUNKED_INTEGER_SNAPSHOT_FORMAT,
        checkpoint.COMPRESSED_INTEGER_SNAPSHOT_FORMAT,
    ):
        save_file(tensors, path, metadata={"format": old, "tree_encoding": "zlib-json.v1"})
        with pytest.raises(ValueError, match="event history format"):
            checkpoint.load_snapshot(path)


def test_speculative_peripheral_tick_rolls_back_exactly_across_a_chunk():
    from qwengameboy.peripherals import Peripherals

    plain = Peripherals()
    plain.events = list(rows(ROWS - 2, paired=False))
    packed = Peripherals()
    packed.restore(plain.snapshot())
    packed.events = PackedEvents(packed.events, paired=False)
    before = packed.snapshot()
    saved = packed.speculative_snapshot()
    assert packed.tick(20000) == plain.tick(20000)
    assert len(packed.events) > ROWS and packed.snapshot() == plain.snapshot()
    packed.rewind_speculation(saved)
    assert packed.snapshot() == before
    assert packed.events.token_count == 0
    plain.restore(before)
    assert packed.tick(20000) == plain.tick(20000)
    assert packed.snapshot() == plain.snapshot()


def test_admission_validates_chunks_without_constructing_discarded_event_rows(monkeypatch):
    original = PackedEvents(rows(ROWS * 2))
    encoded = original.encoded()
    with monkeypatch.context() as guard:
        guard.setattr(
            PackedEvents,
            "_decode",
            lambda *args: pytest.fail("admission must not decode Event objects"),
        )
        restored = PackedEvents.from_encoded(*encoded)
        assert restored.encoded() == encoded
        assert restored.token_count == original.token_count
    assert restored == list(original)

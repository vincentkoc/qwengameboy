"""Copy append-only histories while reusing only structurally immutable rows."""

import copy

from .packed_events import PackedEvents
from .packed_history import PackedHistory
from .peripherals import Event

_ATOMS = frozenset((int, str, bytes, float, bool, type(None)))


def immutable(value):
    kind = type(value)
    if kind in _ATOMS:
        return True
    if kind is Event:
        return all(
            type(v) in _ATOMS for v in (value.cycle, value.address, value.value, value.source)
        )
    return kind is tuple and all(immutable(v) for v in value)


def copy_history(value):
    if type(value) in (PackedHistory, PackedEvents):
        return value.copy()
    if type(value) is not list:
        return copy.deepcopy(value)
    result = []
    memo = {id(value): result}
    for entry in value:
        result.append(entry if immutable(entry) else copy.deepcopy(entry, memo))
    return result


def event_token_count(value):
    return value.token_count if type(value) is PackedEvents else sum(len(t) for _, t in value)

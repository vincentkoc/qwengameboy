"""Isolated checked-document copies with explicit replacement CPU snapshots."""

import copy

from .history import immutable
from .packed_events import PackedEvents
from .packed_history import PackedHistory


def replace_cpu(document, replacements):
    """Copy a checked document, retaining only immutable history rows by identity.

    Replacements map original CPU-object identities to newly owned snapshots.
    Pre-register all history containers so mutable cross-history aliases/cycles
    remain coherent under the same deepcopy memo. No original mutable CPU array
    is retained and no CPU/reference executes here.
    """
    memo = dict(replacements)
    machines = [document["machine"]] if "machine" in document else document["linked"]["machines"]
    histories = []
    for machine in machines:
        values = [machine[key] for key in ("commits", "inputs", "phase_tokens")]
        values.append(machine["host"]["state"]["events"])
        for value in values:
            if id(value) in memo:
                continue
            if type(value) in (PackedHistory, PackedEvents):
                memo[id(value)] = value.copy()
            elif type(value) is list:
                memo[id(value)] = []
                histories.append(value)
    for value in histories:
        result = memo[id(value)]
        result.extend(row if immutable(row) else copy.deepcopy(row, memo) for row in value)
    return copy.deepcopy(document, memo)

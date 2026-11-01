"""Explicit quiescent token-to-packet projection of canonical one-tap CPUs.

Only recurrent matrices are copied. No CPU instruction, reference result or
host RAM image constructs the destination state. Machine/controller admission
and historical trace attribution remain separate caller responsibilities.
"""

import hashlib
import json

import numpy as np
import torch

from . import core
from .current_sample_weights import compact
from .feedback import NativeFeedbackExecutor
from .native_backend import NativeExecutor
from .sparse_weights import Coordinates, TensorCircuit, emit
from .vendor.q35.ir import Head

FLAGS = (
    "bus_control",
    "timed_reads",
    "timed_fetches",
    "timed_writes",
    "dmg_io",
    "bus_start",
    "split_bus",
)


def check_artifact(weights, canonical):
    """Check metadata/config and every stored coefficient, including unused keys."""

    # Early banks omit optional false bus flags. Normalize only those defaults;
    # every numeric coefficient must still match the fresh emission below.
    def metadata(value):
        return json.dumps(dict(value, **{k: value.get(k, False) for k in FLAGS}), sort_keys=True)

    if metadata(canonical.machine) != metadata(weights.machine):
        raise ValueError("packet projection machine metadata differs from canonical emission")
    if (
        json.dumps(weights.config, sort_keys=True) != json.dumps(canonical.config, sort_keys=True)
        or type(weights.chip_layers) is not int
        or weights.chip_layers != canonical.chip_layers
        or weights.weights.keys() != canonical.weights.keys()
    ):
        raise ValueError("packet projection configuration differs from canonical emission")
    for name, expected in canonical.weights.items():
        actual = weights.weights[name]
        if isinstance(expected, Coordinates):
            equal = (
                isinstance(actual, Coordinates)
                and actual.shape == expected.shape
                and actual.data == expected.data
            )
        else:
            equal = (
                isinstance(actual, torch.Tensor)
                and actual.dtype == expected.dtype
                and actual.shape == expected.shape
                and torch.equal(actual, expected)
            )
        if not equal:
            raise ValueError(
                f"packet projection coefficients differ from canonical emission: {name}"
            )


def heads(compiled):
    """Compiler-assigned coordinates and storage-channel signatures by name."""
    ratio = compiled.graph.target.value_heads // compiled.graph.target.key_heads
    ram = {node: (base, kind) for node, base, kind in compiled.tables.get("ram_heads", ())}
    at, result = {}, {}
    for number, node in enumerate(compiled.graph.nodes):
        if not isinstance(node, Head):
            continue
        layer = (node.level - 1) // 2
        index = at.get(layer, 0)
        at[layer] = index + 1
        # ERAM banks intentionally share a CPU-visible address and old graph
        # labels. The compiler's bank kind distinguishes their recurrent slots.
        name = node.name
        if number in ram:
            base, kind = ram[number]
            name += f"|{base:04x}:{kind}"
        if name in result:
            raise ValueError("packet projection requires unique recurrent head names")
        signature = (
            tuple(sorted(node.q)),
            tuple(sorted(node.k)),
            tuple(
                (tuple(sorted(v.v)), tuple(sorted(v.z)), tuple(c for c, _, _ in v.out))
                for v in node.vheads()
            ),
            ratio,
        )
        result[name] = (layer, index * ratio, signature)
    return result


def recurrent_hash(executor, locations):
    digest = hashlib.sha256()
    for name, (layer, first, signature) in sorted(locations.items()):
        digest.update(name.encode() + b"\0")
        recurrent = executor.state[layer]["recurrent"]
        for channel in range(signature[-1]):
            head = first + channel
            if head in recurrent:
                digest.update(bytes([channel]))
                digest.update(recurrent[head].tobytes())
    return digest.hexdigest()


def checked_snapshot(source, saved):
    if (
        not isinstance(saved, dict)
        or set(saved) != {"version", "model_hash", "position", "next_token", "state"}
        or type(saved.get("version")) is not int
        or saved["version"] != 1
        or saved.get("model_hash") != source.model_hash
        or type(saved.get("position")) is not int
        or saved["position"] < 0
        or type(saved.get("next_token")) is not int
        or saved["next_token"] not in (core.STEP, core.HALT)
        or not isinstance(saved.get("state"), list)
        or len(saved["state"]) != len(source.state)
    ):
        raise ValueError("packet projection requires an exact quiescent token CPU snapshot")
    for actual, template in zip(saved["state"], source.state, strict=True):
        if (
            not isinstance(actual, dict)
            or set(actual) != {"history", "recurrent"}
            or not isinstance(actual.get("recurrent"), dict)
            or actual["recurrent"].keys() != template["recurrent"].keys()
        ):
            raise ValueError("packet projection recurrent structure differs")
        pairs = [(actual["history"], template["history"])] + [
            (actual["recurrent"][h], template["recurrent"][h]) for h in template["recurrent"]
        ]
        for value, expected in pairs:
            if (
                not isinstance(value, np.ndarray)
                or value.dtype != np.float32
                or value.shape != expected.shape
                or not value.flags.c_contiguous
                or not np.isfinite(value).all()
            ):
                raise ValueError("packet projection requires finite exact-shape fp32 state")
    source.restore(saved)


def project(weights, saved, *, compact_address_gates=True):
    """Return derived packet coefficients, a copied executor and explicit receipt.

    The supplied bank must exactly equal a fresh canonical emission for its
    declared machine parameters. Both convolution filters contain only the
    current sample. Their old histories are unobservable on the next forward;
    destination history starts at zero and this reset is disclosed.
    """
    if (
        not isinstance(weights, TensorCircuit)
        or weights.config.get("linear_conv_kernel_dim") != 1
        or weights.machine.get("feedback_command") is not None
        or type(compact_address_gates) is not bool
        or any(type(weights.machine.get(k, False)) is not bool for k in FLAGS)
        or not all(weights.machine.get(k) for k in FLAGS[:4])
    ):
        raise ValueError("packet projection requires a one-tap phased token CPU")
    tables = weights.machine
    options = {
        "pages": tuple(map(tuple, tables["pages"])),
        "rom_size": tables["rom_size"],
        "mapper": tables["mapper"],
        "compact_address_gates": compact_address_gates,
        **{k: tables.get(k, False) for k in FLAGS},
    }
    source_compiled = core.compile_core(**options)
    canonical = compact(emit(source_compiled))

    check_artifact(weights, canonical)
    source, expected = NativeExecutor(weights), NativeExecutor(canonical)
    if source.model_hash != expected.model_hash:
        raise ValueError("packet projection coefficients differ from canonical emission")
    del expected, canonical
    checked_snapshot(source, saved)
    target_compiled = core.compile_core(**options, feedback=True, phase_feedback=True)
    target_weights = compact(emit(target_compiled))
    target = NativeFeedbackExecutor(target_weights)
    old, new = heads(source_compiled), heads(target_compiled)
    if old.keys() != new.keys() or any(old[n][2] != new[n][2] for n in old):
        raise ValueError("packet projection recurrent storage signatures differ")
    covered = [set() for _ in source.state]
    destination = [set() for _ in target.state]
    copied = 0
    for name in old:
        a, b = old[name], new[name]
        for channel in range(a[2][-1]):
            i, j = a[1] + channel, b[1] + channel
            left, right = source.state[a[0]]["recurrent"], target.state[b[0]]["recurrent"]
            if (i in left) != (j in right):
                raise ValueError("packet projection recurrent activity differs")
            if i in left:
                if left[i].shape != right[j].shape:
                    raise ValueError("packet projection recurrent matrix shape differs")
                right[j][...] = left[i]
                covered[a[0]].add(i)
                destination[b[0]].add(j)
                copied += 1
    if any(
        set(s["recurrent"]) != seen
        for states, covered_heads in ((source.state, covered), (target.state, destination))
        for s, seen in zip(states, covered_heads, strict=True)
    ):
        raise ValueError("packet projection leaves unaccounted recurrent state")
    target.position, target.next_token = source.position, source.next_token
    # Direct copies changed recurrence outside a forward; discard derived caches.
    target.invalidate_state_caches()
    before, after = recurrent_hash(source, old), recurrent_hash(target, new)
    if before != after:
        raise AssertionError("packet projection changed recurrent bits")
    receipt = {
        "format": "qwengameboy.packet-state-projection.v1",
        "source_model_hash": source.model_hash,
        "target_model_hash": target.model_hash,
        "source_protocol": "field-tokens",
        "target_protocol": "emitted-register-and-timing-ack-packets",
        "source_kernel": 1,
        "target_kernel": 1,
        "position": source.position,
        "next_token": source.next_token,
        "copied_recurrent_heads": copied,
        "shared_recurrent_sha256": before,
        "canonical_source_coefficients_verified": True,
        "target_coefficients_derived": True,
        "all_recurrent_bits_retained": True,
        "history_reset": "one-tap input histories overwritten before their next use",
        "generated_buffers": "none at source quiescent boundary; destination starts empty",
        "cpu_execution": False,
        "host_or_controller_migration": False,
        "historical_trace_attribution_changed": False,
        "proof_status": "CPU state projection only; machine boundary/lineage and future execution require qualification",
    }
    return target_weights, target, receipt

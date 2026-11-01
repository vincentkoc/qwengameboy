"""Explicit finite compiled-state projection; ordinary cross-model restore rejects.

This returns a new executor and lineage receipt. It does not migrate machines,
controllers, reference state, language caches or historical trace attribution.
"""

import hashlib

import numpy as np

from .current_sample_weights import compact
from .feedback import NativeFeedbackExecutor
from .native_backend import NativeExecutor


def numeric_hash(executor, *, newest=False):
    digest = hashlib.sha256()
    for state in executor.state:
        history = state["history"][:, -1:] if newest else state["history"]
        digest.update(history.tobytes())
        for head in sorted(state["recurrent"]):
            digest.update(state["recurrent"][head].tobytes())
    for name in ("feedback_pending", "feedback_trace"):
        value = getattr(executor, name, None)
        if value is not None:
            digest.update(value.tobytes())
    return digest.hexdigest()


def project(weights, saved):
    """Keep every recurrent/buffer bit and the newest finite history sample.

    Target coefficients are derived here, never supplied or admitted by a hash
    substitution. Caller-owned weights and snapshot arrays are not mutated.
    No inference or reference-CPU result is used in the projection.
    """
    reduced = compact(weights)
    backend = (
        NativeFeedbackExecutor if weights.machine.get("feedback_command") is not None else NativeExecutor
    )
    source = backend(weights)
    if (
        not isinstance(saved, dict)
        or saved.get("version") != 1
        or saved.get("model_hash") != source.model_hash
        or "next_token" not in saved
        or type(saved.get("position")) is not int
        or saved["position"] < 0
        or (saved.get("next_token") is not None and (
            type(saved["next_token"]) is not int
            or not 0 <= saved["next_token"] < weights.config["vocab_size"]
        ))
        or not isinstance(saved.get("state"), list)
        or len(saved["state"]) != len(source.state)
    ):
        raise ValueError("state projection requires an exact source executor snapshot")
    for actual, expected in zip(saved["state"], source.state, strict=True):
        if (
            not isinstance(actual, dict)
            or set(actual) != set(expected)
            or not isinstance(actual.get("recurrent"), dict)
            or actual["recurrent"].keys() != expected["recurrent"].keys()
        ):
            raise ValueError("state projection recurrent structure differs from source")
        pairs = [(actual["history"], expected["history"])] + [
            (actual["recurrent"][head], expected["recurrent"][head])
            for head in expected["recurrent"]
        ]
        for value, template in pairs:
            if (
                not isinstance(value, np.ndarray)
                or value.dtype != np.float32
                or value.shape != template.shape
                or not value.flags.c_contiguous
                or not np.isfinite(value).all()
            ):
                raise ValueError("state projection requires finite exact-shape contiguous fp32 arrays")
    # The backend independently validates generated-vector presence/shape and
    # identity before rebuilding derived support. No numeric forward runs.
    source.restore(saved)
    converted = source.snapshot()
    for state in converted["state"]:
        state["history"] = state["history"][:, -1:].copy()
    target = backend(reduced)
    converted["model_hash"] = target.model_hash
    target.restore(converted)
    common = numeric_hash(source, newest=True)
    if numeric_hash(target, newest=True) != common:
        raise AssertionError("projected recurrent/history/buffer bits differ")
    return target, {
        "format": "qwengameboy.current-sample-state-projection.v1",
        "source_model_hash": source.model_hash,
        "target_model_hash": target.model_hash,
        "source_numeric_sha256": numeric_hash(source),
        "target_numeric_sha256": numeric_hash(target),
        "shared_projected_numeric_sha256": common,
        "position": source.position,
        "next_token": source.next_token,
        "source_kernel": 4,
        "target_kernel": 1,
        "all_other_coefficients_retained": True,
        "all_recurrent_and_generated_buffer_bits_retained": True,
        "discarded": "finite older history samples behind proven zero taps",
        "execution_during_projection": False,
        "historical_trace_attribution_changed": False,
        "controller_migration": False,
    }

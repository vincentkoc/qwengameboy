"""Graph-free stock-HF materialization of emitted sparse coefficients.

Auxiliary feedback buffers use explicit custom registration. This is not an
AutoModel loader, pretrained integration, or a dense full-memory performance path.
"""

import math

import torch

from . import checkpoint
from .sparse_weights import Coordinates
from .vendor.q35.emit import check_bf16

DEFAULT_LIMIT = 8 << 30


def from_circuit(circuit, *, max_dense_bytes=DEFAULT_LIMIT):
    """Materialize only numeric weights/config; no graph or CPU rules are needed."""
    from transformers import Qwen3_5ForCausalLM, Qwen3_5TextConfig
    from transformers.models.qwen3_5.modeling_qwen3_5 import Qwen3_5TextRotaryEmbedding

    if type(max_dense_bytes) is not int or max_dense_bytes <= 0:
        raise ValueError("dense byte limit must be a positive integer")
    config, weights = circuit.config, circuit.weights
    if config["layer_types"] != ["linear_attention"] * circuit.chip_layers + ["full_attention"]:
        raise ValueError("stock circuit loader requires the declared inert final attention layer")
    for name, weight in weights.items():
        if name.startswith(f"model.layers.{circuit.chip_layers}."):
            nonzero = (
                bool(weight.data)
                if isinstance(weight, Coordinates)
                else bool(torch.count_nonzero(weight))
            )
            if nonzero:
                raise ValueError(
                    "declared inert final attention must contain only zero coefficients"
                )
    command = circuit.machine.get("feedback_command")
    auxiliary = {"feedback_input", "feedback_trace"}
    if command is None:
        if auxiliary & weights.keys():
            raise ValueError("feedback projections require a declared command")
    elif (
        type(command) is not int
        or not 0 <= command < config["vocab_size"]
        or not auxiliary <= weights.keys()
        or weights["feedback_input"].shape != (config["hidden_size"], config["hidden_size"])
        or len(weights["feedback_trace"].shape) != 2
        or weights["feedback_trace"].shape[0] <= 0
        or weights["feedback_trace"].shape[1] != config["hidden_size"]
    ):
        raise ValueError("invalid emitted feedback declaration")
    with torch.device("meta"):
        model = Qwen3_5ForCausalLM(Qwen3_5TextConfig(**config))
        if command is not None:
            model.config.qgb_feedback_command = command
            for name in auxiliary:
                model.register_buffer(name, torch.empty(weights[name].shape))
    targets = model.state_dict()
    required_bytes = sum(math.prod(value.shape) * 2 for value in targets.values())
    if required_bytes > max_dense_bytes:
        raise ValueError(
            f"dense circuit requires {required_bytes} bytes, limit is {max_dense_bytes}"
        )
    if weights.keys() - targets.keys():
        raise ValueError("unexpected emitted coefficient names")
    loaded = {}
    for name, target in targets.items():
        if name not in weights:
            if not name.startswith(f"model.layers.{circuit.chip_layers}."):
                raise ValueError("missing emitted coefficient")
            loaded[name] = torch.zeros(target.shape, dtype=torch.bfloat16)
            continue
        weight = weights[name]
        if weight.shape != tuple(target.shape):
            raise ValueError("emitted coefficient shape differs from stock model")
        if isinstance(weight, Coordinates):
            rows, cols, values = weight.arrays()
            coefficients = torch.from_numpy(values)
            check_bf16(name, coefficients)
            dense = torch.zeros(weight.shape, dtype=torch.bfloat16)
            dense[torch.from_numpy(rows).long(), torch.from_numpy(cols).long()] = coefficients.to(
                torch.bfloat16
            )
        else:
            check_bf16(name, weight)
            dense = weight.to(torch.bfloat16)
        loaded[name] = dense
    model.load_state_dict(loaded, assign=True)
    model.model.rotary_emb = Qwen3_5TextRotaryEmbedding(model.config)
    return model.requires_grad_(False).eval()


def load(path, *, max_dense_bytes=DEFAULT_LIMIT):
    """Load safe numeric sparse storage, then construct actual HF layers."""
    return from_circuit(checkpoint.load(path), max_dense_bytes=max_dense_bytes)

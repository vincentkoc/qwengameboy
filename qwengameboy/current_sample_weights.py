"""Opt-in one-tap form of exact current-sample CPU convolution coefficients.

This transforms emitted numeric weights only. It does not convert runtime
snapshots, execute instructions, or address pretrained language layers.
"""

from dataclasses import replace

import torch

from .sparse_weights import TensorCircuit


def compact(weights):
    """Remove three proven zero taps; retain all other emitted coefficients."""
    if (
        not isinstance(weights, TensorCircuit)
        or weights.config.get("linear_conv_kernel_dim") != 4
        or type(weights.chip_layers) is not int
        or weights.chip_layers < 1
    ):
        raise ValueError("current-sample compaction requires a four-tap emitted circuit")
    names = [f"model.layers.{i}.linear_attn.conv1d.weight" for i in range(weights.chip_layers)]
    for name in names:
        value = weights.weights[name]
        if (
            not isinstance(value, torch.Tensor)
            or value.ndim != 3
            or tuple(value.shape[1:]) != (1, 4)
            or not torch.isfinite(value).all()
            or torch.count_nonzero(value[..., :3])
            or not ((value[..., -1] == 0) | (value[..., -1] == 1)).all()
        ):
            raise ValueError("CPU filters must have zero prefix and a zero/unit current tap")
    tensors = dict(weights.weights)
    for name in names:
        tensors[name] = tensors[name][..., -1:].clone().contiguous()
    return replace(
        weights,
        config=dict(weights.config, linear_conv_kernel_dim=1),
        weights=tensors,
        machine=dict(weights.machine),
    )


def main():
    import argparse
    import hashlib
    import json
    from pathlib import Path

    from . import checkpoint
    from .bootstate import private_path
    from .reference_play import write_private

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--private-report", type=Path, required=True)
    args = parser.parse_args()
    report_path = private_path(args.private_report)
    if report_path.resolve() in (args.source.resolve(), args.output.resolve()):
        parser.error("report and coefficient checkpoints must use distinct paths")
    if args.output.exists() or args.source.resolve() == args.output.resolve():
        parser.error("choose a fresh output checkpoint; source weights are retained")

    def digest(path):
        with path.open("rb") as source:
            return hashlib.file_digest(source, "sha256").hexdigest()

    before = digest(args.source)
    original = checkpoint.load(args.source)
    result = compact(original)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    checkpoint.save(result, args.output)
    if digest(args.source) != before:
        raise ValueError("source checkpoint changed during compaction")
    report = {
        "format": "qwengameboy.current-sample-weights.v1",
        "source_sha256": before,
        "output_sha256": digest(args.output),
        "source_bytes": args.source.stat().st_size,
        "output_bytes": args.output.stat().st_size,
        "cpu_layers": original.chip_layers,
        "source_kernel": 4,
        "output_kernel": 1,
        "all_other_coefficients_retained": True,
        "source_unchanged": True,
        "proof_status": "weight transformation only; execution qualification is separate",
        "snapshot_conversion": False,
    }
    write_private(report_path, (json.dumps(report, indent=2) + "\n").encode())
    print(json.dumps(report))


if __name__ == "__main__":
    main()

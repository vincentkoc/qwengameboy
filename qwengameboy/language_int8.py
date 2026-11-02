"""Optional W8A8 learned projections, never applied to emitted CPU blocks.

Symmetric per-channel weights and per-token activations retain int8 operands
and int32 products. This is lossy language inference. An optional CPU path
evaluates the same bounded integer dots through exact FP32 GEMM.
Embeddings, the tied head, norms, attention and recurrent state keep their dtype.
"""

import platform
import sys

import torch
from torch import nn


def bounded_int8_product(left, right):
    """Exact integer dots using IEEE FP32 chunks, then int32 accumulation."""
    if (
        left.dtype != torch.int8
        or right.dtype != torch.int8
        or left.device.type != "cpu"
        or right.device.type != "cpu"
        or left.ndim != 2
        or right.ndim != 2
        or left.shape[1] != right.shape[0]
        or not 0 < left.shape[1] <= 131071
        or torch.get_float32_matmul_precision() != "highest"
    ):
        raise ValueError(
            "bounded products require compatible CPU int8 matrices within int32 range "
            "and highest FP32 precision"
        )
    result = None
    with torch.autocast("cpu", enabled=False):
        for start in range(0, left.shape[1], 1024):
            # 1024 * 128**2 == 2**24: every integer product and partial
            # sum is exactly representable in FP32, in any addition order.
            partial = torch.mm(
                left[:, start : start + 1024].float(),
                right[start : start + 1024].float(),
            ).to(torch.int32)
            if result is None:
                result = partial
            else:
                result.add_(partial)
    return result


class Int8Linear(nn.Module):
    # Qualified on macOS arm64; other platforms retain their integer kernel.
    use_bounded_fp32 = sys.platform == "darwin" and platform.machine() == "arm64"

    def __init__(self, in_features, out_features, bias=False, *, device=None, dtype=torch.bfloat16):
        super().__init__()
        self.in_features, self.out_features = in_features, out_features
        if not 0 < in_features <= 131071:
            raise ValueError("int8 projection could overflow int32 accumulation")
        self.register_buffer(
            "qweight", torch.empty(in_features, out_features, dtype=torch.int8, device=device)
        )
        self.register_buffer(
            "scales", torch.empty(out_features, dtype=torch.float32, device=device)
        )
        self.register_buffer(
            "bias", torch.empty(out_features, dtype=dtype, device=device) if bias else None
        )

    @classmethod
    def from_linear(cls, linear):
        if linear.weight.device.type != "cpu":
            raise ValueError("the qualified int8 language adapter requires CPU learned weights")
        module = cls(
            linear.in_features,
            linear.out_features,
            linear.bias is not None,
            dtype=linear.weight.dtype,
        )
        weight = linear.weight.detach().float()
        scales = weight.abs().amax(dim=1) / 127
        scales = torch.where(scales == 0, torch.ones_like(scales), scales)
        module.qweight.copy_(
            (weight / scales[:, None]).round().clamp(-127, 127).to(torch.int8).T.contiguous()
        )
        module.scales.copy_(scales)
        if linear.bias is not None:
            module.bias.copy_(linear.bias.detach())
        return module

    def forward(self, x):
        shape, dtype = x.shape, x.dtype
        flat = x.reshape(-1, self.in_features).float()
        scales = flat.abs().amax(dim=1, keepdim=True) / 127
        scales = torch.where(scales == 0, torch.ones_like(scales), scales)
        quantized = (flat / scales).round().clamp(-127, 127).to(torch.int8).contiguous()
        if (
            self.use_bounded_fp32
            and x.device.type == "cpu"
            and min(self.in_features, self.out_features) >= 512
            and torch.get_float32_matmul_precision() == "highest"
        ):
            product = bounded_int8_product(quantized, self.qweight)
        else:
            product = torch._int_mm(quantized, self.qweight)
        output = product.float() * scales * self.scales
        if self.bias is not None:
            output = output + self.bias.float()
        return output.to(dtype).reshape(*shape[:-1], self.out_features)


def quantize(language, *, scope="all"):
    """Replace learned layer projections only; return the explicit module manifest."""
    if scope not in ("all", "mlp"):
        raise ValueError("int8 scope must be all or mlp")
    manifest = []
    for name, module in list(language.named_modules()):
        if (
            isinstance(module, nn.Linear)
            and name.startswith("model.layers.")
            and (scope == "all" or ".mlp." in name)
        ):
            parent, _, leaf = name.rpartition(".")
            language.get_submodule(parent).add_module(leaf, Int8Linear.from_linear(module))
            manifest.append(name)
    if not manifest:
        raise ValueError("no unquantized learned layer projections found")
    return manifest


def prepare_load(language, manifest):
    """Install declared projection shapes before safe numeric parameter loading."""
    if not isinstance(manifest, list) or len(manifest) != len(set(manifest)):
        raise ValueError("invalid int8 language module manifest")
    for name in manifest:
        if not isinstance(name, str) or not name.startswith("model.layers."):
            raise ValueError("int8 manifest cannot address CPU blocks or output embeddings")
        module = language.get_submodule(name)
        if not isinstance(module, nn.Linear):
            raise TypeError("int8 manifest target is not a learned projection")
        parent, _, leaf = name.rpartition(".")
        language.get_submodule(parent).add_module(
            leaf,
            Int8Linear(
                module.in_features,
                module.out_features,
                module.bias is not None,
                device="meta",
                dtype=module.weight.dtype,
            ),
        )

import platform
import sys

import pytest
import torch

from qwengameboy.language_int8 import Int8Linear, bounded_int8_product, quantize


@pytest.mark.parametrize("bias", [False, True])
@pytest.mark.parametrize("output_size", [1, 16, 128])
def test_int8_projection_uses_exact_integer_products_and_declared_scales(bias, output_size):
    torch.manual_seed(193)
    linear = torch.nn.Linear(128, output_size, bias=bias).to(torch.bfloat16)
    quantized = Int8Linear.from_linear(linear)
    x = torch.randn(2, 3, 128).to(torch.bfloat16)
    x[0, 0] = 0
    flat = x.reshape(-1, 128).float()
    scales = flat.abs().amax(dim=1, keepdim=True) / 127
    scales[scales == 0] = 1
    integers = (flat / scales).round().clamp(-127, 127).to(torch.int64)
    products = integers @ quantized.qweight.to(torch.int64)
    expected = products.float() * scales * quantized.scales
    if bias:
        expected += linear.bias.float()
    actual = quantized(x)
    assert torch.equal(actual, expected.to(x.dtype).reshape(2, 3, output_size))
    assert (actual - linear(x)).float().abs().max() < 0.04
    assert quantized.qweight.dtype == torch.int8


@pytest.mark.parametrize("scope", ["attention", "", None, False])
def test_unknown_scope_rejects_before_conversion(scope):
    layer = torch.nn.Linear(128, 1)
    with pytest.raises(ValueError, match="scope"):
        quantize(layer, scope=scope)
    assert isinstance(layer, torch.nn.Linear)


@pytest.mark.parametrize("features", [1, 1023, 1024, 1025, 3584, 131071])
def test_bounded_products_match_int64_at_chunk_and_overflow_boundaries(features):
    torch.set_num_threads(1)
    alternating = torch.arange(features) % 2 * 255 - 128
    left = torch.stack(
        [torch.full((features,), -128), torch.full((features,), 127), alternating]
    ).to(torch.int8)
    right = torch.stack(
        [torch.full((features,), -128), torch.full((features,), 127), alternating, -alternating],
        dim=1,
    ).to(torch.int8)
    expected = left.to(torch.int64) @ right.to(torch.int64)
    assert expected.abs().max() <= torch.iinfo(torch.int32).max
    actual = bounded_int8_product(left, right)
    assert actual.dtype == torch.int32 and torch.equal(actual.to(torch.int64), expected)


def test_bounded_products_keep_noncontiguous_integer_inputs_unchanged():
    torch.manual_seed(193)
    left = torch.randint(-128, 128, (7, 2050), dtype=torch.int8)[:, ::2]
    right = torch.randint(-128, 128, (2050, 17), dtype=torch.int8)[::2]
    original = left.clone(), right.clone()
    assert not left.is_contiguous() and not right.is_contiguous()
    assert torch.equal(
        bounded_int8_product(left, right).to(torch.int64),
        left.to(torch.int64) @ right.to(torch.int64),
    )
    assert torch.equal(left, original[0]) and torch.equal(right, original[1])


def test_bounded_products_keep_ieee_precision_under_cpu_autocast():
    torch.manual_seed(193)
    left = torch.randint(-128, 128, (3, 1025), dtype=torch.int8)
    right = torch.randint(-128, 128, (1025, 17), dtype=torch.int8)
    expected = left.to(torch.int64) @ right.to(torch.int64)
    with torch.autocast("cpu", dtype=torch.bfloat16):
        actual = bounded_int8_product(left, right)
        assert torch.is_autocast_enabled("cpu")
    assert torch.equal(actual.to(torch.int64), expected)


@pytest.mark.parametrize(
    "features,outputs,rows", [(512, 512, 1), (1024, 513, 8), (1025, 512, 3), (3584, 1024, 2)]
)
@pytest.mark.parametrize("bias", [False, True])
@pytest.mark.parametrize("dtype", [torch.bfloat16, torch.float32])
@pytest.mark.parametrize("autocast", [False, True])
def test_opt_in_bounded_language_projection_is_bit_exact(
    features, outputs, rows, bias, dtype, autocast, monkeypatch
):
    torch.manual_seed(193)
    module = Int8Linear.from_linear(torch.nn.Linear(features, outputs, bias=bias).to(dtype))
    x = torch.randn(2, rows, features).to(dtype)
    x[0, 0] = 0
    before = {name: value.clone() for name, value in module.state_dict().items()}
    module.use_bounded_fp32 = False
    expected = module(x)
    module.use_bounded_fp32 = True

    def unexpected_integer_kernel(*args):
        raise AssertionError("bounded projection unexpectedly used the original kernel")

    monkeypatch.setattr(torch, "_int_mm", unexpected_integer_kernel)
    with torch.autocast("cpu", dtype=torch.bfloat16, enabled=autocast):
        actual = module(x)
    assert torch.equal(actual.view(torch.uint8), expected.view(torch.uint8))
    assert module.state_dict().keys() == before.keys()
    assert all(torch.equal(value, before[name]) for name, value in module.state_dict().items())


def test_reduced_matmul_precision_rejects_direct_helper_and_keeps_integer_dispatch(monkeypatch):
    from qwengameboy import language_int8

    module = Int8Linear.from_linear(torch.nn.Linear(512, 512).to(torch.bfloat16))
    x = torch.randn(1, 512).to(torch.bfloat16)
    module.use_bounded_fp32 = False
    expected = module(x)
    module.use_bounded_fp32 = True
    monkeypatch.setattr(torch, "get_float32_matmul_precision", lambda: "high")
    with pytest.raises(ValueError, match="compatible CPU int8"):
        bounded_int8_product(torch.ones((1, 512), dtype=torch.int8), module.qweight)

    def unexpected_float_kernel(*args):
        raise AssertionError("reduced-precision mode must retain integer dispatch")

    monkeypatch.setattr(language_int8, "bounded_int8_product", unexpected_float_kernel)
    assert torch.equal(module(x).view(torch.uint8), expected.view(torch.uint8))


@pytest.mark.parametrize("features,outputs", [(512, 512), (511, 512), (512, 511)])
@pytest.mark.parametrize("opt_out", [False, True])
def test_platform_default_dispatch_preserves_small_projections_and_opt_out(
    features, outputs, opt_out, monkeypatch
):
    from qwengameboy import language_int8

    qualified_platform = sys.platform == "darwin" and platform.machine() == "arm64"
    assert Int8Linear.use_bounded_fp32 == qualified_platform
    module = Int8Linear.from_linear(torch.nn.Linear(features, outputs).to(torch.bfloat16))
    if opt_out:
        module.use_bounded_fp32 = False
    calls = []
    bounded, integer = language_int8.bounded_int8_product, torch._int_mm

    def observed_bounded(*args):
        calls.append("bounded")
        return bounded(*args)

    def observed_integer(*args):
        calls.append("integer")
        return integer(*args)

    monkeypatch.setattr(language_int8, "bounded_int8_product", observed_bounded)
    monkeypatch.setattr(torch, "_int_mm", observed_integer)
    module(torch.zeros(1, features, dtype=torch.bfloat16))
    selected = qualified_platform and not opt_out and min(features, outputs) >= 512
    assert calls == ["bounded" if selected else "integer"]


@pytest.mark.parametrize("kind", ["dtype", "rank", "shape", "zero", "overflow"])
def test_bounded_product_rejects_unqualified_inputs(kind):
    left, right = torch.ones((1, 8), dtype=torch.int8), torch.ones((8, 2), dtype=torch.int8)
    if kind == "dtype":
        left = left.float()
    elif kind == "rank":
        left = left[0]
    elif kind == "shape":
        right = right[:7]
    elif kind == "zero":
        left, right = left[:, :0], right[:0]
    else:
        left = torch.ones((1, 131072), dtype=torch.int8)
        right = torch.ones((131072, 1), dtype=torch.int8)
    with pytest.raises(ValueError, match="compatible CPU int8"):
        bounded_int8_product(left, right)

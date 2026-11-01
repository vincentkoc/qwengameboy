import pytest
import torch

from qwengameboy.language_int8 import Int8Linear, quantize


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

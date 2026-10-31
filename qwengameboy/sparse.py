"""Optional sparse matrix backend for the *emitted* stock model's linear maps.

Only exact-zero coefficients are removed. Architecture, DeltaNet state, nonlinearities
and greedy decoding stay in Hugging Face. There is no opcode dispatch or guest logic.
"""

import torch


class SparseLinear(torch.nn.Module):
    def __init__(self, layer):
        super().__init__()
        if layer.bias is not None:
            raise ValueError("only bias-free emitted maps supported")
        self.in_features, self.out_features = layer.in_features, layer.out_features
        self.register_buffer("matrix", layer.weight.detach().float().to_sparse_csr())

    def forward(self, x):
        shape, dtype = x.shape, x.dtype
        flat = x.reshape(-1, self.in_features).float()
        out = torch.sparse.mm(self.matrix, flat.T).T
        return out.to(dtype).reshape(*shape[:-1], self.out_features)


def compact(model):
    """Mutates this model instance; save the stock checkpoint before compacting."""
    count, nonzero = 0, 0
    for parent in list(model.modules()):
        for name, child in list(parent.named_children()):
            if isinstance(child, torch.nn.Linear):
                count += child.weight.numel()
                replacement = SparseLinear(child)
                nonzero += replacement.matrix.values().numel()
                setattr(parent, name, replacement)
    return {"linear_parameters": count, "nonzero_linear_parameters": nonzero}

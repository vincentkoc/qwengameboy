"""Actual emitted parameter tensors and stock Hugging Face inference. No SM83 decoder."""

import torch

from . import feedback_weights
from .vendor.q35.emit import allocate, check_bf16, embedding_rows, emit_layers
from .vendor.q35.tiny import BASE, pick_layout


def emit(compiled):
    from transformers import Qwen3_5ForCausalLM, Qwen3_5TextConfig

    g = compiled.graph
    vocab = compiled.vocab_size

    def decode_code(t):
        return [(t // 256 >> i) & 1 for i in range(compiled.family_bits)] + [
            (t >> i) & 1 for i in range(8)
        ]

    keep = feedback_weights.keep(compiled)
    alloc = allocate(g, None, keep, g.target.intermediate)
    lay = pick_layout(alloc.n_slots + 1)
    lay.slots = alloc.slots
    n = g.n_layers()
    config = dict(
        BASE,
        hidden_size=lay.hidden,
        vocab_size=vocab,
        num_hidden_layers=n + 1,
        intermediate_size=g.target.intermediate,
        linear_num_key_heads=g.target.key_heads,
        linear_num_value_heads=g.target.value_heads,
        layer_types=["linear_attention"] * n + ["full_attention"],
        tie_word_embeddings=False,
    )
    sd = emit_layers(g, lay, config, 0, "model.", alloc)
    sd.update(feedback_weights.emit(compiled, lay, torch.zeros))
    sd["model.embed_tokens.weight"] = embedding_rows(g, lay, list(range(vocab)), lay.hidden)
    norm = torch.full((lay.hidden,), -1.0)
    head = torch.zeros(vocab, lay.hidden)
    for i, e in enumerate(compiled.code):
        d = next(iter(e.terms))
        norm[lay.dim(d)] = 1 / lay.scale
        head[:, lay.dim(d)] = torch.tensor([2 * decode_code(t)[i] - 1 for t in range(vocab)])
    sd["model.norm.weight"], sd["lm_head.weight"] = norm, head
    for name, t in sd.items():
        check_bf16(name, t)
    with torch.device("meta"):
        model = Qwen3_5ForCausalLM(Qwen3_5TextConfig(**config))
    if compiled.feedback:
        model.config.qgb_feedback_command = compiled.feedback["command"]
        for name in ("feedback_input", "feedback_trace"):
            model.register_buffer(name, torch.empty(sd[name].shape, device="meta"))
    # Materialize the inert full-attention layer as zeros without random initialization.
    for name, t in model.state_dict().items():
        if name not in sd:
            assert name.startswith(f"model.layers.{n}."), name
            sd[name] = torch.zeros(t.shape)
    model.load_state_dict({k: v.to(torch.bfloat16) for k, v in sd.items()}, assign=True)
    from transformers.models.qwen3_5.modeling_qwen3_5 import Qwen3_5TextRotaryEmbedding

    model.model.rotary_emb = Qwen3_5TextRotaryEmbedding(model.config)
    model.eval()
    return model, lay


@torch.inference_mode()
def free_run(model, prompt, limit=1024, stop=(1, 2)):
    """Only forward passes and exact greedy selection. Prompt seeds memory once."""
    cache, result = None, []
    current = torch.tensor([prompt], dtype=torch.long)
    for _ in range(limit):
        out = model(current, past_key_values=cache, use_cache=True)
        cache = out.past_key_values
        scores = out.logits[0, -1].float()
        top = torch.topk(scores, 2)
        if not torch.isfinite(top.values).all() or top.values[0] <= top.values[1]:
            raise ArithmeticError("emitted model has no unique finite greedy token")
        nxt = int(top.indices[0])
        result.append(nxt)
        if nxt in stop:
            return result, cache
        current = torch.tensor([[nxt]])
    raise RuntimeError(f"token budget exhausted ({limit})")

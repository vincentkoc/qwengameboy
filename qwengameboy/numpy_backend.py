"""Generic sparse executor of emitted tensors (not IR and not an opcode interpreter).

Supports the standalone circuit's linear-attention stack and inert final attention
layer. All architectural meaning is opaque to this module. Weight products sum
in float64, then round to fp32/bf16 at stock activation boundaries. Fidelity must
be checked against stock HF for each compiler revision and workload.
"""

import copy
import hashlib

import numpy as np


def bf16(x):
    x = np.asarray(x, dtype=np.float32)
    bits = x.view(np.uint32)
    return ((bits + np.uint32(0x7FFF) + ((bits >> 16) & 1)) & np.uint32(0xFFFF0000)).view(
        np.float32
    )


def silu(x):
    with np.errstate(over="ignore", under="ignore"):
        return np.asarray(x / (1 + np.exp(-x)), dtype=np.float32)


def sigmoid(x):
    with np.errstate(over="ignore", under="ignore"):
        return np.asarray(1 / (1 + np.exp(-x)), dtype=np.float32)


class Matrix:
    def __init__(self, weight):
        if hasattr(weight, "arrays"):
            self.rows, self.cols, values = weight.arrays()
            self.values = values.astype(np.float64)
            self.shape = weight.shape
        else:
            a = weight.detach().float().numpy()
            self.rows, self.cols = np.nonzero(a)
            self.values = a[self.rows, self.cols].astype(np.float64)
            self.shape = a.shape

    def __call__(self, x):
        values = self.values * x[self.cols]
        return bf16(
            np.bincount(self.rows, weights=values, minlength=self.shape[0]).astype(np.float32)
        )


class Executor:
    def __init__(self, model):
        if hasattr(model, "weights"):
            self.from_tensor_circuit(model)
            self.finish_initialization()
            return
        cfg = model.config
        self.feedback_command = getattr(cfg, "qgb_feedback_command", None)
        self.feedback_maps = (
            [Matrix(getattr(model, name)) for name in ("feedback_input", "feedback_trace")]
            if self.feedback_command is not None
            else []
        )
        self.embedding = model.model.embed_tokens.weight.detach().float().numpy().copy()
        self.norm = model.model.norm.weight.detach().float().numpy().copy()
        self.head = Matrix(model.lm_head.weight)
        self.eps = cfg.rms_norm_eps
        self.nk, self.nv = cfg.linear_num_key_heads, cfg.linear_num_value_heads
        self.layers = []
        for layer in model.model.layers:
            if not hasattr(layer, "linear_attn"):
                # Only the emitter's strictly zero inert attention layer may be elided.
                if any(np.any(p.detach().float().numpy()) for p in layer.parameters()):
                    raise ValueError("nonzero full attention is unsupported")
                continue
            la = layer.linear_attn
            maps = {
                n: Matrix(getattr(la, n).weight)
                for n in ("in_proj_qkv", "in_proj_z", "in_proj_a", "in_proj_b", "out_proj")
            }
            maps |= {
                n: Matrix(getattr(layer.mlp, n).weight)
                for n in ("gate_proj", "up_proj", "down_proj")
            }
            # Heads whose outputs have exactly zero coefficients cannot affect any residual.
            out = la.out_proj.weight.detach().float().numpy()
            active = [v for v in range(self.nv) if np.any(out[:, v * 128 : (v + 1) * 128])]
            self.layers.append(
                {
                    "maps": maps,
                    "active": active,
                    "conv": la.conv1d.weight.detach().float().numpy()[:, 0, :].copy(),
                    "a_log": la.A_log.detach().float().numpy().copy(),
                    "dt": la.dt_bias.detach().float().numpy().copy(),
                    "gated_norm": la.norm.weight.detach().float().numpy().copy(),
                    "norm1": layer.input_layernorm.weight.detach().float().numpy().copy(),
                    "norm2": layer.post_attention_layernorm.weight.detach().float().numpy().copy(),
                }
            )
        self.finish_initialization()

    def from_tensor_circuit(self, circuit):
        cfg, sd = circuit.config, circuit.weights
        self.feedback_command = circuit.machine.get("feedback_command")
        self.feedback_maps = (
            [Matrix(sd[name]) for name in ("feedback_input", "feedback_trace")]
            if self.feedback_command is not None
            else []
        )
        self.embedding = sd["model.embed_tokens.weight"].float().numpy().copy()
        self.norm = sd["model.norm.weight"].float().numpy().copy()
        self.head = Matrix(sd["lm_head.weight"])
        self.eps = cfg["rms_norm_eps"]
        self.nk, self.nv = cfg["linear_num_key_heads"], cfg["linear_num_value_heads"]
        self.layers = []
        for i in range(circuit.chip_layers):
            prefix = f"model.layers.{i}."
            la = prefix + "linear_attn."
            maps = {
                n: Matrix(sd[la + n + ".weight"])
                for n in ("in_proj_qkv", "in_proj_z", "in_proj_a", "in_proj_b", "out_proj")
            }
            maps |= {
                n: Matrix(sd[prefix + "mlp." + n + ".weight"])
                for n in ("gate_proj", "up_proj", "down_proj")
            }
            active = sorted(set((maps["out_proj"].cols // 128).tolist()))
            self.layers.append(
                {
                    "maps": maps,
                    "active": active,
                    "conv": sd[la + "conv1d.weight"].float().numpy()[:, 0, :].copy(),
                    "a_log": sd[la + "A_log"].float().numpy().copy(),
                    "dt": sd[la + "dt_bias"].float().numpy().copy(),
                    "gated_norm": sd[la + "norm.weight"].float().numpy().copy(),
                    "norm1": sd[prefix + "input_layernorm.weight"].float().numpy().copy(),
                    "norm2": sd[prefix + "post_attention_layernorm.weight"].float().numpy().copy(),
                }
            )

    def finish_initialization(self):
        digest = hashlib.sha256()
        digest.update(self.embedding.tobytes())
        digest.update(self.norm.tobytes())
        if self.feedback_command is not None:
            digest.update(f"vector-feedback.v1:{self.feedback_command}".encode())
        for matrix in (
            [self.head]
            + self.feedback_maps
            + [m for layer in self.layers for m in layer["maps"].values()]
        ):
            for array in (matrix.rows, matrix.cols, matrix.values):
                digest.update(array.tobytes())
        for layer in self.layers:
            for key in ("conv", "a_log", "dt", "gated_norm", "norm1", "norm2"):
                digest.update(layer[key].tobytes())
        self.model_hash = digest.hexdigest()
        self.reset()

    def reset(self):
        self.state = [
            {
                "history": np.zeros_like(l["conv"]),
                "recurrent": {v: np.zeros((128, 128), np.float32) for v in l["active"]},
            }
            for l in self.layers
        ]
        self.position = 0
        self.next_token = None
        self.feedback_pending = None
        self.feedback_trace = None

    def snapshot(self):
        """Full backend recurrence, convolution history and position, including trace phase."""
        result = {
            "version": 1,
            "model_hash": self.model_hash,
            "position": self.position,
            "next_token": self.next_token,
            "state": copy.deepcopy(self.state),
        }
        if self.feedback_command is not None:
            result["feedback_pending"] = copy.deepcopy(self.feedback_pending)
            result["feedback_trace"] = copy.deepcopy(self.feedback_trace)
        return result

    def restore(self, snapshot):
        if (
            snapshot["version"] != 1
            or snapshot["model_hash"] != self.model_hash
            or len(snapshot["state"]) != len(self.layers)
        ):
            raise ValueError("incompatible executor snapshot")
        if self.feedback_command is not None:
            pending = snapshot.get("feedback_pending")
            trace = snapshot.get("feedback_trace")
            if snapshot["next_token"] == self.feedback_command:
                if pending is None or trace is None:
                    raise ValueError("missing generated feedback state")
                for array, height in zip(
                    (pending, trace), (m.shape[0] for m in self.feedback_maps)
                ):
                    if (
                        not isinstance(array, np.ndarray)
                        or array.dtype != np.float32
                        or array.shape != (height,)
                        or not np.isfinite(array).all()
                    ):
                        raise ValueError("invalid generated feedback state")
            elif pending is not None or trace is not None:
                raise ValueError("unexpected generated feedback state")
        self.position = snapshot["position"]
        self.next_token = snapshot["next_token"]
        self.state = copy.deepcopy(snapshot["state"])
        if self.feedback_command is not None:
            self.feedback_pending = copy.deepcopy(snapshot["feedback_pending"])
            self.feedback_trace = copy.deepcopy(snapshot["feedback_trace"])

    def normalize(self, x, w):
        return bf16(
            x * np.float32(1 / np.sqrt(np.mean(x * x, dtype=np.float32) + self.eps)) * (1 + w)
        )

    def forward(self, token):
        if self.feedback_command is not None and token == self.feedback_command:
            if self.next_token != token or self.feedback_pending is None:
                raise ValueError("feedback command requires its generated pending embedding")
            x = self.feedback_pending.copy()
        else:
            if self.feedback_command is not None and self.next_token == self.feedback_command:
                raise ValueError("pending feedback must be consumed before another token")
            x = self.embedding[token].copy()
        for layer, state in zip(self.layers, self.state):
            maps = layer["maps"]
            y = self.normalize(x, layer["norm1"])
            qkv = maps["in_proj_qkv"](y)
            history = state["history"]
            history[:, :-1] = history[:, 1:]
            history[:, -1] = qkv
            qkv = bf16(silu(bf16(np.sum(history * layer["conv"], axis=1, dtype=np.float32))))
            q = qkv[: self.nk * 128].reshape(self.nk, 128)
            k = qkv[self.nk * 128 : 2 * self.nk * 128].reshape(self.nk, 128)
            values = qkv[2 * self.nk * 128 :].reshape(self.nv, 128)
            z = maps["in_proj_z"](y).reshape(self.nv, 128)
            a = maps["in_proj_a"](y)
            beta = bf16(sigmoid(maps["in_proj_b"](y)))
            output = np.zeros((self.nv, 128), np.float32)
            for v in layer["active"]:
                kh = v // (self.nv // self.nk)
                softplus = np.logaddexp(np.float32(0), a[v] + layer["dt"][v])
                decay = np.float32(np.exp(-np.exp(layer["a_log"][v]) * softplus))
                recurrent = state["recurrent"][v]
                if decay != 1:
                    recurrent *= decay
                keys = np.flatnonzero(k[kh])
                queries = np.flatnonzero(q[kh])
                if len(keys) and beta[v] != 0:
                    key = k[kh] / np.float32(
                        np.sqrt(np.sum(k[kh] * k[kh], dtype=np.float32) + 1e-6)
                    )
                    if len(keys) == 1 and key[keys[0]] == 1:
                        row = keys[0]
                        recurrent[row] += (values[v] - recurrent[row]) * beta[v]
                    else:
                        delta = (
                            values[v] - np.sum(recurrent * key[:, None], axis=0, dtype=np.float32)
                        ) * beta[v]
                        recurrent += key[:, None] * delta[None, :]
                if not len(queries):
                    continue
                query = q[kh] / np.float32(np.sqrt(np.sum(q[kh] * q[kh], dtype=np.float32) + 1e-6))
                query = query / np.float32(np.sqrt(128))
                out = bf16(
                    np.sum(recurrent[queries] * query[queries, None], axis=0, dtype=np.float32)
                )
                variance = np.mean(out * out, dtype=np.float32)
                out = bf16(out * np.float32(1 / np.sqrt(variance + self.eps)))
                out = bf16(out * layer["gated_norm"])
                output[v] = bf16(out * silu(z[v]))
            x = bf16(x + maps["out_proj"](output.reshape(-1)))
            y = self.normalize(x, layer["norm2"])
            hidden = bf16(bf16(silu(maps["gate_proj"](y))) * maps["up_proj"](y))
            x = bf16(x + maps["down_proj"](hidden))
        logits = self.head(self.normalize(x, self.norm))
        best = np.argpartition(logits, -2)[-2:]
        if not np.isfinite(logits[best]).all() or logits[best[0]] == logits[best[1]]:
            raise ArithmeticError("no unique finite greedy token")
        self.position += 1
        self.next_token = int(best[np.argmax(logits[best])])
        if self.feedback_command is not None:
            if self.next_token == self.feedback_command:
                self.feedback_pending, self.feedback_trace = [m(x) for m in self.feedback_maps]
            else:
                self.feedback_pending = self.feedback_trace = None
        return self.next_token

    def run(self, prompt, limit=1024, stop=(1, 2)):
        for token in prompt:
            nxt = self.forward(token)
        result = []
        for _ in range(limit):
            result.append(nxt)
            if nxt in stop:
                return result
            nxt = self.forward(nxt)
        raise RuntimeError("token budget exhausted")

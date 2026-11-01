"""A routed Qwen/SM83 model with one parameter bundle and isolated state banks.

This is a custom heterogeneous runtime, not a stock-HF widened checkpoint.
Language tokens enter frozen Qwen layers; reserved CPU tokens enter exact emitted
layers. Skipping the inactive bank is an explicit identity gate. The Game Boy
host ABI owns peripherals, never instruction semantics.
"""

import copy
import hashlib
import json
import time
from types import SimpleNamespace

import torch
import transformers
from safetensors import safe_open
from torch import nn
from transformers import AutoModelForImageTextToText, Qwen3_5ForCausalLM, Qwen3_5TextConfig
from transformers.cache_utils import DynamicCache

from . import checkpoint
from .machine import Machine
from .native_backend import NativeExecutor
from .player import Action, ActionRun, observe
from .safe_file import save_file
from .sparse_weights import Coordinates, TensorCircuit

FORMAT = "qwengameboy.merged-routed.v1"


class ExactBlocks(nn.Module):
    """Registered numeric circuit parameters, never executable IR or opcodes."""

    def __init__(self, circuit):
        super().__init__()
        self.spec = {
            "config": circuit.config,
            "machine": circuit.machine,
            "chip_layers": circuit.chip_layers,
            "weights": {},
        }
        for i, (name, weight) in enumerate(circuit.weights.items()):
            key = f"w{i}"
            if isinstance(weight, Coordinates):
                self.spec["weights"][name] = [key, list(weight.shape)]
                for suffix, array in zip(("rows", "cols", "values"), weight.arrays()):
                    self.register_buffer(key + "_" + suffix, torch.from_numpy(array))
            else:
                self.spec["weights"][name] = [key, None]
                self.register_buffer(key, weight.detach())

    def materialize(self):
        weights = {}
        for name, (key, shape) in self.spec["weights"].items():
            if shape is None:
                weights[name] = getattr(self, key)
            else:
                matrix = Coordinates(*shape)
                arrays = [getattr(self, key + "_" + s).numpy() for s in ("rows", "cols", "values")]
                matrix.data = {(int(r), int(c)): float(v) for r, c, v in zip(*arrays)}
                weights[name] = matrix
        return TensorCircuit(
            weights,
            self.spec["config"],
            SimpleNamespace(hidden=self.spec["config"]["hidden_size"]),
            self.spec["chip_layers"],
            self.spec["machine"],
        )


class CircuitPort:
    """Host ABI adapter. Every ordinary CPU forward enters the combined model."""

    def __init__(self, model):
        object.__setattr__(self, "owner", model)

    def __getattr__(self, name):
        return getattr(self.owner.executor, name)

    def __setattr__(self, name, value):
        setattr(self.owner.executor, name, value)

    def forward(self, token):
        return self.owner(token + self.owner.cpu_offset, stream="cpu") - self.owner.cpu_offset


def _pack(value):
    """Tensor bits survive the safe snapshot encoder, including bf16 caches."""
    if isinstance(value, torch.Tensor):
        value = value.detach().cpu().contiguous()
        return {
            "tensor_dtype": str(value.dtype).removeprefix("torch."),
            "shape": list(value.shape),
            "bits": value.reshape(-1).view(torch.uint8).numpy().copy(),
        }
    if isinstance(value, torch.dtype):
        return {"dtype": str(value).removeprefix("torch.")}
    if isinstance(value, torch.device):
        return {"device": str(value)}
    if isinstance(value, dict):
        return {k: _pack(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_pack(v) for v in value]
    if value is None or type(value) in (str, int, float, bool):
        return value
    raise TypeError(f"unsupported language cache field: {type(value).__name__}")


def _unpack(value, device):
    if isinstance(value, dict):
        if "tensor_dtype" in value:
            return (
                torch.from_numpy(value["bits"].copy())
                .view(getattr(torch, value["tensor_dtype"]))
                .reshape(value["shape"])
                .to(device)
            )
        if set(value) == {"dtype"}:
            return getattr(torch, value["dtype"])
        if set(value) == {"device"}:
            return torch.device(device)
        return {k: _unpack(v, device) for k, v in value.items()}
    if isinstance(value, list):
        return [_unpack(v, device) for v in value]
    return value


class MergedQwenSM83(nn.Module):
    """One frozen model, disjoint vocabularies, exact independently clocked banks."""

    def __init__(self, language, circuit, *, provenance=None):
        super().__init__()
        self.language = language.eval().requires_grad_(False)
        if not language.config.tie_word_embeddings:
            raise ValueError("the routed loader requires tied Qwen text embeddings")
        self.circuit_blocks = ExactBlocks(circuit)
        self.cpu_offset = language.config.vocab_size
        self.cpu_vocab = circuit.config["vocab_size"]
        self.provenance = provenance or {}
        self.cpu_feedback = circuit.machine.get("feedback_command") is not None
        if self.cpu_feedback:
            from .feedback import NativeFeedbackExecutor

            self.executor = NativeFeedbackExecutor(circuit)
        else:
            self.executor = NativeExecutor(circuit)
        self.language_cache = None
        self.language_ids = []
        self.machine = None
        self.pending = None
        self.last_response = None
        self.bundle_hash = None
        self.audit_calls = None
        self.chat_messages = []
        self.chat_token_count = 0
        self.language_quantization = []

    def _apply(self, fn, recurse=True):
        raise ValueError(
            "move or quantize only the language bank; exact CPU buffers stay unchanged"
        )

    def quantize_language_int8(self, *, scope="all"):
        if self.language_ids or self.language_cache is not None or self.language_quantization:
            raise ValueError("int8 conversion requires a fresh unquantized language state")
        from .language_int8 import quantize

        self.language_quantization = quantize(self.language, scope=scope)
        self.bundle_hash = None

    @classmethod
    def from_sources(cls, language_path, circuit, *, dtype=torch.bfloat16):
        """Use the official local HF loader, retaining its frozen text modules."""
        official = AutoModelForImageTextToText.from_pretrained(
            language_path, local_files_only=True, trust_remote_code=False, dtype=dtype
        ).eval()
        with torch.device("meta"):
            language = Qwen3_5ForCausalLM(official.config.text_config)
        # Retain actual frozen HF text modules, including nonpersistent rotary
        # buffers. Reconstructing those from config can change their bits/dtype.
        language.model = official.model.language_model
        language.lm_head = official.lm_head
        return cls(language, circuit)

    @torch.inference_mode()
    def forward(self, input_ids, *, stream="language"):
        if stream == "cpu":
            if type(input_ids) is not int or not self.cpu_offset <= input_ids < (
                self.cpu_offset + self.cpu_vocab
            ):
                raise ValueError("CPU stream requires one reserved CPU token")
            return self.cpu_offset + self.executor.forward(input_ids - self.cpu_offset)
        if stream != "language":
            raise ValueError("unknown model stream")
        ids = torch.as_tensor(input_ids, dtype=torch.long, device=self.language.device).reshape(
            1, -1
        )
        if ids.numel() == 0 or ids.min() < 0 or ids.max() >= self.cpu_offset:
            raise ValueError("reserved CPU tokens cannot enter the language cache")
        output = self.language(
            ids, past_key_values=self.language_cache, use_cache=True, logits_to_keep=1
        )
        self.language_cache = output.past_key_values
        self.language_ids.extend(ids[0].tolist())
        if self.audit_calls is not None:
            self.audit_calls.append((ids, output.logits[0, -1]))
        return output.logits[0, -1]

    def attach(self, program, **options):
        if self.machine is not None:
            raise ValueError("a machine is already attached")
        circuit = self.circuit_blocks.materialize()
        if self.cpu_feedback:
            from .feedback import FeedbackMachine

            machine_type = FeedbackMachine
            options.setdefault("timing", "reads")
        else:
            machine_type = Machine
        self.machine = machine_type(
            checkpoint.descriptor(circuit),
            circuit,
            program,
            backend=lambda _: CircuitPort(self),
            **options,
        )
        return self.machine

    def generate(self, input_ids, *, eos, max_new_tokens=64):
        """Greedy language continuation; CPU state does not advance here."""
        start, cpu_start = time.perf_counter(), time.process_time()
        logits = self(input_ids)
        prefill, prefill_cpu = time.perf_counter(), time.process_time()
        output = []
        for _ in range(max_new_tokens):
            token = int(logits.argmax())
            output.append(token)
            if len(output) == 1:
                first_token = time.perf_counter() - start
            logits = self([token])  # Cache includes the last token, including EOS.
            if token in eos:
                self.last_generation = {
                    "input_tokens": len(input_ids),
                    "new_tokens": len(output),
                    "prefill_wall_seconds": prefill - start,
                    "prefill_cpu_seconds": prefill_cpu - cpu_start,
                    "first_token_wall_seconds": first_token,
                    "decode_wall_seconds": time.perf_counter() - prefill,
                    "decode_cpu_seconds": time.process_time() - prefill_cpu,
                    "includes_terminal_token_cache_forward": True,
                }
                return output
        raise RuntimeError("language action token budget exhausted")

    def decide(self, tokenizer, messages, *, max_new_tokens=64):
        if self.machine is None or self.pending is not None:
            raise ValueError("language decision requires an attached idle machine")
        if len(self.language_ids) != self.chat_token_count:
            raise ValueError("chat continuation must extend the preserved language prefix")
        if messages[: len(self.chat_messages)] != self.chat_messages:
            raise ValueError("chat history cannot rewrite the preserved language prefix")
        tail = messages[len(self.chat_messages) :]
        if self.chat_messages and (len(tail) != 1 or tail[0]["role"] != "user"):
            raise ValueError("append one observable user message after each decision")
        text = tokenizer.apply_chat_template(
            tail, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
        # Qwen's full-history template removes old thinking markers. Append only
        # the new turn, retaining the exact token prefix that produced the cache.
        prompt = tokenizer.encode(
            ("\n" if self.chat_messages else "") + text, add_special_tokens=False
        )
        eos = {tokenizer.convert_tokens_to_ids("<|im_end|>"), tokenizer.eos_token_id}
        output = self.generate(prompt, eos=eos, max_new_tokens=max_new_tokens)
        self.last_response = tokenizer.decode(output, skip_special_tokens=True)
        start, cpu_start = time.perf_counter(), time.process_time()
        action = Action.parse(self.last_response)
        self.pending = ActionRun(self.machine, action)
        self.chat_messages = copy.deepcopy(messages) + [
            {"role": "assistant", "content": self.last_response}
        ]
        self.chat_token_count = len(self.language_ids)
        self.last_generation["bridge_wall_seconds"] = time.perf_counter() - start
        self.last_generation["bridge_cpu_seconds"] = time.process_time() - cpu_start
        return action

    def advance(self, instruction_budget):
        if self.pending is None:
            raise ValueError("no internally generated action pending")
        if not self.pending.advance(instruction_budget):
            return None
        self.pending = None
        return observe(self.machine)

    def save(self, path):
        """One safe weight file contains both frozen learned and exact CPU tensors."""
        config = self.language.config.to_dict()
        config.pop("_name_or_path", None)
        sd = {
            k: v.detach().cpu().contiguous()
            for k, v in self.state_dict().items()
            if k != "language.lm_head.weight"
        }
        for name, value in self.language.named_buffers():
            parent, _, leaf = name.rpartition(".")
            if leaf in self.language.get_submodule(parent)._non_persistent_buffers_set:
                sd["language_buffers." + name] = value.detach().cpu().contiguous().clone()
        save_file(
            sd,
            str(path),
            metadata={
                "format": FORMAT,
                "language_config": json.dumps(config, sort_keys=True),
                "cpu_spec": json.dumps(self.circuit_blocks.spec),
                "provenance": json.dumps(self.provenance),
                "language_int8": json.dumps(self.language_quantization),
            },
        )
        with open(path, "rb") as source:
            self.bundle_hash = hashlib.file_digest(source, "sha256").hexdigest()

    @classmethod
    def load(cls, path):
        with safe_open(path, framework="pt") as source:
            meta = source.metadata()
            if meta.get("format") != FORMAT:
                raise ValueError("unsupported combined model format")
            config = Qwen3_5TextConfig(**json.loads(meta["language_config"]))
            with torch.device("meta"):
                language = Qwen3_5ForCausalLM(config)
            manifest = json.loads(meta.get("language_int8", "[]"))
            if manifest:
                from .language_int8 import prepare_load

                prepare_load(language, manifest)
            sd = {
                k.removeprefix("language."): source.get_tensor(k)
                for k in source.keys()  # noqa: SIM118 - safe_open is not iterable
                if k.startswith("language.")
            }
            sd["lm_head.weight"] = sd["model.embed_tokens.weight"]
            language.load_state_dict(sd, strict=True, assign=True)
            language.tie_weights()
            from transformers.models.qwen3_5.modeling_qwen3_5 import Qwen3_5TextRotaryEmbedding

            language.model.rotary_emb = Qwen3_5TextRotaryEmbedding(config)
            for key in source.keys():  # noqa: SIM118 - safe_open is not iterable
                if key.startswith("language_buffers."):
                    name = key.removeprefix("language_buffers.")
                    parent, _, leaf = name.rpartition(".")
                    language.get_submodule(parent).register_buffer(
                        leaf, source.get_tensor(key), persistent=False
                    )
            blocks = ExactBlocks.__new__(ExactBlocks)
            nn.Module.__init__(blocks)
            blocks.spec = json.loads(meta["cpu_spec"])
            for key in source.keys():  # noqa: SIM118 - safe_open is not iterable
                if key.startswith("circuit_blocks."):
                    blocks.register_buffer(key[len("circuit_blocks.") :], source.get_tensor(key))
            model = cls(language, blocks.materialize(), provenance=json.loads(meta["provenance"]))
            model.language_quantization = manifest
        with open(path, "rb") as source:
            model.bundle_hash = hashlib.file_digest(source, "sha256").hexdigest()
        return model

    def snapshot(self):
        if getattr(self.machine, "controller_lineage", None) is not None:
            raise ValueError("merged snapshots do not support retained scripted model transitions")
        if self.bundle_hash is None or self.machine is None:
            raise ValueError("save/load the combined model before checkpointing")
        cache = (
            None
            if self.language_cache is None
            else [
                {"class": type(layer).__name__, "fields": _pack(vars(layer))}
                for layer in self.language_cache.layers
            ]
        )
        result = {
            "format": FORMAT,
            "cache_api": transformers.__version__,
            "bundle_hash": self.bundle_hash,
            "machine": self.machine.snapshot(),
            "language_cache": cache,
            "language_ids": self.language_ids.copy(),
            "last_response": self.last_response,
            "chat_messages": copy.deepcopy(self.chat_messages),
            "chat_token_count": self.chat_token_count,
            "pending": None if self.pending is None else self.pending.snapshot(),
        }
        if getattr(self.machine, "coefficient_lineage", None) is not None:
            from .current_sample_boot import checked_lineage

            result["coefficient_lineage"] = copy.deepcopy(self.machine.coefficient_lineage)
            checked_lineage(result)
        if getattr(self.machine, "protocol_lineage", None) is not None:
            from .packet_state_boot import checked_protocol_lineage

            result["protocol_lineage"] = copy.deepcopy(self.machine.protocol_lineage)
            checked_protocol_lineage(result)
        return result

    def restore(self, snapshot):
        if snapshot.get("controller_lineage") is not None:
            raise ValueError("merged snapshots do not support retained scripted model transitions")
        if (
            snapshot["format"] != FORMAT
            or snapshot["bundle_hash"] != self.bundle_hash
            or snapshot["cache_api"] != transformers.__version__
        ):
            raise ValueError("combined model checkpoint identity mismatch")
        if self.machine is None:
            raise ValueError("attach the same original program before restore")
        from .current_sample_boot import checked_lineage

        lineage = checked_lineage(snapshot)
        from .packet_state_boot import checked_protocol_lineage

        protocol_lineage = checked_protocol_lineage(snapshot)
        cache = None
        if snapshot["language_cache"] is not None:
            cache = DynamicCache(config=self.language.config)
            if len(cache.layers) != len(snapshot["language_cache"]):
                raise ValueError("language cache layer count mismatch")
            for layer, saved in zip(cache.layers, snapshot["language_cache"]):
                if type(layer).__name__ != saved["class"]:
                    raise ValueError("language cache layer type mismatch")
                layer.__dict__.update(_unpack(saved["fields"], self.language.device))
        self.machine.restore(snapshot["machine"])
        self.machine.coefficient_lineage = lineage
        self.machine.protocol_lineage = protocol_lineage
        self.language_cache = cache
        self.language_ids = snapshot["language_ids"].copy()
        self.last_response = snapshot["last_response"]
        self.chat_messages = copy.deepcopy(snapshot["chat_messages"])
        self.chat_token_count = snapshot["chat_token_count"]
        self.pending = (
            None
            if snapshot["pending"] is None
            else ActionRun.restore(self.machine, snapshot["pending"])
        )

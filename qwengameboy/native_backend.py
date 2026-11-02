"""Generic native arithmetic over actual emitted coefficients; no SM83 semantics."""

import ctypes as c
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import RLock

import numpy as np

from .numpy_backend import Executor

P = c.POINTER(c.c_float)
I = c.POINTER(c.c_int32)
D = c.POINTER(c.c_double)


class RowBatch(c.Structure):
    _fields_ = [
        ("rows", c.c_int),
        ("columns", c.c_int),
        ("row_ids", I),
        ("cols", I),
        ("values", D),
    ]


class RowBatches(c.Structure):
    _fields_ = [
        ("groups", c.POINTER(RowBatch)),
        ("row_group", I),
        ("count", c.c_int),
        ("calls", c.c_uint64),
    ]


class Matrix(c.Structure):
    _fields_ = [
        ("rows", I),
        ("cols", I),
        ("values", D),
        ("n", c.c_int),
        ("height", c.c_int),
        ("width", c.c_int),
        ("used", I),
        ("previous", P),
        ("cached", P),
        ("nused", c.c_int),
        ("profile", c.POINTER(c.c_uint64)),
        ("row_ptr", I),
        ("row_order", I),
        ("col_ptr", I),
        ("col_order", I),
        ("dirty", c.POINTER(c.c_uint8)),
        ("dirty_rows", I),
        ("valid", c.c_int),
        ("changed_rows", c.c_int),
        ("runs", I),
        ("run_count", c.c_int),
        ("nonzero_rows", c.c_int),
        ("track_nonzero", c.c_int),
        ("ordered_cols", I),
        ("ordered_values", D),
        ("batches", c.POINTER(RowBatches)),
    ]


class Support(c.Structure):
    _fields_ = [(n, c.c_int) for n in ("valid", "kn", "qn", "row")]


class Decay(c.Structure):
    _fields_ = [(n, c.c_float) for n in ("a", "log", "value")] + [("valid", c.c_int)]


class Layer(c.Structure):
    _fields_ = (
        [("maps", Matrix * 8)]
        + [(n, P) for n in ("norm1", "norm2", "conv", "a_log", "dt", "gated_norm", "history")]
        + [
            ("recurrent", c.POINTER(P)),
            ("active", I),
            ("count", c.c_int),
            ("kernel", c.c_int),
            ("finite_conv", c.c_int),
            ("conv_active", I),
            ("conv_count", c.c_int),
            ("conv_cached", P),
            ("conv_valid", c.POINTER(c.c_uint8)),
            ("conv_pending", I),
            ("conv_marked", c.POINTER(c.c_uint8)),
            ("conv_pending_count", c.c_int),
            ("decay_cache", c.POINTER(Decay)),
            ("support", c.POINTER(Support)),
        ]
    )


class Prefix(c.Structure):
    _fields_ = [
        ("parents", I),
        ("cols", I),
        ("values", D),
        ("sums", D),
        ("leaves", I),
        ("count", c.c_int),
    ]


class Journal(c.Structure):
    _fields_ = [
        ("addresses", c.POINTER(c.c_size_t)),
        ("values", c.POINTER(c.c_uint32)),
        ("capacity", c.c_size_t),
        ("count", c.c_size_t),
        ("overflow", c.c_int),
    ]


class HeadBounds(c.Structure):
    _fields_ = [("low", D), ("high", D)] + [
        (name, c.c_int) for name in ("columns", "slots", "block")
    ]


class InputCache(c.Structure):
    _fields_ = [
        ("used", I),
        ("previous", P),
        ("count", c.c_int),
        ("inverse", c.c_float),
        ("valid", c.c_int),
        ("hits", c.c_uint64),
    ]


@dataclass(frozen=True)
class NumericWrites:
    owner: object
    generation: int
    addresses: np.ndarray
    values: np.ndarray


class Model(c.Structure):
    _fields_ = [(n, c.c_int) for n in ("hidden", "nk", "nv", "layers", "vocab")] + [
        ("eps", c.c_float),
        ("embedding", P),
        ("norm", P),
        ("head", Matrix),
        ("layer", c.POINTER(Layer)),
        ("head_prefix", c.POINTER(Prefix)),
        ("journal", c.POINTER(Journal)),
        ("head_bounds", c.POINTER(HeadBounds)),
        ("mlp_inputs", c.POINTER(InputCache)),
    ]


_library = None
_scratch = None
_execution_mode = RLock()
_parallel_regions = 0


@contextmanager
def parallel_numeric_region():
    """Exclude the native library's process-global diagnostic counters."""
    global _parallel_regions
    with _execution_mode:
        if library().qgb_profile_enabled():
            raise ValueError("parallel tensor execution requires native profiling disabled")
        _parallel_regions += 1
    try:
        yield
    finally:
        with _execution_mode:
            _parallel_regions -= 1


def library():
    global _library, _scratch
    if _library is None:
        _scratch = tempfile.TemporaryDirectory(prefix="qwengameboy-kernel-")
        target = Path(_scratch.name) / "tensor.dylib"
        subprocess.run(
            [
                "cc",
                "-O3",
                "-std=c11",
                "-ffp-contract=off",
                "-fPIC",
                "-shared",
                str(Path(__file__).with_name("tensor_kernel.c")),
                "-lm",
                "-o",
                str(target),
            ],
            check=True,
            capture_output=True,
        )
        _library = c.CDLL(str(target))
        _library.qgb_profile_enabled.argtypes = []
        _library.qgb_profile_enabled.restype = c.c_int
        _library.qgb_forward.argtypes = [c.POINTER(Model), c.c_int]
        _library.qgb_forward.restype = c.c_int
        _library.qgb_forward_input.argtypes = [c.POINTER(Model), c.c_int, P, P]
        _library.qgb_forward_input.restype = c.c_int
        _library.qgb_apply_writes.argtypes = [
            c.POINTER(c.c_size_t),
            c.POINTER(c.c_uint32),
            c.c_size_t,
        ]
        _library.qgb_numeric_state.argtypes = [c.POINTER(Model), c.c_void_p, c.c_size_t, c.c_int]
        _library.qgb_numeric_state.restype = c.c_int
    return _library


def fp(a):
    assert a.dtype == np.float32 and a.flags.c_contiguous
    return a.ctypes.data_as(P)


def row_batches(m, row_ptr, row_order):
    """Group identical ordered column sequences without changing any row sum."""
    if len(m.values) < 512:
        return None
    columns = m.cols[row_order]
    patterns = {}
    for row in np.flatnonzero(np.diff(row_ptr)):
        key = columns[row_ptr[row] : row_ptr[row + 1]].tobytes()
        patterns.setdefault(key, []).append(int(row))
    grouped = [rows for rows in patterns.values() if len(rows) >= 4]
    if not grouped:
        return None
    row_group = np.full(m.shape[0], -1, np.int32)
    groups = (RowBatch * len(grouped))()
    owners = [groups, row_group]
    for index, rows in enumerate(grouped):
        row_ids = np.array(rows, np.int32)
        first = rows[0]
        cols = np.ascontiguousarray(columns[row_ptr[first] : row_ptr[first + 1]])
        values = np.ascontiguousarray(
            np.stack(
                [m.values[row_order[row_ptr[row] : row_ptr[row + 1]]] for row in rows],
                axis=1,
            ),
            dtype=np.float64,
        )
        row_group[row_ids] = index
        owners.extend([row_ids, cols, values])
        groups[index] = RowBatch(
            len(rows),
            len(cols),
            row_ids.ctypes.data_as(I),
            cols.ctypes.data_as(I),
            values.ctypes.data_as(D),
        )
    return RowBatches(groups, row_group.ctypes.data_as(I), len(grouped)), owners


def matrix(m, *, track_nonzero=False, ordered_rows=False, grouped_rows=False):
    m.rows = np.ascontiguousarray(m.rows, dtype=np.int32)
    m.cols = np.ascontiguousarray(m.cols, dtype=np.int32)
    used, counts = np.unique(m.cols, return_counts=True)
    used = used.astype(np.int32)
    previous = np.full(len(used), np.nan, np.float32)
    cached = np.zeros(m.shape[0], np.float32)
    profile = np.zeros(4, np.uint64)
    row_ptr = np.concatenate(([0], np.cumsum(np.bincount(m.rows, minlength=m.shape[0])))).astype(
        np.int32
    )
    col_ptr = np.concatenate(([0], np.cumsum(counts))).astype(np.int32)
    # Stable row ordering preserves the original COO accumulation order. Column
    # adjacency only chooses rows to recompute; it never updates a cached sum.
    row_order = np.argsort(m.rows, kind="stable").astype(np.int32)
    col_order = np.argsort(m.cols, kind="stable").astype(np.int32)
    dirty = np.zeros(m.shape[0], np.uint8)
    dirty_rows = np.empty(m.shape[0], np.int32)
    runs = np.concatenate(([0], np.flatnonzero(np.diff(used) != 1) + 1, [len(used)])).astype(
        np.int32
    )
    # Amortize bulk comparison calls over long spans; sparse holes stay excluded.
    run_count = len(runs) - 1 if len(used) >= 32 and (len(runs) - 1) * 8 <= len(used) else 0
    m.native_cache = (
        used,
        previous,
        cached,
        profile,
        row_ptr,
        row_order,
        col_ptr,
        col_order,
        dirty,
        dirty_rows,
        runs,
    )
    m.native_ordered = (
        # Keep each row's stable COO addition order, including duplicates.
        (np.ascontiguousarray(m.cols[row_order]), np.ascontiguousarray(m.values[row_order]))
        if ordered_rows and len(m.values) >= 512
        else None
    )
    m.native_batches = row_batches(m, row_ptr, row_order) if grouped_rows else None
    return Matrix(
        m.rows.ctypes.data_as(I),
        m.cols.ctypes.data_as(I),
        m.values.ctypes.data_as(D),
        len(m.values),
        *m.shape,
        used.ctypes.data_as(I),
        fp(previous),
        fp(cached),
        len(used),
        profile.ctypes.data_as(c.POINTER(c.c_uint64)),
        *[a.ctypes.data_as(I) for a in (row_ptr, row_order, col_ptr, col_order)],
        dirty.ctypes.data_as(c.POINTER(c.c_uint8)),
        dirty_rows.ctypes.data_as(I),
        0,
        0,
        runs.ctypes.data_as(I),
        run_count,
        0,
        int(track_nonzero),
        m.native_ordered[0].ctypes.data_as(I) if m.native_ordered is not None else None,
        m.native_ordered[1].ctypes.data_as(D) if m.native_ordered is not None else None,
        c.pointer(m.native_batches[0]) if m.native_batches is not None else None,
    )


def convolution_support(layer, state):
    return np.unique(
        np.concatenate(
            (
                layer["maps"]["in_proj_qkv"].rows,
                np.flatnonzero(np.any(state["history"].view(np.uint32) != 0, axis=1)),
                np.flatnonzero(np.any(~np.isfinite(layer["conv"]), axis=1)),
            )
        )
    ).astype(np.int32)


def prefix_matrix(m):
    """Share only identical left-to-right coefficient-addition prefixes."""
    parents, cols, values = [0], [0], [0.0]
    leaves = np.zeros(m.shape[0], np.int32)
    edges = {}
    previous = None
    parent = 0
    for at in m.native_cache[5]:  # Stable row order preserves every original sum.
        row = int(m.rows[at])
        if row != previous:
            parent, previous = 0, row
        key = parent, int(m.cols[at]), m.values[at].tobytes()
        node = edges.get(key)
        if node is None:
            node = edges[key] = len(parents)
            parents.append(parent)
            cols.append(key[1])
            values.append(m.values[at])
        parent = leaves[row] = node
    arrays = (
        np.array(parents, np.int32),
        np.array(cols, np.int32),
        np.array(values, np.float64),
        np.zeros(len(parents), np.float64),
        leaves,
    )
    m.native_prefix = arrays
    return Prefix(
        arrays[0].ctypes.data_as(I),
        arrays[1].ctypes.data_as(I),
        arrays[2].ctypes.data_as(D),
        arrays[3].ctypes.data_as(D),
        arrays[4].ctypes.data_as(I),
        len(parents),
    )


def head_bounds(m, *, minimum_rows=1024):
    """Immutable numeric coefficient intervals; no token/guest semantics."""
    used = m.native_cache[0]
    if not (
        minimum_rows <= m.shape[0] <= 262144 and 0 < len(used) <= 32 and np.isfinite(m.values).all()
    ):
        return HeadBounds()
    order = np.lexsort((m.cols, m.rows))
    if np.any(
        (m.rows[order[1:]] == m.rows[order[:-1]]) & (m.cols[order[1:]] == m.cols[order[:-1]])
    ):
        return HeadBounds()  # Preserve duplicate COO additions through the original path.
    block = 32
    slots = 1 << (((m.shape[0] + block - 1) // block) - 1).bit_length()
    dense = np.zeros((slots * block, len(used)), np.float64)
    dense[m.rows, np.searchsorted(used, m.cols)] = m.values
    low = np.zeros((slots * 2, len(used)), np.float64)
    high = np.zeros_like(low)
    leaves = dense.reshape(slots, block, len(used))
    low[slots:], high[slots:] = leaves.min(axis=1), leaves.max(axis=1)
    for node in range(slots - 1, 0, -1):
        low[node] = np.minimum(low[node * 2], low[node * 2 + 1])
        high[node] = np.maximum(high[node * 2], high[node * 2 + 1])
    m.native_bounds = low, high
    return HeadBounds(low.ctypes.data_as(D), high.ctypes.data_as(D), len(used), slots, block)


class NativeExecutor(Executor):
    use_ordered_rows = True
    use_mlp_reuse = True
    use_row_batches = False

    def __init__(self, weights):
        if (
            getattr(weights, "machine", {}).get("feedback_command") is not None
            or getattr(getattr(weights, "config", None), "qgb_feedback_command", None) is not None
        ) and not getattr(self, "vector_feedback", False):
            raise ValueError("experimental vector feedback is not supported by this native kernel")
        self.lib = library()
        super().__init__(weights)
        self.bind()

    def bind(self):
        self.binding_generation = getattr(self, "binding_generation", 0) + 1
        self.journal_buffer = None
        self.numeric_epoch = getattr(self, "numeric_epoch", 0) + 1
        self.c_layers = (Layer * len(self.layers))()
        self.references = []
        # Immutable coefficient vectors with equal bits can share an address.
        # All owners remain in self.layers/self.norm for this binding.
        shared_norms = {}

        def norm_pointer(weights):
            return fp(shared_norms.setdefault(weights.tobytes(), weights))

        self.convolutions = []
        self.mlp_inputs = (InputCache * len(self.layers))() if self.use_mlp_reuse else None
        self.state_dirty = False
        self.support_dirty = False
        names = (
            "in_proj_qkv",
            "in_proj_z",
            "in_proj_a",
            "in_proj_b",
            "out_proj",
            "gate_proj",
            "up_proj",
            "down_proj",
        )
        for i, (layer, state) in enumerate(zip(self.layers, self.state)):
            pointers = (P * self.nv)()
            for v, a in state["recurrent"].items():
                pointers[v] = fp(a)
            active = np.array(layer["active"], np.int32)
            # An absent projection row always yields +0. Its zero convolution
            # history stays zero for finite taps. Restore admits arbitrary history.
            conv_active = convolution_support(layer, state)
            conv_cached = np.zeros(len(layer["conv"]), np.float32)
            conv_valid = np.zeros(len(layer["conv"]), np.uint8)
            conv_pending = np.empty(len(layer["conv"]), np.int32)
            conv_pending[: len(conv_active)] = conv_active
            conv_marked = np.zeros(len(layer["conv"]), np.uint8)
            conv_marked[conv_active] = 1
            decays = (Decay * self.nv)()
            support = (Support * self.nk)()
            self.references.extend([pointers, active, decays, support])
            self.convolutions.append(
                {
                    "active": conv_active,
                    "cached": conv_cached,
                    "valid": conv_valid,
                    "pending": conv_pending,
                    "marked": conv_marked,
                }
            )
            self.c_layers[i] = Layer(
                (Matrix * 8)(
                    *[
                        matrix(
                            layer["maps"][n],
                            track_nonzero=n in ("out_proj", "down_proj"),
                            ordered_rows=self.use_ordered_rows,
                            grouped_rows=self.use_row_batches,
                        )
                        for n in names
                    ]
                ),
                *[
                    norm_pointer(layer[n]) if n in ("norm1", "norm2") else fp(layer[n])
                    for n in ("norm1", "norm2", "conv", "a_log", "dt", "gated_norm")
                ],
                fp(state["history"]),
                pointers,
                active.ctypes.data_as(I),
                len(active),
                layer["conv"].shape[1],
                bool(np.isfinite(layer["conv"]).all()),
                conv_active.ctypes.data_as(I),
                len(conv_active),
                fp(conv_cached),
                conv_valid.ctypes.data_as(c.POINTER(c.c_uint8)),
                conv_pending.ctypes.data_as(I),
                conv_marked.ctypes.data_as(c.POINTER(c.c_uint8)),
                len(conv_active),
                decays,
                support,
            )
            if self.mlp_inputs is not None:
                native = self.c_layers[i]
                used = np.unique(
                    np.concatenate(
                        [
                            np.ctypeslib.as_array(
                                native.maps[j].used, shape=(native.maps[j].nused,)
                            )
                            for j in (5, 6)
                            if native.maps[j].nused
                        ]
                        or [np.empty(0, np.int32)]
                    )
                ).astype(np.int32)
                previous = np.zeros(len(used), np.float32)
                self.references.extend([used, previous])
                self.mlp_inputs[i] = InputCache(used.ctypes.data_as(I), fp(previous), len(used))
        head = matrix(self.head)
        self.head_prefix = prefix_matrix(self.head)
        self.head_bounds = head_bounds(self.head)
        self.model = Model(
            self.embedding.shape[1],
            self.nk,
            self.nv,
            len(self.layers),
            self.embedding.shape[0],
            self.eps,
            fp(self.embedding),
            norm_pointer(self.norm),
            head,
            self.c_layers,
            c.pointer(self.head_prefix) if self.head_prefix.count * 4 < head.n * 3 else None,
            None,
            c.pointer(self.head_bounds) if self.head_bounds.columns else None,
            self.mlp_inputs,
        )

    def capture_forward(self, token, *, capacity=65536):
        """Run physical inference and capture opaque literal numeric writes.

        Overflow discards the journal without changing inference. This records
        no CPU operation and is not a proof that replay is eligible.
        """
        return self._capture_forward(token, capacity, NativeExecutor.forward)

    def _capture_forward(self, token, capacity, physical_forward):
        if type(capacity) is not int or not 1 <= capacity <= 1000000:
            raise ValueError("journal capacity must be 1..1000000")
        if self.model.journal:
            raise RuntimeError("native write journal is already active")
        if self.journal_buffer is None or self.journal_buffer[2].capacity != capacity:
            addresses = np.empty(capacity, np.uintp)
            values = np.empty(capacity, np.uint32)
            journal = Journal(
                addresses.ctypes.data_as(c.POINTER(c.c_size_t)),
                values.ctypes.data_as(c.POINTER(c.c_uint32)),
                capacity,
                0,
                0,
            )
            self.journal_buffer = addresses, values, journal
        addresses, values, journal = self.journal_buffer
        journal.count = journal.overflow = 0
        self.model.journal = c.pointer(journal)
        try:
            result = physical_forward(self, token)
        finally:
            self.model.journal = None
        if journal.overflow:
            return result, None
        addresses, values = addresses[: journal.count].copy(), values[: journal.count].copy()
        addresses.flags.writeable = values.flags.writeable = False
        return result, NumericWrites(self, self.binding_generation, addresses, values)

    def replay_numeric_writes(self, writes):
        """Apply captured bits only; caller must prove deterministic replay.

        Literal token/position accounting belongs to that caller. Opaque memory
        addresses are never serialized and expire when executor state rebinds.
        """
        if (
            not isinstance(writes, NumericWrites)
            or writes.owner is not self
            or writes.generation != self.binding_generation
        ):
            raise ValueError("numeric write journal owner/generation mismatch")
        if self.model.journal:
            raise RuntimeError("cannot replay during physical journal capture")
        self.lib.qgb_apply_writes(
            writes.addresses.ctypes.data_as(c.POINTER(c.c_size_t)),
            writes.values.ctypes.data_as(c.POINTER(c.c_uint32)),
            len(writes.values),
        )
        # Physical journals write only rows admitted by this binding's native
        # convolution support. Keep that conservative support across replay;
        # external numeric mutations still demand a complete history scan.
        self.numeric_epoch += 1
        self.state_dirty = True

    def reset(self):
        super().reset()
        if hasattr(self, "c_layers"):
            self.bind()

    def restore(self, snapshot):
        super().restore(snapshot)
        self.bind()

    def capture_numeric_state(self):
        """Local fixed-point proof only; the durable snapshot format is unchanged."""
        size = sum(
            state["history"].nbytes + sum(a.nbytes for a in state["recurrent"].values())
            for state in self.state
        )
        bits = np.empty(size, np.uint8)
        if self.lib.qgb_numeric_state(c.byref(self.model), bits.ctypes.data, bits.nbytes, 0) != 1:
            raise ValueError("native numeric capture shape mismatch")
        return {
            "model_hash": self.model_hash,
            "next_token": self.next_token,
            "position": self.position,
            "numeric_bits": bits,
        }

    def matches_numeric_state(self, saved):
        if saved["model_hash"] != self.model_hash or saved["next_token"] != self.next_token:
            return False
        bits = saved["numeric_bits"]
        if bits.dtype != np.uint8 or not bits.flags.c_contiguous:
            raise ValueError("numeric comparison requires contiguous byte storage")
        result = self.lib.qgb_numeric_state(c.byref(self.model), bits.ctypes.data, bits.nbytes, 1)
        if result < 0:
            raise ValueError("native numeric comparison shape mismatch")
        return bool(result)

    def numeric_state_changed(self):
        """In-place numeric replay invalidates derived operator caches lazily."""
        self.numeric_epoch += 1
        self.state_dirty = True
        self.support_dirty = True

    def invalidate_state_caches(self):
        # Coefficients, adjacency and profiling counters stay intact. Rebuild
        # only derived values and the support of possibly restored history.
        self.model.head.valid = 0
        if self.mlp_inputs is not None:
            for cache in self.mlp_inputs:
                cache.valid = 0
        for layer, state, native, conv in zip(
            self.layers, self.state, self.c_layers, self.convolutions, strict=True
        ):
            for m in native.maps:
                m.valid = 0
            # Rewind can remove the last unprojected history row in a head.
            # That head then has no pending convolution to invalidate it.
            c.memset(native.support, 0, c.sizeof(Support) * self.nk)
            support = conv["active"]
            if self.support_dirty:
                # Never forget an admitted row: an older journal from this
                # binding may make its history nonzero again after replay.
                support = np.union1d(support, convolution_support(layer, state)).astype(np.int32)
                conv["active"] = support
            conv["cached"].fill(0)
            conv["valid"].fill(0)
            conv["marked"].fill(0)
            conv["marked"][support] = 1
            conv["pending"][: len(support)] = support
            native.conv_active = support.ctypes.data_as(I)
            native.conv_count = native.conv_pending_count = len(support)
        self.state_dirty = self.support_dirty = False

    def profile_start(self):
        with _execution_mode:
            if _parallel_regions:
                raise ValueError("native profiling cannot overlap parallel tensor execution")
            for m in [self.head] + [m for l in self.layers for m in l["maps"].values()]:
                m.native_cache[3].fill(0)
            self.lib.qgb_profile(1)

    def profile_stop(self):
        totals = (c.c_uint64 * 9)()
        with _execution_mode:
            if _parallel_regions:
                raise ValueError("native profiling cannot overlap parallel tensor execution")
            self.lib.qgb_profile_totals(totals)
            self.lib.qgb_profile(0)
        matrices = []
        for name, m in [("head", self.head)] + [
            (f"{i}.{n}", m) for i, l in enumerate(self.layers) for n, m in l["maps"].items()
        ]:
            calls, memo, changed, ns = map(int, m.native_cache[3])
            matrices.append(
                {
                    "name": name,
                    "nnz": len(m.values),
                    "used": len(m.native_cache[0]),
                    "calls": calls,
                    "memo": memo,
                    "changed_columns": changed,
                    "seconds": ns / 1e9,
                }
            )
        return {
            "forward_calls": totals[0],
            "forward_seconds": totals[1] / 1e9,
            "norm_seconds": totals[2] / 1e9,
            "norm_reductions": totals[7],
            "norm_cache_hits": totals[8],
            "convolution_seconds": totals[3] / 1e9,
            "gated_delta_seconds": totals[4] / 1e9,
            "convolution_windows": totals[5],
            "convolution_cache_hits": totals[6],
            "matrices": matrices,
        }

    def forward(self, token):
        if not 0 <= token < len(self.embedding):
            raise ValueError("invalid model token")
        if self.state_dirty:
            self.invalidate_state_caches()
        result = self.lib.qgb_forward(c.byref(self.model), token)
        if result == -2:
            raise MemoryError("native tensor workspace allocation failed")
        if result < 0:
            raise ArithmeticError("no unique finite greedy token")
        self.position += 1
        self.next_token = result
        return result

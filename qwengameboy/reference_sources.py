"""Verified historical C sources for reference replay only; never a model backend."""

import hashlib
import re
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def reference_sources(revision, source, *, repository=None):
    """Verify current files or read exact local blobs; never fetch or alter a recipe.

    The header includes its original license. Both adapter and preparation
    exporter must match the hashes already recorded in the private source.
    """
    if revision is not None and (
        not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision)
    ):
        raise ValueError("reference revision must be a full lowercase Git commit SHA")
    try:
        expected = {
            "peanut_gb.h": source["recipe"]["oracle_sha256"],
            "peanut_cartridge.c": source["recipe"]["adapter_sha256"],
            "peanut_prepare.c": source["exporter_sha256"],
        }
    except (KeyError, TypeError) as error:
        raise ValueError("reference source requires complete SHA-256 provenance") from error
    if any(
        not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{64}", v) for v in expected.values()
    ):
        raise ValueError("reference source requires complete SHA-256 provenance")
    repository = Path(repository) if repository else Path(__file__).resolve().parents[1]
    if revision is None:
        root = repository / "tests/oracles"
        for name, digest in expected.items():
            if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
                raise ValueError(
                    f"current reference provenance differs: {name}; use an exact source pin"
                )
        yield root
        return
    # Source inspection must not make a promisor remote download missing blobs.
    try:
        commit = subprocess.check_output(
            ["git", "--no-lazy-fetch", "rev-parse", "--verify", revision + "^{commit}"],
            cwd=repository,
            stderr=subprocess.PIPE,
            text=True,
        ).strip()
        if commit != revision:
            raise ValueError("reference revision must name the exact commit")
        blobs = {
            name: subprocess.check_output(
                ["git", "--no-lazy-fetch", "show", f"{revision}:tests/oracles/{name}"],
                cwd=repository,
                stderr=subprocess.PIPE,
            )
            for name in expected
        }
    except subprocess.CalledProcessError as error:
        raise ValueError(
            "reference revision/source blobs are unavailable locally; no fetch"
        ) from error
    for name, content in blobs.items():
        if hashlib.sha256(content).hexdigest() != expected[name]:
            raise ValueError(f"pinned reference provenance differs: {name}")
    with tempfile.TemporaryDirectory(prefix="qgb-reference-sources-") as directory:
        root = Path(directory)
        for name, content in blobs.items():
            (root / name).write_bytes(content)
        yield root

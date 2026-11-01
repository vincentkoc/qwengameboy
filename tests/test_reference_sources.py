"""Historical reference recipes keep their exact C identity; no hash waivers."""

import copy
import hashlib
import subprocess
from pathlib import Path

import pytest
from test_reference_play import original_cartridge

from qwengameboy.player import Action
from qwengameboy.reference_play import ReferencePlay
from qwengameboy.reference_sources import reference_sources

NAMES = ("peanut_gb.h", "peanut_cartridge.c", "peanut_prepare.c")


def document(contents):
    hashes = [hashlib.sha256(content).hexdigest() for content in contents]
    return {
        "recipe": {"oracle_sha256": hashes[0], "adapter_sha256": hashes[1]},
        "exporter_sha256": hashes[2],
    }


@pytest.fixture
def history(tmp_path):
    repo = tmp_path / "history"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    folder = repo / "tests/oracles"
    folder.mkdir(parents=True)
    contents = [b"original header and license", b"original adapter", b"original exporter"]
    for name, content in zip(NAMES, contents, strict=True):
        (folder / name).write_bytes(content)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "-qm",
            "fixture",
        ],
        cwd=repo,
        check=True,
    )
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    # The working files may have changed. Extraction must read the pinned blobs.
    (folder / NAMES[1]).write_bytes(b"later working adapter")
    return repo, revision, document(contents), contents


def test_pinned_blobs_keep_license_and_never_change_working_sources(history):
    repo, revision, source, contents = history
    before = subprocess.check_output(["git", "status", "--porcelain"], cwd=repo)
    with reference_sources(revision, source, repository=repo) as sources:
        extracted = sources
        assert [(sources / name).read_bytes() for name in NAMES] == contents
        assert sources.parent != repo
    assert not extracted.exists()
    assert subprocess.check_output(["git", "status", "--porcelain"], cwd=repo) == before
    assert (repo / "tests/oracles/peanut_cartridge.c").read_bytes() == b"later working adapter"
    with (
        pytest.raises(ValueError, match="current reference provenance differs"),
        reference_sources(None, source, repository=repo),
    ):
        pytest.fail("changed working sources cannot trigger a historical fallback")
    for name, content in zip(NAMES, contents, strict=True):
        (repo / "tests/oracles" / name).write_bytes(content)
    with reference_sources(None, source, repository=repo) as sources:
        assert sources == repo / "tests/oracles"
    assert sources.exists()  # Only extracted temporary bundles are removed.


@pytest.mark.parametrize("field", ["oracle_sha256", "adapter_sha256", "exporter_sha256"])
def test_any_mismatched_recorded_source_hash_rejects(history, field):
    repo, revision, source, _ = history
    changed = copy.deepcopy(source)
    owner = changed if field == "exporter_sha256" else changed["recipe"]
    owner[field] = "0" * 64
    with (
        pytest.raises(ValueError, match="pinned reference provenance differs"),
        reference_sources(revision, changed, repository=repo),
    ):
        pytest.fail("mismatched reference source admitted")


@pytest.mark.parametrize("revision", ["HEAD", "main", "--help", "a" * 39, "A" * 40, True])
def test_reference_pin_requires_exact_commit_id(history, revision):
    repo, _, source, _ = history
    with (
        pytest.raises(ValueError, match="full lowercase Git commit"),
        reference_sources(revision, source, repository=repo),
    ):
        pytest.fail("nonexact reference pin admitted")


def test_unavailable_history_and_incomplete_provenance_do_not_fetch(history):
    repo, revision, source, _ = history
    with (
        pytest.raises(ValueError, match="unavailable locally; no fetch"),
        reference_sources("0" * 40, source, repository=repo),
    ):
        pytest.fail("missing history admitted")
    for changed in ({}, {"recipe": {}}, dict(source, exporter_sha256=None)):
        with (
            pytest.raises(ValueError, match="complete SHA-256 provenance"),
            reference_sources(revision, changed, repository=repo),
        ):
            pytest.fail("missing provenance admitted")


def test_original_historical_c_recipe_replays_without_new_admission_claims():
    repo = Path(__file__).parents[1]
    revision = "08c291b3396e57152796f2c7eb2cf859ff52ba0e"
    present = subprocess.run(
        ["git", "cat-file", "-e", revision + "^{commit}"],
        cwd=repo,
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if present.returncode:
        pytest.skip("optional original local reference history absent; no fetch")
    contents = [
        subprocess.check_output(["git", "show", f"{revision}:tests/oracles/{name}"], cwd=repo)
        for name in NAMES
    ]
    with reference_sources(revision, document(contents), repository=repo) as sources:
        play = ReferencePlay(original_cartridge(), None, None, oracle_sources=sources)
        try:
            play.apply(Action.parse('{"buttons":[],"frames":4}'))
            record, pixels, state = (
                copy.deepcopy(play.record),
                play.pixels,
                play.probe.initial_state(),
            )
            with pytest.raises(ValueError, match="predates.*serial_never_connected"):
                play.probe.serial_never_connected()
        finally:
            play.close()
        replay = ReferencePlay.replay(original_cartridge(), record, oracle_sources=sources)
        try:
            assert replay.summary() == record["summary"] and replay.record == record
            assert replay.pixels == pixels and replay.probe.initial_state() == state
            assert state["eram"][0] == 42  # Written by the genuine homebrew guest.
        finally:
            replay.close()
        observed = ReferencePlay.replay(
            original_cartridge(), record, oracle_sources=sources, observe_frames=True
        )
        try:
            assert observed.summary() == record["summary"] and observed.record == record
            assert observed.pixels == pixels and observed.probe.initial_state() == state
            assert observed.probe.frame_events() == {"on_vblanks": 4, "off_ticks": 0}
        finally:
            observed.close()
    with pytest.raises(ValueError, match="provenance changed"):
        ReferencePlay.replay(original_cartridge(), record)  # Current sources still reject it.

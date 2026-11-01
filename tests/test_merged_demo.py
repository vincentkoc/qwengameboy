import copy
import json
import shutil
import subprocess
from html.parser import HTMLParser

import pytest

from qwengameboy.merged_demo import digest, evidence, render, verify_sources
from qwengameboy.playerframeproof import expected_frame, program
from qwengameboy.playerproof import MODEL, REVISION, WEIGHTS_SHA256
from qwengameboy.reference_play import png


@pytest.fixture
def retained():
    # A synthetic report tests export admission, not pretrained inference.
    image = png(expected_frame())
    decision = {
        "response": '{"buttons":["RIGHT"],"frames":1}',
        "action": {"buttons": ["RIGHT"], "frames": 1},
        **dict.fromkeys(
            (
                "wall_seconds",
                "prefill_wall_seconds",
                "first_token_wall_seconds",
                "decode_wall_seconds",
                "bridge_wall_seconds",
            ),
            1.0,
        ),
    }
    report = {
        "format": "qwengameboy.merged-proof.v1",
        "provenance": {
            "model": MODEL,
            "revision": REVISION,
            "language_sha256": WEIGHTS_SHA256,
            "language_license": "Apache-2.0",
        },
        "language_int8_modules": [],
        "language_device": "cpu",
        "language_dtype": "torch.bfloat16",
        "torch_threads": 1,
        "logical_cpu_count": 2,
        "homebrew_sha256": digest(program().ljust(1 << 20, b"\0")),
        "image_sha256": digest(image),
        "frame_sha256": digest(expected_frame()),
        "independent_check": {
            "instructions": 16,
            "cpu": "every retirement and read/write phase independently replayed",
            "frame": "23040 pixels match independent pinned C and coordinate formula",
            "language": {
                "stock_call_count": 2,
                "max_absolute_logit_error": 0,
                "greedy_matches": 2,
                "comparison": "all logits bit-identical to unchanged official stock pretrained Qwen",
            },
        },
        "continuation": "safe disk snapshot and fresh combined loader: exact language logits, all CPU numeric bits and host state",
        "decisions": [copy.deepcopy(decision), copy.deepcopy(decision)],
        "executions": [
            {"wall_seconds": 2.0, "cpu_seconds": 2.0, "instructions": 2, "cpu_forward_tokens": 80},
            {"wall_seconds": 3.0, "cpu_seconds": 3.0, "instructions": 3, "cpu_forward_tokens": 120},
        ],
        "observations": [{}, {"frames": 1, "screen_sha256": digest(expected_frame())}],
        "bundle_sha256": "b" * 64,
        "trace_sha256": "c" * 64,
    }
    return report, image


def test_replay_is_self_contained_and_embeds_only_allowlisted_evidence(retained):
    report, image = retained
    report["private_path"] = "PRIVATE_PATH_MUST_NOT_LEAK"
    report["observations"][0]["hidden"] = "PRIVATE_OBSERVATION_MUST_NOT_LEAK"
    report["bundle_sha256"] = '</script><script>alert("unsafe")</script>'
    page = render(report, image, "a" * 40, "d" * 64)

    class Document(HTMLParser):
        def __init__(self):
            super().__init__()
            self.resources, self.scripts = [], 0

        def handle_starttag(self, tag, attrs):
            self.scripts += tag == "script"
            self.resources.extend(v for k, v in attrs if k in ("src", "href"))

    document = Document()
    document.feed(page)
    assert document.scripts == 1
    assert len(document.resources) == 1 and document.resources[0].startswith(
        "data:image/png;base64,"
    )
    assert "PRIVATE_" not in page.replace("PRIVATE_PROOF_DIR", "").replace("PRIVATE_DEMO", "")
    assert "&lt;/script&gt;" in page
    assert "performs no inference" in page and "host supplies PPU" in page
    payload = page.split("const proof=", 1)[1].split(";", 1)[0]
    assert json.loads(payload)["turns"][1]["tokens"] == 120
    assert "__PAYLOAD__" not in page and "__IMAGE__" not in page


@pytest.mark.parametrize(
    "corruption",
    [
        "image",
        "pixels",
        "rom",
        "language",
        "quantized",
        "action",
        "frame",
        "count",
        "time",
        "continuation",
    ],
)
def test_failed_or_mismatched_evidence_cannot_be_exported_as_passing(retained, corruption):
    report, image = retained
    if corruption == "image":
        image = image[:-1] + bytes([image[-1] ^ 1])
    elif corruption == "pixels":
        image = png(bytes(23040))
        report["image_sha256"] = digest(image)
        report["frame_sha256"] = digest(bytes(23040))
    elif corruption == "rom":
        report["homebrew_sha256"] = "0" * 64
    elif corruption == "language":
        report["independent_check"]["language"]["max_absolute_logit_error"] = 1
    elif corruption == "quantized":
        report["language_int8_modules"] = ["some_projection"]
    elif corruption == "action":
        report["decisions"][0]["response"] = '{"buttons":["RIGHT"]}'
    elif corruption == "frame":
        report["observations"][1]["screen_sha256"] = "0" * 64
    elif corruption == "count":
        report["independent_check"]["instructions"] -= 1
    elif corruption == "time":
        report["executions"][0]["wall_seconds"] = float("nan")
    else:
        report["continuation"] = "not checked"
    with pytest.raises(ValueError):
        evidence(report, image)


def test_declared_source_revision_is_compared_to_each_retained_source_hash(retained, monkeypatch):
    from types import SimpleNamespace

    from qwengameboy.merged_demo import SOURCES

    report, _ = retained
    report["source_hashes"] = {name: digest(name.encode()) for name in SOURCES}
    seen = []

    def git_show(args, **kwargs):
        assert args[:2] == ["git", "show"]
        seen.append(args[2])
        return SimpleNamespace(stdout=args[2].split("/")[-1].encode())

    monkeypatch.setattr("qwengameboy.merged_demo.subprocess.run", git_show)
    verify_sources(report, "a" * 40)
    assert len(seen) == len(SOURCES)
    report["source_hashes"][SOURCES[-1]] = "0" * 64
    with pytest.raises(ValueError, match="source differs"):
        verify_sources(report, "a" * 40)
    with pytest.raises(ValueError, match="complete lowercase"):
        verify_sources(report, "main")


@pytest.mark.parametrize("writer", ["checkpoint.py", "safe_file.py"])
def test_declared_packaging_source_hashes_are_checked(retained, monkeypatch, writer):
    from types import SimpleNamespace

    from qwengameboy.merged_demo import SOURCES

    report, _ = retained
    report["source_hashes"] = {name: digest(name.encode()) for name in SOURCES + (writer,)}
    monkeypatch.setattr(
        "qwengameboy.merged_demo.subprocess.run",
        lambda args, **_: SimpleNamespace(stdout=args[2].split("/")[-1].encode()),
    )
    verify_sources(report, "a" * 40)
    report["source_hashes"][writer] = "0" * 64
    with pytest.raises(ValueError, match=writer):
        verify_sources(report, "a" * 40)


def test_vector_proof_discloses_generated_embeddings_and_requires_extra_sources(
    retained, monkeypatch
):
    from types import SimpleNamespace

    from qwengameboy.merged_demo import FEEDBACK_BOUNDARY, FEEDBACK_SOURCES, SOURCES

    report, image = retained
    report.update(
        format="qwengameboy.merged-proof.v2",
        cpu_feedback=True,
        cpu_feedback_boundary=FEEDBACK_BOUNDARY,
    )
    report["source_hashes"] = {name: digest(name.encode()) for name in SOURCES + FEEDBACK_SOURCES}
    seen = []

    def git_show(args, **_kwargs):
        seen.append(args[2].split("/")[-1])
        return SimpleNamespace(stdout=seen[-1].encode())

    monkeypatch.setattr("qwengameboy.merged_demo.subprocess.run", git_show)
    verify_sources(report, "a" * 40)
    assert tuple(seen) == SOURCES + FEEDBACK_SOURCES
    page = render(report, image, "a" * 40, "d" * 64)
    assert "generated inputs_embeds from two frozen projections" in page
    report["source_hashes"].pop(FEEDBACK_SOURCES[-1])
    with pytest.raises(ValueError, match="source differs"):
        verify_sources(report, "a" * 40)


@pytest.mark.parametrize("corruption", ["old-format", "missing-mode", "boundary", "forwards"])
def test_mislabeled_vector_feedback_rejected(retained, corruption):
    from qwengameboy.merged_demo import FEEDBACK_BOUNDARY

    report, image = retained
    report.update(
        format="qwengameboy.merged-proof.v2",
        cpu_feedback=True,
        cpu_feedback_boundary=FEEDBACK_BOUNDARY,
    )
    if corruption == "old-format":
        report["format"] = "qwengameboy.merged-proof.v1"
    elif corruption == "missing-mode":
        report.pop("cpu_feedback")
    elif corruption == "boundary":
        report["cpu_feedback_boundary"] = "unqualified"
    else:
        report["executions"][0]["cpu_forward_tokens"] = 1
    with pytest.raises(ValueError):
        evidence(report, image)


def closed_report(report, replay=True):
    from qwengameboy.merged_demo import (
        FEEDBACK_BOUNDARY,
        LOGICAL_COUNTING,
        REPLAY_BOUNDARY,
        REPLAY_SCOPE,
    )

    report.update(
        format="qwengameboy.merged-proof.v3",
        cpu_feedback=True,
        cpu_feedback_boundary=FEEDBACK_BOUNDARY,
        homebrew_idle_loop="closed_nop_jr",
        cpu_forward_token_counting=LOGICAL_COUNTING,
        homebrew_sha256=digest(program(closed_loop=True).ljust(1 << 20, b"\0")),
        numeric_replay={
            "boundary": REPLAY_BOUNDARY,
            "counters_scope": REPLAY_SCOPE,
            "closed_periods": 1,
            "reused_forwards": 70,
            "input_misses": 0,
            "atomic_records": 0,
        }
        if replay
        else None,
    )
    for execution in report["executions"]:
        execution["replayed_cpu_forwards"] = 30 if replay else 0
        execution["physical_cpu_forwards"] = (
            execution["cpu_forward_tokens"] - execution["replayed_cpu_forwards"]
        )


def mlp_report(report):
    """Synthetic admission fixture; no pretrained inference is performed here."""
    from qwengameboy.merged_demo import PHASE_BOUNDARY

    closed_report(report)
    report.update(
        cpu_phase_feedback=True, phase_feedback_boundary=PHASE_BOUNDARY,
        language_int8_scope="mlp",
        language_projection_precision="symmetric per-row W8 / per-token A8 / int32 products",
        language_int8_modules=[
            f"model.layers.{layer}.mlp.{projection}_proj"
            for layer in range(24) for projection in ("gate", "up", "down")
        ],
    )
    report["independent_check"]["instructions"] = 17632
    report["independent_check"]["language"].update(
        stock_call_count=28, greedy_matches=28, max_absolute_logit_error=1.765625,
        comparison="lossy int8 against pinned unquantized stock on the same token prefix",
    )
    for frame, n in zip(report["executions"], (8843, 8778), strict=True):
        frame.update(instructions=n, cpu_forward_tokens=6*n,
                     physical_cpu_forwards=6*n-30, replayed_cpu_forwards=30)


def test_mlp_only_evidence_declares_loss_and_reproduction_scope(retained):
    report, image = retained
    mlp_report(report)
    result = evidence(report, image)
    assert result["lossy"] and result["max_logit_error"] == 1.765625
    page = render(report, image, "a"*40, "d"*64)
    assert "--language-int8 --language-int8-scope mlp" in page
    assert "bf16 with 72 MLP-only W8A8 projections" in page
    assert "language logits are lossy (maximum absolute error 1.765625)" in page


def test_unmarked_bf16_cannot_declare_a_lossy_scope(retained):
    report, image = retained
    report["language_int8_scope"] = "mlp"
    with pytest.raises(ValueError, match="bf16 evidence"):
        evidence(report, image)


@pytest.mark.parametrize("corruption", [
    "attention", "duplicate", "scope", "legacy", "comparison", "greedy", "nan", "negative", "counts",
])
def test_unqualified_lossy_evidence_rejected(retained, corruption):
    report, image = retained
    mlp_report(report)
    language = report["independent_check"]["language"]
    if corruption == "attention":
        report["language_int8_modules"][0] = "model.layers.0.self_attn.q_proj"
    elif corruption == "duplicate":
        report["language_int8_modules"][0] = report["language_int8_modules"][1]
    elif corruption == "scope":
        report["language_int8_scope"] = "all"
    elif corruption == "legacy":
        report["format"] = "qwengameboy.merged-proof.v2"
    elif corruption == "comparison":
        language["comparison"] = "all logits bit-identical to unchanged official stock pretrained Qwen"
    elif corruption == "greedy":
        language["greedy_matches"] = 27
    elif corruption == "nan":
        language["max_absolute_logit_error"] = float("nan")
    elif corruption == "negative":
        language["max_absolute_logit_error"] = -1
    else:
        language.update(stock_call_count=27, greedy_matches=27)
    with pytest.raises(ValueError):
        evidence(report, image)


def test_emitted_phase_packet_export_declares_exact_ack_boundary(retained):
    from qwengameboy.merged_demo import PHASE_BOUNDARY

    report, image = retained
    closed_report(report)
    report.update(cpu_phase_feedback=True, phase_feedback_boundary=PHASE_BOUNDARY)
    data = evidence(report, image)
    assert data["phase_packet"] is True
    assert "emitted timing/ACK packet" in data["protocol"]
    assert "emitted timing/ACK packet" in render(report, image, "a" * 40, "d" * 64)


@pytest.mark.parametrize("corruption", ["boundary", "missing-boundary", "integer", "token"])
def test_mislabeled_phase_packet_export_rejects(retained, corruption):
    from qwengameboy.merged_demo import PHASE_BOUNDARY

    report, image = retained
    closed_report(report)
    report.update(cpu_phase_feedback=True, phase_feedback_boundary=PHASE_BOUNDARY)
    if corruption == "boundary":
        report["phase_feedback_boundary"] = "host constructs ACK"
    elif corruption == "missing-boundary":
        report.pop("phase_feedback_boundary")
    elif corruption == "integer":
        report["cpu_phase_feedback"] = 1
    else:
        report["cpu_feedback"] = False
    with pytest.raises(ValueError, match="phase packets"):
        evidence(report, image)


@pytest.mark.parametrize("replay", [False, True])
def test_closed_guest_exports_honest_counts_flags_and_bound_sources(retained, monkeypatch, replay):
    from types import SimpleNamespace

    from qwengameboy.merged_demo import FEEDBACK_SOURCES, REPLAY_SOURCES, SOURCES

    report, image = retained
    closed_report(report, replay)
    data = evidence(report, image)
    assert data["replay"] is replay and data["closed_loop"]
    assert data["turns"][0]["physical"] == (50 if replay else 80)
    page = render(report, image, "a" * 40, "d" * 64)
    assert "--closed-loop" in page
    assert ("--numeric-replay" in page) is replay
    sources = SOURCES + FEEDBACK_SOURCES + REPLAY_SOURCES
    report["source_hashes"] = {name: digest(name.encode()) for name in sources}
    monkeypatch.setattr(
        "qwengameboy.merged_demo.subprocess.run",
        lambda args, **_: SimpleNamespace(stdout=args[2].split("/")[-1].encode()),
    )
    verify_sources(report, "a" * 40)
    report["source_hashes"][REPLAY_SOURCES[-1]] = "0" * 64
    with pytest.raises(ValueError, match="source differs"):
        verify_sources(report, "a" * 40)


@pytest.mark.parametrize(
    "corruption",
    [
        "old-version",
        "rom",
        "idle",
        "counting",
        "boundary",
        "scope",
        "empty",
        "atomic",
        "sum",
        "negative",
        "bool",
        "global-underflow",
        "no-frame-reuse",
        "undeclared-reuse",
    ],
)
def test_incomplete_or_mislabeled_replay_cannot_be_exported(retained, corruption):
    report, image = retained
    closed_report(report)
    replay = report["numeric_replay"]
    if corruption == "old-version":
        report["format"] = "qwengameboy.merged-proof.v2"
    elif corruption == "rom":
        report["homebrew_sha256"] = digest(program().ljust(1 << 20, b"\0"))
    elif corruption == "idle":
        report["homebrew_idle_loop"] = "recursive_call"
    elif corruption == "counting":
        report["cpu_forward_token_counting"] = "physical"
    elif corruption in ("boundary", "scope"):
        replay["boundary" if corruption == "boundary" else "counters_scope"] = "unchecked"
    elif corruption == "empty":
        replay["closed_periods"] = 0
    elif corruption == "atomic":
        replay["atomic_records"] = 1
    elif corruption == "sum":
        report["executions"][0]["physical_cpu_forwards"] += 1
    elif corruption == "negative":
        report["executions"][0]["replayed_cpu_forwards"] = -1
    elif corruption == "bool":
        report["executions"][0]["physical_cpu_forwards"] = True
    elif corruption == "global-underflow":
        replay["reused_forwards"] = 50
    elif corruption == "no-frame-reuse":
        for execution in report["executions"]:
            execution["physical_cpu_forwards"] = execution["cpu_forward_tokens"]
            execution["replayed_cpu_forwards"] = 0
    else:
        report["numeric_replay"] = None
    with pytest.raises(ValueError):
        evidence(report, image)


@pytest.mark.skipif(not shutil.which("node"), reason="optional local JS runtime")
@pytest.mark.parametrize("mode", ["legacy", "physical", "replayed", "mlp"])
def test_actual_export_script_navigates_both_decisions_and_frames(retained, mode):
    report, image = retained
    if mode == "mlp":
        mlp_report(report)
    elif mode != "legacy":
        closed_report(report, mode == "replayed")
    page = render(report, image, "a" * 40, "d" * 64)
    script = page.split("<script>", 1)[1].split("</script>", 1)[0]
    harness = r"""
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const elements=new Map();
function element(){return {textContent:'',hidden:false,disabled:false,children:[],
 replaceChildren(){this.children=[]},append(child){this.children.push(child)}}}
const document={getElementById(id){if(!elements.has(id))elements.set(id,element());return elements.get(id)},
 createElement:element};
vm.runInNewContext(fs.readFileSync(0,'utf8'),{document});
const get=id=>document.getElementById(id);
assert.equal(get('position').textContent,'1 / 4');
assert.equal(get('screen').hidden,true);assert.equal(get('previous').disabled,true);
for(let i=1;i<=3;i++){
 get('next').onclick();assert.equal(get('position').textContent,`${i+1} / 4`);
 assert.equal(get('screen').hidden,false);assert.equal(get('blank').hidden,true);
 assert.equal(get('metrics').children.length,EXPECTED_ROWS);
 assert.equal(get('response').textContent,'Actual learned response: {"buttons": ["RIGHT"], "frames": 1}');
}
assert.equal(get('next').disabled,true);
assert.match(get('caption').textContent,/frame 2/);
get('previous').onclick();assert.equal(get('position').textContent,'3 / 4');
assert.match(get('stage').textContent,/returns to Qwen/);
assert.match(get('checks').textContent,/16 CPU retirements/);
assert.match(get('hardware').textContent,/2 observed logical CPUs, 1 Torch threads/);
"""
    harness = harness.replace("EXPECTED_ROWS", "5" if mode == "legacy" else "6")
    if mode == "mlp":
        harness = harness.replace("/16 CPU retirements/", "/17,632 CPU retirements/")
        harness += """
assert.match(get('checks').textContent,/28\\/28 greedy choices/);
assert.match(get('checks').textContent,/lossy.*1.765625/);
assert.doesNotMatch(get('checks').textContent,/bit for bit/);
assert.match(get('hardware').textContent,/72 MLP-only W8A8/);
"""
    subprocess.run(
        ["node", "-e", harness], input=script, text=True, check=True, capture_output=True
    )

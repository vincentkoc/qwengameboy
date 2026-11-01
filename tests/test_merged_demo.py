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


@pytest.mark.skipif(not shutil.which("node"), reason="optional local JS runtime")
def test_actual_export_script_navigates_both_decisions_and_frames(retained):
    report, image = retained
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
 assert.equal(get('metrics').children.length,5);
 assert.equal(get('response').textContent,'Actual learned response: {"buttons": ["RIGHT"], "frames": 1}');
}
assert.equal(get('next').disabled,true);
assert.match(get('caption').textContent,/frame 2/);
get('previous').onclick();assert.equal(get('position').textContent,'3 / 4');
assert.match(get('stage').textContent,/returns to Qwen/);
assert.match(get('checks').textContent,/16 CPU retirements/);
assert.match(get('hardware').textContent,/2 observed logical CPUs, 1 Torch threads/);
"""
    subprocess.run(
        ["node", "-e", harness], input=script, text=True, check=True, capture_output=True
    )

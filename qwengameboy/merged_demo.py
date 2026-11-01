"""Export an offline, original-homebrew replay of a checked merged proof.

This displays retained evidence; it performs no inference and adds no proof.
The raw machine-local report, observations and paths are never embedded.
"""

import argparse
import base64
import hashlib
import html
import json
import math
import re
import subprocess
from pathlib import Path

from .capture_check import decode_capture_png
from .player import Action
from .playerframeproof import expected_frame, program
from .playerproof import MODEL, REVISION, WEIGHTS_SHA256
from .reference_play import write_private

SOURCES = (
    "merged.py",
    "mergedproof.py",
    "language_int8.py",
    "tensor_kernel.c",
    "machine.py",
    "peripherals.py",
    "native_backend.py",
    "numpy_backend.py",
)
FEEDBACK_SOURCES = ("feedback.py", "feedback_weights.py")
REPLAY_SOURCES = (
    "playerframeproof.py",
    "feedback_tape.py",
    "forward_tape.py",
    "merged_feedback_tape.py",
)
FEEDBACK_BOUNDARY = (
    "model-generated inputs_embeds and canonical trace readout; emitted GDN register commit"
)
PHASE_BOUNDARY = (
    "emitted timing/ACK packet and exact generated ACK embedding; host consumes schedule"
)
SERIAL_PHASE_BOUNDARY = "serialized emitted timing/ACK tokens"
TOKEN_BOUNDARY = "serialized generated field tokens update emitted register heads"
REPLAY_BOUNDARY = (
    "literal numeric writes and generated buffers inside the owning merged CPU port; "
    "every logical forward enters its owner; no atomic record skipping"
)
REPLAY_SCOPE = "in-process including validation rewind; per-frame deltas are separate"
LOGICAL_COUNTING = "logical reserved-stream calls; physical/replayed counts separate"


def vector_protocol(report):
    phase = report.get("cpu_phase_feedback", False)
    if type(phase) is not bool or (
        phase and report.get("cpu_feedback") is not True
    ) or report.get("phase_feedback_boundary", SERIAL_PHASE_BOUNDARY) != (
        PHASE_BOUNDARY if phase else SERIAL_PHASE_BOUNDARY
    ):
        raise ValueError("phase packets require their explicit generated ACK boundary")
    version = report.get("format")
    if version != "qwengameboy.merged-proof.v3" and report.get("numeric_replay") is not None:
        raise ValueError("numeric replay requires its explicit proof version")
    if report.get("format") == "qwengameboy.merged-proof.v1":
        if (
            report.get("cpu_feedback", False) is not False
            or report.get("cpu_feedback_boundary", TOKEN_BOUNDARY) != TOKEN_BOUNDARY
        ):
            raise ValueError("token proof cannot declare vector feedback")
        return False
    if version in ("qwengameboy.merged-proof.v2", "qwengameboy.merged-proof.v3"):
        if (
            report.get("cpu_feedback") is not True
            or report.get("cpu_feedback_boundary") != FEEDBACK_BOUNDARY
        ):
            raise ValueError("vector proof requires its explicit generated-embedding boundary")
        return True
    raise ValueError("a completed merged proof report is required")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_sources(report, commit):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("source commit must be a complete lowercase Git SHA")
    root = Path(__file__).resolve().parents[1]
    sources = SOURCES + (FEEDBACK_SOURCES if vector_protocol(report) else ())
    if report["format"] == "qwengameboy.merged-proof.v3":
        sources += REPLAY_SOURCES
    # Older retained proofs predate the canonical container writer.
    sources += tuple(
        name for name in ("checkpoint.py", "safe_file.py") if name in report["source_hashes"]
    )
    for name in sources:
        source = subprocess.run(
            ["git", "show", f"{commit}:qwengameboy/{name}"],
            cwd=root,
            check=True,
            capture_output=True,
        ).stdout
        if digest(source) != report["source_hashes"].get(name):
            raise ValueError(f"proof source differs from declared commit: {name}")


def evidence(report, encoded):
    """Admit checked bf16 or explicitly qualified lossy MLP-only evidence."""
    vector = vector_protocol(report)
    closed = report["format"] == "qwengameboy.merged-proof.v3"
    replay = report.get("numeric_replay")
    if closed:
        if (
            report.get("homebrew_idle_loop") != "closed_nop_jr"
            or report.get("cpu_forward_token_counting") != LOGICAL_COUNTING
        ):
            raise ValueError("closed-loop proof requires explicit guest and logical counting")
        if replay is not None and (
            not isinstance(replay, dict)
            or replay.get("boundary") != REPLAY_BOUNDARY
            or replay.get("counters_scope") != REPLAY_SCOPE
            or any(
                type(replay.get(k)) is not int or replay[k] < 0
                for k in ("closed_periods", "reused_forwards", "input_misses", "atomic_records")
            )
            or replay["closed_periods"] == 0
            or replay["reused_forwards"] == 0
            or replay["atomic_records"] != 0
        ):
            raise ValueError("literal replay requires its qualified owning-port boundary")
    expected_provenance = {
        "model": MODEL,
        "revision": REVISION,
        "language_sha256": WEIGHTS_SHA256,
        "language_license": "Apache-2.0",
    }
    if report.get("provenance") != expected_provenance:
        raise ValueError("this demo requires the checked pinned source")
    modules = report.get("language_int8_modules")
    lossy = modules != []
    expected_mlp = [
        f"model.layers.{layer}.mlp.{projection}_proj"
        for layer in range(24) for projection in ("gate", "up", "down")
    ]
    if lossy and (
        modules != expected_mlp or not closed or not report.get("cpu_phase_feedback")
        or report.get("language_int8_scope") != "mlp"
        or report.get("language_projection_precision")
        != "symmetric per-row W8 / per-token A8 / int32 products"
    ):
        raise ValueError("only the explicitly qualified MLP-only int8 protocol is admitted")
    if not lossy and (
        report.get("language_int8_scope") is not None
        or report.get("language_projection_precision", "unchanged bf16 learned projections")
        != "unchanged bf16 learned projections"
    ):
        raise ValueError("bf16 evidence cannot declare lossy learned projections")
    if report["language_device"] != "cpu" or report["language_dtype"] != "torch.bfloat16":
        raise ValueError("this replay describes CPU-only bf16 inference")
    for name in ("torch_threads", "logical_cpu_count"):
        if type(report[name]) is not int or report[name] <= 0:
            raise ValueError("observed thread and CPU counts are required")
    if report.get("homebrew_sha256") != digest(program(closed_loop=closed).ljust(1 << 20, b"\0")):
        raise ValueError("only this project's original homebrew is admitted")
    pixels = decode_capture_png(encoded)
    if (
        digest(encoded) != report.get("image_sha256")
        or digest(pixels) != report.get("frame_sha256")
        or pixels != expected_frame()
    ):
        raise ValueError("retained image, pixel hash and homebrew formula must agree")
    check = report["independent_check"]
    language = check["language"]
    error = language["max_absolute_logit_error"]
    comparison = (
        "lossy int8 against pinned unquantized stock on the same token prefix" if lossy
        else "all logits bit-identical to unchanged official stock pretrained Qwen"
    )
    if (
        check["cpu"] != "every retirement and read/write phase independently replayed"
        or check["frame"] != "23040 pixels match independent pinned C and coordinate formula"
        or type(error) not in (int, float) or not math.isfinite(error) or error < 0
        or (not lossy and error != 0)
        or type(language["stock_call_count"]) is not int
        or language["stock_call_count"] <= 0
        or language["greedy_matches"] != language["stock_call_count"]
        or language["comparison"] != comparison
        or (lossy and (language["stock_call_count"] != 28 or check["instructions"] != 17632))
        or report["continuation"]
        != "safe disk snapshot and fresh combined loader: exact language logits, all CPU numeric bits and host state"
    ):
        raise ValueError("CPU, pixel, stock-logit and fresh-loader checks must all pass")
    decisions, executions = report["decisions"], report["executions"]
    observations = report["observations"]
    if len(decisions) != 2 or len(executions) != 2 or len(observations) != 2:
        raise ValueError("exactly two completed action/frame turns are required")
    if observations[1]["screen_sha256"] != digest(pixels) or observations[1]["frames"] != 1:
        raise ValueError("the following learned decision must observe the checked first frame")
    turns = []
    for decision, execution in zip(decisions, executions, strict=True):
        action = Action.parse(decision["response"])
        if action != Action(("RIGHT",), 1) or decision["action"] != {
            "buttons": ["RIGHT"],
            "frames": 1,
        }:
            raise ValueError("retained learned actions must match the guided fixture")
        for key in ("instructions", "cpu_forward_tokens"):
            if type(execution[key]) is not int or execution[key] <= 0:
                raise ValueError("positive actual CPU instruction and token counts required")
        if execution["cpu_forward_tokens"] < execution["instructions"] * (2 if vector else 29):
            raise ValueError("logical forwards cannot omit the declared register-feedback protocol")
        physical, reused = execution["cpu_forward_tokens"], 0
        if closed:
            physical, reused = (
                execution.get("physical_cpu_forwards"),
                execution.get("replayed_cpu_forwards"),
            )
            if (
                type(physical) is not int
                or physical <= 0
                or type(reused) is not int
                or reused < 0
                or physical + reused != execution["cpu_forward_tokens"]
                or (replay is None and reused != 0)
            ):
                raise ValueError("physical and replayed forwards must sum to logical owner calls")
        fields = {
            "decision_s": decision["wall_seconds"],
            "prefill_s": decision["prefill_wall_seconds"],
            "first_token_s": decision["first_token_wall_seconds"],
            "decode_s": decision["decode_wall_seconds"],
            "bridge_s": decision["bridge_wall_seconds"],
            "frame_s": execution["wall_seconds"],
            "frame_cpu_s": execution["cpu_seconds"],
        }
        if any(
            type(n) not in (float, int) or not math.isfinite(n) or n < 0 for n in fields.values()
        ):
            raise ValueError("finite nonnegative measured durations required")
        turns.append(
            {
                **fields,
                "instructions": execution["instructions"],
                "tokens": execution["cpu_forward_tokens"],
                "physical": physical,
                "replayed": reused,
            }
        )
    if (
        replay is not None
        and not 0 < sum(t["replayed"] for t in turns) <= replay["reused_forwards"]
    ):
        raise ValueError("completed frame intervals must contain the declared actual replay")
    if check["instructions"] != 3 + sum(t["instructions"] for t in turns) + 8:
        raise ValueError("checked retirements must include preparation, frames and continuation")
    return {
        "turns": turns,
        "checked": check["instructions"],
        "stock_calls": language["stock_call_count"],
        "lossy": lossy,
        "max_logit_error": error,
        "language_precision": "bf16 with 72 MLP-only W8A8 projections" if lossy else "bf16 learned layers",
        "threads": report["torch_threads"],
        "cpus": report["logical_cpu_count"],
        "replay": replay is not None,
        "closed_loop": closed,
        "phase_packet": report.get("cpu_phase_feedback", False),
        "protocol": "generated inputs_embeds from two frozen projections; register updates in emitted GDN heads; "
        + ("emitted timing/ACK packet" if report.get("cpu_phase_feedback", False)
           else "serialized timing/ACK fields")
        if vector
        else "generated field tokens consumed by emitted register heads",
    }


def render(report, encoded, source_commit, report_sha256):
    data = evidence(report, encoded)
    # An explicit allowlist keeps private paths, observations and arbitrary
    # report text out of the shareable document. Escape the script context too.
    payload = json.dumps(data, allow_nan=False).replace("<", "\\u003c")
    hashes = "".join(
        f"<dt>{label}</dt><dd>{html.escape(value)}</dd>"
        for label, value in (
            ("Proof source commit", source_commit),
            ("Retained report SHA-256", report_sha256),
            ("Combined bundle SHA-256", report["bundle_sha256"]),
            ("CPU trace SHA-256", report["trace_sha256"]),
            ("Frame pixel SHA-256", report["frame_sha256"]),
        )
    )
    image = base64.b64encode(encoded).decode("ascii")
    flags = (
        " --closed-loop" + (" --numeric-replay" if data["replay"] else "")
        if data["closed_loop"]
        else ""
    )
    if data["lossy"]:
        flags += " --language-int8 --language-int8-scope mlp"
    language_note = (
        "MLP-only W8A8 learned projections; language logits are lossy "
        f"(maximum absolute error {data['max_logit_error']}). Exact CPU weights are unquantized."
        if data["lossy"] else "Unchanged bf16 learned projections; exact CPU weights and state."
    )
    return (
        TEMPLATE.replace("__PAYLOAD__", payload)
        .replace("__IMAGE__", image)
        .replace("__HASHES__", hashes)
        .replace("__PROOF_FLAGS__", flags)
        .replace("__LANGUAGE_NOTE__", html.escape(language_note))
    )


TEMPLATE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'">
<title>QwenGameBoy · checked merged-model replay</title>
<style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#10151b;color:#e8eef4}
body{max-width:1100px;margin:auto;padding:32px 20px;line-height:1.5}h1{font-size:2rem;margin-bottom:0}
.muted{color:#b0beca}.tag{color:#8be0ba}main{display:grid;grid-template-columns:minmax(320px,1fr) 1fr;gap:28px;margin:24px 0}
.panel{background:#1a232d;border:1px solid #364755;border-radius:12px;padding:20px}
figure{margin:0}img{display:block;width:100%;max-width:480px;image-rendering:pixelated;background:white;margin:auto}
button{font:inherit;background:#263644;color:inherit;border:1px solid #647e91;padding:10px 16px;border-radius:8px;cursor:pointer}
button:disabled{opacity:.4;cursor:default}nav{display:flex;gap:16px;align-items:center;margin-top:16px}
pre{white-space:pre-wrap}table{width:100%;border-collapse:collapse}th,td{text-align:left;border-bottom:1px solid #3b4c59;padding:7px}
th{font-weight:500}dd{margin:0 0 12px;font-family:monospace;overflow-wrap:anywhere}dt{color:#b0beca}
details{margin:24px 0}#blank{min-height:330px;display:grid;place-content:center;color:#b0beca} [hidden]{display:none!important}
@media(max-width:760px){main{grid-template-columns:1fr}body{padding:16px}h1{font-size:1.6rem}}
</style>
<p class="tag">Original homebrew · one loadable combined model · retained evidence</p>
<h1>Qwen chooses. Compiled SM83 executes.</h1>
<p class="tag">__LANGUAGE_NOTE__</p>
<p class="muted">Offline replay of a verified run. This page performs no inference. Steps are navigated manually; playback speed says nothing about execution speed.</p>
<main><section class="panel"><figure><div id="blank">No completed frame yet</div>
<img id="screen" hidden alt="Actual checked compiled homebrew output: an 8 by 8 striped sprite at x=8 on a white screen" src="data:image/png;base64,__IMAGE__">
<figcaption id="caption" class="muted">Initial observation: text shade grid</figcaption></figure>
<nav aria-label="Evidence steps"><button id="previous" disabled>Previous</button><span id="position"></span><button id="next">Next</button></nav></section>
<section class="panel" aria-live="polite"><h2 id="stage"></h2><p id="description"></p><pre id="response"></pre>
<table><tbody id="metrics"></tbody></table></section></main>
<section class="panel"><h2>What was checked</h2><p id="checks"></p>
<p>Frozen pretrained Qwen3.5-0.8B text layers and exact emitted CPU blocks share one custom routed model and safe weight file. Language and machine caches remain separate. The host supplies PPU, DMA, timer, joypad and other peripherals. Raw CPU tokens stay out of language context.</p>
<p>This is a guided RIGHT/1 smoke task using text observations. The guest polls direction during initial sprite setup; the second action advances the live machine without polling direction again. It establishes no autonomous strategy, vision, commercial boot or trade result. End-of-M bus sampling and legacy host peripheral profiles were used.</p>
<p id="protocol"></p><p id="hardware"></p><p>Setup and all independent checking are outside frame execution. Timings belong to the recorded host and run; this replay does not establish isolation. No real-time game FPS is claimed.</p></section>
<details><summary>Hashes and reproduction</summary><dl>__HASHES__</dl>
<p>The retained report asserts the independent checks; this export binds its image and source hashes and does not rerun or cryptographically attest those checks.</p>
<pre>python -m qwengameboy.mergedproof --language PINNED_QWEN_DIR \\
  --cpu FULL_MEMORY_CPU_WEIGHTS --work PRIVATE_PROOF_DIR__PROOF_FLAGS__
python -m qwengameboy.merged_demo --report PRIVATE_PROOF_DIR/proof.json \\
  --image PRIVATE_PROOF_DIR/compiled-homebrew.png \\
  --source-commit FULL_PROOF_SOURCE_COMMIT --output PRIVATE_DEMO.html</pre>
<p>No downloads or commercial assets are needed by the replay exporter. Reproducing inference requires the pinned local public weights, compiled CPU checkpoint and project's locked dependencies. See docs/MERGED_MODEL.md.</p></details>
<noscript>This replay needs local JavaScript for manual navigation. It makes no network requests.</noscript>
<script>
'use strict';
const proof=__PAYLOAD__;
const steps=[
 ['Learned decision 1','The original homebrew has selected direction buttons and entered STOP. Pretrained Qwen receives the initial text observation and generates the strict action.',0,false],
 ['Compiled frame 1','The internally consumed button edge wakes the emitted CPU. Guest instructions read JOYP, compute x=8, draw the sprite and complete a host-rendered frame.',0,true],
 ['Observation returns to Qwen','The completed frame becomes a text shade grid. The preserved pretrained language cache continues and produces its next action.',1,true],
 ['Compiled frame 2','The same machine continues to a second completed frame. Both state banks also pass safe disk rewind and fresh combined-loader continuation.',1,true]
];
let index=0;
function update(){
 const [title,description,turn,visible]=steps[index], t=proof.turns[turn];
 document.getElementById('stage').textContent=title;
 document.getElementById('description').textContent=description;
 document.getElementById('position').textContent=`${index+1} / ${steps.length}`;
 document.getElementById('response').textContent='Actual learned response: {"buttons": ["RIGHT"], "frames": 1}';
 document.getElementById('screen').hidden=!visible;document.getElementById('blank').hidden=visible;
 document.getElementById('caption').textContent=visible ? `Checked compiled-host frame ${index===3?2:1} · 160 × 144 original pixels` : 'Initial observation: text shade grid';
 const rows=[['Decision wall',t.decision_s.toFixed(3)+' s'],['Prefill / first token',t.prefill_s.toFixed(3)+' / '+t.first_token_s.toFixed(3)+' s'],['Decode / bridge',t.decode_s.toFixed(3)+' / '+t.bridge_s.toFixed(6)+' s'],['Frame wall / process CPU',t.frame_s.toFixed(3)+' / '+t.frame_cpu_s.toFixed(3)+' s'],['CPU instructions / logical owner calls',t.instructions.toLocaleString()+' / '+t.tokens.toLocaleString()]];
 if(proof.closed_loop)rows.push(['Physical / replayed CPU forwards',t.physical.toLocaleString()+' / '+t.replayed.toLocaleString()]);
 const body=document.getElementById('metrics');body.replaceChildren();
 for(const [label,value] of rows){const row=document.createElement('tr');for(const [tag,text] of [['th',label],['td',value]]){const cell=document.createElement(tag);cell.textContent=text;row.append(cell)}body.append(row)}
 document.getElementById('previous').disabled=index===0;document.getElementById('next').disabled=index===steps.length-1;
}
const languageCheck=proof.lossy ? `${proof.stock_calls}/${proof.stock_calls} greedy choices agree with stock Qwen; language logits are lossy (maximum absolute error ${proof.max_logit_error}).` : `${proof.stock_calls} retained language logit vectors match unchanged stock pretrained Qwen bit for bit.`;
document.getElementById('checks').textContent=`${proof.checked.toLocaleString()} CPU retirements and bus phases independently replayed; 23,040 pixels match pinned C and the original formula; ${languageCheck} Both state banks resume exactly after disk and fresh-loader continuation.`;
document.getElementById('hardware').textContent=`Recorded CPU-only workload: ${proof.cpus} observed logical CPUs, ${proof.threads} Torch threads, ${proof.language_precision} and exact CPU state. This page does not measure the machine viewing it.`;
document.getElementById('protocol').textContent=`CPU feedback: ${proof.protocol}. The custom scheduler is part of this runtime; ordinary model.generate() is not used for these CPU phases.`+(proof.closed_loop ? ` The guest ends in a closed NOP/JR loop. ${proof.replay ? 'Qualified literal numeric writes replay inside the CPU port; every logical call still enters its owning model.' : 'All CPU forwards execute physically.'}` : '');
document.getElementById('previous').onclick=()=>{index--;update()};document.getElementById('next').onclick=()=>{index++;update()};update();
</script></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() in (args.report.resolve(), args.image.resolve()):
        parser.error("output must differ from retained proof inputs")
    raw = args.report.read_bytes()
    report = json.loads(raw)
    verify_sources(report, args.source_commit)
    page = render(report, args.image.read_bytes(), args.source_commit, digest(raw)).encode()
    write_private(args.output, page)
    print(
        json.dumps(
            {
                "format": "qwengameboy.merged-demo.v1",
                "bytes": len(page),
                "sha256": digest(page),
                "inference": False,
            }
        )
    )


if __name__ == "__main__":
    main()

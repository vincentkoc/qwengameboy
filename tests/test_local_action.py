from types import SimpleNamespace

from qwengameboy import playerproof
from qwengameboy.player import Action


def test_local_choice_observes_only_text_and_leaves_compiled_clock_frozen(monkeypatch):
    frame = bytes([3]) * (160 * 144)
    machine = SimpleNamespace(
        backend=SimpleNamespace(position=123),
        commits=[1, 2],
        host=SimpleNamespace(last_frame=frame, cycle=456, completed_frames=2, buttons=0),
    )
    verified, seen = [], []

    class Player:
        def __init__(self, path, task):
            assert path == "local-model" and task == "guided test"
            self.model = SimpleNamespace(device="cpu", dtype="bf16")
            self.last_response = '{"buttons":["A"],"frames":1}'

        def choose(self, observation):
            seen.append(observation)
            assert set(observation) == {
                "modality",
                "frames",
                "screen_sha256",
                "grid",
                "held_buttons",
            }
            return Action.parse(self.last_response)

    monkeypatch.setattr(playerproof, "verify_model", verified.append)
    monkeypatch.setattr(playerproof, "LocalQwenPlayer", Player)
    action, report = playerproof.choose_local_action(machine, "local-model", "guided test", 1)
    assert action.buttons == ("A",) and action.frames == 1
    assert verified == ["local-model"] and report["observation"] == seen[0]
    assert report["observation"]["grid"] == "\n".join(["3" * 20] * 18)
    assert machine.backend.position == 123 and machine.host.cycle == 456
    assert not report["pretrained_fusion"]

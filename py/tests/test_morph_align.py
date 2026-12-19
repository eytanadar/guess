"""morph(align=, staged=, follow=): Procrustes alignment of the target layout, staged timing flag, the camera."""
import math

import numpy as np

from guess.states import fit_rotation
from tests.test_small_batch import _s
from tests.test_grouprep import SAMPLE


def test_fit_rotation_recovers_a_turn_and_a_shift():
    rng = np.random.default_rng(0)
    A = rng.normal(size=(30, 2))
    th = 1.1
    rot = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
    B = A @ rot + [5, -3]
    R, t = fit_rotation(A, B)
    assert np.allclose(B @ R + t, A)
    M = A * [-1, 1]                                    # a mirror image is undone too
    R, t = fit_rotation(A, M)
    assert np.allclose(M @ R + t, A)


def _pos(s):
    return {n: (n.x, n.y) for n in s.graph._nodes_list()}


def test_morph_align_turns_a_rotated_layout_back_and_is_off_by_default():
    s = _s()
    before = _pos(s)
    assert s.run("saveState('here')")
    # the same layout, turned 90 degrees about (100, 100) and shifted
    for n, (x, y) in before.items():
        n.x, n.y = 100 - (y - 100) + 400, 100 + (x - 100)
    assert s.run("saveState('turned')\nloadState('here')"), s.rec.of("error")
    s.rec.clear()
    assert s.run("morph('turned', align=true)"), s.rec.of("error")
    after = _pos(s)
    assert max(abs(after[n][0] - before[n][0]) + abs(after[n][1] - before[n][1]) for n in before) < 1e-6
    msg = [m for m in s.rec.msgs if m.get("morph")][-1]["morph"]
    assert msg["staged"] is True
    assert s.run("loadState('here')\nmorph('turned', staged=false)")
    after = _pos(s)
    n = next(iter(before))
    assert abs(after[n][0] - (100 - (before[n][1] - 100) + 400)) < 1e-6          # kept as saved
    assert [m for m in s.rec.msgs if m.get("morph")][-1]["morph"]["staged"] is False


def test_layout_states_trades_stability_for_each_layout():
    s = _s()
    assert s.run("makeGrowingNetwork(80, m=2, seed=1)\nfor k in [20, 40, 60, 80]:\n    revealUpTo(k)\n    saveState(k)")
    moved = {}
    for st in (0, 0.5, 1):
        assert s.run(f"_r = layoutStates(stability={st})"), s.rec.of("error")
        moved[st] = sum(r["moved"] for r in s.ns["_r"].value[1:])
    assert moved[1] < 1e-6 < moved[0.5] < moved[0]
    assert s.run("loadState(80)") and len(s.ns["g"]._nodes_list()) == 80          # saved positions were rewritten, membership kept
    assert not s.run("layoutStates(['nope'])")

def test_morph_follows_the_nodes_unless_told_not_to():
    s = _s()
    assert s.run(f"makeFromGDF({SAMPLE!r})\nsaveState('a')\ng.nodes.x = 5000\nsaveState('b')\nloadState('a')")
    s.rec.clear()
    assert s.run("morph('b')")
    msgs = [m["type"] for m in s.rec.msgs]
    assert "center" in msgs and msgs.index("patch") < msgs.index("center")    # fit after the morph is sent
    s.rec.clear()
    assert s.run("morph('a', follow=false)") and "center" not in [m["type"] for m in s.rec.msgs]

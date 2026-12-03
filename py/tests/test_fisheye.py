"""fisheyeLens(): the browser's graphical fisheye; Python only sends the options."""
import pytest

from guess import Session
from tests.test_gython import Recorder, ev


@pytest.fixture
def s():
    rec = Recorder()
    sess = Session(rec)
    sess.rec = rec
    assert sess.run("makeSample('florentine')"), rec.of("error")
    return sess


def run(s, code):
    s.rec.clear()
    assert s.run(code), s.rec.of("error")


def test_fisheye_command(s):
    x, y = ev(s, "Medici.x"), ev(s, "Medici.y")
    run(s, 'fisheyeLens(distortion=4, radius=0, mode="Cartesian", sizes=true)')
    assert s.rec.of("fisheye")[-1] == {"type": "fisheye", "on": True, "distortion": 4.0, "radius": 0.0,
                                       "mode": "cartesian", "sizes": True, "focus": None}
    w, h = ev(s, "Medici.width"), ev(s, "Medici.height")
    run(s, "fisheyeLens(focus=Medici)")
    assert s.rec.of("fisheye")[-1]["focus"] == [x + w / 2, y + h / 2]
    run(s, "fisheyeLens(focus=(10, 20))")
    assert s.rec.of("fisheye")[-1]["focus"] == [10.0, 20.0]
    run(s, "fisheyeLens(false)")
    assert s.rec.of("fisheye")[-1] == {"type": "fisheye", "on": False}
    assert (ev(s, "Medici.x"), ev(s, "Medici.y")) == (x, y)      # display only
    for bad in ('fisheyeLens(mode="spiral")', "fisheyeLens(distortion=-1)", 'fisheyeLens(focus="x")'):
        assert not s.run(bad)

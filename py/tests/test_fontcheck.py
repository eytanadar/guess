from guess.fontcheck import GENERIC, installed

from tests.test_small_batch import _s


def test_installed_keeps_fonts_that_measure_differently():
    # a fake measurer: "Real" changes the width, "Missing" falls back to the generic
    def width(font):
        return 100 + (7 if "'Real'" in font else 0) + GENERIC.index(font.split(",")[-1].split()[-1]) * 0
    assert installed(["Real", "Missing"], width) == ["Real"]


def test_list_fonts_command_runs():
    s = _s()
    assert s.run("f = listFonts()\nprint(type(f).__name__)"), s.rec.of("error")

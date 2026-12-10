import os
import shutil
import subprocess

import pytest

from tests.test_small_batch import _s


def _export(tmp_path, code):
    s = _s()
    out = tmp_path / "fig.tex"
    s.run(code + f'\nexportTikZ("{out}")')
    return out.read_text()


def test_tikz_from_fields(tmp_path):
    tex = _export(tmp_path, 'g.nodes[0].labelvisible = true\ng.nodes[0].label = "a_b & c"\n'
                            'g.nodes[1].style = 12\ng.nodes[2].visible = false')
    assert tex.count("\\node[") == len(_s().graph._nodes) - 1      # the hidden node is left out
    assert "right:{a\\_b \\& c}" in tex                            # LaTeX specials escaped
    assert "diamond" in tex and "fill=g" in tex
    assert tex.index("\\node[") < tex.index("\\draw[")             # nodes exist before edges name them


@pytest.mark.skipif(not shutil.which("pdflatex"), reason="no pdflatex")
def test_tikz_compiles(tmp_path):
    _export(tmp_path, 'g.edges[0].arc = 30\ng.edges[1].linestyle = "dashed"\ng.edges[2].label = "e"\ng.edges[2].labelvisible = true')
    (tmp_path / "doc.tex").write_text(
        "\\documentclass{standalone}\\usepackage{tikz}"
        "\\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds}"
        "\\begin{document}\\input{fig.tex}\\end{document}")
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "doc.tex"], cwd=tmp_path,
                       capture_output=True, text=True, timeout=120)
    assert os.path.exists(tmp_path / "doc.pdf"), r.stdout[-2000:]

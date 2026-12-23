"""Project zips: exportProject, openProject (files out first, then __init__.gy),
makeFromFile and the page's file handling routing to it, and unsafe paths."""
import zipfile

import pytest

from guess.fileuses import uses
from guess.project import is_project
from tests.test_clustercompare import run, s  # noqa: F401
from tests.test_gython import ev

GDF = "nodedef>name VARCHAR\na\nb\nc\nedgedef>node1 VARCHAR,node2 VARCHAR\na,b\nb,c\n"


def make_zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)


def test_open_runs_init_after_unpacking_every_file(s, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    make_zip("work.zip", {"__init__.gy": "execfile('helpers.gy')\nmakeFromGDF('data/g.gdf')\nimport tools\nk = tools.twice(size())",
                          "helpers.gy": "def size(): return 21",
                          "tools.py": "def twice(x): return 2 * x",
                          "data/g.gdf": GDF})
    assert is_project("work.zip")
    run(s, "openProject('work.zip')")
    assert ev(s, "len(g.nodes)") == 3 and ev(s, "k") == 42
    assert (tmp_path / "work" / "data" / "g.gdf").exists()
    assert ev(s, "__import__('os').getcwd()") == str(tmp_path)       # back where it was


def test_zip_of_a_folder_and_routing(s, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    make_zip("p.zip", {"proj/__init__.gy": "makeFromGDF('g.gdf')", "proj/g.gdf": GDF, "__MACOSX/proj/._g.gdf": "x"})
    assert uses(s, "p.zip") == [["a GUESS project: run its __init__.gy", 'openProject("p.zip")']]
    run(s, "makeFromFile('p.zip')")
    assert ev(s, "len(g.edges)") == 2
    make_zip("plain.zip", {"__init__.py": "", "g.gdf": GDF})          # a Python package is not a project
    assert not is_project("plain.zip")


def test_export_then_open_round_trip(s, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    (tmp_path / "g.gdf").write_text(GDF)
    (tmp_path / "extra.csv").write_text("x\n1\n")
    run(s, "makeFromGDF('g.gdf')")
    run(s, "addNode('d')")
    run(s, "exportProject('out.zip')")
    with zipfile.ZipFile("out.zip") as z:
        assert sorted(z.namelist()) == ["__init__.gy", "g.gdf"]
        assert "addNode('d')" in z.read("__init__.gy").decode()
    run(s, f"exportProject('abs.zip', files=[{str(tmp_path / 'g.gdf')!r}, 'extra.csv'], "
           f"script=\"makeFromGDF({str(tmp_path / 'g.gdf')!r})\")")
    with zipfile.ZipFile("abs.zip") as z:
        assert sorted(z.namelist()) == ["__init__.gy", "extra.csv", "g.gdf"]
        assert z.read("__init__.gy").decode() == "makeFromGDF('g.gdf')"   # full path stored by name
    run(s, "remove(g.nodes)\nopenProject('out.zip')")
    assert ev(s, "len(g.nodes)") == 4


def test_unsafe_paths_and_missing_main(s, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    make_zip("bad.zip", {"__init__.gy": "", "../escape.txt": "no"})
    s.rec.clear()
    assert not s.run("openProject('bad.zip')")
    assert "unsafe path" in str(s.rec.of("error")) and not (tmp_path / "escape.txt").exists()
    make_zip("none.zip", {"g.gdf": GDF})
    s.rec.clear()
    assert not s.run("openProject('none.zip')")
    assert "has no __init__.gy" in str(s.rec.of("error"))


@pytest.mark.parametrize("name", ["/etc/x", "C:/x", "a/../../x"])
def test_safe_rejects(name):
    from guess.model import GuessError
    from guess.project import _safe
    with pytest.raises(GuessError):
        _safe(name)

"""Extensions: files that say they're extensions add commands (and only those)
to the console; they're listed, turned off and on, removed, and kept between
sessions (the browser's list, or a folder for the desktop app)."""
import json

import pytest

from guess import Session
from guess.extensions import ExtensionError, boot

HUBS = '''"""Hubs: the best-connected nodes.

extension: hubs
version: 1.0
"""
size = 3          # a helper: stays inside the extension

@command
def hubs(k=size):
    """hubs(k) returns the k nodes with the most edges."""
    return sorted(g.nodes, key=lambda n: -n.degree)[:k]

export(size * 2, "HUBS_DOUBLE")
'''

CLASH = '''"""extension: clash
version: 1
"""
@command
def hubs():
    pass
'''

TAKEOVER = '''"""extension: takeover
version: 2
"""
@command(replaces="center")
def center(*a):
    print("mine")
'''

BROKEN = '''"""extension: broken
version: 1
"""
1 / 0
'''


def _session():
    out = []
    s = Session(lambda m: out.append(m))
    return s, out


def _file(tmp_path, name, text):
    f = tmp_path / name
    f.write_text(text)
    return str(f)


def _errors(out):
    return [str(m) for m in out if m["type"] == "error"]


def test_only_files_that_say_so_are_extensions(tmp_path):
    s, out = _session()
    f = _file(tmp_path, "plain.gy", '"""Just a script."""\n@command\ndef notmine():\n    pass\n')
    assert not s.run(f"installExtension({f!r}, confirm=true)")
    assert "isn't a GUESS extension" in _errors(out)[0]
    assert "notmine" not in s.ns


def test_installing_shows_first_then_adds_commands_only(tmp_path):
    s, out = _session()
    f = _file(tmp_path, "hubs.gy", HUBS)
    assert s.run(f"installExtension({f!r})")
    assert "hubs" not in s.ns                                   # shown, not installed
    assert "adds the commands hubs" in repr(out) and "Install it" in repr(out)
    assert s.run(f"installExtension({f!r}, confirm=true)")
    assert s.run("makeFromGDF('sample.gdf') if False else None")
    assert s.ns["hubs"].__doc__.startswith("hubs(k)")         # help() reads this
    assert s.is_protected("hubs") == "command"
    assert s.ns["HUBS_DOUBLE"] == 6
    assert type(s.ns["size"]).__name__ != "int"                # the helper didn't leak
    saved = [m for m in out if m["type"] == "extensions"][-1]["list"]
    assert [r["name"] for r in saved] == ["hubs"] and "@command" in saved[0]["source"]


def test_clashes_are_refused_and_replaces_takes_over_until_del(tmp_path):
    s, out = _session()
    assert s.run(f"installExtension({_file(tmp_path, 'hubs.gy', HUBS)!r}, confirm=true)")
    assert not s.run(f"installExtension({_file(tmp_path, 'clash.gy', CLASH)!r}, confirm=true)")
    assert "already a command of the extension hubs" in _errors(out)[-1]
    assert not s.run(f"installExtension({_file(tmp_path, 'c.gy', CLASH.replace('hubs', 'center'))!r}, confirm=true)")
    assert "replaces=" in _errors(out)[-1]
    assert s.run(f"installExtension({_file(tmp_path, 'takeover.gy', TAKEOVER)!r}, confirm=true)")
    assert s.run("center()") and "mine" in repr(out[-3:])
    assert s.run("del center")
    out.clear()
    assert s.run("center()")                                   # GUESS's center is back
    assert "mine" not in repr(out) and any(m["type"] == "center" for m in out)


def test_list_disable_enable_remove(tmp_path):
    s, out = _session()
    assert s.run(f"installExtension({_file(tmp_path, 'hubs.gy', HUBS)!r}, confirm=true)")
    exts = s.ns["extensions"]()
    assert [(e.name, e.version, e.loaded, e.commands) for e in exts] == [("hubs", "1.0", True, ["HUBS_DOUBLE", "hubs"])]
    assert s.run("extensions()") and "turn off" in repr(out[-2:])
    assert s.run("disableExtension('hubs')")
    assert "hubs" not in s.ns and not s.ns["extensions"]()[0].enabled
    assert s.run("enableExtension('hubs')") and "hubs" in s.ns
    assert s.run("removeExtension('hubs')") and "hubs" in s.ns     # asks first
    assert s.run("removeExtension('hubs', confirm=true)")
    assert "hubs" not in s.ns and list(s.ns["extensions"]()) == []
    assert [m for m in out if m["type"] == "extensions"][-1]["list"] == []


def test_start_up_loads_the_rest_when_one_fails_and_turns_it_off(tmp_path):
    s, out = _session()
    recs = [{"name": "broken", "filename": "broken.gy", "source": BROKEN, "enabled": True},
            {"name": "hubs", "filename": "hubs.gy", "source": HUBS, "enabled": True}]
    boot(s, records=recs)
    assert "hubs" in s.ns
    assert "broken failed to load: ZeroDivisionError" in repr(out)
    saved = [m for m in out if m["type"] == "extensions"][-1]["list"]
    assert [r["enabled"] for r in saved] == [False, True]
    s2, out2 = _session()
    boot(s2, records=recs, safe=True)                          # ?safe: nothing loads
    assert "hubs" not in s2.ns and "safe mode" in repr(out2)


def test_the_desktop_folder_keeps_them(tmp_path):
    folder = tmp_path / "exts"
    s, _ = _session()
    boot(s, folder=str(folder))
    assert s.run(f"installExtension({_file(tmp_path, 'hubs.gy', HUBS)!r}, confirm=true)")
    assert (folder / "hubs.gy").read_text() == HUBS
    assert json.loads((folder / "extensions.json").read_text())[0]["name"] == "hubs"
    s2, _ = _session()
    boot(s2, folder=str(folder))                               # the next start
    assert "hubs" in s2.ns
    (folder / "hubs.gy").write_text(HUBS.replace("version: 1.0", "version: 1.1"))
    assert s2.run("reloadExtensions()")                        # an edit to the file
    assert s2.ns["extensions"]()[0].version == "1.1"
    assert s2.run("removeExtension('hubs', confirm=true)")
    assert not (folder / "hubs.gy").exists()


def test_execfile_of_an_extension_offers_to_install_it(tmp_path):
    s, out = _session()
    assert s.run(f"execfile({_file(tmp_path, 'hubs.gy', HUBS)!r})")
    assert "Install it" in repr(out) and "hubs" not in s.ns


def test_parse_errors_name_the_problem():
    from guess.extensions import parse
    with pytest.raises(ExtensionError, match="name is letters"):
        parse('"""extension: 9bad\nversion: 1\n"""')

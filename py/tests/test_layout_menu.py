"""Every layout command is reachable from the Layout menu (web/index.html)."""
import pathlib
import re

from tests.test_small_batch import _s

# not layouts to pick from a menu: a setting, a meta-network's own layout, the engine-by-name form, a copy from another graph
NOT_IN_MENU = {"centerAfterLayout", "metaLayout", "graphvizLayout", "copyLayout"}


def test_every_layout_is_in_the_menu():
    s = _s()
    html = (pathlib.Path(__file__).parents[2] / "web" / "index.html").read_text()
    used = set(re.findall(r"([A-Za-z0-9_]+Layout)\(", html))
    layouts = {n for n, v in s.ns.items() if callable(v) and re.search(r"[a-z]Layout$", n) and getattr(v, "__doc__", None)}
    missing = sorted(layouts - used - NOT_IN_MENU)
    assert not missing, f"add these to the Layout menu in web/index.html (or to NOT_IN_MENU): {missing}"

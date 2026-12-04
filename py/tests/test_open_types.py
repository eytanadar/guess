"""File → Open and drag-and-drop (web/index.html's accept list, main.ts's routing)
must offer every extension the Python loaders read."""
import re
from pathlib import Path

from guess.bioformats import LOADERS
from guess.connectors import _LOADERS

WEB = Path(__file__).resolve().parents[2] / "web"


def test_every_loader_extension_can_be_opened_and_dropped():
    exts = {e.lower() for e, _ in _LOADERS + LOADERS}
    html = (WEB / "index.html").read_text()
    accept = set(re.search(r'id="file" type="file" accept="([^"]+)"', html).group(1).split(","))
    ts = (WEB / "src" / "main.ts").read_text()
    routed = {"." + x for m in re.finditer(r"\[/\\\.\(([a-z0-9|]+)\)\$/i", ts) for x in m.group(1).split("|")}
    routed |= {"." + m for m in re.findall(r"\[/\\\.([a-z]+)\$/i", ts)}          # single-extension rows (.guess)
    assert not exts - accept, f"missing from the Open dialog's accept list: {sorted(exts - accept)}"
    assert not exts - routed, f"missing from main.ts's LOADERS (drop/open routing): {sorted(exts - routed)}"

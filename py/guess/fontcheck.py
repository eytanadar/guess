"""Which fonts can draw labels here (listFonts): measured, since browsers don't list them."""
import sys

# common fonts across macOS, Windows, Linux and the popular free families
COMMON = [
    "Arial", "Arial Black", "Arial Narrow", "Avenir", "Avenir Next", "Baskerville", "Bitstream Vera Sans",
    "Book Antiqua", "Calibri", "Cambria", "Candara", "Century Gothic", "Charter", "Comic Sans MS", "Consolas",
    "Constantia", "Corbel", "Courier", "Courier New", "DejaVu Sans", "DejaVu Sans Mono", "DejaVu Serif", "Didot",
    "Droid Sans", "Fira Code", "Fira Sans", "Franklin Gothic Medium", "Futura", "Garamond", "Geneva", "Georgia",
    "Gill Sans", "Helvetica", "Helvetica Neue", "Hoefler Text", "IBM Plex Mono", "IBM Plex Sans", "IBM Plex Serif",
    "Impact", "Inter", "JetBrains Mono", "Lato", "Liberation Mono", "Liberation Sans", "Liberation Serif",
    "Lucida Console", "Lucida Grande", "Lucida Sans Unicode", "Menlo", "Merriweather", "Monaco", "Montserrat",
    "Noto Sans", "Noto Serif", "Noto Sans Mono", "Open Sans", "Optima", "Palatino", "Palatino Linotype",
    "Roboto", "Roboto Mono", "Rockwell", "Segoe UI", "SF Mono", "SF Pro", "Source Code Pro", "Source Sans Pro",
    "Source Serif Pro", "Tahoma", "Times", "Times New Roman", "Trebuchet MS", "Ubuntu", "Ubuntu Mono", "Verdana",
]
GENERIC = ("monospace", "sans-serif", "serif")
SAMPLE = "mmmmmmmmmmlli WwQq@#&0123456789"


def installed(names, width):
    """The names whose text measures differently from every generic fallback
    (a missing font falls back, so it measures the same as its fallback).
    width(css_font) gives the sample's width in that font."""
    base = {g: width(f"72px {g}") for g in GENERIC}
    return [n for n in names if any(width(f"72px '{n}', {g}") != base[g] for g in GENERIC)]


def _browser_width():
    from js import OffscreenCanvas  # in the worker: Pyodide
    ctx = OffscreenCanvas.new(10, 10).getContext("2d")

    def width(font):
        ctx.font = font
        return round(ctx.measureText(SAMPLE).width, 2)
    return width


def available_fonts(names=None):
    names = list(names or COMMON)
    if sys.platform == "emscripten":
        return installed(names, _browser_width())
    try:  # outside the browser: what fontconfig knows (Linux, and macOS with it installed)
        import subprocess
        out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, timeout=10).stdout
        have = {f.strip().lower() for line in out.splitlines() for f in line.split(",")}
        return [n for n in names if n.lower() in have]
    except (OSError, subprocess.SubprocessError):
        return []

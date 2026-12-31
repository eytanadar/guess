"""Read SAS transport (XPORT version 5, .xpt) files: the format SAS's XPORT
engine and PROC COPY write, as documented by SAS (TS-140). Pure Python.

The file is a run of 80-byte records: library headers, then for each dataset
(member) a member header, one 140-byte NAMESTR per variable and the
observations packed back to back. Numbers are IBM 370 hexadecimal floats.
"""
import math
import struct

from .model import GuessError

_HEAD = b"HEADER RECORD*******"
_MEMBER = _HEAD + b"MEMBER  HEADER RECORD!!!!!!!"
_NAMESTR = struct.Struct(">hhhh8s40s8shhh2s8shhl52s")


def ibm_to_float(b):
    """An IBM 370 hex float (1 to 8 bytes, big-endian) as a Python float;
    None for a SAS missing value (., ._ or .A to .Z)."""
    b = bytes(b).ljust(8, b"\0")
    if b[1:] == b"\0" * 7 and (b[0] in (0x2E, 0x5F) or 0x41 <= b[0] <= 0x5A):
        return None
    mant = int.from_bytes(b[1:], "big")
    if mant == 0:
        return 0.0
    v = math.ldexp(mant, 4 * ((b[0] & 0x7F) - 64) - 56)
    return -v if b[0] & 0x80 else v


def _text(b):
    try:
        return b.decode("utf-8-sig").rstrip()
    except UnicodeDecodeError:
        return b.decode("latin-1").rstrip()


def _members(data):
    """Offsets of every member header (they start on 80-byte records)."""
    return [i for i in range(0, len(data) - 79, 80) if data.startswith(_MEMBER, i)]


def read_xport(path):
    """The first dataset in an XPORT file: (columns, rows, datasets), where rows
    hold floats (None when missing) and strings, and datasets names every
    dataset in the file."""
    with open(path, "rb") as fh:
        data = fh.read()
    name = path.rsplit("/", 1)[-1]
    if data.startswith(_HEAD + b"LIBV8"):
        raise GuessError(f"{name} is a version 8 SAS transport file; GUESS reads version 5 "
                         "(in SAS, write it with the XPORT engine or xport.sas7bdat V5)")
    if not data.startswith(_HEAD + b"LIBRARY HEADER RECORD"):
        raise GuessError(f"{name} isn't a SAS transport (XPORT) file")
    starts = _members(data)
    if not starts:
        raise GuessError(f"{name} holds no dataset")
    datasets = [_text(data[s + 168:s + 176]) for s in starts]   # member record: "SAS     " then the name
    s = starts[0]
    nslen = int(data[s + 74:s + 78] or b"140")                  # 136 on VAX/VMS
    nvars = int(data[s + 320 + 54:s + 320 + 58])
    p = s + 400
    cols = []
    for k in range(nvars):
        ns = data[p + k * nslen:p + k * nslen + 140].ljust(140, b"\0")
        ntype, _hf, nlng, _v, nname, *_ = _NAMESTR.unpack(ns)
        cols.append((_text(nname), ntype == 1, nlng))
    p += -(-nvars * nslen // 80) * 80
    if not data.startswith(_HEAD + b"OBS", p):
        raise GuessError(f"{name}: damaged SAS transport file (no observation header)")
    p += 80
    end = starts[1] if len(starts) > 1 else len(data)
    width = sum(c[2] for c in cols)
    body = data[p:end]
    n = len(body) // width if width else 0
    # the last record is padded with blanks, which may look like whole rows
    while n and (n - 1) * width >= len(body) - 80 and body[(n - 1) * width:n * width].strip(b" ") == b"":
        n -= 1
    rows = []
    for r in range(n):
        q, row = r * width, []
        for _name, numeric, size in cols:
            cell = body[q:q + size]
            row.append(ibm_to_float(cell) if numeric else _text(cell))
            q += size
        rows.append(row)
    return [c[0] for c in cols], rows, datasets


def cell_text(v):
    """A value as makeFromCSV's tables hold it: whole numbers without .0, missing as ''."""
    if v is None:
        return ""
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else repr(v)
    return v


_PAIRS = [("n1", "n2"), ("from", "to"), ("ego", "alter"), ("source", "target"),
          ("sender", "receiver"), ("node1", "node2"), ("i", "j"), ("v1", "v2"),     # V1/V2: R's write.csv of a matrix
          ("src", "dst"), ("u", "v"), ("origin", "destination")]


def edge_pair(columns):
    """(source, target) column numbers when the first two columns are named as
    an edge list's are (N1/N2, from/to, ego/alter, ...); None otherwise."""
    low = tuple(c.lower() for c in columns[:2])
    return (0, 1) if low in _PAIRS else None

"""Every command's docstring describes each of its arguments in an `Arguments:` block
(rendered as a list in docs/API.md). Run one module with -k, e.g. -k layouts."""
import inspect

import pytest

from guess import Session, docargs


def _commands():
    s = Session(lambda m: None)
    out = {}
    for name, (obj, kind) in s.system.items():
        if kind != "command" or not callable(obj) or getattr(obj, "__name__", name) != name:
            continue
        try:
            ps = [p.name for p in inspect.signature(obj).parameters.values()
                  if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)]
        except (TypeError, ValueError):
            continue
        if ps:
            out.setdefault(obj.__module__.split(".")[-1], []).append((name, obj, ps))
    return out


COMMANDS = _commands()


@pytest.mark.parametrize("module", sorted(COMMANDS))
def test_arguments_documented(module):
    bad = []
    for name, obj, ps in COMMANDS[module]:
        _, args, _ = docargs.split(inspect.getdoc(obj) or "")
        names = [a for a, _ in args]
        if names != ps or not all(d for _, d in args):
            bad.append(f"{name}: wants {ps}, has {names}")
    assert not bad, "\n".join(bad)


def test_split():
    doc = "Text.\n\nArguments:\n    a     first\n          more\n    bb    second\n\nExample: f(1)"
    assert docargs.split(doc) == ("Text.", [("a", "first more"), ("bb", "second")], "Example: f(1)")
    assert docargs.split("No args.") == ("No args.", [], "")


def test_split_keeps_nested_tables():
    doc = "Arguments:\n    m   how, one of:\n          \"a\"  first\n          \"b\"  second\n        Default: a\n    n   other"
    _, args, _ = docargs.split(doc)
    assert args == [("m", 'how, one of:\n   "a"  first\n   "b"  second\nDefault: a'), ("n", "other")]

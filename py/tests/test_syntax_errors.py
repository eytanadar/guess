"""Syntax errors say what is wrong in plain words and where, in the code as typed."""
import pytest

from tests.test_small_batch import _s

CASES = [
    ("colorize(dept", "this '(' after colorize is never closed: add a ')'", 1, 8, 9),
    ("x = 3\nfor n in g.nodes\n    n.size = 3", "a 'for' line must end with ':'", 2, 16, 16),
    ("if degree > 3\n  print(1)", "an 'if' line must end with ':'", 1, 13, 13),
    ("g.nodes.color = red)", "this ')' has no opening partner", 1, 19, 20),
    ("x = [1, 2)", "this ')' closes a '[': it should be ']'", 1, 9, 10),
    ('print("hi)', "this string is never closed", 1, 6, 7),
    ("x = 3\n  y = 4", "isn't inside a block", 2, 0, 2),
    ("if x = 3:\n  pass", "to compare, use '=='", 1, None, None),
    ("colorize(dept freq)", "is a comma missing here?", 1, 9, 18),
    ("(v1 -> v2).color = red)", "has no opening partner", 1, 22, 23),    # Gython operators: columns as typed
]


@pytest.mark.parametrize("code,says,line,col,end", CASES)
def test_syntax_error_messages(code, says, line, col, end):
    s = _s()
    assert not s.run(code)
    e = s.rec.of("error")[-1]
    assert says in e["summary"], e["summary"]
    assert e["line"] == line
    if col is not None:
        assert (e.get("col"), e.get("end")) == (col, end), e

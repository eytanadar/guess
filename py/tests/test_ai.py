"""setApiKey / useModel / settings(): passed to the page, keys never kept."""
from tests.test_linked_output import _s


def test_key_goes_to_the_page_and_is_blanked_in_what_is_kept():
    s = _s()
    s.log_lines = []
    s.rec.clear()
    assert s.run('setApiKey("sk-secret-123", provider="openai", remember=true)')
    (m,) = s.rec.of("llm")
    assert m == {"type": "llm", "do": "key", "key": "sk-secret-123", "remember": True, "provider": "openai"}
    assert "sk-secret" not in "".join(s.log_lines) and "setApiKey(\"…\"" in s.log_lines[-1]
    assert all("sk-secret" not in c for c in s.cell_code.values())
    assert "sk-secret" not in repr(s.ns.get("_"))


def test_model_choice_settings_and_errors():
    s = _s()
    s.rec.clear()
    assert s.run('useModel("Ollama", "llama3.2")\nuseModel("custom", "m", url="http://localhost:8080/v1")\nsettings()\nsetApiKey()')
    msgs = s.rec.of("llm")
    assert msgs[0] == {"type": "llm", "do": "model", "provider": "ollama", "model": "llama3.2"}
    assert msgs[1]["url"] == "http://localhost:8080/v1"
    assert [m["do"] for m in msgs[2:]] == ["open", "open"]
    assert not s.run('useModel("gemini")')
    assert "provider is one of" in s.rec.of("error")[-1]["summary"]


def test_redact_handles_quotes_and_keyword_form():
    from guess.ai import redact
    assert redact("setApiKey('abc')") == "setApiKey('…')"
    assert redact('setApiKey(key="abc", provider="openai")') == 'setApiKey(key="…", provider="openai")'
    assert redact("x = 1") == "x = 1"
    # Neo4j passwords: password= anywhere, and makeFromCypher's fourth argument
    assert redact("writeToNeo4j([pr], password = 'pw')") == "writeToNeo4j([pr], password = '…')"
    assert redact("""makeFromCypher("MATCH (n {a: 'x, y'}) RETURN n", 'http://h', "neo4j", 'pw', database="d")""") == \
        """makeFromCypher("MATCH (n {a: 'x, y'}) RETURN n", 'http://h', "neo4j", '…', database="d")"""
    assert redact("makeFromCypher('q', 'http://h')") == "makeFromCypher('q', 'http://h')"


def test_prompt_has_fixed_rules_live_context_and_relevant_help():
    from guess import ai
    s = _s()
    p = ai.request(s, {"do": "ask", "request": "color the departments and make the busiest people bigger",
                       "recent": ['setApiKey("sk-x")', "louvainClusters()"], "error": "NameError: foo"})
    assert p["system"] == ai.system_prompt(s)                      # the same every time: cacheable
    assert "colorize(" in p["system"] and "Gython" in p["system"]
    assert "402 nodes" in p["user"] and "dept (varchar)" in p["user"] and "freq (integer)" in p["user"]
    assert ">> color" in p["user"] and ">> size" in p["user"]       # the relevant help, in full
    assert 'setApiKey("…")' in p["user"] and "sk-x" not in p["user"]
    assert "NameError: foo" in p["user"]
    small = ai.request(s, {"do": "ask", "request": "x", "compact": True})["system"]
    assert len(small) < len(p["system"]) / 4


def test_check_catches_syntax_and_made_up_names_but_not_local_ones():
    from guess import ai
    s = _s()
    ok = ai.request(s, {"do": "check", "code": "hubs = highest(degree, 5)\nfor n in hubs:\n    n.size = 30\n"
                                               "import math\nf = lambda q: math.sqrt(q)\n(dept == 'dept1').color = red"})
    assert ok == {"ok": True, "problems": []}
    bad = ai.check(s, "colorByDepartment(dept)")
    assert not bad["ok"] and "colorByDepartment" in bad["problems"][0]
    assert "syntax" in ai.check(s, "x = (")["problems"][0]



def test_check_and_context_name_the_names_that_are_taken():
    from guess import ai
    s = _s()
    for code, word in [("x = 5", "field"), ("for name in ['a']:\n    print(name)", "field"),
                       ("v1 = 2", "node"), ("red = 3", "color"), ("colorize = 1", "command")]:
        r = ai.check(s, code)
        assert not r["ok"] and word in r["problems"][0], (code, r)
    assert ai.check(s, "def f(x):\n    return x\nys = [y for y in range(3)]")["ok"]   # locals are fine
    s.run("addNode('d')")
    assert "variable names): d, v1," in ai.context(s)                               # shortest first
    assert "can't be assigned" in ai.RULES

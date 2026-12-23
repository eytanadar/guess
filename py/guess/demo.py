"""demo(): a guided tour of GUESS for newcomers, from selecting nodes to a
what-if analysis, a contagion model and a small app. Each step explains an
idea, shows the code and runs it as an ordinary console cell (so it can be
edited, undone and run again). The steps use the sample organization
(sample.gdf: 402 people, their departments and who works with whom).
"""
from .model import GuessError

LEVELS = ("Basic", "Intermediate", "Advanced")

STEPS = [
    # ---- Basic ------------------------------------------------------------------
    dict(level="Basic", title="Meet the graph",
         text="This network is an organization: each dot is a person, each line a working tie. "
              "GUESS is driven by code: type Gython (Python with graph shortcuts) in the console "
              "and press Shift+Enter, or press *Run it* below to run each step for you.",
         code="center()\nlen(g.nodes), len(g.edges)", show="graph",
         notice="`g` is the graph; `g.nodes` and `g.edges` are sets you can count, loop over and change. "
                "The wheel zooms, dragging pans, and clicking a person highlights their contacts."),
    dict(level="Basic", title="Every node is a variable",
         text="Each person is a variable named after them, and their data are fields: `v73.dept`, "
              "`v73.degree` (how many ties). Setting a field changes the picture.",
         code="v73.dept, v73.degree\nv73.color = red\nv73.size = 40", show="output",
         notice="v73 has the most ties in the organization. Fields you set are the same fields you read: "
                "`v73.color` is now red. Hover `v73` in the console to find it in the graph.",
         task=dict(text="Make v335, the next best connected, green.",
                   check="v335.color == green", answer="v335.color = green")),
    dict(level="Basic", title="Select by asking a question",
         text="A comparison on a field is a question about every node at once, and its answer is a "
              "set. Setting a field on the set changes all of its members.",
         code="degree > 10\n(degree > 10).color = orange\n(degree > 10).size = 30\ncenter()", show="output",
         task=dict(text="Make everyone with fewer than 3 ties small: size 5.",
                   check="all(n.size == 5 for n in degree < 3)", answer="(degree < 3).size = 5"),
         notice="The first line printed the people with more than 10 ties: point at the list to see "
                "them in the graph. `(degree > 10)` works anywhere a set does."),
    dict(level="Basic", title="Combine questions",
         text="Combine questions with `and`, `or` and `not` (or `&`, `|`, `-`). `in` tests membership, "
              "and comparisons chain as in maths.",
         code="busy = (dept == 'dept3') and (degree > 6)\nbusy.color = blue\nlen(busy), len(3 < degree < 6)", show="cell",
         task=dict(text="Color the people in dept1 with at most 2 ties green.",
                   check="all(n.color == green for n in (dept == 'dept1') and (degree <= 2))",
                   answer="quiet = (dept == 'dept1') and (degree <= 2)\nquiet.color = green"),
         notice="`busy` is an ordinary variable holding a set: hover it in the code to light it up. "
                "`3 < degree < 6` is a range in one go."),
    dict(level="Basic", title="Color and size by data",
         text="Rather than color sets one by one, map a field to color or size. A legend explains "
              "the colors.",
         code="colorize(dept)\nresize(degree, 5, 30, transform='rank')\ncenter()", show="legend",
         notice="Hover a legend entry to light up its department. Hover `dept` in the code to preview "
                "coloring by it without changing anything."),
    dict(level="Basic", title="Output is linked to the graph",
         text="Anything printed that refers to nodes or edges is linked: hover it to highlight, click to "
              "select, Alt-click to put it in your code.",
         code="highest(degree, 5)\nv73.getNeighbors()", show="output",
         notice="Click a name in the output, then look for `sel` in the status line: `sel` is always the "
                "current selection. Right-click a name for a menu of things to do with it."),
    dict(level="Basic", title="Mistakes are cheap",
         text="Every command is one undo step. Remove a whole department, then take it back.",
         code="remove(dept == 'dept4')\nlen(g.nodes)", show="undo",
         extra=dict(label="Undo it for me", code="undo()"),
         notice="Now press Cmd/Ctrl+Z (with the cursor outside the code cell), run `undo()`, or press "
                "*Undo it for me*. The undone cell is struck through. *Edit → History…* lets you scrub back "
                "and forth through every step. (The next step brings dept4 back either way.)"),
    # ---- Intermediate ---------------------------------------------------------------
    dict(level="Intermediate", title="Lay it out",
         text="A layout places the nodes. Force-directed layouts pull connected nodes together, so "
              "groups that work together end up near each other.",
         code="gemLayout()\ncenter()", show="graph",
         notice="Try `circleLayout(dept)` or *Layout* in the menu. You can also drag nodes; each drag "
                "is an undoable command too."),
    dict(level="Intermediate", title="Charts that talk to the graph",
         text="Charts appear beside the graph and are linked to it: each bar knows its nodes.",
         code="plotSizes(dept);", show="chart",
         notice="Hover a bar to light up its people; click to select them; drag across bars to select "
                "a range. *● Live* keeps a chart up to date as you change the graph. `plotHistogram(degree)` "
                "counts people by their number of ties."),
    dict(level="Intermediate", title="Who is central?",
         text="Centrality measures are fields that compute themselves when you first use them: "
              "`betweenness` counts how many shortest paths run through a person.",
         code="brokers = highest(betweenness, 5)\nbrokers.labelvisible = true\nbrokers.size = 45\n"
              "brokers.color = red\ncenter(brokers)", show="graph",
         task=dict(text="Now show the labels of the five people with the most ties.",
                   check="all(n.labelvisible for n in highest(degree, 5))",
                   answer="highest(degree, 5).labelvisible = true"),
         notice="These five sit between groups. Compare with `highest(degree, 5)`: the best connected "
                "are not always the best placed."),
    dict(level="Intermediate", title="Communities versus departments",
         text="Community detection finds groups that are densely tied inside, from the ties alone. "
              "Do they match the formal departments?",
         code="louvainClusters();\ncolorize(louvain_class)\n"
              "print(len(interEdges(dept)), 'ties cross departments')\n"
              "print(len(interEdges(louvain_class)), 'ties cross communities')", show="output",
         notice="Fewer ties cross communities than departments: the informal groups follow the "
                "work more closely than the org chart does. The `;` after `louvainClusters()` hides its "
                "long printout; `groupBy(louvain_class)` lists the communities."),
    dict(level="Intermediate", title="Paths",
         text="How far apart are two people, and through whom?",
         code="path = shortestPath(v1, v300)\npath.color = red\npath.width = 5\nlen(path)", show="path",
         notice="`shortestPath` gives the ties along the way, so its length is the number of steps. "
                "Try the *Path* tool in the toolbar: click two people and it writes this code for you."),
    # ---- Advanced ------------------------------------------------------------------
    dict(level="Advanced", title="What if the brokers left?",
         text="`with scratch():` runs a block on a copy of the graph and then puts everything back: "
              "a safe place for what-if questions.",
         code="with scratch():\n"
              "    remove(highest(betweenness, 10))\n"
              "    print('without the top 10 brokers:', len(weakComponentClusters()), 'pieces')\n"
              "print('with them:', len(weakComponentClusters()), 'pieces')", show="output",
         notice="The graph is untouched afterward. `robustness()` runs this kind of experiment "
                "systematically and charts the result."),
    dict(level="Advanced", title="Your own chart, with Altair",
         text="For charts GUESS has no command for, use Altair. `nodeData` gives one row per node, "
              "and the chart stays linked: each point is a person.",
         code="brush = alt.selection_interval()\n"
              "alt.Chart(nodeData('degree', 'betweenness', 'dept')).mark_point().encode(\n"
              "    x='degree', y='betweenness', color='dept', tooltip='name').add_params(brush)", show="chart",
         notice="Drag a box over the chart: the people inside are selected in the graph. Hover a point "
                "to find that person. (The first Altair chart takes a few seconds to load.)"),
    dict(level="Advanced", title="Simulate a contagion",
         text="`spread` runs an epidemic (or rumor) model over the ties and records when each person "
              "was reached.",
         code='spread([v73], "SIR", beta=0.2, gamma=0.1, seed=3)\n'
              "colorBy(infected_at, yellow, red)\n(infected_at < 0).color = lightgray", show="chart",
         notice="Yellow was reached early, red late, gray never. Point at the chart to see who had been "
                "reached by each step; click to select them."),
    dict(level="Advanced", title="Build a small tool",
         text="Panels, sliders and buttons turn an analysis into a tool for others. Here, a slider "
              "hides everyone with fewer ties than its value.",
         code="def at_least(k):\n"
              "    showAll()\n"
              "    (degree < k).visible = false\n\n"
              'ui.dock(Panel("Busy people", Slider(1, 15, 1, label="minimum ties", onChange=at_least),\n'
              '                Button("Show all", onClick=showAll)))', show="panel",
         notice="Drag the slider. `exportApp(\"busy.guess\")` packages a tool like this with its data, "
                "and `saveHistory()` downloads everything you ran as a script."),
    dict(level="Advanced", title="Where next",
         text="That's the tour. The help panel lists every command with examples you can run; the "
              "manual and the cookbooks (biology, epidemiology, social networks and more) go further.",
         code="help()", show="help",
         notice="Read on in the [manual](manuals/GUESS-manual.html) or the [cookbooks](manuals/cookbooks/). "
                "`demo()` picks up the tour where you left it, `demo(1)` starts it again, and `demo(9)` or "
                "`demo('advanced')` jumps ahead."),
]


# what tourReset() puts back (positions stay: a layout step's result is kept)
_LOOK = {"n": ("color", "width", "height", "visible", "labelvisible", "label", "style"), "e": ("color", "width", "visible")}


def _is_sample(g):
    src = getattr(g, "source", None)
    return isinstance(src, dict) and src.get("file") == "sample.gdf"


def install(session):
    from .states import Snapshot

    def demo(step=None):
        """Starts a guided tour of GUESS for newcomers, from selecting nodes to
        communities, what-if analysis, Altair charts, a contagion model and a
        small app. Each step explains an idea and runs its code as a normal
        console cell. If you have a graph of your own, the tour opens the sample
        in a new graph tab and leaves yours alone.

        Arguments:
            step  where to start: a step number (1 starts again, 9 at step 9) or
                  a level, "basic", "intermediate" or "advanced", for its first
                  step (default: where you left the tour)

        Example: demo(), demo(1), demo("advanced")"""
        if step is None:
            at = None
        elif isinstance(step, str):
            want = step.strip().capitalize()
            if want not in LEVELS:
                raise GuessError(f"demo() levels are {', '.join(l.lower() for l in LEVELS)}")
            at = next(i for i, s in enumerate(STEPS) if s["level"] == want)
        else:
            at = int(step) - 1
            if not 0 <= at < len(STEPS):
                raise GuessError(f"the tour has steps 1 to {len(STEPS)}")
        g = session.graph
        if not _is_sample(g):
            if g._nodes:
                session.ns["newGraph"]("tour")
                print("The tour uses the sample organization, opened in a new graph tab; "
                      "yours is kept (graphNames() lists the tabs).")
            session.ns["makeFromGDF"]("sample.gdf")
            session.ns["center"]()
        if getattr(session, "_tour_graph", None) is not session.graph:   # what tourReset() goes back to
            session._tour_snap, session._tour_graph = Snapshot(session.graph), session.graph
        session.emit({"type": "demo", "steps": STEPS, "at": at})
        print("Tour: in the panel below the graph" if at is None else f"Tour: step {at + 1} of {len(STEPS)}, in the panel below the graph")

    def tourReset():
        """tourReset() puts the tour's sample graph back as each tour step expects:
        removed people and ties come back, and colors, sizes, labels and legends go
        back to how they were when the tour started, and the whole graph is in view.
        Positions stay."""
        snap = getattr(session, "_tour_snap", None)
        g = session.graph
        if snap is None or getattr(session, "_tour_graph", None) is not g:
            return
        g.add([n for n in snap.nodes if g._nodes.get(n._name) is not n])
        g.add([e for e in snap.edges if e._id not in g._edges])
        for kind, table, schema in (("n", snap.nodes, g.node_schema), ("e", snap.edges, g.edge_schema)):
            for x, vals in table.items():
                for k in _LOOK[kind]:
                    v = vals[k] if k in vals else schema[k].default   # only values set differently are kept
                    if getattr(x, k) != v:
                        setattr(x, k, v)
        session.ns["removeLegends"]()
        session.ns["center"]()

    def tour_check(i):
        """Has the user done step i's "your turn" task? (asked after every command)"""
        task = STEPS[i].get("task") if 0 <= i < len(STEPS) else None
        if not task:
            return False
        from . import compiler
        try:   # the checks are the tour's own expressions, not user input
            exec(compiler.compile_gython(f"__tourcheck__ = bool({task['check']})", interactive=False), session.ns)
            return session.ns.pop("__tourcheck__")
        except Exception:   # noqa: BLE001 - not done yet (a name not made yet, say)
            return False

    session.register_command("demo", demo)
    session.register_command("tourReset", tourReset)
    session.tour_check = tour_check


__all__ = ["install", "STEPS", "LEVELS"]

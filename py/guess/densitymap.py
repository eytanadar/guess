"""Density maps: a smoothed field of where the nodes are (or where a field's
weight is), drawn under the graph as a heatmap and/or contour lines.

    densityMap()                          heat + contours of node density
    densityMap(sales, palette="Reds")     weighted by a numeric node field
    densityMap(heat=False, levels=[0.25, 0.5, 0.75])
    removeDensityMap()

The page computes the field from the drawn positions, so it follows layouts
and hidden nodes. Weights are read from the field each time the view is sent.
"""
import math

from . import colors, scales
from .model import DOUBLE, INT, NODE, GuessError, as_field

RAMP = 32          # colors sent for the heat ramp


def _weight(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 0.0
    return v if math.isfinite(v) and v > 0 else 0.0


def record(session, d):
    """The overlay record for the density map d (weights read now)."""
    if d is None:
        return None
    w = None
    if d["field"] is not None:
        f = session.graph.node_schema.get(d["field"])
        if f is None:
            return None          # the field went away (a new graph)
        w = {n._id: _weight(f.get(n)) for n in session.graph._nodes_list()}
    return {"w": w, "r": d["radius"], "levels": d["levels"], "colors": d["colors"],
            "heat": d["heat"], "lines": d["lines"], "a": d["opacity"]}


def install(session):
    view = session.view

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def densityMap(weight=None, radius=None, levels=4, palette="Blues", heat=True, lines=True, opacity=0.6):
        """Shades the space under the graph by how crowded it is with nodes (a
        heatmap) and draws contour lines around the dense areas. It follows
        layouts and hidden nodes. removeDensityMap() takes it away.

        Arguments:
            weight   a numeric node field to weight each node by (missing or
                     negative values count 0); default: each node counts once
            radius   how far each node spreads, in graph units (default: from
                     the spacing of the nodes)
            levels   the number of contour lines (0 to 20), or a list of
                     levels as fractions of the peak, e.g. [0.25, 0.5, 0.75]
            palette  any palette name (see palettes())
            heat     false draws only the contour lines
            lines    false draws only the heat
            opacity  the heat's strongest opacity, 0 to 1

        Example: densityMap(sales)"""
        fname = None
        if weight is not None:
            f = as_field(session.graph, weight, "densityMap's weight", (NODE,))
            if f.type not in (INT, DOUBLE):
                raise GuessError(f"densityMap weights nodes by a number; '{f.name}' isn't numeric")
            fname = f.name
        if radius is not None:
            radius = float(radius)
            if not radius > 0:
                raise GuessError("radius is in graph units and must be more than 0, e.g. radius=80")
        if isinstance(levels, bool) or not isinstance(levels, (int, float, list, tuple)):
            raise GuessError("levels is a count (e.g. 4) or a list of fractions, e.g. [0.25, 0.5, 0.75]")
        if isinstance(levels, (int, float)):
            k = int(levels)
            if k < 0 or k > 20:
                raise GuessError("levels is between 0 and 20 contour lines")
            lv = [(i + 1) / (k + 1) for i in range(k)]
        else:
            lv = sorted(float(x) for x in list(levels))
            if any(not 0 < x < 1 for x in lv):
                raise GuessError("each level is a fraction of the peak density, between 0 and 1")
        sc = scales.get(palette)
        ramp = [colors.to_rgba_int(sc.at(i / (RAMP - 1)))[0] for i in range(RAMP)]
        opacity = float(opacity)
        if not 0 <= opacity <= 1:
            raise GuessError("opacity is between 0 and 1")
        if not heat and not (lines and lv):
            raise GuessError("with heat=false there must be contour lines to draw")
        view.density = {"field": fname, "radius": radius, "levels": lv, "colors": ramp,
                        "heat": bool(heat), "lines": bool(lines), "opacity": opacity}
        view.changed()

    @cmd
    def removeDensityMap():
        """removeDensityMap() takes away the density map (densityMap())."""
        view.density = None
        view.changed()

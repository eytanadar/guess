// A built-in chart (a ChartMsg) as a Vega-Lite spec, with its data inlined, so it can be
// opened in the Vega editor, restyled, or rendered by Altair/vl-convert elsewhere.
// Vega-Lite has no chord or dendrogram mark: a chord diagram goes out as the matrix of flows
// between its groups (a heatmap), a dendrogram as the line segments of its tree.
import type { ChartMsg } from "./protocol";

const SCHEMA = "https://vega.github.io/schema/vega-lite/v5.json";
const hex = (c: number) => "#" + (c & 0xffffff).toString(16).padStart(6, "0");

export function toVegaLite(c: ChartMsg): Record<string, unknown> {
  const spec = vertical(c);
  // horizontal bars: the same chart with its axes swapped
  if (c.horizontal && (c.kind === "bar" || c.kind === "distrib")) {
    const enc = spec.encoding as Record<string, unknown>;
    [enc.x, enc.y] = [enc.y, enc.x];
  }
  return spec;
}

function vertical(c: ChartMsg): Record<string, unknown> {
  const base = { $schema: SCHEMA, title: c.title, width: 400, height: 300 };
  const yScale = c.logY ? { type: "log" } : {};
  const items = c.items ?? [];
  switch (c.kind) {
    case "bar":
      return {
        ...base,
        data: { values: items.map((it) => ({ label: it.label, value: it.value, color: hex(it.color) })) },
        mark: "bar",
        encoding: {
          x: { field: "label", type: "nominal", sort: null, title: c.xlabel || null },
          y: { field: "value", type: "quantitative", title: c.ylabel || null, scale: yScale },
          color: { field: "color", type: "nominal", scale: null, legend: null },
        },
      };
    case "pie":
      return {
        ...base,
        data: { values: items.map((it) => ({ label: it.label, value: it.value, color: hex(it.color) })) },
        mark: { type: "arc", stroke: "white" },
        encoding: {
          theta: { field: "value", type: "quantitative", stack: true },
          color: { field: "color", type: "nominal", scale: null, legend: null },
          order: { field: "value", sort: null },
          tooltip: [{ field: "label" }, { field: "value" }],
        },
      };
    case "distrib":
      return {
        ...base,
        data: { values: items.map((it, rank) => ({ rank: rank + 1, label: it.label, value: it.value, color: hex(it.color) })) },
        mark: "bar",
        encoding: {
          x: { field: "rank", type: "ordinal", title: c.xlabel || null, axis: { labels: false, ticks: false } },
          y: { field: "value", type: "quantitative", title: c.ylabel || null, scale: yScale },
          color: { field: "color", type: "nominal", scale: null, legend: null },
          tooltip: [{ field: "label" }, { field: "value" }],
        },
      };
    case "line": {
      const scale = (log?: boolean, range?: [number, number]) => ({ ...(log ? { type: "log" } : {}), ...(range ? { domain: range } : { zero: false }) });
      const rows = (c.series ?? []).flatMap((s, k) => s.points.map(([x, y], i) => ({
        series: s.name, x, y, color: hex(s.colors?.[i] ?? s.color), ...(s.labels?.[i] ? { label: s.labels[i] } : {}),
        ...(c.nokey ? { k } : {}),
      })));
      const x = { field: "x", type: "quantitative", title: c.xlabel || null, scale: scale(c.logX, c.xRange) };
      const y = { field: "y", type: "quantitative", title: c.ylabel || null, scale: scale(c.logY, c.yRange) };
      const names = (c.series ?? []).map((s) => s.name), colours = (c.series ?? []).map((s) => hex(s.color));
      const seriesColour = { field: "series", type: "nominal", scale: { domain: names, range: colours }, legend: names.length > 1 && !c.nokey ? {} : null };
      const lines = (c.series ?? []).filter((s) => !c.scatter || s.line).map((s) => s.name);
      const layer: Record<string, unknown>[] = [];
      if (lines.length) {
        layer.push({
          transform: [{ filter: { field: "series", oneOf: lines } }],
          mark: { type: "line", point: !!c.dots },
          encoding: { x, y, color: seriesColour, ...(c.nokey ? { detail: { field: "k", type: "nominal" } } : {}), strokeDash: { field: "series", type: "nominal", legend: null,
            scale: { domain: names, range: (c.series ?? []).map((s) => (s.dash ? [4, 3] : [1, 0])) } } },
        });
      }
      if (c.scatter) {
        layer.push({
          transform: [{ filter: { not: { field: "series", oneOf: lines } } }],
          mark: { type: "circle", opacity: 0.8 },
          encoding: { x, y, color: { field: "color", type: "nominal", scale: null, legend: null },
            tooltip: [{ field: "label" }, { field: "x" }, { field: "y" }] },
        });
      }
      return { ...base, data: { values: rows }, layer };
    }
    case "chord": {
      const rows = (c.chords ?? []).flatMap((ch) => {
        const a = items[ch.a]?.label, b = items[ch.b]?.label;
        return ch.a === ch.b ? [{ from: a, to: b, flow: ch.ab }] : [{ from: a, to: b, flow: ch.ab }, { from: b, to: a, flow: ch.ba }];
      }).filter((r) => r.flow > 0);
      const order = items.map((it) => it.label);
      return {
        ...base,
        description: "plotChord's flows between groups (Vega-Lite has no chord diagram)",
        data: { values: rows },
        mark: "rect",
        encoding: {
          x: { field: "to", type: "nominal", sort: order },
          y: { field: "from", type: "nominal", sort: order },
          color: { field: "flow", type: "quantitative" },
          tooltip: [{ field: "from" }, { field: "to" }, { field: "flow" }],
        },
      };
    }
    case "matrix": {
      const cols = c.clabels ?? c.labels ?? [];
      const rows = (c.cells ?? []).map(([r, col, v]) => ({ row: c.labels?.[r], col: cols[col], value: v }));
      const axis = (n: number) => (n > 60 ? { labels: false, ticks: false } : {});   // too many names to read
      return {
        ...base,
        width: Math.min(600, 12 * cols.length), height: Math.min(600, 12 * (c.labels?.length ?? 0)),
        data: { values: rows },
        mark: "rect",
        encoding: {
          x: { field: "col", type: "nominal", sort: cols, title: null, axis: axis(cols.length) },
          y: { field: "row", type: "nominal", sort: c.labels ?? [], title: null, axis: axis(c.labels?.length ?? 0) },
          color: c.weighted ? { field: "value", type: "quantitative" } : { value: "#333333" },
          tooltip: [{ field: "row" }, { field: "col" }, { field: "value" }],
        },
      };
    }
    case "flow": {
      // no alluvial mark: each state's groups as a stacked bar
      const rows = (c.columns ?? []).flatMap((col) => col.groups.map((gp) => ({ state: col.label, group: gp.label, nodes: gp.size })));
      return {
        ...base,
        data: { values: rows },
        mark: "bar",
        encoding: {
          x: { field: "state", type: "ordinal", sort: (c.columns ?? []).map((col) => col.label), title: c.xlabel || "state" },
          y: { field: "nodes", type: "quantitative", stack: true },
          color: { field: "group", type: "nominal" },
          tooltip: [{ field: "state" }, { field: "group" }, { field: "nodes" }],
        },
      };
    }
    case "dendrogram": {
      // each merge: down from it to each child, and across between the two
      const segs = (c.clusters ?? []).flatMap((k) => [
        { x: k.a[0], y: k.a[1], x2: k.a[0], y2: k.y }, { x: k.b[0], y: k.b[1], x2: k.b[0], y2: k.y },
        { x: k.a[0], y: k.y, x2: k.b[0], y2: k.y },
      ]);
      const leaves = (c.leaves ?? []).map((l, i) => ({ x: i, label: l.label }));
      return {
        ...base,
        description: "showDendrogram's tree as line segments (x: leaf position, y: merge height)",
        layer: [
          { data: { values: segs }, mark: "rule", encoding: {
            x: { field: "x", type: "quantitative", axis: null }, y: { field: "y", type: "quantitative", title: c.ylabel || "height" },
            x2: { field: "x2" }, y2: { field: "y2" } } },
          { data: { values: leaves }, mark: { type: "text", angle: 90, align: "left", dy: 4 }, encoding: {
            x: { field: "x", type: "quantitative" }, y: { datum: 0 }, text: { field: "label" } } },
        ],
      };
    }
  }
}

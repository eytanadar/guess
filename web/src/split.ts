// Side by side (sideBySide()): the display split in two, the live graph beside a
// saved state (or two states), each in its own renderer. Pointing at a node or
// edge on one side highlights the same one on the other: a state's records keep
// the live ids, so the same id is the same element.
import { Renderer, type Hit } from "./renderer";
import type { EdgeRec, NodeRec } from "./protocol";

export interface SplitHost {
  /** the saved states' names */
  states(): Promise<string[]>;
  /** a saved state as scene records (null if there is no such state) */
  scene(state: string): Promise<{ nodes: NodeRec[]; edges: EdgeRec[] } | null>;
  /** the live display's nodes (to mark what changed between the sides) */
  liveNodes?(): NodeRec[];
  /** a node or edge pointed at on a state side (null: nothing) */
  hover(hit: Hit): void;
  /** clicked on a state side */
  click(hit: Hit): void;
  /** the live display is dark: the sides match it */
  dark(): boolean;
}

const NEW = 0x30a46c, GONE = 0xe5484d;   // as the film strip and morph

/** A saved state drawn in its own renderer (display only). */
class StateView {
  readonly root = document.createElement("div");
  private renderer: Renderer;
  private ready: Promise<void>;
  state: string | null = null;

  constructor(host: SplitHost, cls: string) {
    this.root.className = `split-canvas ${cls}`;
    this.root.hidden = true;
    this.renderer = new Renderer(this.root, {
      hover: (hit) => host.hover(hit),
      click: (hit) => host.click(hit),
      context: () => {},
      moved: () => {},                              // a saved state isn't edited here
      selected: () => {},
    });
    this.ready = this.renderer.init();
  }

  /** before: the other side's nodes; what is new here gets a green border, what left a faint red ghost */
  async show(state: string | null, host: SplitHost, before?: () => Promise<NodeRec[] | null>) {
    this.state = state;
    this.root.hidden = !state;
    if (!state) return;
    await this.ready;
    this.renderer.setTheme(host.dark());
    const [sc, prev] = await Promise.all([host.scene(state), before?.() ?? null]);
    if (!sc || this.state !== state) return;
    let nodes = sc.nodes;
    if (prev) {
      const was = new Set(prev.filter((n) => n.v).map((n) => n.i));
      const here = new Set(sc.nodes.filter((n) => n.v).map((n) => n.i));
      nodes = [
        ...prev.filter((n) => n.v && !here.has(n.i)).map((n) => ({ ...n, c: GONE, a: 0.3, sc: -1, lv: false })),
        ...sc.nodes.map((n) => (n.v && !was.has(n.i) ? { ...n, sc: NEW, bw: 3 } : n)),
      ];
    }
    this.renderer.setScene(nodes, sc.edges);
    requestAnimationFrame(() => this.renderer.center([], [], false));
  }

  highlight(hit: Hit) {
    this.renderer.highlight(hit?.kind === "n" ? [hit.id] : [], hit?.kind === "e" ? [hit.id] : []);
  }
}

/** A side's menu: "Live graph" (left only) and the saved states. */
function menu(sel: HTMLSelectElement, states: string[], current: string | null, live: boolean) {
  const opts: [string, string][] = [...(live ? [["", "Live graph"] as [string, string]] : []),
    ...states.map((s) => [s, `State: ${s}`] as [string, string])];
  sel.replaceChildren(...opts.map(([v, t]) => {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = t;
    o.selected = v === (current ?? "");
    return o;
  }));
}

export class SplitView {
  private rightPane = document.createElement("div");
  private right: StateView;
  /** made the first time a state is shown on the left (an extra canvas in the live display otherwise) */
  private leftView: StateView | null = null;
  private rightPick = document.createElement("select");
  private leftPick = document.createElement("select");
  private leftHead = document.createElement("div");
  open = false;

  /** graph: the live display's element. The right side goes beside it; a state
   *  shown on the left covers the live display. */
  constructor(private graph: HTMLElement, private host: SplitHost, private live: { highlight(hit: Hit): void }) {
    this.right = new StateView(host, "split-right");
    const rightHead = document.createElement("div");
    rightHead.className = "split-head";
    this.rightPick.setAttribute("aria-label", "Right side shows");
    const close = document.createElement("button");
    close.textContent = "✕";
    close.title = "Close side by side (sideBySide(false))";
    close.setAttribute("aria-label", "Close side by side");
    close.onclick = () => this.close();
    rightHead.append(this.rightPick, close);
    this.rightPane.className = "graph split-pane";
    this.rightPane.hidden = true;
    this.rightPane.append(rightHead, this.right.root);
    this.right.root.hidden = false;
    graph.after(this.rightPane);
    this.leftHead.className = "split-head split-left-head";
    this.leftHead.hidden = true;
    this.leftPick.setAttribute("aria-label", "Left side shows");
    this.leftHead.append(this.leftPick);
    graph.append(this.leftHead);
    this.rightPick.onchange = () => void this.set(this.rightPick.value, this.leftView?.state ?? null);
    this.leftPick.onchange = () => void this.set(this.right.state ?? this.rightPick.value, this.leftPick.value || null);
  }

  private get left(): StateView {
    if (!this.leftView) {
      this.leftView = new StateView(this.host, "split-left");
      this.leftHead.before(this.leftView.root);
    }
    return this.leftView;
  }

  /** Show state `right` beside the live graph, or beside state `left`. */
  async set(right: string, left: string | null = null) {
    const states = await this.host.states();
    menu(this.rightPick, states, right, false);
    menu(this.leftPick, states, left, true);
    this.open = true;
    this.rightPane.hidden = this.leftHead.hidden = false;
    this.graph.classList.add("split");
    this.right.root.hidden = false;
    // the right side marks what changed since the left (the live graph, or the state shown there)
    const before = async () => (left ? (await this.host.scene(left))?.nodes ?? null : this.host.liveNodes?.() ?? null);
    await Promise.all([this.right.show(right, this.host, before), left || this.leftView ? this.left.show(left, this.host) : null]);
  }

  close() {
    this.open = false;
    this.rightPane.hidden = this.leftHead.hidden = true;
    if (this.leftView) {
      this.leftView.root.hidden = true;
      this.leftView.state = null;
    }
    this.graph.classList.remove("split");
  }

  /** Something pointed at on a side: the same element lights up on the others
   *  (fromLive: pointed at on the live display, which shows its own hover). */
  mirror(hit: Hit, fromLive: boolean) {
    if (!this.open) return;
    this.right.highlight(hit);
    if (this.leftView?.state) this.leftView.highlight(hit);
    if (!fromLive) this.live.highlight(hit);
  }
}

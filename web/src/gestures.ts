// The "Mouse and gestures" guide: every direct-manipulation element, with a
// screenshot (public/help/*.png, made by demo/gesture-shots.mjs).

export interface Gesture {
  id: string;
  title: string;
  /** what you do (keys and mouse) */
  how: string;
  /** what happens, and the Gython it writes, if any */
  what: string;
  /** screenshot in public/help/ (without extension) */
  img?: string;
  /** when the gesture is available, if not always */
  when?: string;
}

export const GESTURE_SECTIONS: { title: string; items: Gesture[] }[] = [
  {
    title: "Moving around",
    items: [
      { id: "pan", title: "Pan and zoom", how: "Drag the background · scroll or pinch · double-click the background",
        what: "Moves the view, zooms around the pointer, and fits the whole graph (View → Fit graph does too). Double-clicking a node zooms to it." },
      { id: "hover", title: "Hover for details", how: "Point at a node or edge",
        what: "Shows its fields in a tooltip and highlights it in the console output, the data table and any charts. An edge also rings its two endpoints.", img: "hover-edge" },
    ],
  },
  {
    title: "Selecting",
    items: [
      { id: "focus", title: "Focus on a neighbourhood", how: "Click a node (Select tool) · click it again or press Esc to clear",
        what: "Keeps the node and its neighbours bright, labels them, and dims everything else.", img: "focus" },
      { id: "box", title: "Box selection", how: "Shift-drag on the background · add Cmd/Ctrl to add to the selection",
        what: "Selects the nodes inside the box. The selection is the variable sel in the console (sel.color = red, showOnly(sel)).", img: "box" },
      { id: "lasso", title: "Lasso selection", how: "Alt/Option-drag on the background",
        what: "Selects the nodes inside a freehand outline.", img: "lasso" },
      { id: "toggle", title: "Add or remove one node", how: "Shift-click a node",
        what: "Adds it to the selection, or takes it out. Esc or a click on the background clears the selection." },
      { id: "output", title: "Select from the console", how: "Hover, click or right-click linked output in the console",
        what: "Hovering highlights the nodes and edges a result refers to; clicking selects them and zooms to them; right-click opens a menu (colour, size, labels, hide, assign to a variable).", img: "output" },
    ],
  },
  {
    title: "Dragging with meaning",
    items: [
      { id: "move", title: "Move nodes", how: "Drag a node · drag any node of a selection to move them all",
        what: "Moves it (or the whole selection). Each drag is one undo step, recorded as a command (v12.x = …; v12.y = …) that history() and saved logs include; Edit → Settings → Console → Show hidden commands shows them." },
      { id: "ring", title: "Reorder a circle", when: "after circleLayout()",
        how: "Drag a node around the circle",
        what: "The node stays on the ring and the others make room; dropping it runs ringMove(node, position).", img: "ring" },
      { id: "edge", title: "Draw an edge", how: "Alt/Option-drag from one node to another",
        what: "A rubber band snaps to the nearest node; releasing adds the edge with addEdge(a, b).", img: "edge" },
      { id: "scatter", title: "Edit values by position", when: "after scatterLayout(x, y)",
        how: "Drag a node in the scatter plot",
        what: "The status bar shows the values under the pointer; dropping sets both fields (when they are editable).", img: "scatter" },
      { id: "expand", title: "Expand a group", when: "after collapse(…) or collapseBy(field)",
        how: "Double-click a collapsed group (drawn with a thick border)",
        what: "Brings its members back where they were, as expand(group).", img: "expand" },
    ],
  },
  {
    title: "Editing (the Edit button)",
    items: [
      { id: "addnode", title: "Add a node", how: "Edit → Add node (N), then click empty canvas",
        what: "addNode(name, x=…, y=…), centred where you clicked and selected; it takes the look of the last node you edited (styleLike)." },
      { id: "addedge", title: "Add an edge", how: "Edit → Add edge (E), then drag from node to node, or click one then the other · hold the button or right-click it for undirected, directed or bidirected · Shift+E cycles",
        what: "addEdge(a, b), addDirectedEdge(a, b), or one each way; it takes the look of the last edge you edited." },
      { id: "erase", title: "Delete", how: "Edit → Delete (D), then click a node or edge · or select, then Delete/Backspace",
        what: "remove(…); one undo puts it back." },
      { id: "edgesel", title: "Select edges", how: "With Edit on: click an edge · Shift-click adds or removes one · a box or lasso takes the edges with both ends inside",
        what: "Selected edges are in sel, after the nodes. A drag from an edge does nothing (it pans outside Edit)." },
      { id: "props", title: "Properties", how: "Edit → Properties (P), or View → Properties panel",
        what: "The selection's fields, grouped (Look, Label, Position, Data) under plain names (hover for the Gython name); one that differs shows mixed, and a change sets it on all of them. Drag a number's name sideways, or press ↑/↓ in it, to change it. Width and height are locked together for nodes (the link button). The eyedropper beside a field copies it from the next node, edge or shape you click, showing the hovered item's value in the field first (Shift-click: keep sampling; Esc: stop)." },
      { id: "similar", title: "Select similar", how: "With Edit on: S · Select similar… in Properties · Select similar… on the right-click menu",
        what: "A dialog of the fields that tell items apart (not x, y or the name, and not a field every item shares), visual or not, such as colour or dept; tick some, give numbers a tolerance, and it selects the matching nodes or edges: select(g.nodes.where(lambda x: x.color == bob.color and …), edges=True). It can add to the selection." },
      { id: "addfield", title: "Add a field", how: "Add field… in Properties",
        what: "addNodeField(name, kind, None) (or addEdgeField), then the value you give on the selected items. Fields of your own (dept, …) are edited in Properties like the rest." },
      { id: "shapes", title: "Edit a shape", how: "With Edit on: click a shape drawn round nodes (a convex hull, or one from the Cluster tool) · Shift-click adds one · double-click (or right-click → Select its nodes) selects its nodes",
        what: "Properties shows its look (colour, kind, padding, outline, its label's text, position and background) and a change sets it on every selected shape: getConvexHull(3).shape = \"ellipse\". Delete removes it (removeConvexHull), not its nodes." },
      { id: "newcluster", title: "Make a cluster", how: "With Edit on: select nodes · Ctrl/Cmd+G (or Properties → New cluster, or right-click → New cluster)",
        what: "labelCluster(sel, 4, \"cluster\") and a live shape around cluster 4: change a node's cluster in Properties to move it in or out. With nothing selected, Properties → Show clusters… draws a shape for each group of a field, such as dept." },
      { id: "align", title: "Line up nodes", how: "With Edit on: select two or more nodes · Properties → Align… (or right-click → Align…)",
        what: "Left, centre or right edges, top, middle or bottom (alignNodes), or spread evenly across or down (distributeNodes)." },
      { id: "stamps", title: "Stamps", how: "With Edit on: right-click a node or edge → Save as stamp · Properties → Stamps: click one",
        what: "A stamp keeps an item's look (colour, shape, size, outline, label style; an edge's colour, width, line, arrowhead) as a thumbnail. Clicking it gives the selected items that look, and new nodes or edges take it until you pick \"last\". The × removes it; stamps stay in this browser." },
      { id: "rename", title: "Rename a node", how: "With Edit on: select one node · Properties → name",
        what: "renameNode(bob, \"robert\"): the variable bob becomes robert, and a label that was the name follows. A name another node or a command has is refused; undo puts it back." },
      { id: "duplicate", title: "Duplicate", how: "Ctrl/Cmd+D with Edit on · Duplicate in Properties · Duplicate on the right-click menu",
        what: "duplicate(nodes, dx, dy): copies of the nodes and the edges among them, a little down and right, selected; one undo step." },
      { id: "label", title: "Edit a label in place", how: "With Edit on: double-click a node or edge whose label shows · or select one and press F2 or Enter",
        what: "A text box over the label: Enter or clicking away sets x.label, Esc cancels." },
      { id: "editkeys", title: "Edit keys", how: "V Select · N Add node · E Add edge (Shift+E: its kind) · D Delete · B Brush · T Note · C Cluster · P Properties · S Select similar · F2 or Enter: edit the label · Cmd/Ctrl+A select all · Cmd/Ctrl+D duplicate · Cmd/Ctrl+G new cluster · Delete/Backspace remove · Esc: cancel one step · ? this card · Ctrl+` console",
        what: "On a touch screen, a long press opens the right-click menu. Letters work when the focus isn't in a text box. Edit commands run hidden in the console, like node drags (still in undo and history()). The console collapses while Edit is on." },
    ],
  },
  {
    title: "Click tools (toolbar)",
    items: [
      { id: "path", title: "Shortest path", how: "Choose Path, then click two nodes",
        what: "Colours a shortest path between them orange: shortestPath(a, b).color = orange", img: "path" },
      { id: "heat", title: "Heat map", how: "Choose Heat, then click a node",
        what: "Colours every node by its distance from that node, red (near) through violet to blue (far), grey if unreachable (heatMap(node)); the distance is stored in the hops field.", img: "heat" },
      { id: "paint", title: "Brush", how: "Edit → Brush (B), then click nodes or edges · shift-click a node paints its neighbours too · a box or lasso paints all inside",
        what: "Sets the fields ticked in the Properties panel's Brush section (colour, size, shape, outline, edge width, label colour, size and shown), one command per gesture: setStyle(items, color=…, size=…). Its eyedropper loads the Brush from a node, edge or shape. On a shape it sets the colour, outline colour and label fields." },
      { id: "hood", title: "Neighbourhood highlighter", how: "Choose Neighbourhood, then point at nodes · +/− or wheel over a node sets k (1–4) · click selects",
        what: "Fades everything except the nodes within k hops of the one under the pointer (ignoring direction) and the edges reaching them; moving off nodes restores the view. Clicking runs select(egoNetwork(node, k))." },
      { id: "lens", title: "Excentric lens", how: "Choose the Lens tool (or press L), then point at nodes · wheel resizes · Shift+wheel scrolls · click pins it",
        what: "Lists the labels of the nodes under the lens beside it, joined by lines, with a bar chart by colour. Pinned, click a label to select its node (Shift: add), click bars to filter, and Select N takes them all. Esc releases it." },
    ],
  },
  {
    title: "Panels",
    items: [
      { id: "table", title: "Data table", how: "View → Data table · click a row · double-click a cell",
        what: "Rows follow the selection both ways; double-clicking a name zooms to it; editing a cell runs v.field = value.", img: "table" },
      { id: "filter", title: "Filters", how: "View → Filter panel · drag the range handles, tick values",
        what: "Hides what doesn't match by running showOnly(…); Show all brings everything back.", img: "filter" },
      { id: "timeline", title: "Timeline", how: "View → Timeline · drag the slider or press ▶",
        what: "Shows the graph at a moment, from ranges or a numeric field such as year; Keep records the moment as showTime(…).", img: "timeline" },
      { id: "slides", title: "Presentation", how: "View → Presentation · ← → step through slides",
        what: "Add slide saves the graph and the view with a note; stepping morphs between them." },
    ],
  },
  {
    title: "Keyboard",
    items: [
      { id: "keys", title: "Shortcuts", how: "Shift+Enter run · Cmd/Ctrl+K search · F1 help · Cmd/Ctrl+Z undo (outside the code cell) · Shift+Cmd/Ctrl+Z redo · Esc interrupt or clear · Shift+Cmd/Ctrl+F find in output · ↑ on the first line: history",
        what: "Every gesture above writes Gython into the console, so it can be read, undone and run again, except selecting (box, lasso, click), turning the Lens on and off, scrubbing the timeline (Keep records the moment) and moving the History slider." },
    ],
  },
];

export const GESTURES: Gesture[] = GESTURE_SECTIONS.flatMap((s) => s.items);

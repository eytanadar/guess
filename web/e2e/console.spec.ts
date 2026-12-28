import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { boot, input, lastError, menu, run, type, setting } from "./helpers";

test("loads the sample graph and runs paper examples", async ({ page }) => {
  const errors = await boot(page);
  await expect(page.locator(".console-out")).toContainText("loaded 402 nodes, 725 edges");
  for (const cmd of ["(freq > 100).color = red", "colorize(dept)", "resize(totaldegree, 5, 25, transform='rank')",
                     "name like 'v1%'", "(v1, v2) & (jobfun == 'employee')", "center(dept == 'dept3')"]) {
    await run(page, cmd);
  }
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("hovering grouped output highlights the group and shows its annotation", async ({ page }) => {
  await boot(page);
  await run(page, "groupBy(dept)");
  await page.locator(".result .grp .grp").nth(2).hover();
  await expect(page.locator("#tip")).toContainText("dept == 'dept2'");
  await expect(page.locator("#tip")).toContainText("37 nodes");
});

test("system names are protected", async ({ page }) => {
  await boot(page);
  await run(page, "g = 5");
  expect(await lastError(page)).toContain("is the graph");
});

test("blocks, completion and doc hovers", async ({ page }) => {
  await boot(page);
  await run(page, "for n in (dept == 'dept3'):\n    n.labelvisible = true");
  expect(await lastError(page)).toBeNull();
  await type(page, "v1.jo");
  await page.keyboard.press("Tab");
  await expect(page.locator(input)).toHaveText("v1.jobfun");
  await run(page, "colorize(dept)");
  await page.locator(".cell-code .fn", { hasText: "colorize" }).last().hover();
  await expect(page.locator("#tip")).toContainText("colorize(field");
});

test("completion offers a function's keyword names and their values", async ({ page }) => {
  await boot(page);
  const list = page.locator(".cm-tooltip-autocomplete");
  await type(page, "colorize(dept, pal");
  await expect(list.locator("li").first()).toHaveText("palette=");
  await page.waitForTimeout(150);                           // the editor ignores Enter just after a list opens
  await page.keyboard.press("Enter");                       // picks palette= and opens the scales
  await expect(list).toContainText('"viridis"');
  await expect(list.locator("li").filter({ hasText: '"viridis"' }).locator(".palette-swatch")).toBeVisible();
  await page.keyboard.type('"Set');                         // the closing quote is added by the editor
  await expect(list.locator("li")).toHaveText(['"Set1"', '"Set2"', '"Set3"']);
  await list.getByText('"Set2"', { exact: true }).click();
  await expect(page.locator(input)).toHaveText('colorize(dept, palette="Set2"');   // fill() typed no ")"; no doubled quote
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type('multiEdges("');                 // a positional value
  await expect(list).toContainText('"lanes"');
  await page.keyboard.press("Escape");
  // a scale named in code gets a strip of its colors; a color keeps its square
  await run(page, 'colorize(dept, palette="Set2")\ncolorBy(freq, "white", "darkred")');
  const code = page.locator(".cell").last().locator(".cell-code");
  await expect(code.locator(".palette-swatch")).toHaveCount(1);
  await expect(code.locator(".code-swatch:not(.palette-swatch)")).toHaveCount(2);
  await page.keyboard.type("colorize(dept, palette=");
  await expect(list).toContainText('"viridis"');
});

test("# %% lines split a script into cells; a failure stops and keeps the rest", async ({ page }) => {
  await boot(page);
  await page.locator(input).click();
  await page.keyboard.insertText("# %% set\nk = 2\n# %% show\nprint(k * 21)\n# %% broken\nnope_not_defined\n# %% later\nprint(5)");
  const cells = page.locator(".cell:not(.pending)");
  const before = await cells.count();
  await page.keyboard.press("Shift+Enter");
  await expect(page.locator(".cell.pending")).toHaveCount(1);
  await expect(cells).toHaveCount(before + 2);
  await expect(cells.last().locator(".cell-out")).toHaveText("42");
  await expect(page.locator(".console-in .cm-line")).toHaveText(["nope_not_defined", "# %%", "print(5)"]);
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.insertText("print(k)\n# %%\nprint(5)");
  await page.keyboard.press("Shift+Enter");
  await expect(cells).toHaveCount(before + 4);
  await expect(cells.last().locator(".cell-out")).toHaveText("5");
});

test("cells: Enter adds a line, Shift+Enter runs, Edit and Run again reuse a cell", async ({ page }) => {
  await boot(page);
  await type(page, "k = 2");
  await page.keyboard.press("End");
  await page.keyboard.press("Enter");
  await page.keyboard.type("print(k * 21)");
  await expect(page.locator(".console-in .cm-line")).toHaveCount(2);
  const cells = page.locator(".cell");
  const before = await cells.count();
  await page.keyboard.press("Shift+Enter");
  await expect(cells).toHaveCount(before + 1);
  await expect(cells.last().locator(".cell-out")).toHaveText("42");
  await expect(page.locator(".console-in .cm-placeholder")).toBeVisible(); // cell emptied
  // pull it back, change it, run again
  await cells.last().hover();
  await cells.last().locator(".cell-more").hover();
  await cells.last().locator(".cell-edit").click();
  await expect(page.locator(".console-in .cm-line")).toHaveText(["k = 2", "print(k * 21)"]);
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type("print(k * 50)");
  await page.keyboard.press("Shift+Enter");
  await expect(cells).toHaveCount(before + 2);
  await expect(cells.last().locator(".cell-out")).toHaveText("100");
  await cells.last().hover();
  await cells.last().locator(".cell-more").hover();
  await cells.last().locator(".cell-rerun").click();
  await expect(cells).toHaveCount(before + 3);
  await expect(cells.last().locator(".cell-out")).toHaveText("100");
  // history: ↑ on the first line goes back, ↓ on the last line forward, and the
  // unsaved cell (and edits to recalled commands) survive the round trip
  const lines = page.locator(".console-in .cm-line");
  await page.locator(input).click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type("a = 1");
  await page.keyboard.press("Enter");
  await page.keyboard.type("b = 2");
  await page.keyboard.press("ArrowDown"); // last line of the present cell: nothing
  await expect(lines).toHaveText(["a = 1", "b = 2"]);
  await page.keyboard.press("ArrowUp"); // moves to line 1 within the cell
  await expect(lines).toHaveText(["a = 1", "b = 2"]);
  await page.keyboard.press("ArrowUp"); // first line: the last command
  await expect(lines).toHaveText(["print(k * 50)"]);
  await page.keyboard.press("ArrowUp");
  await expect(lines).toHaveText(["k = 2", "print(k * 21)"]);
  await page.keyboard.press("End");
  await page.keyboard.type("  # edited");
  await page.keyboard.press("ArrowDown"); // first line -> second line, still this command
  await expect(lines).toHaveText(["k = 2  # edited", "print(k * 21)"]);
  await page.keyboard.press("ArrowDown"); // last line: forward
  await expect(lines).toHaveText(["print(k * 50)"]);
  await page.keyboard.press("ArrowUp"); // back again: the edit was kept
  await expect(lines).toHaveText(["k = 2  # edited", "print(k * 21)"]);
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown"); // ... and back to the unsaved cell, intact
  await expect(lines).toHaveText(["a = 1", "b = 2"]);
  await page.keyboard.press("ArrowDown");
  await expect(lines).toHaveText(["a = 1", "b = 2"]);
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.press("Backspace");
  // an error marks the cell
  await run(page, "nosuchname");
  await expect(cells.last()).toHaveClass(/failed/);
});

test("Stop interrupts a runaway command", async ({ page }) => {
  await boot(page);
  await expect(page.locator("#stop")).toBeDisabled();     // nothing to stop yet
  await type(page, "while True: pass");
  await page.keyboard.press("Shift+Enter");
  // wait until the command is actually running (starting a run resets the interrupt flag)
  await expect(page.locator(".cell.running")).toHaveCount(1);
  await expect(page.locator("#stop")).toBeEnabled();
  // under load the first click can land before Python checks the flag: press
  // Stop until the run reports the interrupt (each press is idempotent)
  await expect(async () => {
    await page.click("#stop");
    await expect(page.locator(".console-out .error").last()).toHaveText("Interrupted", { timeout: 2000 });
  }).toPass({ timeout: 30000 });
  await expect(page.locator(".cell.running")).toHaveCount(0);
  await expect(page.locator("#stop")).toBeDisabled();
});

test("setTimeLimit stops a runaway command by itself", async ({ page }) => {
  await boot(page);
  await run(page, "setTimeLimit(1)");
  await type(page, "while True: pass");             // plain Python: only the app's timer can stop it
  await page.keyboard.press("Shift+Enter");
  await expect(page.locator(".cell.running")).toHaveCount(0, { timeout: 20000 });
  await expect(page.locator(".console-out")).toContainText("Stopped after 1 s");
  await run(page, "setTimeLimit(0)");
  await run(page, "print('free again')");
  await expect(page.locator(".cell").last()).toContainText("free again");
});

test("Files as a tree shows uploads, not the app's own datasets", async ({ page }) => {
  await boot(page);
  await run(page, 'makeFromFolder(".")');
  expect(await lastError(page)).toContain("no uploaded files yet");
  await run(page, 'makeFromFolder(".", bundled=true)\nprint("files", sum(1 for n in g.nodes if n.kind == "file") > 20)');
  await expect(page.locator(".cell").last()).toContainText("files True");
});

test("a long command description scrolls with the wheel inside its tooltip", async ({ page }) => {
  await page.setViewportSize({ width: 1200, height: 420 });
  await boot(page);
  await run(page, "f_ = sampleGraph");
  await page.locator(".cell").last().locator(".fn", { hasText: "sampleGraph" }).hover();
  const tipEl = page.locator("#tip");
  await expect(tipEl).toBeVisible();
  await expect(tipEl).toContainText("scroll for more");
  await page.mouse.wheel(0, 200);
  await expect.poll(() => tipEl.evaluate((e) => e.scrollTop)).toBeGreaterThan(0);
});

test("the cookbooks' datasets are there by name, fetched on first use", async ({ page }) => {
  await boot(page);
  const cells = page.locator(".cell");
  for (const [code, expected] of [
    ['makeFromGDF("karate.gdf")', "loaded 34 nodes, 78 edges"],          // a cookbook dataset
    ['makeFromCSV("friends.csv")', "loaded 8 nodes"],                       // a tiny one
    ['makeFromGDF("adamic-glance.gdf")', "loaded 40 nodes"],                // from gdfs/
    ['print(len(open("scandal-in-bohemia.txt").read()) > 10000)', "True"],   // any file type
  ]) {
    const n = await cells.count();
    await type(page, code);
    await page.keyboard.press("Shift+Enter");
    await expect(cells.nth(n)).toContainText(expected, { timeout: 30000 });
  }
});

test("Settings → Start fresh forgets the autosave, history and settings", async ({ page }) => {
  await boot(page);
  const cells = page.locator(".cell");
  const n = await cells.count();
  await type(page, "addNode('only_here')");
  await page.keyboard.press("Shift+Enter");
  await expect(cells).toHaveCount(n + 1);
  await page.evaluate(() => localStorage.setItem("guess.theme", "light"));
  await page.waitForTimeout(2600);                            // the autosave runs 2 s after a change
  await page.reload();
  await expect(page.locator(".console-out")).toContainText("Restored your previous session", { timeout: 60000 });
  page.once("dialog", (d) => void d.accept());
  await page.locator("#open-settings").evaluate((b: HTMLElement) => b.click());
  await page.locator(".settings-dialog #fresh-start").click();
  await page.waitForURL((u) => !u.search && !u.hash);
  await expect(page.locator(".console-out").getByText(/loaded 402/).first()).toBeVisible({ timeout: 60000 });
  await expect(page.locator(".console-out")).not.toContainText("Restored your previous session");
  expect(await page.evaluate(() => Object.keys(localStorage).filter((k) => k.startsWith("guess.")))).toEqual(
    expect.not.arrayContaining(["guess.theme", "guess.history"]));
  expect(await page.evaluate(() => localStorage.getItem("guess.theme"))).toBeNull();
});

test("the code box suggests demo() on a first visit, then commands that fit the graph", async ({ page }) => {
  await boot(page);
  const hint = page.locator(".console-in .cm-placeholder");
  await expect(hint).toHaveText("Gython — new here? try demo()");
  // a later visit: commands for this graph, in turn
  await page.reload();
  await expect(page.locator(".console-out")).toContainText(/loaded/, { timeout: 90_000 });
  await expect(hint).toHaveText(/^Gython — e\.g\. /);
  const seen = new Set<string>();
  for (let i = 0; i < 6; i++) {
    seen.add(await hint.innerText());
    await run(page, "1");
  }
  expect(seen.size).toBeGreaterThan(3);
  // another graph: suggestions use its fields (karate has club, not dept)
  await run(page, 'makeFromGDF("karate.gdf")');
  const karate: string[] = [];
  for (let i = 0; i < 12; i++) {
    karate.push(await hint.innerText());
    await run(page, "1");
  }
  expect(karate.join(" ")).not.toContain("dept");
});

test("cells fold to one line and unfold again", async ({ page }) => {
  await boot(page);
  await run(page, "dept == 'dept1'");
  const cell = page.locator(".cell").last();
  const num = cell.locator(".cell-num");
  // the number cycles: output hidden, then folded to one line, then open
  await num.click();
  await expect(cell).toHaveClass(/collapsed/);
  await expect(cell.locator(".cell-out")).toBeHidden();
  await expect(cell.locator(".cell-code")).toBeVisible();
  await num.click();
  await expect(cell).toHaveClass(/minimized/);
  await expect(cell).not.toHaveClass(/collapsed/);
  await num.click();
  await expect(cell).not.toHaveClass(/minimized/);
  await expect(cell.locator(".cell-out")).toBeVisible();
  // clicking a folded line opens it too
  await num.click();
  await num.click();
  await expect(cell).toHaveClass(/minimized/);
  await cell.locator(".cell-code").click();
  await expect(cell).not.toHaveClass(/minimized/);
  await expect(cell.locator(".cell-out")).toBeVisible();
});

test("Help → About GUESS shows the author and version 2.<build date>", async ({ page }) => {
  await boot(page);
  await menu(page, "Help", "#btn-about");
  const dlg = page.locator("#about-dialog");
  await expect(dlg).toBeVisible();
  await expect(dlg).toContainText("Eytan Adar");
  await expect(page.locator("#about-version")).toHaveText(/^2\.\d{8}$/);
  await dlg.locator("button[value=close]").click();
  await expect(dlg).toBeHidden();
});

test("the click tools are icon buttons with names for search and screen readers", async ({ page }) => {
  await boot(page);
  const tools = page.locator("header.toolbar [data-tool]");
  await expect(tools).toHaveCount(5);
  for (const name of ["Select", "Lens", "Neighborhood", "Path", "Heat"]) {
    const b = page.locator("header.toolbar").getByRole("button", { name, exact: true });
    await expect(b.locator("svg.ticon")).toHaveCount(1);
    await expect(b).toHaveAttribute("title", new RegExp(`^${name}: `));
  }
  // the quick tooltip: shown well before the browser's own (about a second)
  await page.locator("header.toolbar").getByRole("button", { name: "Heat", exact: true }).hover();
  await expect(page.locator(".fast-tip")).toBeVisible({ timeout: 600 });
  await expect(page.locator(".fast-tip")).toHaveText(/^Heat: /);
  await page.mouse.move(600, 500);
  await expect(page.locator(".fast-tip")).toBeHidden();
  // the Edit bar's tools are icons too, with names
  await page.locator("#edit-mode").click();
  for (const name of ["Add node", "Add edge", "Brush", "Note", "Cluster", "Delete"]) {
    const b = page.locator("#edit-tools").getByRole("button", { name, exact: true });
    await expect(b.locator("svg.ticon")).toHaveCount(1);
  }
  await page.locator("#edit-mode").click();
  await page.locator("header.toolbar").getByRole("button", { name: "Path", exact: true }).click();
  await expect(page.locator("button[data-tool=path]")).toHaveAttribute("aria-pressed", "true");
  await page.keyboard.press("Escape");
  await page.locator("#search").click();
  await page.keyboard.type("Tool: Heat");
  await expect(page.locator(".palette-item").first()).toContainText("Heat");
});

test("a node argument searches all the node names", async ({ page }) => {
  await boot(page);
  const code = () => page.locator(".cell").last().locator(".cell-code");
  await run(page, "heatMap(v1);");
  // Shift while hovering a node in the code: its hover line
  await code().getByText("v1").hover();
  await page.keyboard.down("Shift");
  await expect(page.locator("svg.tethers path")).toHaveCount(1);
  await page.keyboard.up("Shift");
  await expect(page.locator("svg.tethers path")).toHaveCount(0);
  await code().locator(".live-val", { hasText: "v1" }).click();
  const pop = page.locator(".live-pop");
  await expect(pop.getByRole("option", { name: "v1", exact: true })).toBeVisible();
  expect(await pop.getByRole("option").count()).toBe(31);            // the 30 best connected, and v1 itself
  await page.keyboard.type("v40");
  await expect(pop.getByRole("option")).toHaveText(["v40", "v400", "v401", "v402"]);
  await page.keyboard.press("Enter");
  await expect(code()).toHaveText("heatMap(v40);");
});

test("the last cell's values change through widgets, replacing the cell in place", async ({ page }) => {
  await boot(page);
  const cells = page.locator(".cell");
  const code = () => cells.last().locator(".cell-code");
  const pop = page.locator(".live-pop");
  // a color: a picker; the cell is undone and re-run in place
  await run(page, "(dept == 'dept4').color = red");
  const n = await cells.count();
  await code().locator(".live-val", { hasText: "red" }).click();
  await pop.locator("input[type=color]").fill("#0000ff");
  await expect(code()).toHaveText("(dept == 'dept4').color = blue");
  expect(await cells.count()).toBe(n);
  // a string compared with a field: the field's values
  await code().locator(".live-val", { hasText: "'dept4'" }).click();
  await pop.getByRole("option", { name: "'dept2'" }).click();
  await expect(code()).toHaveText("(dept == 'dept2').color = blue");
  await code().locator(".live-val", { hasText: "==" }).click();
  await expect(pop.getByRole("option")).toHaveText(["==", "!="]);    // text: no < or >
  await page.keyboard.press("Escape");
  // a number: a slider with bounds; an operator: the other comparisons
  await run(page, "(freq < 100).width = 3");
  await code().locator(".live-val", { hasText: /^3$/ }).click();
  await expect(pop.locator("input[type=range]")).toHaveAttribute("max", "20");
  await pop.locator("input[type=number]").fill("7");
  await pop.locator("input[type=number]").press("Enter");
  await expect(code()).toHaveText("(freq < 100).width = 7");
  await page.keyboard.press("Escape");
  await code().locator(".live-val", { hasText: /^<$/ }).click();
  await pop.getByRole("option", { name: "<=", exact: true }).click();
  await expect(code()).toHaveText("(freq <= 100).width = 7");
  // a command's option: its alternatives; an edge operator: the other edge kinds
  await run(page, "multiEdges(style='fan')");
  await code().locator(".live-val", { hasText: "'fan'" }).click();
  await pop.getByRole("option", { name: "'lanes'" }).click();
  await expect(code()).toHaveText("multiEdges(style='lanes')");
  await run(page, "(dept == 'dept1') <-> (dept == 'dept2')");
  await code().locator(".live-val", { hasText: "<->" }).click();
  await pop.getByRole("option", { name: "->", exact: true }).click();
  await expect(code()).toHaveText("(dept == 'dept1') -> (dept == 'dept2')");
  await run(page, "v1 ? v2");
  await code().locator(".live-val", { hasText: "?" }).click();
  await pop.getByRole("option", { name: "<-", exact: true }).click();
  await expect(code()).toHaveText("v1 <- v2");
  await run(page, "v267-v303");
  await code().locator(".live-val", { hasText: "-" }).click();
  await pop.getByRole("option", { name: "<->", exact: true }).click();
  await expect(code()).toHaveText("v267<->v303");
  expect(await lastError(page)).toBeNull();
  // one undo step per cell, whatever was changed
  await run(page, "undo()");
  await expect(cells.last()).toContainText("undid: multiEdges(style='lanes')");
  await run(page, "undo()");
  await expect(cells.last()).toContainText("undid: (freq <= 100).width = 7");
  // only the last cell is live; Settings → Console → Editable values turns it off
  await expect(page.locator(".cell.live")).toHaveCount(0);
  await run(page, "(freq > 10).width = 4");
  await expect(code().locator(".live-val")).toHaveCount(3);
  await setting(page, "Editable values", false);
  await expect(code().locator(".live-val")).toHaveCount(0);
  await run(page, "(freq > 10).width = 5");
  await expect(code().locator(".live-val")).toHaveCount(0);
  await setting(page, "Editable values", true);
  await run(page, 'similarTo(v1, method="jaccard")');              // registered in choices.py
  await code().locator(".live-val", { hasText: '"jaccard"' }).click();
  await pop.getByRole("option", { name: '"dice"' }).click();
  await expect(code()).toHaveText('similarTo(v1, method="dice")');
});

test("syntax errors say where and what, and mark the spot in the code", async ({ page }) => {
  await boot(page);
  const cells = page.locator(".cell");
  // the failed code is back in the input box, with the spot marked there
  const box = page.locator(input);
  await run(page, "colorize(dept");
  await expect(cells.last().locator(".error-summary")).toContainText("Column 9: Syntax error: this '(' after colorize is never closed: add a ')'");
  await expect(box.locator(".cm-err-at")).toHaveText("(");
  await expect(cells.last().locator(".pending-line .err-at")).toHaveText("(");
  expect(await page.evaluate(() => {                     // the caret at the '(': its column in the line
    const sel = getSelection()!, r = document.createRange();
    r.setStart(sel.anchorNode!.parentElement!.closest(".cm-line")!, 0);
    r.setEnd(sel.anchorNode!, sel.anchorOffset);
    return r.toString().length;
  })).toBe(8);
  await run(page, "x = 3\nfor n in g.nodes\n    n.size = 3");
  await expect(cells.last().locator(".error-summary")).toContainText("Line 2, column 17: Syntax error: a 'for' line must end with ':'");
  await expect(box.locator(".cm-line").nth(1)).toHaveClass(/cm-err-line/);
  await expect(box.locator(".cm-line").nth(1).locator(".err-gap")).toHaveCount(1);
  await expect(box.locator(".cm-err-at")).toHaveCount(0);       // the old mark went with the next run
  await page.locator("#console").screenshot({ path: "/private/tmp/claude-503/-Users-eadar-Documents-GitHub-guess/8a5cf0a4-a09f-45c1-a19f-da4afdadc839/scratchpad/syntax.png" });
});

test("labelFont's font name is clickable: a list of the fonts here, each in its own font", async ({ page }) => {
  await boot(page);
  await run(page, 'labelFont("Georgia")');
  const code = page.locator(".cell").last().locator(".cell-code");
  await code.locator(".live-val", { hasText: '"Georgia"' }).click();
  const serif = page.getByRole("option", { name: '"serif"', exact: true });
  await expect(serif).toHaveCSS("font-family", /^serif/);
  await expect(page.getByRole("option", { name: '"Georgia"' })).toHaveAttribute("aria-selected", "true");
  await serif.click();
  await expect(code).toHaveText('labelFont("serif")');
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.labelFont.family)).toBe("serif");
});

test("completion finds a word inside names: layout lists every layout", async ({ page }) => {
  await boot(page);
  const list = page.locator(".cm-tooltip-autocomplete");
  await type(page, "layout");
  await page.keyboard.press("Tab");
  await expect(list).toContainText("frLayout");
  await expect(list).toContainText("radialLayout");
  await expect(list.locator("li").first()).toHaveText(/^layout(Only|Sta)/);   // names starting with it come first
  await page.keyboard.press("Escape");
  // typed letter by letter: the list from "la" is asked again at "lay", so the layouts come in
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type("layo", { delay: 80 });
  await expect(list).toContainText("frLayout");
  await page.keyboard.press("Escape");
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type("trajectory");
  await page.keyboard.press("Tab");                                     // the only match replaces the word
  await expect(page.locator(input)).toHaveText("plotTrajectory");
});

test("a long cell that fails keeps its error in view; scrolled up, the console stays put", async ({ page }) => {
  await boot(page);
  const left = () => page.evaluate(() => {
    const o = document.querySelector(".console-out")!;
    return o.scrollHeight - o.scrollTop - o.clientHeight;
  });
  for (let i = 0; i < 3; i++) await run(page, "for i in range(15): print(i)");
  // the failed code goes back into the input box, which grows and shrinks the output above it
  await type(page, Array.from({ length: 40 }, (_, i) => `# line ${i}`).join("\n") + "\nnosuchCommand()");
  await page.keyboard.press("Shift+Enter");
  await expect(page.locator(".cell").last()).toHaveClass(/failed/);
  await expect.poll(left).toBeLessThan(8);
  await expect(page.locator(".cell").last().locator(".error")).toBeInViewport();
  // scrolled up to read: a smaller window (the console shrinks) leaves it where it was
  await page.evaluate(() => { document.querySelector(".console-out")!.scrollTop = 40; });
  const size = page.viewportSize()!;
  await page.setViewportSize({ width: size.width, height: size.height - 120 });
  await page.waitForTimeout(300);
  expect(await page.evaluate(() => document.querySelector(".console-out")!.scrollTop)).toBe(40);
});

test("a command that fails is undone and not kept: its error waits above the input, its code is back to fix", async ({ page }) => {
  await boot(page);
  const color = () => page.evaluate(() => [...(window as any).__guess.renderer.nodes.values()][0].c);
  const c0 = await color();
  await run(page, "k = 1");
  const numbered = page.locator(".cell:not(.pending):not(.failed-kept)");   // the failure stays, greyed and unnumbered
  const before = await numbered.count();
  await type(page, "g.nodes.color = red\nk = 5\nnosuchCommand()");
  await page.keyboard.press("Shift+Enter");
  const pending = page.locator(".cell.pending");
  await expect(pending).toHaveCount(1);
  await expect(pending.locator(".error")).toContainText("nosuchCommand");
  await expect(pending).toContainText("Nothing was changed");
  await expect(pending.locator(".cell-num")).toHaveCount(0);
  await expect(numbered).toHaveCount(before);
  await expect(page.locator(input)).toContainText("nosuchCommand()");
  // the failing line shows under the error, and the caret is on it in the code
  await expect(pending.locator(".pending-line")).toHaveText("nosuchCommand()");
  expect(await page.evaluate(() => (getSelection()!.anchorNode as Node).parentElement!.closest(".cm-line")!.textContent)).toBe("nosuchCommand()");
  expect(await color()).toBe(c0);                         // the red was undone
  // fixed and run: the error goes, the cell is numbered next in line
  await type(page, "print(k)");
  await page.keyboard.press("Shift+Enter");
  await expect(pending).toHaveCount(0);
  await expect(numbered).toHaveCount(before + 1);
  await expect(numbered.last()).toContainText("1");       // k = 5 was undone too
  await expect(numbered.last().locator(".cell-num")).toHaveText(`[${before + 1}]`);
});

test("a failed cell's panels and charts close: the user's broker program", async ({ page }) => {
  await boot(page);
  const panels = page.locator("section.panel");
  const before = await panels.count();
  await type(page, "forceAtlas2Layout()\ndept >> color\naddNodeField(\"span\", INTEGER, 0)\nfor n in g.nodes: n.span = len(set(m.dept for m in n.getNeighbors()) - {n.dept})\nspan >> size(4, 26)\nplotHistogram(constraint)\n\ndef brokers(v):\n    g.nodes.labelvisible = false\n    picked = (span >= int(v))\n    g.nodes.color = \"215,asf215,215\"\n    dept >> color\n    (span < int(v)).color = \"225,225,225\"\n    picked.labelvisible = true\n    summary.text = f\"{len(picked)} people reach {int(v)} or more other departments\"\n\nsummary, person = Label(\"\"), Label(\"click a person\")\nui.dock(Panel(\"Brokers\", Slider(0, 6, 2, label=\"other departments reached\", onChange=brokers), summary, person, position=\"bottom\"))\nbrokers(2)\ncenter(giantComponent())\n");
  await page.keyboard.press("Shift+Enter");
  await expect(page.locator(".cell.pending")).toHaveCount(1, { timeout: 60000 });
  await expect(panels).toHaveCount(before);
  await expect(page.locator(".cell.pending .error")).toContainText("asf215");
});

test("the … in a command's parentheses adds an argument at its default", async ({ page }) => {
  await boot(page);
  const code = () => page.locator(".cell").last().locator(".cell-code");
  const pop = page.locator(".live-pop");
  await expect(async () => {   // leidenClusters needs igraph, which loads in the background
    await run(page, "try:\n    import igraph\n    print('igraph', igraph.__version__)\nexcept ImportError:\n    print('still loading')");
    expect(await page.locator(".cell").last().innerText()).toContain("igraph 1.");   // the output, not the code
  }).toPass({ timeout: 60000, intervals: [1000] });
  await run(page, "leidenClusters()");
  const more = code().locator(".live-more");
  await expect(more).toHaveCount(1);
  expect(await code().evaluate((e) => (e as HTMLElement).innerText)).not.toContain("…");   // drawn by CSS, never copied
  await more.click();
  // each argument has its own widget; (+) adds it at its default
  await expect(pop.locator(".live-arg-name", { hasText: "objective" })).toBeVisible();
  await expect(pop.locator(".live-desc").first()).not.toBeEmpty();                         // its description
  await pop.getByRole("button", { name: "Add resolution" }).click();
  await expect(code()).toHaveText(/leidenClusters\(resolution=1\.0\)/);
  await expect(pop.getByRole("button", { name: "Add resolution" })).toHaveCount(0);       // once in, it can only come out
  await expect(pop.getByRole("button", { name: "Remove resolution" })).toBeVisible();
  // changing a widget writes the argument in, after the ones already there
  await pop.getByRole("button", { name: "objective", exact: true }).click();                   // the console's list, under its row
  await pop.getByRole("option", { name: '"CPM"' }).click();
  await expect(code()).toHaveText(/leidenClusters\(resolution=1\.0, objective="CPM"\)/);
  await pop.getByRole("button", { name: "objective", exact: true }).click();
  await pop.getByRole("option", { name: '"modularity"' }).click();                 // changed in place
  await expect(code()).toHaveText(/leidenClusters\(resolution=1\.0, objective="modularity"\)/);
  const iters = pop.locator(".live-args .live-arg-ctl").nth(2).locator("input[type=number]");
  await iters.fill("3");
  await iters.press("Enter");
  await expect(code()).toHaveText(/leidenClusters\(resolution=1\.0, objective="modularity", iterations=3\)/);
  await page.keyboard.press("Escape");
  // the new value is live like any other; the … still lists the rest
  await code().locator(".live-val", { hasText: "1.0" }).click();
  await expect(pop.locator("input[type=range]")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(code().locator(".live-more")).toHaveCount(1);
  // the setting hides it
  await setting(page, "Arguments left at their defaults", false);
  await expect(code().locator(".live-more")).toHaveCount(0);
  await expect(code().locator(".live-val", { hasText: "1.0" })).toHaveCount(1);
  await setting(page, "Arguments left at their defaults", true);
  await expect(code().locator(".live-more")).toHaveCount(1);
});

test("the … after >> uses the console's widgets: palette strips, a switch", async ({ page }) => {
  await boot(page);
  const code = () => page.locator(".cell").last().locator(".cell-code");
  const pop = page.locator(".live-pop");
  await run(page, "degree >> color()");
  await code().locator(".live-more").click();
  await pop.getByRole("button", { name: "palette", exact: true }).click();
  await expect(pop.locator(".live-sublist .palette-swatch").first()).toBeVisible();
  await pop.getByRole("option", { name: '"Blues"' }).click();
  await expect(code()).toHaveText('degree >> color(palette="Blues")');
  await pop.getByRole("button", { name: "legend", exact: true }).click();                         // false -> true
  await expect(code()).toHaveText('degree >> color(palette="Blues", legend=true)');
  // (−) takes one out; start= brings end= with it (one without the other is an error)
  await pop.getByRole("button", { name: "Remove palette" }).click();
  await expect(code()).toHaveText("degree >> color(legend=true)");
  await pop.getByRole("button", { name: "Add start" }).click();
  await expect(code()).toHaveText("degree >> color(legend=true, start=white, end=red)");
  await expect(pop.getByRole("button", { name: "Remove end" })).toBeVisible();
  await page.keyboard.press("Escape");
  // reopened, the panel shows what's in the call with (−)
  await code().locator(".live-more").click();
  for (const n of ["legend", "start", "end"]) await expect(pop.getByRole("button", { name: `Remove ${n}` })).toBeVisible();
  await expect(pop.getByRole("button", { name: "Add palette" })).toBeVisible();
});

test("a string with nothing to pick from opens a text box", async ({ page }) => {
  await boot(page);
  const code = () => page.locator(".cell").last().locator(".cell-code");
  const pop = page.locator(".live-pop");
  await run(page, 'louvainClusters() >> color(title="Legend")');
  await code().locator(".live-val", { hasText: '"Legend"' }).click();
  const box = pop.locator("input[type=text]");
  await expect(box).toHaveValue("Legend");
  await box.fill('Say "hi"');
  await box.press("Enter");
  await expect(code()).toHaveText(/color\(title="Say \\"hi\\""\)/);
  await expect(pop).toHaveCount(0);
});

test("part of a palette by name gets its strip", async ({ page }) => {
  await boot(page);
  await run(page, 'degree >> color(palette="plasma[0.25:0.75]")');
  const sw = page.locator(".cell").last().locator(".cell-code .palette-swatch");
  await expect(sw).toHaveCount(1);
  expect(await sw.evaluate((e) => getComputedStyle(e).getPropertyValue("--swatch"))).toContain("#7e03a8 0.0%");   // the strip starts a quarter of the way along plasma
});

test("a %md cell shows formatted text, runs nothing, and clicking it edits it", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "%md\n## Notes\nThe **hubs** are *red*.\n\n- one\n- two");
  const cell = page.locator(".cell").last();
  await expect(cell).toHaveClass(/md-cell/);
  await expect(cell.locator(".cell-code strong")).toHaveText("hubs");
  await expect(cell.locator(".cell-code li")).toHaveCount(2);
  await expect(cell.locator(".cell-code")).not.toContainText("%md");
  await expect(cell.locator(".cell-out")).toBeEmpty();
  await cell.locator(".cell-code strong").click();
  await expect(page.locator(input)).toContainText("%md");
  await expect(page.locator(input)).toContainText("The **hubs** are *red*.");
  // the ⋯ menu's Edit is reachable by keyboard too
  await cell.locator(".cell-more").focus();
  await page.keyboard.press("Tab");
  await expect(cell.locator(".cell-edit")).toBeFocused();
  // the HTML report shows it formatted too
  const dl = page.waitForEvent("download");
  await menu(page, "File", "#export-report");
  const html = readFileSync(await (await dl).path(), "utf8");
  expect(html).toContain("The <strong>hubs</strong> are <em>red</em>.");
  expect(html).not.toContain("%md");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("saveState and snapshot put pictures in the log; clicking one loads its state", async ({ page }) => {
  const errors = await boot(page);
  await run(page, "saveState('a')");
  const pics = page.locator(".console-out .inline-pictures .tile");
  await expect(pics).toHaveCount(1);
  const a = page.getByRole("button", { name: "Load state a" });
  await expect(a).toHaveCount(1);
  await expect(a.locator("figcaption")).toContainText("a");
  await expect(a.locator("img")).toHaveCount(1);                       // an image by default
  await run(page, "saveState('quiet');\nremove(dept == 'dept1')");
  await expect(pics).toHaveCount(1);                                  // `;`: no picture
  await a.click();
  await expect(page.locator(".cell").last().locator(".cell-code")).toContainText("loadState('a')");
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.nodes.size)).toBe(402);
  // saved again after a change: the older picture of 'a' goes, the new one stays
  await run(page, "remove(dept == 'dept2')\nsaveState('a')");
  await expect(page.getByRole("button", { name: "Load state a" })).toHaveCount(1);
  await expect(pics).toHaveCount(1);
  // snapshot(): a picture that loads nothing; with a name it saves the state too
  await run(page, "snapshot()\nsnapshot('b')");
  await expect(pics).toHaveCount(3);
  // live=true: pointing at a node in the picture highlights it in the graph
  await run(page, "snapshot(live=true)");
  const dot = pics.last().locator("circle").nth(10);
  const b = (await dot.boundingBox())!;
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
  await expect.poll(() => page.evaluate(() => (window as any).__guess.renderer.hl.nodes.size)).toBe(1);
  await page.mouse.move(0, 0);
  await expect(pics).toHaveCount(4);
  await expect(page.locator(".cell").last().locator(".tile.static")).toHaveCount(1);
  await page.getByRole("button", { name: "Load state b" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator(".cell").last().locator(".cell-code")).toContainText("loadState('b')");
  // `;` in a loop: none
  await run(page, "for i in range(3):\n    saveState(i);");
  await expect(pics).toHaveCount(4);
  // the HTML report has the pictures, as pictures (not buttons)
  const dl = page.waitForEvent("download");
  await menu(page, "File", "#export-report");
  const html = readFileSync(await (await dl).path(), "utf8");
  expect(html.match(/<figure class="tile/g)).toHaveLength(4);
  expect(html).toContain("data:image/png");
  expect(html).not.toContain("Load state a");
  expect(await lastError(page)).toBeNull();
  expect(errors).toEqual([]);
});

test("undoing a saveState takes its picture away; other pictures stay", async ({ page }) => {
  await boot(page);
  await run(page, "saveState('keep')");
  await run(page, "snapshot()");
  await run(page, "saveState('gone')");
  await expect(page.getByRole("button", { name: "Load state gone" })).toHaveCount(1);
  await run(page, "undo()");
  await expect(page.getByRole("button", { name: "Load state gone" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Load state keep" })).toHaveCount(1);
  await expect(page.locator(".console-out .inline-pictures .tile")).toHaveCount(2);   // keep + the unnamed snapshot
});

test("a failed cell stays, greyed and marked, after the next command; it is not exported", async ({ page }) => {
  await boot(page);
  await run(page, "louvain()");
  await expect(page.locator(".console-out .error").last()).toContainText("did you mean 'louvainClusters()'");
  await type(page, "");
  await run(page, "x = 1");
  const kept = page.locator(".cell.failed-kept");
  await expect(kept).toHaveCount(1);
  await expect(kept).toContainText("louvain()");
  await expect(kept).toContainText("not replayed");
  await kept.getByRole("button", { name: "Delete" }).click();
  await expect(kept).toHaveCount(0);
});

test("Hide folds a command (still replayed); Delete is for notes; a picture can be removed", async ({ page }) => {
  await boot(page);
  await run(page, "snapshot()");
  const pic = page.locator(".console-out .inline-pictures .tile");
  await pic.hover();
  await page.getByRole("button", { name: "Remove this picture" }).click();
  await expect(pic).toHaveCount(0);
  await run(page, "w = 2");
  const cell = page.locator(".cell").last();
  await cell.locator(".cell-head").hover();
  await cell.locator(".cell-more").hover();
  await expect(cell.locator(".cell-delete")).toHaveCount(0);
  await cell.locator(".cell-hide").click();
  await expect(cell).toHaveClass(/minimized/);
  await run(page, "%md\nA note");
  const note = page.locator(".cell.md-cell").last();
  await note.locator(".cell-head").hover();
  await note.locator(".cell-more").hover();
  await note.locator(".cell-delete").click();
  await expect(page.locator(".cell.md-cell")).toHaveCount(0);
});

test("saved states: thumbnails, rename and delete in Variables; pictures follow", async ({ page }) => {
  await boot(page);
  await run(page, "saveState('a')");
  await menu(page, "View", "#btn-vars");
  const row = page.locator(".ws-state");
  await expect(row.locator(".tile img")).toHaveCount(1);
  await row.getByRole("button", { name: "Rename…" }).click();
  await page.locator("dialog[open] input").fill("b");
  await page.keyboard.press("Enter");
  await expect(row.locator(".ws-name-text")).toHaveText("b");
  await expect(page.locator(".console-out .tile figcaption b")).toHaveText("b");
  await row.getByRole("button", { name: "Delete" }).click();
  await expect(row).toHaveCount(0);
  await expect(page.locator(".console-out .inline-pictures .tile")).toHaveCount(0);
});

test("the console's log comes back after a reload; Stop is live only while running", async ({ page }) => {
  await boot(page);
  await expect(page.locator("#stop")).toBeDisabled();
  await run(page, "%md\n# Kept note");
  await run(page, "saveState('s1')");
  await page.waitForTimeout(2500);                       // the log is saved a moment after a run
  await page.reload();
  await expect(page.locator(".console-out")).toContainText(/loaded/, { timeout: 90_000 });
  const log = page.locator(".restored-log");
  await expect(log).toContainText("Kept note");
  await expect(log.locator(".tile img")).toHaveCount(1);
});

test("an empty graph says how to fill it", async ({ page }) => {
  await boot(page);
  await run(page, "newGraph()");
  await expect(page.locator("#empty-hint")).toBeVisible();
  await run(page, 'addNode("a")');
  await expect(page.locator("#empty-hint")).toBeHidden();
});

test("View → Panels → Saved states: a browser that follows saves, renames and deletes", async ({ page }) => {
  await boot(page);
  await run(page, "saveState('one')\nfrLayout()\nsaveState('two')");
  await menu(page, "View", "Saved states");
  const panel = page.locator(".tiles-panel");
  await expect(panel.locator(".tile figcaption b")).toHaveText(["one", "two"]);
  await expect(panel.locator("header > :first-child")).toHaveClass(/panel-close/);    // close at the left
  await panel.locator(".tile", { hasText: "one" }).getByRole("button", { name: "Delete" }).click();
  await expect(panel.locator(".tile figcaption b")).toHaveText(["two"]);
  await panel.locator(".tile", { hasText: "two" }).getByRole("button", { name: "Rename…" }).click();
  await page.locator("dialog[open] input").fill("final");
  await page.keyboard.press("Enter");
  await expect(panel.locator(".tile figcaption b")).toHaveText(["final"]);
  await run(page, "saveState('three')");
  await expect(panel.locator(".tile figcaption b")).toHaveText(["final", "three"]);
});

test("holding Shift shows hover lines while they're off", async ({ page }) => {
  await boot(page);
  await run(page, "sortBy(degree)[-5:]");
  await page.locator(".cell").last().locator(".cell-out [data-id]").first().hover();
  const lines = page.locator("svg.tethers path");
  await expect(lines).toHaveCount(0);
  await page.keyboard.down("Shift");
  await expect(lines).not.toHaveCount(0);
  await page.keyboard.up("Shift");
  await expect(lines).toHaveCount(0);
});

test("the sidebar's tabs: a cookbook in Help hides under Style and is where it was on coming back", async ({ page }) => {
  await boot(page, "/app/?cookbook=organizations");
  const book = page.frameLocator("iframe.help-book");
  await book.locator("h1").first().waitFor();
  await book.locator("body").evaluate(() => scrollTo(0, 1200));
  await page.click("[data-side=style]");
  await expect(page.locator("#side-help")).toBeHidden();
  await expect(page.locator("#side-style")).toBeVisible();
  await page.click("[data-side=help]");
  await expect(page.locator("iframe.help-book")).toBeVisible();
  expect(await book.locator("body").evaluate(() => scrollY)).toBe(1200);
  await expect(book.locator("header.top")).toBeHidden();             // the site's header: already in the app
});

import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { expect, test } from "@playwright/test";
import { boot, lastError, run } from "./helpers";

// The compiled ERGM sampler (public/kernel/ergm_kernel.wasm, loaded by the worker after igraph):
// ergm's MCMC runs in it and the fit says so; R's ergm 4.12 on florentine gives edges -1.41, gwesp -0.02.
test("ergm runs its MCMC in the WebAssembly kernel", async ({ page }) => {
  await boot(page);
  await expect.poll(async () => {
    await run(page, "import guess.ergmkernel as K\nprint('kernel', K.backend() is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("kernel True");
  await run(page, "makeFromGDF('florentine.gdf')\nf = ergm('edges + gwesp(0.5)', seed=1)\nprint(f.engine, round(f.coef['edges'], 1), round(f.coef['gwesp.fixed.0.5'], 1))");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("kernel -1.5 0.0");
  // a count model (phase 3) runs there too
  await run(page, "Edge.w = 0\nfor k, e in enumerate(g.edges):\n    e.w = 1 + k % 3\n"
    + "v = ergm('sum + nonzero + transitiveweights', response='w', seed=1, maxit=3)\nprint('valued', v.engine)");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("valued kernel");
});

// SAOM ministeps run in the same kernel (docs/archive/WASM_PLAN.md's SAOM phase); Sampson's three waves
test("saom runs its ministeps in the WebAssembly kernel", async ({ page }) => {
  await boot(page);
  await expect.poll(async () => {
    await run(page, "import guess.ergmkernel as K\nprint('kernel', K.backend() is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("kernel True");
  await run(page, "makeFromGDF('sampson.gdf')\nsaveState('all')\nfor k in [1, 2, 3]:\n    loadState('all')\n"
    + "    remove(eval('like%d' % k) == false)\n    saveState('w%d' % k)\n"
    + "s = saom(outdegree + recip + transTrip + rate(inRate), waves=['w1', 'w2', 'w3'], seed=1, phase3=200)\n"
    + "print(s.engine, s.coef['recip'] > 0, 'compiled sampler' in repr(s))");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("kernel True True");
  // maximum likelihood's Metropolis-Hastings chains (saom_ml) and a continuous behaviour's SDE (sa_sde)
  await run(page, "m = saom(outdegree + recip, waves=['w1', 'w2', 'w3'], seed=1, phase3=100, method='ml')\n"
    + "Node.mood = 0.0\nfor k in [1, 2, 3]:\n    loadState('w%d' % k)\n    for i, v in enumerate(g.nodes):\n        v.mood = (i * k) % 7 / 3.0\n"
    + "    saveState('w%d' % k)\n"
    + "c = saom(outdegree + recip + Behaviour(mood, avAlt, continuous=true), waves=['w1', 'w2', 'w3'], seed=1, phase3=100)\n"
    + "print(m.engine, c.engine, m.coef['recip'] > 0)");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("kernel kernel True");
});

// ergmm's latent space sampler (py/guess/kernel/latent_kernel.c, linked into the same .wasm); R's latentnet
// gives Sampson's intercept 2.06 for euclidean(d=2, G=3) + rreceiver
test("ergmm samples its posterior in the WebAssembly kernel", async ({ page }) => {
  await boot(page);
  await expect.poll(async () => {
    await run(page, "import guess.ergmkernel as K\nprint('latent', K.latent_backend() is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("latent True");
  await run(page, "makeFromGDF('sampson.gdf')\nf = ergmm(euclidean(d=2, G=3) + rreceiver)\n"
    + "print(f.engine, round(f.coef['(Intercept)'], 1), 'compiled sampler' in repr(f))");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("kernel 2.1 True");
});

// All-sources shortest paths (py/guess/kernel/paths_kernel.c, same .wasm): the path-based fields match
// the Python code they replace
test("path fields run in the WebAssembly kernel", async ({ page }) => {
  await boot(page);
  await expect.poll(async () => {
    await run(page, "import guess.ergmkernel as K\nprint('paths', K.paths_backend() is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("paths True");
  await run(page, "from guess import analysis as A, measures as M, orastats as O\nmakeFromGDF('florentine.gdf')\n"
    + "f = lambda: [A._stress(g)[0], M._domain_prestige(g), M._proximity_prestige(g), O._rd(g, 'out'), O._rd(g, 'in'), "
    + "A._wcloseness(g), groupCentrality(g.nodes[:3])['betweenness']]\n"
    + "k = f()\npb = K.paths_backend\nK.paths_backend = lambda: None\np = f()\nK.paths_backend = pb\n"
    + "print('same', k[:5] == p[:5], max(abs(k[5][v] - p[5][v]) for v in g.nodes) < 1e-12, abs(k[6] - p[6]) < 1e-12)");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("same True True True");
});

// OpenOrd's layout (py/guess/kernel/openord_kernel.c, in the same .wasm): no DrL fallback note, nodes spread
test("openOrdLayout runs in the WebAssembly kernel", async ({ page }) => {
  await boot(page);
  await expect.poll(async () => {
    await run(page, "import guess.openord as O\nprint('openord', O.backend() is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("openord True");
  await run(page, "makeSample('karate')\nopenOrdLayout(multilevel=true)\nopenOrdLayout(seed=2)\n"
    + "xs = [n.x for n in g.nodes]\nprint('spread', max(xs) - min(xs) > 50)");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("spread True");
  await expect(page.locator(".cell").last()).not.toContainText("DrL");
});

// forceAtlasGLayout's forces (py/guess/kernel/fa2g_kernel.c, in the same .wasm): the same bytes as
// the native library for the same graph, start and seed (LinLog and the overlap pass included)
test("forceAtlasGLayout runs in the WebAssembly kernel like the native one", async ({ page }) => {
  const code = "import hashlib, numpy as np, guess.forceatlasg as F\n"
    + "n = 80\np = np.array(sorted({(min(i, j), max(i, j)) for i in range(n) for j in ((i + 1) % n, i * 7 % n) if i != j}))\n"
    + "m = 1.0 + np.bincount(p.reshape(-1), minlength=n)\nxy = np.stack([np.arange(n) % 9, np.arange(n) // 9], 1) * 3.0\n"
    + "o = dict(scaling=2.0, gravity=1.0, strong=0.0, linlog=1.0, jitter=1.0, iterations=80, dissuade=0.0)\n"
    + "a = F.force(F.backend(), n, p, np.ones(len(p)), m, xy, F._params(o), 7)\n"
    + "b = F.force(F.backend(), n, p, np.ones(len(p)), m, a, F._params(o, 40), 7, radius=np.full(n, .5))\n"
    + "print('fa2g', hashlib.sha1(b.tobytes()).hexdigest()[:16])";
  const py = join(import.meta.dirname, "..", "..", "py");
  const native = execFileSync(join(py, ".venv", "bin", "python"), ["-c", code], { cwd: py, env: { ...process.env, PYTHONPATH: py } })
    .toString().trim();
  expect(native).toMatch(/^fa2g [0-9a-f]{16}$/);
  await boot(page);
  await expect.poll(async () => {
    await run(page, "import guess.forceatlasg as F\nprint('fa2g', F.backend() is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("fa2g True");
  await run(page, code);
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText(native);
  await run(page, "makeSample('karate')\nforceAtlasGLayout(seed=2)\nxs = [n.x for n in g.nodes]\nprint('spread', max(xs) - min(xs) > 50)");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("spread True");
  await expect(page.locator(".cell").last()).not.toContainText("forceAtlas2Layout lays");
  // the time for a 6,000-node graph of 60 clusters, here and in native Python (logged; the
  // .wasm runs one thread, the native library up to 8)
  const big = "import numpy as np, os, tempfile, time\nr = np.random.default_rng(1)\n"
    + "a = np.r_[np.repeat(np.arange(6000), 3), r.integers(0, 6000, 1500)]\n"
    + "b = np.r_[np.repeat(np.arange(6000) // 100 * 100, 3) + r.integers(0, 100, 18000), r.integers(0, 6000, 1500)]\n"
    + "f = os.path.join(tempfile.mkdtemp(), 'fa2g6k.txt')\n"
    + "open(f, 'w').write(''.join(f'{x} {y}\\n' for x, y in zip(a, b) if x != y))\n"
    + "makeFromEdgeList(f)\nt = time.perf_counter()\nforceAtlasGLayout()\n"
    + "print('fa2g6k', len(g.nodes), round(time.perf_counter() - t, 2))";
  const nativeBig = execFileSync(join(py, ".venv", "bin", "python"), ["-c",
    "from guess.session import Session\nout = []\ns = Session(lambda m: out.append(m.get('text', '')) if m.get('type') == 'text' else None)\n"
    + `s.run(${JSON.stringify(big)})\nprint(''.join(out).strip())`], { cwd: py, env: { ...process.env, PYTHONPATH: py } })
    .toString().trim();
  await run(page, big);
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("fa2g6k");
  console.log(`forceAtlasGLayout, 6,000 nodes: page ${(await page.locator(".cell").last().textContent())?.match(/fa2g6k \d+ ([\d.]+)/)?.[1]} s, native ${nativeBig.match(/fa2g6k \d+ ([\d.]+)/)?.[1]} s`);
});

// the spring layouts' repulsion (fg_repulsion in the same .wasm): Barnes-Hut without a cutoff,
// an exact range search with one; the same bytes as the native library (one thread below 4,096 nodes)
test("the spring layouts' repulsion runs in the WebAssembly kernel like the native one", async ({ page }) => {
  const code = "import hashlib, numpy as np, guess.forceatlasg as F\n"
    + "P = np.random.default_rng(4).uniform(0, 400, (1000, 2))\nm = np.random.default_rng(5).uniform(1, 3, 1000)\n"
    + "out = [F.repulsion(P, 2), F.repulsion(P, 3, 100.0), F.repulsion(P, 2, mass=m), F.repulsion(P, 4, 60.0)]\n"
    + "print('rep', hashlib.sha1(b''.join(o.tobytes() for o in out)).hexdigest()[:16])";
  const py = join(import.meta.dirname, "..", "..", "py");
  const native = execFileSync(join(py, ".venv", "bin", "python"), ["-c", code], { cwd: py, env: { ...process.env, PYTHONPATH: py } })
    .toString().trim();
  expect(native).toMatch(/^rep [0-9a-f]{16}$/);
  await boot(page);
  await expect.poll(async () => {
    await run(page, "import guess.forceatlasg as F, numpy as np\nprint('bh', F.repulsion(np.eye(2), 2) is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("bh True");
  await run(page, code);
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText(native);
  await run(page, "makeBarabasiAlbert(400, 2, seed=1)\nphysicsLayout()\nxs = [n.x for n in g.nodes]\nprint('spread', max(xs) - min(xs) > 50)");
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText("spread True");
});

// Ollivier-Ricci curvature's transport problems (ot_batch in the same .wasm): exact, so the
// same numbers as the native library
test("ricci curvature's transport runs in the WebAssembly kernel like the native one", async ({ page }) => {
  const code = "makeSample('karate')\nprint('ricci', repr(round(sum(e.ricci for e in g.edges), 9)), repr(round(min(e.ricci for e in g.edges), 9)))";
  const py = join(import.meta.dirname, "..", "..", "py");
  const native = execFileSync(join(py, ".venv", "bin", "python"), ["-c",
    "from guess.session import Session\nout = []\ns = Session(lambda m: out.append(m.get('text', '')) if m.get('type') == 'text' else None)\n"
    + `s.run(${JSON.stringify(code)})\nprint(''.join(out).strip())`], { cwd: py, env: { ...process.env, PYTHONPATH: py } })
    .toString().trim().split("\n").pop() ?? "";
  expect(native).toMatch(/^ricci -?[\d.]+ -?[\d.]+$/);
  await boot(page);
  await expect.poll(async () => {
    await run(page, "import guess.netstats as N\nprint('ot', N._ot_backend() is not None)");
    return page.locator(".cell").last().textContent();
  }, { timeout: 60_000 }).toContain("ot True");
  await run(page, code);
  expect(await lastError(page)).toBeNull();
  await expect(page.locator(".cell").last()).toContainText(native);
});

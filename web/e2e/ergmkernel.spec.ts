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

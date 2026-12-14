import { test, expect } from "@playwright/test";
const OUT = "/private/tmp/claude-503/s/521932576949/scratchpad/gallery";
for (const scheme of ["dark", "light"] as const) for (const w of [320, 1440]) {
  test(`${scheme} ${w}`, async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("requestfailed", (r) => errors.push(r.url()));
    await page.emulateMedia({ colorScheme: scheme });
    await page.setViewportSize({ width: w, height: 900 });
    await page.goto("/landing/index.html");
    const cur = () => page.locator('.gallery .tab[aria-current="true"]').innerText();
    expect(await cur()).toBe("Departments");
    await page.locator(".gallery .next").click(); await page.waitForTimeout(700);
    expect(await cur()).toBe("Brokers");
    await page.locator(".gallery .tab", { hasText: "Distance" }).click(); await page.waitForTimeout(700);
    expect(await cur()).toBe("Distance");
    await page.locator(".gallery .next").click(); await page.waitForTimeout(700);
    expect(await cur()).toBe("Departments");
    await page.locator(".gallery .track").focus(); await page.keyboard.press("ArrowLeft"); await page.waitForTimeout(700);
    expect(await cur()).toBe("Distance");
    await page.locator(".gallery .prev").click(); await page.waitForTimeout(700);
    expect(await cur()).toBe("A club splits");
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    const small = await page.$$eval(".gallery button", (bs) => bs.filter((b) => b.getBoundingClientRect().height < 44 || b.getBoundingClientRect().width < 44).map((b) => b.textContent));
    console.log(scheme, w, "overflow", overflow, "small", JSON.stringify(small), "errors", JSON.stringify(errors));
    await page.locator(".gallery").screenshot({ path: `${OUT}/check-${scheme}-${w}.png` });
    expect(overflow).toBe(false); expect(errors).toEqual([]);
  });
}

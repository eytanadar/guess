// Quick tooltips for toolbar buttons: the browser's title tooltips wait about a
// second. A tip shows 250 ms after the pointer (or keyboard focus) arrives, and
// at once while moving along the bar after one has shown. Below the top bar's
// buttons, to the right of the Edit bar's. The text is the button's title,
// moved off the button when it is shown so the native tooltip stays away.

const SELECTOR = "header.toolbar button, .edit-tools > button, .edit-tools .flyout-host > button";
const DELAY = 250, WARM = 600;

export function fastTips() {
  const tip = document.createElement("div");
  tip.className = "fast-tip";
  tip.setAttribute("role", "tooltip");
  tip.hidden = true;
  document.body.append(tip);
  let timer = 0, shownAt = 0, current: HTMLElement | null = null;

  const text = (el: HTMLElement) => {
    if (el.title) {                       // titles can change (iconizeToolbar, state): take the latest
      el.dataset.tip = el.title;
      el.setAttribute("aria-description", el.title);
      el.removeAttribute("title");
    }
    return el.dataset.tip ?? "";
  };
  const show = (el: HTMLElement) => {
    const t = text(el);
    if (!t || !el.isConnected) return;
    tip.textContent = t;
    tip.hidden = false;
    const r = el.getBoundingClientRect(), side = !!el.closest(".edit-tools");
    const w = tip.offsetWidth, h = tip.offsetHeight;
    const x = side ? r.right + 8 : Math.min(Math.max(4, r.left + r.width / 2 - w / 2), innerWidth - w - 4);
    const y = side ? Math.min(Math.max(4, r.top + r.height / 2 - h / 2), innerHeight - h - 4) : r.bottom + 6;
    tip.style.left = `${x}px`;
    tip.style.top = `${y}px`;
    shownAt = performance.now();
  };
  const hide = () => {
    clearTimeout(timer);
    if (!tip.hidden) shownAt = performance.now();
    tip.hidden = true;
    current = null;
  };
  const enter = (ev: Event) => {
    const el = (ev.target as Element | null)?.closest<HTMLElement>(SELECTOR);
    if (!el || el === current) return;
    clearTimeout(timer);
    current = el;
    text(el);
    const warm = !tip.hidden || performance.now() - shownAt < WARM;
    if (warm) show(el);
    else timer = window.setTimeout(() => current === el && show(el), DELAY);
  };
  const leave = (ev: Event) => {
    const el = (ev.target as Element | null)?.closest<HTMLElement>(SELECTOR);
    const to = (ev as PointerEvent | FocusEvent).relatedTarget as Element | null;
    if (el && el === current && !el.contains(to)) hide();
  };
  document.addEventListener("pointerover", enter);
  document.addEventListener("pointerout", leave);
  document.addEventListener("focusin", enter);
  document.addEventListener("focusout", leave);
  document.addEventListener("pointerdown", hide, true);
  document.addEventListener("keydown", (ev) => ev.key === "Escape" && hide());
  window.addEventListener("blur", hide);
}

// Message bar: play, pause, scrub, speed and loop for the messages sent by
// sendMessage. The renderer keeps the clock; this only shows and steers it.
import type { Renderer } from "./renderer";

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = "") => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

export class MessageBar {
  private restart = el("button", "", "⏮");
  private play = el("button", "tl-play", "▶");
  private slider = el("input") as HTMLInputElement;
  private label = el("span", "tl-time");
  private speed = el("select");
  private loop = el("input") as HTMLInputElement;
  private close = el("button", "", "✕");
  private count = 0;
  /** closed by the user: stays closed until more messages are sent */
  private dismissed = false;

  constructor(readonly root: HTMLElement, private renderer: Renderer) {
    root.classList.add("timeline", "msgbar");
    root.setAttribute("aria-label", "Messages");
    this.restart.title = "Back to the start";
    this.play.title = "Play or pause the messages";
    this.slider.type = "range";
    this.slider.min = "0";
    this.slider.step = "0.01";
    this.slider.setAttribute("aria-label", "Message time");
    this.slider.style.flex = "1";
    for (const v of [0.25, 0.5, 1, 2, 4, 8]) {
      const o = el("option", "", `×${v}`);
      o.value = String(v);
      this.speed.append(o);
    }
    this.speed.value = "1";
    this.speed.title = "Playback speed";
    this.loop.type = "checkbox";
    const loopLabel = el("label", "", " loop");
    loopLabel.prepend(this.loop);
    this.close.title = "Hide (clearMessages() removes the messages)";
    root.append(el("span", "", "Messages"), this.restart, this.play, this.slider, this.label, this.speed, loopLabel, this.close);

    const c = renderer.msgClock;
    this.restart.addEventListener("click", () => renderer.playMessages({ t: 0 }));
    this.play.addEventListener("click", () => (c.playing ? renderer.pauseMessages() : renderer.playMessages()));
    this.slider.addEventListener("input", () => renderer.seekMessages(Number(this.slider.value)));
    this.speed.addEventListener("change", () => renderer.setMessageOptions({ speed: Number(this.speed.value) }));
    this.loop.addEventListener("change", () => renderer.setMessageOptions({ loop: this.loop.checked }));
    this.close.addEventListener("click", () => {
      this.dismissed = true;
      root.hidden = true;
    });
    renderer.onMessageClock = () => this.update();
  }

  /** Follow the renderer's clock (called as it moves). */
  update() {
    const c = this.renderer.msgClock;
    const n = this.renderer.messageCount;
    if (n > this.count) this.dismissed = false;     // more were sent: show the bar again
    this.count = n;
    this.root.hidden = n === 0 || this.dismissed;
    if (this.root.hidden) return;
    this.play.textContent = c.playing ? "⏸" : "▶";
    this.play.setAttribute("aria-pressed", String(c.playing));
    this.slider.max = String(c.end);
    this.slider.value = String(c.t);
    this.label.textContent = `t = ${c.t.toFixed(1)} / ${c.end.toFixed(1)} s`;
    if (Number(this.speed.value) !== c.speed) {
      if (![...this.speed.options].some((o) => Number(o.value) === c.speed)) {
        const o = el("option", "", `×${c.speed}`);
        o.value = String(c.speed);
        this.speed.append(o);
      }
      this.speed.value = String(c.speed);
    }
    this.loop.checked = c.loop;
  }
}

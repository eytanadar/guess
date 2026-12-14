# DESIGN.md: GUESS landing page

Direction for `web/public/landing/index.html`. It extends the app's own design
system (`web/src/style.css`), so the page looks like the product it describes.

## Aesthetic Point of View

**A GUESS session.** The page reads like the console: each feature is a numbered
cell (`[1]`, `[2]`…) with real Gython input, the real one-line output GUESS
printed, and a screenshot of what it drew. Prose sits beside the cell. This is the
ownable element; nothing else decorates the page.

## Color Tokens

Dark (default, `prefers-color-scheme: dark`) and light, both taken from the app.

| Role | Dark | Light |
|---|---|---|
| canvas | `#18181a` | `#fbfbfa` |
| surface (cells) | `#212124` | `#ffffff` |
| border | `#38383d` | `#dddcd7` |
| ink | `#e6e5e1` | `#1f1f1d` |
| muted | `#9a9993` | `#6d6c66` |
| accent (primary button, cell numbers) | `#ff4f8b` | `#d4004f` |
| on-accent | `#18181a` | `#ffffff` |
| link | `#7aa7ff` | `#1d4ed8` |
| status: private (lock note) | `#8fcf86` | `#2e7d32` |
| syntax (keyword, string, number, comment) | app `--tok-*` | app `--tok-*` |
| focus | accent | accent |

```css
/* dark */
--bg-canvas: #18181a; --bg-surface: #212124; --bg-accent: #ff4f8b;
--fg-ink: #e6e5e1; --fg-muted: #9a9993; --fg-link: #7aa7ff; --fg-ok: #8fcf86; --fg-on-accent: #18181a;
/* light */
--bg-canvas-light: #fbfbfa; --bg-surface-light: #ffffff; --bg-accent-light: #d4004f;
--fg-ink-light: #1f1f1d; --fg-muted-light: #6d6c66; --fg-link-light: #1d4ed8; --fg-ok-light: #2e7d32; --fg-on-accent-light: #ffffff;
```

One accent. No gradients, no gradient text, no glow.

## Typography

- Prose: `system-ui, -apple-system, "Segoe UI", sans-serif` (the app's).
- Code and cell output: `ui-monospace, "SF Mono", Menlo, Consolas, monospace`.
- Sizes (6): 14 (small, code), 17 (body), 20 (lede), 24 (h3), 32 (h2), 52 (h1; 36 on narrow screens).
- Weights: 400, 600, 700.
- Display tracking −0.02em, leading 1.08; body leading 1.6; measure ≤ 64ch.

## Spatial Grid

4 / 8 / 12 / 16 / 24 / 32 / 48 / 64 / 96 / 128 px.

## Surfaces and radius

- Two levels: canvas, and surface for cells. One border: 1px `border`.
- Radius: 6 (buttons, code), 10 (cells, figures).
- No backdrop blur except the sticky nav (one surface).

## Imagery

Real screenshots of GUESS only, 16:10, WebP, lazy below the fold, with intrinsic
width and height. Light and dark app screenshots both appear, as the app has both
themes.

## Icons

None, except one inline lock glyph (1.5px stroke) on the privacy note and the CSS
chevron on the Cookbooks menu.

## Density

Airy: a marketing page, one idea per section.

## Motion

One easing (`ease-out`), one duration (150ms), on `color`, `background-color` and
`border-color` only. No transforms on hover. Off under `prefers-reduced-motion`.

## Budget

One HTML file, inline CSS, under 1 KB of JS (the menu's outside-click close).
Images ≤ 150 KB each.

## Anti-Patterns

- A centred badge, H1, two buttons and a grid of identical cards.
- Gradient or gradient-clipped text, glow, blur orbs, hover lifts on content.
- Emoji or tinted icon tiles as decoration.
- Invented numbers: every count and every cell output is copied from a real GUESS run.

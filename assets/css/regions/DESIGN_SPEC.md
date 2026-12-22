# Region Theme CSS — Shared Design Spec

## Context
The base site uses `assets/css/style.css` with these :root variables:
```
--ink: #0b1526; --ink-2: #101f38; --ink-3: #1a2c4d;
--cream: #f7f5f0; --paper: #fffdf9; --line: #e4e0d6;
--text: #1c2434; --muted: #6b7280;
--accent: #ff6a1a; --accent-dark: #e05500;
--font: "Avenir Next","Segoe UI","Helvetica Neue",Arial,sans-serif;
--rad: 14px;
--shadow: 0 10px 30px rgba(11,21,38,.10);
--shadow-lift: 0 22px 48px rgba(11,21,38,.18);
```

## CSS Classes Available in region.html
```
btn btn-ghost btn-primary btn-sm card container count-line
footer-bottom grid-3 header-inner hero-badge hero-ctas hero-eyebrow
hero-figure hero-home hero-sub hero-title logo main-nav nav-toggle
product-body product-card product-cat product-desc product-grid
product-meta product-thumb section section-title site-footer site-header texture-dark
```

## Rules for All Region Theme CSS Files
1. This file loads AFTER style.css, so same-selector overrides work.
2. Override `:root` variables first, then specific class overrides.
3. Override `.texture-dark` background (the hero section background).
4. Override `.site-header`, `.site-footer`, `.hero-badge`, `.product-card`, `.product-thumb`, `.btn-primary`, `.btn-ghost`, `.section-title`, `.hero-title`, `.hero-eyebrow`, `.count-line`, `body`.
5. Add hover transitions where base lacks them.
6. Keep responsive (don't add fixed widths that break mobile).
7. Valid CSS3, self-contained, no @import.
8. Max ~200 lines.
9. Start with: `/* Yinuo Archery — {REGION} Theme: {THEME_NAME} */`
10. Do NOT use Google Fonts or external resources — use system font stacks only.

## Key Base Rules to Override (exact selectors from style.css)
```css
body { font-family: var(--font); color: var(--text); background: var(--cream); line-height: 1.65; }
.hero-home { color: #fff; overflow: hidden; }
.site-header { position: sticky; top: 0; z-index: 60; background: rgba(11,21,38,.88); backdrop-filter: blur(10px); border-bottom: 1px solid rgba(255,255,255,.08); }
.btn-primary { background: var(--accent); color: #fff; box-shadow: 0 8px 20px rgba(255,106,26,.35); }
.btn-ghost { border-color: rgba(255,255,255,.45); color: #fff; }
.product-card { display: flex; flex-direction: column; background: var(--paper); border-radius: var(--rad); overflow: hidden; box-shadow: var(--shadow); transition: transform .3s ease, box-shadow .3s ease; }
.section-title { font-size: clamp(32px,4vw,52px); font-weight: 800; letter-spacing: -.02em; line-height: 1.08; }
.hero-title { font-size: clamp(52px,7.2vw,108px); line-height: .98; font-weight: 800; letter-spacing: -.025em; margin-bottom: 26px; }
.hero-eyebrow { display: inline-flex; align-items: center; gap: 10px; font-size: 13px; font-weight: 700; letter-spacing: .28em; text-transform: uppercase; color: var(--accent); margin-bottom: 22px; }
.texture-dark { background-color: var(--ink); background-image: repeating-linear-gradient(115deg, rgba(255,255,255,.028) 0 1px, transparent 1px 9px), radial-gradient(1200px 500px at 85% -10%, rgba(255,106,26,.14), transparent 60%), radial-gradient(900px 420px at 8% 110%, rgba(26,44,77,.9), transparent 65%); }
.product-grid { grid-template-columns: repeat(3,1fr); gap: 22px; }
.site-footer { background: var(--ink); color: rgba(255,255,255,.72); padding: 64px 0 30px; }
.hero-badge { position: absolute; z-index: 2; left: 22px; bottom: 22px; background: rgba(11,21,38,.85); backdrop-filter: blur(6px); border: 1px solid rgba(255,255,255,.15); border-radius: 12px; padding: 12px 18px; font-size: 13px; color: rgba(255,255,255,.85); }
.grid-3 { display: grid; grid-template-columns: repeat(3,1fr); gap: 26px; }
.count-line { margin-top: 18px; font-size: 13.5px; letter-spacing: .16em; text-transform: uppercase; color: rgba(255,255,255,.5); }
.product-thumb { position: relative; aspect-ratio: 1/1; background: #fff; overflow: hidden; display: flex; align-items: center; justify-content: center; }
```

## Output
Write your CSS file to: `C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/foreign-site/assets/css/regions/{code}.css`
Use write_file. After writing, run `wc -l` on the file to confirm it exists and count lines.

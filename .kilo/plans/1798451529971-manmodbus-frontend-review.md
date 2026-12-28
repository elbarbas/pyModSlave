# ManModbus Front-End Review and Refactor Plan

## Scope and Context

Reviewed all files in `ManModbus/`:

- `index.html` (272 KB), `funcs.html` (148 KB), `func_descr.html` (921 KB), `exceptions.html` (538 KB), `links.html` (3.5 KB)
- `style/style.css` (296 lines, 8 KB)
- `style/*` image assets, `READ_ME/`

The manual is opened as a local `file://` page from the desktop app (`pyModSlave.py:607-617`) and packaged with PyInstaller (`pyModSlave.spec:13-15`). The refactor must work offline with no runtime server or build step, and relative resource paths must survive PyInstaller packaging.

Assumptions/decisions for this plan:

- Preserve the existing visual identity: dark textured header, light textured content column, left sidebar, centered 900 px layout.
- Keep the HTML5WebTemplates footer attribution for now (the template's `READ_ME` requests a donation to remove it); correct the placeholder text and links, and stop shipping `READ_ME/` in the application package.
- Add JavaScript only as progressive enhancement; content and navigation must work with JavaScript disabled.
- Use native HTML/CSS/JS only. No frameworks or new dependencies.

---

## Findings Summary

### Correctness

| Priority | Issue | Evidence |
| --- | --- | --- |
| P0 | Broken primary navigation link: `FUNCs DESCR` points to `page.html` | `func_descr.html:25` |
| P0 | Broken external link: `www.modbus.org` is resolved as a relative path | `links.html:47` |
| P0 | Mixed/corrupted character encoding despite `windows-1252` declaration | `func_descr.html:769` shows replacement character; `funcs.html:117` shows corrupted copyright glyph; `index.html:56` contains a curly apostrophe; `file --mime` reports mixed `us-ascii`, `iso-8859-1`, `unknown-8bit` |
| P1 | Same `<title>MODBUS_MANUAL</title>` on every page; placeholder meta description/keywords | All pages lines 5-7 |
| P1 | Navigation label typo `oVERVIEW` on most pages | `funcs.html:23`, `func_descr.html:23`, `exceptions.html:23`, `links.html:23` |
| P1 | External links open new tabs without `rel` or an accessible notice; `libmodbus` link uses `http` | `links.html:47-75` |
| P2 | PDF/OCR copy artifacts in prose | `index.html:56` ("MOD BUS"), `index.html:216` ("funct ions"), `func_descr.html:137` ("a re"), `func_descr.html:148` ("d ata"), `exceptions.html:72` ("nor mal"), `exceptions.html:82` ("response.With") |
| P2 | Footer validator links use `http` + `referer` and are meaningless for a local `file://` manual | `index.html:282-285` and equivalents |

### Semantic HTML

- All structure is `div` soup: `#main`, `#header`, `#logo`, `#menubar`, `#site_content`, `#content`, `#footer` (`index.html:11-31`, `32`, `49`, `282`). No `<header>`, `<nav>`, `<main>`, `<aside>`, `<footer>`, `<section>`, `<figure>`, or `<figcaption>` exists in any page.
- Heading hierarchy is broken:
  - Logo is an `<h1>` and has an empty `<h2><br></h2>` (`index.html:16-18`).
  - `func_descr.html` uses 18 separate `<h1>` elements for individual functions (`func_descr.html:97,133,...720`).
  - `funcs.html` jumps from `<h1>` to `<h4>` (`funcs.html:45,108`; headings at lines 48, 69, 93).
  - Sidebar uses `<h3>Menu</h3>` (`index.html:35`).
  - `links.html` has an empty `<h1><br></h1>` (`links.html:43-44`).
- Zero `<p>` tags exist in the entire manual. Prose is separated with `<br>` tags: 116 in `index.html`, 329 in `func_descr.html`, 14 in `funcs.html`, 10 in `exceptions.html`.
- Lists are fragmented: each bullet has its own `<ul>` (`index.html:72-81`, `funcs.html:50-68`, `links.html:46-76`). Pseudo-bullets use `•&nbsp;` (`index.html:166-170`).
- Inline styling and editor-generated markup:
  - Redundant `<span style="color:...">` and nested underline spans in the sidebar (`func_descr.html:39-91`).
  - 93 `style=` attributes in `func_descr.html`, including Word `mso-*` styles and hard-coded `10pt` text (`func_descr.html:741-753`).
  - Hard-coded image widths in inline styles (`index.html:88,196`, `exceptions.html:94`).
- 68 embedded images all have `alt=""` even though they are informative PDU diagrams, state diagrams, and tables (`index.html:88`, `funcs.html:104`, `exceptions.html:94`, `func_descr.html:117`).

### Accessibility

| Priority | Issue | Evidence |
| --- | --- | --- |
| P0 | `<html>` has no `lang` attribute | All pages line 2 |
| P0 | `outline: none` removes keyboard focus indicators; no `:focus-visible` styles | `style/style.css:44-47` |
| P0 | Body text `#777` on `#F0EFE2` is about 3.9:1 contrast, failing WCAG AA 4.5:1 for normal text | `style/style.css:8-11` |
| P0 | All 68 informative images have empty `alt` | See above |
| P1 | No viewport meta tag | All pages head |
| P1 | No skip link; no current-page state exposed to assistive tech (`class="selected"` only) | `index.html:24`, `style/style.css:152` |
| P1 | 12.8 px base body text (`0.80em`); fixed pixel layout; some 10 pt Word text | `style/style.css:9`; `func_descr.html:741` |
| P1 | New-tab links lack warning/`rel="noopener noreferrer"` | `links.html:47-75` |

### Mobile Responsiveness

- No viewport meta tag anywhere.
- Fixed widths and floats throughout:
  - Header fixed at 240 px; logo fixed at 825 px (`style/style.css:91-98`).
  - Menu bar fixed at 900 px (`style/style.css:125-129`).
  - Content area fixed at 854 px with 190 px floated sidebar and 595 px floated content (`style/style.css:156-190`).
  - Footer fixed at 900 px (`style/style.css:202-211`).
- Inline image widths of 579-611 px (`index.html:88,196`, `funcs.html:104,109`, `exceptions.html:94,97`) force horizontal overflow on phones.
- Navigation uses floated list items with large fixed padding (`style/style.css:131-150`); no mobile menu behavior.
- No `max-width: 100%` rule for content images.

### CSS Maintainability

- Universal reset `* { margin: 0; padding: 0; }` (`style/style.css:4-6`).
- ID-based and deeply nested selectors (`ul#menu li a`, `#logo #logo_text`, etc.) instead of reusable classes.
- Duplicated font declarations for `h1`-`h6` and `h2` (`style/style.css:20-39`).
- Floats cleared with `#site_content { overflow: hidden; }` (`style/style.css:156-161`).
- Template leftovers never used in HTML: `.search`, `#colours`, `.form_settings*` (`style/style.css:221-275`); unused images `style/search.png`, `style/graphic.png`; stray `style/Thumbs.db`.
- No CSS custom properties, breakpoints, print styles, reduced-motion handling, or focus-visible styles.
- `a, a:hover` shares `outline: none`; `a:hover` appears twice (`style/style.css:44-50`).

### Performance

- Total HTML weight is about 1.88 MB across five pages, dominated by 68 base64 data-URI images:
  - `func_descr.html`: 921 KB, 58 images.
  - `exceptions.html`: 538 KB, 2 images.
  - `index.html`: 272 KB, 6 images.
  - `funcs.html`: 148 KB, 2 images.
- Base64 adds roughly one third overhead, cannot be cached separately, blocks HTML parsing, and is re-downloaded per page. `func_descr.html` alone is nearly 1 MB.
- No `loading="lazy"`, `decoding="async"`, or intrinsic `width`/`height` attributes on images (only partially present inline), risking layout shift and slow initial render.
- Background assets could be optimized: `style/background.png` (68 KB), `style/header.jpg` (80 KB). Unused assets should be removed.
- Positive: no external web fonts, no blocking third-party requests, single small stylesheet, no JavaScript currently.

### JavaScript Functionality

- There are zero `<script>` tags in any page. The only interactivity is native anchor navigation.
- Missing enhancements: mobile navigation toggle, active sidebar/table-of-contents state, optional function-code filtering on `func_descr.html`. No framework is needed; a deferred vanilla JS file is sufficient.

---

## Prioritized Recommendations

### P0 — Fix correctness and accessibility blockers first

1. Convert every HTML file to UTF-8 and replace `<meta http-equiv="content-type" ...>` with `<meta charset="utf-8">` as the first head element. Repair corrupted characters (`©`), curly quotes, and typos during conversion.
2. Add `<html lang="en">` and `<meta name="viewport" content="width=device-width, initial-scale=1">` to all pages.
3. Fix broken links: `func_descr.html:25` (`page.html` -> `func_descr.html`) and `links.html:47` (`www.modbus.org` -> `https://www.modbus.org/`). Remove `target="_blank"`; if new tabs are kept, add `rel="noopener noreferrer"` and a visually hidden "(opens in a new tab)" note.
4. Remove `outline: none`; add `:focus-visible` styles with a high-contrast outline.
5. Raise body text contrast and size: use `#3b3b3b` or darker on `#f0efe2`, base `1rem`, line-height about `1.6`.
6. Replace all 68 empty `alt` attributes with descriptive alternatives. For complex diagrams/tables, provide a caption or a text/table equivalent. Keep decorative-only images with `alt=""` only when they are truly redundant.
7. Restore proper heading hierarchy: one `<h1>` per page, `<h2>` for sections/functions, `<h3>` for Request/Response/Error labels; stop using the logo as an `<h1>`.
8. Add a skip link and semantic landmarks (`header`, `nav`, `main`, `aside`, `footer`).

### P1 — Refactor layout and CSS for responsiveness and maintainability

1. Replace the float/fixed-width layout with a CSS grid inside a centered `min(100% - 2rem, 900px)` container; sidebar and content become single-column at `max-width: 760px`.
2. Add a mobile nav toggle that is hidden when JavaScript is unavailable; without JS the nav remains a visible stacked list.
3. Constrain all content images: `max-width: 100%; height: auto;`, remove inline width/height styles, and use HTML `width`/`height` attributes from the extracted files.
4. Replace inline spans and Word styles with semantic classes and headings.
5. Replace the 296-line stylesheet with the maintainable, responsive replacement below.
6. Normalize navigation labels and active state (`aria-current="page"` instead of `.selected`).

### P1 — Extract and optimize embedded images; update packaging

1. Decode all 68 `data:image/png;base64,...` sources into `ManModbus/images/` using stable names such as `index-01-pdu.png`, `func-descr-func01-request.png`, etc.
2. Optimize line-art PNGs (pngquant/optipng or WebP lossless if supported by target browsers); keep crisp text. Add optional responsive dimensions only if needed.
3. Add `width`, `height`, `loading="lazy"`, and `decoding="async"` to below-the-fold images; keep above-the-fold diagrams eager.
4. Update `pyModSlave.spec` and the spec template in `.kilo/skills/py-deploy/SKILL.md` to include `ManModbus/images/*` and `ManModbus/js/*`; stop shipping `ManModbus/READ_ME/*`.
5. Delete `ManModbus/style/Thumbs.db`, `style/search.png`, and `style/graphic.png` after confirming they are unused.
6. Target result: HTML pages total well under 100 KB; largest page under roughly 60 KB.

### P2 — Add progressive-enhancement JavaScript and semantic tables

1. Add `ManModbus/js/main.js` (deferred) for:
   - Mobile navigation toggle with `aria-expanded` and Escape-to-close.
   - Sidebar scrollspy updating `aria-current="location"`.
   - Optional future enhancement: a client-side filter for the 18 function sections; not required for the first pass.
2. Convert tabular images to real HTML tables where appropriate, especially the exception-code chart (`exceptions.html:94`) and supported sub-function lists (`func_descr.html:367`). Use `<table>`, `<caption>`, `<thead>`, `<th scope="col">`, and responsive `.table-wrap`.
3. Replace fragmented lists and `<br>`-separated prose with `<p>` and single `<ul>` elements. Example patterns are below.
4. Wrap diagrams in `<figure>`/`<figcaption>` where a caption adds context.

### P3 — Maintainability and optional improvements

1. Add print styles (hide chrome, show link URLs, avoid page breaks inside figures/tables) and `prefers-reduced-motion` handling.
2. Consider a small build/template step (Python script) to generate the shared header/nav/footer/sidebar across the five pages; the broken `page.html` link shows the risk of duplicated chrome. Not required for the initial refactor.
3. Consider converting remaining complex images to HTML/CSS or long descriptions if the manual must meet stricter accessibility targets.
4. Verify footer attribution/licensing with the project owner before removing the HTML5WebTemplates link.

---

## Refactored Code

### Shared Page Shell

Use this head/header/layout/footer for all five pages. Change the `<title>`, description, `aria-current`, sidebar links, and `<main>` content per page.

```html
<!DOCTYPE html>
<html lang="en" class="no-js">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Links — MODBUS Manual</title>
  <meta name="description" content="Reference links for MODBUS specifications, serial standards, and MODBUS software libraries.">
  <script>document.documentElement.classList.replace('no-js', 'js');</script>
  <link rel="stylesheet" href="style/style.css">
  <script src="js/main.js" defer></script>
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to content</a>

  <header class="site-header">
    <div class="container">
      <div class="header-top">
        <a class="brand" href="index.html">MODBUS Manual</a>
        <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="primary-menu">
          Menu
        </button>
      </div>
      <nav class="primary-nav" aria-label="Primary">
        <ul id="primary-menu" class="nav-list">
          <li><a href="index.html">Overview</a></li>
          <li><a href="funcs.html">Functions</a></li>
          <li><a href="func_descr.html">Function Details</a></li>
          <li><a href="exceptions.html">Exceptions</a></li>
          <li><a href="links.html" aria-current="page">Links</a></li>
        </ul>
      </nav>
    </div>
  </header>

  <div class="container layout">
    <aside class="sidebar">
      <p class="sidebar-title" id="toc-title">On this page</p>
      <nav aria-labelledby="toc-title">
        <ul>
          <li><a href="#links-modbus">MODBUS</a></li>
          <li><a href="#links-programs">Programs &amp; libraries</a></li>
        </ul>
      </nav>
    </aside>

    <main id="main-content" class="content" tabindex="-1">
      <!-- page content -->
    </main>
  </div>

  <footer class="site-footer">
    <p>Copyright © pyModSlave | Design from <a href="https://www.html5webtemplates.co.uk/">HTML5 Web Templates</a></p>
  </footer>
</body>
</html>
```

### Full Replacement: `ManModbus/links.html`

```html
<!DOCTYPE html>
<html lang="en" class="no-js">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Links — MODBUS Manual</title>
  <meta name="description" content="Reference links for MODBUS specifications, serial standards, and MODBUS software libraries.">
  <script>document.documentElement.classList.replace('no-js', 'js');</script>
  <link rel="stylesheet" href="style/style.css">
  <script src="js/main.js" defer></script>
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to content</a>

  <header class="site-header">
    <div class="container">
      <div class="header-top">
        <a class="brand" href="index.html">MODBUS Manual</a>
        <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="primary-menu">
          Menu
        </button>
      </div>
      <nav class="primary-nav" aria-label="Primary">
        <ul id="primary-menu" class="nav-list">
          <li><a href="index.html">Overview</a></li>
          <li><a href="funcs.html">Functions</a></li>
          <li><a href="func_descr.html">Function Details</a></li>
          <li><a href="exceptions.html">Exceptions</a></li>
          <li><a href="links.html" aria-current="page">Links</a></li>
        </ul>
      </nav>
    </div>
  </header>

  <div class="container layout">
    <aside class="sidebar">
      <p class="sidebar-title" id="toc-title">On this page</p>
      <nav aria-labelledby="toc-title">
        <ul>
          <li><a href="#links-modbus">MODBUS</a></li>
          <li><a href="#links-programs">Programs &amp; libraries</a></li>
        </ul>
      </nav>
    </aside>

    <main id="main-content" class="content" tabindex="-1">
      <h1>Links</h1>

      <section id="links-modbus" aria-labelledby="links-modbus-title">
        <h2 id="links-modbus-title">MODBUS</h2>
        <ul>
          <li><a href="https://www.modbus.org/">Modbus Organization</a></li>
          <li><a href="https://en.wikipedia.org/wiki/RS-232">RS-232</a></li>
          <li><a href="https://en.wikipedia.org/wiki/RS-485">RS-485</a></li>
          <li><a href="https://en.wikipedia.org/wiki/RS-422">RS-422</a></li>
          <li><a href="https://en.wikipedia.org/wiki/Transmission_Control_Protocol">TCP Protocol</a></li>
        </ul>
      </section>

      <section id="links-programs" aria-labelledby="links-programs-title">
        <h2 id="links-programs-title">Programs &amp; libraries</h2>
        <ul>
          <li><a href="https://sourceforge.net/projects/qmodmaster/">QModmaster</a></li>
          <li><a href="https://sourceforge.net/projects/pymodslave/">pyModSlave</a></li>
          <li><a href="https://libmodbus.org/">libmodbus C Library</a></li>
          <li><a href="https://github.com/ljean/modbus-tk">modbus-tk Python Library</a></li>
        </ul>
      </section>
    </main>
  </div>

  <footer class="site-footer">
    <p>Copyright © pyModSlave | Design from <a href="https://www.html5webtemplates.co.uk/">HTML5 Web Templates</a></p>
  </footer>
</body>
</html>
```

If external links must open in a new tab, use `target="_blank" rel="noopener noreferrer"` and add `<span class="visually-hidden"> (opens in a new tab)</span>` inside each link. Removing new-tab behavior is simpler and more accessible.

### Full Replacement: `ManModbus/style/style.css`

```css
:root {
  --bg: #f0efe2;
  --text: #3b3b3b;
  --heading: #1d1d1d;
  --link: #0b3d91;
  --focus: #0b57d0;
  --container: 900px;
  --radius: 4px;
}

*, *::before, *::after { box-sizing: border-box; }

html { height: 100%; scroll-behavior: smooth; }

body {
  margin: 0;
  min-height: 100%;
  font-family: "Trebuchet MS", "Segoe UI", Arial, sans-serif;
  font-size: 1rem;
  line-height: 1.65;
  color: var(--text);
  background: var(--bg) url(background.png) repeat;
}

h1, h2, h3, h4 {
  margin: 0 0 0.75rem;
  font-family: "Century Gothic", "Trebuchet MS", Arial, sans-serif;
  font-weight: 400;
  line-height: 1.25;
  color: var(--heading);
}
h1 { font-size: clamp(1.75rem, 4vw, 2.25rem); }
h2 { font-size: clamp(1.4rem, 3vw, 1.75rem); }
h3 { font-size: 1.2rem; }

p { margin: 0 0 1.25rem; }
ul, ol { margin: 0 0 1.25rem; padding-left: 1.5rem; }
li { margin-bottom: 0.35rem; }
img { max-width: 100%; height: auto; border: 0; }
a { color: var(--link); text-decoration: underline; text-underline-offset: 0.15em; }
a:hover { text-decoration-thickness: 2px; }
:focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; }
.site-header :focus-visible { outline-color: #ffd166; }

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
  border: 0;
}

.skip-link {
  position: absolute;
  top: -100%;
  left: 1rem;
  z-index: 100;
  padding: 0.75rem 1rem;
  background: #fff;
  color: #000;
  border: 2px solid #000;
}
.skip-link:focus { top: 1rem; }

.container { width: min(100% - 2rem, var(--container)); margin-inline: auto; }

.site-header { background: #1d1d1d url(header.jpg) repeat; color: #fff; }
.site-header .container {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 240px;
  padding-top: 1.25rem;
}
.header-top { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.brand {
  color: #fff;
  text-decoration: none;
  letter-spacing: 0.1em;
  font-family: "Century Gothic", "Trebuchet MS", Arial, sans-serif;
  font-size: clamp(2rem, 6vw, 3rem);
  line-height: 1.1;
}
.brand:hover { text-decoration: none; }
.nav-toggle { display: none; }

.primary-nav { background: url(transparent_light.png) repeat; }
.nav-list { display: flex; flex-wrap: wrap; margin: 0; padding: 0; list-style: none; }
.nav-list a {
  display: block;
  padding: 1.75rem 1.6rem 0.75rem;
  color: #000;
  text-decoration: none;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  font-size: 0.95rem;
}
.nav-list a:hover, .nav-list a[aria-current="page"] {
  color: #fff;
  background: url(transparent.png) repeat;
}

.layout {
  display: grid;
  grid-template-columns: 200px minmax(0, 1fr);
  gap: 2rem;
  margin-top: 1.25rem;
  padding: 1.5rem;
  background: url(transparent_light.png) repeat;
}
.sidebar { min-width: 0; }
.sidebar-title {
  margin: 0 0 0.75rem;
  font-family: "Century Gothic", "Trebuchet MS", Arial, sans-serif;
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--heading);
}
.sidebar ul { margin: 0; padding: 0; list-style: none; }
.sidebar li { margin-bottom: 0.5rem; }
.sidebar a {
  display: block;
  padding: 0.15rem 0 0.15rem 2rem;
  background: url(link.png) no-repeat left center;
  font-size: 0.95rem;
}
.sidebar a[aria-current="location"] {
  color: var(--heading);
  font-weight: 700;
  text-decoration: none;
}

.content { min-width: 0; }
.content ul { list-style: none; padding-left: 0; }
.content ul li { padding-left: 1.5rem; background: url(bullet.png) no-repeat 0 0.45em; }
.content ul ul { margin-top: 0.35rem; padding-left: 1rem; }
.content figure { margin: 1.25rem 0 1.5rem; }
.content figure img { display: block; margin: 0 0 0.5rem; }
.content figcaption { color: #4b4b4b; font-size: 0.9rem; }
.content h2, .content h3 { scroll-margin-top: 1rem; }

.table-wrap { overflow-x: auto; margin: 1rem 0 1.5rem; }
table { width: 100%; border-collapse: collapse; background: var(--bg); }
caption { caption-side: top; padding: 0.5rem 0; text-align: left; font-weight: 700; color: var(--heading); }
th, td { padding: 0.6rem 0.75rem; text-align: left; vertical-align: top; border-bottom: 1px solid #d9d5cf; }
thead th { background: #3b3b3b; color: #fff; }

.site-footer {
  width: min(100% - 2rem, var(--container));
  margin: 0 auto;
  padding: 1.5rem 0 0.75rem;
  background: url(transparent_light.png) repeat;
  text-align: center;
  font-size: 0.85rem;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #000;
}
.site-footer p { margin: 0; }
.site-footer a { color: #000; text-decoration: none; }
.site-footer a:hover { text-decoration: underline; }

@media (max-width: 760px) {
  .site-header .container { min-height: 0; padding: 1rem; gap: 0.75rem; }
  .header-top { align-items: flex-start; }
  .brand { font-size: 1.75rem; letter-spacing: 0.06em; }
  .js .nav-toggle {
    display: inline-flex;
    align-items: center;
    min-height: 2.75rem;
    padding: 0.5rem 0.9rem;
    border: 2px solid #fff;
    border-radius: var(--radius);
    background: transparent;
    color: #fff;
    font: inherit;
    cursor: pointer;
  }
  .js .nav-list { display: none; flex-direction: column; background: rgba(255, 255, 255, 0.92); }
  .js .nav-list.is-open { display: flex; }
  .nav-list a { padding: 0.75rem 1rem; }
  .layout {
    grid-template-columns: minmax(0, 1fr);
    gap: 1.25rem;
    margin-top: 0;
    padding: 1rem;
  }
  .sidebar { padding-bottom: 1rem; border-bottom: 1px solid #d9d5cf; }
  .content ul li { background-position: 0 0.4em; }
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
}

@media print {
  body { background: #fff; color: #000; font-size: 11pt; }
  .site-header, .sidebar, .site-footer, .skip-link, .nav-toggle { display: none !important; }
  .layout { display: block; width: auto; margin: 0; padding: 0; background: none; }
  .content a[href^="http"]::after { content: " (" attr(href) ")"; }
  img, figure, table { break-inside: avoid; }
}
```

### Full Replacement: `ManModbus/js/main.js`

```js
const navToggle = document.querySelector('.nav-toggle');
const navList = document.getElementById('primary-menu');

if (navToggle && navList) {
  const setExpanded = (expanded) => {
    navToggle.setAttribute('aria-expanded', String(expanded));
    navList.classList.toggle('is-open', expanded);
  };

  navToggle.addEventListener('click', () => {
    setExpanded(navToggle.getAttribute('aria-expanded') !== 'true');
  });

  navList.addEventListener('click', (event) => {
    if (event.target.closest('a')) setExpanded(false);
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && navToggle.getAttribute('aria-expanded') === 'true') {
      setExpanded(false);
      navToggle.focus();
    }
  });

  const desktop = window.matchMedia('(min-width: 761px)');
  desktop.addEventListener('change', (event) => {
    if (event.matches) setExpanded(false);
  });
}

if ('IntersectionObserver' in window) {
  const links = [...document.querySelectorAll('.sidebar a[href^="#"]')];
  const targets = links
    .map((link) => document.querySelector(link.getAttribute('href')))
    .filter(Boolean);

  if (targets.length) {
    const setCurrent = (id) => {
      links.forEach((link) => {
        if (link.getAttribute('href') === `#${id}`) {
          link.setAttribute('aria-current', 'location');
        } else {
          link.removeAttribute('aria-current');
        }
      });
    };

    setCurrent(targets[0].id);

    const observer = new IntersectionObserver((entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      if (visible.length) setCurrent(visible[0].target.id);
    }, { rootMargin: '-20% 0px -65% 0px', threshold: 0 });

    targets.forEach((target) => observer.observe(target));
  }
}
```

`main.js` is about 2 KB and must work from `file://` with no dependencies. The tiny inline head script switches `no-js` to `js` so the toggle only hides the menu when JavaScript is available.

### Content Conversion Patterns

Replace prose separated by `<br>` and fragmented one-item lists with paragraphs and a single list (example from `index.html:52-81`):

```html
<p>It is currently implemented using:</p>
<ul>
  <li>TCP/IP over Ethernet</li>
  <li>Asynchronous serial transmission over a variety of media (wire: EIA/TIA-232-E, EIA-422, EIA/TIA-485-A; fiber, radio, etc.)</li>
  <li>MODBUS PLUS, a high-speed token-passing network</li>
</ul>
```

Replace function pages (`func_descr.html`) with one section per function, one `<h2>` per function, and headings for Request/Response/Error:

```html
<section id="func-01" aria-labelledby="func-01-title">
  <h2 id="func-01-title">01 (0x01) Read Coils</h2>
  <p>This function code is used to read from 1 to 2000 contiguous status of coils in a remote device. The request PDU specifies the starting address and the quantity of coils.</p>

  <h3>Request</h3>
  <figure>
    <img src="images/func-descr-func01-request.png"
         width="546" height="49"
         alt="Read Coils request PDU: function code 0x01, starting address, and quantity of coils."
         loading="lazy" decoding="async">
    <figcaption>Read Coils request PDU.</figcaption>
  </figure>

  <h3>Response</h3>
  <figure>
    <img src="images/func-descr-func01-response.png"
         width="545" height="54"
         alt="Read Coils response PDU: function code 0x01, byte count, and coil status bytes."
         loading="lazy" decoding="async">
  </figure>

  <h3>Error</h3>
  <figure>
    <img src="images/func-descr-func01-error.png"
         width="544" height="41"
         alt="Read Coils exception response: function code 0x81 and exception code."
         loading="lazy" decoding="async">
  </figure>

  <p>N = quantity of outputs / 8; if the remainder is not 0, N = N + 1.</p>
</section>
```

Use actual intrinsic dimensions from the extracted image files in `width` and `height`. Write alt text from the diagram content and surrounding context; do not leave informative diagrams with `alt=""`.

For the exception-code chart (`exceptions.html:94`), convert the tabular image into semantic HTML:

```html
<div class="table-wrap">
  <table>
    <caption>MODBUS exception codes</caption>
    <thead>
      <tr>
        <th scope="col">Code</th>
        <th scope="col">Name</th>
        <th scope="col">Meaning</th>
      </tr>
    </thead>
    <tbody>
      <!-- Transcribe rows from the existing chart image. -->
    </tbody>
  </table>
</div>
```

Each content page should have a unique `<title>` and description:

- `index.html`: `MODBUS Overview — MODBUS Manual`
- `funcs.html`: `MODBUS Function Code Categories — MODBUS Manual`
- `func_descr.html`: `MODBUS Function Codes — MODBUS Manual`
- `exceptions.html`: `MODBUS Exceptions — MODBUS Manual`
- `links.html`: `Links — MODBUS Manual`

---

## Files and Assets to Add, Change, or Remove

**Add**

- `ManModbus/js/main.js` — progressive-enhancement navigation and scrollspy.
- `ManModbus/images/` — 68 extracted and optimized diagram images with stable descriptive filenames.

**Replace**

- `ManModbus/style/style.css` — responsive, accessible, maintainable stylesheet.
- All five `ManModbus/*.html` files — semantic structure, UTF-8, unique metadata, extracted image paths.

**Update**

- `pyModSlave.spec` (and `.kilo/skills/py-deploy/SKILL.md` spec template):
  - Add `('ManModbus/images/*', 'ManModbus/images')`.
  - Add `('ManModbus/js/*', 'ManModbus/js')`.
  - Remove `('ManModbus/READ_ME/*', 'ManModbus/READ_ME')` from packaging.
- `ManModbus/READ_ME/` — do not ship in the packaged app; keep only if licensing/attribution requires it in the repository.

**Remove**

- `ManModbus/style/Thumbs.db`.
- `ManModbus/style/search.png` and `ManModbus/style/graphic.png` (unreferenced).

No new fonts, CSS frameworks, or JavaScript libraries are needed.

---

## Implementation Checklist

1. Convert HTML files to UTF-8, normalize line endings, repair `©` and curly quotes, and replace old charset meta tags.
2. Extract all 68 base64 images to `images/`, optimize them, and record intrinsic dimensions. Add descriptive `alt` text for each; convert tabular diagrams to HTML tables where practical.
3. Apply the shared shell to every page: `lang`, viewport, skip link, header/nav, aside/nav, main, footer, unique title/description.
4. Fix all link errors (`page.html`, `www.modbus.org`, `http` libmodbus) and normalize nav labels/current-page state.
5. Refactor prose and lists in `index.html`, `funcs.html`, `exceptions.html`, and `func_descr.html`: `<p>`, single `<ul>` per list, `<br>` removal, one `<h1>`, `<h2>` sections/functions, `<h3>` Request/Response/Error, `<figure>`/`<figcaption>`, no inline styles or Word `mso-*` markup.
6. Replace CSS with the new stylesheet; verify desktop layout still resembles the original and mobile becomes single-column.
7. Add `js/main.js` and the `no-js`/`js` switch; verify navigation and TOC work with JS disabled.
8. Clean up unused assets and update PyInstaller spec plus deploy skill template.
9. Run validation:
   - Open every page via `file://` and via the packaged app.
   - Check 320 px, 375 px, 768 px, and 1280 px viewport widths for horizontal overflow.
   - Keyboard-only check: skip link, focus visibility, nav toggle with Enter/Space/Escape, anchor links.
   - Automated accessibility check (axe/Lighthouse or equivalent) and HTML validation.
   - Confirm no `data:image` remains in HTML, all images load, no broken internal anchors or links, all files are UTF-8, and page weight is reduced.

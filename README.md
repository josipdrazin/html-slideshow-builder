# Portable HTML Slideshow Builder

A lightweight, single-file presentation engine written in Python that compiles images, live source code, and notes from a simple `slides.json` manifest into a self-contained `presentation.html`—plus optional exports to **single-page HTML articles**, **vector PDFs**, and **PowerPoint (`.pptx`) decks**.

Built for **schools, programming lessons, and offline technical walkthroughs**—zero web servers, zero Node.js toolchains, and a visual, language-independent symbolic syntax (`/ | : :: , - %`) that anyone can learn in minutes.

---
[![Offline documentation viewer - Notepad++ plugin](https://img.youtube.com/vi/nJzp9j0UB64/maxresdefault.jpg)](https://youtu.be/nJzp9j0UB64)
---

## Key Features

* **100% Portable Single-File Output:** Crops, converts to WebP, and embeds images directly as Base64 data URIs (and SVGs as compact UTF-8 data URIs)—share `presentation.html` on a USB drive, school LMS, or offline PC with zero broken links.
* **Multi-Format Exports (`--article`, `--pdf`, `--pptx`):** Compile the same `slides.json` into a printable single-page HTML article with a Table of Contents, a paginated vector PDF via Edge/Chrome, or a 16:9 PowerPoint deck (both native editable slides and retina snapshot slides).
* **Symbolic 2D Grid DSL (`|` & `/`):** Arrange images, code blocks, and text into nested bento layouts without touching CSS.
* **Live Code Extraction & Syntax Highlighting:** Pull specific line ranges or `#region` tags straight from real source files (`codeFile` + `codeLines`) with built-in zero-dependency syntax highlighting (comments, strings, keywords, numbers) and one-click **Copy** buttons.
* **Build-Time Image Cropping:** Focus on specific UI menus or dialogs (`15% 0% 60% 25%`) while clicking any image opens the full uncropped view in a native `<dialog>` lightbox.
* **Interactive Zoom & Pan:** Enable scroll-wheel zoom and drag-to-pan (`"zoom": true`) on diagrams and dense screenshots.
* **Live Watch Mode (`--watch`):** Automatically rebuilds `presentation.html` (and any enabled exports) whenever you save `slides.json`, source code files, or images.
* **Custom Backgrounds & Ambient Overlays:** Set any CSS `"background"` and optionally enable built-in `"ambient"` particle overlays (`"snow"`, `"leaves"`, `"starfield"`, `"confetti"`, or your own `.html` snippet).
* **Web Audio Visualizer (`🎵`):** Real-time frequency spectrum bars and bass-reactive slide bounce powered by the browser's Web Audio API—supports a built-in `"synth"` preset, multi-track inline JSON synthesis (`JsonSynth`), RTTTL ringtone strings, embedded audio files (`.mp3`, `.wav`, `.ogg`), or live microphone input.
* **Library-Agnostic Plugin Hooks:** Drop in Mermaid, Chart.js, KaTeX, or custom stylesheets via `"scripts"` and `"onRender"` without modifying the compiler.

---

## Project Structure

```text
html-slideshow-builder/
├── html_slideshow_builder/
│   ├── __init__.py         # Package exports & version (0.3.0)
│   ├── __main__.py         # CLI entry point & `--watch` loop (`python -m html_slideshow_builder`)
│   ├── dsl.py              # Symbolic 2D grid, line-range, crop parser & code extractor
│   ├── presets.py          # Built-in ambient overlays (snow, leaves, starfield, confetti)
│   ├── builder.py          # Core HTML slideshow compiler, WebP pipeline & syntax highlighter
│   ├── exporter.py         # Article HTML, PDF (Edge/Chrome) & PowerPoint (editable/snapshot) exporters
│   └── template.html       # Self-contained HTML/CSS/JS player & Web Audio visualizer
├── make_html_slideshow.py  # Convenience CLI wrapper
├── pyproject.toml          # Package metadata, optional export extras & `html-slideshow` CLI
├── examples/               # Ready-to-run starter deck
├── LICENSE                 # MIT License
└── README.md
```

---

## Quick Start

### 1. Installation
Requires **Python 3.10+**. Clone the repository and install it in editable mode (which installs **Pillow** automatically and registers the `html-slideshow` command):

```bash
git clone https://github.com/josipdrazin/html-slideshow-builder.git
cd html-slideshow-builder
pip install -e .

# Optional: include PowerPoint (.pptx) & snapshot PDF rasterization dependencies:
pip install -e ".[export]"
```

*(Alternatively, if you prefer running directly without installing the package, install Pillow via `pip install pillow` and run `python make_html_slideshow.py`.)*

### 2. Generate, Watch & Export Your Deck
Point the CLI at any folder containing images (`.png`, `.jpg`, `.webp`, `.svg`, `.gif`):

```bash
html-slideshow ./examples --grid

# Auto-rebuild whenever slides.json, images, or code files change:
html-slideshow ./examples --grid --watch

# Export alongside presentation.html (Article HTML, Vector PDF, or PowerPoint):
html-slideshow ./examples --grid --article
html-slideshow ./examples --grid --pdf --pdf-mode slides
html-slideshow ./examples --grid --pptx --pptx-mode editable

# Or run via Python module / wrapper script:
python -m html_slideshow_builder ./examples --grid
python make_html_slideshow.py ./examples --grid
```

* If `slides.json` does not exist yet, the script automatically generates a starter `slides.json` from your images (and any matching `.txt` sidecar notes).
* Edit `slides.json` to customize layouts, code snippets, crops, and animations, then re-run (or use `--watch`) to rebuild `presentation.html`.

### CLI Flags

| Flag | Description |
| :--- | :--- |
| `target` | Path to the folder containing `slides.json` and images (defaults to `.`) |
| `-o`, `--output` | Output HTML filename (default: `presentation.html`) |
| `--grid` | Enables the **Grid (`G`)** thumbnail overview button |
| `--review` | Prepends source filenames (`[Slide_01.png]`) to slide titles while sorting/organizing |
| `-t`, `--template` | Custom HTML template filename or path |
| `-w`, `--watch` | Watch target folder for file changes and rebuild automatically |
| `--article [FILE]` | Also build a single-page article HTML (default: `<output>-article.html`) |
| `--pdf [FILE]` | Also build a PDF via system Edge/Chrome (default: `<output>-<mode>.pdf`) |
| `--pdf-mode` | PDF layout mode: `article` (A4 portrait with TOC, default) or `slides` (1280×720 paginated) |
| `--pptx [FILE]` | Also build a 16:9 PowerPoint deck (default: `<output>-<mode>.pptx`) |
| `--pptx-mode` | PPTX mode: `editable` (native shapes, syntax-highlighted code & nav buttons) or `snapshot` (high-DPI rasterized slides) |

---

## Symbolic Layout & Syntax Cheat Sheet

The JSON DSL uses universal symbols so layouts, proportions, line ranges, and crops are easy to read in any language:

| Symbol | Meaning | Example |
| :---: | :--- | :--- |
| **`\|`** | Split horizontally into **columns** | `"code \| img"` |
| **`/`** | Stack vertically into **rows** | `"text / img"` |
| **`(...)`** | Group nested 2D layouts | `"code \| (img / (img \| img))"` |
| **`:n`** | Column **width** weight | `"code:35 \| img:65"` |
| **`::n`** / **`::auto`** | Row **height** weight or shrink-to-fit | `"text::auto / img"` |
| **`,`** & **`-`** | Include/exclude **source code lines** | `"108-141, -139"` |
| **`#region`** | Extract named **region block** (`codeRegion`) | `"codeRegion": "my_block"` |
| **`x% y% w% h%`** | Crop rectangle (`left top width height`) | `"15% 0% 60% 25%"` |

---

## `slides.json` Reference

### Root Configuration
Wrap your slides in a root object to configure global options, backgrounds, ambient effects, audio visualization, and external libraries:

```json
{
  "grid": true,
  "background": "#0b0d14",
  "ambient": "starfield",
  "audio": "synth",
  "anim": "fade:step:reveal=100",
  "scripts": ["mermaid.min.js", "mermaid-dark.css"],
  "initScript": "mermaid.initialize({ startOnLoad: false, theme: 'dark' });",
  "slides": [
    ...
  ]
}
```

#### Background, Ambient & Audio Options
* **`"background"`:** Any valid CSS `background` value (default: `"#111111"`), such as a hex color (`"#0b0d14"`), gradient (`"linear-gradient(135deg, #0f172a, #1e293b)"`), or CSS `url(...)`.
* **`"ambient"`:** Optional decorative overlay rendered behind/around the stage:
  * `"starfield"` — Subtle twinkling night-sky stars across the background.
  * `"snow"` — Falling snowflakes with an animated Santa squirrel perched on the top-left corner of the slide frame.
  * `"leaves"` — Gently drifting autumn leaves across the viewport.
  * `"confetti"` — Falling colorful confetti ribbons for celebration or closing slides.
  * `"custom.html"` — Path to a local `.html` snippet inside the presentation folder, or raw inline HTML/CSS/JS.
* **`"audio"`:** Configures the **`🎵`** audio visualizer button in the bottom toolbar (renders live frequency bars and bounces the active slide card to bass frequencies):
  * `"synth"` — Built-in zero-dependency Web Audio synthesizer (looping bassline + arpeggio, zero external files).
  * `"track.mp3"` — Path to a local audio file (`.mp3`, `.wav`, `.ogg`) embedded as a Base64 data URI, or an audio URL.
  * *(Omitted / `""`)* — Captures live microphone audio when **`🎵`** is clicked.

---

### Slide Patterns

#### 1. Side-by-Side Code & Screenshot (`code | img`)
Code panes automatically highlight comments, strings, keywords, and numbers while preserving raw text for the **Copy** button:

```json
{
  "type": "split",
  "variant": "code:40 | img:60",
  "title": "1. Registering a Tool",
  "note": "Save this starter wrapper inside your tools folder.",
  "src": ["Slide_04.png"],
  "codeTitle": "DocsViewer.js",
  "code": "UserJN.registerTool('docs', function() {\n\tDocsViewer.toggleViewer();\n});"
}
```

#### 2. Live Code Extraction + Cropped UI Focus
Extract specific lines from a real file (excluding debug lines with `-`) and crop the screenshot to the active menu:

```json
{
  "type": "split",
  "variant": "code | (img / text::auto)",
  "title": "2. Menu Entry & Execution",
  "codeTitle": "DocsViewer.js",
  "codeFile": "../../tools/DocsViewer.js",
  "codeLines": "10-25, 204-241, -239",
  "src": ["Slide_06.png"],
  "crop": ["15% 0% 60% 25%"],
  "body": ["<p>Click <strong>DocsViewer</strong> under User Tools to launch the panel.</p>"]
}
```

#### 3. Asymmetric 2D Bento Grid
```json
{
  "type": "split",
  "variant": "code | ((img / (img | img)) | img)",
  "title": "3. Multi-View Overview",
  "codeTitle": "config.json",
  "codeFile": "config.json",
  "src": ["main.png", "sub1.png", "sub2.png", "result.png"]
}
```

#### 4. Using External Libraries (e.g., Mermaid Diagrams)
Any `.js` or `.css` file listed in `"scripts"` is bundled automatically, and `"onRender"` runs after each slide mounts:

```json
{
  "type": "split",
  "variant": "text",
  "zoom": true,
  "title": "4. System Architecture",
  "onRender": "mermaid.run({ nodes: container.querySelectorAll('.mermaid') });",
  "body": [
    "<div class='mermaid'>\nflowchart LR\n    A[Input] --> B[Compiler] --> C[presentation.html]\n</div>"
  ]
}
```

#### 5. This also works
```
{
      "type": "split",
      "variant": "(text:75 | text | text | img)::20 / (text | text | text)::80 / (text | text | text | text)::10",
      "title": "2. Symbolic 2D Layout DSL",
      "note": "<p style=\"white-space: pre-wrap; text-wrap: wrap; overflow-wrap: break-word; word-break: break-word; overflow: hidden;\">Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.</p>",
      "src": ["white-background-image.png"],
      "body": [
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>",
		"<div style='width:100px;height;100%;background-color:blue;'>div</div>"
      ]
    }
```
---

## Animations (`"anim"`)

Set `"anim"` globally at the root or per-slide:

| Value | Effect |
| :--- | :--- |
| `"fade"` / `"slide-up"` / `"slide-left"` / `"zoom-in"` | Animates the entire slide entrance |
| `"<effect>:stagger"` | Cascades panes in automatically (`130ms` apart) |
| `"<effect>:step"` | Reveals one pane per **Next / Space** keypress |
| `"<effect>:step:reveal=800"` | Automatically steps through panes every `800ms` |
| `"none"` | Disables animation for that slide |

---

## Keyboard Shortcuts

| Key | Action |
| :--- | :--- |
| `Right Arrow` / `Space` / `PageDown` | Next step or slide |
| `Left Arrow` / `PageUp` | Previous slide |
| `Click Image` | Open full uncropped image in `<dialog>` lightbox |
| `Scroll` / `Drag` | Zoom and pan (on `"zoom": true` slides) |
| `0` / `Double-Click` / `Esc` | Reset zoom or close lightbox / grid |
| `N` | Toggle slide notes / subtitle |
| `G` | Toggle thumbnail grid overview |
| `F` | Toggle fullscreen mode |
| 🎵 Button | Toggle Web Audio spectrum visualizer & bass slide bounce |

---

## Support
If my works helped you in any way, you can [support the project via Revolut](https://revolut.me/josipdrazin).

---

## License

Released under the **MIT License** — see [`LICENSE`](LICENSE) for details.

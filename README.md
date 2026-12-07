# Portable HTML Slideshow Builder

A lightweight, single-file presentation engine written in Python that compiles images, live source code, and notes from a simple `slides.json` manifest into a self-contained `presentation.html`.

Built for **schools, programming lessons, and offline technical walkthroughs**—zero web servers, zero Node.js toolchains, and a visual, language-independent symbolic syntax (`/ | : :: , - %`) that anyone can learn in minutes.

---

## Key Features

* **100% Portable Single-File Output:** Crops, converts to WebP, and embeds images directly as Base64 data URIs—share `presentation.html` on a USB drive, school LMS, or offline PC with zero broken links.
* **Symbolic 2D Grid DSL (`|` & `/`):** Arrange images, code blocks, and text into nested bento layouts without touching CSS.
* **Live Code Extraction:** Pull specific line ranges or `#region` tags straight from real source files (`codeFile` + `codeLines`) with one-click **Copy** buttons on every code pane.
* **Build-Time Image Cropping:** Focus on specific UI menus or dialogs (`15% 0% 60% 25%`) while clicking any image opens the full uncropped view in a native `<dialog>` lightbox.
* **Interactive Zoom & Pan:** Enable scroll-wheel zoom and drag-to-pan (`"zoom": true`) on diagrams and dense screenshots.
* **Library-Agnostic Plugin Hooks:** Drop in Mermaid, Chart.js, KaTeX, or custom stylesheets via `"scripts"` and `"onRender"` without modifying the compiler.

---

## Quick Start

### 1. Requirements
* **Python 3.10+**
* **Pillow** (for build-time cropping & WebP optimization):
  ```bash
  pip install pillow
  ```

### 2. Generate Your First Deck
Point the script at any folder containing images (`.png`, `.jpg`, `.webp`, `.svg`, `.gif`):

```bash
python make_html_slideshow.py ./my_slides --grid
```

* If `slides.json` does not exist yet, the script automatically generates a starter `slides.json` from your images (and any matching `.txt` sidecar notes).
* Edit `slides.json` to customize layouts, code snippets, crops, and animations, then re-run the command to rebuild `presentation.html`.

### CLI Flags

| Flag | Description |
| :--- | :--- |
| `target` | Path to the folder containing `slides.json` and images (defaults to `.`) |
| `--grid` | Enables the **Grid (`G`)** thumbnail overview button |
| `--review` | Prepends source filenames (`[Slide_01.png]`) to slide titles while sorting/organizing |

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
| **`x% y% w% h%`** | Crop rectangle (`left top width height`) | `"15% 0% 60% 25%"` |

---

## `slides.json` Reference

### Root Configuration
Wrap your slides in a root object to configure global options and external libraries:

```json
{
  "grid": true,
  "anim": "fade:step:reveal=100",
  "scripts": ["mermaid.min.js", "mermaid-dark.css"],
  "initScript": "mermaid.initialize({ startOnLoad: false, theme: 'dark' });",
  "slides": [
    ...
  ]
}
```

### Slide Patterns

#### 1. Side-by-Side Code & Screenshot (`code | img`)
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

---

## License

Released under the **MIT License** — see [`LICENSE`](LICENSE) for details.
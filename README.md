# Portable HTML Slideshow Builder

A lightweight, single-file presentation engine written in Python that compiles images, live source code, and notes from a simple `slides.json` manifest into a self-contained `presentation.html`.

Built for **schools, programming lessons, and offline technical walkthroughs**—zero web servers, zero Node.js toolchains, and a visual, language-independent symbolic syntax (`/ | : :: , - %`) that anyone can learn in minutes.

---

## Key Features

* **100% Portable Single-File Output:** Crops, converts to WebP, and embeds images directly as Base64 data URIs (and SVGs as compact UTF-8 data URIs)—share `presentation.html` on a USB drive, school LMS, or offline PC with zero broken links.
* **Symbolic 2D Grid DSL (`|` & `/`):** Arrange images, code blocks, and text into nested bento layouts without touching CSS.
* **Live Code Extraction & Syntax Highlighting:** Pull specific line ranges or `#region` blocks straight from real source files (`codeFile` + `codeLines` / `codeRegion`) with built-in zero-dependency syntax highlighting (comments, strings, keywords, numbers) and one-click **Copy** buttons.
* **Build-Time Image Cropping:** Focus on specific UI menus or dialogs (`"15% 0% 60% 25%"` or `"top: 25%"`) while clicking any image opens the full uncropped view in a native `<dialog>` lightbox.
* **Interactive Zoom & Pan:** Enable scroll-wheel zoom and drag-to-pan (`"zoom": true`) on diagrams and dense screenshots.
* **Live Watch Mode (`--watch`):** Automatically rebuilds `presentation.html` whenever you save `slides.json`, source code files, or images.
<<<<<<< HEAD
* **Custom Backgrounds & Ambient Overlays:** Set any CSS `"background"` and optionally enable built-in `"ambient"` particle overlays (`"snow"`, `"leaves"`, `"starfield"`, `"confetti"`, or your own `.html` snippet).
=======
* **Custom Backgrounds & Ambient Overlays:** Set any CSS `"background"` and optionally enable built-in `"ambient"` overlays (`"starfield"`, `"aurora"`, `"grid"`, `"fireflies"`, `"bokeh"`, `"matrix"`, `"rain"`, `"snow"`, `"leaves"`, `"confetti"`, or your own `.html` snippet).
>>>>>>> 77fa29f (docs: document --ui web editor on feat/web-ui)
* **Web Audio Visualizer (`🎵`):** Real-time frequency spectrum bars and bass-reactive slide bounce powered by the browser's Web Audio API—supports a built-in `"synth"` preset, multi-track inline JSON synthesis (`JsonSynth`), RTTTL ringtone strings, embedded audio files (`.mp3`, `.wav`, `.ogg`), or live microphone input.
* **Library-Agnostic Plugin Hooks:** Drop in Mermaid, Chart.js, KaTeX, or custom stylesheets via `"scripts"` and `"onRender"` without modifying the compiler.

---

## Project Structure

```text
html-slideshow-builder/
├── html_slideshow_builder/
│   ├── __init__.py         # Package exports & version
│   ├── __main__.py         # CLI entry point, `--watch`, & `--ui` (`python -m html_slideshow_builder`)
│   ├── builder.py          # Asset pipeline, WebP encoding, code extraction, template compiler
│   ├── presets.py          # Built-in ambient HTML/CSS/JS background presets
│   ├── template.html       # Self-contained HTML/CSS/JS player, syntax highlighter, Web Audio visualizer
│   ├── ui_server.py        # Zero-dependency local HTTP server & folder scanner for `--ui`
│   └── editor.html         # Split-pane browser editor with live preview
├── make_html_slideshow.py  # Convenience CLI wrapper
├── pyproject.toml          # Package metadata & `html-slideshow` CLI entry point
├── examples/               # Ready-to-run starter deck
├── LICENSE                 # MIT License
└── README.md
```

---

## Quick Start

### 1. Installation
Requires **Python 3.10+**. Clone the repository and install it in editable mode (which installs **Pillow** automatically and registers the `html-slideshow` command):

```bash
git clone https://github.com/josipdrazin/html-slideshow-builder
cd html-slideshow-builder
pip install -e .
```

*(Alternatively, if you prefer running directly without installing the package, install Pillow via `pip install pillow` and run `python make_html_slideshow.py`.)*

### 2. Generate & Watch Your Deck
Point the CLI at any folder containing images (`.png`, `.jpg`, `.webp`, `.svg`, `.gif`):

```bash
html-slideshow ./examples --grid

# Auto-rebuild whenever slides.json, images, or code files change:
html-slideshow ./examples --grid --watch

# Or run via Python module / wrapper script:
python -m html_slideshow_builder ./examples --grid
python make_html_slideshow.py ./examples --grid

# Launch the local browser-based visual editor with live preview:
html-slideshow ./examples --ui

# Combine --ui with --watch to auto-reload when external files change:
html-slideshow ./examples --ui --watch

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
| `--ui` | Launch the local browser-based Web UI editor with live preview |
| `-p`, `--port` | Port for the local Web UI server (default: `8765`) |

---

## Symbolic Layout & Syntax Cheat Sheet

The JSON DSL uses universal symbols so layouts, proportions, line ranges, and crops are easy to read in any language:

| Symbol / Key | Meaning | Example |
| :---: | :--- | :--- |
| **`\|`** | Split horizontally into **columns** | `"code \| img"` |
| **`/`** | Stack vertically into **rows** | `"text / img"` |
| **`(...)`** | Group nested 2D layouts | `"code \| (img / (img \| img))"` |
| **`:n`** | Column **width** weight | `"code:35 \| img:65"` |
| **`::n`** / **`::auto`** | Row **height** weight or shrink-to-fit | `"text::auto / img"` |
<<<<<<< HEAD
| **`,`** & **`-`** | Include/exclude **source code lines** | `"108-141, -139"` |
| **`#region`** | Extract named **region block** (`codeRegion`) | `"codeRegion": "my_block"` |
| **`x% y% w% h%`** | Crop rectangle (`left top width height`) | `"15% 0% 60% 25%"` |
=======
| **`,`** & **`-`** | Include/exclude **source code lines** (`codeLines`) | `"108-141, -139"` |
| **`#region`** | Extract named **region block** (`codeRegion`) | `"codeRegion": "my_block"` |
| **`x% y% w% h%`** | Crop rectangle (`left top width height`) or edge (`top: 25%`) | `"15% 0% 60% 25%"` or `"top: 25%"` |
>>>>>>> 77fa29f (docs: document --ui web editor on feat/web-ui)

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
  * `"aurora"` — Soft drifting cyan, emerald, and violet gradient glow blobs.
  * `"grid"` — Subtle engineering blueprint grid with a radial vignette and breathing pulse.
  * `"fireflies"` — Warm golden glowing particles drifting along randomized vectors.
  * `"bokeh"` — Soft out-of-focus ambient light orbs rising from the bottom edge.
  * `"matrix"` — Low-opacity falling green binary/katakana code rain on `<canvas>`.
  * `"rain"` — Lightweight angled rain streaks for dark themes.
  * `"snow"` — Falling snowflakes with an animated Santa squirrel peeking from the top-left corner of the slide frame.
  * `"leaves"` — Gently drifting autumn leaves across the viewport.
  * `"confetti"` — Falling colorful confetti ribbons for celebration or closing slides.
  * `"custom.html"` — Path to a local `.html` snippet inside the presentation folder, or raw inline HTML/CSS/JS.
* **`"audio"`:** Configures the **`🎵`** audio visualizer button in the bottom toolbar (renders live frequency bars and bounces the active slide card to bass frequencies):
  * `"synth"` — Built-in zero-dependency Web Audio synthesizer (looping bassline + arpeggio, zero external files).
  * `{ "bpm": 120, "tracks": [...] }` — Multi-track inline JSON Web Audio sequence (see below).
  * `"<RTTTL string>"` — Any standard Nokia RTTTL ringtone string (e.g., `"JingleBells:d=4,o=5,b=140:e,e,2e,..."`).
  * `"track.mp3"` — Path to a local audio file (`.mp3`, `.wav`, `.ogg`) embedded as a Base64 data URI, or an audio URL.
  * *(Omitted / `""`)* — Captures live microphone audio when **`🎵`** is clicked.

#### Inline JSON Synthesizer (`JsonSynth`)
Instead of external audio files or RTTTL strings, `"audio"` also accepts a structured multi-track Web Audio JSON object supporting scientific pitch names (`"C4"`, `"F#3"`, `"Bb4"`), raw frequencies in Hz (`440`, `65.41`), simultaneous chords (`["E4", "G4", "B4"]`), rests (`"-"`), and note durations (`:1`, `:2`, `:4`, `:8`, `:16`, or dotted `:4.`):

```json
{
  "audio": {
    "bpm": 120,
    "loop": true,
    "tracks": [
      {
        "wave": "triangle",
        "gain": 0.35,
        "notes": "C2:4 C2:4 E2:4 G2:4 | A1:4 A1:4 G1:2"
      },
      {
        "wave": "sine",
        "gain": 0.2,
        "attack": 0.02,
        "release": 0.15,
        "notes": [
          "E4:8", "G4:8", "C5:4", ["E4", "G4", "B4"], "-:8", "D5:8", "C5:2"
        ]
      }
    ]
  }
}
```

* **`bpm` / `loop`:** Tempo in beats per minute (default `120`) and seamless looping (`true` by default).
* **`wave` / `gain`:** Oscillator waveform (`"sine"`, `"triangle"`, `"square"`, `"sawtooth"`) and track volume (`0.0`–`1.0`), plus optional `attack` and `release` envelope times in seconds.
* **`notes`:** Accepts either a whitespace-separated string (with optional `|` bar dividers) or an array of tokens (`"Pitch:Duration"`, raw Hz like `"440:4"`, `"-:8"` rests, or nested arrays for chords).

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
  "code": "UserJN.registerTool('docs', function() {
	DocsViewer.toggleViewer();
});"
}
```

#### 2. Live Code Extraction + Cropped UI Focus
Extract specific lines from a real file (excluding debug lines with `-`) or a named `#region` block, and crop the screenshot to the active menu:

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
    "<div class='mermaid'>
flowchart LR
    A[Input] --> B[Compiler] --> C[presentation.html]
</div>"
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


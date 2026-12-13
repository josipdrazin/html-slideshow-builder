# Changelog

All notable changes to **Portable HTML Slideshow Builder** will be documented in this file.

## - 2026-12-13

### Added
- **Modular Package Split:** Separated symbolic DSL parsing into `dsl.py`, ambient overlays into `presets.py`, and secondary format exports into `exporter.py`.
- **Multi-Format Exports:**
  - `--article`: Generates a continuous, printable single-page HTML article with a Table of Contents and `↑ Top` links.
  - `--pdf` (`--pdf-mode article | slides`): Renders either A4 portrait articles or paginated `1280×720` slides to vector PDF via system Edge/Chrome.
  - `--pptx` (`--pptx-mode editable | snapshot`): Exports 16:9 PowerPoint decks with native shapes, syntax-highlighted code blocks, slide-jump navigation controls (`Prev`, `Next`, `Notes`, `Grid`), automatic SVG rasterization, or high-DPI snapshot slides.
- **Built-In Syntax Highlighting:** Zero-dependency tokenizer highlighting comments, strings, keywords, numbers, and function calls across HTML slides, articles, and PowerPoint exports.
- **Web Audio Visualizer (`🎵`):** Real-time frequency spectrum bars and bass-reactive slide bounce supporting the built-in `"synth"` preset, inline JSON/RTTTL synthesis, embedded audio files (`.mp3`, `.wav`, `.ogg`), or live microphone input.
- **Ambient Overlays & Live Watch Mode:** Added `"starfield"` and `"confetti"` ambient presets alongside `"snow"` and `"leaves"`, plus `-w` / `--watch` for automatic rebuilds on file save.
- **Optional Export Extras:** Added `[project.optional-dependencies]` (`pip install -e ".[export]"`) in `pyproject.toml`.

## - 2026-12-12

### Added
- **Initial Public Release (MIT):** Refactored the single-file slideshow compiler into the `html_slideshow_builder` Python package with `pyproject.toml` and the `html-slideshow` CLI entry point.
- **Portable Single-File Output:** Build-time image cropping (`15% 0% 60% 25%`, `top:30%`), WebP conversion, UTF-8 SVG data URI encoding, and Base64 bundling.
- **Symbolic 2D Grid DSL:** Nested column (`|`), row (`/`), weight (`:n`, `::n`), and shrink-to-fit (`::auto`) layouts.
- **Live Code Extraction:** Line-range selection (`10-25, -18`) and `#region` extraction from source files (`codeFile`) with one-click **Copy** buttons.
- **Interactive Player:** Keyboard navigation, `<dialog>` full-image lightbox, scroll/drag zoom & pan (`"zoom": true`), thumbnail grid overview (`G`), stepped/staggered animations, and `"scripts"` / `"onRender"` plugin hooks.
- **Starter Deck:** Added ready-to-run `examples/` presentation with sample Python code and SVG diagrams.

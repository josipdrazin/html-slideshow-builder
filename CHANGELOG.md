# Changelog

All notable changes to **Portable HTML Slideshow Builder** will be documented in this file.

## - 2026-12-29

### Added
- **Interactive Gallery Slide Type (`"type": "gallery"`):** Hero preview stage with a scrollable thumbnail strip (`createImageBitmap` off-main-thread downscaling + `IntersectionObserver`), keyboard/lightbox stepping, and adjacent image preloading.
- **Deduplicated Media Packing & Sealed Media Vault:** Added `MediaPacker` (`builder.py`) with SHA-256 deduplication emitting compact `pack:offset:length:mime` tokens into `<template id="media-pack">`, paired with `MediaVaultGuard` (`template.html`) using a closed ShadowRoot store, MIME allowlisting, SVG DOM sanitization, and capped `ObjectURL` lifecycle management.
- **Visual Slide Editor (`ui_server.py` & `editor.html`):** Browser-based local UI server for editing manifests and previewing decks.
- **Mobile & Touch Swipe Gestures:** Added horizontal swipe navigation on the stage, hero gallery images, and full-screen `<dialog>` lightbox while preserving native momentum scrolling on thumbnail strips.
- **Multi-Track JSON Synth & Lookahead Audio Scheduler:** Added `JsonSynth` and RTTTL support alongside hardware-clock (`AudioContext.currentTime`) lookahead scheduling so audio playback remains uninterrupted during heavy slide/gallery transitions.
- **Back/Forward Cache (`pageshow`) Recovery:** Automatically refreshes invalidated `ObjectURL`s and `ImageBitmap` caches when navigating back to a presentation.

### Changed
- **Unified Media Pipeline:** Routed all slide image types (`image`, `split`, `gallery`, and inline `data:` URIs) through `MediaPacker` and transparent `MutationObserver` hydration, keeping `const slides` clean and reducing output file size and RAM usage.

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

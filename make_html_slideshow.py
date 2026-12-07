import sys
import re
import json
import base64
import mimetypes
import argparse
from io import BytesIO
from PIL import Image
from pathlib import Path
from urllib.parse import quote

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>

* {{ box-sizing: border-box; margin: 0; padding: 0; }}

body {{
	background: #111; color: #eee; font-family: 'Segoe UI', Tahoma, sans-serif;
	height: 100vh; display: flex; flex-direction: column; overflow: hidden;
}}

#stage {{
	flex: 1; display: flex; align-items: center; justify-content: center;
	padding: 20px; position: relative; overflow: hidden;
}}



#slide-img {{
	max-width: 100%; max-height: 100%; object-fit: contain;
	box-shadow: 0 8px 32px rgba(0,0,0,0.65); border-radius: 4px;
	cursor: zoom-in;
}}

/* Standalone Text Slide (Legacy support) */
#text-slide {{
	width: 94vw; height: calc(100vh - 76px);
	background: #1c1c1e; border: 1px solid #333;
	border-left: 5px solid #0078d7; border-radius: 6px; padding: 24px 30px;
	box-shadow: 0 12px 40px rgba(0,0,0,0.6); display: none;
	flex-direction: column; overflow: hidden;
}}

#text-slide.zoomable {{ height: calc(100vh - 76px); }}
#text-slide h1 {{ font-size: 26px; margin-bottom: 12px; color: #ffffff; flex-shrink: 0; }}

#text-slide-viewport {{
	flex: 1; width: 100%; overflow: auto; position: relative;
	display: flex; align-items: center; justify-content: center;
}}
#text-slide.zoomable #text-slide-viewport {{ overflow: hidden; cursor: grab; }}
#text-slide.zoomable #text-slide-viewport:active {{ cursor: grabbing; }}

#text-slide-body {{
	width: 100%; font-size: 18px; line-height: 1.5; color: #d4d4d4;
	transform-origin: center center; transition: transform 0.06s ease-out;
}}

/* Unified Split / Variant Slide Layout */
#split-slide {{
	width: 94vw; height: calc(100vh - 76px);
	background: #1c1c1e; border: 1px solid #333;
	border-left: 5px solid #0078d7; border-radius: 6px; padding: 20px 24px;
	box-shadow: 0 12px 40px rgba(0,0,0,0.6); display: none;
	flex-direction: column; overflow: hidden;
}}

#split-slide h1 {{ font-size: 24px; margin-bottom: 6px; color: #fff; flex-shrink: 0; }}
#split-subtitle {{ font-size: 15px; color: #bbb; margin-bottom: 14px; flex-shrink: 0; }}

#split-container {{
	flex: 1; display: flex; gap: 16px;
	min-height: 0; width: 100%;
}}

.split-group-row {{
	display: flex; flex-direction: row; gap: 16px;
	min-width: 0; min-height: 0;
}}

.split-group-col {{
	display: flex; flex-direction: column; gap: 14px;
	min-width: 0; min-height: 0;
}}

.split-row {{
	flex: 1 1 0; display: flex; flex-direction: row; gap: 18px;
	min-height: 0; width: 100%;
}}

.split-pane {{
	position: relative;
	flex: 1 1 0;
	display: flex;
	flex-direction: column;
	min-width: 0;
	min-height: 0;
	background: #141416;
	border: 1px solid #3a3a3e;
	border-radius: 6px;
	overflow: hidden;
}}
.split-pane-img {{
	align-items: center;
	justify-content: center;
	padding: 12px;
	position: relative;
	min-height: 120px;
}}

.split-pane-img img {{
	max-width: 100%; max-height: 100%; object-fit: contain;
	border-radius: 4px; box-shadow: 0 4px 20px rgba(0,0,0,0.6);
	cursor: zoom-in;
}}

.split-pane-text {{
	flex: 1;
	display: flex;
	flex-direction: column;
	justify-content: center;
	padding: 16px 22px;
	overflow: auto;
	font-size: 17px;
	line-height: 1.55;
	color: #d4d4d4;
}}


.split-pane-text ul, .split-pane-text ol {{ padding-left: 24px; margin: 8px 0; }}
.split-pane-text li {{ margin-bottom: 8px; }}

.split-pane-zoomable {{
	overflow: hidden !important;
	cursor: grab;
}}

.split-pane-zoomable:active {{
	cursor: grabbing;
}}

.split-zoom-target {{
	width: 100%; height: 100%;
	display: flex; align-items: center; justify-content: center;
	transform-origin: center center;
	transition: transform 0.06s ease-out;
}}

.split-code-bar {{
	display: flex; align-items: center; justify-content: space-between;
	padding: 8px 12px; background: #222226; border-bottom: 1px solid #333;
	font-size: 13px; font-weight: bold; color: #4fc3f7; flex-shrink: 0;
}}

.split-copy-btn {{
	background: #2e7d32; color: #fff; border: none; font-size: 12px;
	padding: 4px 10px; border-radius: 4px; cursor: pointer; margin: 0;
}}
.split-copy-btn:hover {{ background: #388e3c; }}

.split-code-pre {{
	flex: 1; margin: 0; padding: 14px; overflow: auto;
	font-family: Consolas, 'Courier New', monospace;
	font-size: 14px; line-height: 1.5; tab-size: 4;
	color: #e6edf3; white-space: pre; user-select: text; cursor: text;
}}

.split-pane-auto {{
	flex: 0 0 auto !important;
	max-height: 35%;
}}
.split-pane-auto .split-pane-text {{
	flex: 0 0 auto;
	padding: 10px 18px;
}}

/* Floating Overlay Note Card (for standard image slides) */
#floating-note {{
	position: absolute; bottom: 24px; right: 24px; max-width: 440px; min-width: 240px;
	background: rgba(24, 24, 28, 0.92); backdrop-filter: blur(6px);
	border: 1px solid rgba(255,255,255,0.18); border-left: 4px solid #00a8e8;
	border-radius: 6px; padding: 14px 18px; color: #f3f3f3;
	box-shadow: 0 6px 24px rgba(0,0,0,0.55); cursor: move; user-select: text;
	display: none; z-index: 20;
}}
#floating-note-title {{ font-weight: bold; font-size: 14px; color: #4fc3f7; margin-bottom: 6px; }}
#floating-note-body {{ font-size: 14px; line-height: 1.5; white-space: pre-wrap; }}

/* Native Top-Layer <dialog> Lightbox */
#img-lightbox {{
	margin: auto; padding: 0; border: none; background: transparent;
	max-width: 95vw; max-height: 94vh; overflow: visible;
	cursor: zoom-out; outline: none;
}}
#img-lightbox::backdrop {{
	background: rgba(10, 10, 14, 0.88);
	backdrop-filter: blur(4px);
}}
#img-lightbox img {{
	display: block; max-width: 94vw; max-height: 92vh; object-fit: contain;
	border-radius: 6px; box-shadow: 0 20px 60px rgba(0,0,0,0.9);
}}

#bar {{
	height: 42px; background: #1e1e1e; border-top: 1px solid #333;
	display: flex; align-items: center; justify-content: space-between; padding: 0 16px; font-size: 13px;
}}

button {{
	background: #2d2d30; color: #fff; border: 1px solid #555; padding: 4px 12px;
	cursor: pointer; border-radius: 3px; margin-right: 6px;
}}
button:hover {{ background: #0078d7; border-color: #0078d7; }}
button.active {{ background: #0078d7; border-color: #1c97ea; }}

#grid-overlay {{
	position: fixed; inset: 0 0 42px 0; background: rgba(15, 15, 18, 0.96);
	padding: 24px; overflow-y: auto; z-index: 50; display: none;
	grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
	gap: 16px; align-content: start;
}}
.grid-card {{
	background: #1e1e22; border: 2px solid #333; border-radius: 6px;
	padding: 10px; cursor: pointer; display: flex; flex-direction: column;
	height: 170px; overflow: hidden; transition: border-color 0.15s;
}}
.grid-card:hover {{ border-color: #4fc3f7; }}
.grid-card.active {{ border-color: #0078d7; background: #232834; }}
.grid-card img {{
	width: 100%; height: 110px; object-fit: contain; background: #111;
	border-radius: 3px; margin-bottom: 8px;
}}
.grid-card-text {{
	flex: 1; font-size: 12px; color: #bbb; overflow: hidden;
	display: flex; align-items: center; justify-content: center; text-align: center;
	background: #141416; border-radius: 3px; padding: 6px; margin-bottom: 8px;
}}
.grid-card-label {{
	font-size: 12px; font-weight: bold; color: #eee;
	white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}}

/* BEGIN ANIMS */

@keyframes animFade {{
	from {{ opacity: 0; }}
	to {{ opacity: 1; }}
}}
@keyframes animSlideUp {{
	from {{ opacity: 0; transform: translateY(22px); }}
	to {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes animSlideLeft {{
	from {{ opacity: 0; transform: translateX(36px); }}
	to {{ opacity: 1; transform: translateX(0); }}
}}
@keyframes animZoomIn {{
	from {{ opacity: 0; transform: scale(0.94); }}
	to {{ opacity: 1; transform: scale(1); }}
}}

@keyframes spinLoader {{
	to {{ transform: rotate(360deg); }}
}}

.anim-fade {{ animation: animFade 0.35s ease-out both; }}
.anim-slide-up {{ animation: animSlideUp 0.38s cubic-bezier(0.22, 1, 0.36, 1) both; }}
.anim-slide-left {{ animation: animSlideLeft 0.38s cubic-bezier(0.22, 1, 0.36, 1) both; }}
.anim-zoom-in {{ animation: animZoomIn 0.35s cubic-bezier(0.22, 1, 0.36, 1) both; }}

.pane-step-hidden {{
	opacity: 0 !important;
	pointer-events: none;
}}

/* END ANIMS */

.split-pane {{
	position: relative;
	flex: 1 1 0;
	display: flex;
	flex-direction: column;
	min-width: 0;
	min-height: 0;
	background: #141416;
	border: 1px solid #3a3a3e;
	border-radius: 6px;
	overflow: hidden;
}}



</style>
{extra_head}
</head>

<body>
	<div id="stage">
		<img id="slide-img" alt="Slide">
		<div id="text-slide">
			<h1 id="text-slide-title"></h1>
			<div id="text-slide-viewport" title="Scroll wheel to zoom, drag to pan, double-click or press 0 to reset">
				<div id="text-slide-body"></div>
			</div>
		</div>
		<div id="split-slide">
			<h1 id="split-slide-title"></h1>
			<div id="split-subtitle"></div>
			<div id="split-container"></div>
		</div>
		<div id="floating-note" title="Drag to reposition note">
			<div id="floating-note-title"></div>
			<div id="floating-note-body"></div>
		</div>
	</div>

	<dialog id="img-lightbox" onclick="this.close()"><img id="img-lightbox-target" alt="Zoomed"></dialog>

	<div id="grid-overlay"></div>
	<div id="bar">
		<div>
			<button onclick="prev()">&#9664; Prev</button>
			<button onclick="next()">Next &#9654;</button>
			<button id="note-btn" class="active" onclick="toggleNote()">Notes (N)</button>
			<button id="grid-btn" onclick="toggleGrid()">Grid (G)</button>
			<button onclick="toggleFull()">Fullscreen (F)</button>
		</div>
		<div id="caption"></div>
		<div id="counter"></div>
	</div>

<script>
	let zoomScale = 1, panX = 0, panY = 0;
	const viewportEl = document.getElementById("text-slide-viewport");
	const slideBodyEl = document.getElementById("text-slide-body");

	function applyTransform() {{
		slideBodyEl.style.transform = `translate(${{panX}}px, ${{panY}}px) scale(${{zoomScale}})`;
	}}

	function resetZoom() {{
		zoomScale = 1; panX = 0; panY = 0;
		applyTransform();
	}}

	let zoomEnabled = false;

	viewportEl.addEventListener("wheel", e => {{
		if (!zoomEnabled) return;
		e.preventDefault();
		const delta = e.deltaY < 0 ? 1.15 : 0.87;
		zoomScale = Math.min(5, Math.max(0.4, zoomScale * delta));
		applyTransform();
	}}, {{ passive: false }});

	viewportEl.addEventListener("dblclick", () => {{ if (zoomEnabled) resetZoom(); }});

	(function makePannable(vp) {{
		let panning = false, sx = 0, sy = 0, ox = 0, oy = 0;
		vp.addEventListener("mousedown", e => {{
			if (!zoomEnabled || e.button !== 0) return;
			panning = true; sx = e.clientX; sy = e.clientY; ox = panX; oy = panY;
		}});
		window.addEventListener("mousemove", e => {{
			if (!panning) return;
			panX = ox + (e.clientX - sx);
			panY = oy + (e.clientY - sy);
			applyTransform();
		}});
		window.addEventListener("mouseup", () => {{ panning = false; }});
	}})(viewportEl);

	/* Native <dialog> Lightbox click-to-zoom */
	const lightboxEl = document.getElementById("img-lightbox");
	const lightboxImg = document.getElementById("img-lightbox-target");

	lightboxEl.addEventListener("close", () => {{
		lightboxImg.src = "";
	}});

	document.getElementById("stage").addEventListener("click", e => {{
		if (wasDragged) {{ wasDragged = false; return; }}
		const img = e.target.closest("#slide-img, .split-pane-img img, #text-slide-body img");
		if (!img || !img.src) return;
		lightboxImg.src = img.src;
		lightboxEl.showModal();
	}});

	/* Grid overlay */
	const enableGrid = {enable_grid_json};
	const gridEl = document.getElementById("grid-overlay");
	const gridBtn = document.getElementById("grid-btn");
	let gridOpen = false;

	if (!enableGrid && gridBtn) {{
		gridBtn.style.display = "none";
	}}

	function getSlideThumb(s) {{
		if (Array.isArray(s.src) && s.src.length) return s.src[0];
		if (typeof s.src === "string" && s.src) return s.src;
		const m = (s.note || "").match(/<img[^>]+src=['"]([^'"]+)['"]/i);
		return m ? m[1] : null;
	}}

	function toggleGrid(forceState) {{
		if (!enableGrid) return;
		gridOpen = (typeof forceState === "boolean") ? forceState : !gridOpen;
		if (gridBtn) gridBtn.className = gridOpen ? "active" : "";
		if (!gridOpen) {{
			gridEl.style.display = "none";
			return;
		}}
		gridEl.innerHTML = "";
		slides.forEach((s, i) => {{
			const card = document.createElement("div");
			card.className = "grid-card" + (i === idx ? " active" : "");
			const thumbSrc = getSlideThumb(s);
			if (thumbSrc) {{
				const thumb = document.createElement("img");
				thumb.src = thumbSrc;
				card.appendChild(thumb);
			}} else {{
				const preview = document.createElement("div");
				preview.className = "grid-card-text";
				preview.textContent = s.title || "Text / Diagram Slide";
				card.appendChild(preview);
			}}
			const label = document.createElement("div");
			label.className = "grid-card-label";
			label.textContent = (i + 1) + ". " + (s.title || s.name || "Slide");
			card.appendChild(label);
			card.onclick = () => {{
				idx = i;
				toggleGrid(false);
				render();
			}};
			gridEl.appendChild(card);
		}});
		gridEl.style.display = "grid";
	}}
	
	let activeSplitResets = [];
	let wasDragged = false;

	function attachZoomPan(vp, target) {{
		let scale = 1, px = 0, py = 0, panning = false, sx = 0, sy = 0, ox = 0, oy = 0;

		function update() {{
			target.style.transform = `translate(${{px}}px, ${{py}}px) scale(${{scale}})`;
		}}
		function reset() {{
			scale = 1; px = 0; py = 0;
			update();
		}}

		vp.classList.add("split-pane-zoomable");
		vp.title = "Scroll wheel to zoom, drag to pan, double-click or press 0 to reset";

		vp.addEventListener("wheel", e => {{
			e.preventDefault();
			const delta = e.deltaY < 0 ? 1.15 : 0.87;
			scale = Math.min(5, Math.max(0.4, scale * delta));
			update();
		}}, {{ passive: false }});

		vp.addEventListener("dblclick", reset);

		vp.addEventListener("mousedown", e => {{
			if (e.button !== 0) return;
			e.preventDefault(); // Prevents native image ghost-dragging
			panning = true; wasDragged = false;
			sx = e.clientX; sy = e.clientY; ox = px; oy = py;
		}});
		window.addEventListener("mousemove", e => {{
			if (!panning) return;
			if (Math.abs(e.clientX - sx) > 4 || Math.abs(e.clientY - sy) > 4) wasDragged = true;
			px = ox + (e.clientX - sx);
			py = oy + (e.clientY - sy);
			update();
		}});
		window.addEventListener("mouseup", () => {{ panning = false; }});

		activeSplitResets.push(reset);
	}}
	
	let stepRevealed = 0;
	let stepTotal = 0;
	let stepAutoTimer = null;

	function clearStepTimer() {{
		if (stepAutoTimer) {{
			clearInterval(stepAutoTimer);
			stepAutoTimer = null;
		}}
	}}

	function applySlideAnimation(s, containerEl) {{
		clearStepTimer();
		stepRevealed = 0;
		stepTotal = 0;
		const rawAnim = (s.anim || "").trim().toLowerCase();
		if (!rawAnim || rawAnim === "none") return;

		const [effect, mode, third] = rawAnim.split(":").map(x => x.trim());
		const validEffects = ["fade", "slide-up", "slide-left", "zoom-in"];
		const cls = validEffects.includes(effect) ? `anim-${{effect}}` : "anim-fade";

		const panes = containerEl.querySelectorAll(".split-pane");
		if (mode === "stagger" && panes.length > 1) {{
			panes.forEach((p, i) => {{
				p.classList.add(cls);
				p.style.animationDelay = `${{i * 130}}ms`;
			}});
		}} else if (mode === "step" && panes.length > 1) {{
			stepTotal = panes.length;
			stepRevealed = 1;
			panes.forEach((p, i) => {{
				if (i === 0) {{
					p.classList.add(cls);
				}} else {{
					p.classList.add("pane-step-hidden");
				}}
			}});

			// Auto-reveal remaining panes if ":reveal" or ":reveal=1000" is specified
			if (third && third.startsWith("reveal")) {{
				const delayMs = parseInt(third.split("=")[1], 10) || 800;
				stepAutoTimer = setInterval(() => {{
					if (stepRevealed < stepTotal) {{
						next();
					}} else {{
						clearStepTimer();
					}}
				}}, delayMs);
			}}
		}} else {{
			containerEl.classList.remove("anim-fade", "anim-slide-up", "anim-slide-left", "anim-zoom-in");
			void containerEl.offsetWidth;
			containerEl.classList.add(cls);
		}}
	}}

	
	const slides = {slides_json};
	let idx = 0;
	let notesVisible = true;
	const imgEl = document.getElementById("slide-img");
	const textSlideEl = document.getElementById("text-slide");
	const splitSlideEl = document.getElementById("split-slide");
	const splitContainerEl = document.getElementById("split-container");
	const floatNoteEl = document.getElementById("floating-note");

	function splitTopLevel(expr, sep) {{
		const parts = [];
		let depth = 0, buf = "";
		for (const ch of expr) {{
			if (ch === "(") depth++;
			else if (ch === ")") depth = Math.max(0, depth - 1);
			if (ch === sep && depth === 0) {{
				parts.push(buf.trim());
				buf = "";
			}} else {{
				buf += ch;
			}}
		}}
		if (buf.trim()) parts.push(buf.trim());
		return parts;
	}}

	function buildSplitPanes(s) {{
		splitContainerEl.innerHTML = "";
		activeSplitResets = [];
		const rawVariant = s.variant || ((s.code && s.code.length) ? "code|img" : "img");

		const imgQueue = Array.isArray(s.src) ? [...s.src] : (s.src ? [s.src] : []);
		const textQueue = Array.isArray(s.body) ? [...s.body] : (s.body ? [s.body] : []);
		const codeQueue = Array.isArray(s.code) ? [...s.code] : (s.code ? [s.code] : []);
		const titleQueue = Array.isArray(s.codeTitle) ? [...s.codeTitle] : (s.codeTitle ? [s.codeTitle] : []);

		function renderNode(expr) {{
			let clean = expr.trim();
			let weightFlex = "1 1 0";

			const hasTopOps = splitTopLevel(clean, "|").length > 1 || splitTopLevel(clean, "/").length > 1;
			if (!hasTopOps) {{
				const wMatch = clean.match(/^(.*?)\s*::?\s*(auto|\d+(?:\.\d+)?)$/i);
				if (wMatch) {{
					clean = wMatch[1].trim();
					const wVal = wMatch[2].toLowerCase();
					weightFlex = (wVal === "auto") ? "0 0 auto" : `${{parseFloat(wVal) || 1}} 1 0`;

				}}
			}}

			if (clean.startsWith("(") && clean.endsWith(")")) {{
				clean = clean.slice(1, -1).trim();
			}}

			const cols = splitTopLevel(clean, "|");
			if (cols.length > 1) {{
				const wrap = document.createElement("div");
				wrap.className = "split-group-row";
				wrap.style.flex = weightFlex;
				cols.forEach(c => wrap.appendChild(renderNode(c)));
				return wrap;
			}}

			const rows = splitTopLevel(clean, "/");
			if (rows.length > 1) {{
				const wrap = document.createElement("div");
				wrap.className = "split-group-col";
				wrap.style.flex = weightFlex;
				rows.forEach(r => wrap.appendChild(renderNode(r)));
				return wrap;
			}}

			const kind = clean.toLowerCase();
			const pane = document.createElement("div");
			pane.className = "split-pane";
			pane.style.flex = weightFlex;

			if (kind === "img" || kind === "image") {{
				pane.classList.add("split-pane-img");
				const imgSrc = imgQueue.shift();
				if (imgSrc) {{
					const im = document.createElement("img");
					im.src = imgSrc;
					im.alt = s.title || "Slide image";
					if (s.zoom) {{
						const zoomWrap = document.createElement("div");
						zoomWrap.className = "split-zoom-target";
						zoomWrap.appendChild(im);
						pane.appendChild(zoomWrap);
						attachZoomPan(pane, zoomWrap);
					}} else {{
						pane.appendChild(im);
					}}
				}}
			}} else if (kind === "code") {{
				const snippet = codeQueue.shift() || "";
				const cTitle = titleQueue.shift() || "Code";

				const bar = document.createElement("div");
				bar.className = "split-code-bar";
				const titleSpan = document.createElement("span");
				titleSpan.textContent = cTitle;
				const copyBtn = document.createElement("button");
				copyBtn.className = "split-copy-btn";
				copyBtn.textContent = "Copy";
				copyBtn.onclick = () => {{
					navigator.clipboard.writeText(snippet).then(() => {{
						copyBtn.textContent = "Copied!";
						setTimeout(() => {{ copyBtn.textContent = "Copy"; }}, 1500);
					}});
				}};
				bar.appendChild(titleSpan);
				bar.appendChild(copyBtn);

				const pre = document.createElement("pre");
				pre.className = "split-code-pre";
				const codeEl = document.createElement("code");
				codeEl.textContent = snippet;
				pre.appendChild(codeEl);

				pane.appendChild(bar);
				pane.appendChild(pre);
			}} else if (kind === "text" || kind === "mermaid") {{
				pane.classList.add("split-pane-text");
				const contentHtml = textQueue.shift() || "";
				if (s.zoom) {{
					const zoomWrap = document.createElement("div");
					zoomWrap.className = "split-zoom-target";
					zoomWrap.innerHTML = contentHtml;
					pane.appendChild(zoomWrap);
					attachZoomPan(pane, zoomWrap);
				}} else {{
					pane.innerHTML = contentHtml;
				}}
			}}

			return pane;
		}}

		splitContainerEl.appendChild(renderNode(rawVariant));
	}}



	function render() {{
		resetZoom();
		if (!slides.length) return;
		const s = slides[idx];
		imgEl.style.display = "none";
		textSlideEl.style.display = "none";
		splitSlideEl.style.display = "none";
		floatNoteEl.style.display = "none";
		if (s.type === "split" || s.variant) {{
			splitSlideEl.style.display = "flex";
			document.getElementById("split-slide-title").innerHTML = s.title || "";
			const subEl = document.getElementById("split-subtitle");
			subEl.innerHTML = s.note || "";
			subEl.style.display = (notesVisible && s.note) ? "block" : "none";
			buildSplitPanes(s);
			applySlideAnimation(s, splitSlideEl);
		}} else if (s.type === "text" || !s.src) {{
			zoomEnabled = !!s.zoom;
			textSlideEl.className = zoomEnabled ? "zoomable" : "";
			textSlideEl.style.display = "flex";
			document.getElementById("text-slide-title").innerHTML = s.title || "";
			slideBodyEl.innerHTML = s.note || "";
			applySlideAnimation(s, textSlideEl);
		}} else {{
			imgEl.style.display = "block";
			imgEl.src = s.src;
			applySlideAnimation(s, imgEl);
			if (notesVisible && (s.note || s.title)) {{
				document.getElementById("floating-note-title").textContent = s.title || "";
				document.getElementById("floating-note-title").style.display = s.title ? "block" : "none";
				document.getElementById("floating-note-body").textContent = s.note || "";
				floatNoteEl.style.display = "block";
			}}
		}}
		document.getElementById("caption").textContent = s.title || s.name || "";
		document.getElementById("counter").textContent = (idx + 1) + " / " + slides.length;
		if (s.onRender) {{
			requestAnimationFrame(() => {{
				try {{
					const activeContainer = (s.type === "split" || s.variant) ? splitContainerEl : slideBodyEl;
					new Function("container", "slide", s.onRender)(activeContainer, s);
				}} catch (err) {{
					console.error("onRender error:", err);
				}}
			}});
		}}

	}}
	
	function next() {{
		if (stepTotal > 0 && stepRevealed < stepTotal) {{
			const s = slides[idx];
			const effect = (s.anim || "fade").split(":")[0].trim();
			const cls = ["fade", "slide-up", "slide-left", "zoom-in"].includes(effect) ? `anim-${{effect}}` : "anim-fade";
			const panes = splitContainerEl.querySelectorAll(".split-pane");
			const target = panes[stepRevealed];
			if (target) {{
				target.classList.remove("pane-step-hidden");
				target.classList.add(cls);
			}}
			stepRevealed++;
			return;
		}}
		idx = (idx + 1) % slides.length;
		render();
	}}


	function prev() {{ idx = (idx - 1 + slides.length) % slides.length; render(); }}

	function toggleNote() {{
		notesVisible = !notesVisible;
		document.getElementById("note-btn").className = notesVisible ? "active" : "";
		render();
	}}

	function toggleFull() {{
		if (!document.fullscreenElement) document.documentElement.requestFullscreen();
		else document.exitFullscreen();
	}}

	(function makeDraggable(el) {{
		let dragging = false, startX = 0, startY = 0, origLeft = 0, origTop = 0;
		el.addEventListener("mousedown", e => {{
			dragging = true;
			const rect = el.getBoundingClientRect();
			el.style.right = "auto";
			el.style.bottom = "auto";
			el.style.left = rect.left + "px";
			el.style.top = rect.top + "px";
			startX = e.clientX;
			startY = e.clientY;
			origLeft = rect.left;
			origTop = rect.top;
		}});
		window.addEventListener("mousemove", e => {{
			if (!dragging) return;
			el.style.left = (origLeft + (e.clientX - startX)) + "px";
			el.style.top = (origTop + (e.clientY - startY)) + "px";
		}});
		window.addEventListener("mouseup", () => {{ dragging = false; }});
	}})(floatNoteEl);

	document.addEventListener("keydown", e => {{
		if (e.key === "Escape") {{
			if (lightboxEl.open) {{ lightboxEl.close(); return; }}
			if (gridOpen) {{ toggleGrid(false); return; }}
			if (zoomEnabled) resetZoom();
			activeSplitResets.forEach(fn => fn());
			return;
		}}
		if (lightboxEl.open) return;
		if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") next();
		else if (e.key === "ArrowLeft" || e.key === "PageUp") prev();
		else if (e.key === "0") {{
			if (zoomEnabled) resetZoom();
			activeSplitResets.forEach(fn => fn());
		}}
		else if (e.key.toLowerCase() === "n") toggleNote();
		else if (e.key.toLowerCase() === "f") toggleFull();
		else if (e.key.toLowerCase() === "g" && enableGrid) toggleGrid();
	}});

	render();
</script>
</body>
</html>

"""


def encode_image(img_path: Path) -> str:
	mime = mimetypes.guess_type(img_path.name)[0] or "image/png"
	b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
	return f"data:{mime};base64,{b64}"

def extract_block(lines: list[str], pattern: str) -> list[str]:
	rx = re.compile(pattern)
	for i, line in enumerate(lines):
		if rx.search(line):
			brace_depth = 0
			started = False
			block = []
			for sub in lines[i:]:
				block.append(sub)
				brace_depth += sub.count("{") - sub.count("}")
				if "{" in sub:
					started = True
				if started and brace_depth <= 0:
					return block
			return lines[i:i+25]
	return lines

def resolve_code(folder: Path, entry: dict) -> tuple[list[str], list[str]]:
	raw_code = entry.get("code", [])
	raw_title = entry.get("codeTitle", [])
	code_file = entry.get("codeFile", "")
	
	if code_file:
		file_path = (folder / code_file).resolve()
		if file_path.is_file():
			lines = file_path.read_text(encoding="utf-8", errors="ignore").splitlines()
			if entry.get("codeTag"):
				tag = re.escape(str(entry["codeTag"]))
				start_rx = re.compile(rf"#region\s+slide:{tag}\b")
				end_rx = re.compile(r"#endregion\b")
				extracted, capturing = [], False
				for line in lines:
					if not capturing and start_rx.search(line):
						capturing = True
						continue
					if capturing:
						if end_rx.search(line):
							break
						extracted.append(line)
				lines = extracted
			elif entry.get("codeMatch"):
				lines = extract_block(lines, entry["codeMatch"])
			elif entry.get("codeLines"):
				spec = str(entry["codeLines"])
				included, excluded = set(), set()

				for part in spec.split(","):
					tok = part.strip()
					if not tok:
						continue
					is_excl = tok.startswith("-")
					if is_excl:
						tok = tok[1:].strip()

					if "-" in tok:
						a_s, b_s = tok.split("-", 1)
						rng = range(max(1, int(a_s)), int(b_s) + 1)
					else:
						n = int(tok)
						rng = range(n, n + 1)

					if is_excl:
						excluded.update(rng)
					else:
						included.update(rng)

				if not included and excluded:
					included = set(range(1, len(lines) + 1))

				lines = [
					lines[i - 1]
					for i in sorted(included - excluded)
					if 1 <= i <= len(lines)
				]

			raw_code = ["\n".join(lines)]
			if not raw_title:
				raw_title = [file_path.name]
		else:
			print(f"Warning: codeFile not found: {file_path}")

	code_list = [raw_code] if isinstance(raw_code, str) else (list(raw_code) if isinstance(raw_code, list) else [])
	title_list = [raw_title] if isinstance(raw_title, str) else (list(raw_title) if isinstance(raw_title, list) else [])
	return code_list, title_list

def crop_and_encode(img_path: Path, crop_spec: str = "") -> str:
	if not crop_spec:
		return encode_image(img_path)

	spec = crop_spec.strip().lower()
	with Image.open(img_path) as im:
		W, H = im.size
		box = None

		# Edge shorthand: "top:25%", "bottom:30%", "left:40%", "right:40%"
		edge_m = re.match(r"^(top|bottom|left|right)\s*:\s*(\d+(?:\.\d+)?)%?$", spec)
		if edge_m:
			edge = edge_m.group(1)
			pct = min(100.0, max(1.0, float(edge_m.group(2)))) / 100.0
			if edge == "top":
				box = (0, 0, W, int(H * pct))
			elif edge == "bottom":
				box = (0, int(H * (1.0 - pct)), W, H)
			elif edge == "left":
				box = (0, 0, int(W * pct), H)
			elif edge == "right":
				box = (int(W * (1.0 - pct)), 0, W, H)
		else:
			# Bounding box: "rect: x% y% w% h%" or "x% y% w% h%"
			nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", spec)]
			if len(nums) >= 4:
				x_pct, y_pct, w_pct, h_pct = nums[:4]
				left = int(W * max(0.0, x_pct) / 100.0)
				top = int(H * max(0.0, y_pct) / 100.0)
				right = int(W * min(100.0, x_pct + w_pct) / 100.0)
				bottom = int(H * min(100.0, y_pct + h_pct) / 100.0)
				if right > left and bottom > top:
					box = (left, top, right, bottom)

		if box:
			im = im.crop(box)

		buf = BytesIO()
		im.save(buf, format="PNG")
		b64 = base64.b64encode(buf.getvalue()).decode("ascii")
		return f"data:image/png;base64,{b64}"
		
def resolve_img_src(folder: Path, rel_name: str, crop_spec: str = "") -> str:
	if not rel_name:
		return ""
	if rel_name.startswith("data:"):
		return rel_name
	cand = (folder / rel_name).resolve()
	if cand.is_file():
		return crop_and_encode(cand, crop_spec)
	webp_cand = (folder / "build" / (Path(rel_name).stem + ".webp")).resolve()
	if webp_cand.is_file():
		return crop_and_encode(webp_cand, crop_spec)
	print(f"Warning: Image not found: {rel_name}")
	return rel_name

def process_and_encode(folder: Path, rel_name: str, crop_spec: str = "", use_webp: bool = True) -> str:
	if not rel_name or rel_name.startswith("data:"):
		return rel_name

	img_path = (folder / rel_name).resolve()
	if not img_path.is_file():
		webp_cand = (folder / "build" / (Path(rel_name).stem + ".webp")).resolve()
		if webp_cand.is_file():
			img_path = webp_cand
		else:
			print(f"Warning: Image not found: {rel_name}")
			return rel_name

	ext = img_path.suffix.lower()
	if ext == ".svg":
		svg_text = img_path.read_text(encoding="utf-8", errors="ignore").strip()
		return "data:image/svg+xml;utf8," + quote(svg_text)

	if not crop_spec and (not use_webp or ext in {".gif", ".webp"}):
		mime = mimetypes.guess_type(img_path.name)[0] or "image/png"
		b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
		return f"data:{mime};base64,{b64}"

	with Image.open(img_path) as im:
		if crop_spec:
			spec = crop_spec.strip().lower()
			W, H = im.size
			box = None

			edge_m = re.match(r"^(top|bottom|left|right)\s*:\s*(\d+(?:\.\d+)?)%?$", spec)
			if edge_m:
				edge = edge_m.group(1)
				pct = min(100.0, max(1.0, float(edge_m.group(2)))) / 100.0
				if edge == "top":
					box = (0, 0, W, int(H * pct))
				elif edge == "bottom":
					box = (0, int(H * (1.0 - pct)), W, H)
				elif edge == "left":
					box = (0, 0, int(W * pct), H)
				elif edge == "right":
					box = (int(W * (1.0 - pct)), 0, W, H)
			else:
				nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", spec)]
				if len(nums) >= 4:
					x_pct, y_pct, w_pct, h_pct = nums[:4]
					left = int(W * max(0.0, x_pct) / 100.0)
					top = int(H * max(0.0, y_pct) / 100.0)
					right = int(W * min(100.0, x_pct + w_pct) / 100.0)
					bottom = int(H * min(100.0, y_pct + h_pct) / 100.0)
					if right > left and bottom > top:
						box = (left, top, right, bottom)

			if box:
				im = im.crop(box)

		buf = BytesIO()
		if use_webp:
			im.save(buf, format="WEBP", lossless=True)
			mime = "image/webp"
		else:
			im.save(buf, format="PNG", optimize=True)
			mime = "image/png"

		b64 = base64.b64encode(buf.getvalue()).decode("ascii")
		return f"data:{mime};base64,{b64}"

def build_presentation(img_dir: str, out_html: str = "presentation.html", enable_grid: bool = False, review: bool = False):
	exts = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}
	folder = Path(img_dir).resolve()
	manifest_path = folder / "slides.json"

	if not manifest_path.exists():
		img_files = sorted(
			[p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in exts],
			key=lambda p: p.name.lower()
		)
		starter = []
		for f in img_files:
			sidecar = f.with_suffix(".txt")
			note_text = sidecar.read_text(encoding="utf-8", errors="ignore").strip() if sidecar.exists() else ""
			starter.append({
				"type": "split",
				"variant": "img",
				"src": [f.name],
				"title": f.stem,
				"note": note_text
			})
		manifest_path.write_text(json.dumps(starter, ensure_ascii=False, indent=2), encoding="utf-8")

	raw_data = json.loads(manifest_path.read_text(encoding="utf-8"))
	if isinstance(raw_data, dict):
		enable_grid = bool(raw_data.get("grid", enable_grid))
		default_anim = raw_data.get("anim", "")
		default_on_render = raw_data.get("onRender", "")
		scripts = raw_data.get("scripts", [])
		init_script = raw_data.get("initScript", "")
		raw_slides = raw_data.get("slides", [])
	else:
		default_anim = ""
		default_on_render = ""
		scripts = []
		init_script = ""
		raw_slides = raw_data

	head_tags = []
	for sc in scripts:
		sc_path = (folder / sc).resolve()
		if sc_path.is_file():
			raw_txt = sc_path.read_text(encoding="utf-8", errors="ignore")
			if sc_path.suffix.lower() == ".css":
				safe_css = re.sub(r"</style>", r"<\/style>", raw_txt, flags=re.IGNORECASE)
				head_tags.append(f"<style>\n{safe_css}\n</style>")
			else:
				safe_js = re.sub(r"</script>", r"<\/script>", raw_txt, flags=re.IGNORECASE)
				head_tags.append(f"<script>\n{safe_js}\n</script>")
		else:
			if sc.lower().endswith(".css"):
				head_tags.append(f'<link rel="stylesheet" href="{sc}">')
			else:
				head_tags.append(f'<script src="{sc}"></script>')

	if init_script:
		safe_init = re.sub(r"</script>", r"<\/script>", init_script, flags=re.IGNORECASE)
		head_tags.append(f"<script>\n{safe_init}\n</script>")

	compiled_slides = []

	for entry in raw_slides:
		slide_type = entry.get("type", "image")
		code_text, code_title = resolve_code(folder, entry)

		raw_src = entry.get("src", [])
		src_list = [raw_src] if isinstance(raw_src, str) and raw_src else (list(raw_src) if isinstance(raw_src, list) else [])

		raw_body = entry.get("body", [])
		body_list = [raw_body] if isinstance(raw_body, str) and raw_body else (list(raw_body) if isinstance(raw_body, list) else [])

		raw_crop = entry.get("crop", [])
		crop_list = [raw_crop] if isinstance(raw_crop, str) and raw_crop else (list(raw_crop) if isinstance(raw_crop, list) else [])

		title_text = entry.get("title", "")
		if review and src_list:
			files_label = ", ".join(src_list)
			title_text = f"[{files_label}] {title_text}".strip()

		if slide_type == "split" or entry.get("variant"):
			encoded_srcs = [
				process_and_encode(folder, s, crop_list[i] if i < len(crop_list) else "")
				for i, s in enumerate(src_list)
			]
			compiled_slides.append({
				"type": "split",
				"onRender": entry.get("onRender") or default_on_render,
				"zoom": bool(entry.get("zoom", False)),
				"variant": entry.get("variant", "code|img" if code_text else "img"),
				"anim": entry.get("anim") or entry.get("animations") or default_anim,
				"title": title_text,
				"note": entry.get("note", ""),
				"body": body_list,
				"src": encoded_srcs,
				"codeTitle": code_title,
				"code": code_text
			})
		elif slide_type == "text" or not src_list:
			compiled_slides.append({
				"type": "text",
				"onRender": entry.get("onRender") or default_on_render,
				"zoom": bool(entry.get("zoom", False)),
				"anim": entry.get("anim") or entry.get("animations") or default_anim,
				"title": title_text,
				"note": entry.get("note", ""),
				"codeTitle": code_title,
				"code": code_text
			})
		else:
			crop_spec = crop_list[0] if crop_list else ""
			compiled_slides.append({
				"type": "image",
				"onRender": entry.get("onRender") or default_on_render,
				"zoom": bool(entry.get("zoom", False)),
				"anim": entry.get("anim") or entry.get("animations") or default_anim,
				"name": Path(src_list[0]).stem,
				"src": process_and_encode(folder, src_list[0], crop_spec),
				"title": title_text,
				"note": entry.get("note", ""),
				"codeTitle": code_title,
				"code": code_text
			})

	out_path = folder / out_html
	out_path.write_text(
		HTML_TEMPLATE.format(
			title=folder.name,
			extra_head="\n".join(head_tags),
			slides_json=json.dumps(compiled_slides).replace("</", "<\\/"),
			enable_grid_json=json.dumps(enable_grid),
		),
		encoding="utf-8",
	)

	print(f"Built {out_path} ({len(compiled_slides)} slides). Edit {manifest_path.name} to customize notes/text slides.")

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description="Compile folder images and slides.json into a portable HTML slideshow.")
	parser.add_argument("target", nargs="?", default=".", help="Folder containing slides.json and images")
	parser.add_argument("--grid", action="store_true", default=False, help="Enable the G key slide overview grid")
	parser.add_argument("--review", action="store_true", default=False, help="Show image filenames in titles for quick sorting")

	args = parser.parse_args()
	build_presentation(args.target, enable_grid=args.grid)
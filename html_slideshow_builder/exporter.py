import os
import re
import math
import json
import html
import base64
import shutil
import tempfile
import textwrap
import subprocess
from io import BytesIO
from pathlib import Path
from PIL import Image

from .dsl import parse_crop_spec, resolve_code
from .builder import _ordered_slide_blocks, highlight_code


_SLIDES_PDF_PAGINATOR_JS = """
<script>
window.addEventListener("load", function() {
	if (typeof slides !== "undefined") {
		for (let s of slides) {
			s.anim = "";
			s.ambient = "";
		}
		if (typeof renderSlide === "function") renderSlide(0);
	}

		function extractOverflowLines(preEl) {
		if (preEl.scrollHeight <= preEl.clientHeight + 2) return null;

		const allLines = preEl.innerHTML.split("\\n");
		if (allLines.length <= 1) return null;

		const cs = getComputedStyle(preEl);
		const lineHeight = parseFloat(cs.lineHeight) || 20;
		const padY = (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0);
		let cut = Math.min(allLines.length - 1, Math.max(1, Math.floor((preEl.clientHeight - padY) / lineHeight) - 1));

		preEl.innerHTML = allLines.slice(0, cut).join("\\n");
		while (cut > 1 && preEl.scrollHeight > preEl.clientHeight + 1) {
			cut--;
			preEl.innerHTML = allLines.slice(0, cut).join("\\n");
		}

		const rest = allLines.slice(cut).join("\\n");
		const tmp = document.createElement("div");
		tmp.innerHTML = rest;
		if (!tmp.textContent.trim()) return null;

		return rest;
	}


	const nextEl = document.querySelector('button[onclick="next()"]');
	const total = (typeof slides !== "undefined") ? slides.length : 0;
	const arr = [];

	for (let i = 0; i < total; i++) {
		const slideNodes = [];
		for (let node of document.body.children) {
			const tag = node.tagName.toLowerCase();
			if (
				tag !== "script" &&
				tag !== "style" &&
				tag !== "dialog" &&
				node.id !== "bar" &&
				node.id !== "grid-overlay" &&
				!node.id.includes("ambient") &&
				!node.classList.contains("particles") &&
				!node.classList.contains("sq-back") &&
				!node.classList.contains("sq-front") &&
				!node.classList.contains("controls")
			) {
				slideNodes.push(node.cloneNode(true));
			}
		}
		arr.push(slideNodes);
		if (nextEl && i < total - 1) nextEl.click();
	}

	document.body.innerHTML = "";
	document.body.style.cssText = "overflow:auto !important; height:auto !important; background:#111; margin:0; padding:0;";

	const printStyle = document.createElement("style");
	printStyle.textContent = `
		@page { size: 1280px 720px; margin: 0; }
		.pdf-page {
			width: 1280px !important;
			height: 719px !important;
			max-height: 719px !important;
			overflow: hidden !important;
			break-after: page !important;
			page-break-after: always !important;
			break-inside: avoid !important;
			position: relative !important;
			box-sizing: border-box !important;
		}
		.pdf-page * { opacity: 1 !important; transform: none !important; transition: none !important; }
		.copy-btn, button { display: none !important; }
		@media print {
			body > *:not(#print-root) { display: none !important; }
			#print-root { display: block !important; margin: 0 !important; padding: 0 !important; }
		}
	`;
	document.head.appendChild(printStyle);

	const printRoot = document.createElement("div");
	printRoot.id = "print-root";
	document.body.appendChild(printRoot);

	for (const set of arr) {
		for (const node of set) {
			node.classList.add("pdf-page");
			node.style.textWrap = "wrap";
			printRoot.appendChild(node);

			let currentCard = node;
			while (true) {
				const pres = Array.from(currentCard.querySelectorAll("pre"));
				let anyOverflow = false;
				const nextSlices = pres.map(pre => {
					pre.style.whiteSpace = "pre-wrap";
					pre.style.textWrap = "wrap";
					pre.style.overflowWrap = "break-word";
					pre.style.wordBreak = "break-all";
					pre.style.overflow = "hidden";
					const rest = extractOverflowLines(pre);
					if (rest !== null) anyOverflow = true;
					return rest;
				});
				if (!anyOverflow) break;

				const cn = currentCard.cloneNode(true);
				cn.classList.add("pdf-page");
				const nextPres = cn.querySelectorAll("pre");
				nextSlices.forEach((sliceHtml, idx) => {
					if (!nextPres[idx]) return;
					nextPres[idx].innerHTML = sliceHtml !== null
						? "<code>" + sliceHtml + "</code>"
						: "<code>// (continued from previous page)</code>";
				});
				printRoot.appendChild(cn);
				currentCard = cn;
			}
		}
	}
});
</script>
"""


PRINT_OVERRIDE_CSS = """
@media print {
	@page { size: 1920px 1080px; margin: 0; }
	html, body {
		margin: 0 !important;
		padding: 0 !important;
		overflow: visible !important;
		height: auto !important;
		-webkit-print-color-adjust: exact !important;
		print-color-adjust: exact !important;
	}
	.controls, #controls, #toolbar, .toolbar, #footer, footer, nav, .nav-bar, .bottom-bar, .particles, .sq-back, .sq-front, dialog {
		display: none !important;
	}
	.pdf-print-page {
		width: 1920px !important;
		height: 1080px !important;
		overflow: hidden !important;
		page-break-after: always !important;
		break-after: page !important;
		position: relative !important;
	}
	.pdf-print-page:last-child {
		page-break-after: auto !important;
		break-after: auto !important;
	}
	* {
		animation: none !important;
		transition: none !important;
		opacity: 1 !important;
	}
}
"""


def inject_print_css(html_text: str) -> str:
	"""Ensure @media print styles are present so Ctrl+P or headless Edge/Chrome prints clean 16:9 pages."""
	if "@media print" in html_text:
		return html_text
	tag = f'<style id="injected-print-css">{PRINT_OVERRIDE_CSS}</style>'
	if "</head>" in html_text:
		return html_text.replace("</head>", f"{tag}\n</head>", 1)
	return tag + html_text


def _find_system_browser() -> str | None:
	"""Locate Microsoft Edge, Google Chrome, or Chromium on Windows/macOS/Linux."""
	candidates = [
		shutil.which("msedge"),
		shutil.which("chrome"),
		shutil.which("google-chrome"),
		shutil.which("chromium"),
		shutil.which("chromium-browser"),
		r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
		r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
		r"C:\Program Files\Google\Chrome\Application\chrome.exe",
		r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
		os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
		"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
		"/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
	]
	for path in candidates:
		if path and Path(path).is_file():
			return str(path)
	return None


def _rasterize_svg_text_via_browser(svg_text: str) -> BytesIO | None:
	"""Render raw SVG markup to a true transparent PNG using Edge/Chrome <canvas> via --dump-dom."""
	browser_exe = _find_system_browser()

	if not browser_exe:
		return None

	with tempfile.TemporaryDirectory() as tmpdir:
		tmp = Path(tmpdir)
		html_file = tmp / "svg_canvas.html"
		safe_svg = svg_text.replace("</script>", "<\\/script>")
		html_file.write_text(
			f"""<!doctype html>
<html><body>
<script id="svg-src" type="image/svg+xml">{safe_svg}</script>
<div id="out"></div>
<script>
(async () => {{
	const outEl = document.getElementById("out");
	try {{
		const svgSource = document.getElementById("svg-src").textContent.trim();
		const doc = new DOMParser().parseFromString(svgSource, "image/svg+xml");
		const root = doc.documentElement;
		const vb = (root.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
		const origW = parseFloat(root.getAttribute("width")) || (vb.length === 4 ? vb[2] : 800);
		const origH = parseFloat(root.getAttribute("height")) || (vb.length === 4 ? vb[3] : 450);

		if (vb.length !== 4 || !vb.every(Number.isFinite)) {{
			root.setAttribute("viewBox", `0 0 ${{origW}} ${{origH}}`);
		}}

		const scale = Math.min(2, 1600 / Math.max(1, origW));
		const w = Math.round(origW * scale);
		const h = Math.round(origH * scale);


		root.setAttribute("width", String(w));
		root.setAttribute("height", String(h));
		const serialized = new XMLSerializer().serializeToString(root);
		const blobUrl = URL.createObjectURL(new Blob([serialized], {{ type: "image/svg+xml;charset=utf-8" }}));

		const img = new Image();
		await new Promise((resolve, reject) => {{
			img.onload = resolve;
			img.onerror = reject;
			img.src = blobUrl;
		}});

		const canvas = document.createElement("canvas");
		canvas.width = w;
		canvas.height = h;
		canvas.getContext("2d").drawImage(img, 0, 0, w, h);
		URL.revokeObjectURL(blobUrl);
		outEl.textContent = canvas.toDataURL("image/png");
	}} catch (e) {{
		outEl.textContent = "ERR:" + String(e);
	}}
}})();
</script>
</body></html>""",
			encoding="utf-8",
		)

		creationflags = 0x08000000 if os.name == "nt" else 0
		cmd = [
			browser_exe,
			"--headless=new",
			"--disable-gpu",
			"--no-sandbox",
			"--virtual-time-budget=2000",
			"--dump-dom",
			html_file.resolve().as_uri(),
		]
		res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore", creationflags=creationflags)
		m = re.search(r'<div id="out">(data:image/png;base64,[^<]+)</div>', res.stdout)
		if m:
			_, b64 = m.group(1).split(",", 1)
			out = BytesIO(base64.b64decode(b64))
			out.seek(0)
			return out
	return None


# def _apply_crop_and_resize(im: Image.Image, crop_spec: str = "") -> BytesIO:
	# if crop_spec:
		# spec = crop_spec.strip().lower()
		# W, H = im.size
		# box = None
		# edge_m = re.match(r"^(top|bottom|left|right)\s*:\s*(\d+(?:\.\d+)?)%?$", spec)
		# if edge_m:
			# edge = edge_m.group(1)
			# pct = min(100.0, max(1.0, float(edge_m.group(2)))) / 100.0
			# if edge == "top":
				# box = (0, 0, W, int(H * pct))
			# elif edge == "bottom":
				# box = (0, int(H * (1.0 - pct)), W, H)
			# elif edge == "left":
				# box = (0, 0, int(W * pct), H)
			# elif edge == "right":
				# box = (int(W * (1.0 - pct)), 0, W, H)
		# else:
			# nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", spec)]
			# if len(nums) >= 4:
				# x_pct, y_pct, w_pct, h_pct = nums[:4]
				# left = int(W * max(0.0, x_pct) / 100.0)
				# top = int(H * max(0.0, y_pct) / 100.0)
				# right = int(W * min(100.0, x_pct + w_pct) / 100.0)
				# bottom = int(H * min(100.0, y_pct + h_pct) / 100.0)
				# if right > left and bottom > top:
					# box = (left, top, right, bottom)
		# if box:
			# im = im.crop(box)

	# im.thumbnail((1920, 1080), Image.Resampling.LANCZOS)
	# out = BytesIO()
	# im.convert("RGBA").save(out, format="PNG")
	# out.seek(0)
	# return out
def _apply_crop_and_resize(im: Image.Image, crop_spec: str = "") -> BytesIO:
	box = parse_crop_spec(crop_spec, *im.size)
	if box:
		im = im.crop(box)

	im.thumbnail((1920, 1080), Image.Resampling.LANCZOS)
	out = BytesIO()
	im.convert("RGBA").save(out, format="PNG")
	out.seek(0)
	return out

def _crop_image_bytes(folder: Path, rel_name: str, crop_spec: str = "") -> BytesIO | None:
	if not rel_name:
		return None

	if rel_name.startswith("data:image/svg+xml"):
		from urllib.parse import unquote
		_, payload = rel_name.split(",", 1)
		svg_text = base64.b64decode(payload).decode("utf-8", errors="ignore") if ";base64" in rel_name[:30] else unquote(payload)
		svg_png = _rasterize_svg_text_via_browser(svg_text)
		if svg_png:
			with Image.open(svg_png) as im:
				return _apply_crop_and_resize(im, crop_spec)
		return None

	if rel_name.startswith("data:image/"):
		_, b64 = rel_name.split(",", 1)
		buf = BytesIO(base64.b64decode(b64))
		with Image.open(buf) as im:
			return _apply_crop_and_resize(im, crop_spec)

	img_path = (folder / rel_name).resolve()
	if not img_path.is_file():
		webp_cand = (folder / "build" / (Path(rel_name).stem + ".webp")).resolve()
		if webp_cand.is_file():
			img_path = webp_cand
		else:
			return None

	if img_path.suffix.lower() == ".svg":
		svg_text = img_path.read_text(encoding="utf-8", errors="ignore")
		svg_png = _rasterize_svg_text_via_browser(svg_text)
		if svg_png:
			with Image.open(svg_png) as im:
				return _apply_crop_and_resize(im, crop_spec)
		print(f"Warning: Skipping SVG in PPTX export: {rel_name}")
		return None

	with Image.open(img_path) as im:
		return _apply_crop_and_resize(im, crop_spec)

def _parse_hex_colors(color_str: str) -> list[tuple[int, int, int]]:
	matches = re.findall(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})", color_str or "")
	out = []
	for h in matches:
		if len(h) == 3:
			h = "".join(c * 2 for c in h)
		out.append((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)))
	return out or [(17, 17, 17)]


# --- Symbolic Variant DSL Parser ---

def _split_top_level(expr: str, sep: str) -> list[str]:
	parts, buf, depth = [], [], 0
	for ch in expr:
		if ch == "(":
			depth += 1
			buf.append(ch)
		elif ch == ")":
			depth = max(0, depth - 1)
			buf.append(ch)
		elif ch == sep and depth == 0:
			parts.append("".join(buf).strip())
			buf = []
		else:
			buf.append(ch)
	if buf:
		parts.append("".join(buf).strip())
	return [p for p in parts if p]


def _extract_weight(token: str) -> tuple[str, float, bool]:
	tok = token.strip()
	is_auto = False
	weight = 1.0

	m_row = re.search(r"::(auto|\d+(?:\.\d+)?)\s*$", tok, flags=re.IGNORECASE)
	if m_row:
		val = m_row.group(1).lower()
		if val == "auto":
			is_auto = True
			weight = 0.24
		else:
			weight = float(val)
		tok = tok[:m_row.start()].strip()

	m_col = re.search(r"(?<!:):(\d+(?:\.\d+)?)\s*$", tok)
	if m_col:
		weight = float(m_col.group(1))
		tok = tok[:m_col.start()].strip()

	return tok, max(0.05, weight), is_auto


def _parse_variant_node(expr: str) -> dict:
	expr = expr.strip()
	while expr.startswith("(") and expr.endswith(")"):
		depth, balanced = 0, True
		for i, ch in enumerate(expr):
			if ch == "(":
				depth += 1
			elif ch == ")":
				depth -= 1
				if depth == 0 and i < len(expr) - 1:
					balanced = False
					break
		if balanced and depth == 0:
			expr = expr[1:-1].strip()
		else:
			break

	cols = _split_top_level(expr, "|")
	if len(cols) > 1:
		children = []
		for c in cols:
			clean, w, _ = _extract_weight(c)
			node = _parse_variant_node(clean)
			node["weight"] = w
			children.append(node)
		return {"dir": "col", "children": children}

	rows = _split_top_level(expr, "/")
	if len(rows) > 1:
		children = []
		for r in rows:
			clean, w, is_auto = _extract_weight(r)
			node = _parse_variant_node(clean)
			node["weight"] = w
			node["auto"] = is_auto
			children.append(node)
		return {"dir": "row", "children": children}

	clean, w, is_auto = _extract_weight(expr)
	kind = clean.lower()
	if kind == "image":
		kind = "img"
	if kind not in {"code", "img", "text"}:
		kind = "text"
	return {"dir": "leaf", "kind": kind, "weight": w, "auto": is_auto}


def _layout_boxes(node: dict, left: float, top: float, width: float, height: float, gap: float) -> list[tuple[str, float, float, float, float]]:
	if node["dir"] == "leaf":
		return [(node["kind"], left, top, width, height)]

	children = node["children"]
	n = len(children)
	total_weight = sum(c["weight"] for c in children)
	boxes = []

	if node["dir"] == "col":
		avail_w = max(0.1, width - gap * (n - 1))
		cur_x = left
		for c in children:
			cw = avail_w * (c["weight"] / total_weight)
			boxes.extend(_layout_boxes(c, cur_x, top, cw, height, gap))
			cur_x += cw + gap
	else:
		avail_h = max(0.1, height - gap * (n - 1))
		cur_y = top
		for c in children:
			ch = avail_h * (c["weight"] / total_weight)
			boxes.extend(_layout_boxes(c, left, cur_y, width, ch, gap))
			cur_y += ch + gap

	return boxes


# --- Syntax Highlighting & Rich HTML Run Helpers for PowerPoint ---

_CODE_TOKEN_RE = re.compile(
	r"""(?P<comment>//[^\n]*|#[^\n]*|/\*[\s\S]*?\*/)"""
	r"""|(?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)"""
	r"""|(?P<keyword>\b(?:def|class|return|import|from|if|elif|else|for|while|try|except|finally|with|as|pass|break|continue|lambda|yield|async|await|function|const|let|var|new|switch|case|default|export|interface|type|public|private|static|void|int|float|bool|string|true|false|null|None|True|False)\b)"""
	r"""|(?P<number>\b\d+(?:\.\d+)?\b)"""
)

_TOKEN_COLORS = {
	"comment": (113, 113, 122),
	"string": (74, 222, 128),
	"keyword": (96, 165, 250),
	"number": (251, 191, 36),
	"plain": (228, 228, 231),
}


def _disable_spellcheck(run):
	"""Remove red spellcheck squiggles on code runs in PowerPoint."""
	try:
		run.font.language_id = 0
		rPr = run._r.get_or_add_rPr()
		rPr.set("dirty", "0")
		rPr.set("err", "0")
		rPr.set("smtClean", "0")
	except Exception:
		pass


def _add_highlighted_code_line(paragraph, line: str, font_pt, RGBColor):
	expanded = line.replace("\t", "    ")
	pos = 0
	for m in _CODE_TOKEN_RE.finditer(expanded):
		if m.start() > pos:
			r = paragraph.add_run()
			r.text = expanded[pos:m.start()]
			r.font.name = "Consolas"
			r.font.size = font_pt
			r.font.color.rgb = RGBColor(*_TOKEN_COLORS["plain"])
			_disable_spellcheck(r)

		kind = m.lastgroup or "plain"
		r = paragraph.add_run()
		r.text = m.group(0)
		r.font.name = "Consolas"
		r.font.size = font_pt
		r.font.color.rgb = RGBColor(*_TOKEN_COLORS[kind])
		_disable_spellcheck(r)
		pos = m.end()

	if pos < len(expanded) or not expanded:
		r = paragraph.add_run()
		r.text = expanded[pos:] if pos < len(expanded) else " "
		r.font.name = "Consolas"
		r.font.size = font_pt
		r.font.color.rgb = RGBColor(*_TOKEN_COLORS["plain"])
		_disable_spellcheck(r)


def _compute_code_font_pt(lines: list[str], box_w_in: float, box_h_in: float, has_header: bool) -> float:
	"""Pick a monospace font size that fits both width (wrapped lines) and height inside the card."""
	usable_w = max(1.0, box_w_in - 0.36)
	usable_h = max(0.8, box_h_in - (0.55 if has_header else 0.28))

	for pt in [12.0, 11.0, 10.0, 9.0, 8.0, 7.0, 6.5, 6.0]:
		char_w_in = (pt * 0.60) / 72.0
		line_h_in = (pt * 1.28) / 72.0
		cols = max(12, int(usable_w / char_w_in))
		wrapped_lines = sum(max(1, math.ceil(len(ln.replace("\t", "    ")) / cols)) for ln in lines)
		if wrapped_lines * line_h_in <= usable_h:
			return pt
	return 6.0


_INLINE_HTML_RE = re.compile(r"(<(?:strong|b|em|i|code|u)>[\s\S]*?</(?:strong|b|em|i|code|u)>)", flags=re.IGNORECASE)


def _populate_rich_html(text_frame, raw_html: str, base_pt: float, Pt, RGBColor):
	from pptx.enum.text import PP_ALIGN
	"""Convert basic HTML (<p>, <ul>/<li>, <h1-h3>, <strong>, <em>, <code>) into styled PowerPoint runs."""
	cleaned = html.unescape(raw_html).strip()
	blocks = re.split(r"</(?:p|div|li|h[1-6])>|<br\s*/?>", cleaned, flags=re.IGNORECASE)
	first_para = True

	for blk in blocks:
		blk = blk.strip()
		if not blk:
			continue

		is_bullet = bool(re.search(r"<li\b", blk, flags=re.IGNORECASE))
		is_heading = bool(re.search(r"<h[1-6]\b", blk, flags=re.IGNORECASE))
		blk_no_outer = re.sub(r"</?(?:ul|ol|li|p|div|h[1-6])[^>]*>", "", blk, flags=re.IGNORECASE).strip()
		if not blk_no_outer:
			continue

		p = text_frame.paragraphs[0] if first_para else text_frame.add_paragraph()
		p.alignment = PP_ALIGN.LEFT
		first_para = False
		p.space_after = Pt(5)

		if is_bullet:
			b_run = p.add_run()
			b_run.text = "•  "
			b_run.font.size = Pt(base_pt)
			b_run.font.bold = True
			b_run.font.color.rgb = RGBColor(96, 165, 250)

		tokens = _INLINE_HTML_RE.split(blk_no_outer)
		for tok in tokens:
			if not tok:
				continue
			m = re.match(r"^<(strong|b|em|i|code|u)>([\s\S]*?)</\1>$", tok, flags=re.IGNORECASE)
			if m:
				tag = m.group(1).lower()
				inner = re.sub(r"<[^>]+>", "", m.group(2))
				r = p.add_run()
				r.text = inner
				r.font.size = Pt(base_pt + 3 if is_heading else base_pt)
				if tag in {"strong", "b"} or is_heading:
					r.font.bold = True
					r.font.color.rgb = RGBColor(255, 255, 255)
				elif tag in {"em", "i"}:
					r.font.italic = True
					r.font.color.rgb = RGBColor(212, 212, 216)
				elif tag == "code":
					r.font.name = "Consolas"
					r.font.color.rgb = RGBColor(125, 211, 252)
					_disable_spellcheck(r)
				else:
					r.font.color.rgb = RGBColor(228, 228, 231)
			else:
				plain = re.sub(r"<[^>]+>", "", tok)
				if plain:
					r = p.add_run()
					r.text = plain
					r.font.size = Pt(base_pt + 3 if is_heading else base_pt)
					r.font.bold = is_heading
					r.font.color.rgb = RGBColor(255, 255, 255) if is_heading else RGBColor(228, 228, 231)


def _split_text_to_fit(raw_html: str, box_w_in: float, box_h_in: float, base_pt: float) -> tuple[str, str]:
	"""Split plain/basic HTML text into (fits_now, overflow_rest) based on box dimensions."""
	plain = re.sub(r"<br\s*/?>", "\n", html.unescape(raw_html), flags=re.IGNORECASE)
	plain = re.sub(r"</(?:p|div|li|h[1-6])>", "\n", plain, flags=re.IGNORECASE)
	plain = re.sub(r"<[^>]+>", "", plain).strip()
	if not plain:
		return "", ""

	usable_w = max(1.0, box_w_in - 0.40)
	usable_h = max(0.5, box_h_in - 0.24)
	char_w_in = (base_pt * 0.52) / 72.0
	line_h_in = (base_pt * 1.35) / 72.0

	cols = max(12, int(usable_w / char_w_in))
	max_lines = max(2, int(usable_h / line_h_in))

	# Wrap paragraph by paragraph so existing line breaks are preserved
	wrapped_lines = list()
	for para in plain.splitlines():
		if not para.strip():
			wrapped_lines.append("")
		else:
			wrapped_lines.extend(textwrap.wrap(para, width=cols) or [""])

	if len(wrapped_lines) <= max_lines:
		return raw_html, ""

	head = "\n".join(wrapped_lines[:max_lines]).strip()
	tail = "\n".join(wrapped_lines[max_lines:]).strip()
	return head, tail


def _paginate_slides(folder: Path, raw_slides: list[dict]) -> list[dict]:
	"""Clone full slide layouts onto continuation slides whenever text or code panes overflow."""
	paginated = list()

	for entry in raw_slides:
		# Resolve code once upfront so cloning works cleanly across continuation pages
		init_codes, init_code_titles = resolve_code(folder, entry)
		raw_src = entry.get("src", list())
		init_srcs = [raw_src] if isinstance(raw_src, str) and raw_src else (list(raw_src) if isinstance(raw_src, list) else list())
		raw_crop = entry.get("crop", list())
		init_crops = [raw_crop] if isinstance(raw_crop, str) and raw_crop else (list(raw_crop) if isinstance(raw_crop, list) else list())
		raw_body = entry.get("body", list())
		init_bodies = [raw_body] if isinstance(raw_body, str) and raw_body else (list(raw_body) if isinstance(raw_body, list) else list())

		base_slide = dict(entry)
		base_slide.pop("codeFile", None)
		base_slide["code"] = init_codes
		base_slide["codeTitle"] = init_code_titles
		base_slide["src"] = init_srcs
		base_slide["crop"] = init_crops
		base_slide["body"] = init_bodies

		queue = [base_slide]
		is_cont = False

		while queue:
			cur = queue.pop(0)
			if is_cont and cur.get("title"):
				cur["title"] = f"{cur['title']} (cont.)"

			top_in = 0.86 if cur.get("title") else 0.45
			if cur.get("note"):
				top_in += 0.42
			content_h_in = 6.92 - top_in
			content_w_in = 13.333 - 1.10

			codes = list(cur.get("code", list()))
			code_titles = list(cur.get("codeTitle", list()))
			srcs = list(cur.get("src", list()))
			bodies = list(cur.get("body", list()))

			variant_str = cur.get("variant", "")
			if not variant_str:
				parts = (["code"] * len(codes)) + (["img"] * len(srcs)) + (["text"] * len(bodies))
				variant_str = " | ".join(parts)

			if not variant_str:
				paginated.append(cur)
				continue

			tree = _parse_variant_node(variant_str)
			placed = _layout_boxes(tree, 0.55, top_in, content_w_in, content_h_in, 0.24)

			# Prepare next-page buffers: non-overflowing panes stay cloned as-is
			next_bodies = list(bodies)
			next_codes = list(codes)
			next_code_titles = list(code_titles)
			has_overflow = False

			t_idx = c_idx = 0
			for kind, bx, by, bw, bh in placed:
				if kind == "text" and t_idx < len(bodies):
					base_pt = 13.5 if bh < 2.2 else 16.0
					fit_txt, rest_txt = _split_text_to_fit(str(bodies[t_idx]), bw, bh, base_pt)
					bodies[t_idx] = fit_txt
					if rest_txt:
						next_bodies[t_idx] = rest_txt
						has_overflow = True
					else:
						next_bodies[t_idx] = "// (continued from previous slide)"
					t_idx += 1

				elif kind == "code" and c_idx < len(codes):
					lines = codes[c_idx].splitlines()
					lbl = code_titles[c_idx] if c_idx < len(code_titles) else ""
					usable_h = max(0.8, bh - (0.55 if lbl else 0.28))
					max_code_lines = max(4, int(usable_h / ((8.0 * 1.28) / 72.0)))
					if len(lines) > max_code_lines:
						codes[c_idx] = "\n".join(lines[:max_code_lines])
						next_codes[c_idx] = "\n".join(lines[max_code_lines:])
						if lbl and not lbl.endswith("(cont.)"):
							next_code_titles[c_idx] = f"{lbl} (cont.)"
						has_overflow = True
					c_idx += 1

			cur["body"] = bodies
			cur["code"] = codes
			cur["codeTitle"] = code_titles
			paginated.append(cur)

			if has_overflow:
				cloned_next = dict(cur)
				cloned_next["title"] = entry.get("title", "")
				cloned_next["body"] = next_bodies
				cloned_next["code"] = next_codes
				cloned_next["codeTitle"] = next_code_titles
				queue.insert(0, cloned_next)
				is_cont = True

	return paginated



def _make_nav_button(slide, left_in, top_in, width_in, height_in, label, target_slide, active=False):
	"""Create an AutoShape button with a native slide-jump click action for LibreOffice Impress / PowerPoint."""
	from pptx.util import Inches, Pt
	from pptx.dml.color import RGBColor
	from pptx.enum.shapes import MSO_SHAPE
	from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

	btn = slide.shapes.add_shape(
		MSO_SHAPE.ROUNDED_RECTANGLE,
		Inches(left_in),
		Inches(top_in),
		Inches(width_in),
		Inches(height_in),
	)
	btn.adjustments[0] = 0.2
	btn.fill.solid()
	btn.fill.fore_color.rgb = RGBColor(2, 132, 199) if active else RGBColor(39, 39, 42)
	btn.line.color.rgb = RGBColor(56, 189, 248) if active else RGBColor(63, 63, 70)
	btn.line.width = Pt(1)

	# Native OOXML slide jump (works in LibreOffice Impress F5 Slide Show mode)
	if target_slide is not None:
		btn.click_action.target_slide = target_slide

	# Center text and prevent wrapping inside narrow buttons
	tf = btn.text_frame
	tf.word_wrap = False
	tf.vertical_anchor = MSO_ANCHOR.MIDDLE
	tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

	p = tf.paragraphs[0]
	p.alignment = PP_ALIGN.CENTER
	p.text = label
	p.font.size = Pt(10)
	p.font.bold = active
	p.font.color.rgb = RGBColor(255, 255, 255) if active else RGBColor(228, 228, 231)
	return btn


def add_navigation_bar(slide, slide_idx, content_slides, grid_slide, notes_slide=None, title_txt=""):
	"""Attach the bottom navigation bar to a slide."""
	from pptx.util import Inches, Pt
	from pptx.dml.color import RGBColor
	from pptx.enum.shapes import MSO_SHAPE
	from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

	total = len(content_slides)
	bar_h = 0.48
	bar_y = 7.5 - bar_h

	# Dark footer bar background
	bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(bar_y), Inches(13.333), Inches(bar_h))
	bar.fill.solid()
	bar.fill.fore_color.rgb = RGBColor(24, 24, 27)
	bar.line.color.rgb = RGBColor(39, 39, 42)

	# Buttons: (label, target_slide, width_in, is_active)
	buttons = [
		("◀ Prev", content_slides[max(0, slide_idx - 1)], 0.85, False),
		("Next ▶", content_slides[min(total - 1, slide_idx + 1)], 0.85, False),
		("Notes (N)", notes_slide, 1.02, notes_slide is not None),
		("Grid (G)", grid_slide, 0.92, False),
	]

	cur_x = 0.22
	btn_h = 0.32
	btn_y = bar_y + (bar_h - btn_h) / 2

	for label, target, w, is_active in buttons:
		_make_nav_button(slide, cur_x, btn_y, w, btn_h, label, target, active=is_active)
		cur_x += w + 0.10

	# Right-aligned counter ("1 / 3")
	cnt = slide.shapes.add_textbox(Inches(12.25), Inches(btn_y), Inches(0.85), Inches(btn_h))
	ctf = cnt.text_frame
	ctf.word_wrap = False
	ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
	cp = ctf.paragraphs[0]
	cp.alignment = PP_ALIGN.RIGHT
	cp.text = f"{slide_idx + 1} / {total}"
	cp.font.size = Pt(10.5)
	cp.font.color.rgb = RGBColor(161, 161, 170)


def _add_template_controls(
	slide,
	slide_idx: int,
	title_txt: str,
	content_slides: list,
	grid_slide,
	notes_slide,
	Inches,
	Pt,
	RGBColor,
	MSO_SHAPE,
	MSO_ANCHOR,
	PP_ALIGN,
):
	"""Replicate the first 4 buttons of template.html with native PowerPoint click actions."""
	total = len(content_slides)
	bar_h = 0.48
	bar_y = 7.5 - bar_h

	# Full-width dark bottom bar
	bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(bar_y), Inches(13.333), Inches(bar_h))
	bar.fill.solid()
	bar.fill.fore_color.rgb = RGBColor(24, 24, 27)
	bar.line.color.rgb = RGBColor(39, 39, 42)
	bar.line.width = Pt(1)

	# First 4 buttons only
	buttons = [
		("◀ Prev", content_slides[max(0, slide_idx - 1)], 0.85, False),
		("Next ▶", content_slides[min(total - 1, slide_idx + 1)], 0.85, False),
		("Notes (N)", notes_slide, 1.02, bool(notes_slide)),
		("Grid (G)", grid_slide, 0.92, False),
	]

	cur_x = 0.22
	btn_h = 0.32
	btn_y = bar_y + (bar_h - btn_h) / 2

	for label, target, btn_w, is_active in buttons:
		btn = slide.shapes.add_shape(
			MSO_SHAPE.ROUNDED_RECTANGLE,
			Inches(cur_x),
			Inches(btn_y),
			Inches(btn_w),
			Inches(btn_h),
		)
		btn.adjustments[0] = 0.18
		btn.fill.solid()
		btn.fill.fore_color.rgb = RGBColor(2, 132, 199) if is_active else RGBColor(39, 39, 42)
		btn.line.color.rgb = RGBColor(56, 189, 248) if is_active else RGBColor(63, 63, 70)
		btn.line.width = Pt(1)

		if target is not None:
			btn.click_action.target_slide = target

		btf = btn.text_frame
		btf.word_wrap = False
		btf.vertical_anchor = MSO_ANCHOR.MIDDLE
		btf.margin_left = btf.margin_right = btf.margin_top = btf.margin_bottom = 0
		bp = btf.paragraphs[0]
		bp.alignment = PP_ALIGN.CENTER
		bp.text = label
		bp.font.size = Pt(10)
		bp.font.bold = is_active
		bp.font.color.rgb = RGBColor(255, 255, 255) if is_active else RGBColor(228, 228, 231)

		cur_x += btn_w + 0.10

	# Right-aligned slide counter (e.g. "3 / 3")
	cnt_w = 0.75
	cnt_x = 13.333 - 0.25 - cnt_w
	cnt_box = slide.shapes.add_textbox(Inches(cnt_x), Inches(btn_y), Inches(cnt_w), Inches(btn_h))
	ctf = cnt_box.text_frame
	ctf.word_wrap = False
	ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
	ctf.margin_left = ctf.margin_right = ctf.margin_top = ctf.margin_bottom = 0
	cp = ctf.paragraphs[0]
	cp.alignment = PP_ALIGN.RIGHT
	cp.text = f"{slide_idx + 1} / {total}"
	cp.font.size = Pt(10.5)
	cp.font.color.rgb = RGBColor(161, 161, 170)

	# Right-aligned slide title next to counter
	clean_title = re.sub(r"<[^>]+>", "", title_txt or "").strip()
	if clean_title:
		tit_w = 4.2
		tit_x = cnt_x - tit_w - 0.20
		tit_box = slide.shapes.add_textbox(Inches(tit_x), Inches(btn_y), Inches(tit_w), Inches(btn_h))
		ttf = tit_box.text_frame
		ttf.word_wrap = False
		ttf.vertical_anchor = MSO_ANCHOR.MIDDLE
		ttf.margin_left = ttf.margin_right = ttf.margin_top = ttf.margin_bottom = 0
		tp = ttf.paragraphs[0]
		tp.alignment = PP_ALIGN.RIGHT
		tp.text = clean_title
		tp.font.size = Pt(10.5)
		tp.font.color.rgb = RGBColor(212, 212, 216)

def _build_article_markup(compiled_slides: list[dict], deck_title: str) -> str:
	"""Generate standalone HTML for the continuous article (with TOC, ↑ Top links, and .page-break divs)."""
	esc_deck = html.escape(deck_title)
	toc_items = []
	sections = []

	for idx, slide in enumerate(compiled_slides, 1):
		anchor_id = f"slide-{idx}"
		raw_title = (slide.get("title") or f"Slide {idx}").strip()
		title = raw_title if re.match(r"^\d+\.", raw_title) else f"{idx}. {raw_title}"
		plain_title = html.escape(re.sub(r"<[^>]+>", "", title).strip())
		toc_items.append(f'<li><a href="#{anchor_id}">{plain_title}</a></li>')

		note = slide.get("note", "")
		parts = [
			f'<div class="sec-head"><h2 id="{anchor_id}">{title}</h2>'
			f'<a class="back-top" href="#top" title="Back to Contents">&uarr; Top</a></div>'
		]
		if note:
			parts.append(f'<div class="note">{note}</div>')

		for kind, label, val in _ordered_slide_blocks(slide):
			if kind == "text" and val:
				parts.append(f'<div class="text-block">{val}</div>')
			elif kind == "code" and val:
				hdr = f'<div class="code-hdr">{html.escape(label)}</div>' if label else ""
				parts.append(f'<div class="code-wrap">{hdr}<pre><code>{highlight_code(val)}</code></pre></div>')
			elif kind == "img" and val:
				parts.append(f'<figure><img src="{html.escape(val)}" alt="{plain_title}" /></figure>')

		sections.append(f'<section class="slide-article">{"".join(parts)}</section>')
		if idx < len(compiled_slides):
			sections.append('<div class="page-break"></div>')

	toc_html = f"""
	<nav class="toc">
		<h3>Contents</h3>
		<ul>{"".join(toc_items)}</ul>
	</nav>
	<div class="page-break"></div>
	""" if toc_items else ""

	return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{esc_deck} — Article</title>
<style>
	@page {{ size: A4 portrait; margin: 18mm; }}
	html {{ scroll-behavior: smooth; }}
	body {{
		font-family: "Segoe UI", Helvetica, Arial, sans-serif;
		line-height: 1.6;
		color: #1e293b;
		background: #f8fafc;
		max-width: 880px;
		margin: 0 auto;
		padding: 32px 20px;
	}}
	header.doc-top {{
		border-bottom: 2px solid #cbd5e1;
		padding-bottom: 14px;
		margin-bottom: 24px;
	}}
	header.doc-top h1 {{ margin: 0; font-size: 28px; color: #0f172a; }}
	.toc {{
		background: #ffffff;
		border: 1px solid #e2e8f0;
		border-radius: 8px;
		padding: 18px 24px;
		margin-bottom: 26px;
	}}
	.toc h3 {{ margin: 0 0 10px 0; font-size: 16px; color: #0f172a; text-transform: uppercase; letter-spacing: 0.04em; }}
	.toc ul {{ margin: 0; padding-left: 20px; columns: 2; column-gap: 28px; }}
	.toc li {{ margin-bottom: 6px; break-inside: avoid; }}
	.toc a {{ color: #0369a1; text-decoration: none; }}
	.toc a:hover {{ text-decoration: underline; }}
	.slide-article {{
		background: #ffffff;
		border: 1px solid #e2e8f0;
		border-radius: 8px;
		padding: 22px 24px;
		margin-bottom: 22px;
	}}
	.sec-head {{
		display: flex;
		justify-content: space-between;
		align-items: baseline;
		gap: 12px;
		margin-bottom: 6px;
	}}
	.sec-head h2 {{ margin: 0; font-size: 20px; color: #0f172a; }}
	.back-top {{
		font-size: 12px;
		color: #64748b;
		text-decoration: none;
		white-space: nowrap;
	}}
	.back-top:hover {{ color: #0369a1; text-decoration: underline; }}
	.note {{ color: #475569; font-style: italic; margin: 0 0 14px 0; }}
	.text-block {{ white-space: pre-wrap; margin: 10px 0; }}
	.note pre, .text-block pre {{
		background: transparent;
		color: inherit;
		padding: 0;
		font-family: inherit;
		white-space: pre-wrap;
	}}
	.code-wrap {{ margin: 12px 0; break-inside: avoid; }}
	.code-hdr {{
		background: #1e293b;
		color: #94a3b8;
		font-family: Consolas, Courier, monospace;
		font-size: 12px;
		padding: 5px 12px;
		border-radius: 6px 6px 0 0;
	}}
	.code-wrap pre {{
		margin: 0;
		background: #0f172a;
		color: #e2e8f0;
		padding: 12px 14px;
		border-radius: 6px;
		overflow-x: auto;
		font-family: Consolas, Courier, monospace;
		font-size: 13px;
		line-height: 1.45;
	}}
	.code-hdr + pre {{ border-radius: 0 0 6px 6px; }}
	.tok-comment {{ color: #64748b; font-style: italic; }}
	.tok-string  {{ color: #86efac; }}
	.tok-keyword {{ color: #7dd3fc; font-weight: 600; }}
	.tok-number  {{ color: #fda4af; }}
	.tok-func    {{ color: #fde047; }}
	figure {{ margin: 14px 0 4px 0; text-align: center; break-inside: avoid; }}
	figure img {{ max-width: 100%; height: auto; border-radius: 6px; border: 1px solid #cbd5e1; }}
	.page-break {{ display: none; }}
	@media print {{
		body {{ background: #fff; padding: 0; max-width: 100%; }}
		.back-top {{ display: none !important; }}
		.toc {{ border: 1px solid #cbd5e1; }}
		.slide-article {{ border: none; padding: 4px 0; margin-bottom: 0; }}
		.page-break {{
			display: block;
			page-break-after: always;
			break-after: page;
			height: 0;
			margin: 0;
			padding: 0;
		}}
		.code-wrap pre {{ background: #f8fafc; color: #0f172a; border: 1px solid #cbd5e1; white-space: pre-wrap; }}
		.tok-comment {{ color: #64748b; }}
		.tok-string  {{ color: #15803d; }}
		.tok-keyword {{ color: #0369a1; }}
		.tok-number  {{ color: #be123c; }}
		.tok-func    {{ color: #b45309; }}
	}}
</style>
</head>
<body id="top">
	<header class="doc-top"><h1>{esc_deck}</h1></header>
	{toc_html}
	{''.join(sections)}
</body>
</html>"""

def export_article_html(compiled_slides: list[dict], deck_title: str, out_path: Path):
	"""Write the continuous single-page HTML article to disk."""
	doc = _build_article_markup(compiled_slides, deck_title)
	out_path.write_text(doc, encoding="utf-8")
	print(f"Built {out_path} ({len(compiled_slides)} sections).")

def export_pdf_browser(
	compiled_slides: list[dict],
	deck_title: str,
	pdf_path: Path,
	pdf_mode: str = "article",
	deck_html: str = ""
):
	"""Render either 'article' or paginated 1280x720 'slides' to vector PDF via system Edge/Chrome."""
	browser_exe = _find_system_browser()
	if not browser_exe:
		print("Error: Could not find Edge, Chrome, or Chromium on PATH or standard install folders.")
		return

	if pdf_mode == "slides" and deck_html:
		html_str = deck_html.replace("</body>", _SLIDES_PDF_PAGINATOR_JS + "\n</body>")
	else:
		html_str = _build_article_markup(compiled_slides, deck_title)

	with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tmp:
		tmp.write(html_str)
		tmp_html_path = Path(tmp.name)

	try:
		cmd = [
			browser_exe,
			"--headless=new",
			"--disable-gpu",
			"--no-pdf-header-footer",
			"--window-size=1280,720",
			f"--print-to-pdf={pdf_path.resolve()}",
			tmp_html_path.resolve().as_uri(),
		]
		creationflags = 0x08000000 if os.name == "nt" else 0
		subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=creationflags)
		print(f"Built {pdf_path} (mode={pdf_mode}) via {Path(browser_exe).name}.")
	finally:
		try:
			tmp_html_path.unlink()
		except OSError:
			pass

def export_pptx(target_dir, out_pptx="presentation.pptx", pptx_mode="editable", compiled_slides=None, deck_html=""):
	"""Export slides.json into a styled 16:9 PowerPoint deck with Prev/Next/Notes/Grid controls."""
	try:
		from pptx import Presentation
		from pptx.util import Inches, Pt
		from pptx.dml.color import RGBColor
		from pptx.enum.shapes import MSO_SHAPE
		from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
	except ImportError as exc:
		raise RuntimeError("python-pptx is not installed. Run: pip install python-pptx") from exc

	folder = Path(target_dir).resolve()
	pptx_path = folder / out_pptx
	deck_title = folder.name
	if pptx_mode == "editable":

		manifest_path = folder / "slides.json"

		raw_data = json.loads(manifest_path.read_text(encoding="utf-8"))
		if isinstance(raw_data, dict):
			bg_raw = raw_data.get("background", "#111111")
			audio_raw = raw_data.get("audio", "")
			raw_slides = raw_data.get("slides", list())
		else:
			bg_raw = "#111111"
			audio_raw = ""
			raw_slides = raw_data

		# Expand any overflowing text/code panes onto continuation slides BEFORE building nav links
		raw_slides = _paginate_slides(folder, raw_slides)
		prs = Presentation()
		prs.slide_width = Inches(13.333)
		prs.slide_height = Inches(7.5)
		blank_layout = prs.slide_layouts[6]

		# Pre-allocate content slides first so Slide 1 opens on your deck, followed by the Grid slide
		content_slides = [prs.slides.add_slide(blank_layout) for _ in raw_slides]
		grid_slide = prs.slides.add_slide(blank_layout)

		base_bg_colors = _parse_hex_colors(bg_raw)
		g_fill = grid_slide.background.fill
		g_fill.solid()
		g_fill.fore_color.rgb = RGBColor(*base_bg_colors[0])

		g_title = grid_slide.shapes.add_textbox(Inches(0.55), Inches(0.28), Inches(11.7), Inches(0.60))
		gtf = g_title.text_frame
		gtf.word_wrap = True
		gp = gtf.paragraphs[0]
		gp.text = f"{folder.name} — Slide Grid (Click any card to jump)"
		gp.font.size = Pt(22)
		gp.font.bold = True
		gp.font.color.rgb = RGBColor(244, 244, 245)

		# Populate Grid Cards
		if raw_slides:
			cols = 4 if len(raw_slides) <= 16 else 5
			rows = math.ceil(len(raw_slides) / cols)
			gap_g = 0.20
			grid_w = 13.333 - 1.10
			grid_h = 7.10 - 1.05
			card_w = (grid_w - gap_g * (cols - 1)) / cols
			card_h = min(1.45, (grid_h - gap_g * max(0, rows - 1)) / max(1, rows))

			for idx, entry in enumerate(raw_slides):
				r, c = divmod(idx, cols)
				cx = Inches(0.55 + c * (card_w + gap_g))
				cy = Inches(1.05 + r * (card_h + gap_g))

				card = grid_slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, cx, cy, Inches(card_w), Inches(card_h))
				card.adjustments[0] = 0.04
				card.fill.solid()
				card.fill.fore_color.rgb = RGBColor(26, 28, 36)
				card.line.color.rgb = RGBColor(56, 62, 78)
				card.line.width = Pt(1)
				card.click_action.target_slide = content_slides[idx]

				ctf = card.text_frame
				ctf.vertical_anchor = MSO_ANCHOR.TOP
				ctf.word_wrap = True
				ctf.margin_left = Inches(0.14)
				ctf.margin_right = Inches(0.14)
				ctf.margin_top = Inches(0.10)

				p_num = ctf.paragraphs[0]
				p_num.text = f"Slide {idx + 1}"
				p_num.font.size = Pt(10)
				p_num.font.bold = True
				p_num.font.color.rgb = RGBColor(96, 165, 250)

				p_tit = ctf.add_paragraph()
				raw_t = re.sub(r"<[^>]+>", "", entry.get("title", "")).strip()
				p_tit.text = raw_t or "(Untitled)"
				p_tit.font.size = Pt(12 if rows <= 4 else 10)
				p_tit.font.color.rgb = RGBColor(244, 244, 245)

		# Render Each Content Slide + Subtitle + Bottom Controls
		for slide_idx, entry in enumerate(raw_slides):
			slide = content_slides[slide_idx]

			slide_bg_colors = _parse_hex_colors(entry.get("background", bg_raw))
			fill = slide.background.fill
			if len(slide_bg_colors) >= 2 and "gradient" in str(entry.get("background", bg_raw)).lower():
				fill.gradient()
				fill.gradient_angle = 135.0
				fill.gradient_stops[0].color.rgb = RGBColor(*slide_bg_colors[0])
				fill.gradient_stops[1].color.rgb = RGBColor(*slide_bg_colors[-1])
			else:
				fill.solid()
				fill.fore_color.rgb = RGBColor(*slide_bg_colors[0])

			if slide_idx == 0 and isinstance(audio_raw, str) and audio_raw and (folder / audio_raw).is_file():
				audio_file = (folder / audio_raw).resolve()
				try:
					slide.shapes.add_movie(
						str(audio_file),
						Inches(12.35),
						Inches(0.28),
						Inches(0.45),
						Inches(0.45),
						mime_type="audio/mpeg" if audio_file.suffix.lower() == ".mp3" else "audio/wav",
					)
				except Exception:
					pass

			note_txt = entry.get("note", "")
			clean_note = re.sub(r"<[^>]+>", "", note_txt).strip()
			notes_slide = None
			if clean_note:
				slide.notes_slide.notes_text_frame.text = clean_note
				notes_slide = prs.slides.add_slide(blank_layout)
				n_fill = notes_slide.background.fill
				n_fill.solid()
				n_fill.fore_color.rgb = RGBColor(*slide_bg_colors[0])

				n_hdr = notes_slide.shapes.add_textbox(Inches(0.55), Inches(0.35), Inches(10.0), Inches(0.6))
				np_h = n_hdr.text_frame.paragraphs[0]
				np_h.text = f"Speaker Notes — {re.sub(r'<[^>]+>', '', entry.get('title', f'Slide {slide_idx + 1}'))}"
				np_h.font.size = Pt(20)
				np_h.font.bold = True
				np_h.font.color.rgb = RGBColor(56, 189, 248)

				n_card = notes_slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.10), Inches(12.23), Inches(5.65))
				n_card.fill.solid()
				n_card.fill.fore_color.rgb = RGBColor(26, 28, 36)
				n_card.line.color.rgb = RGBColor(56, 62, 78)
				ntf = n_card.text_frame
				ntf.word_wrap = True
				ntf.margin_left = ntf.margin_right = Inches(0.25)
				ntf.margin_top = Inches(0.20)
				np_b = ntf.paragraphs[0]
				np_b.text = clean_note
				np_b.font.size = Pt(16)
				np_b.font.color.rgb = RGBColor(228, 228, 231)

				_add_template_controls(
					notes_slide, slide_idx, entry.get("title", ""), content_slides, grid_slide, slide,
					Inches, Pt, RGBColor, MSO_SHAPE, MSO_ANCHOR, PP_ALIGN
				)

			_add_template_controls(
				slide, slide_idx, entry.get("title", ""), content_slides, grid_slide, notes_slide,
				Inches, Pt, RGBColor, MSO_SHAPE, MSO_ANCHOR, PP_ALIGN
			)

			# Title + Note as Subtitle
			title_txt = entry.get("title", "")
			top_in = 0.45
			if title_txt:
				t_box = slide.shapes.add_textbox(Inches(0.55), Inches(0.26), Inches(11.7), Inches(0.50))
				tf = t_box.text_frame
				tf.vertical_anchor = MSO_ANCHOR.TOP
				tf.word_wrap = True
				tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
				p = tf.paragraphs[0]
				p.text = re.sub(r"<[^>]+>", "", title_txt)
				p.font.size = Pt(24)
				p.font.bold = True
				p.font.color.rgb = RGBColor(244, 244, 245)
				top_in = 0.86

			if clean_note:
				sub_box = slide.shapes.add_textbox(Inches(0.55), Inches(top_in), Inches(11.7), Inches(0.36))
				stf = sub_box.text_frame
				stf.vertical_anchor = MSO_ANCHOR.TOP
				stf.word_wrap = True
				stf.margin_left = stf.margin_top = stf.margin_right = stf.margin_bottom = 0
				sp = stf.paragraphs[0]
				sp.text = clean_note
				sp.font.size = Pt(13)
				sp.font.color.rgb = RGBColor(161, 161, 170)
				top_in += 0.42

			content_h_in = 6.92 - top_in
			margin_x_in = 0.55
			content_w_in = 13.333 - margin_x_in * 2
			gap_in = 0.24

			codes, code_titles = resolve_code(folder, entry)
			raw_src = entry.get("src", [])
			srcs = [raw_src] if isinstance(raw_src, str) and raw_src else (list(raw_src) if isinstance(raw_src, list) else [])
			raw_crop = entry.get("crop", list())
			crops = [raw_crop] if isinstance(raw_crop, str) and raw_crop else (list(raw_crop) if isinstance(raw_crop, list) else list())
			raw_body = entry.get("body", list())
			bodies = [raw_body] if isinstance(raw_body, str) and raw_body else (list(raw_body) if isinstance(raw_body, list) else list())

			code_q = [(code_titles[i] if i < len(code_titles) else "", codes[i]) for i in range(len(codes))]
			img_q = [(srcs[i], crops[i] if i < len(crops) else "") for i in range(len(srcs))]
			text_q = [str(b) for b in bodies if str(b).strip()]

			variant_str = entry.get("variant", "")
			if not variant_str:
				parts = list()
				if code_q:
					parts.extend(["code"] * len(code_q))
				if img_q:
					parts.extend(["img"] * len(img_q))
				if text_q:
					parts.extend(["text"] * len(text_q))
				variant_str = " | ".join(parts)

			if not variant_str:
				continue

			tree = _parse_variant_node(variant_str)
			placed = _layout_boxes(tree, margin_x_in, top_in, content_w_in, content_h_in, gap_in)

			for kind, bx, by, bw, bh in placed:
				left = Inches(bx)
				top = Inches(by)
				pane_w = Inches(bw)
				pane_h = Inches(bh)

				if kind == "code" and code_q:
					label, code_str = code_q.pop(0)
					card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, pane_w, pane_h)
					card.adjustments[0] = 0.015
					card.fill.solid()
					card.fill.fore_color.rgb = RGBColor(22, 24, 30)
					card.line.color.rgb = RGBColor(56, 62, 78)
					card.line.width = Pt(1)

					tf = card.text_frame
					tf.vertical_anchor = MSO_ANCHOR.TOP
					tf.word_wrap = True
					tf.margin_left = Inches(0.18)
					tf.margin_right = Inches(0.18)
					tf.margin_top = Inches(0.12)
					tf.margin_bottom = Inches(0.10)

					lines = code_str.splitlines() or [""]
					pt_val = _compute_code_font_pt(lines, bw, bh, bool(label))
					font_pt = Pt(pt_val)

					first_p = True
					if label:
						hp = tf.paragraphs[0]
						first_p = False
						hp.space_after = Pt(4)
						hr = hp.add_run()
						hr.text = label
						hr.font.name = "Consolas"
						hr.font.size = Pt(10.5)
						hr.font.bold = True
						hr.font.color.rgb = RGBColor(125, 211, 252)
						_disable_spellcheck(hr)

					for ln in lines:
						cp = tf.paragraphs[0] if first_p else tf.add_paragraph()
						first_p = False
						cp.space_before = Pt(0)
						cp.space_after = Pt(0)
						_add_highlighted_code_line(cp, ln, font_pt, RGBColor)

				elif kind == "img" and img_q:
					src_rel, crop_spec = img_q.pop(0)
					img_stream = _crop_image_bytes(folder, src_rel, crop_spec)
					if img_stream:
						with Image.open(img_stream) as pil_im:
							iw, ih = pil_im.size
						img_stream.seek(0)
						scale = min(pane_w / iw, pane_h / ih)
						draw_w = int(iw * scale)
						draw_h = int(ih * scale)
						img_left = int(left + (pane_w - draw_w) / 2)
						img_top = int(top + (pane_h - draw_h) / 2)
						slide.shapes.add_picture(img_stream, img_left, img_top, width=draw_w, height=draw_h)

				elif kind == "text":
					html_val = text_q.pop(0) if text_q else ""
					if html_val:
						card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, pane_w, pane_h)
						card.adjustments[0] = 0.02
						card.fill.solid()
						card.fill.fore_color.rgb = RGBColor(26, 28, 36)
						card.line.color.rgb = RGBColor(56, 62, 78)
						card.line.width = Pt(1)
						tf = card.text_frame
						tf.vertical_anchor = MSO_ANCHOR.TOP
						tf.word_wrap = True
						tf.margin_left = Inches(0.2)
						tf.margin_right = Inches(0.2)
						tf.margin_top = Inches(0.12)
						base_pt = 13.5 if bh < 2.2 else 16.0
						_populate_rich_html(tf, html_val, base_pt, Pt, RGBColor)

		out_path = folder / out_pptx
		prs.save(str(out_path))
		print(f"Exported {out_path} ({len(content_slides)} content slides + 1 grid slide).")
		return out_path

	# Default: 'snapshot' mode -> build temporary 1280x720 PDF, rasterize pages, insert into PPTX
	try:
		import pypdfium2 as pdfium
	except ImportError:
		print("Error: pypdfium2 is not installed. Run: pip install pypdfium2")
		return

	with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_pdf:
		tmp_pdf_path = Path(tmp_pdf.name)

	try:
		export_pdf_browser(compiled_slides, deck_title, tmp_pdf_path, pdf_mode="slides", deck_html=deck_html)
		if not tmp_pdf_path.is_file() or tmp_pdf_path.stat().st_size == 0:
			return

		prs = Presentation()
		prs.slide_width = Inches(13.333)   # 1280px at 96 DPI
		prs.slide_height = Inches(7.5)     # 720px at 96 DPI
		blank_layout = prs.slide_layouts[6]

		pdf_doc = pdfium.PdfDocument(str(tmp_pdf_path))
		for page_idx in range(len(pdf_doc)):
			page = pdf_doc[page_idx]
			# scale=2 renders crisp 2560x1440 Retina-grade slide images
			bitmap = page.render(scale=2)
			pil_img = bitmap.to_pil()
			img_buf = BytesIO()
			pil_img.save(img_buf, format="PNG")
			img_buf.seek(0)

			slide = prs.slides.add_slide(blank_layout)
			slide.shapes.add_picture(img_buf, Inches(0), Inches(0), width=prs.slide_width, height=prs.slide_height)
		pdf_doc.close()

		prs.save(str(pptx_path))
		print(f"Built {pptx_path} ({len(prs.slides)} slides, mode=snapshot).")
	finally:
		try:
			tmp_pdf_path.unlink()
		except OSError:
			pass
			
			
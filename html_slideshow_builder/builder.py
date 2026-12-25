'''
/*  Visit my other projects on github  */
/* https://github.com/josipdrazin/html-slideshow-builder */
/* https://github.com/josipdrazin/npp-edge-dock */
/* https://github.com/josipdrazin/jn-npp-ui */
/* https://github.com/josipdrazin/npui-json-inspector */
/* https://github.com/josipdrazin/npui-outliner-ext */
'''

import re
import json
import base64
import mimetypes
import struct
import os
import shutil
import subprocess
import tempfile
import time
import html as html_lib
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from PIL import Image
from .presets import AMBIENT_PRESETS
from .dsl import parse_variant, parse_crop_spec, resolve_code


_TOKEN_RE = re.compile(
	r"(?P<comment>//[^\n]*|#[^\n]*|/\*[\s\S]*?\*/|<!--[\s\S]*?-->)"
	r"|(?P<string>\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)"
	r"|(?P<keyword>\b(?:def|class|return|import|from|as|if|elif|else|for|while|in|is|not|and|or|try|except|finally|with|async|await|yield|lambda|pass|break|continue|True|False|None|function|const|let|var|new|typeof|instanceof|switch|case|default|throw|catch|this|super|extends|export|default|public|private|static|void|int|float|bool|string|struct|enum|null|undefined|true|false)\b)"
	r"|(?P<number>\b0x[\da-fA-F]+\b|\b\d+(?:\.\d+)?\b)"
	r"|(?P<func>\b[a-zA-Z_]\w*(?=\s*\())"
)

def highlight_code(code: str) -> str:
	"""Single-pass HTML-safe syntax highlighter for Python, JS, C-like, and config snippets."""
	out = []
	last = 0
	for m in _TOKEN_RE.finditer(code):
		if m.start() > last:
			out.append(html_lib.escape(code[last:m.start()]))
		kind = m.lastgroup
		tok = html_lib.escape(m.group(0))
		out.append(f'<span class="tok-{kind}">{tok}</span>')
		last = m.end()
	if last < len(code):
		out.append(html_lib.escape(code[last:]))
	return "".join(out)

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
		box = parse_crop_spec(crop_spec, *im.size)
		if box:
			im = im.crop(box)

		im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)

		buf = BytesIO()
		if use_webp:
			im.save(buf, format="WEBP", quality=85, method=4)
			mime = "image/webp"
		else:
			im.save(buf, format="PNG", optimize=True)
			mime = "image/png"

		b64 = base64.b64encode(buf.getvalue()).decode("ascii")
		return f"data:{mime};base64,{b64}"

def _ordered_slide_blocks(slide: dict) -> list[tuple[str, str, str]]:
	"""Return ordered list of (kind, title, content) blocks following the slide's variant string."""
	def _as_list(val) -> list:
		if not val:
			return []
		return list(val) if isinstance(val, list) else [val]

	variant = slide.get("variant", "")
	bodies = _as_list(slide.get("body", []))
	codes = _as_list(slide.get("code", []))
	code_titles = _as_list(slide.get("codeTitle", []))
	srcs = _as_list(slide.get("src", []))

	# Match 'code', 'img', 'image', or 'text' tokens even when followed by :weight or ::auto
	tokens = re.findall(r"(?<![a-zA-Z0-9_-])(code|img|image|text)(?![a-zA-Z0-9_-])", variant.lower())
	tokens = ["img" if t == "image" else t for t in tokens]
	if not tokens:
		tokens = (["text"] * len(bodies)) + (["code"] * len(codes)) + (["img"] * len(srcs))

	blocks = []
	b_i = c_i = s_i = 0
	for tok in tokens:
		if tok == "text" and b_i < len(bodies):
			blocks.append(("text", "", bodies[b_i]))
			b_i += 1
		elif tok == "code" and c_i < len(codes):
			c_title = code_titles[c_i] if c_i < len(code_titles) else ""
			blocks.append(("code", c_title, codes[c_i]))
			c_i += 1
		elif tok == "img" and s_i < len(srcs):
			blocks.append(("img", "", srcs[s_i]))
			s_i += 1

	# Append any remaining items not explicitly listed in variant
	while b_i < len(bodies):
		blocks.append(("text", "", bodies[b_i]))
		b_i += 1
	while c_i < len(codes):
		c_title = code_titles[c_i] if c_i < len(code_titles) else ""
		blocks.append(("code", c_title, codes[c_i]))
		c_i += 1
	while s_i < len(srcs):
		blocks.append(("img", "", srcs[s_i]))
		s_i += 1

	return blocks

def build_presentation(
	target_dir: str,
	out_html: str = "",
	enable_grid: bool = False,
	review: bool = False,
	template: str = "",
	out_article: str = "",
	out_pdf: str = "",
	pdf_mode: str = "article",
	out_pptx: str = "",
	pptx_mode: str = "snapshot"
):

	exts = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}
	folder = Path(target_dir).resolve()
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
		default_bg = raw_data.get("background", "#111111")
		ambient_raw = raw_data.get("ambient", "")
		scripts = raw_data.get("scripts", [])
		init_script = raw_data.get("initScript", "")
		raw_slides = raw_data.get("slides", [])
	else:
		default_anim = ""
		default_on_render = ""
		default_bg = "#111111"
		ambient_raw = ""
		scripts = []
		init_script = ""
		raw_slides = raw_data

	# Resolve preset name, file path (.html), or inline HTML snippet
	audio_raw = raw_data.get("audio", "") if isinstance(raw_data, dict) else ""
	if isinstance(audio_raw, dict):
		audio_src = audio_raw
	elif isinstance(audio_raw, str) and audio_raw.strip().lower() == "synth":
		audio_src = "synth"
	elif audio_raw and (folder / audio_raw).is_file():
		a_path = (folder / audio_raw).resolve()
		a_mime = mimetypes.guess_type(a_path.name)[0] or "audio/mpeg"
		audio_src = f"data:{a_mime};base64," + base64.b64encode(a_path.read_bytes()).decode("ascii")
	else:
		audio_src = audio_raw


	if isinstance(ambient_raw, str):
		key = ambient_raw.strip()
		if key.lower() in AMBIENT_PRESETS:
			ambient_html = AMBIENT_PRESETS[key.lower()]
		elif key.endswith(".html") and (folder / key).is_file():
			ambient_html = (folder / key).read_text(encoding="utf-8", errors="ignore")
		else:
			ambient_html = key
	else:
		ambient_html = ""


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
			variant_str = entry.get("variant", "code|img" if code_text else "img")
			compiled_slides.append({
				"type": "split",
				"onRender": entry.get("onRender") or default_on_render,
				"zoom": bool(entry.get("zoom", False)),
				"variant": variant_str,
				"layout": parse_variant(variant_str),
				"anim": entry.get("anim") or entry.get("animations") or default_anim,
				"title": title_text,
				"note": entry.get("note", ""),
				"body": body_list,
				"src": encoded_srcs,
				"codeTitle": code_title,
				"code": code_text
			})
        elif slide_type == "gallery":
			encoded_srcs = [
				process_and_encode(folder, s, crop_list[i] if i < len(crop_list) else "")
				for i, s in enumerate(src_list)
			]
			compiled_slides.append({
				"type": "gallery",
				"onRender": entry.get("onRender") or default_on_render,
				"zoom": bool(entry.get("zoom", False)),
				"anim": entry.get("anim") or entry.get("animations") or default_anim,
				"title": title_text,
				"note": entry.get("note", ""),
				"src": encoded_srcs,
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

	tpl_choice = template or (raw_data.get("template", "") if isinstance(raw_data, dict) else "")
	if tpl_choice:
		cand = (folder / tpl_choice).resolve()
		if not cand.is_file():
			cand = Path(__file__).with_name(tpl_choice)
		template_path = cand
	else:
		template_path = Path(__file__).with_name("template.html")
	html_out = template_path.read_text(encoding="utf-8")
	html_out = (
		html_out
		.replace("__TITLE__", folder.name)
		.replace("__BACKGROUND__", default_bg)
		.replace("__AMBIENT__", ambient_html)
		.replace("__EXTRA_HEAD__", "\n".join(head_tags))
		.replace("__SLIDES_JSON__", json.dumps(compiled_slides).replace("</", "<\\/"))
		.replace("__ENABLE_GRID__", json.dumps(enable_grid))
		.replace("__AUDIO_SRC__", json.dumps(audio_src))
	)


	out_path = Path(out_html).resolve() if out_html else (folder / "presentation.html").resolve()
	if not out_path.parent.is_dir():
		raise FileNotFoundError(
			f'Output directory "{out_path.parent}" does not exist. Create it first or pass an existing directory.'
		)
	out_path.write_text(html_out, encoding="utf-8")
	print(f"Built {out_path} ({len(compiled_slides)} slides). Edit {manifest_path.name} to customize notes/text slides.")
	return out_path, compiled_slides, html_out
	# if out_article:
		# out_article = out_article if isinstance(out_article, str) else out_path.stem+"-article.html"
		# export_article_html(compiled_slides, folder.name, folder / out_article)
	# if out_pdf:
		# out_pdf = out_pdf if isinstance(out_pdf, str) else out_path.stem+f"-{pdf_mode}.pdf"
		# export_pdf_browser(compiled_slides, folder.name, folder / out_pdf, pdf_mode=pdf_mode, deck_html=html_out)
	# if out_pptx:
		# out_pptx = out_pptx if isinstance(out_pptx, str) else out_path.stem+f"-{pptx_mode}.pptx"
		# export_pptx_browser(compiled_slides, folder.name, folder / out_pptx, pptx_mode=pptx_mode, deck_html=html_out)
		

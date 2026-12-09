import re
import json
import base64
import mimetypes
import math
import wave
import struct
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from PIL import Image

AMBIENT_PRESETS = {
	"leaves": """<div class="particles">
	<span style="left: 10%; animation-duration: 9s; animation-delay: 0s;">🍂</span>
	<span style="left: 30%; animation-duration: 12s; animation-delay: -3s;">🍃</span>
	<span style="left: 55%; animation-duration: 8s; animation-delay: -5s;">🍂</span>
	<span style="left: 80%; animation-duration: 11s; animation-delay: -2s;">🍁</span>
</div>
<style>
	.particles { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 9999; }
	.particles span { position: absolute; top: -10%; font-size: 24px; animation: fall linear infinite; }
	@keyframes fall {
		0%   { transform: translateY(0) translateX(0) rotate(0deg); }
		50%  { transform: translateY(55vh) translateX(35px) rotate(180deg); }
		100% { transform: translateY(115vh) translateX(-20px) rotate(360deg); }
	}
</style>""",

	"snow": """<div class="particles"></div><div class="sq-back" aria-hidden="true">
  <svg viewBox="0 0 140 140" width="110" height="110">
    <!-- Tail (wags gently) -->
    <g id="sq-tail">
      <path d="M42 112 C8 95, 8 42, 46 36 C62 34, 66 54, 52 66 C66 66, 70 90, 54 105 Z" fill="#b45309"/>
      <path d="M38 104 C18 88, 18 54, 44 48 C54 47, 56 60, 46 68 C55 69, 57 86, 46 98 Z" fill="#d97706"/>
    </g>

    <!-- Waving Left Arm (pivots at shoulder) -->
    <g id="sq-wave-arm">
      <path d="M84 82 C98 72, 112 58, 116 46 C119 39, 110 35, 105 42 C99 52, 88 64, 78 72 Z" fill="#c2410c"/>
      <!-- Little fingers/paw pad -->
      <circle cx="112" cy="42" r="5.5" fill="#9a3412"/>
    </g>

    <!-- Torso & Belly -->
    <ellipse cx="72" cy="96" rx="22" ry="26" fill="#c2410c"/>
    <ellipse cx="76" cy="99" rx="13" ry="18" fill="#fed7aa"/>

    <!-- Head & Happy Expression -->
    <circle cx="74" cy="64" r="19" fill="#c2410c"/>
    <ellipse cx="60" cy="48" rx="5" ry="9" transform="rotate(-15 60 48)" fill="#9a3412"/>
    <!-- Happy curved eye -->
    <path d="M78 60 Q82 55 86 60" stroke="#111" stroke-width="2.6" stroke-linecap="round" fill="none"/>
    <circle cx="92" cy="66" r="2.6" fill="#451a03"/>
    <!-- Smile -->
    <path d="M84 71 Q88 75 91 71" stroke="#451a03" stroke-width="2" stroke-linecap="round" fill="none"/>

    <!-- Santa Hat -->
    <path d="M57 51 C59 27, 85 23, 96 40 L87 51 Z" fill="#dc2626"/>
    <path d="M94 36 C103 40, 105 51, 99 58" stroke="#dc2626" stroke-width="7.5" stroke-linecap="round" fill="none"/>
    <rect x="54" y="47" width="38" height="7.5" rx="3.75" transform="rotate(6 73 50)" fill="#f8fafc"/>
    <circle cx="99" cy="59" r="5.5" fill="#f8fafc"/>
  </svg>
</div>

<!-- LAYER 2: Gripping Paw (z-index: 3, sits ON TOP of the stage edge) -->
<div class="sq-front" aria-hidden="true">
  <svg viewBox="0 0 140 140" width="110" height="110">
    <!-- Paw wrapping over the stage corner -->
    <ellipse cx="88" cy="92" rx="8.5" ry="5.5" transform="rotate(-22 88 92)" fill="#9a3412"/>
    <circle cx="93" cy="89" r="2.2" fill="#7c2d12"/>
    <circle cx="95" cy="92" r="2.2" fill="#7c2d12"/>
    <circle cx="93" cy="95" r="2.2" fill="#7c2d12"/>
  </svg>
</div>
<style>
	.particles { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 9999; }
	.particles span {
		position: absolute; top: -15%; color: #fff; line-height: 1.8;
		text-shadow: 0 0 8px rgba(255, 255, 255, 0.7);
		animation: fall linear infinite;
	}
	.particles span i { display: block; font-style: normal; transform: translateX(12px) scale(0.75); opacity: 0.65; }
	@keyframes fall {
		0%   { transform: translateY(0) translateX(0) rotate(0deg); }
		50%  { transform: translateY(58vh) translateX(30px) rotate(180deg); }
		100% { transform: translateY(120vh) translateX(-20px) rotate(360deg); }
	}
	.sq-back, .sq-front {
    position: fixed;
    top: 0;
    left: 0;
    width: 110px;
    height: 110px;
    pointer-events: none;
    transform-origin: bottom right;
    animation: sq-peek 10s ease-in-out infinite;
  }

  .sq-back  { z-index: 1; } /* Behind stage (z-index: 2) */
  .sq-front { z-index: 3; } /* In front of stage edge */

  #sq-wave-arm {
    transform-box: fill-box;
    transform-origin: 15% 85%; /* Shoulder joint */
    animation: sq-wave 0.45s ease-in-out infinite alternate;
  }

  #sq-tail {
    transform-box: fill-box;
    transform-origin: 80% 90%; /* Base of tail */
    animation: sq-tail-wag 1.4s ease-in-out infinite alternate;
  }

  @keyframes sq-wave {
    from { transform: rotate(-14deg); }
    to   { transform: rotate(22deg); }
  }

  @keyframes sq-tail-wag {
    from { transform: rotate(-5deg); }
    to   { transform: rotate(6deg); }
  }

  @keyframes sq-peek {
    0%, 50%, 100% {
      transform: translate(-36px, -42px) rotate(-18deg);
      opacity: 1;
    }
    60%, 92% {
      transform: translate(22px, 22px) rotate(-32deg);
      opacity: 0;
    }
  }


</style>
<script>
	const flakes = ['❄\\uFE0E', '❅', '❆'];
	document.querySelector('.particles').innerHTML = Array.from({ length: 30 }, () => {
		const g = flakes[Math.floor(Math.random() * flakes.length)];
		const left = (Math.random() * 100).toFixed(1);
		const size = (12 + Math.random() * 16).toFixed(0);
		const dur = (7 + Math.random() * 10).toFixed(1);
		const delay = (-Math.random() * 15).toFixed(1);
		const opacity = (0.4 + Math.random() * 0.6).toFixed(2);
		return `<span style="left:${left}%;font-size:${size}px;opacity:${opacity};animation-duration:${dur}s;animation-delay:${delay}s">${g}<i>${g}</i></span>`;
	}).join('');
	const sqParts = document.querySelectorAll('.sq-back, .sq-front');
	const pinSquirrel = () => {
		if (!sqParts.length) return;
		const host = ['#split-slide', '#text-slide', '#slide', '#stage']
			.map(sel => document.querySelector(sel))
			.find(el => el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().width > 200);
		if (host) {
			if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
			host.style.zIndex = '2';
			const r = host.getBoundingClientRect();
			sqParts.forEach(el => {
				el.style.left = `${r.left-20}px`;
				el.style.top = `${r.top}px`;
			});
		}
	};

	pinSquirrel();
	window.addEventListener('resize', pinSquirrel);
	new MutationObserver(pinSquirrel).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['style', 'class'] });


</script>""",
	"starfield": """<div class="particles"></div>
<style>
	.particles { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 1; }
	.particles span {
		position: absolute; border-radius: 50%; background: #ffffff;
		animation: twinkle ease-in-out infinite alternate;
	}
	@keyframes twinkle {
		0%   { opacity: 0.12; transform: scale(0.8); }
		100% { opacity: 0.85; transform: scale(1.2); }
	}
</style>
<script>
	document.querySelector('.particles').innerHTML = Array.from({ length: 55 }, () => {
		const left = (Math.random() * 100).toFixed(1);
		const top = (Math.random() * 100).toFixed(1);
		const size = (1 + Math.random() * 2.2).toFixed(1);
		const dur = (1.8 + Math.random() * 3.2).toFixed(1);
		const delay = (-Math.random() * 4).toFixed(1);
		return `<span style="left:${left}%;top:${top}%;width:${size}px;height:${size}px;animation-duration:${dur}s;animation-delay:${delay}s"></span>`;
	}).join('');
</script>""",

	"confetti": """<div class="particles"></div>
<style>
	.particles { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 9999; }
	.particles span {
		position: absolute; top: -8%; width: 8px; height: 14px; border-radius: 2px;
		animation: confetti-fall linear infinite;
	}
	@keyframes confetti-fall {
		0%   { transform: translateY(0) translateX(0) rotateZ(0deg) rotateY(0deg); }
		50%  { transform: translateY(55vh) translateX(28px) rotateZ(180deg) rotateY(180deg); }
		100% { transform: translateY(115vh) translateX(-22px) rotateZ(360deg) rotateY(360deg); }
	}
</style>
<script>
	const colors = ['#4fc3f7', '#4ade80', '#facc15', '#f472b6', '#a78bfa', '#fb923c'];
	document.querySelector('.particles').innerHTML = Array.from({ length: 36 }, () => {
		const c = colors[Math.floor(Math.random() * colors.length)];
		const left = (Math.random() * 100).toFixed(1);
		const dur = (5 + Math.random() * 6).toFixed(1);
		const delay = (-Math.random() * 10).toFixed(1);
		return `<span style="left:${left}%;background:${c};animation-duration:${dur}s;animation-delay:${delay}s"></span>`;
	}).join('');
</script>""",

}

def make_synth_wav_uri(duration_sec: float = 4.0, sample_rate: int = 22050) -> str:
	"""Generate a self-contained looping bass + arpeggio WAV data URI for testing the audio visualizer."""
	buf = BytesIO()
	with wave.open(buf, "wb") as wf:
		wf.setnchannels(1)
		wf.setsampwidth(2)
		wf.setframerate(sample_rate)

		frames = bytearray()
		bass_notes = [65.41, 65.41, 82.41, 98.00]      # C2, C2, E2, G2 (drives slide jump)
		arp_notes = [261.63, 329.63, 392.00, 523.25]   # C4, E4, G4, C5 (lights up mid/high bars)

		for i in range(int(duration_sec * sample_rate)):
			t = i / sample_rate
			beat_pos = (t * 2.0) % 1.0
			step_idx = int(t * 2.0)

			b_freq = bass_notes[step_idx % len(bass_notes)]
			a_freq = arp_notes[int(t * 4.0) % len(arp_notes)]

			b_env = max(0.0, 1.0 - beat_pos * 1.35)
			a_env = max(0.0, 1.0 - ((t * 4.0) % 1.0) * 1.6)

			bass = 0.65 * b_env * math.sin(2.0 * math.pi * b_freq * t)
			arp = 0.25 * a_env * math.sin(2.0 * math.pi * a_freq * t)
			sample = int(max(-32767, min(32767, (bass + arp) * 22000)))
			frames.extend(struct.pack("<h", sample))

		wf.writeframes(bytes(frames))

	return "data:audio/wav;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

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


def resolve_code(folder: Path, entry: dict) -> tuple[list[str], list[str]]:
	raw_code = entry.get("code", [])
	raw_file = entry.get("codeFile", [])
	raw_lines = entry.get("codeLines", [])
	raw_region = entry.get("codeRegion", [])
	raw_title = entry.get("codeTitle", [])

	if not raw_file and not raw_code:
		return [], []

	if not raw_file:
		codes = [raw_code] if isinstance(raw_code, str) else list(raw_code)
		titles = [raw_title] if isinstance(raw_title, str) else list(raw_title)
		return codes, titles

	files = [raw_file] if isinstance(raw_file, str) else list(raw_file)
	lines_list = [raw_lines] if isinstance(raw_lines, str) else list(raw_lines)
	regions_list = [raw_region] if isinstance(raw_region, str) else list(raw_region)
	titles_list = [raw_title] if isinstance(raw_title, str) else list(raw_title)

	out_codes, out_titles = [], []
	for idx, f_rel in enumerate(files):
		src_path = (folder / f_rel).resolve()
		title_val = titles_list[idx] if idx < len(titles_list) else Path(f_rel).name
		out_titles.append(title_val)

		if not src_path.is_file():
			print(f"Warning: codeFile not found: {f_rel}")
			out_codes.append(f"// File not found: {f_rel}")
			continue

		lines = src_path.read_text(encoding="utf-8", errors="replace").splitlines()
		reg_spec = regions_list[idx] if idx < len(regions_list) else ""
		line_spec = lines_list[idx] if idx < len(lines_list) else ""

		if reg_spec:
			extracted, in_reg = [], False
			for ln in lines:
				if not in_reg and f"#region {reg_spec}" in ln:
					in_reg = True
					continue
				if in_reg:
					if "#endregion" in ln:
						break
					extracted.append(ln)
			lines = extracted
		elif line_spec:
			included, excluded = set(), set()
			for part in str(line_spec).split(","):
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

		out_codes.append("\n".join(lines))

	return out_codes, out_titles


def build_presentation(img_dir: str, out_html: str = "presentation.html", enable_grid: bool = False, review: bool = False, template: str = ""):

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
	if isinstance(audio_raw, str) and audio_raw.strip().lower() == "synth":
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


	out_path = folder / out_html
	out_path.write_text(html_out, encoding="utf-8")
	print(f"Built {out_path} ({len(compiled_slides)} slides). Edit {manifest_path.name} to customize notes/text slides.")

import os
import json
import time
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .builder import build_presentation
from .exporter import export_article_html, export_pdf_browser, export_pptx
from .presets import AMBIENT_PRESETS

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}
CODE_EXTS = {".py", ".js", ".ts", ".html", ".css", ".json", ".c", ".cpp", ".rs", ".go", ".java", ".sh", ".sql"}
AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac"}


def scan_target_folder(folder: Path, ignore_names: set[str]) -> dict:
	images, code_files, audio_files = [], [], []

	def _walk(dir_path: Path):
		try:
			with os.scandir(dir_path) as entries:
				for entry in entries:
					if entry.name.startswith(".") or entry.name in {"__pycache__", "build", "dist", "node_modules"}:
						continue
					full = Path(entry.path)
					if entry.is_dir():
						_walk(full)
					elif entry.is_file() and entry.name not in ignore_names and not entry.name.endswith("-article.html"):
						rel = full.relative_to(folder).as_posix()
						ext = full.suffix.lower()
						if ext in IMAGE_EXTS:
							images.append(rel)
						elif ext in CODE_EXTS:
							code_files.append(rel)
						elif ext in AUDIO_EXTS:
							audio_files.append(rel)
		except OSError:
			pass

	_walk(folder)
	return {
		"images": sorted(images),
		"codeFiles": sorted(code_files),
		"audioFiles": sorted(audio_files),
	}


def folder_fingerprint(folder: Path, ignore_names: set[str]) -> dict[str, float]:
	snap = {}
	ignore_suffixes = ("~", ".tmp", ".bak", ".swp", ".pdf", ".pptx")

	def _walk(dir_path: Path):
		try:
			with os.scandir(dir_path) as entries:
				for entry in entries:
					if entry.name.startswith(".") or entry.name in {"__pycache__", "build", "dist", "node_modules"}:
						continue
					full = Path(entry.path)
					if entry.is_dir():
						_walk(full)
					elif (
						entry.is_file()
						and entry.name not in ignore_names
						and not entry.name.endswith("-article.html")
						and not entry.name.endswith(ignore_suffixes)
					):
						try:
							snap[full.relative_to(folder).as_posix()] = entry.stat().st_mtime
						except OSError:
							pass
		except OSError:
			pass

	_walk(folder)
	return snap


def start_ui_server(
	target_dir: str,
	out_html: str = "",
	enable_grid: bool = False,
	review: bool = False,
	template: str = "",
	browser: str = "",
	watch: bool = False,
	port: int = 8765,
) -> tuple[ThreadingHTTPServer, str]:
	"""Start the local HTTP UI server (supports port=0 for OS-assigned port) and return (server, url)."""
	folder = Path(target_dir).resolve()
	manifest_path = folder / "slides.json"
	editor_path = Path(__file__).with_name("editor.html")

	build_state = {}

	def _rebuild():
		out_path, compiled_slides, html_out = build_presentation(
			str(folder),
			out_html=out_html,
			enable_grid=enable_grid,
			review=review,
			template=template,
		)
		build_state["out_path"] = out_path
		build_state["compiled_slides"] = compiled_slides
		build_state["html_out"] = html_out
		return out_path, compiled_slides, html_out

	_rebuild()

	def _ignore_set() -> set[str]:
		out_name = build_state["out_path"].name if "out_path" in build_state else (out_html or "presentation.html")
		return {out_name, "slides.json"}

	state_lock = threading.Lock()
	last_internal_write = [0.0]
	revision = [1]

	if watch:
		def _watcher():
			prev = folder_fingerprint(folder, _ignore_set())
			while True:
				time.sleep(0.6)
				curr = folder_fingerprint(folder, _ignore_set())
				if curr != prev:
					prev = curr
					if time.time() - last_internal_write[0] < 1.0:
						continue
					with state_lock:
						try:
							_rebuild()
							revision[0] += 1
						except Exception as ex:
							print(f"Watch rebuild error: {ex}")

		threading.Thread(target=_watcher, daemon=True).start()

	class Handler(BaseHTTPRequestHandler):
		def log_message(self, format, *args):
			pass

		def _send_json(self, payload: dict, status: int = 200):
			data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
			self.send_response(status)
			self.send_header("Content-Type", "application/json; charset=utf-8")
			self.send_header("Content-Length", str(len(data)))
			self.send_header("Cache-Control", "no-store")
			self.end_headers()
			self.wfile.write(data)

		def do_GET(self):
			parsed = urlparse(self.path)

			if parsed.path == "/":
				with state_lock:
					raw = json.loads(manifest_path.read_text(encoding="utf-8"))
					manifest = (
						{"background": "#111111", "ambient": "", "anim": "", "grid": enable_grid, "slides": raw}
						if isinstance(raw, list) else raw
					)
					payload = {
						"folder": folder.name,
						"watch": watch,
						"revision": revision[0],
						"manifest": manifest,
						"files": scan_target_folder(folder, _ignore_set()),
						"ambientPresets": list(AMBIENT_PRESETS.keys()),
					}
					html_bytes = (
						editor_path.read_text(encoding="utf-8")
						.replace("__INIT_DATA__", json.dumps(payload).replace("</", "<\\/"))
					).encode("utf-8")

				self.send_response(200)
				self.send_header("Content-Type", "text/html; charset=utf-8")
				self.send_header("Content-Length", str(len(html_bytes)))
				self.send_header("Cache-Control", "no-store")
				self.end_headers()
				self.wfile.write(html_bytes)
				return

			if parsed.path == "/api/revision":
				self._send_json({"revision": revision[0]})
				return

			if parsed.path == "/preview":
				with state_lock:
					out_file = build_state.get("out_path") or (folder / (out_html or "presentation.html"))
					if not out_file.is_file():
						out_file, _, _ = _rebuild()
					html_bytes = out_file.read_bytes()
				self.send_response(200)
				self.send_header("Content-Type", "text/html; charset=utf-8")
				self.send_header("Content-Length", str(len(html_bytes)))
				self.send_header("Cache-Control", "no-store")
				self.end_headers()
				self.wfile.write(html_bytes)
				return

			self.send_error(404)

		def do_POST(self):
			path = urlparse(self.path).path
			length = int(self.headers.get("Content-Length", 0))
			body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

			if path == "/api/build":
				with state_lock:
					last_internal_write[0] = time.time()
					manifest_path.write_text(json.dumps(body["manifest"], ensure_ascii=False, indent=2), encoding="utf-8")
					try:
						_rebuild()
						last_internal_write[0] = time.time()
						revision[0] += 1
						self._send_json({
							"ok": True,
							"revision": revision[0],
							"files": scan_target_folder(folder, _ignore_set()),
						})
					except Exception as ex:
						self._send_json({"ok": False, "error": str(ex)}, status=500)
				return

			if path == "/api/export":
				fmt = (body.get("format") or "pdf").lower()
				mode = (body.get("mode") or "").lower()
				with state_lock:
					try:
						out_path, compiled_slides, html_out = _rebuild()
						stem = out_path.stem

						if fmt == "article":
							out_name = body.get("outFile") or f"{stem}-article.html"
							export_article_html(compiled_slides, folder.name, folder / out_name)
						elif fmt == "pptx":
							pptx_mode = mode if mode in {"editable", "snapshot"} else "editable"
							out_name = body.get("outFile") or f"{stem}-{pptx_mode}.pptx"
							export_pptx(
								str(folder),
								out_pptx=out_name,
								pptx_mode=pptx_mode,
								compiled_slides=compiled_slides,
								deck_html=html_out,
								browser=browser,
							)
						else:
							pdf_mode = mode if mode in {"article", "slides"} else "article"
							out_name = body.get("outFile") or f"{stem}-{pdf_mode}.pdf"
							export_pdf_browser(
								compiled_slides,
								folder.name,
								folder / out_name,
								pdf_mode=pdf_mode,
								deck_html=html_out,
								browser=browser,
							)

						last_internal_write[0] = time.time()
						self._send_json({"ok": True, "file": out_name})
					except Exception as ex:
						self._send_json({"ok": False, "error": str(ex)}, status=500)
				return

			self.send_error(404)

	server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
	actual_port = server.server_address[1]
	url = f"http://127.0.0.1:{actual_port}/"
	return server, url


def run_ui(
	target_dir: str,
	out_html: str = "",
	enable_grid: bool = False,
	review: bool = False,
	template: str = "",
	browser: str = "",
	watch: bool = False,
	port: int = 8765,
	open_browser: bool = True,
	background: bool = False,
) -> str:
	"""Start the UI server. Set open_browser=False, background=True, port=0 for mobile/WebView embedding."""
	server, url = start_ui_server(
		target_dir=target_dir,
		out_html=out_html,
		enable_grid=enable_grid,
		review=review,
		template=template,
		browser=browser,
		watch=watch,
		port=port,
	)
	print(f"Slideshow Editor running at {url} (watch={'on' if watch else 'off'})")
	if open_browser:
		webbrowser.open(url)
	if background:
		threading.Thread(target=server.serve_forever, daemon=True).start()
		return url
	try:
		server.serve_forever()
	except KeyboardInterrupt:
		print("\nStopped UI server.")
	return url

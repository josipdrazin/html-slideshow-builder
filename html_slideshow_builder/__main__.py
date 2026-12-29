import time
import argparse
from pathlib import Path
from .builder import build_presentation
from .exporter import export_article_html, export_pdf_browser, export_pptx

def snapshot_mtimes(folder: Path, ignore_names: set[str]) -> dict[Path, float]:
	ignore_dirs = {"__pycache__", ".git", ".venv", "venv", "build", "dist"}
	ignore_suffixes = {".tmp", ".bak", ".swp", ".pdf", ".pptx"}
	state = {}

	watch_roots = [folder, Path(__file__).resolve().parent]
	for root in watch_roots:
		for p in root.rglob("*"):
			if any(part in ignore_dirs or part.endswith(".egg-info") for part in p.parts):
				continue
			if (
				p.is_file()
				and p.name not in ignore_names
				and not p.name.endswith(("-article.html", "~"))
				and p.suffix.lower() not in ignore_suffixes
			):
				try:
					state[p] = p.stat().st_mtime
				except OSError:
					pass
	return state


def run_build(args):
	skip_html = args.no_html or (not args.output and bool(args.pdf or args.pptx or args.article))
	out_path, compiled_slides, html_out = build_presentation(
		args.target,
		out_html=args.output,
		enable_grid=args.grid,
		pack_binary=args.pack,
		review=args.review,
		template=args.template,
		write_html=not skip_html,
		inline_media=not skip_html,
	)
	folder = out_path.parent

	if args.article:
		art_name = args.article if isinstance(args.article, str) else f"{out_path.stem}-article.html"
		export_article_html(compiled_slides, folder.name, folder / art_name)
	if args.pdf:
		pdf_name = args.pdf if isinstance(args.pdf, str) else f"{out_path.stem}-{args.pdf_mode}.pdf"
		export_pdf_browser(compiled_slides, folder.name, folder / pdf_name, pdf_mode=args.pdf_mode, deck_html=html_out)
	if args.pptx:
		pptx_name = args.pptx if isinstance(args.pptx, str) else f"{out_path.stem}-{args.pptx_mode}.pptx"
		export_pptx(str(args.target), out_pptx=folder / pptx_name, pptx_mode=args.pptx_mode, compiled_slides=compiled_slides, deck_html=html_out)

def main():
	parser = argparse.ArgumentParser(description="Build a self-contained HTML slideshow from a folder of images and slides.json.")
	parser.add_argument("target", nargs="?", default=".", help="Target directory containing slides.json and images (default: current directory)")
	parser.add_argument("-o", "--output", default="", help="Output HTML filename (default: presentation.html)")
	parser.add_argument("--grid", action="store_true", default=False, help="Enable thumbnail grid overview button")
	parser.add_argument(
		"--pack",
		action=argparse.BooleanOptionalAction,
		default=None,
		help="Append raw binary images after </html> instead of Base64 (auto-enabled for 15+ gallery images)",
	)
	parser.add_argument("--review", action="store_true", default=False, help="Prepend source image filenames to slide titles")
	parser.add_argument("-t", "--template", default="", help="Custom HTML template filename or path")
	parser.add_argument("-w", "--watch", action="store_true", default=False, help="Watch folder for changes and rebuild automatically")
	parser.add_argument("--article", nargs="?", const=True, default=False, help="Also build a single-page article HTML filename (e.g. article.html)")
	parser.add_argument("--pdf", nargs="?", const=True, default=False, help="Also build a PDF via system Edge/Chrome (e.g. presentation.pdf)")
	parser.add_argument("--pdf-mode", choices=["article", "slides"], default="article", help="PDF layout mode: article (default) or slides (1280x720)")
	parser.add_argument("--pptx", nargs="?", const=True, default=False, help="Also build a PowerPoint deck (e.g. presentation.pptx)")
	parser.add_argument("--pptx-mode", choices=["snapshot", "editable"], default="editable", help="PPTX mode: snapshot (default) or editable (dom-to-pptx)")
	parser.add_argument("--browser", default="", help="Path or name of a Chromium browser binary to use for PDF/PPTX export",)
	parser.add_argument("--ui", action="store_true", default=False, help="Launch local Web UI editor")
	parser.add_argument("-p", "--port", type=int, default=8765, help="Local Web UI port (default: 8765)")
	parser.add_argument("--no-html", action="store_true", default=False, help="Skip writing presentation.html to disk (useful when only exporting --pdf, --pptx, or --article)")


	args = parser.parse_args()

	if args.ui:
		from .ui_server import run_ui
		run_ui(
			args.target,
			out_html=args.output,
			enable_grid=args.grid,
			review=args.review,
			template=args.template,
			browser=args.browser,
			watch=args.watch,
			port=args.port,
		)
		return

	run_build(args)

	if args.watch:
		folder = Path(args.target).resolve()
		stem = Path(args.output).stem
		ignore_names = {
			args.output,
			args.article if isinstance(args.article, str) else f"{stem}-article.html",
			args.pdf if isinstance(args.pdf, str) else f"{stem}-{args.pdf_mode}.pdf",
			args.pptx if isinstance(args.pptx, str) else f"{stem}-{args.pptx_mode}.pptx",
		}
		print(f"Watching {folder} for changes (Ctrl+C to stop)...")
		prev = snapshot_mtimes(folder, ignore_names)
		try:
			while True:
				time.sleep(0.6)
				curr = snapshot_mtimes(folder, ignore_names)
				if curr != prev:
					prev = curr
					try:
						run_build(args)
					except Exception as ex:
						print(f"Rebuild error: {ex}")
		except KeyboardInterrupt:
			print("\nStopped watching.")

if __name__ == "__main__":
	main()

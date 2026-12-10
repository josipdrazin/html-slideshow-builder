import time
import argparse
from pathlib import Path
from .builder import build_presentation

def snapshot_mtimes(folder: Path, out_name: str) -> dict[Path, float]:
	ignore_dirs = {"__pycache__", ".git", ".venv", "venv", "build", "dist"}
	ignore_suffixes = {".tmp", ".bak", ".swp"}
	state = {}

	watch_roots = [folder, Path(__file__).resolve().parent]
	for root in watch_roots:
		for p in root.rglob("*"):
			if any(part in ignore_dirs or part.endswith(".egg-info") for part in p.parts):
				continue
			if p.is_file() and p.name != out_name and not p.name.endswith("~") and p.suffix.lower() not in ignore_suffixes:
				try:
					state[p] = p.stat().st_mtime
				except OSError:
					pass
	return state

def main():
	parser = argparse.ArgumentParser(description="Build a self-contained HTML slideshow from a folder of images and slides.json.")
	parser.add_argument("target", nargs="?", default=".", help="Target directory containing slides.json and images (default: current directory)")
	parser.add_argument("-o", "--output", default="presentation.html", help="Output HTML filename (default: presentation.html)")
	parser.add_argument("--grid", action="store_true", default=False, help="Enable thumbnail grid overview button")
	parser.add_argument("--review", action="store_true", default=False, help="Prepend source image filenames to slide titles")
	parser.add_argument("-t", "--template", default="", help="Custom HTML template filename or path")
	parser.add_argument("-w", "--watch", action="store_true", default=False, help="Watch folder for changes and rebuild automatically")
	parser.add_argument("--ui", action="store_true", default=False, help="Launch local Web UI editor")
	parser.add_argument("-p", "--port", type=int, default=8765, help="Local Web UI port (default: 8765)")
	args = parser.parse_args()

	if args.ui:
		from .ui_server import run_ui
		run_ui(
			args.target,
			out_html=args.output,
			enable_grid=args.grid,
			review=args.review,
			template=args.template,
			watch=args.watch,
			port=args.port,
		)
		return

	build_presentation(args.target, out_html=args.output, enable_grid=args.grid, review=args.review, template=args.template)

	if args.watch:
		folder = Path(args.target).resolve()
		print(f"Watching {folder} for changes (Ctrl+C to stop)...")
		prev = snapshot_mtimes(folder, args.output)
		try:
			while True:
				time.sleep(0.6)
				curr = snapshot_mtimes(folder, args.output)
				if curr != prev:
					prev = curr
					try:
						build_presentation(args.target, out_html=args.output, enable_grid=args.grid, review=args.review, template=args.template)
					except Exception as ex:
						print(f"Rebuild error: {ex}")
		except KeyboardInterrupt:
			print("\nStopped watching.")

if __name__ == "__main__":
	main()

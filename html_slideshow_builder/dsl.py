import re
from pathlib import Path


def split_top_level(expr: str, sep: str) -> list[str]:
	"""Split `expr` by `sep` only when outside parentheses."""
	parts = []
	depth = 0
	buf = []
	for ch in expr:
		if ch == "(":
			depth += 1
		elif ch == ")":
			depth = max(0, depth - 1)
		if ch == sep and depth == 0:
			tok = "".join(buf).strip()
			if tok:
				parts.append(tok)
			buf = []
		else:
			buf.append(ch)
	tail = "".join(buf).strip()
	if tail:
		parts.append(tail)
	return parts


def parse_variant(expr: str) -> dict:
	"""
	Parse a 2D variant DSL string like 'code:40 | (img / text::auto)'
	into a nested layout tree for the HTML player.
	"""
	clean = (expr or "img").strip()
	flex = "1 1 0"
	is_auto = False

	has_top_ops = len(split_top_level(clean, "|")) > 1 or len(split_top_level(clean, "/")) > 1
	if not has_top_ops:
		w_match = re.match(r"^(.*?)\s*::?\s*(auto|\d+(?:\.\d+)?)$", clean, flags=re.IGNORECASE)
		if w_match:
			clean = w_match.group(1).strip()
			w_val = w_match.group(2).lower()
			if w_val == "auto":
				flex = "0 1 auto"
				is_auto = True
			else:
				weight = float(w_val) or 1.0
				flex = f"{weight:g} 1 0"

	while clean.startswith("(") and clean.endswith(")"):
		depth, balanced = 0, True
		for i, ch in enumerate(clean):
			if ch == "(":
				depth += 1
			elif ch == ")":
				depth -= 1
				if depth == 0 and i < len(clean) - 1:
					balanced = False
					break
		if balanced and depth == 0:
			clean = clean[1:-1].strip()
		else:
			break

	cols = split_top_level(clean, "|")
	if len(cols) > 1:
		return {
			"dir": "row",
			"flex": flex,
			"children": [parse_variant(c) for c in cols],
		}

	rows = split_top_level(clean, "/")
	if len(rows) > 1:
		return {
			"dir": "col",
			"flex": flex,
			"children": [parse_variant(r) for r in rows],
		}

	kind = clean.lower()
	if kind == "image":
		kind = "img"

	return {
		"kind": kind,
		"flex": flex,
		"auto": is_auto,
	}


def parse_line_spec(spec: str, total_lines: int) -> list[int]:
	"""Parse '10-25, 204-241, -239' into sorted 1-based line indices."""
	included: set[int] = set()
	excluded: set[int] = set()

	for part in str(spec).split(","):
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
		included = set(range(1, total_lines + 1))

	return [i for i in sorted(included - excluded) if 1 <= i <= total_lines]


def parse_crop_spec(spec: str, width: int, height: int) -> tuple[int, int, int, int] | None:
	"""Parse '15% 0% 60% 25%' or 'top:30%' into a pixel crop box (left, top, right, bottom)."""
	if not spec:
		return None
	clean = spec.strip().lower()

	edge_m = re.match(r"^(top|bottom|left|right)\s*:\s*(\d+(?:\.\d+)?)%?$", clean)
	if edge_m:
		edge = edge_m.group(1)
		pct = min(100.0, max(1.0, float(edge_m.group(2)))) / 100.0
		if edge == "top":
			return (0, 0, width, int(height * pct))
		if edge == "bottom":
			return (0, int(height * (1.0 - pct)), width, height)
		if edge == "left":
			return (0, 0, int(width * pct), height)
		if edge == "right":
			return (int(width * (1.0 - pct)), 0, width, height)

	nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", clean)]
	if len(nums) >= 4:
		x_pct, y_pct, w_pct, h_pct = nums[:4]
		left = int(width * max(0.0, x_pct) / 100.0)
		top = int(height * max(0.0, y_pct) / 100.0)
		right = int(width * min(100.0, x_pct + w_pct) / 100.0)
		bottom = int(height * min(100.0, y_pct + h_pct) / 100.0)
		if right > left and bottom > top:
			return (left, top, right, bottom)

	return None


def resolve_code(folder: Path, entry: dict) -> tuple[list[str], list[str]]:
	"""Extract inline code, file line ranges, or #region blocks for a slide entry."""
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
			selected = parse_line_spec(line_spec, len(lines))
			lines = [lines[i - 1] for i in selected]

		out_codes.append("\n".join(lines))

	return out_codes, out_titles

'''One-pass preflight validator, Commons category redirect auto-resolver, and
strict zero-image Wikipedia target filter.

Eliminates multi-turn manual category lookup loops by resolving hard/soft
redirects and suggesting canonical `allcategories` matches in a single pass,
and enforces `wiki_zero_image_guard` on every proposed Wikipedia embed.
'''

import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from typing import Any

import batch_runner
import commons_ops
import wiki_zero_image_guard


USER_AGENT = 'PolonaPreflightHelper/1.0 (https://commons.wikimedia.org/wiki/User:Vitaly_Zdanevich)'
SOFT_REDIRECT_RE = re.compile(
	r'\{\{\s*(?:category\s*redirect|redirect\s*category|cat\s*redir(?:ect)?|see\s*cat|seecat|categoryredirect|catredirect)\s*\|\s*(?:1\s*=\s*)?(?:Category:)?([^|}\n]+)',
	re.I,
)
HARD_REDIRECT_RE = re.compile(r'^\s*#redirect\s*\[\[\s*:?\s*(?:Category:)?([^|\]]+)', re.I)


def extract_category_redirect_target(wikitext: str) -> str | None:
	'''Extract canonical target category name (without `Category:` prefix) from hard or soft redirect wikitext.'''
	m = HARD_REDIRECT_RE.search(wikitext)
	if m:
		return m.group(1).strip()
	m = SOFT_REDIRECT_RE.search(wikitext)
	if m:
		return m.group(1).strip()
	return None


def _commons_api(params: dict[str, str]) -> dict[str, Any]:
	'''Send a read-only GET query to the Wikimedia Commons Action API.'''
	qs = urllib.parse.urlencode({'format': 'json', **params})
	req = urllib.request.Request(f'https://commons.wikimedia.org/w/api.php?{qs}', headers={'User-Agent': USER_AGENT})
	with urllib.request.urlopen(req, timeout=30) as resp:
		return json.loads(resp.read().decode('utf-8'))


def suggest_categories(prefix: str, limit: int = 5) -> list[str]:
	'''Return up to `limit` canonical Commons categories starting with `prefix`.'''
	clean = prefix.strip()
	if not clean:
		return []
	data = _commons_api({
		'action': 'query',
		'list': 'allcategories',
		'acprefix': clean,
		'aclimit': str(limit),
	})
	return [x['*'] for x in data.get('query', {}).get('allcategories', [])]


def audit_and_resolve_categories(categories: set[str]) -> dict[str, Any]:
	'''Audit Commons categories, returning missing items with prefix suggestions and exact redirect targets.'''
	missing: dict[str, list[str]] = {}
	redirects: dict[str, str] = {}
	cat_list = sorted(categories)
	for i in range(0, len(cat_list), 40):
		chunk = cat_list[i:i + 40]
		data = _commons_api({
			'action': 'query',
			'titles': '|'.join(f'Category:{c}' for c in chunk),
			'prop': 'info|revisions|templates',
			'rvprop': 'content',
			'rvslots': 'main',
			'tltemplates': 'Template:Category redirect',
			'tllimit': 'max',
		})
		for page in data.get('query', {}).get('pages', {}).values():
			name = str(page['title']).removeprefix('Category:')
			if 'missing' in page:
				head_token = name.split(' ', 2)
				prefix = ' '.join(head_token[:2]) if len(head_token) >= 2 else name
				suggestions = suggest_categories(name) or suggest_categories(prefix)
				missing[name] = suggestions
				continue
			txt = page.get('revisions', [{}])[0].get('slots', {}).get('main', {}).get('*', '')
			target = extract_category_redirect_target(txt)
			if 'redirect' in page or page.get('templates') or target:
				redirects[name] = target or '<unresolved_redirect>'
	return {'checked': len(cat_list), 'missing': missing, 'redirects': redirects}


def apply_category_replacements_to_manifest(manifest_path: Path, replacements: dict[str, str]) -> int:
	'''Rewrite exact category names inside a JSON batch manifest and return total replacements made.'''
	if not replacements:
		return 0
	raw = json.loads(manifest_path.read_text(encoding='utf-8'))
	count = 0
	for item in raw.get('items', []):
		new_cats: list[str] = []
		for cat in item.get('categories', []):
			if cat in replacements and not replacements[cat].startswith('<'):
				new_cats.append(replacements[cat])
				count += 1
			else:
				new_cats.append(cat)
		# Preserve order while deduplicating after redirect normalization
		item['categories'] = list(dict.fromkeys(new_cats))
	if count:
		manifest_path.write_text(json.dumps(raw, ensure_ascii=False, indent='\t') + '\n', encoding='utf-8')
	return count


def check_trailing_whitespace(paths: list[Path]) -> list[str]:
	'''Return any `filename:lineno` locations containing trailing spaces or tabs.'''
	bad: list[str] = []
	for path in paths:
		for lineno, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
			if line.endswith(' ') or line.endswith('\t'):
				bad.append(f'{path.name}:{lineno}')
	return bad


def filter_zero_image_wiki_targets(candidates: list[tuple[str, str]]) -> list[dict[str, Any]]:
	'''Filter `(lang, title)` Wikipedia candidates to ONLY verified zero-image articles.'''
	kept: list[dict[str, Any]] = []
	for lang, title in candidates:
		ok, reason = wiki_zero_image_guard.check_live_zero_images(lang, title)
		if ok:
			kept.append({'lang': lang, 'title': title, 'status': reason})
	return kept


def preflight_manifest(
	manifest_path: Path,
	*,
	embed_script: Path | None = None,
	fix_redirects: bool = False,
) -> dict[str, Any]:
	'''Run full one-pass preflight on a JSON batch manifest and optional zero-image embedder.'''
	check_paths = [manifest_path] + ([embed_script] if embed_script else [])
	trailing = check_trailing_whitespace(check_paths)

	manifest = batch_runner.load_manifest(manifest_path)
	# Validate rights gate via quiet dry-run
	batch_runner.run_batch(manifest, dry_run=True, quiet=True)

	cats = {c for it in manifest.items for c in it.categories}
	cat_report = audit_and_resolve_categories(cats)
	auto_fixed = 0
	if fix_redirects and cat_report['redirects']:
		auto_fixed = apply_category_replacements_to_manifest(manifest_path, cat_report['redirects'])
		manifest = batch_runner.load_manifest(manifest_path)
		cats = {c for it in manifest.items for c in it.categories}
		cat_report = audit_and_resolve_categories(cats)

	wiki_issues: list[str] = []
	if embed_script:
		pc = subprocess.run([sys.executable, '-m', 'py_compile', str(embed_script)], capture_output=True, text=True)
		if pc.returncode != 0:
			wiki_issues.append(f'PY_COMPILE_ERR:{pc.stderr.strip()}')
		spec = importlib.util.spec_from_file_location('embed_mod', embed_script)
		assert spec and spec.loader
		mod = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(mod)
		valid_files = {commons_ops.sanitize_commons_filename(it.stem, '.jpg') for it in manifest.items}
		for emb in mod.EMBEDS:
			if emb.filename not in valid_files:
				wiki_issues.append(f'FILENAME_MISMATCH {emb.lang}:{emb.title}')
			ok_zero, reason = wiki_zero_image_guard.check_live_zero_images(emb.lang, emb.title)
			if not ok_zero:
				wiki_issues.append(f'NOT_ZERO_IMAGE({reason}) {emb.lang}:{emb.title}')

	ok = not trailing and not cat_report['missing'] and not cat_report['redirects'] and not wiki_issues
	return {
		'ok': ok,
		'batch': manifest.batch,
		'items': len(manifest.items),
		'trailing': trailing,
		'auto_fixed_redirects': auto_fixed,
		'categories': cat_report,
		'wiki_issues': wiki_issues,
	}


def main(argv: list[str] | None = None) -> int:
	'''CLI entrypoint: `python3 preflight_helper.py <manifest.json> [--embed <embed.py>] [--fix-redirects]`.'''
	args = list(sys.argv[1:] if argv is None else argv)
	if not args or args[0].startswith('-'):
		print('Usage: preflight_helper.py <manifest.json> [--embed <embed.py>] [--fix-redirects]', file=sys.stderr)
		return 2
	manifest_path = Path(args[0])
	embed_path: Path | None = None
	if '--embed' in args:
		idx = args.index('--embed')
		embed_path = Path(args[idx + 1])
	fix_redirects = '--fix-redirects' in args
	report = preflight_manifest(manifest_path, embed_script=embed_path, fix_redirects=fix_redirects)
	print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
	return 0 if report['ok'] else 1


if __name__ == '__main__':
	raise SystemExit(main())

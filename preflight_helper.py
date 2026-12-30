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
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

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


def _commons_api(params: dict[str, str], max_attempts: int = 4) -> dict[str, Any]:
	'''Send a read-only GET query to the Wikimedia Commons Action API, retrying transient timeouts and 429/5xx responses.'''
	qs = urllib.parse.urlencode({'format': 'json', **params})
	req = urllib.request.Request(f'https://commons.wikimedia.org/w/api.php?{qs}', headers={'User-Agent': USER_AGENT})
	for attempt in range(1, max_attempts + 1):
		try:
			with urllib.request.urlopen(req, timeout=30) as resp:
				return json.loads(resp.read().decode('utf-8'))
		except urllib.error.HTTPError as exc:
			if exc.code not in (429, 500, 502, 503, 504) or attempt >= max_attempts:
				raise
			retry_after = exc.headers.get('Retry-After') if exc.headers else None
			try:
				delay = float(retry_after) if retry_after else float(2 * attempt)
			except ValueError:
				delay = float(2 * attempt)
			time.sleep(min(max(delay, 1.0), 30.0))
		except (urllib.error.URLError, TimeoutError, OSError):
			if attempt >= max_attempts:
				raise
			time.sleep(2 * attempt)
	raise RuntimeError('_commons_api exhausted retries unexpectedly')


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


def fetch_direct_category_parents(categories: set[str]) -> dict[str, set[str]]:
	'''Query Wikimedia Commons for direct non-hidden parent categories of each given category.'''
	parents: dict[str, set[str]] = {c: set() for c in categories}
	cat_list = sorted(categories)
	for i in range(0, len(cat_list), 40):
		chunk = cat_list[i:i + 40]
		params: dict[str, str] = {
			'action': 'query',
			'titles': '|'.join(f'Category:{c}' for c in chunk),
			'prop': 'categories',
			'clshow': '!hidden',
			'cllimit': 'max',
		}
		while True:
			data = _commons_api(params)
			for page in data.get('query', {}).get('pages', {}).values():
				name = str(page.get('title', '')).removeprefix('Category:')
				if name not in parents:
					continue
				for entry in page.get('categories', []):
					pname = str(entry.get('title', '')).removeprefix('Category:')
					if pname and pname != name:
						parents[name].add(pname)
			cont = data.get('continue')
			if not cont:
				break
			params.update({k: str(v) for k, v in cont.items()})
	return parents


def fetch_category_ancestors(
	categories: set[str],
	*,
	max_depth: int = 3,
	fetch_direct_parents: Callable[[set[str]], dict[str, set[str]]] | None = None,
) -> dict[str, set[str]]:
	'''Expand non-hidden Commons category ancestors up to `max_depth` hops (cycle-safe).'''
	fetcher = fetch_direct_parents or fetch_direct_category_parents
	direct_cache: dict[str, set[str]] = {}
	frontier: set[str] = set(categories)
	for _ in range(max_depth):
		to_fetch = {c for c in frontier if c not in direct_cache}
		if not to_fetch:
			break
		fetched = fetcher(to_fetch)
		next_frontier: set[str] = set()
		for cat in to_fetch:
			p_set = set(fetched.get(cat, set()))
			p_set.discard(cat)
			direct_cache[cat] = p_set
			next_frontier.update(p_set)
		frontier = next_frontier

	ancestors: dict[str, set[str]] = {}
	for root in categories:
		seen: set[str] = set()
		layer = set(direct_cache.get(root, set()))
		for _ in range(max_depth):
			fresh = layer - seen - {root}
			if not fresh:
				break
			seen.update(fresh)
			nxt: set[str] = set()
			for node in fresh:
				nxt.update(direct_cache.get(node, set()))
			layer = nxt
		ancestors[root] = seen
	return ancestors


def find_redundant_parent_categories(
	item_categories: list[str],
	ancestors: dict[str, set[str]],
) -> list[tuple[str, str]]:
	'''Return `(parent, narrower_child)` pairs violating COM:OVERCAT on one file.

	Skips mutual cycles where both categories reach each other.
	'''
	present = list(dict.fromkeys(item_categories))
	redundant: list[tuple[str, str]] = []
	for parent in present:
		for child in present:
			if child == parent:
				continue
			if parent in ancestors.get(child, set()) and child not in ancestors.get(parent, set()):
				redundant.append((parent, child))
				break
	return redundant


def prune_redundant_parents_in_manifest(
	manifest_path: Path,
	ancestors: dict[str, set[str]],
) -> list[dict[str, Any]]:
	'''Remove COM:OVERCAT redundant parent categories in place and return pruning records.'''
	raw = json.loads(manifest_path.read_text(encoding='utf-8'))
	pruned: list[dict[str, Any]] = []
	for item in raw.get('items', []):
		cats = list(item.get('categories', []))
		redundant = find_redundant_parent_categories(cats, ancestors)
		if not redundant:
			continue
		remove_set = {p for p, _ in redundant}
		item['categories'] = [c for c in cats if c not in remove_set]
		for parent, child in redundant:
			pruned.append({'seq': item.get('seq'), 'removed': parent, 'kept_child': child})
	if pruned:
		manifest_path.write_text(json.dumps(raw, ensure_ascii=False, indent='\t') + '\n', encoding='utf-8')
	return pruned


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
	prune_parents: bool = False,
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

	existing_cats = cats - set(cat_report['missing']) - set(cat_report['redirects'])
	ancestors = fetch_category_ancestors(existing_cats) if existing_cats else {}
	auto_pruned: list[dict[str, Any]] = []
	if prune_parents and existing_cats:
		auto_pruned = prune_redundant_parents_in_manifest(manifest_path, ancestors)
		if auto_pruned:
			manifest = batch_runner.load_manifest(manifest_path)

	redundant_parents: list[dict[str, Any]] = []
	for it in manifest.items:
		for parent, child in find_redundant_parent_categories(list(it.categories), ancestors):
			redundant_parents.append({'seq': it.seq, 'parent': parent, 'child': child})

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

	ok = not trailing and not cat_report['missing'] and not cat_report['redirects'] and not redundant_parents and not wiki_issues
	return {
		'ok': ok,
		'batch': manifest.batch,
		'items': len(manifest.items),
		'trailing': trailing,
		'auto_fixed_redirects': auto_fixed,
		'auto_pruned_parents': auto_pruned,
		'redundant_parents': redundant_parents,
		'categories': cat_report,
		'wiki_issues': wiki_issues,
	}


def main(argv: list[str] | None = None) -> int:
	'''CLI entrypoint: `python3 preflight_helper.py <manifest.json> [--embed <embed.py>] [--fix-redirects] [--prune-parents]`.'''
	args = list(sys.argv[1:] if argv is None else argv)
	if not args or args[0].startswith('-'):
		print('Usage: preflight_helper.py <manifest.json> [--embed <embed.py>] [--fix-redirects] [--prune-parents]', file=sys.stderr)
		return 2
	manifest_path = Path(args[0])
	embed_path: Path | None = None
	if '--embed' in args:
		idx = args.index('--embed')
		embed_path = Path(args[idx + 1])
	fix_redirects = '--fix-redirects' in args
	prune_parents = '--prune-parents' in args
	report = preflight_manifest(
		manifest_path,
		embed_script=embed_path,
		fix_redirects=fix_redirects,
		prune_parents=prune_parents,
	)
	print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
	return 0 if report['ok'] else 1


if __name__ == '__main__':
	raise SystemExit(main())

'''Run a global live Wikimedia Commons audit across all uploaded Polona.pl batches.

Verifies:
1. Local receipt integrity (unique 40-char SHA-1 digests and Commons filenames).
2. Live Commons existence for every uploaded file (`missing_files == 0`).
3. Zero maintenance/error/warning categories on any uploaded file.
4. Zero redlink categories and zero soft/hard category redirects.
5. Presence of `Category:Files from Polona` on every uploaded file.
'''

import json
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request


USER_AGENT = 'polona-commons-uploader/1.0 (https://commons.wikimedia.org/wiki/Category:Files_from_Polona)'
API_URL = 'https://commons.wikimedia.org/w/api.php'
FILE_CHUNK_SIZE = 50
CATEGORY_CHUNK_SIZE = 50
WARNING_SUBSTRINGS = (
	'error',
	'incorrect',
	'unknown (other)',
	'problem',
	'untagged',
	'no license',
	'deletion',
	'missing',
)


def post_api_json(
	params: dict[str, str],
	headers: dict[str, str],
	*,
	max_attempts: int = 6,
	timeout: int = 40,
) -> dict[str, object]:
	'''POST to Wikimedia Commons API using stdlib urllib with retry/backoff on HTTP 429/5xx, network errors, or empty JSON.'''
	encoded = urllib.parse.urlencode(params).encode('utf-8')
	last_error: Exception | None = None
	for attempt in range(1, max_attempts + 1):
		req = urllib.request.Request(API_URL, data=encoded, headers=headers, method='POST')
		try:
			with urllib.request.urlopen(req, timeout=timeout) as resp:
				raw = resp.read().decode('utf-8')
			return json.loads(raw)
		except urllib.error.HTTPError as exc:
			last_error = exc
			if exc.code in {429, 500, 502, 503, 504} and attempt < max_attempts:
				retry_after = exc.headers.get('Retry-After') if exc.headers else None
				delay = float(retry_after) if retry_after and retry_after.isdigit() else min(30.0, 2.0 * attempt)
				time.sleep(delay)
				continue
			raise
		except (urllib.error.URLError, OSError, ValueError) as exc:
			last_error = exc
			if attempt >= max_attempts:
				break
			time.sleep(min(30.0, 2.0 * attempt))
	assert last_error is not None
	raise last_error


def main() -> None:
	'''Execute full local and live Wikimedia Commons audit across all Polona batches.'''
	headers = {'User-Agent': USER_AGENT}
	receipt_files = sorted(
		Path('.').glob('batch*_receipts.json'),
		key=lambda p: int(p.stem.split('_')[0].replace('batch', '')),
	)

	uploaded: list[dict[str, object]] = []
	seen_titles: set[str] = set()
	seen_sha1s: set[str] = set()
	dup_titles: list[str] = []
	dup_sha1s: list[str] = []
	bad_sha1s: list[str] = []

	for rf in receipt_files:
		data = json.loads(rf.read_text(encoding='utf-8'))
		for rec in data:
			if rec.get('status') != 'uploaded':
				continue
			title = str(rec['commons_title'])
			sha1 = str(rec.get('sha1', ''))
			if title in seen_titles:
				dup_titles.append(title)
			seen_titles.add(title)
			if len(sha1) != 40:
				bad_sha1s.append(f'{title}:{sha1}')
			if sha1 in seen_sha1s:
				dup_sha1s.append(f'{title}:{sha1}')
			seen_sha1s.add(sha1)
			uploaded.append(rec)

	print(
		f'LOCAL RECEIPTS: batches={len(receipt_files)}, uploaded={len(uploaded)}, '
		f'dup_titles={len(dup_titles)}, dup_sha1s={len(dup_sha1s)}, bad_sha1s={len(bad_sha1s)}',
		flush=True,
	)
	if not uploaded:
		return

	titles = [str(r['commons_title']) for r in uploaded]
	missing_files: list[str] = []
	missing_polona_cat: list[str] = []
	warnings: list[tuple[str, str]] = []
	cat_to_files: dict[str, list[str]] = {}

	for i in range(0, len(titles), FILE_CHUNK_SIZE):
		chunk = titles[i:i + FILE_CHUNK_SIZE]
		params: dict[str, str] = {
			'action': 'query',
			'format': 'json',
			'titles': '|'.join(chunk),
			'prop': 'categories',
			'cllimit': 'max',
		}
		per_file_cats: dict[str, set[str]] = {}
		while True:
			res = post_api_json(params, headers)
			for p in res['query']['pages'].values():
				t = p['title']
				if 'missing' in p:
					if t not in missing_files:
						missing_files.append(t)
					continue
				cset = per_file_cats.setdefault(t, set())
				for c in p.get('categories', []):
					ct = c['title']
					cset.add(ct)
					files_for_cat = cat_to_files.setdefault(ct, [])
					if t not in files_for_cat:
						files_for_cat.append(t)
					low = ct.lower()
					if (
						any(k in low for k in WARNING_SUBSTRINGS)
						and 'files with no machine-readable' not in low
						and 'missing sdc' not in low
						and not (low.startswith('category:artworks ') and 'missing' in low)
					):
						pair = (t, ct)
						if pair not in warnings:
							warnings.append(pair)
			if 'continue' not in res:
				break
			params.update(res['continue'])
			time.sleep(0.2)
		for t, cset in per_file_cats.items():
			if 'Category:Files from Polona' not in cset:
				missing_polona_cat.append(t)
		time.sleep(0.2)

	cat_list = sorted(cat_to_files)
	redlinks: list[str] = []
	soft_redirs: list[str] = []
	for i in range(0, len(cat_list), CATEGORY_CHUNK_SIZE):
		chunk = cat_list[i:i + CATEGORY_CHUNK_SIZE]
		params = {
			'action': 'query',
			'format': 'json',
			'titles': '|'.join(chunk),
			'prop': 'info|templates',
			'tltemplates': 'Template:Category redirect',
			'tllimit': 'max',
		}
		while True:
			res = post_api_json(params, headers)
			for p in res['query']['pages'].values():
				ct = p['title']
				if 'missing' in p:
					if ct not in redlinks:
						redlinks.append(ct)
				elif p.get('templates') or 'redirect' in p:
					if ct not in soft_redirs:
						soft_redirs.append(ct)
			if 'continue' not in res:
				break
			params.update(res['continue'])
			time.sleep(0.2)
		time.sleep(0.2)

	total_bytes = sum(int(r.get('bytes', 0)) for r in uploaded)
	print(
		f'GLOBAL LIVE AUDIT: checked={len(titles)}, total_mib={total_bytes / (1024 * 1024):.2f}, '
		f'missing_files={len(missing_files)}, missing_polona_cat={len(missing_polona_cat)}, '
		f'warnings={len(warnings)} {warnings[:10]}, redlinks={len(redlinks)} {redlinks[:10]}, '
		f'soft_redirs={len(soft_redirs)} {soft_redirs[:10]}',
		flush=True,
	)
	if dup_titles or dup_sha1s or bad_sha1s or missing_files or missing_polona_cat or warnings or redlinks or soft_redirs:
		raise SystemExit(1)


if __name__ == '__main__':
	main()

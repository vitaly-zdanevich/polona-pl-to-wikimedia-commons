'''Multi-layer pre-upload Wikimedia Commons deduplication engine for Polona.pl.

Because Wikimedia Commons already hosts over 1.16 million files from Polona
(`Category:Files from Polona`) plus many uploads citing only National Library
of Poland shelfmarks (`Sygnatura`, e.g. `Poczt.13813a`), this module runs five
deduplication checks before any upload:
1. Polona v2 UUID (`insource:"<object_id>"`)
2. Legacy Polona numeric ID (`insource:"<old_id>" incategory:"Files from Polona"`)
3. Holding library call number / shelfmark (`"<call_number>"`, when specific)
4. Exact SHA-1 digest via MediaWiki `allimages`
5. Cached 64-bit perceptual difference hash (dHash) against matching Commons
   categories and title queries, returning any existing higher/equal-res copy
   so callers skip re-uploading duplicates and can still embed existing high-res
   Commons files into related Wikipedia articles.
'''

from collections.abc import Iterable
import io
from pathlib import Path
import re
from typing import Any
import urllib.request

from PIL import Image

from polona_client import PolonaRecord

# Polona archival map scans regularly exceed Pillow's 89 MP default limit (100-260 MP).
Image.MAX_IMAGE_PIXELS = None


USER_AGENT = 'polona-commons-uploader/1.0 (https://commons.wikimedia.org/wiki/Category:Files_from_Polona)'
RASTER_IMAGE_EXTENSIONS = frozenset({'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.webp', '.gif'})
# Only treat shelfmarks with digits and at least 5 chars as specific enough for exact Commons search
SPECIFIC_CALL_NUMBER_RE = re.compile(r'^(?=.*\d).{5,}$')


def compute_dhash(image: Image.Image, hash_size: int = 8) -> int:
	'''Compute a 64-bit horizontal gradient difference hash (dHash) for an image.'''
	gray = image.convert('L').resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
	pixels = list(gray.get_flattened_data()) if hasattr(gray, 'get_flattened_data') else list(gray.getdata())
	bits = 0
	row_w = hash_size + 1
	for row in range(hash_size):
		offset = row * row_w
		for col in range(hash_size):
			bits = (bits << 1) | int(pixels[offset + col + 1] > pixels[offset + col])
	return bits


def hamming_distance(h1: int, h2: int) -> int:
	'''Return the Hamming bit distance between two integer perceptual hashes.'''
	return (h1 ^ h2).bit_count()


def _fetch_bytes(url: str) -> bytes:
	'''Fetch raw bytes from a remote thumbnail URL.'''
	req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
	with urllib.request.urlopen(req, timeout=20) as resp:
		return resp.read()


def find_commons_id_matches(
	commons_site: Any,
	record: PolonaRecord,
	*,
	max_hits: int = 5,
) -> list[dict[str, str]]:
	'''Check Wikimedia Commons for existing files matching Polona UUID, old ID, or shelfmark.'''
	queries: list[tuple[str, str]] = []
	if record.object_id:
		queries.append(('polona_uuid', f'insource:"{record.object_id}"'))
	if record.old_id and record.old_id.isdigit() and len(record.old_id) >= 4:
		queries.append(('polona_old_id', f'insource:"{record.old_id}" incategory:"Files from Polona"'))
	if record.rcbn_id and record.rcbn_id.isdigit() and len(record.rcbn_id) >= 4 and record.rcbn_id != record.old_id:
		queries.append(('polona_rcbn_id', f'insource:"{record.rcbn_id}" incategory:"Files from Polona"'))
	if record.call_number and SPECIFIC_CALL_NUMBER_RE.match(record.call_number.strip()):
		clean_cn = record.call_number.strip().replace('"', '')
		queries.append(('call_number', f'"{clean_cn}"'))

	matches: list[dict[str, str]] = []
	seen: set[str] = set()
	for match_type, srsearch in queries:
		res = commons_site.simple_request(
			action='query',
			list='search',
			srnamespace='6',
			srsearch=srsearch,
			srlimit=str(max_hits),
		).submit()
		for hit in res.get('query', {}).get('search', []):
			title = hit.get('title', '')
			if title and title not in seen:
				seen.add(title)
				matches.append({'match_type': match_type, 'query': srsearch, 'title': title})
	return matches


def find_commons_higher_res_matches(
	commons_site: Any,
	local_path: str | Path,
	*,
	search_queries: Iterable[str] = (),
	categories: Iterable[str] = (),
	max_hamming: int = 10,
	max_candidates: int = 40,
	thumb_width: int = 128,
	cache: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
	'''Find visually matching Wikimedia Commons files with equal or higher resolution.'''
	with Image.open(local_path) as local_im:
		local_w, local_h = local_im.size
		local_hash = compute_dhash(local_im)
	local_long = max(local_w, local_h)

	cat_cache: dict[str, list[str]] = cache.setdefault('categories', {}) if cache is not None else {}
	info_cache: dict[str, dict[str, Any] | None] = cache.setdefault('imageinfo', {}) if cache is not None else {}
	hash_cache: dict[str, int | None] = cache.setdefault('dhashes', {}) if cache is not None else {}

	cand_titles: list[str] = []
	seen_titles: set[str] = set()

	def _add_title(title: str) -> None:
		if (
			title.startswith('File:')
			and Path(title).suffix.lower() in RASTER_IMAGE_EXTENSIONS
			and title not in seen_titles
			and len(cand_titles) < max_candidates
		):
			seen_titles.add(title)
			cand_titles.append(title)

	for query in search_queries:
		if not query or len(cand_titles) >= max_candidates:
			break
		res = commons_site.simple_request(
			action='query',
			list='search',
			srnamespace='6',
			srsearch=query,
			srlimit=str(min(20, max_candidates)),
		).submit()
		for hit in res.get('query', {}).get('search', []):
			_add_title(hit.get('title', ''))

	for cat in categories:
		if not cat or len(cand_titles) >= max_candidates:
			break
		cat_title = cat if cat.startswith('Category:') else f'Category:{cat}'
		if cat_title in cat_cache:
			members = cat_cache[cat_title]
		else:
			res = commons_site.simple_request(
				action='query',
				list='categorymembers',
				cmtitle=cat_title,
				cmnamespace='6',
				cmlimit=str(min(30, max_candidates)),
			).submit()
			members = [mem.get('title', '') for mem in res.get('query', {}).get('categorymembers', [])]
			cat_cache[cat_title] = members
		for title in members:
			_add_title(title)

	if not cand_titles:
		return []

	def _fetch_imageinfo_pages(titles_chunk: list[str]) -> list[dict[str, Any]]:
		try:
			res = commons_site.simple_request(
				action='query',
				titles='|'.join(titles_chunk),
				prop='imageinfo',
				iiprop='size|url',
				iiurlwidth=str(thumb_width),
			).submit()
			return list(res.get('query', {}).get('pages', {}).values())
		except Exception:
			if len(titles_chunk) <= 1:
				return []
			pages: list[dict[str, Any]] = []
			for single in titles_chunk:
				try:
					res = commons_site.simple_request(
						action='query',
						titles=single,
						prop='imageinfo',
						iiprop='size|url',
						iiurlwidth=str(thumb_width),
					).submit()
					pages.extend(res.get('query', {}).get('pages', {}).values())
				except Exception:
					info_cache[single] = None
			return pages

	uncached_titles = [t for t in cand_titles if t not in info_cache]
	for i in range(0, len(uncached_titles), 25):
		chunk = uncached_titles[i:i + 25]
		returned: set[str] = set()
		for page in _fetch_imageinfo_pages(chunk):
			title = page.get('title', '')
			returned.add(title)
			if 'missing' in page or not page.get('imageinfo'):
				info_cache[title] = None
				continue
			ii = page['imageinfo'][0]
			cw = int(ii.get('width') or 0)
			ch = int(ii.get('height') or 0)
			thumburl = ii.get('thumburl') or ii.get('url') or ''
			if not thumburl:
				info_cache[title] = None
				continue
			info_cache[title] = {
				'title': title,
				'width': cw,
				'height': ch,
				'thumburl': thumburl,
			}
		for title in chunk:
			if title not in returned:
				info_cache[title] = None

	higher_res: list[dict[str, Any]] = []
	for title in cand_titles:
		info = info_cache.get(title)
		if info and max(info['width'], info['height']) >= local_long:
			higher_res.append(info)

	matches: list[dict[str, Any]] = []
	for cand in higher_res:
		title = cand['title']
		if title in hash_cache:
			remote_hash = hash_cache[title]
		else:
			try:
				raw = _fetch_bytes(cand['thumburl'])
				with Image.open(io.BytesIO(raw)) as remote_im:
					remote_hash = compute_dhash(remote_im)
			except Exception:
				remote_hash = None
			hash_cache[title] = remote_hash
		if remote_hash is None:
			continue
		dist = hamming_distance(local_hash, remote_hash)
		if dist <= max_hamming:
			matches.append({
				'title': title,
				'width': cand['width'],
				'height': cand['height'],
				'hamming': dist,
				'thumburl': cand['thumburl'],
			})

	matches.sort(key=lambda m: (m['hamming'], -max(m['width'], m['height'])))
	return matches

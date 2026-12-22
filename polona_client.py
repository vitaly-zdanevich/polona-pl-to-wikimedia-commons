'''Client for querying and downloading public-domain items from Polona.pl (v2 API + IIIF v3).

Communicates with the National Library of Poland digital library (https://polona.pl):
- Search: `POST /api/search-service/search/simple?query=...&page=N&pageSize=M&sort=RELEVANCE`
- Object details & scan list: `GET /api/library-object-query/digital-objects/{uuid}`
- Archival images & preview thumbnails: IIIF Image API v3 (`{iiif_base}/full/max/0/default.jpg`
  and `{iiif_base}/full/!600,600/0/default.jpg`)
'''

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import time
from typing import Any
import unicodedata
import urllib.error
import urllib.parse
import urllib.request


BASE_URL = 'https://polona.pl'
SEARCH_API_URL = f'{BASE_URL}/api/search-service/search/simple'
OBJECT_API_URL = f'{BASE_URL}/api/library-object-query/digital-objects'
DEFAULT_USER_AGENT = 'polona-commons-uploader/1.0 (https://commons.wikimedia.org/wiki/Category:Files_from_Polona)'
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
YEAR_RE = re.compile(r'\b(1[4-9]\d{2}|20[0-2]\d)\b')
CENTURY_RE = re.compile(r'\b(1[5-9]|20)\s*w\.', re.IGNORECASE)
PUBLIC_DOMAIN_MARKER = 'domena publiczna'


@dataclass(frozen=True)
class PolonaTile:
	'''One digitized scan/page inside a Polona digital object.'''

	tile_uuid: str
	page_index: int
	label: str
	iiif_info_url: str
	iiif_base_url: str
	width: int
	height: int

	def image_url(self, size: str = 'max', fmt: str = 'jpg') -> str:
		'''Build an IIIF v3 image URL for this tile.'''
		return f'{self.iiif_base_url}/full/{size}/0/default.{fmt}'


@dataclass(frozen=True)
class PolonaRecord:
	'''Structured metadata and IIIF scan list for one Polona digital object.'''

	object_id: str
	old_id: str
	rcbn_id: str
	title: str
	creators: tuple[str, ...]
	contributors: tuple[str, ...]
	date_descriptive: str
	iso_date: str
	start_year: int | None
	end_year: int | None
	imprint: str
	publish_places: tuple[str, ...]
	physical_description: str
	categories: tuple[str, ...]
	metatypes: tuple[str, ...]
	languages: tuple[str, ...]
	keywords: tuple[str, ...]
	call_number: str
	institution: str
	rights_text: str
	license_name: str
	copyright_protected: bool
	is_public_domain_claimed: bool
	note: str = ''
	tiles: tuple[PolonaTile, ...] = field(default_factory=tuple)
	raw_search_hit: dict[str, Any] = field(default_factory=dict)
	raw_object_json: dict[str, Any] = field(default_factory=dict)

	@property
	def item_url(self) -> str:
		'''Return the canonical Polona v2 item-view URL.'''
		return f'{BASE_URL}/item-view/{self.object_id}?page=0'

	def page_url(self, page_index: int = 0) -> str:
		'''Return the canonical Polona v2 item-view URL for a specific page.'''
		return f'{BASE_URL}/item-view/{self.object_id}?page={page_index}'


def _clean_text(value: Any) -> str:
	'''Collapse whitespace, NFC-normalize Unicode, and coerce optional JSON values to clean strings.'''
	if value is None:
		return ''
	return unicodedata.normalize('NFC', re.sub(r'\s+', ' ', str(value)).strip())


def _field_values(container: dict[str, Any] | None, field_name: str) -> tuple[str, ...]:
	'''Extract a deduplicated tuple of string values from a Polona search field map.'''
	if not isinstance(container, dict):
		return ()
	entry = container.get(field_name)
	if not isinstance(entry, dict):
		return ()
	raw_vals = entry.get('values') or []
	out: list[str] = []
	for val in raw_vals:
		cleaned = _clean_text(val)
		if cleaned and cleaned not in out:
			out.append(cleaned)
	return tuple(out)


def parse_year_bounds(date_descriptive: str, iso_date: str = '') -> tuple[int | None, int | None]:
	'''Extract conservative (start_year, end_year) bounds from Polona date fields.

	Prefers explicit 4-digit years in `date_descriptive`; falls back to `iso_date`
	only when `date_descriptive` contains no explicit years and no vague century.
	Open-ended lower bounds such as "[nie przed 1901]" or "[po 1905]" return
	`(year, None)` so callers never treat a lower bound as an upper date bound.
	Upper-only bounds such as "[przed 1900]" or "[ante 1918]" return `(None, year)`.
	'''
	desc = _clean_text(date_descriptive)
	low = desc.lower()
	years = [int(y) for y in YEAR_RE.findall(desc)]
	if years:
		if len(years) == 1:
			y_str = str(years[0])
			if re.search(r'\b(?:nie\s+po|non\s+post)\s+' + y_str + r'\b', low):
				return None, years[0]
			if re.search(r'\bnie\s+przed\s+' + y_str + r'\b', low):
				return years[0], None
			if re.search(r'\b(?:przed|ante|before|nie\s+później\s+niż|do)\s+' + y_str + r'\b', low):
				return None, years[0]
			if re.search(r'\b(?:po|post|after)\s+' + y_str + r'\b', low):
				return years[0], None
			if re.search(r'\b' + y_str + r'\s*[-–]\s*(?:\]|$)', low):
				return years[0], None
		return min(years), max(years)
	# Check century descriptions like "[19 w.]" -> (1801, 1900)
	cent_match = CENTURY_RE.search(desc)
	if cent_match:
		century = int(cent_match.group(1))
		return (century - 1) * 100 + 1, century * 100
	iso_years = [int(y) for y in YEAR_RE.findall(_clean_text(iso_date))]
	if iso_years:
		return min(iso_years), max(iso_years)
	return None, None


def extract_author_death_year(creator_string: str) -> int | None:
	'''Extract a verified death year from a Polish/NUKAT authority string like "Bułhak, Jan (1876-1950)".

	Supports approximate markers like "(1730-ok. 1814)" and "(zm. 1938)", while
	returning None for floruit ranges "(fl. ca 1875-1905)", open-ended ranges
	"(1920- )", post-terminus markers "(1880-po 1920)", or undated names.
	'''
	if re.search(r'\(\s*(?:fl\.|czynny|active)', creator_string, re.IGNORECASE):
		return None
	m = re.search(
		r'\(\s*(?:(?:ca\.?|ok\.?)\s*)?\d{4}\s*[-–]\s*(?:(?:ca\.?|ok\.?|przed|ante)\s*)?(\d{4})\s*\)',
		creator_string,
		re.IGNORECASE,
	)
	if m:
		return int(m.group(1))
	m_died = re.search(
		r'\(\s*(?:zm\.|d\.|†)\s*(?:(?:ca\.?|ok\.?|przed|ante)\s*)?(\d{4})\s*\)',
		creator_string,
		re.IGNORECASE,
	)
	if m_died:
		return int(m_died.group(1))
	return None


def parse_tiles(raw_tiles: Any) -> tuple[PolonaTile, ...]:
	'''Parse IIIF v3 tile entries from `/api/library-object-query/digital-objects/{uuid}`.'''
	if not isinstance(raw_tiles, list):
		return ()
	tiles: list[PolonaTile] = []
	for idx, entry in enumerate(raw_tiles):
		if not isinstance(entry, dict):
			continue
		info_url = _clean_text(entry.get('info'))
		if not info_url:
			continue
		base_url = info_url[:-len('/info.json')] if info_url.endswith('/info.json') else info_url.rstrip('/')
		label_obj = entry.get('label')
		label = ''
		if isinstance(label_obj, dict):
			label = _clean_text(label_obj.get('pl') or label_obj.get('en') or '')
		elif isinstance(label_obj, str):
			label = _clean_text(label_obj)
		w = int(entry.get('width') or 0)
		h = int(entry.get('height') or 0)
		tiles.append(
			PolonaTile(
				tile_uuid=_clean_text(entry.get('uuid')),
				page_index=idx,
				label=label,
				iiif_info_url=info_url,
				iiif_base_url=base_url,
				width=w,
				height=h,
			)
		)
	return tuple(tiles)


def parse_search_hit(
	hit: dict[str, Any],
	raw_object: dict[str, Any] | None = None,
) -> PolonaRecord:
	'''Parse one hit from `POST /api/search-service/search/simple` plus optional object details.'''
	basic = hit.get('basicFields') or {}
	expanded = hit.get('expandedFields') or {}
	hidden = hit.get('hiddenFields') or {}
	attrs = hit.get('attributes') or {}
	obj = raw_object or {}
	obj_meta = obj.get('metadata') if isinstance(obj.get('metadata'), dict) else {}

	object_id = _clean_text(hit.get('objectId') or obj.get('uuid'))
	old_id = _clean_text((attrs.get('idInOldSystem') or {}).get('stringValue'))
	rcbn_id = _clean_text(obj_meta.get('rcbnID'))

	titles = _field_values(basic, 'title')
	title = titles[0] if titles else _clean_text(obj_meta.get('title'))

	creators = (
		_field_values(basic, 'creatorForSearch')
		or _field_values(basic, 'creator')
		or _field_values(expanded, 'creatorForSearch')
		or _field_values(expanded, 'creator')
	)
	if not creators:
		meta_creator = _clean_text(obj_meta.get('creator'))
		if meta_creator:
			creators = (meta_creator,)

	contributors = (
		_field_values(expanded, 'contributorForSearch')
		or _field_values(expanded, 'contributor')
		or _field_values(expanded, 'contributorCorpForSearch')
	)
	if not contributors:
		meta_contrib = _clean_text(obj_meta.get('contributor'))
		if meta_contrib:
			contributors = (meta_contrib,)

	note = _clean_text(obj_meta.get('note'))

	dates_desc = _field_values(basic, 'dateDescriptive')
	date_descriptive = dates_desc[0] if dates_desc else _clean_text(obj_meta.get('dateDescriptive'))

	iso_dates = _field_values(hidden, 'date')
	iso_date = iso_dates[0] if iso_dates else _clean_text(obj_meta.get('date'))

	start_year, end_year = parse_year_bounds(date_descriptive, iso_date)

	imprints = _field_values(expanded, 'imprint')
	imprint = imprints[0] if imprints else _clean_text(obj_meta.get('imprint'))

	publish_places = _field_values(expanded, 'publishPlace')
	phys = _field_values(expanded, 'physicalDescription')
	physical_description = phys[0] if phys else _clean_text(obj_meta.get('physicalDescription'))

	categories = _field_values(expanded, 'category') or tuple(
		_clean_text(v) for v in ((attrs.get('documentTypes') or {}).get('stringArrValues') or []) if _clean_text(v)
	)
	metatypes = _field_values(expanded, 'metatype')
	languages = _field_values(expanded, 'language')
	keywords = _field_values(expanded, 'keywords') or _field_values(expanded, 'subject')

	call_nums = _field_values(expanded, 'callNumber')
	call_number = call_nums[0] if call_nums else _clean_text(obj_meta.get('callNumber'))

	institution = _clean_text(
		(attrs.get('instanceName') or {}).get('stringValue')
		or (obj.get('instance') or {}).get('instanceName')
		or (_field_values(expanded, 'sourceMeta') or ('',))[0]
	)

	rights_vals = _field_values(expanded, 'rights')
	rights_text = rights_vals[0] if rights_vals else ''
	lic_obj = obj.get('license') if isinstance(obj.get('license'), dict) else {}
	license_name = _clean_text(lic_obj.get('baseName'))

	if 'copyrightProtected' in obj:
		copyright_protected = bool(obj['copyrightProtected'])
	else:
		copyright_protected = PUBLIC_DOMAIN_MARKER not in rights_text.lower()

	is_pd_claimed = (
		not copyright_protected
		and (
			PUBLIC_DOMAIN_MARKER in rights_text.lower()
			or PUBLIC_DOMAIN_MARKER in license_name.lower()
		)
	)

	tiles = parse_tiles(obj.get('tiles'))

	return PolonaRecord(
		object_id=object_id,
		old_id=old_id,
		rcbn_id=rcbn_id,
		title=title,
		creators=creators,
		contributors=contributors,
		date_descriptive=date_descriptive,
		iso_date=iso_date,
		start_year=start_year,
		end_year=end_year,
		imprint=imprint,
		publish_places=publish_places,
		physical_description=physical_description,
		categories=categories,
		metatypes=metatypes,
		languages=languages,
		keywords=keywords,
		call_number=call_number,
		institution=institution,
		rights_text=rights_text,
		license_name=license_name,
		copyright_protected=copyright_protected,
		is_public_domain_claimed=is_pd_claimed,
		note=note,
		tiles=tiles,
		raw_search_hit=hit,
		raw_object_json=obj,
	)


class PolonaClient:
	'''HTTP client for querying Polona v2 search/object endpoints and downloading IIIF scans.'''

	def __init__(
		self,
		user_agent: str = DEFAULT_USER_AGENT,
		timeout: int = 30,
		max_attempts: int = 4,
	) -> None:
		'''Initialize the client with polite retries and explicit timeouts.'''
		self.user_agent = user_agent
		self.timeout = timeout
		self.max_attempts = max_attempts

	def _request_bytes(
		self,
		url: str,
		method: str = 'GET',
		json_body: dict[str, Any] | None = None,
		timeout: int | None = None,
	) -> bytes:
		'''Execute an HTTP request with bounded exponential backoff on transient failures.'''
		req_timeout = self.timeout if timeout is None else timeout
		data = None
		headers = {'User-Agent': self.user_agent}
		if json_body is not None:
			data = json.dumps(json_body, ensure_ascii=False).encode('utf-8')
			headers['Content-Type'] = 'application/json'

		last_error: Exception | None = None
		for attempt in range(1, self.max_attempts + 1):
			req = urllib.request.Request(url, data=data, method=method, headers=headers)
			try:
				with urllib.request.urlopen(req, timeout=req_timeout) as resp:
					return resp.read()
			except urllib.error.HTTPError as exc:
				last_error = exc
				if exc.code not in RETRYABLE_STATUS_CODES or attempt == self.max_attempts:
					raise
			except (urllib.error.URLError, TimeoutError, OSError) as exc:
				last_error = exc
				if attempt == self.max_attempts:
					raise
			time.sleep(2 ** (attempt - 1))
		assert last_error is not None
		raise last_error

	def search(
		self,
		query: str = '',
		*,
		page: int = 0,
		page_size: int = 24,
		sort: str = 'RELEVANCE',
		keyword_filters: dict[str, list[str]] | None = None,
		start_date: str | None = None,
		end_date: str | None = None,
	) -> tuple[int, list[dict[str, Any]], dict[str, Any]]:
		'''Query `POST /api/search-service/search/simple` and return (total, hits, aggregations).'''
		qs = urllib.parse.urlencode({
			'query': query,
			'page': page,
			'pageSize': page_size,
			'sort': sort,
		})
		url = f'{SEARCH_API_URL}?{qs}'
		temporal_filters = None
		if start_date or end_date:
			temporal_filters = {
				'dates': {
					'startRange': start_date or '1400-01-01',
					'endRange': end_date or '1930-12-31',
				}
			}
		body: dict[str, Any] = {
			'keywordFilters': keyword_filters or None,
			'temporalFilters': temporal_filters,
		}
		raw = self._request_bytes(url, method='POST', json_body=body)
		parsed = json.loads(raw.decode('utf-8', 'replace'))
		if not isinstance(parsed, dict) or not isinstance(parsed.get('hits'), list):
			raise ValueError('Invalid Polona search response structure')
		return (
			int(parsed.get('totalElements', 0)),
			parsed['hits'],
			parsed.get('aggregations') or {},
		)

	def fetch_object(self, object_id: str) -> dict[str, Any]:
		'''Fetch full digital object JSON including IIIF tile list.'''
		url = f'{OBJECT_API_URL}/{urllib.parse.quote(object_id, safe="")}'
		raw = self._request_bytes(url, method='GET')
		parsed = json.loads(raw.decode('utf-8', 'replace'))
		if not isinstance(parsed, dict) or not parsed.get('uuid'):
			raise ValueError(f'Invalid Polona digital object response for {object_id}')
		return parsed

	def fetch_full_record(self, search_hit: dict[str, Any]) -> PolonaRecord:
		'''Enrich a search hit with its full digital-object JSON and IIIF tiles.'''
		oid = _clean_text(search_hit.get('objectId'))
		if not oid:
			raise ValueError('Search hit is missing objectId')
		raw_obj = self.fetch_object(oid)
		return parse_search_hit(search_hit, raw_object=raw_obj)

	def download_image(
		self,
		image_url: str,
		destination: Path,
		*,
		timeout: int = 180,
	) -> tuple[bytes, str, str]:
		'''Download an IIIF JPEG unchanged and return (bytes, sha1_hex, sha256_hex).'''
		payload = self._request_bytes(image_url, method='GET', timeout=timeout)
		destination.parent.mkdir(parents=True, exist_ok=True)
		destination.write_bytes(payload)
		sha1_hex = hashlib.sha1(payload).hexdigest()
		sha256_hex = hashlib.sha256(payload).hexdigest()
		return payload, sha1_hex, sha256_hex

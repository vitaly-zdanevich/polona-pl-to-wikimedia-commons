'''Wikimedia Commons metadata generation, SHA-1 deduplication, and upload helpers for Polona.pl.'''

from collections.abc import Iterable
import hashlib
import json
import os
from pathlib import Path
import re
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from polona_client import PolonaRecord
from rights import RightsDecision


COMMONS_API_URL = 'https://commons.wikimedia.org/w/api.php'
DEFAULT_PYWIKIBOT_DIR = Path('/home/vitaly/.pywikibot')
USER_AGENT = 'polona-commons-uploader/1.0 (https://commons.wikimedia.org/wiki/Category:Files_from_Polona)'
INVALID_FILENAME_CHARS_RE = re.compile(r'[<>:"/\\|?*\[\]{}#]+')
WHITESPACE_RE = re.compile(r'\s+')

INSTITUTION_TEMPLATES = {
	'biblioteka narodowa': '{{Institution:National Library, Warsaw}}',
	'biblioteka jagiellońska': '{{Institution:Jagiellonian Library}}',
}


def sanitize_commons_filename(stem: str, extension: str = '.jpg', max_bytes: int = 230) -> str:
	'''Build a descriptive, MediaWiki-safe Commons filename under the byte cap.'''
	ext = extension if extension.startswith('.') else f'.{extension}'
	cleaned = INVALID_FILENAME_CHARS_RE.sub(' ', stem)
	cleaned = WHITESPACE_RE.sub(' ', cleaned).strip(' ._-')
	if not cleaned:
		raise ValueError('Filename stem cannot be empty after sanitization')
	ext_bytes = len(ext.encode('utf-8'))
	encoded = cleaned.encode('utf-8')
	if len(encoded) + ext_bytes > max_bytes:
		truncated = encoded[:max_bytes - ext_bytes]
		cleaned = truncated.decode('utf-8', 'ignore').rstrip(' ._-')
	return f'{cleaned}{ext.lower()}'


def parse_allimages_sha1_response(payload: dict[str, Any]) -> list[str]:
	'''Extract existing Commons File: titles matching a SHA-1 digest.'''
	items = ((payload.get('query') or {}).get('allimages')) or []
	titles: list[str] = []
	for item in items:
		name = str(item.get('title') or item.get('name') or '').strip()
		if not name:
			continue
		if not name.startswith('File:'):
			name = f'File:{name}'
		if name not in titles:
			titles.append(name)
	return titles


def check_commons_sha1(sha1_hex: str, timeout: int = 25, max_attempts: int = 4) -> list[str]:
	'''Query Wikimedia Commons `allimages` API to see if an identical SHA-1 exists, retrying transient timeouts.'''
	params = urllib.parse.urlencode({
		'action': 'query',
		'list': 'allimages',
		'aisha1': sha1_hex.lower(),
		'format': 'json',
	})
	url = f'{COMMONS_API_URL}?{params}'
	req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
	for attempt in range(1, max_attempts + 1):
		try:
			with urllib.request.urlopen(req, timeout=timeout) as resp:
				payload = json.loads(resp.read().decode('utf-8', 'replace'))
			return parse_allimages_sha1_response(payload)
		except (urllib.error.URLError, TimeoutError, OSError):
			if attempt >= max_attempts:
				raise
			time.sleep(2 * attempt)
	raise RuntimeError('check_commons_sha1 exhausted retries unexpectedly')


def _format_institution(institution_name: str) -> str:
	'''Map known Polish holding institutions to Commons Institution templates.'''
	low = institution_name.strip().lower()
	return INSTITUTION_TEMPLATES.get(low, institution_name.strip())


def _format_polona_source(record: PolonaRecord, page_index: int = 0) -> str:
	'''Build a `{{Polona|...}}` source template expression.'''
	url = record.page_url(page_index)
	if record.old_id:
		return f'{{{{Polona|id={record.old_id}|url={url}}}}}'
	return f'{{{{Polona|url={url}}}}}'


def build_commons_wikitext(
	record: PolonaRecord,
	decision: RightsDecision,
	*,
	description_en: str,
	description_be: str = '',
	categories: Iterable[str] = (),
	page_index: int = 0,
	use_artwork_template: bool = False,
	author_override: str = '',
	date_override: str = '',
) -> str:
	'''Build full multilingual Wikimedia Commons file description wikitext for a Polona scan.'''
	if not decision.eligible:
		raise ValueError(f'Refusing to build wikitext for ineligible item: {decision.reason}')

	desc_lines: list[str] = []
	if description_en.strip():
		desc_lines.append(f'{{{{en|1={description_en.strip()}}}}}')
	if description_be.strip():
		desc_lines.append(f'{{{{be|1={description_be.strip()}}}}}')
	pl_parts = [record.title]
	if record.imprint:
		pl_parts.append(f"''Adres wydawniczy'': {record.imprint}")
	if record.physical_description:
		pl_parts.append(f"''Opis fizyczny'': {record.physical_description}")
	if record.note:
		pl_parts.append(f"''Uwagi'': {record.note}")
	if record.call_number:
		pl_parts.append(f"''Sygnatura'': {record.call_number}")
	desc_lines.append(f'{{{{pl|1={" — ".join(p for p in pl_parts if p)}}}}}')
	description_block = '\n'.join(desc_lines)

	date_text = date_override.strip() or record.date_descriptive or record.iso_date or (
		f'{record.start_year}–{record.end_year}'
		if record.start_year and record.end_year and record.start_year != record.end_year
		else str(record.start_year or record.end_year or '')
	)
	if author_override.strip():
		author_text = author_override.strip()
	elif record.creators:
		author_text = '; '.join(record.creators)
	elif record.contributors:
		author_text = '; '.join(record.contributors)
	else:
		author_text = '{{unknown|author}}'
	source_text = _format_polona_source(record, page_index=page_index)
	institution_text = _format_institution(record.institution) if record.institution else ''

	if use_artwork_template:
		info_block = '\n'.join(
			line for line in [
				'{{Artwork',
				f'|artist = {author_text}',
				f'|title = {{{{pl|1={record.title}}}}}',
				f'|description = {description_block}',
				f'|date = {date_text}',
				f'|medium = {record.physical_description}',
				f'|institution = {institution_text}',
				f'|accession number = {record.call_number}',
				f'|source = {source_text}',
				f'|permission = {decision.license_wikitext}',
				'}}',
			] if not line.endswith('= ')
		)
	else:
		other_fields_parts: list[str] = []
		if institution_text:
			other_fields_parts.append(f'{{{{Information field|name=Institution|value={institution_text}}}}}')
		if record.call_number:
			other_fields_parts.append(f'{{{{Information field|name=Call number|value={record.call_number}}}}}')
		other_fields = '\n'.join(other_fields_parts)
		info_lines = [
			'{{Information',
			f'|description = {description_block}',
			f'|date = {date_text}',
			f'|source = {source_text}',
			f'|author = {author_text}',
			'|permission = ',
			'|other versions = ',
		]
		if other_fields:
			info_lines.append(f'|other fields = {other_fields}')
		info_lines.append('}}')
		info_block = '\n'.join(info_lines)

	cat_list: list[str] = []
	for cat in categories:
		cleaned = cat.strip()
		if cleaned.startswith('Category:'):
			cleaned = cleaned[len('Category:'):].strip()
		if cleaned and cleaned not in cat_list:
			cat_list.append(cleaned)
	cat_block = '\n'.join(f'[[Category:{c}]]' for c in cat_list)

	return (
		'== {{int:filedesc}} ==\n'
		f'{info_block}\n\n'
		'== {{int:license-header}} ==\n'
		f'{decision.license_wikitext}\n\n'
		f'{cat_block}\n'
	)


RETRYABLE_UPLOAD_ERROR_CODES = frozenset({
	'stashfailed',
	'backend-fail-internal',
	'internal_api_error',
	'uploadstash-file-not-found',
	'uploadstash-exception',
	'maxlag',
	'readonly',
	'ratelimited',
})

RETRYABLE_UPLOAD_ERROR_PREFIXES = (
	'internal_api_error',
	'uploadstash-',
	'backend-fail-',
)


def upload_to_commons(
	local_path: Path,
	target_filename: str,
	wikitext: str,
	summary: str,
	pywikibot_dir: Path = DEFAULT_PYWIKIBOT_DIR,
	max_attempts: int = 4,
) -> dict[str, Any]:
	'''Upload a verified image to Wikimedia Commons via Pywikibot and return live metadata.

	Retries bounded transient Wikimedia storage-backend errors (such as Swift
	`stashfailed` and `uploadstash-exception` during chunked uploads) while
	verifying that the target page was not already created before re-attempting.
	'''
	os.environ.setdefault('PYWIKIBOT_DIR', str(pywikibot_dir))
	import pywikibot

	pywikibot.config.usernames['commons']['commons'] = 'Vitaly Zdanevich'
	site = pywikibot.Site('commons', 'commons')
	site.login()

	file_page = pywikibot.FilePage(site, f'File:{target_filename}')
	if file_page.exists():
		raise FileExistsError(f'Commons file already exists: {file_page.title()}')

	file_size = local_path.stat().st_size
	chunk_size = 4 * 1024 * 1024 if file_size > 8 * 1024 * 1024 else 0
	ok = False
	for attempt in range(1, max_attempts + 1):
		try:
			ok = site.upload(
				file_page,
				source_filename=str(local_path),
				text=wikitext,
				comment=summary,
				ignore_warnings=False,
				report_success=True,
				chunk_size=chunk_size,
			)
			break
		except pywikibot.exceptions.APIError as exc:
			code = str(getattr(exc, 'code', '') or '').lower()
			if code == 'exists':
				live_page = pywikibot.FilePage(site, f'File:{target_filename}')
				if live_page.exists():
					local_sha1 = hashlib.sha1(local_path.read_bytes()).hexdigest().lower()
					remote_sha1 = str(getattr(live_page.latest_file_info, 'sha1', '') or '').lower()
					if remote_sha1 == local_sha1:
						ok = True
						break
			is_retryable = (
				code in RETRYABLE_UPLOAD_ERROR_CODES
				or code.startswith(RETRYABLE_UPLOAD_ERROR_PREFIXES)
			)
			if not is_retryable or attempt == max_attempts:
				raise
			if pywikibot.FilePage(site, f'File:{target_filename}').exists():
				ok = True
				break
			time.sleep(10 * attempt)
	if not ok:
		raise RuntimeError(f'Pywikibot upload returned False for {target_filename}')

	uploaded_page = pywikibot.FilePage(site, f'File:{target_filename}')
	info = uploaded_page.latest_file_info
	return {
		'title': uploaded_page.title(),
		'url': uploaded_page.full_url(),
		'sha1': info.sha1,
		'size': info.size,
		'width': info.width,
		'height': info.height,
	}

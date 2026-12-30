'''Unit tests for `audit_all_batches` stdlib urllib API retry helper.'''

from email.message import Message
import io
import urllib.error

import pytest

import audit_all_batches


def test_post_api_json_retries_transient_429_and_empty_body(monkeypatch: pytest.MonkeyPatch) -> None:
	'''`post_api_json` must retry HTTP 429 and empty/non-JSON responses before returning parsed JSON.'''
	calls = {'n': 0}

	class FakeResponse:
		def __init__(self, body: bytes) -> None:
			self._body = body

		def read(self) -> bytes:
			return self._body

		def __enter__(self) -> 'FakeResponse':
			return self

		def __exit__(self, exc_type, exc, tb) -> bool:
			return False

	def fake_urlopen(req, timeout: int = 40) -> FakeResponse:
		calls['n'] += 1
		if calls['n'] == 1:
			hdrs = Message()
			hdrs['Retry-After'] = '1'
			raise urllib.error.HTTPError(req.full_url, 429, 'Too Many Requests', hdrs, io.BytesIO(b''))
		if calls['n'] == 2:
			return FakeResponse(b'')
		return FakeResponse(b'{"query": {}}')

	monkeypatch.setattr(audit_all_batches.urllib.request, 'urlopen', fake_urlopen)
	monkeypatch.setattr(audit_all_batches.time, 'sleep', lambda _s: None)
	out = audit_all_batches.post_api_json({'action': 'query'}, {'User-Agent': 'test'})
	assert calls['n'] == 3
	assert out == {'query': {}}


def test_audit_chunk_sizes_use_mediawiki_max_50() -> None:
	'''File and category query chunk sizes use MediaWiki standard 50-title limit to scale past 7,000+ files.'''
	assert audit_all_batches.FILE_CHUNK_SIZE == 50
	assert audit_all_batches.CATEGORY_CHUNK_SIZE == 50

'''Unit tests for `audit_all_batches` API retry helper using mock HTTP responses.'''

import pytest
import requests

import audit_all_batches


def test_post_api_json_retries_transient_429_and_empty_body(monkeypatch: pytest.MonkeyPatch) -> None:
	'''`post_api_json` must retry HTTP 429 and empty/non-JSON responses before returning parsed JSON.'''
	calls = {'n': 0}

	class FakeResponse:
		def __init__(self, status_code: int, text: str, payload: dict | None = None, headers: dict | None = None) -> None:
			self.status_code = status_code
			self.text = text
			self._payload = payload
			self.headers = headers or {}

		def json(self) -> dict:
			if self._payload is None:
				raise requests.exceptions.JSONDecodeError('Expecting value', self.text, 0)
			return self._payload

	def fake_post(url: str, headers: dict, data: dict, timeout: int = 40) -> FakeResponse:
		calls['n'] += 1
		if calls['n'] == 1:
			return FakeResponse(429, '', headers={'Retry-After': '1'})
		if calls['n'] == 2:
			return FakeResponse(200, '')
		return FakeResponse(200, '{"query": {}}', payload={'query': {}})

	monkeypatch.setattr(audit_all_batches.requests, 'post', fake_post)
	monkeypatch.setattr(audit_all_batches.time, 'sleep', lambda _s: None)
	out = audit_all_batches.post_api_json({'action': 'query'}, {'User-Agent': 'test'})
	assert calls['n'] == 3
	assert out == {'query': {}}

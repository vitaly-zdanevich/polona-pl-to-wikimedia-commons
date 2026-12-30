'''Unit tests for Wikimedia Commons upload retry behavior in `commons_ops`.'''

import hashlib
import io
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import urllib.error

import pytest

import commons_ops


class _FakeAPIError(Exception):
	'''Minimal mock for `pywikibot.exceptions.APIError`.'''

	def __init__(self, code: str, info: str = '') -> None:
		super().__init__(f'{code}: {info}')
		self.code = code
		self.info = info


def _install_fake_pywikibot(
	monkeypatch: pytest.MonkeyPatch,
	upload_outcomes: list[object],
	*,
	exists_after_upload: bool = False,
	remote_sha1: str = 'a' * 40,
) -> dict[str, int]:
	'''Install an in-memory mock `pywikibot` module without network or external dependencies.'''
	calls = {'upload': 0, 'sleep': 0}

	class _FakeFilePage:
		def __init__(self, _site: object, title: str) -> None:
			self._title = title
			self.latest_file_info = SimpleNamespace(
				sha1=remote_sha1,
				size=12345,
				width=1000,
				height=800,
			)

		def exists(self) -> bool:
			return exists_after_upload and calls['upload'] > 0

		def title(self) -> str:
			return self._title

		def full_url(self) -> str:
			return f'https://commons.wikimedia.org/wiki/{self._title}'

	class _FakeSite:
		def login(self) -> None:
			return None

		def upload(self, *_args: object, **_kwargs: object) -> bool:
			idx = calls['upload']
			calls['upload'] += 1
			outcome = upload_outcomes[idx]
			if isinstance(outcome, Exception):
				raise outcome
			return bool(outcome)

	fake_pwb = ModuleType('pywikibot')
	fake_pwb.config = SimpleNamespace(usernames={'commons': {}})
	fake_pwb.Site = lambda *_a, **_kw: _FakeSite()
	fake_pwb.FilePage = _FakeFilePage
	fake_pwb.exceptions = SimpleNamespace(APIError=_FakeAPIError)

	monkeypatch.setitem(sys.modules, 'pywikibot', fake_pwb)
	monkeypatch.setattr(commons_ops.time, 'sleep', lambda _s: calls.__setitem__('sleep', calls['sleep'] + 1))
	return calls


def test_upload_to_commons_retries_uploadstash_exception(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	'''Transient Swift `uploadstash-exception` errors must be retried instead of aborting.'''
	img = tmp_path / 'sample.jpg'
	img.write_bytes(b'jpeg-bytes')
	calls = _install_fake_pywikibot(
		monkeypatch,
		[
			_FakeAPIError('uploadstash-exception', 'Could not store upload in local-swift-eqiad'),
			True,
		],
	)

	res = commons_ops.upload_to_commons(img, 'Sample.jpg', '== desc ==', 'summary', max_attempts=3)

	assert res['title'] == 'File:Sample.jpg'
	assert calls['upload'] == 2
	assert calls['sleep'] == 1


def test_upload_to_commons_does_not_retry_non_transient_api_error(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	'''Permanent API errors like `verification-error` must fail immediately without retries.'''
	img = tmp_path / 'bad.jpg'
	img.write_bytes(b'jpeg-bytes')
	calls = _install_fake_pywikibot(
		monkeypatch,
		[_FakeAPIError('verification-error', 'File extension does not match MIME type')],
	)

	with pytest.raises(_FakeAPIError):
		commons_ops.upload_to_commons(img, 'Bad.jpg', '== desc ==', 'summary', max_attempts=3)

	assert calls['upload'] == 1
	assert calls['sleep'] == 0


def test_upload_to_commons_recovers_exists_error_when_live_sha1_matches(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	'''Recover cleanly when a timed-out upload succeeded server-side and Pywikibot retry raises `exists`.'''
	payload = b'jpeg-bytes-matching'
	img = tmp_path / 'sample.jpg'
	img.write_bytes(payload)
	expected_sha1 = hashlib.sha1(payload).hexdigest()
	calls = _install_fake_pywikibot(
		monkeypatch,
		[_FakeAPIError('exists', 'File Sample.jpg already exists.')],
		exists_after_upload=True,
		remote_sha1=expected_sha1,
	)

	res = commons_ops.upload_to_commons(img, 'Sample.jpg', '== desc ==', 'summary', max_attempts=3)

	assert res['title'] == 'File:Sample.jpg'
	assert res['sha1'] == expected_sha1
	assert calls['upload'] == 1
	assert calls['sleep'] == 0


def test_upload_to_commons_raises_exists_error_when_live_sha1_differs(
	tmp_path: Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	'''Never silently accept an `exists` upload error if the remote file SHA-1 differs from local bytes.'''
	img = tmp_path / 'sample.jpg'
	img.write_bytes(b'local-jpeg-bytes')
	calls = _install_fake_pywikibot(
		monkeypatch,
		[_FakeAPIError('exists', 'File Sample.jpg already exists.')],
		exists_after_upload=True,
		remote_sha1='b' * 40,
	)

	with pytest.raises(_FakeAPIError):
		commons_ops.upload_to_commons(img, 'Sample.jpg', '== desc ==', 'summary', max_attempts=3)

	assert calls['upload'] == 1
	assert calls['sleep'] == 0


def test_check_commons_sha1_retries_transient_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
	'''Transient network timeouts in `check_commons_sha1` must be retried instead of aborting a batch.'''
	attempts = {'open': 0, 'sleep': 0}

	class _FakeResp(io.BytesIO):
		def __enter__(self) -> '_FakeResp':
			return self

		def __exit__(self, *_args: object) -> None:
			return None

	def _fake_urlopen(_req: object, timeout: int = 25) -> _FakeResp:
		attempts['open'] += 1
		if attempts['open'] == 1:
			raise urllib.error.URLError('timed out')
		body = json.dumps({'query': {'allimages': [{'title': 'File:Existing.jpg'}]}}).encode('utf-8')
		return _FakeResp(body)

	monkeypatch.setattr(commons_ops.urllib.request, 'urlopen', _fake_urlopen)
	monkeypatch.setattr(commons_ops.time, 'sleep', lambda _s: attempts.__setitem__('sleep', attempts['sleep'] + 1))

	titles = commons_ops.check_commons_sha1('a' * 40)

	assert titles == ['File:Existing.jpg']
	assert attempts['open'] == 2
	assert attempts['sleep'] == 1

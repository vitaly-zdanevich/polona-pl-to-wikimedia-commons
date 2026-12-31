'''Unit tests for `batch_runner` using mock Polona records and mock Wikimedia Commons calls.'''

import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image
import pytest

import batch_runner


def _write_sample_meta(path: Path) -> None:
	'''Create minimal valid Polona v2 search_hit + object_json metadata for testing.'''
	meta = [
		{
			'seq': 1,
			'raw_search_hit': {
				'objectId': '11111111-2222-3333-4444-555555555555',
				'basicFields': {
					'title': {'values': ['Test Historic Map of Poland']},
					'creatorForSearch': {'values': ['Sanson, Nicolas (1600-1667)']},
					'dateDescriptive': {'values': ['1663']},
				},
				'expandedFields': {
					'callNumber': {'values': ['ZZK 999']},
					'rights': {'values': ['Domena publiczna']},
					'category': {'values': ['Mapy i Atlasy']},
				},
				'hiddenFields': {
					'date': {'values': ['1663-01-01']},
				},
				'attributes': {
					'idInOldSystem': {'stringValue': '123456'},
					'instanceName': {'stringValue': 'Biblioteka Narodowa'},
				},
			},
			'raw_object_json': {
				'uuid': '11111111-2222-3333-4444-555555555555',
				'copyrightProtected': False,
				'license': {'baseName': 'Domena publiczna'},
				'tiles': [
					{
						'uuid': 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee',
						'info': 'https://polona.pl/iiif/test/info.json',
						'width': 2000,
						'height': 1500,
					}
				],
			},
		}
	]
	path.write_text(json.dumps(meta), encoding='utf-8')


def _write_manifest(tmp_path: Path, meta_path: Path, *, death_years: dict[str, int] | None = None) -> Path:
	'''Write a sample batch manifest JSON pointing to temporary paths.'''
	manifest = {
		'batch': 999,
		'summary_title': 'Mock Batch 999',
		'meta_path': str(meta_path),
		'full_dir': str(tmp_path / 'full'),
		'receipts_path': str(tmp_path / 'batch999_receipts.json'),
		'creator_death_years': death_years if death_years is not None else {'Sanson, Nicolas (1600-1667)': 1667},
		'items': [
			{
				'seq': 1,
				'stem': 'Nicolas Sanson - Test Map (1663, Polona ZZK 999)',
				'description_en': '1663 test map.',
				'categories': ['1663 maps', 'National Library of Poland'],
				'date_override': '1663',
			}
		],
	}
	mp = tmp_path / 'batch999.json'
	mp.write_text(json.dumps(manifest), encoding='utf-8')
	return mp


def test_dry_run_passes_rights_gate_without_network(tmp_path: Path) -> None:
	'''Dry-run validates eligible manifest items cleanly without downloading or uploading.'''
	meta_path = tmp_path / 'meta.json'
	_write_sample_meta(meta_path)
	mp = _write_manifest(tmp_path, meta_path)
	manifest = batch_runner.load_manifest(mp)
	receipts = batch_runner.run_batch(manifest, dry_run=True, quiet=True, client=SimpleNamespace())
	assert receipts == []


def test_rights_gate_rejects_in_copyright_death_year(tmp_path: Path) -> None:
	'''Rights gate rejects works whose creator died within the last 70 years.'''
	meta_path = tmp_path / 'meta.json'
	_write_sample_meta(meta_path)
	mp = _write_manifest(tmp_path, meta_path, death_years={'Sanson, Nicolas (1600-1667)': 1980})
	manifest = batch_runner.load_manifest(mp)
	with pytest.raises(RuntimeError, match='Rights gate rejected'):
		batch_runner.run_batch(manifest, dry_run=True, quiet=True, client=SimpleNamespace())


def test_upload_writes_deterministic_receipts_and_skips_sha1_dup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	'''Full run downloads mock JPEG, skips SHA-1 duplicates cleanly, or writes uploaded receipt.'''
	meta_path = tmp_path / 'meta.json'
	_write_sample_meta(meta_path)
	mp = _write_manifest(tmp_path, meta_path)
	manifest = batch_runner.load_manifest(mp)

	class FakeClient:
		def download_image(self, url: str, dest: Path, timeout: int = 600) -> tuple[bytes, str, str]:
			dest.parent.mkdir(parents=True, exist_ok=True)
			Image.new('RGB', (1200, 900), (200, 190, 170)).save(dest, format='JPEG')
			raw = dest.read_bytes()
			return raw, 'a' * 40, 'b' * 64

	monkeypatch.setattr(batch_runner.commons_ops, 'check_commons_sha1', lambda sha1: ['File:Existing.jpg'])
	receipts = batch_runner.run_batch(manifest, dry_run=False, quiet=True, client=FakeClient())
	assert len(receipts) == 1
	assert receipts[0]['status'] == 'duplicate_sha1'
	assert receipts[0]['existing_titles'] == ['File:Existing.jpg']
	assert manifest.receipts_path.exists()


def test_retries_empty_or_corrupt_iiif_download(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	'''Runner must retry and recover when Polona IIIF returns a 0-byte or corrupt JPEG body.'''
	meta_path = tmp_path / 'meta.json'
	_write_sample_meta(meta_path)
	mp = _write_manifest(tmp_path, meta_path)
	manifest = batch_runner.load_manifest(mp)
	attempts = {'count': 0}

	class FlakyClient:
		def download_image(self, url: str, dest: Path, timeout: int = 600) -> tuple[bytes, str, str]:
			attempts['count'] += 1
			dest.parent.mkdir(parents=True, exist_ok=True)
			if attempts['count'] == 1:
				dest.write_bytes(b'')
				return b'', '0' * 40, '0' * 64
			Image.new('RGB', (1200, 900), (180, 170, 160)).save(dest, format='JPEG')
			raw = dest.read_bytes()
			return raw, 'c' * 40, 'd' * 64

	monkeypatch.setattr(batch_runner.time, 'sleep', lambda _s: None)
	monkeypatch.setattr(batch_runner.commons_ops, 'check_commons_sha1', lambda sha1: ['File:Existing.jpg'])
	receipts = batch_runner.run_batch(manifest, dry_run=False, quiet=True, client=FlakyClient())
	assert attempts['count'] == 2
	assert len(receipts) == 1
	assert receipts[0]['status'] == 'duplicate_sha1'


def test_discards_corrupt_cached_file_and_redownloads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	'''Runner must discard a corrupt or truncated cached file on disk and re-download cleanly.'''
	meta_path = tmp_path / 'meta.json'
	_write_sample_meta(meta_path)
	mp = _write_manifest(tmp_path, meta_path)
	manifest = batch_runner.load_manifest(mp)
	manifest.full_dir.mkdir(parents=True, exist_ok=True)
	stale = manifest.full_dir / '01_11111111-222.jpg'
	stale.write_bytes(b'not-a-valid-jpeg' * 1000)
	downloaded = {'count': 0}

	class GoodClient:
		def download_image(self, url: str, dest: Path, timeout: int = 600) -> tuple[bytes, str, str]:
			downloaded['count'] += 1
			Image.new('RGB', (1200, 900), (190, 180, 170)).save(dest, format='JPEG')
			raw = dest.read_bytes()
			return raw, 'e' * 40, 'f' * 64

	monkeypatch.setattr(batch_runner.commons_ops, 'check_commons_sha1', lambda sha1: ['File:Existing.jpg'])
	receipts = batch_runner.run_batch(manifest, dry_run=False, quiet=True, client=GoodClient())
	assert downloaded['count'] == 1
	assert len(receipts) == 1
	assert receipts[0]['status'] == 'duplicate_sha1'


def test_resumes_past_existing_duplicate_sha1_receipt(tmp_path: Path) -> None:
	'''Runner treats pre-recorded `duplicate_sha1` receipts as already completed on resume.'''
	meta_path = tmp_path / 'meta.json'
	_write_sample_meta(meta_path)
	mp = _write_manifest(tmp_path, meta_path)
	manifest = batch_runner.load_manifest(mp)
	existing = [{
		'batch': 999,
		'seq': 1,
		'object_id': '11111111-2222-3333-4444-555555555555',
		'status': 'duplicate_sha1',
		'existing_titles': ['File:Existing.jpg'],
		'sha1': 'a' * 40,
	}]
	batch_runner.save_receipts(manifest.receipts_path, existing)

	class NeverDownloadClient:
		def download_image(self, url: str, dest: Path, timeout: int = 600) -> tuple[bytes, str, str]:
			raise AssertionError('Should not re-download an object already recorded as duplicate_sha1')

	receipts = batch_runner.run_batch(manifest, dry_run=False, quiet=True, client=NeverDownloadClient())
	assert receipts == existing

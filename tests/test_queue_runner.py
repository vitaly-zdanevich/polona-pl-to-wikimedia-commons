'''Unit tests for `queue_runner` live audit parsing and queue pre-validation.'''

from pathlib import Path
import pytest

import queue_runner


def test_parse_audit_summary_accepts_clean_audit() -> None:
	'''Clean GLOBAL LIVE AUDIT line parses checked count and MiB total.'''
	out = (
		'LOCAL RECEIPTS: batches=94, uploaded=2414, dup_titles=0, dup_sha1s=0, bad_sha1s=0\n'
		'GLOBAL LIVE AUDIT: checked=2414, total_mib=27825.88, missing_files=0, '
		'missing_polona_cat=0, warnings=0 [], redlinks=0 [], soft_redirs=0 []\n'
	)
	parsed = queue_runner.parse_audit_summary(out)
	assert parsed == {'checked': 2414, 'total_mib': 27825.88}


def test_parse_audit_summary_rejects_any_nonzero_issue() -> None:
	'''Any missing file, warning, redlink, or soft redirect raises RuntimeError.'''
	bad_out = (
		'GLOBAL LIVE AUDIT: checked=2414, total_mib=27825.88, missing_files=0, '
		'missing_polona_cat=0, warnings=0 [], redlinks=1 [\'Category:Foo\'], soft_redirs=0 []\n'
	)
	with pytest.raises(RuntimeError, match='Live Commons audit failed'):
		queue_runner.parse_audit_summary(bad_out)


def test_validate_queue_detects_missing_files(tmp_path: Path) -> None:
	'''Queue validation catches missing uploaders and embed scripts before running.'''
	job = queue_runner.QueuedBatchJob(
		batch=999,
		uploader='upload_batch999.py',
		is_manifest=False,
		receipts='batch999_receipts.json',
		commit_subject_prefix='Add Batch 999',
		commit_highlights='Highlights.',
		embed_script='embed_wave999_wiki.py',
	)
	errs = queue_runner.validate_queue([job], tmp_path)
	assert any('Missing uploader' in e for e in errs)
	assert any('Missing embed script' in e for e in errs)

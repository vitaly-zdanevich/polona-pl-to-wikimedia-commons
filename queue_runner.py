'''Sequential unattended queue runner for preflighted Polona.pl batches.

Executes each queued batch through the complete verified lifecycle in one
background process without dropping a single quality gate:
1. Upload scans (via Python uploader script or `batch_runner.py <manifest.json>`).
2. Run `audit_all_batches.py` live Wikimedia Commons audit (hard-fail on any issue).
3. Run optional zero-image-guarded Wikipedia embedder (`embed_wave<W>_wiki.py`).
4. Run `pytest -q` full unit test suite.
5. Prune `downloads/batch<N>_full` and `downloads/batch<N>_discovery`.
6. Create atomic git commits with `Co-authored-by`, increment git tags
   (`v0.<N>.0` for batch upload, `v0.<N>.1` for wiki embeds if present), and push.

Verbose subprocess logs are stored under `downloads/queue_logs/` so stdout stays
compact and token-efficient.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Any


COAUTHOR = 'Co-authored-by: OpenAI ChatGPT <noreply@openai.com>'
AUDIT_TIMEOUT_SECONDS = 900
AUDIT_LINE_RE = re.compile(
	r'GLOBAL LIVE AUDIT:\s*checked=(\d+),\s*total_mib=([\d.]+),\s*missing_files=(\d+),'
	r'\s*missing_polona_cat=(\d+),\s*warnings=(\d+).*?redlinks=(\d+).*?soft_redirs=(\d+)'
)


@dataclass(frozen=True)
class QueuedBatchJob:
	'''One preflighted batch job in a sequential upload queue.'''

	batch: int
	uploader: str
	is_manifest: bool
	receipts: str
	commit_subject_prefix: str
	commit_highlights: str
	embed_script: str = ''
	embed_receipts: str = ''
	embed_wave: int = 0
	embed_description: str = ''


def parse_audit_summary(output: str) -> dict[str, Any]:
	'''Parse `audit_all_batches.py` live summary line and fail if any issue is non-zero.'''
	m = AUDIT_LINE_RE.search(output)
	if not m:
		raise RuntimeError('Could not locate GLOBAL LIVE AUDIT summary in audit_all_batches.py output')
	checked = int(m.group(1))
	total_mib = float(m.group(2))
	missing = int(m.group(3))
	missing_cat = int(m.group(4))
	warnings = int(m.group(5))
	redlinks = int(m.group(6))
	soft_redirs = int(m.group(7))
	if any(x != 0 for x in (missing, missing_cat, warnings, redlinks, soft_redirs)):
		raise RuntimeError(
			f'Live Commons audit failed: missing={missing}, missing_polona_cat={missing_cat}, '
			f'warnings={warnings}, redlinks={redlinks}, soft_redirs={soft_redirs}'
		)
	return {'checked': checked, 'total_mib': total_mib}


def load_queue(queue_path: Path) -> list[QueuedBatchJob]:
	'''Load ordered `QueuedBatchJob` entries from a JSON queue specification.'''
	raw = json.loads(queue_path.read_text(encoding='utf-8'))
	return [
		QueuedBatchJob(
			batch=int(j['batch']),
			uploader=str(j['uploader']),
			is_manifest=bool(j.get('is_manifest', False)),
			receipts=str(j.get('receipts', f'batch{j["batch"]}_receipts.json')),
			commit_subject_prefix=str(j.get('commit_subject_prefix', f'Add Polona Batch {j["batch"]} uploader and receipts')),
			commit_highlights=str(j['commit_highlights']),
			embed_script=str(j.get('embed_script', '')),
			embed_receipts=str(j.get('embed_receipts', '')),
			embed_wave=int(j.get('embed_wave', 0)),
			embed_description=str(j.get('embed_description', '')),
		)
		for j in raw
	]


def _run_step(cmd: list[str], *, cwd: Path, log_path: Path, timeout: int) -> str:
	'''Run a subprocess command, saving combined output to `log_path` and raising on failure.'''
	proc = subprocess.run(
		cmd,
		cwd=str(cwd),
		stdout=subprocess.PIPE,
		stderr=subprocess.STDOUT,
		text=True,
		timeout=timeout,
	)
	log_path.parent.mkdir(parents=True, exist_ok=True)
	log_path.write_text(proc.stdout, encoding='utf-8')
	if proc.returncode != 0:
		tail = '\n'.join(proc.stdout.splitlines()[-25:])
		raise RuntimeError(f'Command failed (rc={proc.returncode}): {" ".join(cmd)}\nLog: {log_path}\n{tail}')
	return proc.stdout


def _run_audit_with_retry(repo: Path, audit_log: Path) -> str:
	'''Run `audit_all_batches.py` with scaled timeout, retrying once on timeout or transient network error.'''
	cmd = [sys.executable, 'audit_all_batches.py']
	try:
		return _run_step(cmd, cwd=repo, log_path=audit_log, timeout=AUDIT_TIMEOUT_SECONDS)
	except subprocess.TimeoutExpired:
		time.sleep(5.0)
		return _run_step(cmd, cwd=repo, log_path=audit_log, timeout=AUDIT_TIMEOUT_SECONDS)
	except RuntimeError as exc:
		if 'NameResolutionError' in str(exc) or 'ConnectionError' in str(exc) or 'ReadTimeout' in str(exc):
			time.sleep(5.0)
			return _run_step(cmd, cwd=repo, log_path=audit_log, timeout=AUDIT_TIMEOUT_SECONDS)
		raise


def _git_tag_exists(repo: Path, tag: str) -> bool:
	'''Return True if git tag already exists locally.'''
	proc = subprocess.run(['git', 'tag', '-l', tag], cwd=str(repo), capture_output=True, text=True)
	return tag in proc.stdout.splitlines()


def validate_queue(jobs: list[QueuedBatchJob], repo: Path) -> list[str]:
	'''Pre-validate that every queued uploader, embedder, and git tag is ready before starting.'''
	errors: list[str] = []
	for job in jobs:
		up_path = repo / job.uploader
		if not up_path.exists():
			errors.append(f'Missing uploader: {job.uploader}')
		if job.embed_script and not (repo / job.embed_script).exists():
			errors.append(f'Missing embed script: {job.embed_script}')
		tag0 = f'v0.{job.batch}.0'
		if _git_tag_exists(repo, tag0):
			errors.append(f'Tag already exists: {tag0}')
	return errors


def process_job(job: QueuedBatchJob, repo: Path, log_dir: Path, *, skip_upload: bool = False) -> dict[str, Any]:
	'''Run one batch job end-to-end: upload -> audit -> zero-image embed -> pytest -> prune -> commit/tag/push.'''
	t0 = time.monotonic()
	tag0 = f'v0.{job.batch}.0'
	if _git_tag_exists(repo, tag0):
		print(f'QUEUE SKIP batch {job.batch}: tag {tag0} already exists', flush=True)
		return {'batch': job.batch, 'status': 'already_tagged'}

	# 1. Upload (unless already uploaded and caller passed skip_upload)
	if not skip_upload:
		up_cmd = [sys.executable, 'batch_runner.py', job.uploader] if job.is_manifest else [sys.executable, job.uploader]
		_run_step(up_cmd, cwd=repo, log_path=log_dir / f'batch{job.batch}_upload.log', timeout=3000)

	# Count uploaded scans and MiB from batch receipts
	receipts_data = json.loads((repo / job.receipts).read_text(encoding='utf-8'))
	uploaded_rows = [r for r in receipts_data if r.get('status') == 'uploaded']
	batch_count = len(uploaded_rows)
	batch_mib = sum(int(r.get('bytes', 0)) for r in uploaded_rows) / 1048576.0

	# 2. Live Commons audit (retry once on timeout or transient DNS/network hiccup)
	audit_log = log_dir / f'batch{job.batch}_audit.log'
	audit_out = _run_audit_with_retry(repo, audit_log)
	audit = parse_audit_summary(audit_out)
	total_gib = audit['total_mib'] / 1024.0

	# 3. Optional zero-image-guarded Wikipedia embeds
	embedded_count = 0
	if job.embed_script:
		_run_step([sys.executable, job.embed_script], cwd=repo, log_path=log_dir / f'batch{job.batch}_embed.log', timeout=240)
		if job.embed_receipts and (repo / job.embed_receipts).exists():
			erows = json.loads((repo / job.embed_receipts).read_text(encoding='utf-8'))
			embedded_count = len([r for r in erows if r.get('status') == 'embedded'])

	# 4. Unit tests
	_run_step(['pytest', '-q'], cwd=repo, log_path=log_dir / f'batch{job.batch}_pytest.log', timeout=120)

	# 5. Prune temporary download folders
	for folder in (repo / 'downloads' / f'batch{job.batch}_full', repo / 'downloads' / f'batch{job.batch}_discovery'):
		if folder.exists():
			shutil.rmtree(folder)

	# 6. Atomic commit + tag for batch upload
	subject0 = f'{job.commit_subject_prefix} ({batch_count} scans -> {audit["checked"]:,} live, {total_gib:.2f} GiB)'
	body0 = (
		f'Upload {batch_count} dual-jurisdiction public-domain full-resolution IIIF scans from '
		f'Polona.pl ({batch_mib:.2f} MiB), reaching {audit["checked"]:,} live audited Wikimedia Commons '
		f'files ({audit["total_mib"]:.2f} MiB / {total_gib:.2f} GiB) with zero missing files, '
		f'warnings, redlinks, or soft redirects. {job.commit_highlights}\n\n{COAUTHOR}'
	)
	_run_step(['git', 'add', job.uploader, job.receipts], cwd=repo, log_path=log_dir / f'batch{job.batch}_git.log', timeout=60)
	_run_step(['git', 'commit', '-m', f'{subject0}\n\n{body0}'], cwd=repo, log_path=log_dir / f'batch{job.batch}_git.log', timeout=60)
	_run_step(['git', 'tag', tag0], cwd=repo, log_path=log_dir / f'batch{job.batch}_git.log', timeout=30)

	# 7. Atomic commit + tag for zero-image Wikipedia embeds (if embed script ran)
	tags_created = [tag0]
	if job.embed_script and job.embed_receipts and (repo / job.embed_receipts).exists():
		tag1 = f'v0.{job.batch}.1'
		subject1 = f'Add Wave {job.embed_wave} zero-image Wikipedia embeds and receipts ({embedded_count} embeds)'
		body1 = (
			f'Embed {embedded_count} verified high-resolution Batch {job.batch} Polona scans strictly '
			f'into unillustrated (zero-image) direct-subject Wikipedia articles guarded at runtime by '
			f'wiki_zero_image_guard. {job.embed_description}\n\n{COAUTHOR}'
		)
		_run_step(['git', 'add', job.embed_script, job.embed_receipts], cwd=repo, log_path=log_dir / f'batch{job.batch}_git_embed.log', timeout=60)
		_run_step(['git', 'commit', '-m', f'{subject1}\n\n{body1}'], cwd=repo, log_path=log_dir / f'batch{job.batch}_git_embed.log', timeout=60)
		_run_step(['git', 'tag', tag1], cwd=repo, log_path=log_dir / f'batch{job.batch}_git_embed.log', timeout=30)
		tags_created.append(tag1)

	# 8. Push main + tags
	_run_step(['git', 'push', 'origin', 'main', '--tags'], cwd=repo, log_path=log_dir / f'batch{job.batch}_push.log', timeout=120)

	elapsed = time.monotonic() - t0
	print(
		f'QUEUE DONE batch={job.batch} | +{batch_count} scans ({batch_mib:.1f} MiB) | '
		f'live={audit["checked"]} ({total_gib:.2f} GiB) | wiki_embeds={embedded_count} | '
		f'tags={",".join(tags_created)} | {elapsed:.0f}s',
		flush=True,
	)
	return {
		'batch': job.batch,
		'uploaded': batch_count,
		'live_total': audit['checked'],
		'total_gib': round(total_gib, 2),
		'wiki_embeds': embedded_count,
		'tags': tags_created,
	}


def main(argv: list[str] | None = None) -> int:
	'''CLI entrypoint: `python3 queue_runner.py <queue.json> [--dry-run] [--skip-first-upload]`.'''
	args = list(sys.argv[1:] if argv is None else argv)
	if not args or args[0].startswith('-'):
		print('Usage: queue_runner.py <queue.json> [--dry-run] [--skip-first-upload]', file=sys.stderr)
		return 2
	queue_path = Path(args[0])
	dry_run = '--dry-run' in args
	skip_first_upload = '--skip-first-upload' in args
	repo = Path.cwd()
	log_dir = repo / 'downloads' / 'queue_logs'
	jobs = load_queue(queue_path)
	errors = validate_queue(jobs, repo)
	if errors:
		print('QUEUE VALIDATION FAILED:\n' + '\n'.join(f'  - {e}' for e in errors), file=sys.stderr)
		return 1
	if dry_run:
		print(f'QUEUE DRY-RUN OK: {len(jobs)} batches validated ({[j.batch for j in jobs]})', flush=True)
		return 0

	results = []
	for idx, job in enumerate(jobs):
		res = process_job(job, repo, log_dir, skip_upload=(skip_first_upload and idx == 0))
		results.append(res)
	print(f'QUEUE COMPLETE: {len(results)} batches processed -> live={results[-1].get("live_total")}', flush=True)
	return 0


if __name__ == '__main__':
	raise SystemExit(main())

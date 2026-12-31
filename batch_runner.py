'''Data-driven Polona.pl batch uploader powered by compact JSON manifests.

Replaces repetitive 500-line per-batch Python upload scripts with a single
well-tested runner while keeping the exact same dual-jurisdiction rights gate,
SHA-1 deduplication, Wikimedia Commons wikitext builder, and deterministic
`batch<N>_receipts.json` output format expected by `audit_all_batches.py`.
'''

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys
import time
from typing import Any

from PIL import Image, UnidentifiedImageError

import commons_ops
from polona_client import PolonaClient, parse_search_hit
import rights


Image.MAX_IMAGE_PIXELS = None


@dataclass(frozen=True)
class ManifestItem:
	'''One curated scan entry inside a Polona batch JSON manifest.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


@dataclass(frozen=True)
class BatchManifest:
	'''Parsed batch upload manifest loaded from JSON.'''

	batch: int
	summary_title: str
	summary_body: str
	meta_path: Path
	full_dir: Path
	receipts_path: Path
	creator_death_years: dict[str, int]
	items: tuple[ManifestItem, ...]


def load_manifest(path: Path) -> BatchManifest:
	'''Load and validate a Polona batch JSON manifest.'''
	raw = json.loads(path.read_text(encoding='utf-8'))
	batch_num = int(raw['batch'])
	items = tuple(
		ManifestItem(
			seq=int(it['seq']),
			stem=str(it['stem']),
			description_en=str(it['description_en']),
			categories=tuple(str(c) for c in it['categories']),
			page_index=int(it.get('page_index', 0)),
			use_artwork_template=bool(it.get('use_artwork_template', False)),
			author_override=str(it.get('author_override', '')),
			date_override=str(it.get('date_override', '')),
			allow_anonymous_override=bool(it.get('allow_anonymous_override', False)),
		)
		for it in raw['items']
	)
	death_years = {str(k): int(v) for k, v in raw.get('creator_death_years', {}).items()}
	return BatchManifest(
		batch=batch_num,
		summary_title=str(raw.get('summary_title', f'Polona Batch {batch_num}')),
		summary_body=str(raw.get('summary_body', '')),
		meta_path=Path(raw.get('meta_path', f'downloads/batch{batch_num}_discovery/meta.json')),
		full_dir=Path(raw.get('full_dir', f'downloads/batch{batch_num}_full')),
		receipts_path=Path(raw.get('receipts_path', f'batch{batch_num}_receipts.json')),
		creator_death_years=death_years,
		items=items,
	)


def load_receipts(path: Path) -> list[dict[str, Any]]:
	'''Load existing batch upload receipts for idempotent resumption.'''
	if path.exists():
		return json.loads(path.read_text(encoding='utf-8'))
	return []


def save_receipts(path: Path, receipts: list[dict[str, Any]]) -> None:
	'''Write deterministic JSON receipts file with trailing newline.'''
	path.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def _inspect_valid_image(path: Path) -> tuple[int, int] | None:
	'''Return `(width, height)` if `path` is a non-empty valid image, else `None`.'''
	if not path.exists() or path.stat().st_size == 0:
		return None
	try:
		with Image.open(path) as im:
			dims = im.size
			im.verify()
		return dims
	except (OSError, UnidentifiedImageError, ValueError):
		return None


def download_valid_image(
	polona: Any,
	url: str,
	local_path: Path,
	*,
	order: int,
	total: int,
	label: str,
	quiet: bool = False,
	max_attempts: int = 4,
	timeout: int = 600,
) -> tuple[bytes, str, str, int, int]:
	'''Return valid image bytes, hashes, and dimensions, retrying empty or corrupt IIIF responses.'''
	cached_dims = _inspect_valid_image(local_path)
	if cached_dims is not None:
		raw_bytes = local_path.read_bytes()
		return (
			raw_bytes,
			hashlib.sha1(raw_bytes).hexdigest(),
			hashlib.sha256(raw_bytes).hexdigest(),
			cached_dims[0],
			cached_dims[1],
		)
	if local_path.exists():
		local_path.unlink(missing_ok=True)

	last_error: Exception | None = None
	for attempt in range(1, max_attempts + 1):
		t0 = time.monotonic()
		try:
			raw_bytes, sha1, sha256 = polona.download_image(url, local_path, timeout=timeout)
			dims = _inspect_valid_image(local_path)
			if raw_bytes and dims is not None:
				if not quiet:
					print(
						f'DOWNLOADED [{order:02d}/{total}] {len(raw_bytes) / 1048576:.2f} MiB '
						f'in {time.monotonic() - t0:.1f}s ({label})',
						flush=True,
					)
				return raw_bytes, sha1, sha256, dims[0], dims[1]
			raise UnidentifiedImageError(
				f'Empty or corrupt IIIF image ({len(raw_bytes)} bytes) for {local_path.name}'
			)
		except Exception as exc:
			last_error = exc
			local_path.unlink(missing_ok=True)
			if attempt >= max_attempts:
				break
			if not quiet:
				print(
					f'RETRY DOWNLOAD [{order:02d}/{total}] attempt {attempt}/{max_attempts} '
					f'failed ({exc}); retrying in {3 * attempt}s',
					flush=True,
				)
			time.sleep(3.0 * attempt)

	assert last_error is not None
	raise last_error


def run_batch(
	manifest: BatchManifest,
	*,
	dry_run: bool = False,
	quiet: bool = False,
	current_year: int = 2026,
	client: Any | None = None,
) -> list[dict[str, Any]]:
	'''Execute dry-run validation or full download-and-upload for a JSON batch manifest.'''
	meta = {int(r['seq']): r for r in json.loads(manifest.meta_path.read_text(encoding='utf-8'))}
	receipts = load_receipts(manifest.receipts_path)
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'duplicate_sha1', 'skipped_sha1'}}
	polona = client if client is not None else PolonaClient(timeout=180)
	if not dry_run:
		manifest.full_dir.mkdir(parents=True, exist_ok=True)

	total = len(manifest.items)
	for order, item in enumerate(manifest.items, 1):
		row = meta[item.seq]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=manifest.creator_death_years,
			allow_anonymous_override=item.allow_anonymous_override,
			current_year=current_year,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order:02d}] #{item.seq} ({oid}): {decision.reason}')
		if dry_run:
			if not quiet:
				title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
				print(
					f'DRY-RUN [{order:02d}/{total}] OK #{item.seq:02d} {oid} | '
					f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
					flush=True,
				)
			continue
		if oid in done_ids:
			if not quiet:
				print(f'SKIP [{order:02d}/{total}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[item.page_index]
		local_path = manifest.full_dir / f'{order:02d}_{oid[:12]}.jpg'
		raw_bytes, sha1, sha256, width, height = download_valid_image(
			polona,
			tile.image_url('max'),
			local_path,
			order=order,
			total=total,
			label=rec.call_number or oid,
			quiet=quiet,
		)
		if max(width, height) < 800:
			raise RuntimeError(f'Unexpectedly small full scan for {oid}: {width}x{height}')

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': manifest.batch,
				'seq': item.seq,
				'object_id': oid,
				'old_id': rec.old_id,
				'status': 'duplicate_sha1',
				'existing_titles': dup_sha1,
				'sha1': sha1,
			})
			save_receipts(manifest.receipts_path, receipts)
			continue

		wikitext = commons_ops.build_commons_wikitext(
			rec,
			decision,
			description_en=item.description_en,
			description_be='',
			categories=item.categories,
			page_index=item.page_index,
			use_artwork_template=item.use_artwork_template,
			author_override=item.author_override,
			date_override=item.date_override,
		)
		target_title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
		summary = (
			f'Upload archival public-domain scan from Polona.pl '
			f'({width}×{height} px, {rec.call_number or rec.object_id}): {rec.title}'
		)

		t1 = time.monotonic()
		uploaded = commons_ops.upload_to_commons(local_path, target_title, wikitext, summary)
		dt_up = time.monotonic() - t1
		print(
			f'UPLOADED [{order:02d}/{total}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': manifest.batch,
			'order': order,
			'seq': item.seq,
			'object_id': oid,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.page_url(item.page_index),
			'commons_title': uploaded['title'],
			'commons_url': uploaded['url'],
			'sha1': uploaded['sha1'],
			'sha256': sha256,
			'width': uploaded['width'],
			'height': uploaded['height'],
			'bytes': uploaded['size'],
			'license': decision.license_wikitext,
			'status': 'uploaded',
		})
		save_receipts(manifest.receipts_path, receipts)
		time.sleep(2.0)

	uploaded_count = len([r for r in receipts if r.get('status') == 'uploaded'])
	if dry_run:
		print(f'DRY-RUN BATCH {manifest.batch} OK: {total}/{total} items passed rights gate', flush=True)
	else:
		print(f'BATCH {manifest.batch} COMPLETE: {uploaded_count} uploaded', flush=True)
	return receipts


def main(argv: list[str] | None = None) -> int:
	'''CLI entrypoint: `python3 batch_runner.py <manifest.json> [--dry-run] [--quiet]`.'''
	args = list(sys.argv[1:] if argv is None else argv)
	if not args or args[0].startswith('-'):
		print('Usage: batch_runner.py <manifest.json> [--dry-run] [--quiet]', file=sys.stderr)
		return 2
	manifest_path = Path(args[0])
	dry_run = '--dry-run' in args
	quiet = '--quiet' in args
	manifest = load_manifest(manifest_path)
	run_batch(manifest, dry_run=dry_run, quiet=quiet)
	return 0


if __name__ == '__main__':
	raise SystemExit(main())

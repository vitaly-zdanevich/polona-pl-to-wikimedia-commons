'''Discover, pre-deduplicate, and tile high-resolution public-domain Polona.pl candidates.

Usage:
    sg vitaly -c 'python3 discover_candidates.py --out downloads/batch1_belarus_visual --query "Białoruś" --categories "Grafika i Rysunek,Mapy i Atlasy,Fotografia" --end-date 1930-12-31 --limit 32'
'''

import argparse
import json
import os
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

import commons_dedup
from commons_ops import DEFAULT_PYWIKIBOT_DIR
from polona_client import PolonaClient, parse_search_hit
import rights


def load_processed_ids() -> set[str]:
	'''Load all Polona object_ids already recorded in local `batch*_receipts.json` files.'''
	done: set[str] = set()
	for path in Path('.').glob('batch*_receipts.json'):
		for row in json.loads(path.read_text(encoding='utf-8')):
			if row.get('object_id'):
				done.add(str(row['object_id']))
	return done


def build_contact_sheets(items: list[dict[str, Any]], out_dir: Path, per_sheet: int = 16) -> list[Path]:
	'''Generate visual inspection contact sheets from downloaded preview thumbnails.'''
	cols = 4
	tw, th = 380, 340
	paths: list[Path] = []
	for si in range(0, len(items), per_sheet):
		chunk = items[si:si + per_sheet]
		rows = (len(chunk) + cols - 1) // cols
		sheet = Image.new('RGB', (cols * tw, rows * th), (25, 25, 25))
		draw = ImageDraw.Draw(sheet)
		for i, item in enumerate(chunk):
			r, c = divmod(i, cols)
			with Image.open(item['preview_file']) as im:
				rgb = im.convert('RGB')
				rgb.thumbnail((tw - 16, th - 36))
				sheet.paste(rgb, (c * tw + (tw - rgb.width) // 2, r * th + 30 + (th - 36 - rgb.height) // 2))
			idx = item['idx']
			pool = item['pool']
			w = item['tile0_width']
			h = item['tile0_height']
			dt = str(item['date_descriptive'])[:14]
			title = str(item['title'])[:32]
			lbl1 = f'#{idx:02d} [{pool}] {w}x{h}'
			lbl2 = f'{dt} {title}'
			draw.text((c * tw + 8, r * th + 4), lbl1.encode('ascii', 'replace').decode(), fill=(255, 230, 80))
			draw.text((c * tw + 8, r * th + 16), lbl2.encode('ascii', 'replace').decode(), fill=(210, 230, 255))
		sn = si // per_sheet + 1
		out_path = out_dir / f'sheet_{sn}.jpg'
		sheet.save(out_path, quality=88)
		paths.append(out_path)
	return paths


def main() -> None:
	'''Discover high-resolution PD Polona items not yet on Wikimedia Commons.'''
	parser = argparse.ArgumentParser(description='Discover new Polona.pl PD candidates.')
	parser.add_argument('--out', required=True, help='Output directory for previews, meta.json, and contact sheets.')
	parser.add_argument('--query', default='Białoruś', help='Polona search query.')
	parser.add_argument('--categories', default='Grafika i Rysunek,Mapy i Atlasy,Fotografia', help='Comma-separated Polona categories.')
	parser.add_argument('--language', default='', help='Optional Polona language filter (e.g. białoruski).')
	parser.add_argument('--start-date', default='1500-01-01', help='ISO start date.')
	parser.add_argument('--end-date', default='1930-12-31', help='ISO end date.')
	parser.add_argument('--min-px', type=int, default=1000, help='Minimum long-edge pixel resolution.')
	parser.add_argument('--page', type=int, default=0, help='Starting search page.')
	parser.add_argument('--per-cat', type=int, default=35, help='Search hits to examine per category.')
	parser.add_argument('--limit', type=int, default=32, help='Maximum new candidates to collect.')
	parser.add_argument('--pd-poland', action='store_true', help='Allow pre-1994 Polish photographs via PD-Poland.')
	args = parser.parse_args()

	os.environ.setdefault('PYWIKIBOT_DIR', str(DEFAULT_PYWIKIBOT_DIR))
	import pywikibot

	pywikibot.config.usernames['commons']['commons'] = 'Vitaly Zdanevich'
	site = pywikibot.Site('commons', 'commons')
	site.login()

	client = PolonaClient()
	out_dir = Path(args.out)
	out_dir.mkdir(parents=True, exist_ok=True)
	seen_oids = load_processed_ids()

	cats = [c.strip() for c in args.categories.split(',') if c.strip()]
	selected: list[dict[str, Any]] = []
	already_on_commons = 0
	ineligible = 0
	too_small = 0

	for cat in cats:
		kf: dict[str, list[str]] = {'license': ['Domena Publiczna'], 'category': [cat]}
		if args.language:
			kf['language'] = [args.language]
		tot, hits, _ = client.search(
			args.query,
			page=args.page,
			page_size=args.per_cat,
			sort='RELEVANCE',
			keyword_filters=kf,
			start_date=args.start_date,
			end_date=args.end_date,
		)
		print(f'=== Category {cat!r} (q={args.query!r}): total={tot}, fetched={len(hits)} ===', flush=True)
		for h in hits:
			oid = str(h.get('objectId') or '')
			if not oid or oid in seen_oids:
				continue
			seen_oids.add(oid)
			prelim = parse_search_hit(h)
			dec = rights.evaluate_rights(
				prelim,
				visual_2d_verified=True,
				is_polish_photo_no_notice=args.pd_poland and cat in ('Fotografia', 'Pocztówki'),
				anonymous_published_country='PL' if not prelim.creators else '',
				current_year=2026,
			)
			if not dec.eligible:
				ineligible += 1
				continue
			id_hits = commons_dedup.find_commons_id_matches(site, prelim)
			if id_hits:
				already_on_commons += 1
				continue
			try:
				full_rec = client.fetch_full_record(h)
			except Exception as exc:
				print(f'  WARN fetch_full_record {oid}: {exc}', flush=True)
				continue
			if not full_rec.is_public_domain_claimed or not full_rec.tiles:
				continue
			t0 = full_rec.tiles[0]
			if max(t0.width, t0.height) < args.min_px:
				too_small += 1
				continue
			idx = len(selected) + 1
			prev_path = out_dir / f'{idx:02d}_{oid[:12]}_preview.jpg'
			try:
				client.download_image(t0.image_url('!600,600'), prev_path)
			except Exception as exc:
				print(f'  WARN preview {oid}: {exc}', flush=True)
				continue
			selected.append({
				'idx': idx,
				'pool': cat,
				'object_id': full_rec.object_id,
				'old_id': full_rec.old_id,
				'rcbn_id': full_rec.rcbn_id,
				'title': full_rec.title,
				'creators': list(full_rec.creators),
				'contributors': list(full_rec.contributors),
				'note': full_rec.note,
				'date_descriptive': full_rec.date_descriptive,
				'start_year': full_rec.start_year,
				'end_year': full_rec.end_year,
				'imprint': full_rec.imprint,
				'physical_description': full_rec.physical_description,
				'categories': list(full_rec.categories),
				'keywords': list(full_rec.keywords),
				'call_number': full_rec.call_number,
				'institution': full_rec.institution,
				'license_preview': dec.license_wikitext,
				'tile0_width': t0.width,
				'tile0_height': t0.height,
				'tile0_max_url': t0.image_url('max'),
				'tiles_count': len(full_rec.tiles),
				'preview_file': str(prev_path),
				'raw_search_hit': h,
				'raw_object_json': full_rec.raw_object_json,
			})
			print(
				f'  + #{idx:02d} [{cat}] {t0.width}x{t0.height} ({full_rec.date_descriptive}) '
				f'{full_rec.title[:75]} | {full_rec.creators}',
				flush=True,
			)
			if len(selected) >= args.limit:
				break
		if len(selected) >= args.limit:
			break

	(out_dir / 'meta.json').write_text(json.dumps(selected, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	sheets = build_contact_sheets(selected, out_dir)
	print(
		f'DISCOVERED {len(selected)} NEW CANDIDATES ({len(sheets)} sheets) | '
		f'skipped: already_on_commons={already_on_commons}, ineligible={ineligible}, too_small={too_small}',
		flush=True,
	)


if __name__ == '__main__':
	main()

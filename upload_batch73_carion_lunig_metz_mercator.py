'''Download full-resolution IIIF scans and upload Polona.pl Batch 73 (12 verified 1592-1859 Renaissance & Baroque treatises, 154-188 MP antique maps, and fine prints pushing the archive past 1,800 live files: including 1592 Geneva Johann Carion & Philipp Melanchthon Chronicon Carionis, 1611 Wittenberg Ambrosius Rhode & Mövius Völschow mathematical disputation, 1720 Leipzig Johann Christian Lünig Theatrum Ceremoniale Historico-Politicum, 1619 Amsterdam 154 MP Mercator-Hondius & 1634 Janssonius Polonia et Silesia maps, 1738 Nuremberg 188 MP Homann star-fortress city plan of Metz, 1799 72.5 MP France-Switzerland-Savoy War of the Second Coalition map, 1736 60 MP Johann August Corvinus Baroque garden perspective, 1776 Warsaw Adam Naruszewicz & Maciej Sarbiewski double medallion, pre-1845 65.5 MP Florence Uffizi Disegni originali chiaroscuro title page, pre-1850 Antoni Oleszczyński Saint Casimir engraving, and 1859 71.6 MP Jan Feliks Piwarski lithograph portrait of Gabriel Piotr Baudouin) to Wikimedia Commons.

Saves deterministic upload receipts to `batch73_receipts.json` and skips any item
already uploaded or whose exact archival SHA-1 already exists on Commons.
'''

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import time
from typing import Any

from PIL import Image

import commons_ops
from polona_client import PolonaClient, parse_search_hit
import rights


Image.MAX_IMAGE_PIXELS = None
META_PATH = Path('downloads/batch73_discovery/meta.json')
FULL_DIR = Path('downloads/batch73_full')
RECEIPTS_PATH = Path('batch73_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Corvinus, Johann August (1683-1738). Rytownik': 1738,
	'Oleszczyński, Antoni (1794-1879) Rytownik': 1879,
	'Piwarski, Jan Feliks (1794-1859)': 1859,
	'Carion, Johann (1499-1537)': 1537,
	'Volschov, Moevius (1588-1650) Respondent': 1650,
	'Lünig, Johann Christian (1662-1740) Autor': 1740,
	'Mercator, Gerard (1512-1594). Autor': 1594,
}


@dataclass(frozen=True)
class CuratedBatch73Item:
	'''Curated upload specification for one Polona Batch 73 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH73_ITEMS: tuple[CuratedBatch73Item, ...] = (
	CuratedBatch73Item(
		seq=1,
		stem='Johann August Corvinus - Veue du jardin potager Prospect des Kuchen-Gartens Baroque garden perspective (Augsburg 1736 60 MP copperplate engraving, Polona G.31886)',
		description_en=(
			'Monumental 60 MP 1736 Augsburg copperplate architectural garden perspective "Veüe du jardin potager = '
			'Prospect des Küchen-Gartens" engraved by German Baroque printmaker Johann August Corvinus (1683–1738) '
			'and published by the Heirs of Jeremias Wolff, with ground plan below; National Library of Poland.'
		),
		categories=('Johann August Corvinus', 'Formal gardens', 'Engravings'),
		use_artwork_template=True,
		author_override='Johann August Corvinus (1683–1738)',
		date_override='1736',
	),
	CuratedBatch73Item(
		seq=2,
		stem='Adam Naruszewicz and Maciej Kazimierz Sarbiewski double portrait medal engraving (Warsaw 1776 37 MP engraving, Polona G.3320-I)',
		description_en=(
			'1776 Warsaw Enlightenment copperplate engraving depicting the double portrait medallion of Polish '
			'historian-poet Adam Naruszewicz (1733–1796) and Neo-Latin poet Maciej Kazimierz Sarbiewski '
			'(1595–1640) struck under King Stanisław August Poniatowski; National Library of Poland.'
		),
		categories=('Adam Naruszewicz', 'Maciej Kazimierz Sarbiewski', 'Engravings'),
		use_artwork_template=True,
		author_override='Anonymous (1776 Warsaw engraver)',
		date_override='1776',
		allow_anonymous_override=True,
	),
	CuratedBatch73Item(
		seq=7,
		stem='Disegni originali d eccellenti pittori esistenti nella Real Galleria di Firenze Uffizi title page (Florence pre-1845 66 MP chiaroscuro print, Polona WAF.316)',
		description_en=(
			'66 MP chiaroscuro architectural frontispiece on blue-tinted paper for "Disegni originali d\'eccellenti '
			'pittori esistenti nella Real Galleria di Firenze" (original drawings of Old Masters in the Uffizi '
			'Gallery, Florence, pre-1845); National Library of Poland.'
		),
		categories=('Uffizi', 'Engravings'),
		use_artwork_template=True,
		author_override='Anonymous (Italian printmaker, pre-1845)',
		date_override='pre-1845',
		allow_anonymous_override=True,
	),
	CuratedBatch73Item(
		seq=8,
		stem='Antoni Oleszczynski - Wyprowadzenie zwlok sw. Kazimierza translation of the relics of Saint Casimir (pre-1850 21 MP engraving, Polona G.22621-I)',
		description_en=(
			'Early 19th-century steel engraving "Wyprowadzenie zwłok świę. Kazimierza" (Translation of the relics of '
			'Saint Casimir) by Polish master engraver Antoni Oleszczyński (1794–1879); National Library of Poland.'
		),
		categories=('Antoni Oleszczyński', 'Saint Casimir', 'Engravings'),
		use_artwork_template=True,
		author_override='Antoni Oleszczyński (1794–1879)',
		date_override='pre-1850',
	),
	CuratedBatch73Item(
		seq=10,
		stem='Jan Feliks Piwarski - Portrait of Gabriel Piotr Baudouin founder of Warsaw Baby Jesus Hospital (Berlin Lassally 1859 72 MP tinted lithograph, Polona G.63591-III)',
		description_en=(
			'Large-format 72 MP 1859 tinted lithograph portrait of French-born Vincentian priest and philanthropist '
			'Gabriel Piotr Baudouin (1689–1768), founder of the Infant Jesus Hospital (Szpital Dzieciątka Jezus) in '
			'Warsaw, drawn by Polish artist Jan Feliks Piwarski (1794–1859) and printed in Berlin; National Library '
			'of Poland.'
		),
		categories=('Jan Feliks Piwarski', 'Gabriel Piotr Baudouin'),
		use_artwork_template=True,
		author_override='Jan Feliks Piwarski (1794–1859)',
		date_override='1859',
	),
	CuratedBatch73Item(
		seq=11,
		stem='Johann Carion and Philipp Melanchthon - Chronicon Carionis expositum et auctum (Geneva Petrus Santandreanus 1592 title page, Polona SD XVI.O.6462)',
		description_en=(
			'1592 Geneva Renaissance title page (printed by Petrus Santandreanus) of German historian-astrologer '
			'Johann Carion\'s (1499–1537) world chronicle "Chronicon Carionis", expanded by Philipp Melanchthon '
			'(1497–1560) and Caspar Peucer (1525–1602); National Library of Poland.'
		),
		categories=('Johann Carion', '1592 books'),
		author_override='Johann Carion (1499–1537); expanded by Philipp Melanchthon (1497–1560)',
		date_override='1592',
	),
	CuratedBatch73Item(
		seq=12,
		stem='Ambrosius Rhode and Moevius Volschow - Disputatio mathematica II de XXX quaestionibus illustrioribus (Wittenberg Johann Gormann 1611 title page, Polona SD XVII.3.12714 adl.)',
		description_en=(
			'1611 University of Wittenberg academic title page (printed by Johann Gormann) of "Disputatio '
			'mathematica II. de XXX. quaestionibus illustrioribus & in Mathesij controversis", presided over by '
			'mathematician-astronomer Ambrosius Rhode (1577–1633) with respondent Mövius Völschow (1588–1650); '
			'National Library of Poland.'
		),
		categories=('1611 books', 'Books about mathematics'),
		author_override='Ambrosius Rhode (1577–1633), praeses; Mövius Völschow (1588–1650), respondent',
		date_override='1611',
	),
	CuratedBatch73Item(
		seq=15,
		stem='Johann Christian Lunig - Theatrum Ceremoniale Historico-Politicum Vol. 3 (Leipzig Moritz Georg Weidmann 1720 red-and-black title page, Polona SD XVIII.3.4883 III adl.)',
		description_en=(
			'1720 Leipzig red-and-black Baroque title page (published by Moritz Georg Weidmann) of German jurist '
			'and historian Johann Christian Lünig\'s (1662–1740) monumental diplomatic encyclopedia "Theatrum '
			'Ceremoniale Historico-Politicum", Vol. 3; National Library of Poland.'
		),
		categories=('Johann Christian Lünig', '1720 books'),
		author_override='Johann Christian Lünig (1662–1740)',
		date_override='1720',
	),
	CuratedBatch73Item(
		seq=17,
		stem='Gerard Mercator and Jodocus Hondius - Polonia et Silesia (Amsterdam 1619 154 MP hand-colored Baroque map, Polona ZZK 14 771)',
		description_en=(
			'Monumental 154 MP 1619 Amsterdam hand-colored copperplate map "Polonia et Silesia" from the '
			'Mercator-Hondius Atlas (by Gerardus Mercator, 1512–1594, published by Jodocus Hondius), with ornate '
			'cartouche; National Library of Poland.'
		),
		categories=('Gerardus Mercator', 'Old maps of Poland', 'Old maps of Silesia'),
		author_override='Gerardus Mercator (1512–1594); Jodocus Hondius (1563–1612)',
		date_override='1619',
	),
	CuratedBatch73Item(
		seq=18,
		stem='Jan Janssonius - Polonia et Silesia (Amsterdam Joannes Janssonius 1634 copperplate map, Polona ZZK 22 670)',
		description_en=(
			'1634 Amsterdam copperplate map "Polonia et Silesia" published by Dutch cartographer Jan Janssonius '
			'(1588–1664); National Library of Poland.'
		),
		categories=('Jan Janssonius', 'Old maps of Poland', 'Old maps of Silesia'),
		author_override='Jan Janssonius (1588–1664)',
		date_override='1634',
		allow_anonymous_override=True,
	),
	CuratedBatch73Item(
		seq=20,
		stem='Homann Heirs - Accurate Vorstellung des neuesten Plans der Bischoflichen Hauptstadt und Vestung Metz (Nuremberg 1738 188 MP hand-colored star-fortress city plan, Polona ZZK 3 439)',
		description_en=(
			'Monumental 188 MP 1738 Nuremberg hand-colored Baroque fortress city plan of Metz in Lorraine '
			'("Accurate Vorstellung des neuesten Plans der [...] Bischöflichen Hauptstadt und Vestung Metz / '
			'Accurata repraesentatio ichnographica Urbis Episcopalis [...] Metae"), published by the Homann Office '
			'(Homannsche Erben), detailing the Moselle islands and Vauban bastion fortifications; National Library '
			'of Poland.'
		),
		categories=('Old maps of Metz', 'Old maps of Lorraine', 'Maps by Homannsche Erben'),
		author_override='Homann Heirs (Nuremberg, 1738)',
		date_override='1738',
		allow_anonymous_override=True,
	),
	CuratedBatch73Item(
		seq=22,
		stem='Carte de la frontiere entre la France la Suisse et la Savoye August 1799 (1799 73 MP War of the Second Coalition map, Polona ZZK 7 391)',
		description_en=(
			'Large-format 73 MP 1799 engraved French military theater map "Carte de la frontière entre la France, '
			'la Suisse, et la Savoye: Pour Servir au Précis des Événements Militaires, Août 1799" during the War of '
			'the Second Coalition; National Library of Poland.'
		),
		categories=('Old maps of France', 'Old maps of Switzerland', 'Savoy', 'War of the Second Coalition'),
		author_override='Anonymous (1799 French military cartographer)',
		date_override='1799',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 73 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 73 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 73 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH73_ITEMS, 1):
		row = meta[item.seq]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=CREATOR_DEATH_YEARS,
			allow_anonymous_override=item.allow_anonymous_override,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order:02d}] #{item.seq} ({oid}): {decision.reason}')
		if dry_run:
			title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
			print(
				f'DRY-RUN [{order:02d}/{len(BATCH73_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH73_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[item.page_index]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=600)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH73_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size
		if max(width, height) < 800:
			raise RuntimeError(f'Unexpectedly small full scan for {oid}: {width}x{height}')

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 73,
				'seq': item.seq,
				'object_id': oid,
				'old_id': rec.old_id,
				'status': 'skipped_sha1',
				'existing_titles': dup_sha1,
				'sha1': sha1,
			})
			save_receipts(receipts)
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
			f'UPLOADED [{order:02d}/{len(BATCH73_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 73,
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
		save_receipts(receipts)
		time.sleep(2.0)

	if not dry_run:
		print(f'BATCH 73 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

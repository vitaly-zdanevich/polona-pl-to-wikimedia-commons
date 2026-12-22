'''Download full-resolution IIIF scans and upload Polona.pl Batch 16 (16 classic European composer first editions by Beethoven, Mozart, Bach, Schubert, and Liszt + 4 historical maps/charts + 2 master portrait engravings) to Wikimedia Commons.

Saves deterministic upload receipts to `batch16_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch16_europe_world/meta.json')
FULL_DIR = Path('downloads/batch16_full')
RECEIPTS_PATH = Path('batch16_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Beethoven, Ludwig van (1770-1827)': 1827,
	'Beethoven, Ludwig van (1770-1827) Kompozytor': 1827,
	'Mozart, Wolfgang Amadeus (1756-1791)': 1791,
	'Mozart, Wolfgang Amadeus (1756-1791). Kompozytor': 1791,
	'Bach, Johann Sebastian (1685-1750)': 1750,
	'Bach, Johann Sebastian (1685-1750) Kompozytor': 1750,
	'Schubert, Franz (1797-1828)': 1828,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Liszt, Ferenc (1811-1886). Kompozytor': 1886,
	'Ortelius, Abraham (1527-1598)': 1598,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Morin, Jean (1591-1659). Ryt': 1659,
	'Ligber, Jan (?-ante 1814)': 1814,
}


@dataclass(frozen=True)
class CuratedBatch16Item:
	'''Curated upload specification for one Polona Batch 16 European music, cartography, or portrait scan.'''

	seq: int  # 1-based seq in downloads/batch16_europe_world/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False
	use_artwork_template: bool = False


BATCH16_ITEMS: tuple[CuratedBatch16Item, ...] = (
	CuratedBatch16Item(
		seq=31,
		stem='Ludwig van Beethoven - Symphony No. 5 in C minor Op. 67, 1809 Breitkopf and Hartel first edition title page (Polona Mus.III.99.294 Cim.)',
		description_en='1809 first-edition title page of Ludwig van Beethoven\'s Symphony No. 5 in C minor, Op. 67 (dedicated to Prince Lobkowitz and Count Rasumovsky), published by Breitkopf & Härtel, Leipzig, 1809.',
		categories=('Symphony No. 5 (Beethoven)', 'Ludwig van Beethoven', 'Sheet music of Ludwig van Beethoven', 'Title pages of sheet music', 'Sheet music'),
		author_override='Ludwig van Beethoven (1770–1827)',
		date_override='1809',
	),
	CuratedBatch16Item(
		seq=34,
		stem='Ludwig van Beethoven - Engraved portrait frontispiece from Schott complete piano works edition (Mainz, ca. 1850, Polona Mus.III.145.852-1)',
		description_en='Ca. 1850 lithograph portrait frontispiece of Ludwig van Beethoven (1770–1827) from "Collection complète des oeuvres composées pour le piano", published by B. Schott, Mainz.',
		categories=('Ludwig van Beethoven', 'Sheet music of Ludwig van Beethoven', 'Engraved portraits'),
		author_override='B. Schott (publisher, Mainz)',
		date_override='ca. 1850',
	),
	CuratedBatch16Item(
		seq=32,
		stem='Ludwig van Beethoven - Grand Septuor Op. 20 for piano four hands, Vienna title page (1836, Polona Mus.II.20.749 Cim.)',
		description_en='1836 Vienna sheet music title page of Ludwig van Beethoven\'s "Grand Septuor pour le piano-forte à 4 mains, Oeuvre 20", published by Tobias Haslinger, Vienna, 1836.',
		categories=('Ludwig van Beethoven', 'Sheet music of Ludwig van Beethoven', 'Title pages of sheet music', 'Sheet music'),
		author_override='Ludwig van Beethoven (1770–1827)',
		date_override='1836',
	),
	CuratedBatch16Item(
		seq=41,
		stem='Wolfgang Amadeus Mozart - Trois Sonates pour le Clavecin ou Piano Forte avec Violon, lifetime edition title page (Berlin, ca. 1785, Polona Mus.III.654)',
		description_en='Ca. 1785 lifetime sheet music title page of Wolfgang Amadeus Mozart\'s "Trois Sonates pour le Clavecin ou Piano Forte avec l\'accompagnement d\'un Violon, Oeuvre II", published by J. J. Hummel, Berlin and Amsterdam.',
		categories=('Wolfgang Amadeus Mozart', 'Sheet music of Wolfgang Amadeus Mozart', 'Title pages of sheet music', 'Sheet music'),
		author_override='Wolfgang Amadeus Mozart (1756–1791)',
		date_override='ca. 1785',
	),
	CuratedBatch16Item(
		seq=42,
		stem='Wolfgang Amadeus Mozart - Il Don Giovanni (1801 Breitkopf and Hartel first full score title page with engraved vignette, Polona Mus.II.20.888 Cim.)',
		description_en='1801 Leipzig first full-score title page of Wolfgang Amadeus Mozart\'s opera "Il dissoluto punito ossia Il Don Giovanni (Don Juan oder Der steinerne Gast)" with engraved vignette of the Commendatore statue scene, published by Breitkopf & Härtel, Leipzig, 1801.',
		categories=('Don Giovanni', 'Wolfgang Amadeus Mozart', 'Sheet music of Wolfgang Amadeus Mozart', 'Title pages of sheet music', 'Sheet music'),
		author_override='Wolfgang Amadeus Mozart (1756–1791)',
		date_override='1801',
	),
	CuratedBatch16Item(
		seq=43,
		stem='Wolfgang Amadeus Mozart - Aria Non piu andrai from The Marriage of Figaro KV 492, Berlin edition (1819, Polona Mus.II.22.545 Cim.)',
		description_en='1819 Berlin engraved score of the aria "Non più andrai" from Wolfgang Amadeus Mozart\'s opera The Marriage of Figaro (KV 492), published by Schlesinger, Berlin, 1819.',
		categories=('Wolfgang Amadeus Mozart', 'Sheet music of Wolfgang Amadeus Mozart', 'Sheet music'),
		author_override='Wolfgang Amadeus Mozart (1756–1791)',
		date_override='1819',
	),
	CuratedBatch16Item(
		seq=45,
		stem='Wolfgang Amadeus Mozart - Sonaten fur Piano und Violine No. 3, illustrated title page (Berlin, 1854, Polona Mus.III.94.402)',
		description_en='1854 Berlin illustrated sheet music title page of Wolfgang Amadeus Mozart\'s "Sonaten für Piano und Violine, No. 3, D-dur" from Collection d\'Oeuvres Classiques, published by Ed. Bote & G. Bock, Berlin.',
		categories=('Wolfgang Amadeus Mozart', 'Sheet music of Wolfgang Amadeus Mozart', 'Title pages of sheet music', 'Sheet music'),
		author_override='Wolfgang Amadeus Mozart (1756–1791)',
		date_override='1854',
	),
	CuratedBatch16Item(
		seq=26,
		stem='Johann Sebastian Bach - Praeludium und Fuge uber den Namen BACH, Leipzig title page (1823, Polona Mus.II.22.551 Cim.)',
		description_en='1823 Leipzig sheet music title page of "Praeludium und Fuge über den Namen BACH für das Pianoforte oder die Orgel" attributed to Johann Sebastian Bach, published by Breitkopf & Härtel, Leipzig, 1823.',
		categories=('Johann Sebastian Bach', 'Sheet music of Johann Sebastian Bach', 'Title pages of sheet music', 'Sheet music'),
		author_override='Johann Sebastian Bach (1685–1750)',
		date_override='1823',
	),
	CuratedBatch16Item(
		seq=27,
		stem='Johann Sebastian Bach - Six Grandes Sonates pour Pianoforte et Violon oblige, Leipzig portrait title page (1841, Polona Mus.III.162.254 Cim.)',
		description_en='1841 Leipzig sheet music title page with engraved portrait of Johann Sebastian Bach from "Six Grandes Sonates pour le Pianoforte et Violon obligé", published by C. F. Peters, Leipzig, 1841.',
		categories=('Johann Sebastian Bach', 'Sheet music of Johann Sebastian Bach', 'Title pages of sheet music', 'Sheet music'),
		author_override='Johann Sebastian Bach (1685–1750)',
		date_override='1841',
	),
	CuratedBatch16Item(
		seq=30,
		stem='Johann Sebastian Bach - Gavotes pour Piano, Warsaw title page (ca. 1870, Polona Mus.III.94.642)',
		description_en='Ca. 1870 Warsaw sheet music title page of "Gavotes pour Piano par J. Sébastien Bach", published by Gustaw Sennewald, Warsaw.',
		categories=('Johann Sebastian Bach', 'Sheet music of Johann Sebastian Bach', 'Title pages of sheet music', 'Sheet music'),
		author_override='Johann Sebastian Bach (1685–1750)',
		date_override='ca. 1870',
	),
	CuratedBatch16Item(
		seq=46,
		stem='Franz Schubert - Der Wanderer and Wanderers Nachtlied, 1825 lifetime edition title page (Hannover, Polona Mus.II.17.893 Cim.)',
		description_en='1825 lifetime sheet music title page of Franz Schubert\'s "Der Wanderer (Ich komme vom Gebirge her)" and "Wanderers Nachtlied" for voice and piano, published in Hannover, 1825.',
		categories=('Franz Schubert', 'Sheet music of Franz Schubert', 'Title pages of sheet music', 'Sheet music'),
		author_override='Franz Schubert (1797–1828)',
		date_override='1825',
	),
	CuratedBatch16Item(
		seq=47,
		stem='Franz Schubert - Impromptu No. 2 Op. 90 (D 899), ca. 1827 Vienna lifetime first edition title page (Polona Mus.III.72.698 Cim.)',
		description_en='Ca. 1827 Vienna lifetime first-edition sheet music title page of Franz Schubert\'s "Impromptu Nr. 2 pour le piano-forte, Oeuvre 90 (D. 899)", published by Tobias Haslinger, Vienna.',
		categories=('Franz Schubert', 'Sheet music of Franz Schubert', 'Title pages of sheet music', 'Sheet music'),
		author_override='Franz Schubert (1797–1828)',
		date_override='ca. 1827',
	),
	CuratedBatch16Item(
		seq=50,
		stem='Franz Schubert - Die Winterreise Op. 89 (Lieder und Gesange Bd. 3), Leipzig title page (1860-1867, Polona Mus.II.17.814-3)',
		description_en='1860–1867 Leipzig sheet music title page of Franz Schubert\'s song cycle "Die Winterreise: 24 Lieder von W. Müller, Op. 89" (Lieder und Gesänge, Band 3), published by Breitkopf & Härtel, Leipzig.',
		categories=('Franz Schubert', 'Sheet music of Franz Schubert', 'Title pages of sheet music', 'Sheet music'),
		author_override='Franz Schubert (1797–1828)',
		date_override='1860–1867',
	),
	CuratedBatch16Item(
		seq=36,
		stem='Franz Liszt - 6 Melodien von Franz Schubert No. 1 Lebewohl, Berlin 1846 lifetime edition title page (Polona Mus.III.109.303-1)',
		description_en='1846 Berlin lifetime sheet music title page of Franz Liszt\'s piano transcription "6 Melodien von Franz Schubert für Piano allein, No. 1: Lebewohl (Adieu)", published by Ad. Mt. Schlesinger, Berlin, 1846.',
		categories=('Franz Liszt', 'Franz Schubert', 'Sheet music of Franz Liszt', 'Title pages of sheet music', 'Sheet music'),
		author_override='Franz Liszt (1811–1886), after Franz Schubert (1797–1828)',
		date_override='1846',
	),
	CuratedBatch16Item(
		seq=38,
		stem='Franz Liszt - Lieder ohne Worte nach Franz Schubert Heft 2, Braunschweig ca. 1850 title page (Polona Mus.II.87.777-2)',
		description_en='Ca. 1850 Braunschweig sheet music title page of Franz Liszt\'s "Lieder ohne Worte nach Franz Schubert für das Pianoforte, Heft 2", published by G. M. Meyer, Braunschweig.',
		categories=('Franz Liszt', 'Franz Schubert', 'Sheet music of Franz Liszt', 'Title pages of sheet music', 'Sheet music'),
		author_override='Franz Liszt (1811–1886), after Franz Schubert (1797–1828)',
		date_override='ca. 1850',
	),
	CuratedBatch16Item(
		seq=40,
		stem='Franz Liszt - Erlkonig von Franz Schubert for piano, illustrated Moscow title page (ca. 1880, Polona Mus.III.64.074)',
		description_en='Ca. 1880 ornate illustrated sheet music title page of Franz Liszt\'s concert transcription of Franz Schubert\'s "Erlkönig" from Compositions célèbres pour le piano de Fr. Liszt, published by W. Greiner, Moscow.',
		categories=('Franz Liszt', 'Franz Schubert', 'Sheet music of Franz Liszt', 'Title pages of sheet music', 'Sheet music'),
		author_override='Franz Liszt (1811–1886), after Franz Schubert (1797–1828)',
		date_override='ca. 1880',
	),
	CuratedBatch16Item(
		seq=1,
		stem='The Copernican or Solar System, London 1817 astronomical chart by Thomas Kelly (Polona ZZK 23 087)',
		description_en='1817 English engraved astronomical diagram "The Copernican or Solar System" depicting planetary orbits, relative sizes, and comets, published by Thomas Kelly, London, 1817.',
		categories=('Solar System', 'Astronomy', 'Nicolaus Copernicus'),
		author_override='Thomas Kelly (publisher, London)',
		date_override='1817',
		allow_anonymous_override=True,
	),
	CuratedBatch16Item(
		seq=21,
		stem='Abraham Ortelius - Italiae veteris specimen (Ancient Italy map, Antwerp 1584, Polona ZZK 9 272)',
		description_en='1584 high-resolution copperplate historical map "Italiae veteris specimen" depicting Ancient Italy and Roman regions, by Abraham Ortelius (1527–1598), published by Christophe Plantin, Antwerp, 1584.',
		categories=('Old maps of Italy', 'Abraham Ortelius', 'Theatrum Orbis Terrarum'),
		author_override='Abraham Ortelius (1527–1598)',
		date_override='1584',
	),
	CuratedBatch16Item(
		seq=22,
		stem='Johann Baptist Homann - Belli Typus in Italia (Northern Italy campaign map, Nuremberg 1702, Polona ZZK 2 146)',
		description_en='1702 ultra-high-resolution hand-colored copperplate map "Belli Typus in Italia, victricis Aquilae progressus in Statu Mediolanensi et Ducatu Mantuae" depicting Northern Italy during the War of the Spanish Succession, by Johann Baptist Homann (1664–1724), Nuremberg.',
		categories=('Old maps of Italy', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1702',
	),
	CuratedBatch16Item(
		seq=17,
		stem='Christoph Cellarius - Germania Antiqua hand-colored map (London, 1711-1717, Polona ZZK 22 822)',
		description_en='1711–1717 hand-colored copperplate historical map "Cellarii Germania antiqua" depicting Ancient Germania after Christoph Cellarius, published in London.',
		categories=('Old maps of Germany', 'Old maps of Europe'),
		author_override='Christoph Cellarius (1638–1707)',
		date_override='1711–1717',
		allow_anonymous_override=True,
	),
	CuratedBatch16Item(
		seq=56,
		stem='Jean Morin - Portrait of Saint Charles Borromeo, 17th-century French Baroque engraving (Polona BJ Graf. I. 23738)',
		description_en='1625–1659 French Baroque copperplate portrait engraving of Saint Charles Borromeo (1538–1584) in oval frame, engraved by Jean Morin (1591–1659).',
		categories=('Charles Borromeo', 'Jean Morin', 'Engraved portraits', '17th-century prints'),
		author_override='Jean Morin (1591–1659)',
		date_override='1625–1659',
		use_artwork_template=True,
	),
	CuratedBatch16Item(
		seq=58,
		stem='Jan Ligber - Engraved portrait of Polish Renaissance poet Piotr Kochanowski (1803, Polona G.11064-I)',
		description_en='1803 stipple-and-line oval portrait engraving of Polish Renaissance poet and translator Piotr Kochanowski (1566–1620), engraved by Jan Ligber (d. before 1814).',
		categories=('Piotr Kochanowski', 'Jan Ligber', 'Engraved portraits', '19th-century engravings'),
		author_override='Jan Ligber (d. before 1814)',
		date_override='1803',
		use_artwork_template=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 16 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 16 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full archival scans and upload all 22 curated Batch 16 items sequentially.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH16_ITEMS, 1):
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{order:02d}/{len(BATCH16_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH16_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=420)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH16_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 16,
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
			page_index=0,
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
			f'UPLOADED [{order:02d}/{len(BATCH16_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 16,
			'order': order,
			'seq': item.seq,
			'object_id': oid,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.page_url(0),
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
		print(f'BATCH 16 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

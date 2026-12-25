'''Download full-resolution IIIF scans and upload Polona.pl Batch 69 (19 verified 1425-1895 medieval manuscripts and landmark 18th-19th century Classical/Romantic lifetime and first music editions: including 1434 46 MP Tractatus de divinissimo Eucharistiae Sacramento BJ Rkp. 425 III, ca. 1425-1450 80 MP & 1456 80 MP illuminated Wincenty Kadłubek Chronica Polonorum with commentary by Jan z Dąbrówki, 15th-c. Latin Old Testament Bible manuscript Rps 12654 III, ca. 1790 Berlin J. J. Hummel lifetime Luigi Boccherini Six Sonates Op. 11, 1813-1814 Leipzig C. F. Peters lifetime Muzio Clementi Préludes et Exercices, 1820 Paris Boccherini Six Quintetti Op. 37, ca. 1822 Paris Richault lifetime Johann Nepomuk Hummel Fantaisie Op. 18 dedicated to Countess Chodkiewicz, 1842 Berlin first-edition Franz Liszt Le Moine S. 416 after Meyerbeer, 1845 Mainz Schott Ferdinand Beyer Les charmes de l'opéra Op. 31, ca. 1860 Paris Hummel La bella capricciosa Op. 55, ca. 1870 Warsaw Adolf Sonnenfeld Musette after Offenbach, 1870-1872 Warsaw Johann Strauss II Pizzicato Polka, St. Petersburg Johann Strauss II Der Zigeunerbaron, 1889 Warsaw John Field Sonata dedicated to Clementi, 1890 Warsaw Ignacy Jan Paderewski Caprice genre Scarlatti Op. 14 No. 3, ca. 1890 Warsaw Carl Czerny L'Étude de la vélocité Op. 299, ca. 1890 St. Petersburg Anton Rubinstein Six Préludes Op. 24, and 1895 Warsaw Albert Löschhorn Rubinstein Es blinkt der Thau Op. 117 No. 2) to Wikimedia Commons.

Saves deterministic upload receipts to `batch69_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch69_discovery/meta.json')
FULL_DIR = Path('downloads/batch69_full')
RECEIPTS_PATH = Path('batch69_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Wincenty Kadłubek (błogosławiony ; 1150-1223)': 1223,
	'Wincenty Kadłubek (błogosławiony ; 1150-1223) Autor': 1223,
	'Boccherini, Luigi (1743-1805)': 1805,
	'Clementi, Muzio (1752-1832)': 1832,
	'Hummel, Johann Nepomuk (1778-1837)': 1837,
	'Liszt, Ferenc (1811-1886). Kompozytor': 1886,
	'Beyer, Ferdinand (1803-1863) Kompozytor': 1863,
	'Sonnenfeld, Adolf Gustaw (1837-1914) Kompozytor': 1914,
	'Strauss, Johann (1825-1899)': 1899,
	'Field, John (1782-1837)': 1837,
	'Paderewski, Ignacy Jan (1860-1941)': 1941,
	'Czerny, Carl (1791-1857)': 1857,
	"Rubinstejn, Anton Grigor'evič (1829-1894)": 1894,
	'Löschhorn, Albert (1819-1905)': 1905,
}


@dataclass(frozen=True)
class CuratedBatch69Item:
	'''Curated upload specification for one Polona Batch 69 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH69_ITEMS: tuple[CuratedBatch69Item, ...] = (
	CuratedBatch69Item(
		seq=2,
		stem='Tractatus de divinissimo Eucharistiae Sacramento 1434 Gothic manuscript leaf (1434 46 MP folio with red initial B, Polona BJ Rkp. 425 III)',
		description_en=(
			'Large-format 46 MP 1434 Gothic Latin manuscript opening leaf of "Tractatus de divinissimo Eucharistiae '
			'Sacramento", embellished with a large calligraphic red initial "B"; Jagiellonian Library, Kraków.'
		),
		categories=('15th-century manuscripts', 'Biblioteka Jagiellońska'),
		author_override='Anonymous (15th-century scribe)',
		date_override='1434',
		allow_anonymous_override=True,
	),
	CuratedBatch69Item(
		seq=3,
		stem='Wincenty Kadlubek and Jan z Dabrowki - Chronica Polonorum manuscript leaf (ca. 1425-1450 80 MP rubricated folio, Polona Rps 12529 II)',
		description_en=(
			'Monumental 80 MP mid-15th-century Polish Gothic manuscript folio of Bishop Wincenty Kadłubek\'s '
			'(ca. 1150–1223) "Chronica Polonorum" with the scholarly commentary of Kraków Academy rector Jan z '
			'Dąbrówki (ca. 1400–1472), rubricated with red initial; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Wincenty Kadłubek'),
		author_override='Wincenty Kadłubek (ca. 1150–1223); commentary by Jan z Dąbrówki (ca. 1400–1472)',
		date_override='ca. 1425–1450',
	),
	CuratedBatch69Item(
		seq=5,
		stem='Wincenty Kadlubek and Jan z Dabrowki - Chronica Polonorum 1456 illuminated manuscript leaf (Poland 1456 80 MP folio with blue-and-red initial O, Polona Rps 3376 II)',
		description_en=(
			'Monumental 80 MP 1456 Polish Gothic manuscript opening leaf of Wincenty Kadłubek\'s (ca. 1150–1223) '
			'"Chronica Polonorum" accompanied by the commentary of Jan z Dąbrówki (ca. 1400–1472), featuring a '
			'painted blue-and-red penwork initial "O"; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Wincenty Kadłubek'),
		author_override='Wincenty Kadłubek (ca. 1150–1223); commentary by Jan z Dąbrówki (ca. 1400–1472)',
		date_override='1456',
	),
	CuratedBatch69Item(
		seq=6,
		stem='Biblia Vetus Testamentum 15th-century Gothic Latin manuscript leaf (15th century rubricated folio with leather clasps, Polona Rps 12654 III)',
		description_en=(
			'15th-century two-column rubricated Gothic Latin Old Testament Bible manuscript leaf showing original '
			'leather strap clasps; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Bible manuscripts'),
		author_override='Anonymous (15th-century scribe)',
		date_override='15th century',
		allow_anonymous_override=True,
	),
	CuratedBatch69Item(
		seq=9,
		stem='Luigi Boccherini - Six Sonates pour le Clavecin avec Violon et Violoncelle Oeuvre XI (Berlin J. J. Hummel ca. 1790 lifetime engraved title page, Polona Mus.III.706)',
		description_en=(
			'18th-century engraved architectural and allegorical title page of the lifetime Berlin edition (published '
			'by Johann Julius Hummel ca. 1790) of Italian composer Luigi Boccherini\'s (1743–1805) "Six Sonates pour '
			'le Clavecin avec l\'accompagnement d\'un Violon & Violoncelle, Oeuvre XI"; National Library of Poland.'
		),
		categories=('Luigi Boccherini', 'Sheet music'),
		author_override='Luigi Boccherini (1743–1805)',
		date_override='ca. 1790',
	),
	CuratedBatch69Item(
		seq=10,
		stem='Muzio Clementi - Preludes et Exercices doigtes dans tous les tons majeurs et mineurs (Leipzig C. F. Peters 1813-1814 lifetime edition title page, Polona Mus.II.19.918-1 Cim.)',
		description_en=(
			'Engraved bilingual French-German lifetime title page of Italian-English pianist-composer Muzio '
			'Clementi\'s (1752–1832) pedagogical classic "Préludes et Exercices doigtés dans tous les tons majeurs '
			'et mineurs pour le Pianoforte", published in Leipzig by C. F. Peters (Bureau de Musique) in 1813–1814; '
			'National Library of Poland.'
		),
		categories=('Muzio Clementi', 'Sheet music'),
		author_override='Muzio Clementi (1752–1832)',
		date_override='1813–1814',
	),
	CuratedBatch69Item(
		seq=11,
		stem='Luigi Boccherini - Six Quintetti pour deux violons alto et deux violoncelles Oeuvre 37 (Paris Janet et Cotelle 1820 cello part title page, Polona Mus.III.145.946)',
		description_en=(
			'Engraved 1820 Paris title page (published by Janet et Cotelle) of Luigi Boccherini\'s (1743–1805) '
			'"Six Quintetti pour deux violons, alto et deux violoncelles, Oeuvre 37" (9e Livre, cello part); '
			'National Library of Poland.'
		),
		categories=('Luigi Boccherini', 'Sheet music'),
		author_override='Luigi Boccherini (1743–1805)',
		date_override='1820',
	),
	CuratedBatch69Item(
		seq=12,
		stem='Johann Nepomuk Hummel - Fantaisie pour le piano Op. 18 dedicated to Countess Karolina Chodkiewicz (Paris Simon Richault ca. 1822 lifetime title page, Polona BJ Muz. 27385 III)',
		description_en=(
			'Engraved lifetime Paris title page (published by Simon Richault ca. 1822) of Austrian composer Johann '
			'Nepomuk Hummel\'s (1778–1837) "Fantaisie pour le Piano, Oeuv. 18", dedicated to Polish Countess Karolina '
			'Chodkiewicz née Walewska; Jagiellonian Library, Kraków.'
		),
		categories=('Johann Nepomuk Hummel', 'Sheet music', 'Biblioteka Jagiellońska'),
		author_override='Johann Nepomuk Hummel (1778–1837)',
		date_override='ca. 1822',
	),
	CuratedBatch69Item(
		seq=13,
		stem='Franz Liszt after Giacomo Meyerbeer - Le Moine S. 416 for solo piano (Berlin A. M. Schlesinger 1842 first edition title page, Polona Mus.III.96.993)',
		description_en=(
			'1842 Berlin first-edition title page (published by A. M. Schlesinger) of Franz Liszt\'s (1811–1886) '
			'solo piano transcription "Le Moine" (S. 416) after Giacomo Meyerbeer\'s (1791–1864) song; National '
			'Library of Poland.'
		),
		categories=('Franz Liszt', 'Giacomo Meyerbeer', 'Sheet music'),
		author_override='Franz Liszt (1811–1886); after Giacomo Meyerbeer (1791–1864)',
		date_override='1842',
	),
	CuratedBatch69Item(
		seq=14,
		stem='Ferdinand Beyer - Les charmes de l opera 12 amusements Op. 31 (Mainz B. Schott 1845 title page, Polona Mus.III.95.925)',
		description_en=(
			'1845 Mainz title page (published by B. Schott\'s Söhne) of Ferdinand Beyer\'s (1803–1863) "Les charmes '
			'de l\'opéra: 12 amusements pour le piano" Op. 31 on themes by Bellini, Donizetti, and Adam; National '
			'Library of Poland.'
		),
		categories=('Ferdinand Beyer', 'Sheet music'),
		author_override='Ferdinand Beyer (1803–1863)',
		date_override='1845',
	),
	CuratedBatch69Item(
		seq=15,
		stem='Johann Nepomuk Hummel - La bella capricciosa Polonaise for piano Op. 55 (Paris Henri Lemoine ca. 1860 title page, Polona Mus.III.149.388)',
		description_en=(
			'Paris lithographed title page (published by Henri Lemoine ca. 1860) of Johann Nepomuk Hummel\'s '
			'(1778–1837) concert polonaise "La bella capricciosa" for solo piano, Op. 55; National Library of Poland.'
		),
		categories=('Johann Nepomuk Hummel', 'Sheet music'),
		author_override='Johann Nepomuk Hummel (1778–1837)',
		date_override='ca. 1860',
	),
	CuratedBatch69Item(
		seq=17,
		stem='Adolf Gustaw Sonnenfeld after Jacques Offenbach - Musette sur une melodie du XVIIe siecle (Warsaw Julien Muller ca. 1870 title page, Polona Mus.III.97.104)',
		description_en=(
			'Ornamental Warsaw lithographed title page (published by Julian Müller ca. 1870) of Polish composer '
			'Adolf Gustaw Sonnenfeld\'s (1837–1914) piano transcription "Musette sur une mélodie du XVIIe siècle de '
			'Jacques Offenbach"; National Library of Poland.'
		),
		categories=('Jacques Offenbach', 'Sheet music'),
		author_override='Adolf Gustaw Sonnenfeld (1837–1914); after Jacques Offenbach (1819–1880)',
		date_override='ca. 1870',
	),
	CuratedBatch69Item(
		seq=18,
		stem='Johann Strauss II and Josef Strauss - Pizzicato Polka (Warsaw J. Kaufmann ca. 1870-1872 early Polish score page, Polona Mus.III.108.332)',
		description_en=(
			'Early 1870–1872 Warsaw piano edition score page (published by J. Kaufmann shortly after the 1869 '
			'Pavlovsk premiere) of Johann Strauss II (1825–1899) and Josef Strauss\'s (1827–1870) celebrated '
			'"Pizzicato Polka"; National Library of Poland.'
		),
		categories=('Johann Strauss II', 'Sheet music'),
		author_override='Johann Strauss II (1825–1899); Josef Strauss (1827–1870)',
		date_override='1870–1872',
	),
	CuratedBatch69Item(
		seq=19,
		stem='Johann Strauss II - Der Zigeunerbaron Potpourri No. 2 for solo piano (Saint Petersburg A. Buttner late 1880s cover, Polona Mus.III.64.076)',
		description_en=(
			'Decorative St. Petersburg series cover ("Potpourris und Arrangements aus beliebten Operetten von Johann '
			'Strauss", published by A. Büttner) for Potpourri No. 2 from Johann Strauss II\'s (1825–1899) operetta '
			'"Der Zigeunerbaron" (The Gypsy Baron); National Library of Poland.'
		),
		categories=('Johann Strauss II', 'Der Zigeunerbaron', 'Sheet music'),
		author_override='Johann Strauss II (1825–1899)',
		date_override='ca. 1886–1890',
	),
	CuratedBatch69Item(
		seq=20,
		stem='John Field - Sonata dedicated to Muzio Clementi Part 1 (Warsaw Gebethner and Wolff 1889 score page, Polona Mus.III.79.096)',
		description_en=(
			'1889 Warsaw lithographed piano score page (published by Gebethner & Wolff, censorship date 23 September '
			'1889) of Irish composer John Field\'s (1782–1837) Piano Sonata dedicated to his teacher Muzio Clementi; '
			'National Library of Poland.'
		),
		categories=('Muzio Clementi', 'Sheet music'),
		author_override='John Field (1782–1837)',
		date_override='1889',
	),
	CuratedBatch69Item(
		seq=21,
		stem='Ignacy Jan Paderewski - Caprice genre Scarlatti Op. 14 No. 3 from Humoresques de concert (Warsaw Gebethner and Wolff 1890 score page, Polona Mus.III.89.581)',
		description_en=(
			'1890 Warsaw edition score page (published by Gebethner & Wolff) of Polish composer and statesman Ignacy '
			'Jan Paderewski\'s (1860–1941) "Caprice (genre Scarlatti)", Op. 14 No. 3 from "Humoresques de concert"; '
			'National Library of Poland.'
		),
		categories=('Ignacy Jan Paderewski', 'Sheet music'),
		author_override='Ignacy Jan Paderewski (1860–1941)',
		date_override='1890',
	),
	CuratedBatch69Item(
		seq=22,
		stem='Carl Czerny - L Etude de la velocite Op. 299 Choix d Etudes (Warsaw Gebethner and Wolff ca. 1890 ornamental cover, Polona Mus.III.96.396)',
		description_en=(
			'Ornamental Warsaw "Choix d\'Études pour le Piano" cover (published by Gebethner & Wolff ca. 1890) for '
			'Carl Czerny\'s (1791–1857) celebrated "L\'Étude de la vélocité" (School of Velocity), Op. 299; National '
			'Library of Poland.'
		),
		categories=('Carl Czerny', 'Sheet music'),
		author_override='Carl Czerny (1791–1857)',
		date_override='ca. 1890',
	),
	CuratedBatch69Item(
		seq=23,
		stem='Anton Rubinstein - Six Preludes Op. 24 No. 4 in B minor (Saint Petersburg and Moscow W. Bessel ca. 1890 score page, Polona Mus.III.85.511)',
		description_en=(
			'ca. 1890 St. Petersburg and Moscow edition score page (published by W. Bessel & Cie.) of Russian '
			'pianist-composer Anton Rubinstein\'s (1829–1894) Prelude in B minor, Op. 24 No. 4; National Library of '
			'Poland.'
		),
		categories=('Anton Rubinstein', 'Sheet music'),
		author_override='Anton Rubinstein (1829–1894)',
		date_override='ca. 1890',
	),
	CuratedBatch69Item(
		seq=26,
		stem='Albert Loschhorn after Anton Rubinstein - Es blinkt der Thau Op. 117 No. 2 (Warsaw Gebethner and Wolff 1895 score page, Polona Mus.III.81.330)',
		description_en=(
			'1895 Warsaw edition piano score page (published by Gebethner & Wolff) of German pianist-composer Albert '
			'Löschhorn\'s (1819–1905) transcription "Es blinkt der Thau" (Op. 117 No. 2) after Anton Rubinstein\'s '
			'romance; National Library of Poland.'
		),
		categories=('Anton Rubinstein', 'Sheet music'),
		author_override='Albert Löschhorn (1819–1905); after Anton Rubinstein (1829–1894)',
		date_override='1895',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 69 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 69 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 69 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH69_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH69_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH69_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH69_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 69,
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
			f'UPLOADED [{order:02d}/{len(BATCH69_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 69,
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
		print(f'BATCH 69 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

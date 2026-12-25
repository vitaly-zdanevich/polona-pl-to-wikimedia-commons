'''Download full-resolution IIIF scans and upload Polona.pl Batch 82 (25 verified 1511-1880
Renaissance Boccaccio/Klonowic/Kochanowski/Hotman prints, 186.6 MP 1729 Homann Heirs bird's-eye
map of Venice, 1685 Swedish Deluge & 1754 Emanuel Bowen maps, verso-verified Giacomo Brogi &
Carlo Ponti Rome/Florence/Venice photography, 1838-1880 Hünten/Rummel/Sokulski/Beyer/Jarecki
opera transcriptions, and Wikidata-linked Kłosy & Lech periodicals: pushing our archive to
2,062 live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch82_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch82_discovery/meta.json')
FULL_DIR = Path('downloads/batch82_full')
RECEIPTS_PATH = Path('batch82_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Boccaccio, Giovanni (1313-1375)': 1375,
	'Klonowic, Sebastian Fabian (ok. 1545-1602)': 1602,
	'Kochanowski, Jan (1530-1584)': 1584,
	'Hotman, François (1524-1590) Autor': 1590,
	'Bowen, Emanuel (ok. 1693-1767) Autor': 1767,
	'Brogi, Giacomo (1822-1881)': 1881,
	'Brogi, Giacomo (1822-1881). Fotografie Wydawca': 1881,
	'Ponti, Carlo (1820-1893)': 1893,
	'Jarecki, Józef (1818-1871)': 1871,
	'Hünten, Franz (1793-1878) Kompozytor': 1878,
	'Rummel, Joseph (1818-1880) Kompozytor': 1880,
	'Sokulski, Antoni (?-1855)': 1855,
	'Beyer, Ferdinand (1803-1863) Kompozytor': 1863,
}


@dataclass(frozen=True)
class CuratedBatch82Item:
	'''Curated upload specification for one Polona Batch 82 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH82_ITEMS: tuple[CuratedBatch82Item, ...] = (
	CuratedBatch82Item(
		seq=2,
		stem='Giovanni Boccaccio - Ameto with commentary by Girolamo Claricio (Milan Officina Minutiana 10 June 1520 title page, Polona SD XVI.Qu.3702)',
		description_en=(
			'10 June 1520 Milan Renaissance title page (printed at the Officina Minutiana for Andrea Calvo) '
			'of Giovanni Boccaccio\'s (1313–1375) pastoral work "Ameto" ("Comedia delle ninfe fiorentine") '
			'with grammatical commentary by Girolamo Claricio; National Library of Poland.'
		),
		categories=('1520 books', 'Giovanni Boccaccio', 'Books published in Milan'),
	),
	CuratedBatch82Item(
		seq=3,
		stem='Giovanni Boccaccio - Genealogie deorum gentilium red-and-black woodcut title page (Paris Denis Roce 22 August 1511, Polona SD XVI.F1796)',
		description_en=(
			'22 August 1511 Paris red-and-black woodcut title page (Denis Roce and Ludovicus Hornken) of '
			'Giovanni Boccaccio\'s (1313–1375) mythological encyclopedia "Genealogiae deorum gentilium"; '
			'National Library of Poland.'
		),
		categories=('1511 books', 'Giovanni Boccaccio', 'Books published in Paris'),
	),
	CuratedBatch82Item(
		seq=4,
		stem='Giovanni Boccaccio - De casibus illustrium virorum libri novem woodcut title page (Paris Jean Gourmont and Jean Petit ca. 1520, Polona SD XVI.F.1786a)',
		description_en=(
			'ca. 1520 Paris title page with Jean Petit woodcut printer\'s device (printed by Jean Gourmont) '
			'of Giovanni Boccaccio\'s (1313–1375) biographical compendium "De casibus illustrium virorum '
			'libri novem"; National Library of Poland.'
		),
		categories=('1520 books', 'Giovanni Boccaccio', 'Books published in Paris'),
	),
	CuratedBatch82Item(
		seq=6,
		stem='Giovanni Boccaccio - Genealogiae deorum gentilium with St Bartholomew woodcut (Venice Agostino Zani 15 November 1511 title page, Polona SD XVI.F.3166)',
		description_en=(
			'15 November 1511 Venice red-and-black title page with woodcut of St. Bartholomew (printed by '
			'Agostino Zani da Portese) of Giovanni Boccaccio\'s (1313–1375) "Genealogiae deorum gentilium"; '
			'National Library of Poland.'
		),
		categories=('1511 books', 'Giovanni Boccaccio', 'Books published in Venice'),
	),
	CuratedBatch82Item(
		seq=7,
		stem='Sebastian Fabian Klonowic - Flis to jest Spuszczanie statkow Wisla Vistula rafting poem (Krakow Sebastian Sternacki 1595 first edition title page, Polona Cim. 5118)',
		description_en=(
			'1595 Kraków first-edition title page (printed by Sebastian Sternacki) of Polish Renaissance poet '
			'Sebastian Fabian Klonowic\'s (ca. 1545–1602) celebrated poem on Vistula river rafting, "Flis, '
			'to jest Spuszczanie statków Wisłą i inszymi rzekami do niej przypadającymi"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('1595 books', 'Sebastian Fabian Klonowic', 'Books published in Kraków', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch82Item(
		seq=8,
		stem='Sebastian Fabian Klonowic - Pozar Upominanie do gaszenia i Wrozka o upadku mocy Tureckiej (Krakow Maciej Wirzbieta 1597 first edition title page, Polona Cim. 5041)',
		description_en=(
			'1597 Kraków first-edition title page (printed by Maciej Wirzbięta) of Sebastian Fabian '
			'Klonowic\'s (ca. 1545–1602) anti-Ottoman political poem "Pożar: Upominanie do gaszenia i Wróżka '
			'o upadku mocy Tureckiej"; Jagiellonian Library, Kraków.'
		),
		categories=('1597 books', 'Sebastian Fabian Klonowic', 'Books published in Kraków', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch82Item(
		seq=10,
		stem='Jan Kochanowski - Collected Polish poetic works (Krakow Andrzej Piotrkowczyk 1639 title page, Polona SD XVII.3.3333)',
		description_en=(
			'1639 Kraków title page (printed by Andrzej Piotrkowczyk) of Polish Renaissance master poet Jan '
			'Kochanowski\'s (1530–1584) collected works "Jan Kochanowski"; National Library of Poland.'
		),
		categories=('1639 books', 'Jan Kochanowski', 'Books published in Kraków', '17th-century books from Poland'),
	),
	CuratedBatch82Item(
		seq=11,
		stem='Francois Hotman - Vetus-renovatus commentarius in quatuor libros institutionum iuris civilis (Lyon Antonius Candidus 1588 title page, Polona SD XVI.F.1490)',
		description_en=(
			'1588 Lyon red-and-black title page with caduceus printer\'s mark (Antonius Candidus) of French '
			'jurist and Huguenot scholar François Hotman\'s (1524–1590) Roman-law commentary "Vetus-renovatus '
			'commentarius in quatuor libros institutionum iuris civilis"; National Library of Poland.'
		),
		categories=('1588 books', 'François Hotman', 'Books published in Lyon'),
	),
	CuratedBatch82Item(
		seq=13,
		stem='Abbildung der Schwedischen und Pohlnischen Feldlager am Weixel San und Bug Swedish Deluge battle plan (Frankfurt Merian Heirs 1685 80 MP map, Polona ZZK 9 734)',
		description_en=(
			'1685 Frankfurt engraved military map (Matthäus Merian Heirs) depicting the Swedish and Polish '
			'encampments at the confluence of the Vistula and San rivers during the Second Northern War '
			'(Swedish Deluge); National Library of Poland.'
		),
		categories=('1685 maps', 'Second Northern War', 'Old maps of Poland'),
	),
	CuratedBatch82Item(
		seq=15,
		stem='Homann Heirs - Iconografica rappresentatione della inclita citta di Venetia 187 MP bird-eye map of Venice with skyline panorama (Nuremberg 1729, Polona ZZK 4 028)',
		description_en=(
			'1729 Nuremberg ultra-high-resolution hand-colored Baroque bird\'s-eye plan of Venice with lower '
			'waterfront panorama ("Iconografica rappresentatione della inclita città di Venetia", published '
			'by Homann Heirs / Homannsche Erben); National Library of Poland.'
		),
		categories=('1729 maps', 'Maps by Homannsche Erben', 'Old maps of Venice'),
	),
	CuratedBatch82Item(
		seq=19,
		stem='Emanuel Bowen - An accurate map of Poland Prussia and Lithuania from the best authorities (London 1754 30 MP map, Polona ZZK 54 300 A)',
		description_en=(
			'1754 London copperplate map "An accurate map of Poland, Prussia & Lithuania: from the best '
			'authorities" by British royal engraver Emanuel Bowen (ca. 1693–1767); National Library of Poland.'
		),
		categories=('1754 maps', 'Maps by Emanuel Bowen', '18th-century maps of Poland'),
	),
	CuratedBatch82Item(
		seq=21,
		stem='Giacomo Brogi - Interior of Basilica di Santa Maria Maggiore in Rome 56 MP albumen print (Rome ca. 1870, Polona F.12373)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) depicting the classical colonnade '
			'nave and baldachin interior of the Basilica di Santa Maria Maggiore in Rome; '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Interior of Santa Maria Maggiore (Rome)', '19th-century photographs of Italy'),
	),
	CuratedBatch82Item(
		seq=22,
		stem='Giacomo Brogi - Andrea del Sarto Madonna of the Harpies at the Uffizi Gallery Florence 57 MP albumen print (Florence ca. 1875, Polona F.12394)',
		description_en=(
			'ca. 1875 archival albumen photograph by Giacomo Brogi (1822–1881) reproducing Andrea del Sarto\'s '
			'1517 Renaissance altarpiece "Madonna of the Harpies" ("Madonna detta dell\'Arpie") at the Uffizi '
			'Gallery in Florence; National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Uffizi', '19th-century photographs of Italy'),
	),
	CuratedBatch82Item(
		seq=23,
		stem='Giacomo Brogi - Liturgical chalice and paten bearing image of Our Lady of Czestochowa 78 MP albumen print (Florence ca. 1865, Polona F.41147)',
		description_en=(
			'ca. 1865 archival albumen photograph by Giacomo Brogi (1822–1881) depicting a liturgical chalice '
			'and paten bearing an image of Our Lady of Częstochowa; National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Our Lady of Częstochowa', 'Chalices', '19th-century photographs of Italy'),
	),
	CuratedBatch82Item(
		seq=24,
		stem='Carlo Ponti - Chiesa degli Scalzi Santa Maria di Nazareth facade on the Grand Canal Venice albumen print (Venice ca. 1865, Polona F.80740)',
		description_en=(
			'ca. 1865 albumen photograph by Venetian photographer Carlo Ponti (1820–1893) showing the Baroque '
			'facade of the Chiesa degli Scalzi (Santa Maria di Nazareth) on the Grand Canal in Venice; '
			'National Library of Poland.'
		),
		categories=('Carlo Ponti (photographer)', 'Santa Maria degli Scalzi (Venice)', '19th-century photographs of Italy'),
	),
	CuratedBatch82Item(
		seq=25,
		stem='Giacomo Brogi - Lungarno Corsini along the Arno River in Florence albumen print (Florence ca. 1865, Polona F.80709)',
		description_en=(
			'ca. 1865 albumen photograph by Giacomo Brogi (1822–1881) depicting Lungarno Corsini along the '
			'Arno River in Florence; National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Lungarno Corsini', '19th-century photographs of Italy'),
	),
	CuratedBatch82Item(
		seq=26,
		stem='Carlo Ponti - Palazzo Grimani di San Luca on the Grand Canal in Venice albumen print (Venice ca. 1865, Polona F.80742)',
		description_en=(
			'ca. 1865 albumen photograph by Carlo Ponti (1820–1893) depicting the Renaissance Palazzo Grimani '
			'di San Luca along the Grand Canal in Venice; National Library of Poland.'
		),
		categories=('Carlo Ponti (photographer)', 'Palazzo Grimani di San Luca (Venice)', '19th-century photographs of Italy'),
	),
	CuratedBatch82Item(
		seq=27,
		stem='Carlo Ponti - Bridge of Sighs Ponte dei Sospiri in Venice albumen print (Venice ca. 1865, Polona F.80734)',
		description_en=(
			'ca. 1865 albumen photograph by Carlo Ponti (1820–1893) depicting the Bridge of Sighs ("Ponte dei '
			'Sospiri") in Venice with figures in the foreground; National Library of Poland.'
		),
		categories=('Carlo Ponti (photographer)', 'Bridge of Sighs (Venice)', '19th-century photographs of Italy'),
	),
	CuratedBatch82Item(
		seq=28,
		stem='Jozef Jarecki after Giuseppe Verdi - Galop z opery Bal maskowy Un ballo in maschera for piano (Warsaw J. Muller ca. 1865 cover, Polona Mus.III.84.516)',
		description_en=(
			'ca. 1865 Warsaw lithographed title page (J. Müller) of Polish composer Józef Jarecki\'s '
			'(1818–1871) piano galop on themes from Giuseppe Verdi\'s opera "Un ballo in maschera" ("Galop '
			'z opery J. Verdi Bal maskowy"); National Library of Poland.'
		),
		categories=('Giuseppe Verdi', 'Un ballo in maschera', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch82Item(
		seq=30,
		stem='Franz Hunten - Trois Themes Elegants Op. 94 No. 2 Theme du Crociato de Meyerbeer (Mainz B. Schott 1838 title page, Polona Mus.III.95.914)',
		description_en=(
			'1838 Mainz/Antwerp engraved title page (Les Fils de B. Schott) of German composer Franz Hünten\'s '
			'(1793–1878) "Trois Thèmes Élégants variés pour le Piano" Op. 94 No. 2 on Meyerbeer\'s "Il '
			'crociato in Egitto"; National Library of Poland.'
		),
		categories=('Franz Hünten', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch82Item(
		seq=31,
		stem='Joseph Rummel after Giuseppe Verdi - Bonbonniere des Pianistes La Traviata illustrated cover (Mainz B. Schott ca. 1880, Polona Mus.III.88.370)',
		description_en=(
			'ca. 1880 Mainz ornamental lithographed series cover ("Bonbonnière des Pianistes: 30 Mélodies '
			'très faciles", B. Schott) for German pianist-composer Joseph Rummel\'s (1818–1880) piano '
			'arrangement of Giuseppe Verdi\'s "La traviata"; National Library of Poland.'
		),
		categories=('Giuseppe Verdi', 'La traviata', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch82Item(
		seq=32,
		stem='Antoni Sokulski after Gaetano Donizetti - Le crepuscule romance transcribed for piano (Leipzig Fr. Kistner ca. 1850 title page, Polona Mus.III.69.444)',
		description_en=(
			'ca. 1850 Leipzig engraved title page (Fr. Kistner) of Polish pianist Antoni Sokulski\'s '
			'(d. 1855) piano transcription of Gaetano Donizetti\'s romance "Le crépuscule", dedicated to '
			'Princesses Jadwiga and Helena Sanguszko; National Library of Poland.'
		),
		categories=('Gaetano Donizetti', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch82Item(
		seq=34,
		stem='Ferdinand Beyer after Giacomo Meyerbeer - Repertoire des Jeunes Pianistes Les Huguenots illustrated lithograph cover (Warsaw J. Muller ca. 1875, Polona Mus.III.88.371)',
		description_en=(
			'ca. 1875 Warsaw decorative lithographed title page (J. Müller) of German composer Ferdinand '
			'Beyer\'s (1803–1863) "Répertoire des Jeunes Pianistes: Petites Fantaisies Instructives" on '
			'Giacomo Meyerbeer\'s opera "Les Huguenots"; National Library of Poland.'
		),
		categories=('Ferdinand Beyer', 'Les Huguenots', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch82Item(
		seq=35,
		stem='Klosy Vol. 30 No. 777 Wawel Castle fortifications wood engraving front page (Warsaw S. Lewental 20 May 1880, Polona P.35004 A-777)',
		description_en=(
			'20 May 1880 front page of the Warsaw illustrated weekly "Kłosy" (Vol. 30, No. 777, published by '
			'S. Lewental), featuring a wood engraving of the historical Wawel Royal Castle fortifications in '
			'Kraków; National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'National Library of Poland'),
		date_override='1880-05-20',
	),
	CuratedBatch82Item(
		seq=36,
		stem='Lech Tygodnik Illustrowany Year 1 No. 12 Lech-Czech-Rus front page (Poznan Jozef Chociszewski 23 March 1878, Polona P.24626 A-12)',
		description_en=(
			'23 March 1878 front page of the Poznań illustrated weekly "Lech: tygodnik illustrowany" '
			'(Year 1, No. 12, published by Józef Chociszewski) with Lech-Czech-Rus masthead illustration; '
			'National Library of Poland.'
		),
		categories=('Lech (Poznań periodical)', 'National Library of Poland'),
		date_override='1878-03-23',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing upload receipts for resumability.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist deterministic upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 82 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH82_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH82_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH82_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH82_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 82,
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
			f'UPLOADED [{order:02d}/{len(BATCH82_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 82,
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
		print(f'BATCH 82 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

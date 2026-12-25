'''Download full-resolution IIIF scans and upload Polona.pl Batch 52 (23 museum-grade 1781-1898 verso-verified 19th-century European photographs, historic theatre/ballet/science posters, and 1879 Lech weekly issues: including ca. 1855 72 MP Florence Baptistery Gates of Paradise, 1856 217 MP Joseph Albert Coronation Portrait of Emperor Alexander II of Russia, ca. 1875 29 MP University of Wrocław main building, 1876-1877 Robert Halm Saxon Switzerland & Bohemian Switzerland Pravčická brána, 1876-1878 45 MP Awit Szubert Kuźnice Zakopiańskie, pre-1880 Giacomo Brogi Florence Loggia dei Lanzi, ca. 1880 Josef Löwy Vienna Imperial Gallery Andrea del Sarto, ca. 1890 Stanisław Witkiewicz Zakopane Villa Chata portrait, ca. 1895 37 MP Elliott & Fry London portraits of Lord Dufferin and Lord Kelvin, 1895 65 MP Władysław Maleszewski Naples street cyanotype, 1781 Warsaw Dufour ballet libretto Katycynea y Moryazama, 1855 bilingual calligraphy curriculum, 1859 Daugavpils bilingual Russian-Polish Vilna Theatre playbill, 1867 blue Kraków Jadwiga poster, 1872 75 MP Kraków Kasper Karliński poster, 1873 Sandomierz bilingual litho playbill, 1882 Warsaw Adam Münchheimer Historical Concert of Polish Music program, 1892 154 MP Radom English Physicist Doering Trans-Caspian Railway science show poster, 1896 Ciechocinek poster, 1898 Warsaw Teatr Wielki Pan Twardowski poster, and two 1879 Lech Poznań weekly front pages in Category:Lech (Poznań periodical)) to Wikimedia Commons.

Saves deterministic upload receipts to `batch52_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch52_photos_press_posters/meta.json')
FULL_DIR = Path('downloads/batch52_full')
RECEIPTS_PATH = Path('batch52_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Albert, Joseph (1825-1886)': 1886,
	'Halm, Robert (1828-1910)': 1910,
	'Szubert, Awit (1837-1919)': 1919,
	'Brogi, Giacomo (1822-1881)': 1881,
	'Löwy, Josef (1834-1902). Fotografie': 1902,
	'Witkiewicz, Stanisław (1851-1915)': 1915,
	'Maleszewski, Władysław (1869-1941)': 1941,
}


@dataclass(frozen=True)
class CuratedBatch52Item:
	'''Curated upload specification for one Polona Batch 52 photograph, poster, or periodical.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH52_ITEMS: tuple[CuratedBatch52Item, ...] = (
	CuratedBatch52Item(
		seq=1,
		stem='Florence Baptistery - Lorenzo Ghiberti Gates of Paradise east bronze doors (ca. 1855 72 MP early albumen photograph, Polona F.12503-IV A)',
		description_en=(
			'Early ca. 1855 72 MP architectural albumen photograph of Lorenzo Ghiberti\'s Renaissance bronze '
			'east doors ("Gates of Paradise" / "Porta del Paradiso") of the Baptistery of San Giovanni in '
			'Florence.'
		),
		categories=('Baptistry (Florence)', 'Florence in the 1850s', '19th-century photographs of Italy'),
		date_override='ca. 1855',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=2,
		stem='Joseph Albert - Emperor Alexander II of Russia on his coronation day 26 August 1856 (Munich Piloty and Loehle 1856 217 MP photographic print, Polona F.66442-VI)',
		description_en=(
			'Monumental 217 MP 1856 photographic reproduction of the formal coronation portrait of Emperor '
			'Alexander II of Russia (coronation 26 August / 7 September 1856), produced by pioneering Bavarian '
			'court photographer Joseph Albert (1825–1886) and published in Munich by Piloty & Loehle.'
		),
		categories=('Joseph Albert', 'Alexander II of Russia'),
		author_override='Joseph Albert (1825–1886)',
		date_override='1856',
	),
	CuratedBatch52Item(
		seq=7,
		stem='University of Wroclaw Main Building viewed across the Oder River (Breslau M. Spiegel ca. 1875 29 MP albumen photograph, Polona F.17145-III)',
		description_en=(
			'Ca. 1875 oval-mounted albumen photograph of the Baroque Main Building of the University of Wrocław '
			'(then Breslau) across the Oder River, published in Breslau by Artistisches Institut M. Spiegel.'
		),
		categories=('Wrocław University', 'Wrocław in the 1870s', '19th-century photographs of Germany'),
		date_override='ca. 1875',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=8,
		stem='Robert Halm - Loschwitz near Dresden viewed from the Burgberg in Saxon Switzerland (Zittau 1876 28 MP cabinet albumen photograph, Polona F.16167-G)',
		description_en=(
			'1876 cabinet albumen landscape photograph of Loschwitz along the Elbe near Dresden ("Sächsische '
			'Schweiz: Loschwitz vom Burgberge") by Saxon photographer Robert Halm (1828–1910), published in '
			'Zittau, 1876.'
		),
		categories=('Loschwitz', 'Dresden in the 1870s', '19th-century photographs of Germany'),
		author_override='Robert Halm (1828–1910)',
		date_override='1876',
	),
	CuratedBatch52Item(
		seq=9,
		stem='Robert Halm - Pravcicka brana (Prebischtor) natural sandstone arch in Bohemian Switzerland (1877 27 MP cabinet albumen photograph, Polona F.25087-G)',
		description_en=(
			'1877 cabinet albumen photograph of the monumental Pravčická brána ("Prebischtor") natural sandstone '
			'arch and wooden tourist pavilion in Bohemian Switzerland ("Böhmische Schweiz") by Saxon '
			'photographer Robert Halm (1828–1910).'
		),
		categories=('Pravčická brána', '19th-century photographs of the Czech Republic'),
		author_override='Robert Halm (1828–1910)',
		date_override='1877',
	),
	CuratedBatch52Item(
		seq=11,
		stem='Awit Szubert - Kuznice Zakopianskie ironworks valley with Goryczkowa peak in the High Tatras (1876-1878 45 MP albumen photograph, Polona F.12736-IV)',
		description_en=(
			'Large-format 45 MP 1876–1878 albumen photograph of the historic Kuźnice valley in Zakopane with '
			'the ironworks chimney and Goryczkowa peak rising in the background, by pioneering Tatra photographer '
			'Awit Szubert (1837–1919).'
		),
		categories=('Awit Szubert', 'Zakopane', 'High Tatra Mountains', '19th-century photographs of Poland'),
		author_override='Awit Szubert (1837–1919)',
		date_override='1876–1878',
	),
	CuratedBatch52Item(
		seq=12,
		stem='Giacomo Brogi - Loggia dei Lanzi on Piazza della Signoria in Florence (Florence 1859-1880 signed albumen photograph, Polona F.80795-W)',
		description_en=(
			'1859–1880 albumen architectural photograph of the Renaissance Loggia dei Lanzi and its classical '
			'sculptures on Piazza della Signoria in Florence by leading Italian photographer Giacomo Brogi '
			'(1822–1881).'
		),
		categories=('Giacomo Brogi', 'Loggia dei Lanzi', '19th-century photographs of Italy'),
		author_override='Giacomo Brogi (1822–1881)',
		date_override='1859–1880',
	),
	CuratedBatch52Item(
		seq=13,
		stem='Josef Lowy - Andrea del Sarto Holy Family in the Imperial Picture Gallery Vienna (Vienna ca. 1880 archival albumen photograph, Polona F.17530-AFF.III-38)',
		description_en=(
			'Ca. 1880 archival art-reproduction albumen photograph of Andrea del Sarto\'s "Holy Family" (No. 409) '
			'in the Imperial Picture Gallery in Vienna ("Kais. Gemälde-Galerie, Wien") by Austrian court '
			'photographer Josef Löwy (1834–1902).'
		),
		categories=('Josef Löwy',),
		author_override='Josef Löwy (1834–1902)',
		date_override='ca. 1880',
	),
	CuratedBatch52Item(
		seq=17,
		stem='Stanislaw Witkiewicz - Portrait of Jadwiga Janczewska in Villa Chata in Zakopane (Zakopane ca. 1890 archival photograph, Polona Pamiatki 8b)',
		description_en=(
			'Ca. 1890 interior portrait photograph of Jadwiga Janczewska in Villa "Chata" in Zakopane by Polish '
			'painter, architect, and founder of the Zakopane Style Stanisław Witkiewicz (1851–1915).'
		),
		categories=('Zakopane', '19th-century photographs of Poland'),
		author_override='Stanisław Witkiewicz (1851–1915)',
		date_override='ca. 1890',
	),
	CuratedBatch52Item(
		seq=18,
		stem='Elliott and Fry London - Portrait of Frederick Hamilton-Temple-Blackwood 1st Marquess of Dufferin and Ava (London ca. 1895 37 MP cabinet photograph, Polona F.72819-G)',
		description_en=(
			'Crisp 37 MP ca. 1895 studio cabinet photograph of British diplomat, Governor General of Canada, and '
			'Viceroy of India Frederick Hamilton-Temple-Blackwood, 1st Marquess of Dufferin and Ava (1826–1902), '
			'by Elliott & Fry, 55 Baker Street, London.'
		),
		categories=('Elliott & Fry', 'Frederick Hamilton-Temple-Blackwood, 1st Marquess of Dufferin and Ava'),
		author_override='Elliott & Fry (55 Baker Street, London)',
		date_override='ca. 1895',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=19,
		stem='Elliott and Fry London - Portrait of William Thomson 1st Baron Kelvin (London ca. 1895 37 MP cabinet photograph, Polona F.72818-G)',
		description_en=(
			'Crisp 37 MP ca. 1895 studio cabinet photograph of Scottish mathematical physicist and engineer '
			'William Thomson, 1st Baron Kelvin (1824–1907), by Elliott & Fry, 55 Baker Street, London.'
		),
		categories=('Elliott & Fry', 'William Thomson, 1st Baron Kelvin'),
		author_override='Elliott & Fry (55 Baker Street, London)',
		date_override='ca. 1895',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=20,
		stem='Wladyslaw Maleszewski - Street scene with donkey cart in Naples (1895 65 MP cyanotype photograph, Polona F.81339-AFF.IV-17)',
		description_en=(
			'Large-format 65 MP 1895 blue cyanotype street photograph of everyday life and a donkey cart in '
			'Naples ("Z Neapolu") by Polish artist and photographer Władysław Maleszewski (1869–1941).'
		),
		categories=('Cyanotypes', 'Naples in the 1890s', '19th-century photographs of Italy'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch52Item(
		seq=21,
		stem='Francesco Caselli - Katycynea y Moryazama three-act heroic-comic ballet libretto (Warsaw Piotr Dufour 1781 title page, Polona BJ St. Dr. 27350 I)',
		description_en=(
			'Title page of choreographer Francesco Caselli\'s three-act heroic-comic ballet libretto "Katycynea y '
			'Moryazama" performed at the Warsaw National Theatre, printed in Warsaw by Piotr Dufour, 1781; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('18th-century books', 'Biblioteka Jagiellońska'),
		author_override='Francesco Caselli (b. 1745)',
		date_override='1781',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=22,
		stem='Program do wykladu kaligrafii - Bilingual Polish-Russian Warsaw Educational District penmanship curriculum (1855 booklet cover, Polona DZS XVIIA 2b1)',
		description_en=(
			'Bilingual Polish-and-Russian cover of the official 1855 four-class district school calligraphy '
			'curriculum for the Warsaw Educational District ("Program do wykładu kalligrafii / Программа '
			'преподавания чистописания").'
		),
		categories=('19th-century posters', 'Posters of Poland'),
		date_override='1855',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=23,
		stem='Vilna Theatre guest performance in Dinaburg (Daugavpils) - Stara Romantyczka (Dinaburg M. B. Nejman 1859 bilingual Russian-Polish playbill, Polona DZS XIXA 7)',
		description_en=(
			'1859 bilingual Russian-and-Polish theatre playbill printed in Dinaburg (Daugavpils, Latvia) by '
			'M. B. Nejman announcing a Polish-language guest performance by artists of the Vilna Theatre ("Stara '
			'romantyczka" and "Wąskie trzewiki").'
		),
		categories=('19th-century posters', 'Theatre posters', 'Daugavpils'),
		date_override='1859',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=24,
		stem='Teatr Polski w Krakowie - Jadwiga Krolowa Polska historical drama (Krakow 31 March 1867 blue ornamental playbill poster, Polona DZS XIXA 7)',
		description_en=(
			'Blue-ink ornamental Kraków Polish Theatre playbill poster announcing the historical five-act drama '
			'"Jadwiga królowa polska" on Sunday, 31 March 1867, printed in Kraków by W. Kirchmayer.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Theatre posters'),
		date_override='1867-03-31',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=25,
		stem='Teatr Krakowski - Wladyslaw Syrokomla Kasper Karlinski historical drama (Krakow 12 October 1872 75 MP playbill poster, Polona 224678 IV 1872-1873 nr 13)',
		description_en=(
			'Large-format 75 MP Kraków Theatre playbill poster announcing Władysław Syrokomla\'s three-act '
			'historical drama "Kasper Karliński" on Saturday, 12 October 1872.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Theatre posters'),
		date_override='1872-10-12',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=26,
		stem='Sandomierz Theatre - Bilingual Russian-Polish handwritten lithographic playbill Dwie tesciowe and Okrezne (Sandomierz 1873 poster, Polona 224660 IV 28-4)',
		description_en=(
			'1873 bilingual Russian-and-Polish calligraphic lithographic playbill of Władysław Terenkoczy\'s '
			'provincial theatre troupe in Sandomierz announcing the comedies "Dwie teściowe" and "Okrężne".'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Theatre posters'),
		date_override='1873',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=27,
		stem='Adam Munchheimer - Program koncertu historycznego muzyki polskiej (Warsaw Wl. Sznycel 1882 concert program broadside, Polona DZS XIXA 5b)',
		description_en=(
			'1882 Warsaw concert program broadside of the Historical Concert of Polish Music conducted by '
			'composer and Warsaw Opera director Adam Münchheimer (1830–1904), printed by Wł. Sznycel.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Adam Münchheimer'),
		date_override='1882',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=28,
		stem='English Physicist Doering - Droga Zelazna Zakaspijska (Trans-Caspian Railway) and Planetary System magic-lantern show (Radom Jozef Grodzicki 1892 154 MP poster, Polona 224628 V b-6)',
		description_en=(
			'Monumental 154 MP 1892 Radom illustrated broadside poster printed by Józef Grodzicki advertising '
			'"English Physicist Doering\'s" public optical magic-lantern and astronomy exhibition featuring a '
			'steam locomotive woodcut of the Trans-Caspian Railway ("Droga Żelazna Zakaspijska") and celestial '
			'phenomena.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Trans-Caspian railway'),
		date_override='1892',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=29,
		stem='Teatr Lubelski in Ciechocinek - Zolnierz Krolowej Madagaskaru and Doktor Robin (Ciechocinek J. Lassota 27 August 1896 theatre poster, Polona 224660 IV 20-48)',
		description_en=(
			'1896 Ciechocinek spa theatre poster printed by J. Lassota announcing the Lublin Theatre benefit '
			'performance of Stanisław Dobrzański\'s comedy "Żołnierz Królowej Madagaskaru" and "Doktor Robin" on '
			'Thursday, 27 August 1896.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Theatre posters'),
		date_override='1896-08-27',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=30,
		stem='Teatr Wielki Warsaw - Pan Twardowski 384th performance (Warsaw Jan Cotty 30 October 1898 bilingual opera-ballet playbill poster, Polona DZS XIXA 6b)',
		description_en=(
			'1898 Warsaw Grand Theatre ("Teatr Wielki") bilingual Russian-and-Polish playbill framed by Belle '
			'Époque commercial advertisements announcing the 384th performance of Adolf Sonnenfeld\'s ballet '
			'"Pan Twardowski" on Sunday, 18 (30) October 1898, printed by Jan Cotty.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Theatre posters'),
		date_override='1898-10-30',
		allow_anonymous_override=True,
	),
	CuratedBatch52Item(
		seq=31,
		stem='Lech Tygodnik Ilustrowany (Poznan Jozef Chociszewski 6 September 1879 Year 2 No. 36 front page, Polona 883 III czasop.)',
		description_en=(
			'Front page of Year 2, No. 36 (6 September 1879) of the Poznań illustrated cultural weekly "Lech. '
			'Tygodnik Ilustrowany", edited by Józef Chociszewski.'
		),
		categories=('Lech (Poznań periodical)', 'Magazines of Poland', 'Newspapers in Polish'),
		date_override='1879-09-06',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 52 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 52 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 52 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH52_ITEMS, 1):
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] seq={item.seq} ({oid}): {decision.reason}')
		if dry_run:
			title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
			print(
				f'DRY-RUN [{order:02d}/{len(BATCH52_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH52_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH52_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 52,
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
			f'UPLOADED [{order:02d}/{len(BATCH52_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 52,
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
		print(f'BATCH 52 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

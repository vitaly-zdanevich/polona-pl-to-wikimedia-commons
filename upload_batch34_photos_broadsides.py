'''Download full-resolution IIIF scans and upload Polona.pl Batch 34 (31 verso-verified 19th-century European archival photographs by Frantisek Fridrich, Jozef Kordysz, Rudolph Theodor Kuhn, Karel Ferdinand Bellmann, Jozef Czechowicz, Edward Trzemeski, and Wladyslaw Maleszewski plus 1777-1890 Polish royal/Treasury decrees, January Uprising proclamation, and Krakow/Warsaw concert, opera, and exhibition broadsides) to Wikimedia Commons.

Saves deterministic upload receipts to `batch34_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch34_photos_broadsides/meta.json')
FULL_DIR = Path('downloads/batch34_full')
RECEIPTS_PATH = Path('batch34_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Potocki, Szczęsny (1752-1805) Autor': 1805,
	'Fridrich, František (1829-1892). Fotografie': 1892,
	'Kordysz, Józef (1824-1896)': 1896,
	'Kuhn, Rudolph Theodor (1842-1900)': 1900,
	'Bellmann, Karel Ferdinand (1820-1893). Fotografie': 1893,
	'Czechowicz, Józef (1819-1888)': 1888,
	'Trzemeski, Edward (1843-1905)': 1905,
	'Maleszewski, Władysław (1869-1941)': 1941,
}


@dataclass(frozen=True)
class CuratedBatch34Item:
	'''Curated upload specification for one Polona Batch 34 archival photograph or historic broadside.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH34_ITEMS: tuple[CuratedBatch34Item, ...] = (
	CuratedBatch34Item(
		seq=1,
		stem='Hetmani Koronni y Litewscy - Uniwersal wzgledem karnosci Woyska (Polish-Lithuanian Crown and Lithuanian Hetmans military discipline decree with wax seal), 1777 broadside (Polona SD W.3.2043 adl.)',
		description_en=(
			'18th-century printed military proclamation "Uniwersał względem karności Woyska w Marszach y na '
			'Konsystencyach" issued by the Crown and Lithuanian Hetmans of the Polish-Lithuanian Commonwealth '
			'on 13 February 1777, bearing original manuscript signatures and red wax seal.'
		),
		categories=('18th-century documents of Poland',),
		author_override='Crown and Lithuanian Hetmans (Polish-Lithuanian Commonwealth)',
		date_override='1777',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=2,
		stem='Kommissya Rzeczypospolitey Skarbu Koronnego - Royal decree citing King Stanislaw August Poniatowski, Warsaw 11 June 1787 broadside (Polona SD XVIII.4.898)',
		description_en=(
			'Official 1787 printed proclamation of the Crown Treasury Commission ("Kommissya Rzeczypospolitey '
			'Skarbu Koronnego") in Warsaw citing the 1776 royal decree of King Stanisław August Poniatowski, '
			'dated 11 June 1787.'
		),
		categories=('18th-century documents of Poland', 'Stanislaus II August of Poland'),
		author_override='Komisja Skarbu Koronnego (Crown Treasury Commission)',
		date_override='1787-06-11',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=3,
		stem='Stanislaw Szczesny Potocki - Uniwersal do Officialistow Komor i Cel Koronnych Skarbowych (Targowica Confederation customs proclamation), 31 May 1792 broadside (Polona SD W.4.713)',
		description_en=(
			'Printed proclamation "Uniwersał do Officialistow Komor i Ceł Koronnych Skarbowych" issued by '
			'Stanisław Szczęsny Potocki (1752–1805) as Marshal of the General Confederation of Targowica on '
			'31 May 1792.'
		),
		categories=('18th-century documents of Poland',),
		author_override='Stanisław Szczęsny Potocki (1752–1805)',
		date_override='1792-05-31',
	),
	CuratedBatch34Item(
		seq=4,
		stem='Bilingual German-Polish violin concert playbill for Feliks Lipinski at Knotz Hall in Krakow, 26 September 1840 broadside (Polona BJ Muz. DZS 1, 5)',
		description_en=(
			'Ornamental floral-bordered bilingual German and Polish concert playbill announcing a violin recital '
			'by Feliks Lipiński at Knotz Hall ("Sala Knotza") in Kraków on Saturday, 26 September 1840.'
		),
		categories=('Concerts in Kraków', 'Concert posters', 'Playbills of Poland'),
		author_override='Anonymous printer (Kraków)',
		date_override='1840-09-26',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=5,
		stem='Piano recital playbill for Julia Grunberg at W. Steinkeller Hall by the Planty in Krakow, 10 September 1844 broadside (Polona BJ Muz. DZS 1, 16)',
		description_en=(
			'19th-century Kraków concert playbill announcing a piano recital by pianist Julia Grünberg at '
			'W. Steinkeller Hall by the Planty Park on Tuesday, 10 September 1844.'
		),
		categories=('Concerts in Kraków', 'Concert posters', 'Playbills of Poland'),
		author_override='Anonymous printer (Kraków)',
		date_override='1844-09-10',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=6,
		stem='Wielki Koncert w Teatrze Krakowskim (Charity vocal and instrumental concert playbill at the Krakow Theatre), 28 August 1844 broadside (Polona BJ Muz. DZS 1, 14)',
		description_en=(
			'1844 Kraków concert playbill announcing a grand vocal and instrumental charity concert ("Wielki '
			'Koncert") at the Kraków Theatre for the benefit of the poor and orphans under the Benevolent Society, '
			'28 August 1844.'
		),
		categories=('Concerts in Kraków', 'Concert posters', 'Playbills of Poland'),
		author_override='Anonymous printer (Kraków)',
		date_override='1844-08-28',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=7,
		stem='Wielki Teatr in Warsaw red-printed opera playbill for Daniel Auber Haydee czyli Tajemnica, 28 July 1849 broadside (Polona DZS XIXA 6a)',
		description_en=(
			'Red-printed 1849 opera playbill of the Grand Theatre ("Wielki Teatr") in Warsaw announcing a '
			'performance of Daniel Auber and Eugène Scribe\'s three-act comic opera "Haydée, czyli Tajemnica" '
			'on Saturday, 28 July 1849.'
		),
		categories=('Grand Theatre in Warsaw', 'Opera posters', 'Playbills of Poland'),
		author_override='Grand Theatre, Warsaw',
		date_override='1849-07-28',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=8,
		stem='Bilingual Polish-German exhibition poster for Heinrich Dessort Pleorama and Cyclorama (Kregobrazy) in Krakow, 1853 broadside (Polona 224657 V 7-5)',
		description_en=(
			'Bilingual Polish and German 1853 Kraków exhibition poster advertising Heinrich Dessort\'s second '
			'exhibition of panoramic circular paintings ("Kręgobrazy, Pleorama i Cyklorama" / "Rundgemälden, '
			'Pleorama u. Ciklorama").'
		),
		categories=('Posters of Poland', 'Kraków in the 19th century'),
		author_override='Anonymous printer (Kraków)',
		date_override='1853',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=9,
		stem='Rzad Narodowy (January Uprising Polish National Government) decree regarding the Saint Petersburg-Warsaw Railway, 21 June 1863 broadside (Polona DZS IA 4f Cim.)',
		description_en=(
			'Underground printed decree issued by the Polish National Government ("Rząd Narodowy") during the '
			'January Uprising on 21 June 1863 concerning operations along the Saint Petersburg–Warsaw Railway '
			'and the Landwarów–Kaunas branch line.'
		),
		categories=('January Uprising documents', '19th-century documents of Poland'),
		author_override='Rząd Narodowy (Polish National Government, 1863)',
		date_override='1863-06-21',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=10,
		stem='Bilingual Russian-Polish Grand Theatre (Wielki Teatr) Warsaw opera playbill for Charles Gounod Faust, 3 (15) September 1868 broadside (Polona DZS XIXA 6a)',
		description_en=(
			'Parallel Russian and Polish opera playbill of the Grand Theatre ("Большой Театръ" / "Wielki Teatr") '
			'in Warsaw announcing Charles Gounod\'s five-act opera "Faust" on 3 (15) September 1868.'
		),
		categories=('Grand Theatre in Warsaw', 'Opera posters', 'Playbills of Poland'),
		author_override='Grand Theatre, Warsaw',
		date_override='1868-09-15',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=11,
		stem='Walka olbrzymiego balona z slicznym krokodylem w powietrzu (Aerial hot-air balloon spectacle poster in Tarnow), 26 September 1869 broadside (Polona 224630 V d-6)',
		description_en=(
			'1869 Tarnów spectacle poster announcing pyrotechnician J. Hruby\'s open-air aerial balloon show '
			'"Walka olbrzymiego balona z ślicznym krokodylem w powietrzu" ("Battle of a giant balloon with a '
			'fine crocodile in the air") on 26 September 1869.'
		),
		categories=('Hot air balloons in Poland', 'Posters of Poland'),
		author_override='Anonymous printer (Tarnów)',
		date_override='1869-09-26',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=17,
		stem='Muzeum Naturalne i Etnograficzne (19th-century Krakow Natural History and Ethnographic exhibition poster), pre-1890 broadside (Polona 224657 V 7-2)',
		description_en=(
			'Bold typographic 19th-century Kraków exhibition poster advertising Adolf Erem\'s traveling '
			'"Muzeum Naturalne i Etnograficzne" (Natural History and Ethnographic Museum), open daily from 9 a.m. '
			'to evening, 1830–1890.'
		),
		categories=('Posters of Poland', 'Kraków in the 19th century'),
		author_override='Anonymous printer (Kraków)',
		date_override='1830–1890',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=18,
		stem='Fencing school of Achille Marie in Lviv (Lwow, szkola szermierki Achille Marie), 1863 archival group photograph (Polona F.3924-IVA)',
		description_en=(
			'1863 archival albumen group photograph of fencing master Achille Marie and pupils at his fencing '
			'school in Lviv ("Szkoła szermierki Achille Marie w r. 1863 we Lwowie"), with inscribed names on the mount.'
		),
		categories=('Fencing in the 19th century', 'Lviv in the 19th century'),
		author_override='Anonymous photographer (Lviv, 1863)',
		date_override='1863',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=19,
		stem='Forum of Pompeii (Pompeje, forum), ca. 1865 early albumen archival photograph (Polona F.80771-W)',
		description_en=(
			'Early albumen archival photograph showing the excavated colonnade and ruins of the Forum of Pompeii, '
			'Italy, ca. 1865.'
		),
		categories=('Pompeii in the 19th century', 'Pompeii'),
		author_override='Anonymous photographer (ca. 1865)',
		date_override='ca. 1865',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=21,
		stem='Great Bakery with volcanic millstones in Pompeii (Pompeje, wielka piekarnia), ca. 1865 early albumen archival photograph (Polona F.80768-W)',
		description_en=(
			'Early albumen archival photograph depicting the excavated Great Bakery with basalt grain mills and '
			'brick oven in Pompeii, Italy, ca. 1865.'
		),
		categories=('Pompeii in the 19th century', 'Bakeries in Pompeii'),
		author_override='Anonymous photographer (ca. 1865)',
		date_override='ca. 1865',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=22,
		stem='Frantisek Fridrich - South elevation of St. Vitus Cathedral at Prague Castle before neo-Gothic completion, ca. 1865 archival photograph (Polona F.80857-G)',
		description_en=(
			'Pioneer ca. 1865 albumen photograph by Czech photographer František Fridrich (1829–1892) showing '
			'the south elevation and Golden Gate of St. Vitus Cathedral at Prague Castle (Hradčany) prior to '
			'its late 19th-century neo-Gothic nave completion.'
		),
		categories=('František Fridrich', 'St. Vitus Cathedral'),
		author_override='František Fridrich (1829–1892)',
		date_override='ca. 1865',
	),
	CuratedBatch34Item(
		seq=24,
		stem='Jozef Kordysz - Main facade of St. Vladimir University (Red University Building) in Kyiv, ca. 1875 archival photograph (Polona F.22575-W)',
		description_en=(
			'Archival ca. 1875 albumen photograph of the Red University Building of Imperial St. Vladimir '
			'University (now Taras Shevchenko National University of Kyiv) by Józef Kordysz (1824–1896), '
			'official photographer of the university.'
		),
		categories=('Joseph Kordysch', 'Red University Building', 'Taras Shevchenko National University of Kyiv', 'Kyiv in the 19th century'),
		author_override='Józef Kordysz (1824–1896)',
		date_override='ca. 1875',
	),
	CuratedBatch34Item(
		seq=25,
		stem='Jozef Kordysz - St. Andrew Church in Kyiv viewed from Andriivska Hill, ca. 1875 archival photograph (Polona F.22576-W)',
		description_en=(
			'Archival ca. 1875 albumen photograph of Baroque St. Andrew\'s Church in Kyiv overlooking the slope '
			'above Podil, by Kyiv photographer Józef Kordysz (1824–1896).'
		),
		categories=('Joseph Kordysch', 'St. Andrew\'s Church, Kyiv', 'Kyiv in the 19th century'),
		author_override='Józef Kordysz (1824–1896)',
		date_override='ca. 1875',
	),
	CuratedBatch34Item(
		seq=26,
		stem='Jozef Kordysz - Podil district and Dnieper River embankment in Kyiv, ca. 1875 archival photograph (Polona F.22574-W)',
		description_en=(
			'Panoramic ca. 1875 albumen photograph showing the historic Podil quarter, river port, and Dnieper '
			'embankment in Kyiv, by Józef Kordysz (1824–1896).'
		),
		categories=('Joseph Kordysch', 'Kyiv in the 19th century'),
		author_override='Józef Kordysz (1824–1896)',
		date_override='ca. 1875',
	),
	CuratedBatch34Item(
		seq=28,
		stem='Rudolph Theodor Kuhn - St. Mary Church in Gdansk (Danzig, Die Ober-Pfarr-Kirche zu St. Marien), 1878 archival photograph (Polona F-916)',
		description_en=(
			'Large-format 1878 albumen archival photograph of St. Mary\'s Church in Gdańsk ("Danzig. Die '
			'Ober-Pfarr-Kirche zu St. Marien") across the historic rooftops by Gdańsk photographer Rudolph '
			'Theodor Kuhn (1842–1900).'
		),
		categories=('Gdańsk in the 19th century',),
		author_override='Rudolph Theodor Kuhn (1842–1900)',
		date_override='1878',
	),
	CuratedBatch34Item(
		seq=29,
		stem='Rudolph Theodor Kuhn - Artus Court and Neptune Fountain in Gdansk (Danzig, Borse und Neptun), 1879 archival photograph (Polona F-915)',
		description_en=(
			'Large-format 1879 albumen archival photograph of Artus Court and Neptune\'s Fountain on Long Market '
			'in Gdańsk ("Danzig. Börse und Neptun") by Gdańsk photographer Rudolph Theodor Kuhn (1842–1900).'
		),
		categories=('Artus Court in Gdańsk', 'Gdańsk in the 19th century'),
		author_override='Rudolph Theodor Kuhn (1842–1900)',
		date_override='1879',
	),
	CuratedBatch34Item(
		seq=30,
		stem='Karel Ferdinand Bellmann - Prague Astronomical Clock (Orloj) on the Old Town Hall, ca. 1880 archival photograph (Polona F.16238-II)',
		description_en=(
			'Detailed ca. 1880 albumen architectural photograph of the medieval Prague Astronomical Clock (Orloj) '
			'on Prague Old Town Hall by Czech photographer and publisher Karel Ferdinand Bellmann (1820–1893).'
		),
		categories=('Karel Ferdinand Bellmann', 'Prague Astronomical Clock'),
		author_override='Karel Ferdinand Bellmann (1820–1893)',
		date_override='ca. 1880',
	),
	CuratedBatch34Item(
		seq=31,
		stem='Frantisek Fridrich - Silver tomb of St. John of Nepomuk in St. Vitus Cathedral, Prague, ca. 1880 archival photograph (Polona F.27349-W)',
		description_en=(
			'Archival ca. 1880 albumen photograph of the Baroque silver tomb of Saint John of Nepomuk inside '
			'St. Vitus Cathedral in Prague by František Fridrich (1829–1892).'
		),
		categories=('František Fridrich', 'St. Vitus Cathedral', 'John of Nepomuk'),
		author_override='František Fridrich (1829–1892)',
		date_override='ca. 1880',
	),
	CuratedBatch34Item(
		seq=33,
		stem='Jozef Czechowicz - Panorama of Vilnius viewed from Pohulanka (Widok na Wilno z Pohulanki), 1879-1882 archival photograph published by E. Orzeszkowa (Polona F.27386-W)',
		description_en=(
			'Archival 1879–1882 albumen panorama of Vilnius viewed from Pohulanka ("Widok na Wilno z Pohulanki") '
			'by pioneer photographer Józef Czechowicz (1818–1888), issued by Eliza Orzeszkowa\'s Vilnius bookshop.'
		),
		categories=('Józef Czechowicz (photographer)', 'Vilnius in the 19th century'),
		author_override='Józef Czechowicz (1818–1888)',
		date_override='1879–1882',
	),
	CuratedBatch34Item(
		seq=34,
		stem='Panoramic view of the Seine River and seven bridges in Paris, 1882 archival albumen photograph (Polona F.80861-G)',
		description_en=(
			'Elevated 1882 albumen archival panorama of Paris overlooking the Seine River, Île de la Cité, and '
			'seven consecutive bridges across the historic riverfront.'
		),
		categories=('19th-century photographs of Paris',),
		author_override='Anonymous photographer (Paris, 1882)',
		date_override='1882',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=35,
		stem='Piazza San Marco in Venice (Hand-tinted moonlit Effetto di luna albumen photograph), ca. 1885 archival print (Polona F.17500-V)',
		description_en=(
			'Hand-tinted ca. 1885 Venetian albumen nocturne ("Effetto di luna") showing Piazza San Marco and the '
			'Procuratie arcades in Venice.'
		),
		categories=('Piazza San Marco', 'Venice in the 19th century'),
		author_override='Anonymous photographer (Venice, ca. 1885)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=36,
		stem='Riva degli Schiavoni and Doge Palace waterfront in Venice (Hand-tinted moonlit Effetto di luna albumen photograph), ca. 1885 archival print (Polona F.24998-V)',
		description_en=(
			'Hand-tinted ca. 1885 Venetian albumen nocturne ("Effetto di luna") depicting the Riva degli Schiavoni '
			'waterfront promenade and lagoon in Venice.'
		),
		categories=('Riva degli Schiavoni (Venice)', 'Venice in the 19th century'),
		author_override='Anonymous photographer (Venice, ca. 1885)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch34Item(
		seq=39,
		stem='Edward Trzemeski - Main building of Lviv Polytechnic (Politechnika Lwowska), 1890-1905 archival photograph (Polona F.62705-II)',
		description_en=(
			'Archival albumen architectural photograph of the Neo-Renaissance main building of Lviv Polytechnic '
			'(designed by Julian Zachariewicz) by Lviv studio photographer Edward Trzemeski (1843–1905), taken '
			'between 1890 and 1905.'
		),
		categories=('Edward Trzemeski', 'Lviv Polytechnic', 'Lviv in the 19th century'),
		author_override='Edward Trzemeski (1843–1905)',
		date_override='1890–1905',
	),
	CuratedBatch34Item(
		seq=42,
		stem='Wladyslaw Maleszewski - Piazza del Campidoglio and Palazzo Senatorio in Rome, 1895 cyanotype photograph (Polona F.81410-AFF.IV-17)',
		description_en=(
			'1895 Prussian-blue cyanotype photograph of Piazza del Campidoglio, the equestrian statue of Marcus '
			'Aurelius, and Palazzo Senatorio on the Capitoline Hill in Rome, by Polish photographer Władysław '
			'Maleszewski (1869–1941).'
		),
		categories=('Piazza del Campidoglio (Rome)', '19th-century photographs of Rome', 'Cyanotypes'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch34Item(
		seq=45,
		stem='Wladyslaw Maleszewski - Pyramid of Gaius Cestius and Porta San Paolo in Rome, 1895 cyanotype photograph (Polona F.81395-AFF.IV-17)',
		description_en=(
			'1895 cyanotype photograph of the ancient Roman Pyramid of Gaius Cestius beside the Aurelian Walls '
			'and Porta San Paolo in Rome, by Polish photographer Władysław Maleszewski (1869–1941).'
		),
		categories=('Pyramid of Caius Cestius (Rome)', '19th-century photographs of Rome', 'Cyanotypes'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch34Item(
		seq=46,
		stem='Wladyslaw Maleszewski - Ruins of the Roman Forum (Forum Romanum), 1895 cyanotype photograph (Polona F.81412-AFF.IV-17)',
		description_en=(
			'1895 cyanotype photograph of the archaeological ruins of the Roman Forum ("Forum Romanum") in Rome, '
			'by Polish photographer Władysław Maleszewski (1869–1941).'
		),
		categories=('Forum Romanum', '19th-century photographs of Rome', 'Cyanotypes'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load previously recorded Batch 34 upload receipts if present.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically persist Batch 34 upload receipts to disk.'''
	tmp = RECEIPTS_PATH.with_suffix('.tmp')
	tmp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	tmp.replace(RECEIPTS_PATH)


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 34 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH34_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH34_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH34_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=480)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH34_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 34,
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
			f'UPLOADED [{order:02d}/{len(BATCH34_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 34,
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
		print(f'BATCH 34 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

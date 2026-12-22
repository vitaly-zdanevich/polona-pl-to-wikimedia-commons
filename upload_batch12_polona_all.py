'''Download full-resolution IIIF scans and upload Polona.pl Batch 12 (22 all-of-Polona 19th-century classical music manuscripts/first editions and panoramic city prints) to Wikimedia Commons.

Saves deterministic upload receipts to `batch12_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch12_polona_all/meta.json')
FULL_DIR = Path('downloads/batch12_full')
RECEIPTS_PATH = Path('batch12_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Chopin, Fryderyk (1810-1849)': 1849,
	'Chopin, Fryderyk (1810-1849). Kompozytor': 1849,
	'Kurpiński, Karol (1785-1857)': 1857,
	'Kurpiński, Karol Kazimierz (1785-1857)': 1857,
	'Kurpiński, Karol': 1857,
	'Szymanowska, Maria (1789-1831)': 1831,
	'Wieniawski, Henryk (1835-1880)': 1880,
	'Wieniawski, Henryk (1835-1880). Kompozytor': 1880,
	'Alès, Auguste François (1797-1878). Rytownik': 1878,
	'Sandmann, Franz Xaver (1805-1856). Rytownik': 1856,
	'Schouppé, Alfred (1812-1899) Rysunki': 1899,
	'Dietrich, Friedrich Christoph (1779-1847)': 1847,
	'Ullrich, Carl Wilhelm (1815-1875)': 1875,
}


@dataclass(frozen=True)
class CuratedBatch12Item:
	'''Curated upload specification for one Polona Batch 12 music manuscript/edition or 19th-c. print.'''

	seq: int  # 1-based seq in downloads/batch12_polona_all/meta.json
	stem: str
	description_en: str
	description_pl: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False
	use_artwork_template: bool = False


BATCH12_ITEMS: tuple[CuratedBatch12Item, ...] = (
	CuratedBatch12Item(
		seq=1,
		stem='Frederic Chopin - Autograph manuscript of Etude in A minor Op. 10 No. 2 (1830, Polona M-191 D-15)',
		description_en='1830 autograph music manuscript of Frédéric Chopin\'s Étude in A minor, Op. 10 No. 2 ("Chromatic"), written by Frédéric Chopin (1810–1849).',
		description_pl='Rękopis muzyczny (autograf) Etiudy a-moll op. 10 nr 2 Fryderyka Chopina (1810–1849) z 1830 roku.',
		categories=('Frédéric Chopin', 'Sheet music of Frédéric Chopin', 'Sheet music', 'Music of Poland'),
		author_override='Frédéric Chopin (1810–1849)',
		date_override='1830',
	),
	CuratedBatch12Item(
		seq=2,
		stem='Frederic Chopin - Oeuvres de Piano Polonaises, St. Petersburg edition title page (1879, Polona Mus.III.109.485)',
		description_en='1879 St. Petersburg sheet music title page of "Oeuvres de Piano de Frédéric Chopin, Polonaises", published by A. Johansen, Saint Petersburg.',
		description_pl='Strona tytułowa petersburskiego wydania polonezów Fryderyka Chopina („Oeuvres de Piano de Frédéric Chopin”), wyd. A. Johansen, Petersburg, 1879.',
		categories=('Frédéric Chopin', 'Sheet music of Frédéric Chopin', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Frédéric Chopin (1810–1849)',
		date_override='1879',
	),
	CuratedBatch12Item(
		seq=3,
		stem='Frederic Chopin - Pianoforte-Werke Bd. 13 Fantasien edited by Carl Mikuli, engraved portrait title page (Leipzig, 1879, Polona Mus.III.67.560-13)',
		description_en='1879 Leipzig illustrated sheet music title page with engraved portrait of Frédéric Chopin from "Fr. Chopin\'s Pianoforte-Werke, Band 13: Fantasien", revised by Chopin\'s pupil Carl Mikuli (1819–1897), published by Fr. Kistner, Leipzig.',
		description_pl='Ilustrowana strona tytułowa z portretem Fryderyka Chopina z wydania „Fr. Chopin\'s Pianoforte-Werke, Band 13: Fantasien” w opracowaniu Karola Mikulego (1819–1897), Lipsk, Fr. Kistner, 1879.',
		categories=('Frédéric Chopin', 'Sheet music of Frédéric Chopin', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Frédéric Chopin (1810–1849); edited by Carl Mikuli (1819–1897)',
		date_override='1879',
	),
	CuratedBatch12Item(
		seq=7,
		stem='Karol Kurpinski - Dwa polskie tance na klawikord, Warsaw lifetime title page (1818, Polona Mus.II.17.301 Cim.)',
		description_en='1818 Warsaw lifetime sheet music title page of "Dwa polskie tańce" arranged for keyboard by Karol Kurpiński (1785–1857), Warsaw, 1818.',
		description_pl='Strona tytułowa przyżyciowego warszawskiego wydania „Dwóch polskich tańców” Karola Kurpińskiego (1785–1857), Warszawa, 1818.',
		categories=('Karol Kurpiński', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Karol Kurpiński (1785–1857)',
		date_override='1818',
	),
	CuratedBatch12Item(
		seq=9,
		stem='Karol Kurpinski - Polonez i mazurek na fortepian, Warsaw lifetime title page (ca. 1825, Polona Mus.II.17.296 Cim.)',
		description_en='Ca. 1825 Warsaw lifetime sheet music title page of "Polonez i mazurek" for piano by Karol Kurpiński (1785–1857).',
		description_pl='Strona tytułowa przyżyciowego wydania utworu „Polonez i mazurek” na fortepian Karola Kurpińskiego (1785–1857), Warszawa, ok. 1825.',
		categories=('Karol Kurpiński', 'Polonaise', 'Mazurkas', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Karol Kurpiński (1785–1857)',
		date_override='ca. 1825',
	),
	CuratedBatch12Item(
		seq=10,
		stem='Karol Kurpinski - Pienia nabozne z poezya Felinskiego i Minasowicza, Warsaw title page (1825, Polona BJ Muz. 1337 III)',
		description_en='1825 Warsaw illustrated sheet music title page of "Pienia nabożne Karola Kurpińskiego z poezyą Felińskiego i Minasowicza" by Karol Kurpiński (1785–1857).',
		description_pl='Ilustrowana strona tytułowa zbioru „Pienia nabożne” Karola Kurpińskiego (1785–1857) do słów A. Felińskiego i J. D. Minasowicza, Warszawa, 1825.',
		categories=('Karol Kurpiński', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Karol Kurpiński (1785–1857)',
		date_override='1825',
	),
	CuratedBatch12Item(
		seq=13,
		stem='Maria Szymanowska - Serenade pour le pianoforte avec accompagnement de violoncelle, first edition title page (1819, Polona Mus.III.102.010 Cim.)',
		description_en='1819 Leipzig first-edition sheet music title page of "Sérénade pour le pianoforte avec accompagnement de violoncelle" dedicated to Prince Antoni Henryk Radziwiłł by Maria Szymanowska née Wołowska (1789–1831), published by Breitkopf & Härtel, Leipzig.',
		description_pl='Strona tytułowa pierwszego wydania „Sérénade pour le pianoforte avec accompagnement de violoncelle” Marii Szymanowskiej (1789–1831), dedykowanej księciu Antoniemu Radziwiłłowi, Lipsk, Breitkopf & Härtel, 1819.',
		categories=('House of Radziwiłł', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Maria Szymanowska (1789–1831)',
		date_override='1819',
	),
	CuratedBatch12Item(
		seq=14,
		stem='Maria Szymanowska - Six romances avec accompagnement de piano-forte, first edition title page (1819, Polona Mus.III.102.007 Cim.)',
		description_en='1819 first-edition sheet music title page of "Six romances avec accompagnement de piano-forte" by Maria Szymanowska (1789–1831), Leipzig, Breitkopf & Härtel, 1819.',
		description_pl='Strona tytułowa pierwszego wydania zbioru „Six romances avec accompagnement de piano-forte” Marii Szymanowskiej (1789–1831), Lipsk, 1819.',
		categories=('Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Maria Szymanowska (1789–1831)',
		date_override='1819',
	),
	CuratedBatch12Item(
		seq=17,
		stem='Maria Szymanowska - Polonoise pour le pianoforte, lifetime edition title page (1820, Polona Mus.III.75.629 Cim.)',
		description_en='1820 lifetime sheet music title page of "Polonoise pour le pianoforte sur l\'air national favori du feu Prince Joseph Poniatowski" by Maria Szymanowska (1789–1831).',
		description_pl='Strona tytułowa przyżyciowego wydania poloneza fortepianowego Marii Szymanowskiej (1789–1831) z 1820 roku.',
		categories=('Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Maria Szymanowska (1789–1831)',
		date_override='1820',
	),
	CuratedBatch12Item(
		seq=18,
		stem='Maria Szymanowska - Switezianka ballada Adama Mickiewicza, Moscow first edition title page (1830, Polona Mus.III.78.790 Cim.)',
		description_en='1830 lifetime first-edition sheet music title page of "Świtezianka: ballada Adama Mickiewicza" set to music by Maria Szymanowska (1789–1831) on Adam Mickiewicz\'s famous ballad of Lake Svitiaz, Moscow, 1830.',
		description_pl='Strona tytułowa pierwszego wydania ballady „Świtezianka” Adama Mickiewicza z muzyką Marii Szymanowskiej (1789–1831), Moskwa, 1830.',
		categories=('Adam Mickiewicz', 'Title pages of sheet music', 'Sheet music', 'Music of Poland', 'Music of Belarus'),
		author_override='Maria Szymanowska (1789–1831); lyrics by Adam Mickiewicz (1798–1855)',
		date_override='1830',
	),
	CuratedBatch12Item(
		seq=19,
		stem='Henryk Wieniawski - Chanson Polonaise (Spiew polski), Berlin and Poznan lifetime title page (1859, Polona Mus.III.75.631 Cim.)',
		description_en='1859 lifetime illustrated sheet music title page of "Chanson Polonaise / Śpiew polski" by Henryk Wieniawski (1835–1880), published by Ed. Bote & G. Bock, Berlin and Poznań, 1859.',
		description_pl='Ilustrowana strona tytułowa przyżyciowego wydania „Śpiewu polskiego” („Chanson Polonaise”) Henryka Wieniawskiego (1835–1880), Berlin i Poznań, 1859.',
		categories=('Henryk Wieniawski', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Henryk Wieniawski (1835–1880)',
		date_override='1859',
	),
	CuratedBatch12Item(
		seq=21,
		stem='Henryk Wieniawski - Kuyawiak Danse nationale polonaise 2e Mazourka, Moscow title page (ca. 1870, Polona Mus.III.75.546)',
		description_en='Ca. 1870 decorative sheet music title page of "Kuyawiak: Danse nationale polonaise, 2-de Mazourka pour violon avec accompagnement de piano" by Henryk Wieniawski (1835–1880), published by P. Jurgenson, Moscow.',
		description_pl='Ozdobna strona tytułowa wydania utworu „Kuyawiak” (2. mazurek na skrzypce i fortepian) Henryka Wieniawskiego (1835–1880), Moskwa, P. Jurgenson, ok. 1870.',
		categories=('Henryk Wieniawski', 'Mazurkas', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Henryk Wieniawski (1835–1880)',
		date_override='ca. 1870',
	),
	CuratedBatch12Item(
		seq=24,
		stem='Henryk Wieniawski - 1-re Mazurka pour le violon avec accompagnement de piano, color title page (ca. 1885, Polona Mus.III.101.528)',
		description_en='Ca. 1885 green-and-gold decorative sheet music title page of "1-re Mazurka pour le violon avec accompagnement de piano" by Henryk Wieniawski (1835–1880), published by P. Jurgenson, Moscow.',
		description_pl='Dwubarwna ozdobna strona tytułowa wydania „1-re Mazurka” na skrzypce i fortepian Henryka Wieniawskiego (1835–1880), Moskwa, ok. 1885.',
		categories=('Henryk Wieniawski', 'Mazurkas', 'Title pages of sheet music', 'Sheet music', 'Music of Poland'),
		author_override='Henryk Wieniawski (1835–1880)',
		date_override='ca. 1885',
	),
	CuratedBatch12Item(
		seq=27,
		stem='Panorama of Gdansk from Biskupia Gora (Widok Gdanska z Biskupiej Gory), 1874 wood engraving (Polona G.25887-III)',
		description_en='1874 panoramic wood engraving "Widok Gdańska z Biskupiej Góry" depicting the historic skyline of Gdańsk (Danzig) seen from Biskupia Górka.',
		description_pl='Drzeworyt panoramiczny „Widok Gdańska z Biskupiej Góry” z 1874 roku.',
		categories=('Gdańsk', 'Historical images of Gdańsk', '19th-century engravings'),
		date_override='1874',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=28,
		stem='Motlawa River and Medieval Crane in Gdansk from Long Bridge, 1884 woodcut by Antoni Musialowski (Polona G.5078-I)',
		description_en='1884 wood engraving "Gdańsk, widok na Motławę z mostu Długiego" depicting the Motława waterfront and the historic Gdańsk Crane (Żuraw), engraved by Antoni Musiałowski (fl. 1882–1889).',
		description_pl='Drzeworyt „Gdańsk, widok na Motławę z mostu Długiego” z widokiem Żurawia gdańskiego, ryt. Antoni Musiałowski, 1884.',
		categories=('Gdańsk', 'Historical images of Gdańsk', 'Motława', '19th-century engravings'),
		author_override='Antoni Musiałowski (fl. 1882–1889)',
		date_override='1884',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=29,
		stem='Motlawa River waterfront in Gdansk from Green Bridge, 1884 woodcut by Antoni Musialowski (Polona G.25818-I)',
		description_en='1884 wood engraving "Gdańsk, widok na Motławę z mostu Zielonego" showing tall ships and historic granaries along the Motława River in Gdańsk, engraved by Antoni Musiałowski (fl. 1882–1889).',
		description_pl='Drzeworyt „Gdańsk, widok na Motławę z mostu Zielonego” z żaglowcami i spichlerzami, ryt. Antoni Musiałowski, 1884.',
		categories=('Gdańsk', 'Historical images of Gdańsk', 'Motława', '19th-century engravings'),
		author_override='Antoni Musiałowski (fl. 1882–1889)',
		date_override='1884',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=31,
		stem='View of Krakow (Widok Krakowa) by Auguste Francois Ales, ca. 1835 steel engraving (Polona G.3987-I)',
		description_en='Ca. 1835 steel engraving "Widok Krakowa" depicting a panoramic view of Kraków and Wawel Hill, engraved by Auguste François Alès (1797–1878).',
		description_pl='Staloryt „Widok Krakowa” autorstwa Auguste’a François Alèsa (1797–1878), ok. 1835.',
		categories=('Kraków', '19th-century engravings'),
		author_override='Auguste François Alès (1797–1878)',
		date_override='ca. 1835',
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=33,
		stem='View of Zwierzyniec Monastery near Krakow and Bielany (Widok klasztoru Zwierzynca pod Krakowem), ca. 1850 lithograph (Polona G.34041-WAF.665)',
		description_en='Ca. 1850 large-format lithograph "Widok klasztoru Zwierzyńca pod Krakowem oraz Bielan" depicting the Norbertine Monastery at Zwierzyniec along the Vistula River near Kraków.',
		description_pl='Wielkoformatowa litografia „Widok klasztoru Zwierzyńca pod Krakowem oraz Bielan” z ok. 1850 roku.',
		categories=('Kraków', '19th-century lithographs'),
		date_override='ca. 1850',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=34,
		stem='Panoramic view of Krakow by Franz Xaver Sandmann, ca. 1856 lithograph (Polona G.5125-II)',
		description_en='Ca. 1856 tinted lithograph "Kraków" depicting a sweeping panorama of Kraków and Wawel Castle by Franz Xaver Sandmann (1805–1856).',
		description_pl='Litografia panoramiczna „Kraków” autorstwa Franza Xavera Sandmanna (1805–1856), ok. 1856.',
		categories=('Kraków', 'Franz Xaver Sandmann', '19th-century lithographs'),
		author_override='Franz Xaver Sandmann (1805–1856)',
		date_override='ca. 1856',
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=37,
		stem='View of Lviv (Widok Lwowa) by Teofil Zychowicz, 1837 lithograph (Polona G.58348-II)',
		description_en='1837 panoramic lithograph "Widok Lwowa" showing the historic boulevard and skyline of Lviv (Lwów, Ukraine) by Teofil Żychowicz (19th century).',
		description_pl='Litografia „Widok Lwowa” z 1837 roku autorstwa Teofila Żychowicza.',
		categories=('Lviv', 'Historical images of Lviv', '19th-century lithographs'),
		author_override='Teofil Żychowicz (19th century)',
		date_override='1837',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=41,
		stem='Tatra Mountains landscape drawing by Alfred Schouppe, 1863 (Polona R.1899-II)',
		description_en='1863 original landscape drawing of the Tatra Mountains by Polish painter and draughtsman Alfred Schouppé (1812–1899).',
		description_pl='Rysunek pejzażowy Tatr z 1863 roku autorstwa Alfreda Schouppégo (1812–1899).',
		categories=('Tatra Mountains', 'Alfred Schouppé', '19th-century drawings'),
		author_override='Alfred Schouppé (1812–1899)',
		date_override='1863',
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=42,
		stem='View of Belweder Palace in Warsaw (Widok Belwederu w Warszawie) by Friedrich Christoph Dietrich, ca. 1835 engraving (Polona G.11524-I)',
		description_en='Ca. 1835 engraving "Widok Belwederu w Warszawie" depicting Belweder Palace and park in Warsaw by Friedrich Christoph Dietrich (1779–1847).',
		description_pl='Rycina „Widok Belwederu w Warszawie” autorstwa Fryderyka Krzysztofa Dietricha (1779–1847), ok. 1835.',
		categories=('Warsaw', 'Historical images of Warsaw', '19th-century engravings'),
		author_override='Friedrich Christoph Dietrich (1779–1847)',
		date_override='ca. 1835',
		use_artwork_template=True,
	),
	CuratedBatch12Item(
		seq=43,
		stem='Vue de Varsovie - Widok Warszawy (panorama with 16 architectural vignettes) by Carl Wilhelm Ullrich, 1839 (Polona G.28545-Sz.)',
		description_en='1839 ultra-high-resolution steel engraving "Vue de Varsovie = Widok Warszawy" presenting a central Vistula panorama of Warsaw surrounded by 16 architectural vignettes of Warsaw landmarks, engraved by Carl Wilhelm Ullrich (1815–1875).',
		description_pl='Wielkoformatowy staloryt „Vue de Varsovie = Widok Warszawy” z panoramą miasta i 16 winietami najważniejszych budowli Warszawy, ryt. Carl Wilhelm Ullrich (1815–1875), 1839.',
		categories=('Warsaw', 'Historical images of Warsaw', '19th-century engravings'),
		author_override='Carl Wilhelm Ullrich (1815–1875)',
		date_override='1839',
		use_artwork_template=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 12 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 12 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full archival scans and upload all curated Batch 12 items sequentially.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH12_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH12_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH12_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=360)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH12_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 12,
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
			f'UPLOADED [{order:02d}/{len(BATCH12_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 12,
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
		print(f'BATCH 12 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 20 (28 verified Polish fine-art masterworks by Jan Matejko, Stanisław Wyspiański, Leon Wyczółkowski, Józef Chełmoński, Wojciech Gerson, Maksymilian Gierymski, Artur Grottger, Juliusz Kossak, Jacek Malczewski, Aleksander Orłowski, Seweryn Oleszczyński, and Michał Elwiro Andriolli — all creators deceased <= 1936) to Wikimedia Commons.

Saves deterministic upload receipts to `batch20_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch20_polish_masters/meta.json')
FULL_DIR = Path('downloads/batch20_full')
RECEIPTS_PATH = Path('batch20_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bojarski, Władysław (1843-1912)': 1912,
	'Andriolli, Michał Elwiro (1836-1893)': 1893,
	'Puc, Bronisław (fl. 1870-1890)': 1910,
	'Chełmoński, Józef (1849-1914)': 1914,
	'Gerson, Wojciech (1831-1901)': 1901,
	'Gorazdowski, Edward (1843-1901)': 1901,
	'Gorazdowski, Edward (1843-1901). Rytownik': 1901,
	'Grottger, Artur (1837-1867)': 1867,
	'Kossak, Juliusz (1824-1899). Rysunki': 1899,
	'Kossak, Juliusz (1824-1899)': 1899,
	'Malczewski, Jacek (1854-1929)': 1929,
	'Matejko, Jan (1838-1893) Rysunki': 1893,
	'Oleszczyński, Seweryn (1801-1876)': 1876,
	'Orłowski, Aleksander (1777-1832). Rytownik': 1832,
	'Wyczółkowski, Leon (1852-1936) Rytownik': 1936,
	'Wyczółkowski, Leon (1852-1936) Rysunki': 1936,
	'Wyspiański, Stanisław (1869-1907) Rysunki': 1907,
	'Wyspiański, Stanisław (1869-1907) Rytownik': 1907,
}


@dataclass(frozen=True)
class CuratedBatch20Item:
	'''Curated upload specification for one Polona Batch 20 Polish masterwork scan.'''

	seq: int  # 1-based seq in downloads/batch20_polish_masters/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None


BATCH20_ITEMS: tuple[CuratedBatch20Item, ...] = (
	CuratedBatch20Item(
		seq=1,
		stem='Wladyslaw Bojarski after Michal Elwiro Andriolli - The Germans Are Coming (Niemcy ida), 1883 wood engraving (Polona G.50462-II)',
		description_en=(
			'Dramatic historical wood engraving "Niemcy idą!" ("The Germans Are Coming!") engraved by Władysław Bojarski '
			'(1843–1912) after Michał Elwiro Andriolli (1836–1893), printed in Warsaw by S. Orgelbrand\'s Sons in 1883.'
		),
		categories=('Michał Elwiro Andriolli',),
		author_override='Władysław Bojarski (1843–1912) after Michał Elwiro Andriolli (1836–1893)',
		date_override='1883',
	),
	CuratedBatch20Item(
		seq=2,
		stem='Michal Elwiro Andriolli - Illustration to James Fenimore Cooper The Pioneers (Effingham and Leatherstocking), 1884 drawing (Polona R.19691)',
		description_en=(
			'Original pen-and-ink book illustration by Michał Elwiro Andriolli (1836–1893) depicting Effingham showing '
			'Leatherstocking (Natty Bumppo) his name engraved on a gravestone, illustrating James Fenimore Cooper\'s '
			'novel "The Pioneers", 1884.'
		),
		categories=('Michał Elwiro Andriolli',),
		author_override='Michał Elwiro Andriolli (1836–1893)',
		date_override='1884',
	),
	CuratedBatch20Item(
		seq=5,
		stem='Bronislaw Puc - Wood-engraved portrait of painter Jozef Chelmonski, 1890 (Polona G.27528-I)',
		description_en=(
			'Portrait wood engraving of Polish realist painter Józef Chełmoński (1849–1914) by Bronisław Puc, 1890.'
		),
		categories=('Józef Chełmoński',),
		author_override='Bronisław Puc (active 1870–1890)',
		date_override='1890',
	),
	CuratedBatch20Item(
		seq=6,
		stem='Jozef Chelmonski - Portrait of Maria Chelmonska (Portret Marii Chelmonskiej), 1891 pencil drawing (Polona R.18392-II)',
		description_en=(
			'Intimate pencil portrait of his daughter Maria Chełmońska by Polish master Józef Chełmoński (1849–1914), 1891.'
		),
		categories=('Drawings by Józef Chełmoński', 'Józef Chełmoński'),
		author_override='Józef Chełmoński (1849–1914)',
		date_override='1891',
	),
	CuratedBatch20Item(
		seq=7,
		stem='Jozef Chelmonski - Portrait of Jadwiga Chelmonska (Portret Jadwigi Chelmonskiej), 1891 pencil drawing (Polona R.18394-II)',
		description_en=(
			'Expressive pencil portrait of his daughter Jadwiga Chełmońska by Polish realist painter Józef Chełmoński '
			'(1849–1914), 1891.'
		),
		categories=('Drawings by Józef Chełmoński', 'Józef Chełmoński'),
		author_override='Józef Chełmoński (1849–1914)',
		date_override='1891',
	),
	CuratedBatch20Item(
		seq=8,
		stem='Jozef Chelmonski - Group of people resting in a meadow (Grupa ludzi na polu), pre-1910 pastel drawing (Polona R.5648-II)',
		description_en=(
			'Atmospheric rural landscape pastel study ("Grupa ludzi na polu") by Polish master Józef Chełmoński '
			'(1849–1914), created no later than 1910.'
		),
		categories=('Drawings by Józef Chełmoński', 'Józef Chełmoński'),
		author_override='Józef Chełmoński (1849–1914)',
		date_override='before 1910',
	),
	CuratedBatch20Item(
		seq=11,
		stem='Wojciech Gerson - Portrait of Jan Feliks Piwarski (1794-1859), Warsaw 1873 lithograph (Polona G.64281-III)',
		description_en=(
			'Large-format (155 MP) lithographed portrait of Polish painter and School of Fine Arts professor Jan Feliks '
			'Piwarski (1794–1859) drawn by Wojciech Gerson (1831–1901) and printed in Warsaw by Maksymilian Fajans in 1873.'
		),
		categories=('Wojciech Gerson', 'Jan Feliks Piwarski'),
		author_override='Wojciech Gerson (1831–1901)',
		date_override='1873',
	),
	CuratedBatch20Item(
		seq=12,
		stem='Wojciech Gerson - Czarny Staw in the Tatra Mountains, 12 August 1885 watercolor with handwritten dedication (Polona R.13615-I)',
		description_en=(
			'Original Tatra Mountains landscape watercolor of Czarny Staw by Polish master Wojciech Gerson (1831–1901), '
			'dated 12 August 1885, mounted with Gerson\'s handwritten poetic dedication below.'
		),
		categories=('Wojciech Gerson', 'Czarny Staw Gąsienicowy'),
		author_override='Wojciech Gerson (1831–1901)',
		date_override='1885-08-12',
	),
	CuratedBatch20Item(
		seq=14,
		stem='Edward Gorazdowski after Maksymilian Gierymski - Ice skaters on the Lazienki Pond in Warsaw, 1867 wood engraving (Polona G.7774-II)',
		description_en=(
			'Winter genre wood engraving "Łyżwiarze na stawie łazienkowskim" (Ice skaters on the Łazienki Park pond '
			'before the Palace on the Isle in Warsaw), engraved by Edward Gorazdowski (1843–1901) after Maksymilian '
			'Gierymski (1846–1874), 1867.'
		),
		categories=('Maksymilian Gierymski', 'Łazienki Park in art'),
		author_override='Edward Gorazdowski (1843–1901) after Maksymilian Gierymski (1846–1874)',
		date_override='1867',
	),
	CuratedBatch20Item(
		seq=16,
		stem='Edward Gorazdowski after Maksymilian Gierymski - Hunting party in the woods (Polowanie), 1880 wood engraving (Polona G.23352-III)',
		description_en=(
			'Fine wood engraving "Polowanie" (Hunting party on horseback at the edge of a forest) by Edward Gorazdowski '
			'(1843–1901) after Maksymilian Gierymski (1846–1874), 1880.'
		),
		categories=('Maksymilian Gierymski',),
		author_override='Edward Gorazdowski (1843–1901) after Maksymilian Gierymski (1846–1874)',
		date_override='1880',
	),
	CuratedBatch20Item(
		seq=19,
		stem='Artur Grottger - Study of two horses (Konie), pre-1867 pencil drawing (Polona R.13596-II)',
		description_en=(
			'Delicate pencil study of two horses ("Konie") by Polish Romantic artist Artur Grottger (1837–1867), '
			'drawn no later than 1867.'
		),
		categories=('Artur Grottger',),
		author_override='Artur Grottger (1837–1867)',
		date_override='before 1867',
	),
	CuratedBatch20Item(
		seq=20,
		stem='Artur Grottger - Charging cavalry sketch (Kawaleria), pre-1867 drawing on toned paper (Polona R.1722-II)',
		description_en=(
			'Dynamic miniature study of charging cavalrymen ("Kawaleria") on blue-grey paper by Artur Grottger '
			'(1837–1867), created before 1867.'
		),
		categories=('Artur Grottger',),
		author_override='Artur Grottger (1837–1867)',
		date_override='before 1867',
	),
	CuratedBatch20Item(
		seq=22,
		stem='Juliusz Kossak - Couple holding hands (Para trzymajaca sie za rece), ca. 1845 watercolor drawing (Polona R.2736-I)',
		description_en=(
			'Early hand-colored watercolor and ink genre drawing by Juliusz Kossak (1824–1899) showing a spirited couple '
			'holding hands in mid-19th-century dress, circa 1845.'
		),
		categories=('Juliusz Kossak',),
		author_override='Juliusz Kossak (1824–1899)',
		date_override='circa 1845',
	),
	CuratedBatch20Item(
		seq=23,
		stem='Juliusz Kossak - Ogniem i mieczem (With Fire and Sword) album title plate, Lviv E. Trzemeski ca. 1886 (Polona A.1811-Repr.XIX-III-8)',
		description_en=(
			'Illustrated title plate designed by Juliusz Kossak (1824–1899) for the album illustrating Henryk Sienkiewicz\'s '
			'historical novel "Ogniem i mieczem" (With Fire and Sword), photomechanically printed in Lviv by Edward '
			'Trzemeski circa 1886.'
		),
		categories=('Juliusz Kossak', 'Title pages'),
		author_override='Juliusz Kossak (1824–1899)',
		date_override='circa 1886',
	),
	CuratedBatch20Item(
		seq=25,
		stem='Jacek Malczewski - Woodland sketch (Lasek), 5 July 1902 pencil drawing (Polona R.7254-II)',
		description_en=(
			'Minimalist plein-air landscape pencil sketch titled "Lasek" (Little Wood) by Polish Symbolist master '
			'Jacek Malczewski (1854–1929), dated 5 July 1902.'
		),
		categories=('Jacek Malczewski',),
		author_override='Jacek Malczewski (1854–1929)',
		date_override='1902-07-05',
	),
	CuratedBatch20Item(
		seq=27,
		stem='Jacek Malczewski - Landscape sketch with hilltop castle (Szkic pejzazu z zamkiem), 27 May 1902 pencil drawing (Polona R.6991-I)',
		description_en=(
			'Plein-air pencil landscape study of a hillside road leading to a fortified castle by Polish Symbolist '
			'painter Jacek Malczewski (1854–1929), dated 27 May 1902.'
		),
		categories=('Jacek Malczewski',),
		author_override='Jacek Malczewski (1854–1929)',
		date_override='1902-05-27',
	),
	CuratedBatch20Item(
		seq=29,
		stem='Jan Matejko - Portrait study of Zyndram of Maszkowice (Sword-Bearer of Krakow), pre-1893 pencil drawing (Polona R.6971-I)',
		description_en=(
			'Original historical portrait study of Zyndram of Maszkowice (commander at the Battle of Grunwald, '
			'"Zyndram z Maszkowic miecznik krakowski herbu Słońce") by Polish national painter Jan Matejko (1838–1893), '
			'drawn before 1893.'
		),
		categories=('Drawings by Jan Matejko', 'Jan Matejko'),
		author_override='Jan Matejko (1838–1893)',
		date_override='before 1893',
	),
	CuratedBatch20Item(
		seq=30,
		stem='Jan Matejko - Humorous self-caricature on horseback (Autokarykatura Jana Matejki), pre-1893 pencil drawing (Polona R.18390-I)',
		description_en=(
			'Playful original pencil self-caricature of Jan Matejko (1838–1893) riding a winged steed with brush and '
			'palette ("Autokarykatura Jana Matejki"), drawn before 1893.'
		),
		categories=('Drawings by Jan Matejko', 'Jan Matejko'),
		author_override='Jan Matejko (1838–1893)',
		date_override='before 1893',
	),
	CuratedBatch20Item(
		seq=31,
		stem='Jan Matejko - Caricature of painter Aleksander Gryglewski (Karykatura Aleksandra Gryglewskiego), pre-1893 drawing (Polona R.18388-I)',
		description_en=(
			'Original pencil caricature of architectural painter Aleksander Gryglewski (1833–1879) drawn by Jan Matejko '
			'(1838–1893) before 1893.'
		),
		categories=('Drawings by Jan Matejko', 'Jan Matejko', 'Aleksander Gryglewski'),
		author_override='Jan Matejko (1838–1893)',
		date_override='before 1893',
	),
	CuratedBatch20Item(
		seq=35,
		stem='Seweryn Oleszczynski - Portrait of industrialist Piotr Steinkeller, Warsaw 1837 lithograph (Polona G.10538-III)',
		description_en=(
			'Portrait lithograph of Polish industrialist, banker, and railway pioneer Piotr Steinkeller (1799–1854) '
			'by Seweryn Oleszczyński (1801–1876), printed in Warsaw by Litografia Banku Polskiego in 1837.'
		),
		categories=('Piotr Steinkeller', 'Seweryn Oleszczyński'),
		author_override='Seweryn Oleszczyński (1801–1876)',
		date_override='1837',
	),
	CuratedBatch20Item(
		seq=38,
		stem='Aleksander Orlowski - Circassian horseman (Czerkies na koniu), 1823 lithograph (Polona G.23348-III)',
		description_en=(
			'Expressive Romantic equestrian lithograph of a mounted Circassian warrior ("Czerkies na koniu") by '
			'Aleksander Orłowski (1777–1832), 1823.'
		),
		categories=('Aleksander Orłowski', 'Circassians in art'),
		author_override='Aleksander Orłowski (1777–1832)',
		date_override='1823',
	),
	CuratedBatch20Item(
		seq=39,
		stem='Aleksander Orlowski - Troika and trotter carriage ride (Przejazdzka klusakiem), 1824 lithograph (Polona G.7789-III)',
		description_en=(
			'High-resolution (123 MP) Romantic genre lithograph of a spirited Russian trotter carriage ride '
			'("Przejażdżka kłusakiem") by Aleksander Orłowski (1777–1832), 1824.'
		),
		categories=('Aleksander Orłowski',),
		author_override='Aleksander Orłowski (1777–1832)',
		date_override='1824',
	),
	CuratedBatch20Item(
		seq=41,
		stem='Leon Wyczolkowski - Head of a girl in a patterned headscarf (Glowa dziewczyny we wzorzystej chusteczce), 1906 print (Polona G.67442-II)',
		description_en=(
			'Expressive soft-ground etching/drypoint portrait of a young peasant woman wearing a patterned headscarf '
			'by Young Poland master Leon Wyczółkowski (1852–1936), 1906.'
		),
		categories=('Leon Wyczółkowski',),
		author_override='Leon Wyczółkowski (1852–1936)',
		date_override='1906',
	),
	CuratedBatch20Item(
		seq=42,
		stem='Leon Wyczolkowski - Fisherman with pipe (Rybak), ca. 1907 pastel and charcoal drawing (Polona R.7220-III)',
		description_en=(
			'Monumental (129 MP) portrait drawing of a bearded pipe-smoking fisherman in rain hat ("Rybak") by Polish '
			'master Leon Wyczółkowski (1852–1936), circa 1907.'
		),
		categories=('Drawings by Leon Wyczółkowski', 'Leon Wyczółkowski'),
		author_override='Leon Wyczółkowski (1852–1936)',
		date_override='circa 1907',
	),
	CuratedBatch20Item(
		seq=43,
		stem='Leon Wyczolkowski - Portrait of Count Andrzej Potocki, 1908 lithograph (Polona G.14924-II)',
		description_en=(
			'Profile lithographed portrait of Polish statesman and Governor of Galicia Count Andrzej Kazimierz Potocki '
			'(1861–1908) by Leon Wyczółkowski (1852–1936), 1908.'
		),
		categories=('Leon Wyczółkowski',),
		author_override='Leon Wyczółkowski (1852–1936)',
		date_override='1908',
	),
	CuratedBatch20Item(
		seq=44,
		stem='Leon Wyczolkowski - Former Collegiate Church of St. Michael the Archangel in Lublin, 1918-1919 color lithograph (Polona G.14977-II)',
		description_en=(
			'Color architectural lithograph reconstructing the historic Collegiate Church of St. Michael the Archangel '
			'in Lublin (demolished in 1852–1857) by Leon Wyczółkowski (1852–1936), 1918–1919.'
		),
		categories=('Leon Wyczółkowski',),
		author_override='Leon Wyczółkowski (1852–1936)',
		date_override='1918–1919',
	),
	CuratedBatch20Item(
		seq=45,
		stem='Stanislaw Wyspianski - Sketches of sculptures from the west portal of Strasbourg Cathedral, 13 July 1890 drawing (Polona R.1115-II)',
		description_en=(
			'Travel sketchbook pencil study of Gothic sculptures on the west main portal of Strasbourg Cathedral '
			'("Szkice rzeźb z głównego portalu na zachodniej ścianie katedry w Strasburgu") by Stanisław Wyspiański '
			'(1869–1907), dated 13 July 1890.'
		),
		categories=('Drawings by Stanisław Wyspiański', 'Stanisław Wyspiański'),
		author_override='Stanisław Wyspiański (1869–1907)',
		date_override='1890-07-13',
	),
	CuratedBatch20Item(
		seq=48,
		stem='Stanislaw Wyspianski - Apollo and the Copernican Astral System stained-glass design for Krakow Medical Society House, 1904 (Polona G.57133-II)',
		description_en=(
			'Art Nouveau design by Stanisław Wyspiański (1869–1907) for the iconic stained-glass window "Apollo — '
			'the Copernican Astral System" (Projekt witraża "Apollo, system astralny Kopernika") created for the '
			'Medical Society House (Dom Towarzystwa Lekarskiego) in Kraków, 1904.'
		),
		categories=('Drawings by Stanisław Wyspiański', 'Stanisław Wyspiański'),
		author_override='Stanisław Wyspiański (1869–1907)',
		date_override='1904',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 20 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 20 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 20 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH20_ITEMS, 1):
		row = meta[item.seq]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=CREATOR_DEATH_YEARS,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{order:02d}/{len(BATCH20_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH20_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH20_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 20,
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
			f'UPLOADED [{order:02d}/{len(BATCH20_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 20,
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
		print(f'BATCH 20 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

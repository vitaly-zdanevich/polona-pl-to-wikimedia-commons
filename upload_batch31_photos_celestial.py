'''Download full-resolution IIIF scans and upload Polona.pl Batch 31 (26 pioneer 19th-century archival photographs by Fotografia Alinari, Karol Beyer, Ignacy Krieger, Walery Rzewuski, Giorgio Sommer, Awit Szubert, and Edward Trzemeski plus Leonhard Euler 1748 solar eclipse map, 1639 Henricus Hondius 177 MP double-hemisphere world map, 1689 Geographia Mosaica world map, and 1607-1759 Mercator/Blaeu/Hondius/Sanson/Cantelli maps of Livonia, Silesia, Moravia, Pomerania, and Poland) to Wikimedia Commons.

Saves deterministic upload receipts to `batch31_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch31_photos_celestial/meta.json')
FULL_DIR = Path('downloads/batch31_full')
RECEIPTS_PATH = Path('batch31_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Mercator, Gerard (1512-1594)': 1594,
	'Blaeu, Willem Jansz (1571-1638). Autor': 1638,
	'Blaeu, Willem Jansz (1571-1638)': 1638,
	'Cantelli, Giacomo (1643-1695)': 1695,
	'Beyer, Karol (1818-1877)': 1877,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Krieger, Ignacy (1820-1889) Fotografie': 1889,
	'Rzewuski, Walery (1837-1888). Fotografie': 1888,
	'Sommer, Giorgio (1834-1914)': 1914,
	'Szubert, Awit (1837-1919)': 1919,
	'Trzemeski, Edward (1843-1905)': 1905,
	'Hondius, Jodocus (1563-1612)': 1612,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Hondius, Henricus (1597-1651) Autor Wydawca': 1651,
}


@dataclass(frozen=True)
class CuratedBatch31Item:
	'''Curated upload specification for one Polona Batch 31 archival photograph or historic map.'''

	seq: int  # 1-based seq in downloads/batch31_photos_celestial/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH31_ITEMS: tuple[CuratedBatch31Item, ...] = (
	CuratedBatch31Item(
		seq=2,
		stem='Homann Heirs after Leonhard Euler - Die verfinsterte Erdkugel (Astronomical map of the 25 July 1748 annular solar eclipse across three hemispheres), Nuremberg ca. 1748 hand-colored map (Polona ZZK 703)',
		description_en=(
			'Scientific 18th-century hand-colored astronomical cartography plate "Die verfinsterte Erdkugel d. i. '
			'geographische Vorstellung der Sonnen- od. Erd-Finsternis den 25.ten Julii Ao. 1748" computed from '
			'Leonhard Euler\'s solar and lunar tables ("auf das Fundament der Eulerischen Sonnen und Monds Tafeln") '
			'and published by Homann Heirs in Nuremberg, 1747–1750.'
		),
		categories=('Solar eclipses in art', 'Leonhard Euler', 'Old maps of the world'),
		author_override='Homann Heirs (Nuremberg) after Leonhard Euler (1707–1783)',
		date_override='1747–1750',
		allow_anonymous_override=True,
	),
	CuratedBatch31Item(
		seq=6,
		stem='Gerardus Mercator and Jodocus Hondius - Livonia (Map of historical Livonia, Estonia and Latvia), Amsterdam 1613 copperplate map (Polona ZZK 9 370)',
		description_en=(
			'Early 17th-century copperplate map of Livonia (modern Latvia and Estonia) by Gerardus Mercator '
			'(1512–1594), published in Amsterdam by Jodocus Hondius, 1613.'
		),
		categories=('Old maps of Livonia', 'Gerardus Mercator'),
		author_override='Gerardus Mercator (1512–1594), published by Jodocus Hondius',
		date_override='1613',
	),
	CuratedBatch31Item(
		seq=7,
		stem='Willem Janszoon Blaeu - Livonia vulgo Lyefland (Map of Livonia with Baltic sailing ships), Amsterdam 1641 map (Polona ZZK 1 182)',
		description_en=(
			'Seventeenth-century Dutch atlas map "Livonia : vulgo Lyefland" by Willem Janszoon Blaeu (1571–1638), '
			'published in Amsterdam by Joan and Cornelis Blaeu, 1641.'
		),
		categories=('Old maps of Livonia',),
		author_override='Willem Janszoon Blaeu (1571–1638)',
		date_override='1641',
	),
	CuratedBatch31Item(
		seq=9,
		stem='Giacomo Cantelli da Vignola - Il Ducato di Silesia et il Marchesato di Moravia (Map of Silesia and Moravia), Rome Domenico de Rossi 1692 map (Polona ZZK 18 599)',
		description_en=(
			'Seventeenth-century Italian copperplate map "Il Ducato di Silesia et il Marchesato di Moravia" by '
			'Giacomo Cantelli da Vignola (1643–1695), published in Rome by Domenico de Rossi in 1692.'
		),
		categories=('Old maps of Silesia', 'Old maps of Moravia', 'Giacomo Cantelli da Vignola'),
		author_override='Giacomo Cantelli da Vignola (1643–1695)',
		date_override='1692',
	),
	CuratedBatch31Item(
		seq=12,
		stem='Fotografia Alinari - Florence Cathedral (Santa Maria del Fiore) and Giotto Campanile seen from Bargello tower, ca. 1870 albumen photograph (Polona F.12360-IV)',
		description_en=(
			'Large-format ca. 1870 archival albumen photograph by Fratelli Alinari (Florence) titled "Firenze, la '
			'cattedrale (vista dalla torre del palazzo del Podestà)" showing Brunelleschi\'s dome and Giotto\'s '
			'Campanile towering over Florence.'
		),
		categories=('Santa Maria del Fiore (Florence)', 'Fotografia Alinari'),
		author_override='Fratelli Alinari (Florence)',
		date_override='circa 1870',
		allow_anonymous_override=True,
	),
	CuratedBatch31Item(
		seq=13,
		stem='Fotografia Alinari - Piazza and Basilica of Santa Maria Novella in Florence, ca. 1870 albumen photograph (Polona F.12367-IV)',
		description_en=(
			'Large-format ca. 1870 archival albumen photograph by Fratelli Alinari (Florence) titled "Firenze, piazza '
			'e chiesa di S. Maria Novella" capturing Leon Battista Alberti\'s marble Renaissance facade, horse-drawn '
			'carriages, and marble obelisks on the piazza.'
		),
		categories=('Piazza Santa Maria Novella', 'Santa Maria Novella', 'Fotografia Alinari'),
		author_override='Fratelli Alinari (Florence)',
		date_override='circa 1870',
		allow_anonymous_override=True,
	),
	CuratedBatch31Item(
		seq=16,
		stem='Karol Beyer - Bruhl Palace in Warsaw (Palac Bryllowski), 1862 archival photograph (Polona F.115620-IV)',
		description_en=(
			'Historic 1862 archival photograph by pioneer Polish photographer Karol Beyer (1818–1877) documenting the '
			'courtyard and sculpted Baroque entrance gate of Brühl Palace in Warsaw (destroyed in December 1944).'
		),
		categories=('Brühl Palace in Warsaw', 'Karol Beyer'),
		author_override='Karol Beyer (1818–1877)',
		date_override='1862',
	),
	CuratedBatch31Item(
		seq=17,
		stem='Karol Beyer - Peasant boy from the vicinity of Wilanow playing a folk flute, pre-1866 archival photograph (Polona F.43337)',
		description_en=(
			'Early ethnographic archival albumen photograph by pioneer Polish photographer Karol Beyer (1818–1877) '
			'showing a young boy from the environs of Wilanów playing a wooden fujarka flute, taken before 1 April 1866.'
		),
		categories=('Karol Beyer',),
		author_override='Karol Beyer (1818–1877)',
		date_override='before 1 April 1866',
	),
	CuratedBatch31Item(
		seq=24,
		stem='Ignacy Krieger - Gothic arched interior of the Jagiellonian Library in Collegium Maius, Krakow ca. 1875 albumen photograph (Polona F.17818-AFF.III-42)',
		description_en=(
			'Architectural albumen photograph by Kraków master photographer Ignacy Krieger (1820–1889) showing the '
			'vaulted Gothic Obiedziński Hall of the Jagiellonian Library inside Collegium Maius in Kraków, circa 1875.'
		),
		categories=('Collegium Maius', 'Ignacy Krieger'),
		author_override='Ignacy Krieger (1820–1889)',
		date_override='circa 1875',
	),
	CuratedBatch31Item(
		seq=25,
		stem='Ignacy Krieger - Renaissance brass tomb slab of Stanislaw Borek in Wawel Cathedral, Krakow ca. 1880 albumen photograph (Polona F.19231-III)',
		description_en=(
			'Archival albumen photograph by Ignacy Krieger (1820–1889) documenting the Renaissance relief tomb slab '
			'of Canon Stanisław Borek inside Wawel Cathedral in Kraków, circa 1880.'
		),
		categories=('Wawel Cathedral', 'Ignacy Krieger'),
		author_override='Ignacy Krieger (1820–1889)',
		date_override='circa 1880',
	),
	CuratedBatch31Item(
		seq=26,
		stem='Ignacy Krieger - Neo-Gothic carved wooden confessional in the Dominican Church of the Holy Trinity in Krakow, ca. 1880 albumen photograph (Polona F.17816-AFF.III-42)',
		description_en=(
			'Architectural albumen photograph by Ignacy Krieger (1820–1889) depicting an ornate Neo-Gothic carved '
			'wooden confessional inside the Dominican Church in Kraków, circa 1880.'
		),
		categories=('Ignacy Krieger',),
		author_override='Ignacy Krieger (1820–1889)',
		date_override='circa 1880',
	),
	CuratedBatch31Item(
		seq=32,
		stem='Walery Rzewuski - Actress Antonina Hoffmann as Gulda in Jozef Korzeniowski drama Cyganie, Krakow 1868 studio photograph (Polona F.99947-W)',
		description_en=(
			'Theatrical carte-de-visite studio portrait by Kraków pioneer photographer Walery Rzewuski (1837–1888) '
			'depicting Polish stage actress Antonina Hoffmann (1842–1897) in costume as Gulda in Józef Korzeniowski\'s '
			'drama "Cyganie", 1868.'
		),
		categories=('Antonina Hoffmann', 'Walery Rzewuski'),
		author_override='Walery Rzewuski (1837–1888)',
		date_override='1868',
	),
	CuratedBatch31Item(
		seq=33,
		stem='Giorgio Sommer - Basilica of San Francesco di Paola and Piazza del Plebiscito in Naples, ca. 1865 albumen photograph (Polona F.80729-W)',
		description_en=(
			'Early 1860s archival albumen photograph by pioneer Naples photographer Giorgio Sommer (1834–1914) '
			'showing pedestrians and carriages before the neoclassical colonnade and dome of San Francesco di Paola '
			'in Naples, circa 1865.'
		),
		categories=('San Francesco di Paola (Naples)', 'Giorgio Sommer'),
		author_override='Giorgio Sommer (1834–1914)',
		date_override='circa 1865',
	),
	CuratedBatch31Item(
		seq=34,
		stem='Giorgio Sommer - Villa Reale (Villa Comunale) waterfront gardens in Naples, ca. 1865 albumen photograph (Polona F.80725-W)',
		description_en=(
			'Early 1860s archival albumen photograph by Giorgio Sommer (1834–1914) overlooking the Villa Reale '
			'(today Villa Comunale) seafront gardens and Chiaia promenade in Naples, circa 1865.'
		),
		categories=('Villa Comunale (Naples)', 'Giorgio Sommer'),
		author_override='Giorgio Sommer (1834–1914)',
		date_override='circa 1865',
	),
	CuratedBatch31Item(
		seq=35,
		stem='Giorgio Sommer - Mount Vesuvius Funicular Railway (Vesuvio ferrovia funicolare), Naples ca. 1880 albumen photograph (Polona F.73767-G)',
		description_en=(
			'Historic archival albumen photograph by Giorgio Sommer (1834–1914) titled "Vesuvio ferrovia funicolare" '
			'showing the lower station and steep cable track ascending the volcanic cone of Mount Vesuvius '
			'(opened in 1880 and immortalized by the Neapolitan song "Funiculì, Funiculà").'
		),
		categories=('Mount Vesuvius', 'Giorgio Sommer'),
		author_override='Giorgio Sommer (1834–1914)',
		date_override='circa 1880',
	),
	CuratedBatch31Item(
		seq=37,
		stem='Awit Szubert - Studio portrait of Polish poet and writer Lucjan Siemienski, Krakow ca. 1875 photograph (Polona F.2069)',
		description_en=(
			'Nineteenth-century oval studio portrait photograph of Polish Romantic poet, critic, and translator '
			'Lucjan Siemieński (1807–1877) by Kraków photographer Awit Szubert (1837–1919), circa 1875.'
		),
		categories=('Lucjan Siemieński', 'Awit Szubert'),
		author_override='Awit Szubert (1837–1919)',
		date_override='circa 1875',
	),
	CuratedBatch31Item(
		seq=39,
		stem='Edward Trzemeski - Pidhirtsi Castle (Zamek w Podhorcach) general exterior view, ca. 1880 archival photograph (Polona F.20300)',
		description_en=(
			'Archival 19th-century photograph by Lviv photographer Edward Trzemeski (1843–1905) documenting the '
			'intact Renaissance palazzo-in-fortezza exterior and terrace of Pidhirtsi Castle (Podhorce) in Lviv '
			'Oblast, Ukraine, circa 1880.'
		),
		categories=('Pidhirtsi Castle', 'Edward Trzemeski'),
		author_override='Edward Trzemeski (1843–1905)',
		date_override='circa 1880',
	),
	CuratedBatch31Item(
		seq=40,
		stem='Edward Trzemeski - Baroque entrance gate of Pidhirtsi Castle (Brama wjazdowa zamku w Podhorcach), ca. 1880 archival photograph (Polona F.12713)',
		description_en=(
			'Archival 19th-century photograph by Edward Trzemeski (1843–1905) depicting the sculpted stone Baroque '
			'entrance portal and bridge leading into Pidhirtsi Castle (Podhorce), Ukraine, circa 1880.'
		),
		categories=('Pidhirtsi Castle', 'Edward Trzemeski'),
		author_override='Edward Trzemeski (1843–1905)',
		date_override='circa 1880',
	),
	CuratedBatch31Item(
		seq=42,
		stem='Gerardus Mercator and Henricus Hondius - Marca Brandenburgensis et Pomerania, Amsterdam 1630 copperplate map (Polona ZZK 45 938)',
		description_en=(
			'Early 17th-century Dutch copperplate atlas map "Marca Brandenburgensis & Pomerania" by Gerardus '
			'Mercator (1512–1594), published in Amsterdam by Henricus Hondius in 1630.'
		),
		categories=('Old maps of Pomerania', 'Old maps of Brandenburg', 'Gerardus Mercator'),
		author_override='Gerardus Mercator (1512–1594), published by Henricus Hondius',
		date_override='1630',
	),
	CuratedBatch31Item(
		seq=44,
		stem='A Map of Pomerania and Brandenburg with the Frontiers of Poland, London 1759 Seven Years War map (Polona ZZK 23 574)',
		description_en=(
			'Eighteenth-century British Seven Years\' War copperplate map titled "A map of Pomerania and Brandenburg '
			'with the frontiers of Poland", published in London in 1759.'
		),
		categories=('Old maps of Pomerania', 'Old maps of Brandenburg', 'Old maps of Poland'),
		author_override='Unknown 18th-century British cartographer',
		date_override='1759',
		allow_anonymous_override=True,
	),
	CuratedBatch31Item(
		seq=45,
		stem='Jodocus Hondius - Polonia et Silesia (Hand-colored early 17th-century map of Poland and Silesia), Amsterdam 1607 map (Polona ZZK 16 289)',
		description_en=(
			'Early 17th-century hand-colored miniature atlas copperplate map "Polonia et Silesia" engraved and '
			'published by Jodocus Hondius (1563–1612) in Amsterdam, 1607.'
		),
		categories=('Old maps of Poland', 'Old maps of Silesia', 'Jodocus Hondius'),
		author_override='Jodocus Hondius (1563–1612)',
		date_override='1607',
	),
	CuratedBatch31Item(
		seq=46,
		stem='Willem Janszoon Blaeu - Polonia Regnum et Silesia Ducatus (Hand-colored map of the Kingdom of Poland and Duchy of Silesia), Amsterdam 1635 map (Polona ZZK 6 557)',
		description_en=(
			'Hand-colored Golden Age Dutch copperplate atlas map "Polonia Regnum, et Silesia Ducatus" by Willem '
			'Janszoon Blaeu (1571–1638), published in Amsterdam by Willem and Joan Blaeu in 1635.'
		),
		categories=('Old maps of Poland', 'Old maps of Silesia'),
		author_override='Willem Janszoon Blaeu (1571–1638)',
		date_override='1635',
	),
	CuratedBatch31Item(
		seq=48,
		stem='Richard Blome - A Mapp of the Estates of the Crowne of Poland (Poland, Lithuania, Prussia, Volhynia and Podolia), London 1669 hand-colored map (Polona ZZK 54 773 A)',
		description_en=(
			'Seventeenth-century English hand-colored copperplate map "A mapp of the estates of the Crowne of Poland" '
			'depicting Poland, Lithuania, Prussia, Red Ruthenia, Volhynia, and Podolia, printed in London for Richard '
			'Blome in 1669.'
		),
		categories=('Old maps of Poland',),
		author_override='Richard Blome (London)',
		date_override='1669',
		allow_anonymous_override=True,
	),
	CuratedBatch31Item(
		seq=50,
		stem='Nicolas Sanson and Nicolaes Visscher - Tabula nova totius Regni Poloniae (Poland, Lithuania, Prussia, Ukraine, Volhynia and Podolia), Amsterdam ca. 1700 hand-colored map (Polona ZZK 1 596)',
		description_en=(
			'Large hand-colored 17th-century map "Tabula nova totius Regni Poloniae : in quo sunt Ducatus et '
			'Provinciae Prussia, Cujavia, Mazovia, Russia Nigra, Ducatus Lithuania, Ukrania, Volhynia et Podolia" '
			'by French royal cartographer Nicolas Sanson (1600–1667), published in Amsterdam by Nicolaes Visscher, circa 1700.'
		),
		categories=('Old maps of Poland', 'Nicolas Sanson'),
		author_override='Nicolas Sanson (1600–1667), published by Nicolaes Visscher',
		date_override='circa 1700',
	),
	CuratedBatch31Item(
		seq=51,
		stem='Henricus Hondius - Orbis terrarum descriptio duobus planis hemisphaeriis comprehensa (Double-hemisphere world map with planets, seasons and city borders), Amsterdam 1639 map (Polona ZZK 10 755)',
		description_en=(
			'Monumental Golden Age Dutch double-hemisphere world map "Orbis terrarum descriptio duobus planis '
			'hemisphaeriis comprehensa" published by Henricus Hondius (1597–1651) in Amsterdam in 1639, framed by '
			'allegorical vignettes of the Seven Planets, Four Seasons, and world cities (177-megapixel archival scan).'
		),
		categories=('Old maps of the world',),
		author_override='Henricus Hondius (1597–1651)',
		date_override='1639',
	),
	CuratedBatch31Item(
		seq=52,
		stem='Gottfried Bartsch - Geographia Mosaica generalis (Hand-colored Baroque double-hemisphere world map with imperial eagle), Berlin 1689 map (Polona ZZK 13 465)',
		description_en=(
			'Rare 17th-century hand-colored Baroque double-hemisphere world map "Geographia Mosaica generalis cum '
			'novissima orbis terraquei facie" engraved and published by Gottfried Bartsch in Berlin, 1689.'
		),
		categories=('Old maps of the world',),
		author_override='Gottfried Bartsch (Berlin)',
		date_override='1689',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 31 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 31 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 31 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH31_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH31_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH31_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH31_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 31,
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
			f'UPLOADED [{order:02d}/{len(BATCH31_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 31,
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
		print(f'BATCH 31 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

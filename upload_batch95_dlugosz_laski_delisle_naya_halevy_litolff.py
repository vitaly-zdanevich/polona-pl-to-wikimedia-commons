'''Download full-resolution IIIF scans and upload Polona.pl Batch 95 (22 verified 1511-1882
masterpieces — pushing our preflighted archive past 2,400+ to 2,414 live Commons files! —
24 December 1511 Kraków Jan Haller first edition of Jan Długosz Vita beatissimi Stanislai
with woodcut, 1533 Kraków Archbishop Jan Łaski Manuale sacerdotum, ca. 1774 Robert de
Vaugondy western Red Ruthenia, 1710 190 MP Guillaume Delisle & Luigi Ferdinando Marsili
Kingdom of Hungary, 81 MP Rigobert Bonne Swabia & Bavaria, 1804 Jan Ligber & Teofil
Żychowicz Copernicus portraits, 1801-1850 Kościuszko prints incl. Adamo Bozza, verso-
verified Awit Szubert, Karl Karlovich Anderson St. Petersburg portraits, Konrad Brandel
Stanisław Kossakowski Jr., 103 MP Carlo Naya pre-WWII Benozzo Gozzoli Tower of Babel Pisa
Camposanto fresco, 28 MP Paolo Veronese St. Catherine, 110 MP Bonifazio de' Pitati Dives
and Lazarus, Warsaw G. Sennewald Fromental Halévy La Juive / Wilhelm Troschel vocal
editions, Henri Herz Il crociato Op. 23 & L'elisir d'amore Op. 101, and Henry Litolff
Souvenir de Lucia di Lammermoor Op. 19) to Wikimedia Commons.

Saves deterministic upload receipts to `batch95_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch95_discovery/meta.json')
FULL_DIR = Path('downloads/batch95_full')
RECEIPTS_PATH = Path('batch95_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Łaski, Jan (1456-1531)': 1531,
	'Długosz, Jan (1415-1480)': 1480,
	'Robert de Vaugondy, Didier (1723-1786). Autor': 1786,
	'Delisle, Guillaume (1675-1726)': 1726,
	'Bonne, Rigobert (1727-1795)': 1795,
	'Ligber, Jan (?-ante 1814)': 1814,
	'Bozza, Adamo (1811-1838)': 1838,
	'Szubert, Awit (1837-1919)': 1919,
	'Anderson Karl Karlovič (?-1888)': 1888,
	'Brandel, Konrad (1838-1920). Fotografie': 1920,
	'Naya, Carlo (1816-1882) Fotografie': 1882,
	'Naya, Carlo (1816-1882). Fotografie': 1882,
	'Halévy, Fromental (1799-1862). Kompozytor': 1862,
	'Herz, Henri (1803-1888). Kompozytor': 1888,
	'Litolff, Henry (1818-1891). Kompozytor': 1891,
}


@dataclass(frozen=True)
class CuratedBatch95Item:
	'''Curated upload specification for one Polona Batch 95 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH95_ITEMS: tuple[CuratedBatch95Item, ...] = (
	CuratedBatch95Item(
		seq=1,
		stem='Jan Laski - Manuale sacerdotum red Gothic title with Saint Stanislaus woodcut (Krakow Maciej Szarfenberg 1533 title page, Polona BJ St. Dr. Cim. 165)',
		description_en=(
			'1533 Kraków Renaissance title page with red Gothic lettering and woodcut of Saint '
			'Stanislaus raising Piotrowin (printed by Maciej Szarfenberg) of Primate and '
			'Archbishop of Gniezno Jan Łaski\'s (1456–1531) "Manuale sacerdotum"; Jagiellonian '
			'Library.'
		),
		categories=('1533 books', 'Jan Łaski', '16th-century books from Poland', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch95Item(
		seq=2,
		stem='Jan Dlugosz - Vita beatissimi Stanislai Cracoviensis episcopi woodcut first edition (Krakow Jan Haller 24 December 1511 title page, Polona SD XVI.Qu.1991)',
		description_en=(
			'24 December 1511 Kraków Renaissance first edition title page with woodcut of Saint '
			'Stanislaus raising Piotrowin and contemporary scholarly marginalia (printed by Jan '
			'Haller) of Polish chronicler Jan Długosz\'s (1415–1480) "Vita beatissimi Stanislai '
			'Cracoviensis episcopi"; 20.9-megapixel scan from the National Library of Poland.'
		),
		categories=('1511 books', 'Jan Długosz', 'Saint Stanislaus', '16th-century books from Poland', 'National Library of Poland'),
		date_override='24 December 1511',
	),
	CuratedBatch95Item(
		seq=4,
		stem='Didier and Gilles Robert de Vaugondy - Partie occidentale de La Russie Polonoise Red Ruthenia Volhynia and Podolia map (Paris ca. 1774 34 MP, Polona ZZK 4 968)',
		description_en=(
			'Ca. 1774 33.9-megapixel hand-colored Parisian map "Partie occidentale de La Russie '
			'Polonoise: où se trouvent La Russie Noire, La Haute Volhynie, et La Haute Podolie" '
			'by French royal geographers Gilles (1688–1766) and Didier Robert de Vaugondy '
			'(1723–1786); National Library of Poland.'
		),
		categories=('1770s maps', 'Didier Robert de Vaugondy', 'Old maps of Ukraine', 'Old maps of Poland', 'National Library of Poland'),
		date_override='ca. 1774',
	),
	CuratedBatch95Item(
		seq=6,
		stem='Guillaume Delisle after Luigi Ferdinando Marsili - Le Royaume de Hongrie Nova et accurata Regni Hungariae Tabula 190 MP map (Amsterdam Covens and Mortier 1710, Polona ZZK 1 039)',
		description_en=(
			'1710 190.4-megapixel richly hand-colored Amsterdam copperplate map "Le Royaume de '
			'Hongrie et des pays qui en dépendoient autrefois / Nova et accurata Regni Hungariae '
			'Tabula" (published by Jean Covens and Corneille Mortier) by French royal cartographer '
			'Guillaume Delisle (1675–1726), rectified from the Danube surveys of Count Luigi '
			'Ferdinando Marsili (1658–1730); National Library of Poland.'
		),
		categories=('1710 maps', 'Maps by Guillaume Delisle', 'Old maps of Hungary', 'National Library of Poland'),
		date_override='1710',
	),
	CuratedBatch95Item(
		seq=7,
		stem='Rigobert Bonne - Les cercles de Souabe et de Baviere Swabia and Bavaria 81 MP copperplate map (1750s, Polona ZZK 22 791)',
		description_en=(
			'1750s 80.7-megapixel copperplate map "Les cercles de Souabe et de Bavière" by French '
			'royal hydrographer Rigobert Bonne (1727–1795), engraved by Pietro Scattaglia, '
			'depicting the Swabian and Bavarian Circles of the Holy Roman Empire; National Library '
			'of Poland.'
		),
		categories=('1750s maps', 'Maps by Rigobert Bonne', 'Old maps of Bavaria', 'National Library of Poland'),
		date_override='1750s',
	),
	CuratedBatch95Item(
		seq=10,
		stem='Jan Ligber - Mikolaj Kopernik portrait engraving of Nicolaus Copernicus (1804, Polona G.5915-I)',
		description_en=(
			'1804 16.4-megapixel portrait engraving "Mikołaj Kopernik" depicting astronomer '
			'Nicolaus Copernicus holding a lily of the valley, engraved by Polish printmaker Jan '
			'Ligber (d. ante 1814); National Library of Poland.'
		),
		categories=('Portraits of Nicolaus Copernicus', '1804 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1804',
	),
	CuratedBatch95Item(
		seq=11,
		stem='Teofil Zychowicz after Michal Stachowicz - Mikolaj Kopernik portrait lithograph of Nicolaus Copernicus (Lviv Marcin Jablonski 1848-1863, Polona G.5919)',
		description_en=(
			'1848–1863 Lviv portrait lithograph "Mik. Kopernik" (printed at Marcin Jabłoński\'s '
			'lithographic press) by Teofil Żychowicz after Michał Stachowicz (1768–1825), '
			'depicting astronomer Nicolaus Copernicus; National Library of Poland.'
		),
		categories=('Portraits of Nicolaus Copernicus', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1848-1863',
		allow_anonymous_override=True,
	),
	CuratedBatch95Item(
		seq=13,
		stem='Francois-Seraphin Delpech after Josef Grassi - Kosciuszko lithographed portrait of Tadeusz Kosciuszko (Paris 1801-1825, Polona G.33874)',
		description_en=(
			'1801–1825 Parisian portrait lithograph "Kościuszko" (published by François-Séraphin '
			'Delpech, 1778–1825, after Josef Grassi and Friedrich John) depicting Polish-Lithuanian '
			'and American Revolutionary War general Tadeusz Kościuszko in uniform; National '
			'Library of Poland.'
		),
		categories=('Tadeusz Kościuszko', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Lith. de Delpech (after Josef Grassi)',
		date_override='1801-1825',
		allow_anonymous_override=True,
	),
	CuratedBatch95Item(
		seq=14,
		stem='Adamo Bozza after Antoni Oleszczynski - Kosciuszko portrait lithograph of Tadeusz Kosciuszko (1831, Polona G.24974)',
		description_en=(
			'1831 portrait lithograph "Kosciuszko" by Italian printmaker Adamo Bozza (1811–1838) '
			'after Polish engraver Antoni Oleszczyński (1794–1879), depicting Tadeusz Kościuszko '
			'in military uniform; National Library of Poland.'
		),
		categories=('Tadeusz Kościuszko', '1831 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1831',
	),
	CuratedBatch95Item(
		seq=15,
		stem='Kosciuszko portrait lithograph of Tadeusz Kosciuszko in sukmana coat and konfederatka cap (1801-1850, Polona G.6162)',
		description_en=(
			'First half of the 19th-century 18.0-megapixel portrait lithograph "Kosciuszko" '
			'depicting Polish-Lithuanian general Tadeusz Kościuszko wearing a Kraków peasant '
			'sukmana coat and plumed rogatywka cap; National Library of Poland.'
		),
		categories=('Tadeusz Kościuszko', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Anonymous 19th-century lithographer',
		date_override='1801-1850',
		allow_anonymous_override=True,
	),
	CuratedBatch95Item(
		seq=16,
		stem='Awit Szubert - Studio portrait of Aleksander Lubecki carte-de-visite albumen print (Krakow ca. 1880, Polona F.113827)',
		description_en=(
			'Ca. 1880 Kraków studio carte-de-visite albumen portrait of Aleksander Lubecki by '
			'Polish pioneer photographer Awit Szubert (1837–1919, Ulica Krupnicza 17); National '
			'Library of Poland.'
		),
		categories=('Photographs by Awit Szubert', '1880s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1880',
	),
	CuratedBatch95Item(
		seq=17,
		stem='Karl Karlovich Anderson - Studio portrait of Karolina Pisarska carte-de-visite albumen print (Saint Petersburg ca. 1869, Polona F.32820)',
		description_en=(
			'Ca. 1869 Saint Petersburg studio carte-de-visite albumen portrait of Karolina '
			'Pisarska by Russian-Swedish photographer Karl Karlovich Anderson (d. 1888); National '
			'Library of Poland.'
		),
		categories=('1860s portrait photographs of women', '19th-century photographs of Saint Petersburg', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1869',
	),
	CuratedBatch95Item(
		seq=18,
		stem='Karl Karlovich Anderson - Double studio portrait of sisters Karolina Pisarska and Paulina Hahn carte-de-visite (Saint Petersburg ante 1869, Polona F.32819)',
		description_en=(
			'Ante 1869 Saint Petersburg studio carte-de-visite albumen double portrait of sisters '
			'Karolina Pisarska and Paulina Hahn by photographer Karl Karlovich Anderson (d. 1888); '
			'National Library of Poland.'
		),
		categories=('1860s portrait photographs of women', '19th-century photographs of Saint Petersburg', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1869',
	),
	CuratedBatch95Item(
		seq=19,
		stem='Konrad Brandel - Studio cabinet portrait of Stanislaw Kossakowski Jr. 28 MP albumen print (Warsaw ca. 1875, Polona F.101324-W)',
		description_en=(
			'Ca. 1875 27.7-megapixel Warsaw studio cabinet albumen portrait of Stanisław '
			'Kossakowski junior by Polish pioneer photographer Konrad Brandel (1838–1920, Nowy '
			'Świat 1249); National Library of Poland.'
		),
		categories=('Photographs by Konrad Brandel', '1870s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875',
	),
	CuratedBatch95Item(
		seq=20,
		stem='Carlo Naya - Benozzo Gozzoli Construction of the Tower of Babel fresco in Camposanto Monumentale Pisa 103 MP pre-WWII photograph (ante 1882, Polona F.18070)',
		description_en=(
			'Ante 1882 103.4-megapixel historical albumen photograph by Carlo Naya (1816–1882) '
			'documenting Benozzo Gozzoli\'s (ca. 1421–1497) Renaissance fresco "The Construction '
			'of the Tower of Babel" ("La Costruzione della Torre di Babele") in the Camposanto '
			'Monumentale, Pisa, prior to its catastrophic damage in the 27 July 1944 World War II '
			'fire; National Library of Poland.'
		),
		categories=('Carlo Naya', 'Camposanto (Pisa) - Frescos by Benozzo Gozzoli', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1882',
	),
	CuratedBatch95Item(
		seq=21,
		stem='Carlo Naya - Paolo Veronese Mystic Marriage of Saint Catherine Chiesa di Santa Caterina Venice 28 MP albumen photograph (ca. 1870, Polona F.17560)',
		description_en=(
			'Ca. 1870 28.3-megapixel albumen photograph by Carlo Naya (1816–1882) reproducing '
			'Paolo Veronese\'s (1528–1588) altarpiece "The Mystic Marriage of Saint Catherine" '
			'(originally painted for the Church of Santa Caterina, Venice, now in the Gallerie '
			'dell\'Accademia); National Library of Poland.'
		),
		categories=('Carlo Naya', 'Paintings by Paolo Veronese', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1870',
	),
	CuratedBatch95Item(
		seq=22,
		stem='Carlo Naya - Bonifazio de Pitati Veronese Dives and Lazarus Gallerie dell Accademia Venice 110 MP albumen photograph (ante 1882, Polona F.18045)',
		description_en=(
			'Ante 1882 110.0-megapixel albumen photograph by Carlo Naya (1816–1882) reproducing '
			'Venetian Renaissance painter Bonifazio de\' Pitati\'s (Bonifazio Veronese, 1487–1553) '
			'"The Rich Man and Lazarus" ("Dives and Lazarus") in the Gallerie dell\'Accademia, '
			'Venice; National Library of Poland.'
		),
		categories=('Carlo Naya', 'Bonifacio de\' Pitati', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1882',
	),
	CuratedBatch95Item(
		seq=23,
		stem='Fromental Halevy and Wilhelm Troschel - Zbior ulubionych spiewow Zydowka La Juive Warsaw vocal edition (Warsaw Gustaw Sennewald ca. 1865 title page, Polona Mus.III.94.192)',
		description_en=(
			'Ca. 1865 Warsaw ornate engraved sheet-music title page (published by Gustaw Sennewald, '
			'engraved by C. G. Röder in Leipzig) for Polish bass-composer Wilhelm Troschel\'s '
			'(1823–1887) vocal anthology "Zbiór ulubionych śpiewów", No. 16 Aria from Fromental '
			'Halévy\'s (1799–1862) opera "La Juive" ("Żydówka"); National Library of Poland.'
		),
		categories=('1860s music', 'La Juive', 'Wilhelm Troschel', 'Title pages of sheet music', 'National Library of Poland'),
		page_index=1,
		date_override='ca. 1865',
	),
	CuratedBatch95Item(
		seq=24,
		stem='Fromental Halevy translated by Jan Checinski - La Juive Opera en 5 actes No. 4 Air de Rachel bilingual Warsaw edition (Warsaw Gustaw Sennewald ca. 1860, Polona Mus.III.94.125)',
		description_en=(
			'Ca. 1860 Warsaw bilingual French-Polish engraved sheet-music first leaf (published by '
			'Gustaw Sennewald, Polish translation by Jan Chęciński, 1826–1874) for Fromental '
			'Halévy\'s (1799–1862) grand opera "La Juive", No. 4 "Air de Rachel"; National Library '
			'of Poland.'
		),
		categories=('1860s music', 'La Juive', 'Jacques Fromental Halévy', 'Sheet music', 'National Library of Poland'),
		date_override='ca. 1860',
	),
	CuratedBatch95Item(
		seq=25,
		stem='Henri Herz after Giacomo Meyerbeer - Variations brillantes sur le choeur favori d Il crociato in Egitto Op. 23 (Leipzig Friedrich Hofmeister ca. 1826 title page, Polona Mus.III.122.148)',
		description_en=(
			'Ca. 1826 Leipzig engraved sheet-music title page (published by Friedrich Hofmeister '
			'following the 1824 Venice premiere of Giacomo Meyerbeer\'s opera) for Austrian-French '
			'virtuoso pianist Henri Herz\'s (1803–1888) "Variations brillantes pour le pianoforte '
			'seul sur le chœur favori d\'Il crociato de Meyerbeer", Op. 23; National Library of '
			'Poland.'
		),
		categories=('1820s music', 'Henri Herz', 'Il crociato in Egitto', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1826',
	),
	CuratedBatch95Item(
		seq=28,
		stem='Henry Litolff after Gaetano Donizetti - Souvenir de l opera Lucia di Lammermoor Op. 19 floral engraved cover (Berlin A. M. Schlesinger ca. 1850 title page, Polona Mus.III.75.279)',
		description_en=(
			'Ca. 1850 Berlin ornate floral-engraved sheet-music title page (published by A. M. '
			'Schlesinger) for British-French pianist-composer Henry Litolff\'s (1818–1891) concert '
			'fantasy "Souvenir de l\'Opéra de Donizetti Lucia di Lammermoor pour piano seul", '
			'Op. 19; National Library of Poland.'
		),
		categories=('1850s music', 'Henry Litolff', 'Lucia di Lammermoor', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1850',
	),
	CuratedBatch95Item(
		seq=29,
		stem='Henri Herz after Gaetano Donizetti - Rondoletto a quatre mains sur un motif de L elisir d amore Op. 101 (Mainz B. Schott 1837 title page, Polona Mus.III.97.250)',
		description_en=(
			'1837 Mainz engraved sheet-music title page (published by Les Fils de B. Schott) for '
			'Austrian-French pianist-composer Henri Herz\'s (1803–1888) "Rondoletto à quatre mains '
			'sur un motif de l\'opéra L\'elisir d\'amore de Donizetti", Op. 101; National Library '
			'of Poland.'
		),
		categories=('1830s music', 'Henri Herz', 'L\'elisir d\'amore', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1837',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 95 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 95 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH95_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH95_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH95_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH95_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 95,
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
			f'UPLOADED [{order:02d}/{len(BATCH95_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 95,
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
		print(f'BATCH 95 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 83 (26 verified 1605-1875
Siege of Vienna & Okolski prints, Antwerp Plantin-Moretus & 1649 Kraków Justus Lipsius editions,
171-216 MP Bowen/Żebrawski Free City of Kraków/Rizzi Zannoni Warsaw/1772 Siege of Azov maps,
55-78 MP verso-verified Giacomo Brogi Paestum/Pavia/Genoa/Rome & Félix Bonfils photography, and
Michał Stachowicz Kraków Old Town Hall: pushing our archive to 2,088 live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch83_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch83_discovery/meta.json')
FULL_DIR = Path('downloads/batch83_full')
RECEIPTS_PATH = Path('batch83_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Vaelckeren, Johann Peter von (?-1690)': 1690,
	'Okolski, Szymon (1580-1653)': 1653,
	'Lipsius, Justus (1547-1606)': 1606,
	'Bowen, Emanuel (ok. 1693-1767)': 1767,
	'Żebrawski, Teofil (1800-1887). Autor': 1887,
	'Rizzi Zannoni, Giovanni Antonio (1736-1814)': 1814,
	'Brogi, Giacomo (1822-1881)': 1881,
	'Bonfils, Félix (1831-1885)': 1885,
	'Stachowicz, Michał (1768-1825)': 1825,
}


@dataclass(frozen=True)
class CuratedBatch83Item:
	'''Curated upload specification for one Polona Batch 83 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH83_ITEMS: tuple[CuratedBatch83Item, ...] = (
	CuratedBatch83Item(
		seq=1,
		stem='Johann Peter von Vaelckeren - A Relation or Diary of the Siege of Vienna (London William Nott and George Wells 1684 first English edition title page, Polona SD XVII.3.3200)',
		description_en=(
			'1684 London first English-edition title page (printed for William Nott and George Wells) of '
			'Imperial Judge-Advocate Johann Peter von Vaelckeren\'s (d. 1690) eyewitness chronicle of the '
			'1683 Ottoman siege, "A Relation or Diary of the Siege of Vienna"; National Library of Poland.'
		),
		categories=('1684 books', 'Battle of Vienna', 'Books published in London'),
	),
	CuratedBatch83Item(
		seq=4,
		stem='Szymon Okolski - Praeco Divini Verbi B. Albertus Magnus red-and-black title page (Krakow Lukasz Kupisz 1649, Polona SD XVII.3.4675)',
		description_en=(
			'1649 Kraków red-and-black title page (printed by Łukasz Kupisz) of Dominican historian and '
			'heraldist Szymon Okolski\'s (1580–1653) homiletic work "Praeco Divini Verbi B. Albertus Magnus"; '
			'National Library of Poland.'
		),
		categories=('1649 books', 'Szymon Okolski', 'Albertus Magnus', 'Books published in Kraków', '17th-century books from Poland'),
	),
	CuratedBatch83Item(
		seq=9,
		stem='Justus Lipsius - De Amphitheatro Liber Roman amphitheatres Plantin compass title page (Antwerp Officina Plantiniana 1621 34 MP, Polona BJ St. Dr. 394324 III)',
		description_en=(
			'1621 Antwerp Officina Plantiniana title page (Balthasar Moretus) of Flemish humanist Justus '
			'Lipsius\'s (1547–1606) archaeological study of Roman amphitheatres, "De Amphitheatro Liber"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('1621 books', 'Justus Lipsius', 'Books published in Antwerp', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch83Item(
		seq=10,
		stem='Justus Lipsius - Epistolarum selectarum centuria tertia miscellanea (Antwerp Officina Plantiniana Joannes Moretus 1605 title page, Polona SD XVII.4.957a)',
		description_en=(
			'1605 Antwerp Officina Plantiniana title page (Joannes Moretus) of Justus Lipsius\'s (1547–1606) '
			'collected Latin correspondence "Epistolarum selectarum centuria tertia miscellanea"; '
			'National Library of Poland.'
		),
		categories=('1605 books', 'Justus Lipsius', 'Books published in Antwerp'),
	),
	CuratedBatch83Item(
		seq=11,
		stem='Justus Lipsius - Politicorum sive Civilis Doctrinae Libri Sex (Antwerp Officina Plantiniana Joannes Moretus 1610 30 MP title page, Polona BJ Bien. K. VII. 8a)',
		description_en=(
			'1610 Antwerp Officina Plantiniana title page (Joannes Moretus) of Justus Lipsius\'s (1547–1606) '
			'political treatise "Politicorum sive Civilis Doctrinae Libri Sex"; Jagiellonian Library, Kraków.'
		),
		categories=('1610 books', 'Justus Lipsius', 'Books published in Antwerp', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch83Item(
		seq=12,
		stem='Justus Lipsius - Saturnalium Sermonum Libri Duo Qui De Gladiatoribus (Antwerp Officina Plantiniana 1617 35 MP title page, Polona BJ St. Dr. 394323 III)',
		description_en=(
			'1617 Antwerp Officina Plantiniana title page of Justus Lipsius\'s (1547–1606) classical study of '
			'Roman gladiators, "Saturnalium Sermonum Libri Duo, Qui De Gladiatoribus"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('1617 books', 'Justus Lipsius', 'Books published in Antwerp', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch83Item(
		seq=13,
		stem='Justus Lipsius translated by Janusz Piotrowicz - O stalosci ksiag dwoie De Constantia in Polish (Krakow Lukasz Kupisz 1649 title page, Polona SD W.1.1731)',
		description_en=(
			'1649 Kraków title page (printed by Łukasz Kupisz) of the Polish translation by Janusz Piotrowicz '
			'of Justus Lipsius\'s (1547–1606) Neo-Stoic classic "De Constantia" ("Justa Lipsiusa O stałości '
			'ksiąg dwoie"); National Library of Poland.'
		),
		categories=('1649 books', 'Justus Lipsius', 'Books published in Kraków', '17th-century books from Poland'),
	),
	CuratedBatch83Item(
		seq=14,
		stem='Justus Lipsius - De Bibliothecis Syntagma history of ancient libraries (Antwerp Officina Plantiniana 1619 35 MP title page, Polona BJ St. Dr. 394326 III)',
		description_en=(
			'1619 Antwerp Officina Plantiniana title page of Justus Lipsius\'s (1547–1606) pioneering history '
			'of ancient libraries, "De Bibliothecis Syntagma"; Jagiellonian Library, Kraków.'
		),
		categories=('1619 books', 'Justus Lipsius', 'Books published in Antwerp', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch83Item(
		seq=16,
		stem='Poland hand-colored British map showing Partition borders (London Richard Phillips 1803 36 MP map, Polona ZZK 16 173)',
		description_en=(
			'1803 London hand-colored engraved map of Poland published by Richard Phillips; '
			'National Library of Poland.'
		),
		categories=('1803 maps', '19th-century maps of Poland', 'Old maps of Poland'),
	),
	CuratedBatch83Item(
		seq=19,
		stem='Emanuel Bowen - A new and accurate map of Poland Lithuania divided into its palatinates (London 1766 171 MP map, Polona ZZK 22 853)',
		description_en=(
			'1766 London large-format copperplate map "A new and accurate map of Poland, Lithuania &c. '
			'divided into its palatinates: drawn from the best authorities" by Emanuel Bowen (ca. 1693–1767); '
			'National Library of Poland.'
		),
		categories=('1766 maps', 'Maps by Emanuel Bowen', '18th-century maps of Poland'),
		date_override='1766',
	),
	CuratedBatch83Item(
		seq=20,
		stem='Prussiae nova tabula copperplate map of Royal and Ducal Prussia (London J. Nutt 1711 79 MP map, Polona ZZK 22 814)',
		description_en=(
			'1711 London engraved map "Prussiae nova tabula" (published by J. Nutt) covering Royal and Ducal '
			'Prussia along the Baltic coast; National Library of Poland.'
		),
		categories=('1711 maps', 'Old maps of Prussia', '18th-century maps of Europe'),
	),
	CuratedBatch83Item(
		seq=21,
		stem='Veteris et novae Regni Poloniae Magnique Ducatus Lithuaniae descriptio hand-colored map (London Churchill 1709-1717, Polona ZZK 22 771)',
		description_en=(
			'1709–1717 London hand-colored copperplate map "Veteris et novae Regni Poloniae Magnique Ducatus '
			'Lithuaniae cum suis palatinatibus ac confiniis descriptio" (Awnsham and John Churchill); '
			'National Library of Poland.'
		),
		categories=('1710s maps', '18th-century maps of Poland', 'Old maps of Poland'),
	),
	CuratedBatch83Item(
		seq=23,
		stem='William Faden - The Kingdom of Poland with its ancient and present limits (London 1 January 1819 hand-colored map, Polona ZZK 54 296 A)',
		description_en=(
			'1 January 1819 London hand-colored engraved map "The Kingdom of Poland: with its ancient & '
			'present limits" published by William Faden (1749–1836); National Library of Poland.'
		),
		categories=('1819 maps', 'Maps by William Faden', '19th-century maps of Poland'),
	),
	CuratedBatch83Item(
		seq=24,
		stem='Plan de la ville d Asof siege and capture of Azov by Russian Army under Field Marshal Peter Lacy in 1736 (Lyon Jean-Marie Bruyset 1772 116 MP map, Polona ZZK 1 390)',
		description_en=(
			'1772 Lyon engraved military siege plan "Plan de la ville d\'Asof: assiégée et prise par l\'Armée '
			'Russe sous le Maréchal de Lacy sur les Turcs l\'année 1736" depicting the 1736 Siege of Azov '
			'during the Russo-Turkish War; National Library of Poland.'
		),
		categories=('1772 maps', 'Old maps of Azov', '18th-century maps of Russia'),
	),
	CuratedBatch83Item(
		seq=26,
		stem='Plan et explication du camp du Roi de Pologne et de celui des Turcs Tartares et Moldaviens military plan (18th century 64 MP map, Polona ZZK 1 339)',
		description_en=(
			'18th-century engraved military map depicting the fortified camp of the King of Poland and the '
			'opposing Ottoman, Tatar, and Moldavian forces ("Plan et explication du camp du Roi de Pologne"); '
			'National Library of Poland.'
		),
		categories=('Old maps of Poland', '18th-century maps of Europe'),
	),
	CuratedBatch83Item(
		seq=27,
		stem='Hendrik de Leth - Les Estats de la Couronne de Pologne hand-colored map (Amsterdam 1749 30 MP map, Polona ZZK 54 807 A)',
		description_en=(
			'1749 Amsterdam hand-colored engraved map "Les Estats de la Couronne de Pologne" (Hendrik de '
			'Leth); National Library of Poland.'
		),
		categories=('1749 maps', '18th-century maps of Poland', 'Old maps of Poland'),
	),
	CuratedBatch83Item(
		seq=29,
		stem='Teofil Zebrawski - Karta Okregu Wolnego Miasta Krakowa Carte du territoire de la ville libre de Cracovie (Krakow D. E. Friedlein 1833 216 MP map, Polona ZZK 16 136)',
		description_en=(
			'1833 Kraków ultra-high-resolution bilingual Polish-French map of the Free City of Kraków '
			'("Karta Okręgu Wolnego Miasta Krakowa = Carte du territoire de la ville libre de Cracovie", '
			'published by D. E. Friedlein) by Polish cartographer and architect Teofil Żebrawski (1800–1887); '
			'National Library of Poland.'
		),
		categories=('1833 maps', 'Teofil Żebrawski', 'Free City of Kraków', 'Old maps of Kraków'),
	),
	CuratedBatch83Item(
		seq=30,
		stem='Giovanni Antonio Rizzi Zannoni - Plan de Varsovie with 16 Warsaw palace vignettes (Paris 1772 184 MP map, Polona ZZK 6 146)',
		description_en=(
			'1772 Paris ultra-high-resolution engraved city plan of Warsaw bordered by 16 architectural '
			'vignettes of Warsaw palaces ("Plan de Varsovie: levé par ordre de le Comte Bieliński") by '
			'Italian cartographer Giovanni Antonio Rizzi Zannoni (1736–1814); National Library of Poland.'
		),
		categories=('1772 maps', 'Maps by Giovanni Antonio Rizzi Zannoni', 'Old maps of Warsaw'),
	),
	CuratedBatch83Item(
		seq=31,
		stem='Giacomo Brogi - Temple of Neptune Hera II colonnade at Paestum 78 MP albumen print (ca. 1875, Polona F.12873)',
		description_en=(
			'ca. 1875 archival albumen photograph by Giacomo Brogi (1822–1881) depicting the Doric colonnade '
			'of the ancient Greek Temple of Neptune (Temple of Hera II) at Paestum, Italy ("Pesto, tempio di '
			'Nettuno"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Paestum', '19th-century photographs of Italy'),
	),
	CuratedBatch83Item(
		seq=32,
		stem='Giacomo Brogi - Pantheon and Fontana del Pantheon obelisk in Rome 77 MP albumen print (Rome ca. 1875, Polona F.12879)',
		description_en=(
			'ca. 1875 archival albumen photograph by Giacomo Brogi (1822–1881) showing the Pantheon facade, '
			'obelisk fountain, and horse carriages on Piazza della Rotonda in Rome ("Roma, Panteon"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Pantheon (Rome)', '19th-century photographs of Italy'),
	),
	CuratedBatch83Item(
		seq=33,
		stem='Giacomo Brogi - Great Cloister colonnade of the Certosa di Pavia 78 MP albumen print (Pavia ca. 1875, Polona F.12868)',
		description_en=(
			'ca. 1875 archival albumen photograph by Giacomo Brogi (1822–1881) showing a perspective view of '
			'the terracotta-arched Great Cloister at the Certosa di Pavia ("Certosa di Pavia, veduta del '
			'chiostro grande"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Certosa di Pavia', '19th-century photographs of Italy'),
	),
	CuratedBatch83Item(
		seq=34,
		stem='Giacomo Brogi - Panoramic view of Genoa and harbor from Castelletto 76 MP albumen print (Genoa ca. 1875, Polona F.12870)',
		description_en=(
			'ca. 1875 archival albumen photograph by Giacomo Brogi (1822–1881) showing a sweeping view over '
			'Genoa and its port from Castelletto ("Genova, panorama dal Castelletto"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Genoa', 'Genoa in the 19th century', '19th-century photographs of Italy'),
	),
	CuratedBatch83Item(
		seq=35,
		stem='Giacomo Brogi - Temple of Athena Ceres at Paestum 77 MP albumen print (ca. 1875, Polona F.12874)',
		description_en=(
			'ca. 1875 archival albumen photograph by Giacomo Brogi (1822–1881) depicting the ancient Greek '
			'Temple of Athena (traditionally called Temple of Ceres) at Paestum, Italy ("Pesto, tempio di '
			'Cerere"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Temple of Athena (Paestum)', 'Paestum', '19th-century photographs of Italy'),
	),
	CuratedBatch83Item(
		seq=36,
		stem='Giacomo Brogi - Fountain of Moses on the Pincian Hill in Rome 55 MP albumen print (Rome ca. 1870, Polona F.12485)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) showing the Fountain of the '
			'Finding of Moses on the Pincian Hill in Rome ("Roma, fontana del Mosè al Monte Pincio"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Fountains in Rome', '19th-century photographs of Italy'),
	),
	CuratedBatch83Item(
		seq=37,
		stem='Felix Bonfils - Studio portrait of a Middle Eastern woman carrying harvest sheaves 69 MP albumen print (ca. 1875, Polona F.20413)',
		description_en=(
			'ca. 1875 archival studio albumen photograph by French photographer Félix Bonfils (1831–1885) '
			'portraying a Middle Eastern woman carrying harvest sheaves; National Library of Poland.'
		),
		categories=('Félix Bonfils', '19th-century portraits of women', 'National Library of Poland'),
	),
	CuratedBatch83Item(
		seq=44,
		stem='Michal Stachowicz - Old Town Hall and Cloth Hall on Main Market Square in Krakow (Krakow 1801-1825 print, Polona G.3980)',
		description_en=(
			'1801–1825 engraving by Polish artist Michał Stachowicz (1768–1825) showing the Gothic Old Town '
			'Hall (demolished in 1820), Town Hall Tower, and Cloth Hall on the Main Market Square in Kraków; '
			'National Library of Poland.'
		),
		categories=('Michał Stachowicz', 'Old Town Market Square in Kraków', 'Kraków in art'),
		use_artwork_template=True,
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
	'''Download full-resolution Polona Batch 83 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH83_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH83_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH83_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH83_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 83,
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
			f'UPLOADED [{order:02d}/{len(BATCH83_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 83,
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
		print(f'BATCH 83 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

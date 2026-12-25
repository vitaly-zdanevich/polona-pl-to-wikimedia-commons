'''Download full-resolution IIIF scans and upload Polona.pl Batch 68 (16 verified 1489-1850 medical/astronomical/botanical rare books, 51-89 MP antique maps, and 54-132 MP historic European engravings: including ca. 1489-1491 Strasbourg Statuta provincialia Gnesnensia incunabulum, 1496-1497 Venice Bernard de Gordon Practica seu Lilium medicinae incunabulum, 1527 Kraków woodcut Statuta provinciae Gnesnensis, 1532 Kraków De laude medicinae, 1619 Kraków Jan Brożek Dissertatio de Cometa Astrophili, 1637 Vilnius Stefan Giżycki Alchimia w raju przesadzona, 1646 Kraków Polish Florus Roman history, 1672 Gdańsk 48.4 MP first-edition Johannes Hevelius Epistola de Cometa addressed to Henry Oldenburg, 1722 Paris Guillaume Mauquest de La Motte Traité Complet de Chirurgie Vol. 1, 1777 Breslau Heinrich Gottfried von Mattuschka Flora Silesiaca Vol. 2, 1649 Frankfurt 75 MP Matthäus Merian Tartaria map, 1842 Leipzig 51 MP Köhler Great Britain & Malta map, 1845 London 89 MP Charles Knight Italy/Sicily/Malta map, ca. 1766 132 MP Jacques Aliamet Ancien port de Gênes engraving, 1846 59 MP Karol Balicki Jagiellonian University Clinical Hospital lithograph, and ca. 1850 54 MP Audibran Battle of Arcole engraving) to Wikimedia Commons.

Saves deterministic upload receipts to `batch68_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch68_discovery/meta.json')
FULL_DIR = Path('downloads/batch68_full')
RECEIPTS_PATH = Path('batch68_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bernard de Gordon (około 1283-około 1320)': 1320,
	'Brożek, Jan (1585-1652)': 1652,
	'Giżycki, Stefan (?-1644)': 1644,
	'Florus (ok. 70-ok. 140)': 140,
	'Heweliusz, Jan (1611-1687)': 1687,
	'Mauquest de La Motte, Guillaume (1655-1737)': 1737,
	'Mattuschka, Heinrich Gottfried von (1734-1779)': 1779,
	'Aliamet, Jacques (1726-1788). Rytownik': 1788,
	'Balicki, Karol (1820-1859). Rytownik': 1859,
	'Audibran, François Adolphe (1810-1865). Rytownik': 1865,
}


@dataclass(frozen=True)
class CuratedBatch68Item:
	'''Curated upload specification for one Polona Batch 68 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH68_ITEMS: tuple[CuratedBatch68Item, ...] = (
	CuratedBatch68Item(
		seq=1,
		stem='Statuta provincialia Gnesnensia (Strasbourg Johann Pruss ca. 1489-1491 Gothic incunabulum title page, Polona SD Inc.Qu.135)',
		description_en=(
			'Gothic-type incunabulum title page of "Statuta provincialia totius provinciae Gnesnensis" (ecclesiastical '
			'statutes of the Archdiocese of Gniezno), printed in Strasbourg by Johann Prüss around 1489–1491; '
			'National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books'),
		author_override='Archdiocese of Gniezno; Johann Prüss (printer, Strasbourg)',
		date_override='ca. 1489–1491',
		allow_anonymous_override=True,
	),
	CuratedBatch68Item(
		seq=2,
		stem='Bernard de Gordon - Practica seu Lilium medicinae (Venice Giovanni and Gregorio de Gregori 1496-1497 incunabulum title page, Polona BJ St. Dr. Inc. 196)',
		description_en=(
			'Venetian Gothic-type incunabulum title page of medieval Montpellier physician Bernard de Gordon\'s '
			'(ca. 1283–ca. 1320) famous medical compendium "Practica Gordonii dicta Lilium Medicine", printed in '
			'Venice by Giovanni and Gregorio de Gregori for Benedetto Fontana in 1496–1497; Jagiellonian Library, '
			'Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Books about medicine', 'Biblioteka Jagiellońska'),
		author_override='Bernard de Gordon (ca. 1283–ca. 1320)',
		date_override='1496–1497',
	),
	CuratedBatch68Item(
		seq=3,
		stem='Statuta provinciae Gnesnensis edited for Jan Laski (Krakow Maciej Szarfenberg 1527 woodcut title page, Polona SD XVI.Qu.251 adl.)',
		description_en=(
			'Renaissance woodcut heraldic title page of "Statuta provinciae Gnesnensis antiqua revisa diligenter et '
			'emendata", published at the expense of Primate Jan Łaski and printed in Kraków by Maciej Szarfenberg in '
			'1527; National Library of Poland.'
		),
		categories=('1527 books', '16th-century books'),
		author_override='Jan Łaski (1456–1531); Maciej Szarfenberg (printer, Kraków)',
		date_override='1527',
		allow_anonymous_override=True,
	),
	CuratedBatch68Item(
		seq=4,
		stem='Valentinus Polidamus - De laude medicinae Elegia (Krakow Maciej Szarfenberg 1532 Renaissance woodcut title page, Polona SD XVI.Qu.367)',
		description_en=(
			'Renaissance architectural woodcut title page of "De laude medicinae Valentini Polidami Elegia" and '
			'medical declamations, printed in Kraków by Maciej Szarfenberg in 1532; National Library of Poland.'
		),
		categories=('1532 books', '16th-century books', 'Books about medicine'),
		author_override='Valentinus Polidamus; Maciej Szarfenberg (printer, Kraków)',
		date_override='1532',
		allow_anonymous_override=True,
	),
	CuratedBatch68Item(
		seq=5,
		stem='Jan Brozek - Dissertatio de Cometa Astrophili on the Great Comet of 1618 (Krakow Andrzej Piotrkowczyk 1619 title page, Polona BJ St. Dr. Cim. 1319)',
		description_en=(
			'Title page of Polish mathematician and astronomer Jan Brożek\'s (1585–1652) astronomical treatise on '
			'the Great Comet of 1618, "Dissertatio de Cometa Astrophili", printed in Kraków by Andrzej Piotrkowczyk '
			'in 1619; Jagiellonian Library, Kraków.'
		),
		categories=('Jan Brożek', '1619 books', '17th-century books', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Jan Brożek (1585–1652)',
		date_override='1619',
	),
	CuratedBatch68Item(
		seq=6,
		stem='Stefan Gizycki - Alchimia w raju przesadzona Slonim funeral oration (Vilnius Jesuit Academic Press 1637 title page, Polona SD XVII.3.1187)',
		description_en=(
			'Baroque title page of Franciscan preacher Stefan Giżycki\'s (d. 1644) sermon "Alchimia w raju '
			'przesadzona" delivered at the funeral of Słonim district marshal Stefan Jacynicz in Słonim on 3 February '
			'1637 and printed in Vilnius by the Jesuit Academic Press (Typis Academicis Societatis Jesu); National '
			'Library of Poland.'
		),
		categories=('1637 books', '17th-century books', 'Books published in Vilnius'),
		author_override='Stefan Giżycki (d. 1644)',
		date_override='1637',
	),
	CuratedBatch68Item(
		seq=8,
		stem='Lucius Annaeus Florus - O poczatku i dziejach narodu rzymskiego translated by Krzysztof Groth Falibogowski (Krakow Krzysztof Schedel 1646 title page, Polona SD XVII.3.3790)',
		description_en=(
			'Title page of the 1646 Polish Baroque translation of Roman historian Florus\'s (ca. 70–ca. 140) Epitome '
			'of Roman History ("L. Juliusza Flora O początku i dziejach narodu rzymskiego"), translated by Krzysztof '
			'Groth Falibogowski and printed in Kraków by Krzysztof Schedel; National Library of Poland.'
		),
		categories=('1646 books', '17th-century books'),
		author_override='Lucius Annaeus Florus (ca. 70–ca. 140); translated by Krzysztof Groth Falibogowski',
		date_override='1646',
	),
	CuratedBatch68Item(
		seq=9,
		stem='Johannes Hevelius - Epistola de Cometa Anno MDCLXXII addressed to Henry Oldenburg (Gdansk Simon Reiniger 1672 48 MP engraved title page, Polona BJ St. Dr. 59308 III)',
		description_en=(
			'Large-format 48 MP engraved title page of Gdańsk astronomer Johannes Hevelius\'s (1611–1687) first-edition '
			'report on the Great Comet of 1672, "Johannis Hevelii Epistola, de Cometa, Anno M DC LXXII, Mense Martio '
			'& Aprili Gedani Observato", addressed to Royal Society Secretary Henry Oldenburg and printed in Gdańsk '
			'by Simon Reiniger in 1672; Jagiellonian Library, Kraków.'
		),
		categories=('Johannes Hevelius', '1672 books', '17th-century books', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Johannes Hevelius (1611–1687)',
		date_override='1672',
	),
	CuratedBatch68Item(
		seq=11,
		stem='Guillaume Mauquest de La Motte - Traite Complet de Chirurgie Vol. 1 (Paris Pierre-Michel Huart 1722 first edition title page, Polona BJ Bien. K. I. 18)',
		description_en=(
			'First-edition title page of French surgeon and obstetrician Guillaume Mauquest de La Motte\'s '
			'(1655–1737) landmark clinical treatise "Traité Complet de Chirurgie", Tome Premier, printed in Paris by '
			'Pierre-Michel Huart in 1722; Jagiellonian Library, Kraków.'
		),
		categories=('1722 books', '18th-century books', 'Books about surgery', 'Biblioteka Jagiellońska'),
		author_override='Guillaume Mauquest de La Motte (1655–1737)',
		date_override='1722',
	),
	CuratedBatch68Item(
		seq=14,
		stem='Heinrich Gottfried von Mattuschka - Flora Silesiaca Vol. 2 (Wroclaw and Leipzig Wilhelm Gottlieb Korn 1777 first edition title page, Polona SD XVIII.2.3629)',
		description_en=(
			'First-edition title page of Silesian botanist Heinrich Gottfried Graf von Mattuschka\'s (1734–1779) '
			'foundational regional botanical catalog "Flora Silesiaca, oder Verzeichniß der in Schlesien '
			'wildwachsenden Pflanzen", Zweyter Theil, published in Breslau (Wrocław) and Leipzig by Wilhelm Gottlieb '
			'Korn in 1777; National Library of Poland.'
		),
		categories=('1777 books', '18th-century books', 'Books about botany'),
		author_override='Heinrich Gottfried von Mattuschka (1734–1779)',
		date_override='1777',
	),
	CuratedBatch68Item(
		seq=17,
		stem='Matthaus Merian - Tartaria sive Magnichami Imperiorum (Frankfurt am Main 1649 75 MP copperplate map of Tartary and Asia, Polona ZZK 1 579)',
		description_en=(
			'Large-format 75 MP 1649 Frankfurt copperplate map "Tartaria sive Magnichami Imperiorum" published by '
			'Matthäus Merian, depicting Central Asia, Siberia, China, and the Great Wall with decorative cartouche '
			'vignettes; National Library of Poland.'
		),
		categories=('Matthäus Merian', 'Old maps of Asia', 'Tartary', '1649 maps'),
		author_override='Matthäus Merian (1593–1650)',
		date_override='1649',
		allow_anonymous_override=True,
	),
	CuratedBatch68Item(
		seq=21,
		stem='A. Hugo Kohler - Grossbritannien und Irland with Malta Gozzo Comino and Helgoland insets (Leipzig J. C. Hinrichs 1842 51 MP hand-colored map, Polona 9-VIII)',
		description_en=(
			'Large-format 51 MP 1842 Leipzig hand-colored engraved map "Grossbritannien und Irland" by A. Hugo '
			'Köhler (published by J. C. Hinrichs), complete with inset maps of Malta, Gozo, Comino, Heligoland, '
			'London, and Gibraltar; National Library of Poland.'
		),
		categories=('Old maps of Great Britain', '1842 maps'),
		author_override='A. Hugo Köhler; J. C. Hinrichs (Leipzig)',
		date_override='1842',
		allow_anonymous_override=True,
	),
	CuratedBatch68Item(
		seq=22,
		stem='Charles Knight SDUK - Italy general map including Sicily Malta Sardinia and Corsica (London 1845 89 MP hand-colored map, Polona ZZK 22 959)',
		description_en=(
			'Large-format 89 MP 1845 London hand-colored engraved map "Italy: general map including Sicily, Malta, '
			'Sardinia, Corsica &c.", published by Charles Knight & Co. for the Society for the Diffusion of Useful '
			'Knowledge (SDUK); National Library of Poland.'
		),
		categories=('Old maps of Italy', '1845 maps'),
		author_override='Charles Knight & Co. (London, SDUK)',
		date_override='1845',
		allow_anonymous_override=True,
	),
	CuratedBatch68Item(
		seq=24,
		stem='Jacques Aliamet after Claude-Joseph Vernet - Ancien port de Genes old harbor of Genoa (Paris ca. 1766 132 MP maritime copperplate engraving, Polona G.31614-WAF.299)',
		description_en=(
			'Monumental 132 MP 18th-century maritime copperplate engraving "Ancien port de Gênes" engraved by '
			'French master Jacques Aliamet (1726–1788) after a seascape painting, ca. 1766; National Library of '
			'Poland.'
		),
		categories=('Jacques Aliamet', 'Genoa in art', '18th-century engravings', '18th-century prints'),
		use_artwork_template=True,
		author_override='Jacques Aliamet (1726–1788)',
		date_override='ca. 1766',
	),
	CuratedBatch68Item(
		seq=31,
		stem='Karol Balicki - Jagiellonian University Clinical Hospital Zaklad Kliniczny Uniwersytetu Jagiellonskiego (Krakow 1846 59 MP architectural lithograph, Polona G.4016-I)',
		description_en=(
			'Large-format 59 MP 1846 architectural lithograph by Karol Balicki (1820–1859) depicting the neoclassical '
			'Jagiellonian University Clinical Hospital ("Zakład Kliniczny Uniwersytetu Jagiellońskiego") in Kraków; '
			'National Library of Poland.'
		),
		categories=('Jagiellonian University', '1846 prints', '19th-century prints'),
		use_artwork_template=True,
		author_override='Karol Balicki (1820–1859)',
		date_override='1846',
	),
	CuratedBatch68Item(
		seq=32,
		stem='Francois Adolphe Audibran - Battle of the Bridge of Arcole 1796 (ca. 1850 54 MP Napoleonic Wars engraving, Polona G.7538-I)',
		description_en=(
			'Large-format 54 MP mid-19th-century historical engraving by French engraver François Adolphe Audibran '
			'(1810–1865) depicting Napoleon Bonaparte leading the storming of the bridge at the Battle of Arcole '
			'(15–17 November 1796); National Library of Poland.'
		),
		categories=('Battle of Arcole', '19th-century prints'),
		use_artwork_template=True,
		author_override='François Adolphe Audibran (1810–1865)',
		date_override='ca. 1850',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 68 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 68 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 68 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH68_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH68_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH68_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH68_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 68,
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
			f'UPLOADED [{order:02d}/{len(BATCH68_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 68,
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
		print(f'BATCH 68 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 56 (21 verified 1494-1846 incunabula, early modern geography/mechanics/numismatics/antiquities treatises, monumental 56-381.5 MP European/Holy Land/China antique maps, and 1756-1846 Venice/Paris/London/Warsaw prints: including 1494 Venice Strabo Geographia incunabulum Tabula leaf, 1609 Cologne Gaspar Ens Deliciae Galliae, 1627 Ulm Joseph Furttenbach Newes Itinerarium Italiae engraved frontispiece, 1670-1671 London first edition John Wallis Mechanica sive De Motu, 1680 Oliwa Wojciech Tylkowski Physica Curiosa Aristotelis Mechanica, 1686 Kraków Krzysztof Krzykawski Quaestio astronomo-optica, 1696 Rome Filippo Buonanni Numismata summorum pontificum templi Vaticani, 1697 Leipzig A. Phérotée de La Croix Geographia Universalis, 1702 Wrocław/Leipzig Martin Hanke De Silesiorum Maioribus Antiquitates, 1705 Berlin Jacques de Bie Imperatorum Romanorum Numismata Aurea, 1692 Paris 381.5 MP Guillaume Sanson/Jaillot Le comté de Flandre, 1702 Nuremberg 189 MP Johann Baptist Homann Iudaea seu Palaestina Terra Sancta, 1840 London 56 MP James Wyld Chart of the Chu-San Archipelago [First Opium War], 1842 & 1844 Firmin Didot maps of England, pre-1756 Venice Veduta della Dogana, 1831 71 MP Jean-Pierre-Marie Jazet Praga 1831 Dédié aux Polonais, pre-1840 32 MP A. Provost Place du Pont-Neuf Paris, 1840-1841 Maurycy Scholtz Praga pod Warszawą, 1841 26 MP Tower of London, and 1846 74 MP hand-colored Modes de Paris Petit Courrier des Dames) to Wikimedia Commons.

Saves deterministic upload receipts to `batch56_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch56_discovery/meta.json')
FULL_DIR = Path('downloads/batch56_full')
RECEIPTS_PATH = Path('batch56_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Strabon (ok. 68 p.n.e.-ok. 26) Autor': 26,
	'Ens, Gaspar (1570-1650) Autor': 1650,
	'Furttenbach, Joseph (1591-1667)': 1667,
	'Wallis, John (1616-1703). Autor': 1703,
	'Tylkowski, Wojciech (1625-1695)': 1695,
	'Krzykawski, Krzysztof (?-1705). Autor': 1705,
	'Buonanni, Filippo (1638-1725)': 1725,
	'La Croix, A. Phérotée de (1640?-1715?). Autor': 1715,
	'Hanke, Martin (1633-1709) Autor': 1709,
	'De Bie, Jacques (1581-około 1650). Autor': 1650,
	'Sanson, Guillaume (1633-1703)': 1703,
	'Homann, Johann Baptist (1664-1724). Autor Wydawca': 1724,
	'Jazet, Jean Pierre Marie (1788-1871). Rytownik': 1871,
}


@dataclass(frozen=True)
class CuratedBatch56Item:
	'''Curated upload specification for one Polona Batch 56 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH56_ITEMS: tuple[CuratedBatch56Item, ...] = (
	CuratedBatch56Item(
		seq=1,
		stem='Strabo - Geographia translated by Guarino da Verona and Gregorio Tifernate (Venice Johannes Rubeus 24 April 1494 incunabulum Tabula leaf with humanist marginalia, Polona SD Inc.F.1753 adl.)',
		description_en=(
			'Opening alphabetical Tabula folio (page 4) with contemporary humanist manuscript marginalia from the '
			'24 April 1494 Venetian Roman-type incunabulum edition of Strabo\'s "Geographia", translated into Latin '
			'by Guarino da Verona and Gregorio Tifernate, edited by Antonio Mancinelli, and printed by Johannes '
			'Rubeus Vercellensis in Venice; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Strabo', 'Books about geography'),
		page_index=4,
		author_override='Strabo (ca. 64 BCE – ca. 24 CE)',
		date_override='1494-04-24',
	),
	CuratedBatch56Item(
		seq=3,
		stem='Gaspar Ens - Deliciae Galliae sive itinerarium per universam Galliam (Cologne Wilhelm Lutzenkirchen 1609 title page, Polona SD XVII.1.658 adl.)',
		description_en=(
			'Title page of German-born humanist Gaspar Ens\'s (1570–1650) early seventeenth-century travel guide to '
			'France, "Deliciae Galliae sive itinerarium per universam Galliam", printed in Cologne by Wilhelm '
			'Lützenkirchen in 1609; National Library of Poland.'
		),
		categories=('17th-century books', 'Books about geography'),
		author_override='Gaspar Ens (1570–1650)',
		date_override='1609',
	),
	CuratedBatch56Item(
		seq=4,
		stem='Joseph Furttenbach - Newes Itinerarium Italiae (Ulm Jonas Saur 1627 architectural engraved title page, Polona SD XVII.2.9583)',
		description_en=(
			'Baroque architectural engraved title page of German architect and polymath Joseph Furttenbach\'s '
			'(1591–1667) celebrated Grand Tour guidebook "Newes Itinerarium Italiae", printed in Ulm by Jonas Saur '
			'in 1627; National Library of Poland.'
		),
		categories=('17th-century books', 'Joseph Furttenbach', 'Books about geography'),
		author_override='Joseph Furttenbach (1591–1667)',
		date_override='1627',
	),
	CuratedBatch56Item(
		seq=5,
		stem='John Wallis - Mechanica sive De Motu Tractatus Geometricus Part 1 (London William Godbid for Moses Pitt 1670 first edition title page, Polona BK II 469)',
		description_en=(
			'First-edition 1670 title page of Oxford Savilian Professor of Geometry John Wallis\'s (1616–1703) '
			'landmark treatise on mathematical mechanics and motion, "Mechanica: sive, De Motu, Tractatus Geometricus" '
			'(Part 1), printed in London by William Godbid for Moses Pitt in 1670; Kórnik Library / National Library of Poland.'
		),
		categories=('17th-century books', 'John Wallis', 'Books about physics', 'Books about mathematics'),
		author_override='John Wallis (1616–1703)',
		date_override='1670',
	),
	CuratedBatch56Item(
		seq=6,
		stem='Wojciech Tylkowski - Physicae Curiosae Pars Sexta Aristotelis Mechanica (Oliwa Cistercian Press 1680 title page, Polona BJ St. Dr. 50994 I-3b)',
		description_en=(
			'Title page of Part 6 ("In qua Aristotelis Mechanica Explicantur") of Polish Jesuit polymath Wojciech '
			'Tylkowski\'s (1625–1695) natural philosophy encyclopedia "Physica Curiosa", printed at the Oliwa '
			'Cistercian Monastery Press by Georg Franz Constantin Fritsch in 1680; Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Books about physics', 'Biblioteka Jagiellońska'),
		author_override='Wojciech Tylkowski (1625–1695)',
		date_override='1680',
	),
	CuratedBatch56Item(
		seq=7,
		stem='Krzysztof Krzykawski - Quaestio astronomo-optica de parallaxi permista refractionibus (Krakow University Press 1686 title page, Polona SD XVII.4.15181)',
		description_en=(
			'Title page of Kraków scholar Krzysztof Krzykawski\'s (d. 1705) astronomical optics disputation '
			'"Quaestio astronomo-optica ex lib. 5 Almagesti Ptolemaei et lib. 3 Opticae... de Parallaxi permista '
			'Refractionibus", printed at the Kraków University Press in 1686; National Library of Poland.'
		),
		categories=('17th-century books', 'Books about astronomy', 'Books about optics'),
		author_override='Krzysztof Krzykawski (d. 1705)',
		date_override='1686',
	),
	CuratedBatch56Item(
		seq=8,
		stem='Filippo Buonanni - Numismata summorum pontificum templi Vaticani fabricam indicantia (Rome 1696 engraved Vatican Basilica title page, Polona A.682 G.XVII IV-17)',
		description_en=(
			'Title page with papal armorial vignette of Jesuit scholar Filippo Buonanni\'s (Bonanni, 1638–1725) '
			'classic illustrated architectural and numismatic history of St. Peter\'s Basilica, "Numismata summorum '
			'pontificum templi Vaticani fabricam indicantia", printed in Rome in 1696; National Library of Poland.'
		),
		categories=('17th-century books', 'Filippo Bonanni', 'Books about numismatics'),
		author_override='Filippo Buonanni (1638–1725)',
		date_override='1696',
	),
	CuratedBatch56Item(
		seq=9,
		stem='A. Pherotee de La Croix - Geographia Universalis das ist Allgemeine Welt-Beschreibung (Leipzig Gleditsch and Weidmann 1697 title page, Polona SD XVII.3.1006 II)',
		description_en=(
			'Title page of the 1697 German edition of French royal geographer A. Phérotée de La Croix\'s (ca. 1640–1715) '
			'world geography treatise "Geographia Universalis: das ist Allgemeine Welt-Beschreibung", published in '
			'Leipzig by Johann Ludwig Gleditsch and Moritz Georg Weidmann\'s Heirs in 1697; National Library of Poland.'
		),
		categories=('17th-century books', 'Books about geography'),
		author_override='A. Phérotée de La Croix (ca. 1640–1715)',
		date_override='1697',
	),
	CuratedBatch56Item(
		seq=10,
		stem='Martin Hanke - De Silesiorum Maioribus Antiquitates ab orbe condito ad annum Christi 550 (Wroclaw and Leipzig Christian Bauch 1702 two-color title page, Polona SD XVIII.2.1517 adl.)',
		description_en=(
			'Red-and-black title page of Silesian historian Martin Hanke\'s (1633–1709) foundational study of ancient '
			'Silesia, "De Silesiorum Maioribus Antiquitates, Ab Orbe condito Ad Annum Christi 550", published for '
			'Breslau bookseller Christian Bauch and printed in Leipzig by Christoph Fleischer in 1702; National '
			'Library of Poland.'
		),
		categories=('18th-century books', 'History of Silesia'),
		author_override='Martin Hanke (1633–1709)',
		date_override='1702',
	),
	CuratedBatch56Item(
		seq=12,
		stem='Jacques de Bie - Imperatorum Romanorum a Iulio Caesare ad Heraclium usque Numismata Aurea (Berlin Johann Andreas Rudiger 1705 two-color title page, Polona BK II 470)',
		description_en=(
			'Red-and-black title page of Flemish numismatist Jacques (Jacob) de Bie\'s (1581–ca. 1650) catalogue of '
			'Roman imperial gold coins from Julius Caesar to Heraclius ("Imperatorum Romanorum... Numismata Aurea", '
			'collection of Charles de Croÿ, Duke of Aarschot), published in Berlin by Johann Andreas Rüdiger in 1705; '
			'Kórnik Library / National Library of Poland.'
		),
		categories=('18th-century books', 'Books about numismatics'),
		author_override='Jacques de Bie (1581–ca. 1650)',
		date_override='1705',
	),
	CuratedBatch56Item(
		seq=13,
		stem='Guillaume Sanson and Hubert Jaillot - Le comte de Flandre divise en ses chastellenies et baillages (Paris 1692 381.5 MP monumental copperplate map of Flanders, Polona ZZK 7 932)',
		description_en=(
			'Monumental 381.5-megapixel scan of French royal geographer Guillaume Sanson\'s (1633–1703) two-sheet '
			'Baroque map of the County of Flanders ("Le comté de Flandre divisé en ses chastellenies, et baillages, '
			'le Franc de Bruges..."), published in Paris by Alexis-Hubert Jaillot in 1692; National Library of Poland.'
		),
		categories=('Old maps of Flanders', 'Guillaume Sanson'),
		author_override='Guillaume Sanson (1633–1703); Alexis-Hubert Jaillot (1632–1712)',
		date_override='1692',
	),
	CuratedBatch56Item(
		seq=14,
		stem='Johann Baptist Homann - Iudaea seu Palaestina ob sacratissima Redemtoris vestigia hodie dicta Terra Sancta (Nuremberg ca. 1702 189 MP hand-colored map of the Holy Land, Polona ZZK 569)',
		description_en=(
			'High-resolution 189-megapixel scan of German cartographer Johann Baptist Homann\'s (1664–1724) '
			'hand-colored Baroque map of Palestine and the Twelve Tribes of Israel ("Iudaea seu Palaestina... hodie '
			'dicta Terra Sancta"), published in Nuremberg around 1702; National Library of Poland.'
		),
		categories=('Old maps of Palestine', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='ca. 1702',
	),
	CuratedBatch56Item(
		seq=15,
		stem='James Wyld - Chart of the Chu-San Archipelago (London 1840 56 MP First Opium War British nautical chart of Zhoushan China, Polona ZZK 22 987)',
		description_en=(
			'High-resolution 56-megapixel scan of London geographer James Wyld\'s (1812–1887) 1840 nautical chart '
			'"Chart of the Chu-San Archipelago" (Zhoushan Archipelago, Zhejiang, China), issued during the First '
			'Opium War with inset plans of Ting-Hae (Dinghai) Harbour and surrounding channels; National Library of Poland.'
		),
		categories=('Old maps of China', 'Zhoushan', 'James Wyld', 'First Opium War'),
		author_override='James Wyld (1812–1887)',
		date_override='1840',
		allow_anonymous_override=True,
	),
	CuratedBatch56Item(
		seq=16,
		stem='Firmin Didot Freres - Angleterre from L Univers series (Paris 1842 engraved map of England and Wales, Polona 3-VIII)',
		description_en=(
			'Nineteenth-century French steel-engraved map of England and Wales ("Angleterre") from Firmin Didot '
			'Frères\'s encyclopedic "L\'Univers" series, published in Paris around 1842; National Library of Poland.'
		),
		categories=('Old maps of England',),
		author_override='Firmin Didot Frères (Paris, 1842)',
		date_override='1842',
		allow_anonymous_override=True,
	),
	CuratedBatch56Item(
		seq=17,
		stem='Firmin Didot Freres - Angleterre Ancienne from L Univers series (Paris 1844 historical map of Roman Britain, Polona 2-VIII)',
		description_en=(
			'Nineteenth-century French historical map of Roman Britain ("Angleterre: Ancienne") from Firmin Didot '
			'Frères\'s "L\'Univers" series, published in Paris in 1844; National Library of Poland.'
		),
		categories=('Old maps of England',),
		author_override='Firmin Didot Frères (Paris, 1844)',
		date_override='1844',
		allow_anonymous_override=True,
	),
	CuratedBatch56Item(
		seq=19,
		stem='Veduta della Dogana and Santa Maria della Salute in Venice (Venice pre-1756 copperplate veduta engraving, Polona G.42372)',
		description_en=(
			'Eighteenth-century Venetian copperplate veduta ("Veduta della Dogana") depicting Punta della Dogana '
			'(Dogana da Mar), Santa Maria della Salute, and gondolas on the Grand Canal in Venice, executed not '
			'after 1756; National Library of Poland.'
		),
		categories=('Santa Maria della Salute (Venice)', 'Venice in the 18th century'),
		use_artwork_template=True,
		author_override='Anonymous Venetian engraver (not after 1756)',
		date_override='not after 1756',
		allow_anonymous_override=True,
	),
	CuratedBatch56Item(
		seq=22,
		stem='Jean-Pierre-Marie Jazet - Praga 1831 Dedie aux Polonais (1831 71 MP November Uprising aquatint engraving, Polona G.29575-II)',
		description_en=(
			'High-resolution 71-megapixel scan of French master printmaker Jean-Pierre-Marie Jazet\'s (1788–1871) '
			'dramatic aquatint "Praga 1831: Dédié aux Polonais", commemorating the Polish November Uprising struggle '
			'at Praga (Warsaw) in 1831; National Library of Poland.'
		),
		categories=('November Uprising', 'Praga (Warsaw)'),
		use_artwork_template=True,
		author_override='Jean-Pierre-Marie Jazet (1788–1871)',
		date_override='1831',
	),
	CuratedBatch56Item(
		seq=24,
		stem='A. Provost - Place du Pont-Neuf in Paris with equestrian statue of Henry IV (Paris pre-1840 32 MP architectural lithograph, Polona G.4436-I)',
		description_en=(
			'High-resolution 32-megapixel scan of French printmaker A. Provost\'s lively nineteenth-century Parisian '
			'cityscape lithograph "Place du Pont-Neuf" showing the equestrian statue of King Henry IV, crowds, and '
			'carriages, published not after 1840; National Library of Poland.'
		),
		categories=('Paris in the 1840s',),
		use_artwork_template=True,
		author_override='A. Provost (fl. 1830s–1840s)',
		date_override='not after 1840',
		allow_anonymous_override=True,
	),
	CuratedBatch56Item(
		seq=25,
		stem='Maurycy Scholtz - Praga pod Warszawa Prague pres de Varsovie across the Vistula (Warsaw 1840-1841 lithographic panorama, Polona G.33958)',
		description_en=(
			'Bilingual Polish and French lithographic panorama "Praga pod Warszawą / Prague près de Varsovie" by '
			'Warsaw lithographer Maurycy Scholtz (fl. 1840–1850), viewing the Vistula River and Praga district from '
			'the left bank around 1840–1841; National Library of Poland.'
		),
		categories=('Praga (Warsaw)', 'Warsaw in the 1840s'),
		use_artwork_template=True,
		author_override='Maurycy Scholtz (fl. 1840–1850)',
		date_override='1840–1841',
		allow_anonymous_override=True,
	),
	CuratedBatch56Item(
		seq=26,
		stem='Tower of London and Thames sailing ships (1841 26 MP architectural steel engraving, Polona G.62129-I)',
		description_en=(
			'High-resolution 26-megapixel scan of an 1841 architectural engraving depicting the Tower of London and '
			'sailing vessels along the River Thames; National Library of Poland.'
		),
		categories=('Tower of London', 'London in the 1840s'),
		use_artwork_template=True,
		author_override='Anonymous engraver (1841)',
		date_override='1841',
		allow_anonymous_override=True,
	),
	CuratedBatch56Item(
		seq=28,
		stem='Modes de Paris Petit Courrier des Dames hand-colored fashion plate (London S. & J. Fuller 1846 74 MP engraving, Polona G.43206-I)',
		description_en=(
			'High-resolution 74-megapixel scan of a finely hand-colored 1846 Parisian fashion plate ("Modes de Paris, '
			'Petit Courrier des Dames: Chapeau et ensemble de toilette de Marie-Séguin"), distributed in London by '
			'S. & J. Fuller in 1846; National Library of Poland.'
		),
		categories=('Petit Courrier des Dames', '1840s fashion'),
		use_artwork_template=True,
		author_override='Petit Courrier des Dames / S. & J. Fuller (1846)',
		date_override='1846',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 56 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 56 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 56 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH56_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH56_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH56_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH56_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 56,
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
			f'UPLOADED [{order:02d}/{len(BATCH56_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 56,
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
		print(f'BATCH 56 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

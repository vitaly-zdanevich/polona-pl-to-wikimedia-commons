'''Download full-resolution IIIF scans and upload Polona.pl Batch 70 (22 verified 1512-1885 Renaissance science/architecture books, hand-colored European vedute, Seven Years' War & Partition maps, and verso-verified 19th-century photographs: including 1512 Vienna & 1514 Kraków Piotr Gaszowiec Computus novus astronomy prints, 1656 Swedish Deluge pamphlet, 1660 Venice 37 MP Giovan Antonio Rusconi I dieci libri d'architettura, 1692 Poznań Wojciech Tylkowski Geometria practica curiosa, 1790 Kalisz Ludwik Perzyna Anatomia krótko zebrana, 1758 Venice 136 MP Pietro Bassaglia Seven Years' War map of Lithuania/Prussia/Pomerania, 1792 London 97 MP & ca. 1810 Partition of Poland maps, ca. 1762 Venice Fabio Berardi classical ruins etching, pre-1832 52 MP French theatrical costume plate, pre-1835 49 MP Bartolomeo Pinelli Roman watercolor, ca. 1840 68 MP hand-colored Giovanni Pividor St. Mark's Basilica lithograph, 1844 42 MP measured drawing of Kraków St. Mary's High Altar, pre-1845 70 MP Palais de Justice Paris engraving, 1862 Nesvizh Castle engraving, ca. 1865 Carlo Ponti Doge's Palace Venice photo, 1870 57 MP Colosseum Rome albumen photo, ca. 1880 Kraków Jan Długosz House & St. Florian Reliquary photos, and ca. 1885 Josef Wlha Vienna Renaissance grille photo) to Wikimedia Commons.

Saves deterministic upload receipts to `batch70_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch70_discovery/meta.json')
FULL_DIR = Path('downloads/batch70_full')
RECEIPTS_PATH = Path('batch70_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Berardi, Fabio (1728-ca 1767) Rytownik': 1788,
	'Pinelli, Bartolomeo (1781-1835). Rysunki': 1835,
	'Pividor, Giovanni (?-1872)': 1872,
	'Gaszowiec, Piotr (ca 1430-1474)': 1474,
	'Rusconi, Giovanni Antonio (ca.1520-1587)': 1587,
	'Tylkowski, Wojciech (1625-1695)': 1695,
	'Perzyna, Ludwik (1742-1812)': 1812,
	'Ponti, Carlo (1820-1893)': 1893,
	'Wlha, Josef (1842-1918). Fotografie': 1918,
}


@dataclass(frozen=True)
class CuratedBatch70Item:
	'''Curated upload specification for one Polona Batch 70 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH70_ITEMS: tuple[CuratedBatch70Item, ...] = (
	CuratedBatch70Item(
		seq=1,
		stem='Fabio Berardi - Non manca scorta a viaggiator sagace classical ruins (Venice Joseph Wagner ca. 1762 29 MP etching, Polona G.42064)',
		description_en=(
			'18th-century Italian copperplate etching "Non manca scorta a viaggiator sagace" by Venetian engraver '
			'Fabio Berardi (1728–1788), published in Venice by Joseph Wagner ca. 1762, depicting travelers passing '
			'classical Roman ruins; National Library of Poland.'
		),
		categories=('Fabio Berardi', 'Etchings'),
		use_artwork_template=True,
		author_override='Fabio Berardi (1728–1788)',
		date_override='ca. 1762',
	),
	CuratedBatch70Item(
		seq=2,
		stem='Cazot in the role of Bouffi in Jean de Passy French theatrical costume plate (pre-1832 52 MP hand-colored engraving, Polona G.8210-I)',
		description_en=(
			'Hand-colored early 19th-century French theatrical costume engraving (No. 339, pre-1832) depicting the '
			'actor Cazot in the comic role of Bouffi in "Jean de Passy", a parody of Boieldieu\'s opera "Jean de '
			'Paris"; National Library of Poland.'
		),
		categories=('19th-century costume drawings',),
		use_artwork_template=True,
		author_override='Anonymous (early 19th-century French engraver)',
		date_override='pre-1832',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=3,
		stem='Bartolomeo Pinelli - In Roma Roman genre scene with family (pre-1835 49 MP watercolor and pencil drawing, Polona R.404-I)',
		description_en=(
			'Original early 19th-century 49 MP Roman genre watercolor and pencil drawing "In Roma" by Italian artist '
			'Bartolomeo Pinelli (1781–1835), depicting a seated man with a woman and young child in traditional Roman '
			'costume; National Library of Poland.'
		),
		categories=('Bartolomeo Pinelli', 'Watercolor paintings', 'Rome in art'),
		use_artwork_template=True,
		author_override='Bartolomeo Pinelli (1781–1835)',
		date_override='pre-1835',
	),
	CuratedBatch70Item(
		seq=4,
		stem='Giovanni Pividor - Basilica di S. Marco Venice from Vedute dei monumenti classici di Venezia (Venice ca. 1840 68 MP hand-colored lithograph, Polona A.3031)',
		description_en=(
			'Large-format 68 MP hand-colored lithograph of St. Mark\'s Basilica ("Basilica di S. Marco / Basilica '
			'von S. Markus") in Venice by Italian printmaker Giovanni Pividor (d. 1872), plate from "Vedute dei '
			'monumenti classici di Venezia" published by G. G. Alter ca. 1840; National Library of Poland.'
		),
		categories=('Giovanni Pividor', 'San Marco (Venice)', 'Venice in art'),
		page_index=6,
		use_artwork_template=True,
		author_override='Giovanni Pividor (d. 1872)',
		date_override='ca. 1840',
	),
	CuratedBatch70Item(
		seq=5,
		stem='Measured architectural drawing of the High Altar in St. Mary Basilica Krakow (Krakow 1844 42 MP pen-and-wash plan, Polona BJ Graf. I.R. 1791)',
		description_en=(
			'1844 42 MP architectural measured elevation and plan drawing of the High Altar (Veit Stoss Altarpiece) '
			'in St. Mary\'s Basilica, Kraków ("Wymiar Ołtarza głównego w Kościele N. P. Maryi w Krakowie : '
			'Odrysowany w Roku 1844"); Jagiellonian Library, Kraków.'
		),
		categories=('Saint Mary Basilica in Kraków', '19th-century architectural drawings', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		author_override='Anonymous (1844 architectural draftsman)',
		date_override='1844',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=6,
		stem='Baccanale di Roma rustic Roman tavern gathering under trees (pre-1845 engraving, Polona G.31430-WAF.283)',
		description_en=(
			'Early 19th-century Italian print "Baccanale di Roma" (pre-1845) depicting Roman revelers dining and '
			'drinking wine beneath trees in a countryside setting; National Library of Poland.'
		),
		categories=('Rome in art', 'Etchings'),
		use_artwork_template=True,
		author_override='Anonymous (early 19th-century printmaker)',
		date_override='pre-1845',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=7,
		stem='Palais de Justice in Paris Cour du Mai and Sainte-Chapelle from Vues des principaux edifices de Paris (pre-1845 70 MP architectural engraving, Polona WAF.1720)',
		description_en=(
			'70 MP early 19th-century Parisian architectural engraving of the Palais de Justice (Cour du Mai and '
			'Sainte-Chapelle) in framed album mount, from "Vues des principaux édifices et monumens de Paris" '
			'(pre-1845); National Library of Poland.'
		),
		categories=('Palais de justice de Paris', 'Paris in art'),
		use_artwork_template=True,
		author_override='Anonymous (early 19th-century French engraver)',
		date_override='pre-1845',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=11,
		stem='Nesvizh Castle Zamek w Nieswiezu historic view across the moat (1862 wood engraving, Polona G.5075-I)',
		description_en=(
			'1862 19th-century Polish wood engraving of Nesvizh Castle ("Zamek w Nieświeżu"), the historic '
			'Radziwiłł residence in Belarus, viewed across the surrounding water moat; National Library of Poland.'
		),
		categories=('Niasviž Castle Complex',),
		use_artwork_template=True,
		author_override='Anonymous (1862 wood engraver)',
		date_override='1862',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=13,
		stem='Piotr Gaszowiec - Computus novus et ecclesiasticus totius fere Astronomiae (Vienna Johann Singriener and Hieronim Wietor 1512 woodcut title page, Polona BJ St. Dr. Cim. 4303)',
		description_en=(
			'1512 Vienna Renaissance title page (printed by Johann Singriener and Hieronim Wietor) of Polish '
			'astronomer and Kraków Academy rector Piotr Gaszowiec\'s (ca. 1430–1474) "Computus novus et '
			'ecclesiasticus totius fere Astronomiae", adorned with a full-page Imperial-Jagiellonian heraldic '
			'woodcut; Jagiellonian Library, Kraków.'
		),
		categories=('Books about astronomy', '1512 books', 'Biblioteka Jagiellońska'),
		author_override='Piotr Gaszowiec (ca. 1430–1474)',
		date_override='1512',
	),
	CuratedBatch70Item(
		seq=14,
		stem='Piotr Gaszowiec - Computus novus et ecclesiasticus totius fere Astronomiae (Krakow Florian Ungler and Wolfgang Lern 1514 heraldic woodcut title page, Polona BJ St. Dr. Cim. 4828)',
		description_en=(
			'1514 Kraków Renaissance title page (printed by Florian Ungler and Wolfgang Lern) of Piotr Gaszowiec\'s '
			'(ca. 1430–1474) astronomical calendar treatise "Computus novus & ecclesiasticus totius fere Astronomiae", '
			'featuring a crowned Polish-Lithuanian heraldic woodcut; Jagiellonian Library, Kraków.'
		),
		categories=('Books about astronomy', '1514 books', 'Biblioteka Jagiellońska'),
		author_override='Piotr Gaszowiec (ca. 1430–1474)',
		date_override='1514',
	),
	CuratedBatch70Item(
		seq=15,
		stem='Anatomia binorum Sveciae regis universalium Polish-Swedish Deluge political pamphlet (May 1656 title page, Polona SD XVII.3.3688)',
		description_en=(
			'May 1656 Polish-Swedish Deluge (Second Northern War) Latin political pamphlet title page "Anatomia '
			'binorum Sveciae regis universalium, die prima & octava Maji hujus anni Mariaeburgi publicatorum", '
			'responding to King Charles X Gustav\'s Malbork proclamations; National Library of Poland.'
		),
		categories=('Second Northern War', '1656 books'),
		author_override='Anonymous (1656 pamphlet)',
		date_override='1656',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=16,
		stem='Giovan Antonio Rusconi - I dieci libri d architettura secondo i precetti di Vitruvio (Venice Nicolini and Valvasense 1660 woodcut title page, Polona A.660)',
		description_en=(
			'Ornate 1660 Venetian Renaissance woodcut title page (printed by Nicolini for Francesco Valvasense) of '
			'Venetian architect Giovan Antonio Rusconi\'s (ca. 1520–1587) Vitruvian treatise "I dieci libri '
			'd\'architettura", framed by allegorical architectural figures and a cityscape of Venice; National '
			'Library of Poland.'
		),
		categories=('Giovanni Antonio Rusconi', '1660 books', 'Books about architecture'),
		author_override='Giovan Antonio Rusconi (ca. 1520–1587)',
		date_override='1660',
	),
	CuratedBatch70Item(
		seq=17,
		stem='Wojciech Tylkowski - Geometria practica curiosa in tres libros divisa (Poznan Jesuit Press 1692 title page, Polona BJ St. Dr. 56266 I)',
		description_en=(
			'1692 Poznań Baroque title page (printed by the Jesuit Press) of Polish polymath Wojciech Tylkowski\'s '
			'(1625–1695) three-book mathematical treatise "Geometria practica curiosa"; Jagiellonian Library, Kraków.'
		),
		categories=('Wojciech Tylkowski', '1692 books', 'Books about geometry', 'Biblioteka Jagiellońska'),
		author_override='Wojciech Tylkowski (1625–1695)',
		date_override='1692',
	),
	CuratedBatch70Item(
		seq=19,
		stem='Ludwik Perzyna - Anatomia krotko zebrana Polish medical anatomy textbook (Kalisz 1790 first edition title page, Polona 11694965)',
		description_en=(
			'1790 Kalisz title page (Archbishop Primate\'s Press) of Polish physician and Brothers Hospitallers monk '
			'Ludwik Perzyna\'s (1742–1812) landmark Polish-language medical textbook "Anatomia krótko zebrana"; '
			'National Library of Poland.'
		),
		categories=('Ludwik Perzyna', '1790 books', 'Books about anatomy'),
		author_override='Ludwik Perzyna (1742–1812)',
		date_override='1790',
	),
	CuratedBatch70Item(
		seq=20,
		stem='Carta inserviente al teatro della guerra Lithuania Prussia Pomerania and Poland (Venice Pietro Bassaglia 1758 136 MP Seven Years War map, Polona ZZK 35 891)',
		description_en=(
			'Monumental 136 MP 1758 Venetian engraved Seven Years\' War theater map ("Carta inserviente al teatro '
			'della guerra. Contiene parte della Lithuania, le due Prussie, la Pomerania, il Brandeburgo...") sold '
			'by Pietro Bassaglia in Venice, with side gazetteer tables and Baltic Sea cartouche; National Library '
			'of Poland.'
		),
		categories=("Seven Years' War", 'Old maps of Lithuania', 'Old maps of Prussia', 'Old maps of Poland'),
		author_override='Pietro Bassaglia (publisher, 18th century)',
		date_override='1758',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=21,
		stem='Poland shewing the claims of Russia Prussia and Austria (London C. Dilly and G. Robinson 1792 97 MP Partition map, Polona ZZK 14 711)',
		description_en=(
			'Large-format 97 MP 1792 London engraved map "Poland shewing the claims of Russia, Prussia & Austria: '
			'from the best authorities", published by Charles Dilly and George Robinson during the era of the '
			'Partitions of Poland; National Library of Poland.'
		),
		categories=('Old maps of Poland', 'Partitions of Poland'),
		author_override='Charles Dilly & George Robinson (London publishers, 1792)',
		date_override='1792',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=22,
		stem='Poland Shewing the Claims of Russia Prussia and Austria from the best Authorities (ca. 1810 32 MP English map, Polona ZZK 22 776)',
		description_en=(
			'Early 19th-century 32 MP English copperplate map "Poland: Shewing the Claims of Russia, Prussia and '
			'Austria from the best Authorities" (Plate III, ca. 1810); National Library of Poland.'
		),
		categories=('Old maps of Poland', 'Partitions of Poland'),
		author_override='Anonymous (early 19th-century English cartographer)',
		date_override='ca. 1810',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=23,
		stem='Carlo Ponti - Palazzo Ducale e Prigioni in Venice (Venice ca. 1865 albumen photograph, Polona F.80743-W)',
		description_en=(
			'Mid-19th-century Venetian albumen print of the Doge\'s Palace and the Bridge of Sighs prisons ("Palazzo '
			'Ducale e Prigioni") by pioneering Italian photographer Carlo Ponti (ca. 1820–1893), verified by his '
			'green Venetian studio mount stamp on the verso; National Library of Poland.'
		),
		categories=('Carlo Ponti', "Doge's Palace (Venice)", 'Venice in the 1860s'),
		author_override='Carlo Ponti (ca. 1820–1893)',
		date_override='ca. 1865',
	),
	CuratedBatch70Item(
		seq=25,
		stem='Colosseum in Rome exterior archaeological view (Rome 1870 57 MP albumen photograph, Polona F.12856-IVA)',
		description_en=(
			'Large-format 57 MP 1870 albumen photograph of the Roman Colosseum showing its masonry tiers and '
			'surrounding pre-modern excavation ground; National Library of Poland.'
		),
		categories=('Colosseum', '19th-century photographs of Rome'),
		author_override='Anonymous (1870 photographer)',
		date_override='1870',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=27,
		stem='Jan Dlugosz House Dom Dlugosza at Kanonicza Street in Krakow (Krakow ca. 1880 30 MP albumen photograph, Polona F.111409)',
		description_en=(
			'ca. 1880 30 MP vintage albumen photograph of the historic Jan Długosz House ("Dom Długosza") on '
			'Kanonicza Street in Kraków, with a standing figure on the lower left; National Library of Poland.'
		),
		categories=('Jan Długosz House in Kraków', 'Kraków in the 1880s'),
		author_override='Anonymous (ca. 1880 Kraków photographer)',
		date_override='ca. 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=28,
		stem='Grunwald Reliquary in St. Florian Church Krakow (Krakow ca. 1880 53 MP albumen photograph, Polona F.111432)',
		description_en=(
			'ca. 1880 53 MP archival albumen photograph of the historic gothic "Grunwald Reliquary" (Relikwiarz '
			'grunwaldzki) preserved in the Collegiate Church of St. Florian in Kraków; National Library of Poland.'
		),
		categories=('Saint Florian church in Kraków', 'Kraków in the 1880s'),
		page_index=1,
		author_override='Anonymous (ca. 1880 Kraków photographer)',
		date_override='ca. 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch70Item(
		seq=29,
		stem='Josef Wlha - Wien Renaissancegitter wrought-iron grille in Vienna (Vienna ca. 1885 26 MP architectural photograph, Polona F.110843-III)',
		description_en=(
			'ca. 1885 26 MP architectural detail photograph "Wien, Renaissancegitter" of an ornate wrought-iron '
			'Renaissance grille in Vienna by Austrian architectural photographer Josef Wlha (1842–1918); National '
			'Library of Poland.'
		),
		categories=('Josef Wlha', 'Vienna in the 1880s', '19th-century photographs of Austria'),
		author_override='Josef Wlha (1842–1918)',
		date_override='ca. 1885',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 70 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 70 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 70 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH70_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH70_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH70_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH70_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 70,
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
			f'UPLOADED [{order:02d}/{len(BATCH70_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 70,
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
		print(f'BATCH 70 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

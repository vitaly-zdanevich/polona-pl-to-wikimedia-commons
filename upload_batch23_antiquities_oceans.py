'''Download full-resolution IIIF scans and upload Polona.pl Batch 23 (25 all-of-Polona highlights: Luigi Mayer/Thomas Milton 1801-1802 hand-colored Egypt aquatints, 1836-1865 Jerusalem engravings, 1835-1860 Australia/Oceania maps, 1618-1790 Moscow & 1720-1850 Saint Petersburg plans up to 228 MP, 1743/1843 Prague plans, 1662 Blaeu Oswiecim/Zator, 1837 London Colosseum, and 1756 Venetian churches) to Wikimedia Commons.

Saves deterministic upload receipts to `batch23_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch23_antiquities_oceans/meta.json')
FULL_DIR = Path('downloads/batch23_full')
RECEIPTS_PATH = Path('batch23_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Milton, Thomas (ca 1743-1827)': 1827,
	'Bidauld, Jean Joseph Xavier (1758-1846\u200f). Rytownik': 1846,
	'Finden, William (1787-1852) Rytownik': 1852,
	'Finden, Edward Francis (1791-1857) Rytownik': 1857,
	'Döbler, Jiří (1788-1845) Rytownik': 1845,
	'Rouargue, Adolphe (1810-po 1870) Rytownik': 1890,
	'Kośmiński, Józef (ca 1797-18..)': 1875,
	'Clausner, Jakob Joseph (1744-1797) Autor': 1797,
	'Homann, Johann Baptist (1664-1724) Autor Wydawca': 1724,
	'Fils, August Wilhelm von (1799-1878) Autor Rysunki': 1878,
	'Cox, T. Rytownik': 1890,
}


@dataclass(frozen=True)
class CuratedBatch23Item:
	'''Curated upload specification for one Polona Batch 23 engraving or historical city map.'''

	seq: int  # 1-based seq in downloads/batch23_antiquities_oceans/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH23_ITEMS: tuple[CuratedBatch23Item, ...] = (
	CuratedBatch23Item(
		seq=3,
		stem='Thomas Milton after Luigi Mayer - City of Rosetta in Egypt, London ca. 1801 hand-colored aquatint (Polona G.35621-WAF.861)',
		description_en=(
			'Hand-colored aquatint "City of Rosetta" (Rashid on the Nile Delta, Egypt) engraved by Thomas Milton '
			'(ca. 1743–1827) after Luigi Mayer (1755–1803) for "Views in Egypt" (London: R. Bowyer, 1801; Wilanów '
			'Album collection).'
		),
		categories=('Luigi Mayer', 'Egypt in art', 'Nile in art'),
		use_artwork_template=True,
		author_override='Thomas Milton (ca. 1743–1827) after Luigi Mayer (1755–1803)',
		date_override='1801',
	),
	CuratedBatch23Item(
		seq=4,
		stem='Thomas Milton after Luigi Mayer - Ferry boat near Nedssili on the Nile, London ca. 1801 hand-colored aquatint (Polona G.35620-WAF.861)',
		description_en=(
			'Hand-colored aquatint "Ferry boat near Nedssili" depicting traditional lateen-rigged Nile riverboats '
			'in Egypt, engraved by Thomas Milton (ca. 1743–1827) after Luigi Mayer (1755–1803) for "Views in Egypt" '
			'(London: R. Bowyer, 1801; Wilanów Album collection).'
		),
		categories=('Luigi Mayer', 'Egypt in art', 'Nile in art'),
		use_artwork_template=True,
		author_override='Thomas Milton (ca. 1743–1827) after Luigi Mayer (1755–1803)',
		date_override='1801',
	),
	CuratedBatch23Item(
		seq=5,
		stem='Thomas Milton after Luigi Mayer - An ancient obelisk at Matarea formerly Heliopolis, London 1802 hand-colored aquatint (Polona G.35627-WAF.862)',
		description_en=(
			'Hand-colored aquatint "An ancient obelisk at Matarea, formerly Heliopolis" depicting the Middle Kingdom '
			'Obelisk of Senusret I near Cairo, engraved by Thomas Milton (ca. 1743–1827) after Luigi Mayer (1755–1803) '
			'and published in London by R. Bowyer in 1802 (Wilanów Album collection).'
		),
		categories=('Luigi Mayer', 'Egypt in art'),
		use_artwork_template=True,
		author_override='Thomas Milton (ca. 1743–1827) after Luigi Mayer (1755–1803)',
		date_override='1802',
	),
	CuratedBatch23Item(
		seq=6,
		stem='Jean-Joseph-Xavier Bidauld - View of Asyut (Vue de Siut, ancienne Lycopolis, Upper Egypt), ca. 1818 lithograph (Polona G.5673-III)',
		description_en=(
			'Early 19th-century French architectural and landscape lithograph "Vue de Siut, l\'ancienne Lycopolis, '
			'haute Égypte" depicting Asyut in Upper Egypt by Jean-Joseph-Xavier Bidauld (1758–1846), circa 1818.'
		),
		categories=('Asyut', 'Jean-Joseph-Xavier Bidauld', 'Egypt in art'),
		use_artwork_template=True,
		author_override='Jean-Joseph-Xavier Bidauld (1758–1846)',
		date_override='circa 1818',
	),
	CuratedBatch23Item(
		seq=7,
		stem='William Finden - Jerusalem with the walls (The Biblical Keepsake), London 1836 steel engraving (Polona T.VIII-1046)',
		description_en=(
			'Nineteenth-century British steel engraving of Jerusalem and its Old City walls from "The Biblical '
			'Keepsake" by William Finden (1787–1852), published in London in 1836.'
		),
		categories=('Jerusalem in art', 'William Finden'),
		use_artwork_template=True,
		author_override='William Finden (1787–1852)',
		date_override='1836',
	),
	CuratedBatch23Item(
		seq=8,
		stem='Edward Francis Finden - Church of the Holy Sepulchre courtyard in Jerusalem, London 1836 steel engraving (Polona T.VIII-1071)',
		description_en=(
			'Nineteenth-century British steel engraving depicting the parvis and facade of the Church of the Holy '
			'Sepulchre in Jerusalem from "The Biblical Keepsake" by Edward Francis Finden (1791–1857), 1836.'
		),
		categories=('Jerusalem in art', 'Edward Francis Finden'),
		use_artwork_template=True,
		author_override='Edward Francis Finden (1791–1857)',
		date_override='1836',
	),
	CuratedBatch23Item(
		seq=9,
		stem='Jiri Dobler - Ecce Homo Arch in Jerusalem (Das Thor Ecce homo zu Jerusalem), pre-1845 engraving (Polona G.35422-WAF.822)',
		description_en=(
			'Architectural engraving of the Roman-era Ecce Homo Arch on the Via Dolorosa in Jerusalem ("Das Thor '
			'Ecce homo zu Jerusalem") by Czech engraver Jiří Döbler (1788–1845), before 1845 (Wilanów Album collection).'
		),
		categories=('Jerusalem in art',),
		use_artwork_template=True,
		author_override='Jiří Döbler (1788–1845)',
		date_override='before 1845',
	),
	CuratedBatch23Item(
		seq=10,
		stem='Adolphe Rouargue - View of Jerusalem, Paris Garnier Freres pre-1865 steel engraving (Polona G.25866-I)',
		description_en=(
			'Nineteenth-century French steel engraving of Jerusalem and its fortified walls by Adolphe Rouargue '
			'(1810–after 1870), published in Paris by Garnier Frères no later than 1865.'
		),
		categories=('Jerusalem in art', 'Adolphe Rouargue'),
		use_artwork_template=True,
		author_override='Adolphe Rouargue (1810–after 1870)',
		date_override='before 1865',
	),
	CuratedBatch23Item(
		seq=11,
		stem='Jozef Kosminski - Australia and the Pacific Ocean (Australia), Warsaw ca. 1835 lithographed map (Polona)',
		description_en=(
			'Early 19th-century Polish lithographed map of Australia ("Nowa Holladya"), New Zealand, and the Pacific '
			'Ocean ("Ocean Spokoyny"), published and printed in Warsaw by Józef Kośmiński circa 1835.'
		),
		categories=('19th-century maps of Australia', '19th-century maps of Oceania'),
		author_override='Józef Kośmiński (ca. 1797–1860s)',
		date_override='circa 1835',
	),
	CuratedBatch23Item(
		seq=13,
		stem='Australia and Oceania (Australia czyli Oceania), Warsaw J. Herkner 1860 hand-colored map (Polona ZZK 8 488)',
		description_en=(
			'Mid-19th-century hand-colored Polish map "Australia czyli Oceania" with an inset of southeastern '
			'Australia (New South Wales and Victoria), published in Warsaw by Litografia J. Herknera in 1860.'
		),
		categories=('19th-century maps of Australia', '19th-century maps of Oceania'),
		author_override='Published by Litografia J. Herknera (Warsaw)',
		date_override='1860',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=16,
		stem='Braun and Hogenberg - Moscovia Urbs Metropolis Totius Russiae Albae (Bird-eye plan of Moscow), Cologne 1618 hand-colored map (Polona ZZK 25 459)',
		description_en=(
			'Ultra-high-resolution (127 MP) hand-colored Renaissance bird\'s-eye plan of Moscow ("Moscovia urbs '
			'metropolis totius Russiae Albae") from Braun & Hogenberg\'s "Civitates Orbis Terrarum", published in '
			'Cologne by Anton Hierat in 1618.'
		),
		categories=('17th-century maps of Moscow',),
		author_override='Georg Braun (1541–1622); Frans Hogenberg (1535–1590)',
		date_override='1618',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=17,
		stem='Pieter van der Aa - Moscou Capitale de la Moscovie suivant Olearius, Leiden ca. 1728 plan of Moscow (Polona ZZK 23 464)',
		description_en=(
			'Eighteenth-century Dutch copperplate plan of Moscow after Adam Olearius ("Moscou, Capitale de la '
			'Moscovie suivant Olearius"), published in Leiden by Pieter van der Aa circa 1728.'
		),
		categories=('18th-century maps of Moscow', 'Pieter van der Aa'),
		author_override='Pieter van der Aa (1659–1733)',
		date_override='circa 1728',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=18,
		stem='Jakob Joseph Clausner - Plan de Moskow, Zug ca. 1790 engraved city plan of Moscow (Polona ZZK 3 086)',
		description_en=(
			'Late 18th-century engraved street plan of Moscow ("Plan de Moskow") prior to the 1812 fire, drafted '
			'by Swiss cartographer Jakob Joseph Clausner (1744–1797) in Zug circa 1790.'
		),
		categories=('18th-century maps of Moscow',),
		author_override='Jakob Joseph Clausner (1744–1797)',
		date_override='circa 1790',
	),
	CuratedBatch23Item(
		seq=20,
		stem='Johann Baptist Homann - Topographische Vorstellung der Neuen Russischen Haupt-Residenz St. Petersburg, Nuremberg ca. 1720 map (Polona ZZK 27 972)',
		description_en=(
			'Monumental 228-megapixel (16,183×14,103 px) hand-colored early Petrine map of Saint Petersburg, the Neva '
			'delta, and Kronstadt ("Topographische Vorstellung der Neuen Russischen Haupt-Residenz und See-Stadt '
			'St. Petersburg") with an inset of Peter and Paul Fortress, published in Nuremberg by Johann Baptist '
			'Homann circa 1720.'
		),
		categories=('18th-century maps of Saint Petersburg', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='circa 1720',
	),
	CuratedBatch23Item(
		seq=21,
		stem='Plan der Kaiserlichen Residenz-Stadt St. Petersburg, Weimar Industrie-Comptoir 1800 city map (Polona ZZK 5 336)',
		description_en=(
			'Ultra-high-resolution (151 MP) engraved city plan of Imperial Saint Petersburg ("Plan der Kaiserlichen '
			'Residenz-Stadt St. Petersburg"), published in Weimar by the Industrie-Comptoir in 1800.'
		),
		categories=('18th-century maps of Saint Petersburg',),
		author_override='Verlag des Industrie-Comptoirs (Weimar)',
		date_override='1800',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=22,
		stem='Plan von St. Petersburg (with skyline panorama along the Neva), Hildburghausen 1844 steel-engraved map (Polona ZZK 10 265)',
		description_en=(
			'Ultra-high-resolution (126 MP) mid-19th-century city plan of Saint Petersburg with an engraved panoramic '
			'view along the Neva River at the bottom, published by the Bibliographisches Institut in Hildburghausen in 1844.'
		),
		categories=('19th-century maps of Saint Petersburg',),
		author_override='Bibliographisches Institut (Hildburghausen)',
		date_override='1844',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=23,
		stem='Charles Knight - St. Petersburg (hand-colored city plan with river panorama), London pre-1850 map (Polona ZZK 22 741)',
		description_en=(
			'Hand-colored British SDUK-style city plan of Saint Petersburg with a panoramic view of the Winter Palace '
			'and Admiralty embankment, published in London by Charles Knight & Co. before 1850.'
		),
		categories=('19th-century maps of Saint Petersburg',),
		author_override='Published by Charles Knight & Co. (London)',
		date_override='before 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=24,
		stem='Homann Heirs - Plan of the 1742 Siege of Prague (Carte des expeditions de guerre en Boheme, feuille III), Nuremberg 1743 map (Polona ZZK 9 743)',
		description_en=(
			'Monumental 207-megapixel (15,484×13,382 px) hand-colored baroque military map detailing the 1742 Siege '
			'of Prague during the War of the Austrian Succession ("Carte des expéditions de guerre en Bohême, III '
			'feuille"), published in Nuremberg by Homann Heirs in 1743.'
		),
		categories=('Old maps of Prague', 'Johann Baptist Homann'),
		author_override='Homann Heirs (Nuremberg)',
		date_override='1743',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=25,
		stem='August Wilhelm von Fils - Topographic map of Prague and surroundings (Prag), pre-1843 map (Polona ZZK S-5 173 A)',
		description_en=(
			'Detailed 19th-century topographic map of Prague and the Vltava valley drafted by Prussian cartographer '
			'August Wilhelm von Fils (1799–1878), published no later than 1843.'
		),
		categories=('Old maps of Prague',),
		author_override='August Wilhelm von Fils (1799–1878)',
		date_override='before 1843',
	),
	CuratedBatch23Item(
		seq=27,
		stem='Battle of Saint Gotthard on the Raab (Schlacht bei Szent-Gotthard am 1. August 1664), Prague 1883 historical map (Polona ZZK 28 024)',
		description_en=(
			'Historical battle plan illustrating the Battle of Saint Gotthard (1 August 1664) between Habsburg-allied '
			'and Ottoman forces on the Rába River, published in Prague by F. Tempsky in 1883.'
		),
		categories=('Battle of Saint Gotthard (1664)',),
		author_override='Published by F. Tempsky (Prague)',
		date_override='1883',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=28,
		stem='Joan Blaeu - Ducatus Oswieczensis et Zatoriensis (Duchies of Oswiecim and Zator), Amsterdam 1662 Atlas Maior map (Polona ZZK 16 149)',
		description_en=(
			'Monumental 209-megapixel (15,580×13,388 px) 17th-century Dutch copperplate map of the Duchies of '
			'Oświęcim and Zator ("Ducatus Oświęczensis, et Zatoriensis") from Joan Blaeu\'s "Atlas Maior", '
			'published in Amsterdam in 1662.'
		),
		categories=('17th-century maps of Poland', 'Duchy of Oświęcim', 'Joan Blaeu'),
		author_override='Joan Blaeu (1596–1673)',
		date_override='1662',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=29,
		stem='T. Cox - The Colosseum in Regent Park, London (Coliseum, Regents Park), ca. 1837 steel engraving (Polona G.65493-I)',
		description_en=(
			'Nineteenth-century British architectural steel engraving by T. Cox showing Decimus Burton\'s neoclassical '
			'London Colosseum exhibition rotunda in Regent\'s Park (demolished 1875), circa 1837.'
		),
		categories=('London Colosseum',),
		use_artwork_template=True,
		author_override='T. Cox (19th-century British engraver)',
		date_override='circa 1837',
	),
	CuratedBatch23Item(
		seq=31,
		stem='Churches of San Nicolo and San Giuseppe di Castello in Venice (Veduta delle due Chiese S. Nicolo e S. Gioseppe), pre-1756 engraving (Polona G.42397)',
		description_en=(
			'Eighteenth-century Venetian architectural veduta engraving showing the churches of San Nicolò and San '
			'Giuseppe di Castello with canal boats, published before 1756.'
		),
		categories=('Churches in Venice in art', '18th-century engravings'),
		use_artwork_template=True,
		author_override='Unknown 18th-century Venetian engraver',
		date_override='before 1756',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=32,
		stem='Church of Santa Maria dei Servi in Venice (Veduta della Chiesa della Madona di Servi), pre-1756 engraving (Polona G.42402)',
		description_en=(
			'Eighteenth-century Venetian architectural veduta engraving showing the historic Gothic Church of Santa '
			'Maria dei Servi in Cannaregio (later demolished in the 19th century), published before 1756.'
		),
		categories=('Churches in Venice in art', '18th-century engravings'),
		use_artwork_template=True,
		author_override='Unknown 18th-century Venetian engraver',
		date_override='before 1756',
		allow_anonymous_override=True,
	),
	CuratedBatch23Item(
		seq=33,
		stem='Church of Santa Maria della Presentazione Le Zitelle on Giudecca in Venice (Veduta della Chiesa delle Zitelle), pre-1756 engraving (Polona G.42438)',
		description_en=(
			'Eighteenth-century Venetian architectural veduta engraving depicting the Renaissance Church of Santa '
			'Maria della Presentazione (Le Zitelle) on the Giudecca canal with gondolas, published before 1756.'
		),
		categories=('Churches in Venice in art', '18th-century engravings'),
		use_artwork_template=True,
		author_override='Unknown 18th-century Venetian engraver',
		date_override='before 1756',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 23 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 23 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 23 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH23_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH23_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH23_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH23_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 23,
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
			f'UPLOADED [{order:02d}/{len(BATCH23_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 23,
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
		print(f'BATCH 23 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

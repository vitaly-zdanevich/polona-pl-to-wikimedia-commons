'''Download full-resolution IIIF scans and upload Polona.pl Batch 28 (28 historic world city views, landmarks, and regional maps: Amsterdam, Antwerp, Copenhagen Christiansborg Palace, Edinburgh Holyrood & Barclay Church, Genoa, Istanbul Dolmabahce Palace, Madrid Dos de Mayo, Milan Cathedral 1738, Naples, New York City & The Tombs, 1771 Ottoman Anatolia, Palermo Palatine Chapel, 1640 Matthaus Merian Safavid Persia, Pisa Porta di San Ranieri & Camposanto including Carlo Naya 1870 photograph of Triumph of Death fresco, and Stockholm Karlberg Palace watercolor by Johan Fredrik Martin) to Wikimedia Commons.

Saves deterministic upload receipts to `batch28_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch28_world_cities/meta.json')
FULL_DIR = Path('downloads/batch28_full')
RECEIPTS_PATH = Path('batch28_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Rouargue, Adolphe (1810-po 1870) Rytownik': 1880,
	'Kolb, Joseph Maximilian Rytownik': 1859,
	'Poppel, Johann Gabriel Friedrich (1807-1882) Rytownik': 1882,
	'Outhwaite, Jean-Jacques (1836-1877) Rytownik': 1877,
	'Outhwaite, Jean-Jacques (1836-1877). Rytownik': 1877,
	'Litheim, Johan (1663-1725). Ryt': 1725,
	'Vanderburch, Hippolyte (1786?-1854?). Rytownik': 1854,
	'Aubert, Eugène-Pierre (1789-1847) Rytownik': 1847,
	'Champin, Jean Jacques (1796-1860)': 1860,
	'Masquelier, Louis-Joseph (1741-1811). Rytownik': 1811,
	'Girardet, Paul (1821-1893). Rytownik': 1893,
	'Geissler, Johann Martin Friedrich (1778-1853) Rytownik': 1853,
	'Beichling, Karl Heinrich (1803-1876) Rytownik': 1876,
	'Merian, Matthäus (1593-1650) Autor Wydawca': 1650,
	'Grassi, Ranieri Rytownik': 1850,
	'Naya, Carlo (1816-1882)': 1882,
	'Martin, Johan Fredrik (1755-1816)': 1816,
}


@dataclass(frozen=True)
class CuratedBatch28Item:
	'''Curated upload specification for one Polona Batch 28 city view, photograph, or map.'''

	seq: int  # 1-based seq in downloads/batch28_world_cities/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH28_ITEMS: tuple[CuratedBatch28Item, ...] = (
	CuratedBatch28Item(
		seq=1,
		stem='Adolphe Rouargue - Harbor and Schreierstoren in Amsterdam, 1857 steel engraving (Polona G.4823-I)',
		description_en=(
			'Nineteenth-century French steel engraving by Adolphe Rouargue (1810–after 1870) depicting the Amsterdam '
			'waterfront, sailing vessels, and the historic defensive tower along the IJ harbor, 1857.'
		),
		categories=('Amsterdam in art', '19th-century engravings'),
		author_override='Adolphe Rouargue (1810–after 1870)',
		date_override='1857',
	),
	CuratedBatch28Item(
		seq=2,
		stem='Joseph Maximilian Kolb - Beurs van Zocher Stock Exchange in Amsterdam (Amsterdam die Borse), Darmstadt G. G. Lange 1863 steel engraving (Polona T.VII-776)',
		description_en=(
			'Nineteenth-century architectural steel engraving by Joseph Maximilian Kolb (d. 1859), published in '
			'Darmstadt by Gustav Georg Lange, depicting the neoclassical Beurs van Zocher (Amsterdam Stock Exchange '
			'on Dam Square, demolished in 1903), 1863.'
		),
		categories=('Beurs van Zocher', 'Amsterdam in art', '19th-century engravings'),
		author_override='Joseph Maximilian Kolb (died 1859)',
		date_override='1863',
	),
	CuratedBatch28Item(
		seq=3,
		stem='Johann Gabriel Friedrich Poppel - Oude Kerk and canal in Amsterdam (Amsterdam de Oude Kerk), Darmstadt G. G. Lange pre-1882 steel engraving (Polona T.VII-680)',
		description_en=(
			'Nineteenth-century architectural steel engraving by Johann Gabriel Friedrich Poppel (1807–1882), published '
			'by Gustav Georg Lange in Darmstadt, depicting Amsterdam\'s Gothic Oude Kerk viewed across the canal, before 1882.'
		),
		categories=('Oude Kerk (Amsterdam)', 'Amsterdam in art', '19th-century engravings'),
		author_override='Johann Gabriel Friedrich Poppel (1807–1882)',
		date_override='before 1882',
	),
	CuratedBatch28Item(
		seq=4,
		stem='Annual triumphal civic procession before Antwerp Cathedral (Der Jarich Triumphirende Umbgang), 17th-century engraving (Polona G.2767-Sz.)',
		description_en=(
			'Seventeenth-century German-captioned copperplate engraving titled "Der Järich Triumphirende Umbgang" '
			'depicting the annual religious and civic pageant (Ommegang) with ceremonial floats parading before '
			'Antwerp Cathedral, 1600–1700.'
		),
		categories=('Antwerp in art',),
		author_override='Unknown 17th-century engraver',
		date_override='17th century',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=6,
		stem='Jean-Jacques Outhwaite - Siege and capture of Antwerp in December 1832 (Prise d Anvers Decembre 1832), Paris Pagnerre ca. 1854 steel engraving (Polona T.XI-1203)',
		description_en=(
			'Nineteenth-century French historical steel engraving by Jean-Jacques Outhwaite (1836–1877), published in '
			'Paris by Pagnerre, depicting the French army\'s December 1832 Siege of the Citadel of Antwerp.'
		),
		categories=('Siege of Antwerp (1832)', 'Antwerp in art', '19th-century engravings'),
		author_override='Jean-Jacques Outhwaite (1836–1877)',
		date_override='circa 1854',
	),
	CuratedBatch28Item(
		seq=8,
		stem='Johan Litheim - Fortified star-bastion plan of Copenhagen (Coppenhagen), ca. 1700-1704 engraving (Polona BJ Graf. I. 23775)',
		description_en=(
			'Early 18th-century military cartographic copperplate plan of Copenhagen ("Coppenhagen") showing its '
			'bastioned ramparts, Kastellet citadel, Christianshavn, and harbor defenses by Johan Litheim (1663–1725), '
			'1700–1704 (Jagiellonian Library collection).'
		),
		categories=('Old maps of Copenhagen',),
		use_artwork_template=False,
		author_override='Johan Litheim (1663–1725)',
		date_override='1700–1704',
	),
	CuratedBatch28Item(
		seq=9,
		stem='Georg Balthasar Probst - Hand-colored vue d optique of Christiansborg Royal Palace in Copenhagen (Prospectus Arcis Regiae dictus Christians-Burg), Augsburg pre-1800 engraving (Polona G.8873-II)',
		description_en=(
			'Eighteenth-century hand-colored optical perspective view (vue d\'optique) attributed to Georg Balthasar '
			'Probst in Augsburg, depicting the first Baroque Christiansborg Royal Palace in Copenhagen (destroyed by '
			'fire in 1794), published before 1800.'
		),
		categories=('Christiansborg Palace',),
		author_override='Georg Balthasar Probst (Augsburg, attributed)',
		date_override='before 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=10,
		stem='Hippolyte Vanderburch - Palace of Holyroodhouse in Edinburgh (Vue du Chateau d Holy Rood en Ecosse), Paris Lemercier ca. 1833 lithograph (Polona G.827-Sz.)',
		description_en=(
			'Early 19th-century French lithograph by Hippolyte Vanderburch (c. 1786–1854), printed in Paris by '
			'Lemercier for Chaillou (Paris) and Bailly & Ward (New York), depicting the Palace of Holyroodhouse '
			'and ruined abbey in Edinburgh, circa 1833.'
		),
		categories=('Holyrood Palace', 'Edinburgh in art'),
		author_override='Hippolyte Vanderburch (c. 1786–1854)',
		date_override='circa 1833',
	),
	CuratedBatch28Item(
		seq=11,
		stem='Eugene-Pierre Aubert - Panoramic view of Edinburgh from Calton Hill (Widok Edynburga), pre-1847 steel engraving (Polona G.4874-I)',
		description_en=(
			'Nineteenth-century steel engraving by French engraver Eugène-Pierre Aubert (1789–1847) depicting a '
			'sweeping view of Edinburgh looking along Princes Street toward Edinburgh Castle, published before 1847.'
		),
		categories=('Edinburgh in art', '19th-century engravings'),
		author_override='Eugène-Pierre Aubert (1789–1847)',
		date_override='before 1847',
	),
	CuratedBatch28Item(
		seq=12,
		stem='Barclay Free Church in Edinburgh (Miss Barclay Free Church Edinburgh), Illustrated London News 1864 wood engraving (Polona G.24923-I)',
		description_en=(
			'Contemporary 1864 architectural wood engraving from "The Illustrated London News" depicting Frederick '
			'Thomas Pilkington\'s newly completed Gothic Revival Barclay Church (Miss Barclay\'s Free Church) in '
			'Edinburgh, Scotland.'
		),
		categories=('Barclay Church, Edinburgh', 'Edinburgh in art', '19th-century engravings'),
		author_override='The Illustrated London News (1864)',
		date_override='1864',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=15,
		stem='Jean-Jacques Champin - View of Genoa and its harbor (Vue d une partie de la ville de Genes), Paris Rittner and Goupil ca. 1834-1858 lithograph (Polona G.34305)',
		description_en=(
			'Nineteenth-century French landscape lithograph by Jean-Jacques Champin (1796–1860), published in Paris '
			'by Rittner & Goupil between 1834 and 1858, overlooking Genoa and the Ligurian Sea from the hillside.'
		),
		categories=('Genoa in art',),
		author_override='Jean-Jacques Champin (1796–1860)',
		date_override='1834–1858',
	),
	CuratedBatch28Item(
		seq=16,
		stem='Louis-Joseph Masquelier - Panoramic view of Constantinople across the Golden Horn (Widok Konstantynopola), pre-1811 engraving (Polona G.5319-II)',
		description_en=(
			'Late 18th or early 19th-century French copperplate engraving by Louis-Joseph Masquelier (1741–1811) '
			'depicting sailing vessels and the domed skyline of Constantinople (Istanbul) across the Golden Horn, '
			'published before 1811.'
		),
		categories=('Istanbul in art',),
		author_override='Louis-Joseph Masquelier (1741–1811)',
		date_override='before 1811',
	),
	CuratedBatch28Item(
		seq=18,
		stem='Jean-Jacques Outhwaite - Constantinople harbor and imperial mosques (Konstantynopol), pre-1877 steel engraving (Polona G.4736-I)',
		description_en=(
			'Nineteenth-century steel engraving by Jean-Jacques Outhwaite (1836–1877) depicting Ottoman sailing vessels '
			'and the monumental mosque skyline of Constantinople (Istanbul), published before 1877.'
		),
		categories=('Istanbul in art', '19th-century engravings'),
		author_override='Jean-Jacques Outhwaite (1836–1877)',
		date_override='before 1877',
	),
	CuratedBatch28Item(
		seq=21,
		stem='Paul Girardet - Dos de Mayo Uprising in Madrid on 2 May 1808 (Madrid el 2 de Mayo 1808), ca. 1850 steel engraving (Polona G.7479-I)',
		description_en=(
			'Nineteenth-century historical steel engraving by Paul Girardet (1821–1893) depicting street fighting '
			'between Spanish civilians and French imperial cavalry during the Dos de Mayo Uprising in Madrid on '
			'2 May 1808, circa 1850.'
		),
		categories=('Dos de Mayo Uprising', '19th-century engravings'),
		author_override='Paul Girardet (1821–1893)',
		date_override='circa 1850',
	),
	CuratedBatch28Item(
		seq=22,
		stem='Architectural elevation of the facade of Milan Cathedral (Frontispicio della chiesa metropolitana di Milano), pre-1738 engraving (Polona G.32102-WAF.351)',
		description_en=(
			'Early 18th-century Italian architectural copperplate elevation titled "Frontispicio della Chiesa '
			'Metropolitana di Milano" depicting the ornate Gothic facade design of Milan Cathedral (Duomo di Milano), '
			'published no later than 1738 (Wilanów Album collection).'
		),
		categories=('Duomo (Milan) in art',),
		author_override='Unknown early 18th-century Italian engraver',
		date_override='before 1738',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=26,
		stem='Jean-Jacques Outhwaite - Panoramic view of Naples and Mount Vesuvius (Neapol), pre-1877 steel engraving (Polona G.27783-I)',
		description_en=(
			'Nineteenth-century steel engraving by Jean-Jacques Outhwaite (1836–1877) showing the coastal skyline of '
			'Naples, Castel dell\'Ovo, and smoking Mount Vesuvius across the Bay of Naples, published before 1877.'
		),
		categories=('Naples in art', '19th-century engravings'),
		author_override='Jean-Jacques Outhwaite (1836–1877)',
		date_override='before 1877',
	),
	CuratedBatch28Item(
		seq=27,
		stem='Carl Mayer Kunst-Anstalt - Bird-eye view of New York City and Manhattan Harbor (New York - Nyu-York), Nuremberg ca. 1828-1850 steel engraving (Polona T.VII-867)',
		description_en=(
			'Nineteenth-century bird\'s-eye steel engraving published by Carl Mayer\'s Kunst-Anstalt in Nuremberg '
			'(Cyrillic-captioned issue "Нью-Йоркъ"), depicting Lower Manhattan, the East River, the Hudson River, '
			'Brooklyn, and busy steamship and sailing traffic in New York Harbor.'
		),
		categories=('New York City in art', '19th-century engravings'),
		author_override='Carl Mayer\'s Kunst-Anstalt (Nuremberg)',
		date_override='circa 1830–1850',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=28,
		stem='Johann Martin Friedrich Geissler - View of New York Harbor and skyline (New-York), Hildburghausen Bibliographisches Institut 1835 steel engraving (Polona G.5512-I)',
		description_en=(
			'Early 19th-century steel engraving by Johann Martin Friedrich Geissler (1778–1853), published by the '
			'Bibliographisches Institut in Hildburghausen in 1835, showing a pastoral view overlooking New York '
			'Harbor and the Lower Manhattan skyline.'
		),
		categories=('New York City in art', '19th-century engravings'),
		author_override='Johann Martin Friedrich Geissler (1778–1853)',
		date_override='1835',
	),
	CuratedBatch28Item(
		seq=29,
		stem='The Tombs (New York Halls of Justice and House of Detention) Egyptian Revival building, Hildburghausen ca. 1850 steel engraving (Polona G.5530-I)',
		description_en=(
			'Mid-19th-century architectural steel engraving titled "The Tombs in New-York", published by the '
			'Bibliographisches Institut in Hildburghausen circa 1850, depicting John Haviland\'s celebrated 1838 '
			'Egyptian Revival prison and courthouse complex on Centre Street in Lower Manhattan.'
		),
		categories=('New York City Criminal Courts Building and The Tombs', 'New York City in art', '19th-century engravings'),
		author_override='Bibliographisches Institut (Hildburghausen)',
		date_override='circa 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=30,
		stem='Homann Heirs - Turcia Asiatica (Map of Ottoman Anatolia, Armenia, Georgia, Mesopotamia, Syria and Arabia), Nuremberg 1771 hand-colored map (Polona ZZK 9 559)',
		description_en=(
			'Large 18th-century hand-colored copperplate map "Turcia Asiatica exhibens Natoliam Modernam..." published '
			'by Homann Heirs in Nuremberg in 1771, depicting Ottoman Asia Minor, Georgia, Armenia, Mesopotamia, Syria, '
			'northern Arabia, and the Black and Aegean Seas.'
		),
		categories=('Old maps of the Ottoman Empire', 'Old maps of Turkey'),
		use_artwork_template=False,
		author_override='Homann Heirs (Nuremberg)',
		date_override='1771',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=31,
		stem='Karl Heinrich Beichling - Interior of the Palatine Chapel in Palermo (Das Innere der Hofkapelle in Palermo), 1836 architectural engraving (Polona G.11011-II)',
		description_en=(
			'Nineteenth-century architectural engraving by Karl Heinrich Beichling (1803–1876) titled "Das Innere '
			'der Hofkapelle in Palermo", showcasing the Arab-Norman-Byzantine mosaics, pointed arches, and marble '
			'ambon of the Cappella Palatina in Palermo, 1836.'
		),
		categories=('Palermo in art', '19th-century engravings'),
		author_override='Karl Heinrich Beichling (1803–1876)',
		date_override='1836',
	),
	CuratedBatch28Item(
		seq=32,
		stem='Matthaus Merian - Persia sive Sophorum Regnum (Map of Safavid Persia), Frankfurt am Main ca. 1640 copperplate map (Polona ZZK 1 578)',
		description_en=(
			'Seventeenth-century copperplate map of Safavid Iran titled "Persia sive Sophorum Regnum" by Swiss-German '
			'engraver and publisher Matthäus Merian (1593–1650), Frankfurt am Main, circa 1640, showing the Caspian '
			'Sea, Persian Gulf, and decorative Persian royal figures around the title cartouche.'
		),
		categories=('Old maps of Iran', 'Matthäus Merian'),
		use_artwork_template=False,
		author_override='Matthäus Merian (1593–1650)',
		date_override='circa 1640',
	),
	CuratedBatch28Item(
		seq=33,
		stem='Bonanno Pisano bronze doors of Pisa Cathedral (Porta di San Ranieri), 1705 detailed engraving (Polona G.32087-WAF.350)',
		description_en=(
			'Detailed 1705 architectural copperplate engraving reproducing all twenty-four Romanesque relief panels '
			'of Bonanno Pisano\'s 12th-century bronze Porta di San Ranieri of Pisa Cathedral (Wilanów Album collection).'
		),
		categories=('Porta di San Ranieri',),
		author_override='Unknown early 18th-century Italian engraver',
		date_override='1705',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=34,
		stem='Ranieri Grassi - Hand-colored interior perspective of the Camposanto Monumentale in Pisa (Veduta interna del Campo-Santo di Pisa), ca. 1820-1850 engraving (Polona G.9187-I)',
		description_en=(
			'Hand-colored perspective engraving by Pisan artist and historian Ranieri Grassi (d. 1850) titled "Veduta '
			'interna del Campo-Santo di Pisa", illustrating the Gothic tracery arcades, frescoed walls, and Roman '
			'sarcophagi of the Camposanto Monumentale in Pisa.'
		),
		categories=('Camposanto monumentale',),
		author_override='Ranieri Grassi (died 1850)',
		date_override='circa 1820–1850',
	),
	CuratedBatch28Item(
		seq=35,
		stem='Carlo Naya - Pre-WWII albumen photograph of the Triumph of Death fresco in the Camposanto Monumentale of Pisa, ca. 1870 photograph (Polona F.18067-AFF.IV-4)',
		description_en=(
			'High-resolution ca. 1870 archival albumen photograph by pioneer Venetian photographer Carlo Naya '
			'(1816–1882) documenting the 14th-century "Triumph of Death" fresco by Buonamico Buffalmacco inside the '
			'Camposanto Monumentale of Pisa decades before its severe damage in World War II (1944).'
		),
		categories=('Camposanto monumentale', 'Carlo Naya'),
		use_artwork_template=False,
		author_override='Carlo Naya (1816–1882)',
		date_override='circa 1870',
	),
	CuratedBatch28Item(
		seq=36,
		stem='Johan Fredrik Martin - Karlberg Royal Palace in Stockholm (Le Chateau Royal Carlberg), ca. 1810 hand-colored etching (Polona R.4388)',
		description_en=(
			'Hand-colored Swedish landscape print by master printmaker Johan Fredrik Martin (1755–1816) titled "Le '
			'Château Royal Carlberg", depicting Karlberg Palace across the waterfront of Stockholm, circa 1810.'
		),
		categories=('Karlbergs slott', 'Johan Fredrik Martin', 'Stockholm in art'),
		author_override='Johan Fredrik Martin (1755–1816)',
		date_override='circa 1810',
	),
	CuratedBatch28Item(
		seq=37,
		stem='Panorama of Stockholm in the 19th century (Stockholm au 19e siecle), ca. 1831-1850 lithograph (Polona G.34580)',
		description_en=(
			'Mid-19th-century panoramic view titled "Stockholm au 19e siècle" showing the Royal Palace, Riddarholmen, '
			'and sailing ships across the Stockholm harbor, published 1831–1850.'
		),
		categories=('Stockholm in art',),
		author_override='Unknown 19th-century artist',
		date_override='1831–1850',
		allow_anonymous_override=True,
	),
	CuratedBatch28Item(
		seq=38,
		stem='Historical reconstruction view of Renaissance Stockholm in 1568-1589 (Stockholm de 1568 a 1589), ca. 1831-1850 lithograph (Polona G.34572)',
		description_en=(
			'Mid-19th-century historical topographical print titled "Stockholm de 1568 à 1589" depicting Renaissance '
			'Stockholm with Tre Kronor Castle and medieval spires during the reign of King John III of Sweden, '
			'published 1831–1850.'
		),
		categories=('Stockholm in art',),
		author_override='Unknown 19th-century artist',
		date_override='1831–1850',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 28 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 28 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 28 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH28_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH28_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH28_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH28_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 28,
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
			f'UPLOADED [{order:02d}/{len(BATCH28_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 28,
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
		print(f'BATCH 28 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

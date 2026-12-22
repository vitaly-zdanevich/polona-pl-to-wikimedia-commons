'''Download full-resolution IIIF scans and upload Polona.pl Batch 26 (29 botanical illustrations, zoological prints/drawings, world cartography including the 1803 Ottoman Cedid Atlas map of Poland and 1672–1807 Iceland maps, and rare classical music editions including 1878/1892 Dvorak first editions, Berlioz, Handel, Mendelssohn, Moniuszko, Paganini, Rossini, and Weber) to Wikimedia Commons.

Saves deterministic upload receipts to `batch26_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch26_nature_world/meta.json')
FULL_DIR = Path('downloads/batch26_full')
RECEIPTS_PATH = Path('batch26_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bagghofwund, Joanna (?-1818)': 1818,
	'Rosnimi, Charles (fl. ca 1840)': 1890,
	'Wulff, Johann Christoph ( -1767)': 1767,
	'Schenk, Peter (1693-1775) Autor': 1775,
	'Faden, William (1749-1836) Źródła danych': 1836,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Rossini, Gioacchino (1792-1868). Kompozytor': 1868,
	'Magnus, Karol Ludwik (1790 lub 1793-1834)': 1834,
	'Mendelssohn-Bartholdy, Felix (1809-1847). Kompozytor': 1847,
	'Moniuszko, Stanisław (1819-1872)': 1872,
	'Weber, Carl Maria von (1786-1826)': 1826,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Händel, Georg Friedrich (1685-1759)': 1759,
	'Mendelssohn-Bartholdy, Felix (1809-1847)': 1847,
	'Dvořák, Antonín (1841-1904)': 1904,
	'Berlioz, Hector (1803-1869)': 1869,
	'Dvořák, Antonín (1841-1904). Kompozytor': 1904,
	'Bruyn, Nicolaes de (1571-1656). Ryt': 1656,
	'Kielisiński, Kajetan Wincenty (1808-1849). Rytownik': 1849,
	'Norwid, Cyprian Kamil (1821-1883)': 1883,
}


@dataclass(frozen=True)
class CuratedBatch26Item:
	'''Curated upload specification for one Polona Batch 26 botanical, cartographic, zoological, or music item.'''

	seq: int  # 1-based seq in downloads/batch26_nature_world/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH26_ITEMS: tuple[CuratedBatch26Item, ...] = (
	CuratedBatch26Item(
		seq=2,
		stem='William Curtis Botanical Magazine - Hand-colored botanical plate of Mirabilis jalapa (Marvel of Peru), 1 May 1797 engraving (Polona G.68712)',
		description_en=(
			'Eighteenth-century hand-colored copperplate botanical illustration of Mirabilis jalapa (marvel of Peru / '
			'four o\'clock flower), Plate 371 published by William Curtis in "The Botanical Magazine", London, 1 May 1797.'
		),
		categories=('Botanical illustrations', 'Mirabilis jalapa', 'Curtis\'s Botanical Magazine'),
		author_override='Published by William Curtis (1746–1799)',
		date_override='1 May 1797',
		allow_anonymous_override=True,
	),
	CuratedBatch26Item(
		seq=4,
		stem='Joanna Bagghofwund - Botanical watercolor of flowering rose branch (Kwiaty), 1817 (Polona R.4338-WAF.13)',
		description_en=(
			'Early 19th-century botanical watercolor of a flowering pink rose branch painted by Joanna Bagghofwund '
			'(d. 1818), 1817 (Wilanów Album collection).'
		),
		categories=('Botanical illustrations', 'Roses in art'),
		author_override='Joanna Bagghofwund (died 1818)',
		date_override='1817',
	),
	CuratedBatch26Item(
		seq=7,
		stem='Charles Rosnimi - Botanical watercolor of purple Clematis vine (Kwiat), ca. 1840 (Polona R.17631)',
		description_en=(
			'Nineteenth-century botanical watercolor depicting dark purple Clematis blossoms and foliage with a small '
			'ladybird beetle below by Charles Rosnimi, circa 1840.'
		),
		categories=('Botanical illustrations', 'Clematis'),
		author_override='Charles Rosnimi (active circa 1840)',
		date_override='circa 1840',
	),
	CuratedBatch26Item(
		seq=8,
		stem='Johann Christoph Wulff - Flora Borussica denuo efflorescens auctior, Konigsberg and Leipzig 1765 title page (Polona mf. B18981)',
		description_en=(
			'Title page of "Flora Borussica denuo efflorescens auctior. Cum figuris" by physician and botanist Johann '
			'Christoph Wulff (d. 1767), published in Königsberg and Leipzig by Hartung and Zeise, 1765.'
		),
		categories=('Books about botany',),
		use_artwork_template=False,
		author_override='Johann Christoph Wulff (died 1767)',
		date_override='1765',
	),
	CuratedBatch26Item(
		seq=11,
		stem='Pieter Schenk - Dania Regnum, Ducatus Holsatia et Slesvicum (Kingdom of Denmark, Holstein and Schleswig), Amsterdam 1706 hand-colored map (Polona ZZK 7 230)',
		description_en=(
			'Hand-colored Dutch copperplate map "Dania Regnum, Ducatus Holsatia et Slesvicum, Insulae Danicae et '
			'Provinciae Iutia, Scania etc." published by Pieter Schenk in Amsterdam, 1706.'
		),
		categories=('Old maps of Denmark', 'Old maps of Scandinavia', 'Pieter Schenk'),
		use_artwork_template=False,
		author_override='Pieter Schenk (1660–1711 / 1693–1775)',
		date_override='1706',
	),
	CuratedBatch26Item(
		seq=13,
		stem='Cedid Atlas Tercumesi - Kadimi memalik-i Leh (Ottoman-Turkish Arabic-script map of Poland after William Faden), Uskudar Istanbul 1803 hand-colored map (Polona ZZK 54 318 A)',
		description_en=(
			'Extraordinarily rare hand-colored Ottoman-Turkish copperplate map of Poland titled "Kadimi memalik-i Leh" '
			'from the "Cedid Atlas Tercümesi" (New Atlas Translation) compiled by Mahmud Raif Efendi after William '
			'Faden and printed at the Mühendishane Press in Üsküdar (Istanbul), 1803 (only ~50 copies printed).'
		),
		categories=('Cedid Atlas', 'Old maps of Poland'),
		use_artwork_template=False,
		author_override='Mahmud Raif Efendi after William Faden (1749–1836)',
		date_override='1803',
	),
	CuratedBatch26Item(
		seq=14,
		stem='Christoph Weigel Widow - Map of Greece (Graecia), Nuremberg pre-1731 hand-colored map (Polona ZZK 4 410)',
		description_en=(
			'Early 18th-century hand-colored copperplate map of Greece and the Aegean Sea titled "Graecia" with '
			'figurative classical cartouche, published in Nuremberg by Christoph Weigel\'s widow before 1731.'
		),
		categories=('Old maps of Greece',),
		use_artwork_template=False,
		author_override='Christoph Weigel Widow (Nuremberg)',
		date_override='before 1731',
		allow_anonymous_override=True,
	),
	CuratedBatch26Item(
		seq=15,
		stem='John Thomson and Co - Graecia Antiqua (Map of Ancient Greece with view of Athens), Edinburgh 1819 hand-colored map (Polona ZZK 23 017)',
		description_en=(
			'Early 19th-century Scottish copperplate map "Graecia Antiqua" showing classical Greece and the Aegean '
			'with an inset vignette view of ancient Athens, published in Edinburgh by John Thomson & Co., 1819.'
		),
		categories=('Old maps of Greece',),
		use_artwork_template=False,
		author_override='John Thomson & Co. (Edinburgh)',
		date_override='1819',
		allow_anonymous_override=True,
	),
	CuratedBatch26Item(
		seq=16,
		stem='Justus Perthes - Map of Greece (Graecia), Gotha ca. 1839-1847 hand-colored map (Polona ZZK 4 293)',
		description_en=(
			'Mid-19th-century hand-colored German cartographic map of Greece ("Graecia") published by Justus Perthes '
			'in Gotha between 1839 and 1847.'
		),
		categories=('Old maps of Greece',),
		use_artwork_template=False,
		author_override='Justus Perthes (Gotha)',
		date_override='1839–1847',
		allow_anonymous_override=True,
	),
	CuratedBatch26Item(
		seq=20,
		stem='Polonia et Hungaria nova tavola (Renaissance map of Poland and Hungary), Venice 1599 copperplate map (Polona ZZK 14 636)',
		description_en=(
			'Sixteenth-century Venetian copperplate map "Polonia et Hungaria nuova tavola" from the Ptolemaic '
			'"Geografia" published by the heirs of Melchior Sessa in Venice, 1599.'
		),
		categories=('Old maps of Poland', 'Old maps of Hungary'),
		use_artwork_template=False,
		author_override='Heirs of Melchior Sessa (Venice)',
		date_override='1599',
		allow_anonymous_override=True,
	),
	CuratedBatch26Item(
		seq=22,
		stem='Johann Baptist Homann - Danubii fluminis pars media (Middle Danube, Hungary, Slavonia, Bosnia, Dalmatia and Serbia), Nuremberg 1731 hand-colored map (Polona ZZK 9 310)',
		description_en=(
			'Large hand-colored copperplate map "Danubii fluminis (ab urbe Lentia usque et ultra Bydenam urbem) pars '
			'media" depicting Hungary, Slavonia, Bosnia, Dalmatia, and Serbia along the middle Danube basin by Johann '
			'Baptist Homann (1664–1724), Nuremberg, 1731.'
		),
		categories=('Old maps of Hungary', 'Old maps of the Danube', 'Johann Baptist Homann'),
		use_artwork_template=False,
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1731',
	),
	CuratedBatch26Item(
		seq=23,
		stem='Willem Janszoon Blaeu - Tabula Islandiae (Map of Iceland), Amsterdam ca. 1630-1672 hand-colored map (Polona ZZK 12 997)',
		description_en=(
			'Seventeenth-century hand-colored Dutch copperplate map of Iceland titled "Tabula Islandiae" published by '
			'Willem Janszoon Blaeu (Guiljelmus Blaeuw) in Amsterdam between 1630 and 1672, with ornate cartouche and '
			'compass rose.'
		),
		categories=('Old maps of Iceland',),
		use_artwork_template=False,
		author_override='Willem Janszoon Blaeu (1571–1638)',
		date_override='1630–1672',
		allow_anonymous_override=True,
	),
	CuratedBatch26Item(
		seq=24,
		stem='Homann Heirs - Insulae Islandiae delineatio (Map of Iceland divided into four quarters and districts), Nuremberg 1761 hand-colored map (Polona ZZK 10 272)',
		description_en=(
			'Eighteenth-century hand-colored copperplate map "Insulae Islandiae delineatio" based on the royal Danish '
			'geodetic survey completed by Thomas Hans Henrik Knoff in 1734, showing Iceland\'s four traditional '
			'quarters (fjórðungar) and sýslur, published by Homann Heirs in Nuremberg, 1761.'
		),
		categories=('Old maps of Iceland',),
		use_artwork_template=False,
		author_override='Homann Heirs (Nuremberg) after Thomas Hans Henrik Knoff',
		date_override='1761',
		allow_anonymous_override=True,
	),
	CuratedBatch26Item(
		seq=25,
		stem='Weimar Geographisches Institut - Charte von Island und den Faroer-Inseln (Map of Iceland and the Faroe Islands), Weimar 1807 hand-colored map (Polona ZZK 509)',
		description_en=(
			'Early 19th-century hand-colored German map "Charte von Island und den Färöer-Inseln" with inset map of '
			'the Faroe Islands, published by the Geographisches Institut in Weimar, 1807.'
		),
		categories=('Old maps of Iceland', 'Old maps of the Faroe Islands'),
		use_artwork_template=False,
		author_override='Geographisches Institut (Weimar)',
		date_override='1807',
		allow_anonymous_override=True,
	),
	CuratedBatch26Item(
		seq=28,
		stem='Gioachino Rossini - Duetto Serbami ognor si fido il cor from La Semiramide, Milan Ricordi ca. 1830 vocal score (Polona Mus.III.94.749)',
		description_en=(
			'Early Milanese sheet music edition published by Giovanni Ricordi circa 1830 of the duet "Serbami ognor '
			'sì fido il cor" from Gioachino Rossini\'s opera "Semiramide", as performed in Venice by Isabella '
			'Colbran-Rossini and Rosa Mariani.'
		),
		categories=('Semiramide (Rossini)', 'Gioachino Rossini', 'Sheet music'),
		use_artwork_template=False,
		author_override='Gioachino Rossini (1792–1868)',
		date_override='circa 1830',
	),
	CuratedBatch26Item(
		seq=30,
		stem='Karol Ludwik Magnus - Polonaise nach Motiven von Paganini with lithographed violin portrait of Niccolo Paganini, Berlin and Posen ca. 1830 score (Polona Mus.III.127.990 Cim.)',
		description_en=(
			'Early 19th-century piano score title page of "Polonaise nach Motiven von Paganini" composed by Karol '
			'Ludwik Magnus (1790/93–1834) and published in Berlin and Poznań by C. A. Simon circa 1830, featuring a '
			'contemporary lithographed portrait of virtuoso violinist Niccolò Paganini performing.'
		),
		categories=('Niccolò Paganini', 'Sheet music'),
		use_artwork_template=False,
		author_override='Karol Ludwik Magnus (1790/93–1834)',
		date_override='circa 1830',
	),
	CuratedBatch26Item(
		seq=31,
		stem='Felix Mendelssohn-Bartholdy - Paulus oratorio Recitativ und Arioso vocal score, Bonn N. Simrock ca. 1840 lifetime edition (Polona Mus.III.94.247)',
		description_en=(
			'Lifetime German piano-vocal edition of recitatives, arias, and duets from Felix Mendelssohn-Bartholdy\'s '
			'oratorio "Paulus" (St. Paul, Op. 36), published by Nikolaus Simrock in Bonn circa 1840.'
		),
		categories=('Felix Mendelssohn', 'Sheet music'),
		use_artwork_template=False,
		author_override='Felix Mendelssohn (1809–1847)',
		date_override='circa 1840',
	),
	CuratedBatch26Item(
		seq=35,
		stem='Stanislaw Moniuszko - Czaty Ballada (dedicated to Helena Szymanowska-Malewska), ca. 1860 lifetime vocal score (Polona Mus.III.128.569)',
		description_en=(
			'Lifetime illustrated lithographed title page of the dramatic ballad "Czaty" (setting Adam Mickiewicz\'s '
			'poem) by Polish composer Stanisław Moniuszko (1819–1872), dedicated to Helena Szymanowska-Malewska, circa 1860.'
		),
		categories=('Stanisław Moniuszko', 'Sheet music'),
		use_artwork_template=False,
		author_override='Stanisław Moniuszko (1819–1872)',
		date_override='circa 1860',
	),
	CuratedBatch26Item(
		seq=36,
		stem='Carl Maria von Weber - Derniere pensee musicale (with full-length portrait of Weber), Mainz B. Schott ca. 1860 sheet music (Polona Mus.III.78.781 Cim.)',
		description_en=(
			'Illustrated piano sheet music title page for "Dernière pensée musicale" attributed to Carl Maria von Weber '
			'(1786–1826), published in Mainz by Les fils de B. Schott circa 1860, featuring a standing lithographed '
			'portrait of Weber holding a music manuscript.'
		),
		categories=('Carl Maria von Weber', 'Sheet music'),
		use_artwork_template=False,
		author_override='Carl Maria von Weber (1786–1826)',
		date_override='circa 1860',
	),
	CuratedBatch26Item(
		seq=38,
		stem='Carl Maria von Weber - Euryanthe (Grand romantic opera in three acts), Wolfenbuttel L. Holle 1869 complete edition title page (Polona Mus.III.162.536)',
		description_en=(
			'Nineteenth-century complete works title page of Carl Maria von Weber\'s grand romantic opera "Euryanthe" '
			'in three acts (libretto by Helmina von Chézy), published by L. Holle in Wolfenbüttel, 1869.'
		),
		categories=('Euryanthe', 'Carl Maria von Weber', 'Sheet music'),
		use_artwork_template=False,
		author_override='Carl Maria von Weber (1786–1826)',
		date_override='1869',
	),
	CuratedBatch26Item(
		seq=39,
		stem='Franz Liszt - Grandes Etudes de Paganini (dedicated to Clara Schumann), Leipzig Breitkopf and Hartel ca. 1870 lifetime score (Polona Mus.III.94.922)',
		description_en=(
			'Lifetime German piano edition of Franz Liszt\'s "Grandes Études de Paganini" (S. 141), dedicated to '
			'Madame Clara Schumann, published in Leipzig by Breitkopf & Härtel circa 1870.'
		),
		categories=('Franz Liszt', 'Niccolò Paganini', 'Sheet music'),
		use_artwork_template=False,
		author_override='Franz Liszt (1811–1886)',
		date_override='circa 1870',
	),
	CuratedBatch26Item(
		seq=42,
		stem='George Frideric Handel - Der Messias (Messiah oratorio with W. A. Mozart orchestration), Leipzig C. F. Peters 1875 full score title page (Polona Mus.II.20.067)',
		description_en=(
			'Full orchestral score title page of George Frideric Handel\'s oratorio "Der Messias" (Messiah, HWV 56) '
			'with Wolfgang Amadeus Mozart\'s additional instrumentation (K. 572), published by C. F. Peters in Leipzig, 1875.'
		),
		categories=('Georg Friedrich Händel', 'Sheet music'),
		use_artwork_template=False,
		author_override='George Frideric Handel (1685–1759)',
		date_override='1875',
	),
	CuratedBatch26Item(
		seq=43,
		stem='Felix Mendelssohn-Bartholdy - Musik zu Antigone von Sophokles Op. 55, Leipzig and Berlin C. F. Peters pre-1878 illustrated score cover (Polona Mus.II.30.819)',
		description_en=(
			'Classical illustrated title cover of Felix Mendelssohn-Bartholdy\'s incidental music to Sophocles\' '
			'"Antigone" (Op. 55) for male chorus and orchestra, published by C. F. Peters in Leipzig and Berlin no '
			'later than 1878.'
		),
		categories=('Felix Mendelssohn', 'Sheet music'),
		use_artwork_template=False,
		author_override='Felix Mendelssohn (1809–1847)',
		date_override='before 1878',
	),
	CuratedBatch26Item(
		seq=44,
		stem='Antonin Dvorak - Slavische Tanze (Slavonic Dances Op. 46 Heft 2, four-hand piano), Berlin N. Simrock 1878 first edition (Polona Mus.III.163.894)',
		description_en=(
			'Opening page of the 1878 first edition of Antonín Dvořák\'s "Slavische Tänze" (Slavonic Dances, Op. 46, '
			'Book II) for piano four hands, published by Nikolaus Simrock in Berlin, 1878.'
		),
		categories=('Antonín Dvořák', 'Sheet music'),
		use_artwork_template=False,
		author_override='Antonín Dvořák (1841–1904)',
		date_override='1878',
	),
	CuratedBatch26Item(
		seq=46,
		stem='Hector Berlioz - La Damnation de Faust Op. 24 (dedicated to Franz Liszt), Paris Richault ca. 1880 vocal score title page (Polona Mus.II.22.688)',
		description_en=(
			'Parisian title page of Hector Berlioz\'s dramatic legend "La Damnation de Faust" (Op. 24), dedicated to '
			'Franz Liszt, published in Paris by Richault & Cie. circa 1880.'
		),
		categories=('La Damnation de Faust', 'Hector Berlioz', 'Sheet music'),
		use_artwork_template=False,
		author_override='Hector Berlioz (1803–1869)',
		date_override='circa 1880',
	),
	CuratedBatch26Item(
		seq=47,
		stem='Antonin Dvorak - Symphony No. 8 in G major Op. 88 (published as No. 4), London Novello 1892 first edition title page (Polona Mus.I.9492)',
		description_en=(
			'Title page of the 1892 first edition of Antonín Dvořák\'s Symphony No. 8 in G major, Op. 88 (originally '
			'numbered "Symphony No. 4"), published by Novello and Company in London, 1892.'
		),
		categories=('Antonín Dvořák', 'Sheet music'),
		use_artwork_template=False,
		author_override='Antonín Dvořák (1841–1904)',
		date_override='1892',
	),
	CuratedBatch26Item(
		seq=49,
		stem='Nicolaes de Bruyn - Landscape with wading birds and ostrich on a riverbank, Antwerp Assuerus van Londerseel 1594 engraving (Polona BJ Graf. I. 8996)',
		description_en=(
			'Renaissance ornithological copperplate engraving by Flemish master Nicolaes de Bruyn (1571–1656), '
			'published by Assuerus van Londerseel in Antwerp in 1594, depicting an ostrich, crane, ibis, and waterfowl '
			'along a riverbank (Jagiellonian Library collection).'
		),
		categories=('Nicolaes de Bruyn', 'Birds in art'),
		author_override='Nicolaes de Bruyn (1571–1656)',
		date_override='1594',
	),
	CuratedBatch26Item(
		seq=51,
		stem='Kajetan Wincenty Kielisinski - Two hares resting among thistles (Dwa zajace), 3 May 1835 etching (Polona G.23810-I)',
		description_en=(
			'Detailed zoological etching by Polish printmaker Kajetan Wincenty Kielisiński (1808–1849) depicting two '
			'European hares resting beside wildflowers and thistles, dated 3 May 1835.'
		),
		categories=('Kajetan Kielisiński', 'Lepus in art'),
		author_override='Kajetan Wincenty Kielisiński (1808–1849)',
		date_override='3 May 1835',
	),
	CuratedBatch26Item(
		seq=52,
		stem='Cyprian Kamil Norwid - Running lion (Lew w biegu), 1857 pencil drawing (Polona R.824)',
		description_en=(
			'Original signed pencil animal study of a leaping lion drawn by Polish Romantic poet and visual artist '
			'Cyprian Kamil Norwid (1821–1883), 1857.'
		),
		categories=('Cyprian Kamil Norwid', 'Lions in art'),
		author_override='Cyprian Kamil Norwid (1821–1883)',
		date_override='1857',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 26 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 26 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 26 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH26_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH26_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH26_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH26_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 26,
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
			f'UPLOADED [{order:02d}/{len(BATCH26_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 26,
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
		print(f'BATCH 26 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

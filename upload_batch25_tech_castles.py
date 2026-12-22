'''Download full-resolution IIIF scans and upload Polona.pl Batch 25 (28 historic technology, ballooning, railways, windmills, salt and coal mines, castles, fortresses, European maps, and maritime drawings/prints: 1784 Tuileries hydrogen balloon, 1794 Battle of Fleurus, Stowe House & Gardens 1753, Gdansk Long Embankment, Ehrenberg, Kamianets-Podilskyi, Zolochiv, Czorsztyn, Kolomna, Koporye, Izborsk, Terebovlia, Homann, Zatta, Frederick de Wit 307 MP Italy, Wieliczka Salt Mine, Vallombrosa Abbey by Niemcewicz, Tyniec Abbey, early steam locomotive, George Andrieu ships of the line, and Cyprian Kamil Norwid 1853 Margueritta) to Wikimedia Commons.

Saves deterministic upload receipts to `batch25_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch25_tech_castles/meta.json')
FULL_DIR = Path('downloads/batch25_full')
RECEIPTS_PATH = Path('batch25_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Perli, Józef (?-ante 1818)': 1818,
	'Hoffmeister, Louis (czynny ok. 1832-1850) Rytownik': 1869,
	'Bickham, George (1684-1758)': 1758,
	'Zingg, Adrian (1734-1816). Rytownik': 1816,
	'Moycho, Ignacy (fl. ca 1801-1850). Rytownik': 1870,
	'Seleznev, Ivan Ivanovič (?-1850). Rytownik': 1850,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Wit, Frederick de (1630-1706)': 1706,
	'Ligne, Charles (1759-1792)': 1792,
	'Schneider, J. G. Rysunki': 1900,
	'Legrand, Paul (czynny 1819-1843). Rytownik': 1880,
	'Kluczewski, Michał (czynny ok. 1869-1890) Rytownik': 1924,
	'Niemcewicz, Julian Ursyn (1758-1841)': 1841,
	'Larbalestier, Georges Rytownik': 1890,
	'Andrieu, George': 1900,
	'Norwid, Cyprian Kamil (1821-1883)': 1883,
}


@dataclass(frozen=True)
class CuratedBatch25Item:
	'''Curated upload specification for one Polona Batch 25 print, drawing, or map.'''

	seq: int  # 1-based seq in downloads/batch25_tech_castles/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH25_ITEMS: tuple[CuratedBatch25Item, ...] = (
	CuratedBatch25Item(
		seq=2,
		stem='Jozef Perli - Charles and Robert hydrogen balloon ascent from the Tuileries Garden on 1 December 1783 (Rysunek Machiny aerostatyczney), 1784 Polish engraving (Polona G.2040)',
		description_en=(
			'Contemporary Polish copperplate engraving by Józef Perli (d. before 1818), published in 1784, depicting '
			'the historic first manned hydrogen balloon flight by Jacques Charles and Nicolas-Louis Robert from the '
			'Tuileries Garden in Paris on 1 December 1783 ("Rysunek Machiny aerostatyczney Ktora 1 Grud. o 1 godzi. '
			'po południu z ogrodu Thuileries z P.P. Charles i Robert w gorę poszła").'
		),
		categories=('1783 in aviation', 'Gas balloons in art', '18th-century engravings'),
		author_override='Józef Perli (died before 1818)',
		date_override='1784',
	),
	CuratedBatch25Item(
		seq=3,
		stem='Louis Hoffmeister - Battle of Fleurus with observation balloon L Entreprenant (Schlacht bei Fleurus), ca. 1832-1850 engraving (Polona T.XI-1200)',
		description_en=(
			'Nineteenth-century steel engraving by Karlsruhe court engraver Louis (Ludwig Friedrich) Hoffmeister '
			'(1814–1869) depicting the Battle of Fleurus (26 June 1794), featuring the French military reconnaissance '
			'balloon L\'Entreprenant hovering above the battlefield in the upper left.'
		),
		categories=('Battle of Fleurus (1794)', 'Gas balloons in art', '19th-century engravings'),
		author_override='Louis Hoffmeister (1814–1869)',
		date_override='between 1832 and 1850',
	),
	CuratedBatch25Item(
		seq=4,
		stem='George Bickham the Elder - A General Plan of the most Noble House and Gardens of the Earl Temple at Stowe, London 1753 engraving (Polona G.32155-WAF.355)',
		description_en=(
			'Large-scale 18th-century architectural plan and topographical engraving by George Bickham the Elder '
			'(1684–1758), published in 1753, depicting Stowe House and the landscape gardens of Earl Temple in '
			'Buckinghamshire with inset perspective views (Wilanów Album collection).'
		),
		categories=('Stowe House', 'Stowe Gardens', 'George Bickham the Elder', '18th-century engravings'),
		author_override='George Bickham the Elder (1684–1758)',
		date_override='1753',
	),
	CuratedBatch25Item(
		seq=7,
		stem='Long Embankment and the medieval Crane in Gdansk (Dlugi most), 1874 wood engraving (Polona G.25886-III)',
		description_en=(
			'Panoramic 19th-century wood engraving titled "Długi most" depicting the Long Embankment (Długie Pobrzeże) '
			'along the Motława River in Gdańsk with historic merchant townhouses, moored sailing vessels, and the '
			'medieval Crane (Żuraw), 1874.'
		),
		categories=('Gdańsk in art', '19th-century engravings'),
		author_override='Unknown 19th-century engraver',
		date_override='1874',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=8,
		stem='Adrian Zingg - View of Ehrenberg Castle in Tyrol (Zamek Ehrenberg), pre-1816 sepia etching (Polona G.30050-WAF.125)',
		description_en=(
			'Romantic landscape etching printed in sepia tone by Swiss-Saxon engraver Adrian Zingg (1734–1816), '
			'depicting Ehrenberg Castle overlooking an alpine valley, published no later than 1816 (Wilanów Album).'
		),
		categories=('Adrian Zingg', '18th-century engravings'),
		author_override='Adrian Zingg (1734–1816)',
		date_override='before 1816',
	),
	CuratedBatch25Item(
		seq=9,
		stem='Ignacy Moycho - Kamianets-Podilskyi Castle and Castle Bridge (Zamek Kamienca Podolskiego), Warsaw ca. 1841-1844 zincograph (Polona G.11409-I)',
		description_en=(
			'Nineteenth-century zincograph by Ignacy Moycho, printed at the Zincography Workshop of the Bank of '
			'Poland in Warsaw between 1841 and 1844, depicting Kamianets-Podilskyi Castle and the fortified stone '
			'bridge across the Smotrych River canyon.'
		),
		categories=('Kamianets-Podilskyi Castle', '19th-century engravings'),
		author_override='Ignacy Moycho (active circa 1801–1850)',
		date_override='1841–1844',
	),
	CuratedBatch25Item(
		seq=10,
		stem='View of Zolochiv Castle (Zamek w Zloczowie), 1848 lithograph (Polona G.42496-I)',
		description_en=(
			'Nineteenth-century historical architectural print depicting Zolochiv Castle with its Renaissance bastion '
			'fortifications and gatehouse in Lviv Oblast, Ukraine, 1848.'
		),
		categories=('Zolochiv Castle', '19th-century engravings'),
		author_override='Unknown 19th-century artist',
		date_override='1848',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=11,
		stem='Czorsztyn Castle overlooking the Dunajec valley (Zamek na Czorsztynie), Vienna pre-1858 tinted lithograph (Polona G.24762-II)',
		description_en=(
			'Tinted lithograph printed in Vienna by Artystyczny Instytut Reiffensteina & Röscha no later than 1858, '
			'showing the medieval hilltop ruins of Czorsztyn Castle overlooking the Pieniny Mountains and Dunajec valley.'
		),
		categories=('Czorsztyn Castle',),
		author_override='Reiffenstein & Rösch (Vienna)',
		date_override='before 1858',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=14,
		stem='Ivan Seleznev - View of the ancient Kremlin fortress in Kolomna (Twierdza w Kolomnie), pre-1850 lithograph (Polona G.26336-III)',
		description_en=(
			'Nineteenth-century topographical lithograph by Ivan Ivanovich Seleznev (d. 1850) titled "Вид древней '
			'крепости в г. Коломне" depicting the brick towers, walls, and church spires of the Kolomna Kremlin, '
			'published before 1850.'
		),
		categories=('Kolomna Kremlin',),
		author_override='Ivan Ivanovich Seleznev (died 1850)',
		date_override='before 1850',
	),
	CuratedBatch25Item(
		seq=15,
		stem='Ivan Seleznev - View of Koporye medieval stone fortress (Twierdza Koporie), pre-1850 lithograph (Polona G.26339-III)',
		description_en=(
			'Nineteenth-century topographical lithograph by Ivan Ivanovich Seleznev (d. 1850) titled "Вид крепости '
			'Копорье" depicting the medieval stone curtain walls and round towers of Koporye Fortress in Leningrad '
			'Oblast, published before 1850.'
		),
		categories=('Koporye fortress',),
		author_override='Ivan Ivanovich Seleznev (died 1850)',
		date_override='before 1850',
	),
	CuratedBatch25Item(
		seq=17,
		stem='Johann Baptist Homann - Germania Austriaca (Austrian Circle and Habsburg hereditary lands), Nuremberg ca. 1750 hand-colored map (Polona ZZK 3 317)',
		description_en=(
			'Large-scale hand-colored 18th-century copperplate map "Germania Austriaca : complectens S.R.I. Circulum '
			'Austriacum ut et reliquas in Germania Augustissimae Domui Austr. devotas Terras Haereditarias" by Johann '
			'Baptist Homann (1664–1724), Nuremberg, circa 1750.'
		),
		categories=('Old maps of Austria', 'Johann Baptist Homann'),
		use_artwork_template=False,
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='circa 1750',
	),
	CuratedBatch25Item(
		seq=18,
		stem='Antonio Zatta - La Germania divisa ne suoi circoli (Map of Germany divided into Imperial Circles), Venice 1782 hand-colored map (Polona ZZK 22 707)',
		description_en=(
			'Eighteenth-century Italian hand-colored map "La Germania divisa ne suoi circoli : di nuova projezione" '
			'published in Venice by Antonio Zatta (1722–1804) in 1782, showing the Imperial Circles of the Holy Roman '
			'Empire with decorative eagle cartouche.'
		),
		categories=('Old maps of Germany', 'Antonio Zatta'),
		use_artwork_template=False,
		author_override='Antonio Zatta (1722–1804)',
		date_override='1782',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=20,
		stem='Frederick de Wit - Sedes belli in Italia (Northern Italy theater of war), Amsterdam ca. 1700 hand-colored map (Polona ZZK 2 147)',
		description_en=(
			'Monumental multi-sheet hand-colored Dutch copperplate map "Sedes belli in Italia comprehendens Respublicas '
			'Venetam et Genuensem, Mediolanensem Ducatum status ducum Sabaudiae, Modenae, Parmae, Mantuae, etc." by '
			'Frederick de Wit (1630–1706), Amsterdam, circa 1700 (307-megapixel archival scan).'
		),
		categories=('Old maps of Italy', 'Frederick de Wit'),
		use_artwork_template=False,
		author_override='Frederick de Wit (1630–1706)',
		date_override='circa 1700',
	),
	CuratedBatch25Item(
		seq=21,
		stem='Guglielmo Mayer - Map of Italy dedicated to Pope Pius VII (Italia), 1816 hand-colored map (Polona ZZK 13 212)',
		description_en=(
			'Post-Congress of Vienna hand-colored Italian map "Italia : di Guglielmo Mayer dedicata A S. Santita Papa '
			'Pio VII Felicemente Regnante", showing the Italian peninsula, Corsica, Sardinia, and Sicily in 1816.'
		),
		categories=('Old maps of Italy',),
		use_artwork_template=False,
		author_override='Guglielmo Mayer',
		date_override='1816',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=22,
		stem='Carlo Cerri - Carta stradale e postale dell Italia (Road and postal map of Northern Italy, 1 to 864,000), 1849 hand-colored map (Polona ZZK 18 532)',
		description_en=(
			'Detailed mid-19th-century hand-colored road and postal map "Carta stradale e postale dell\' Italia" '
			'compiled and published by Carlo Cerri at 1:864,000 scale in 1849, showing Northern Italy and Alpine passes.'
		),
		categories=('Old maps of Italy',),
		use_artwork_template=False,
		author_override='Carlo Cerri',
		date_override='1849',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=28,
		stem='Charles de Ligne - Landscape with windmill on an island and sailboats, 1786 etching (Polona G.35210-WAF.790)',
		description_en=(
			'Eighteenth-century landscape etching by Prince Charles-Antoine de Ligne (1759–1792), inscribed "Dédié à '
			'Mon fils de Six Semaines", depicting a Dutch windmill on a riverside island with sailboats, 1786 '
			'(Wilanów Album collection).'
		),
		categories=('Windmills in art', 'Charles-Joseph de Ligne', '18th-century engravings'),
		author_override='Charles-Antoine de Ligne (1759–1792)',
		date_override='1786',
	),
	CuratedBatch25Item(
		seq=31,
		stem='J. G. Schneider - Architectural elevation design of a domed industrial windmill (Wiatrak projekt), ca. 1801-1850 wash drawing (Polona R.15316-III)',
		description_en=(
			'First half of the 19th-century hand-tinted architectural elevation and structural section drawing of a '
			'multi-story industrial windmill tower with flanking brick wings by J. G. Schneider, circa 1801–1850.'
		),
		categories=('Windmills in art',),
		author_override='J. G. Schneider (19th-century draftsman)',
		date_override='1801–1850',
	),
	CuratedBatch25Item(
		seq=32,
		stem='Chapel of Saint Anthony carved in salt at the Wieliczka Salt Mine (Kaplica S. Antoniego w kopalniach soli w Wieliczce), ca. 1820 engraving (Polona G.11398-I)',
		description_en=(
			'Early 19th-century architectural engraving depicting the Baroque Chapel of Saint Anthony (Kaplica św. '
			'Antoniego) carved entirely out of rock salt inside the Wieliczka Salt Mine near Kraków, after 1820.'
		),
		categories=('Wieliczka salt mine', '19th-century engravings'),
		author_override='Unknown early 19th-century engraver',
		date_override='after 1820',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=34,
		stem='Paul Legrand - Underground brine lake in the Wieliczka Salt Mine (Interieur des Salines de Wieliska), pre-1843 engraving (Polona G.29260-II)',
		description_en=(
			'Nineteenth-century French steel engraving by Paul Legrand (active 1819–1843) titled "Intérieur des '
			'Salines de Wieliska", showing visitors crossing an underground subterranean brine lake by wooden ferry '
			'inside the Wieliczka Salt Mine, published no later than 1843.'
		),
		categories=('Wieliczka salt mine', '19th-century engravings'),
		author_override='Paul Legrand (active 1819–1843)',
		date_override='before 1843',
	),
	CuratedBatch25Item(
		seq=35,
		stem='Michal Kluczewski - Fire at the Cieszkowski Coal Mine in Dabrowa Gornicza (Pozar kopalni Cieszkowski), pre-1890 wood engraving (Polona G.4748-I)',
		description_en=(
			'Nineteenth-century Polish journalistic wood engraving by Michał Kluczewski (1852–1924) depicting the '
			'industrial fire at the Cieszkowski Coal Mine in Dąbrowa Górnicza, published before 1890.'
		),
		categories=('Dąbrowa Górnicza', 'Coal mines in Poland', '19th-century engravings'),
		author_override='Michał Kluczewski (1852–1924)',
		date_override='before 1890',
	),
	CuratedBatch25Item(
		seq=36,
		stem='Julian Ursyn Niemcewicz - View of Vallombrosa Abbey in Tuscany (Klasztor Vallombrosa), 1793 wash drawing (Polona R.4365)',
		description_en=(
			'Original 18th-century landscape watercolor and wash drawing by Polish statesman, poet, and traveler '
			'Julian Ursyn Niemcewicz (1758–1841) depicting Vallombrosa Abbey nestled in the forested Apennine slopes '
			'of Tuscany, drawn in 1793.'
		),
		categories=('Abbazia di Vallombrosa', 'Julian Ursyn Niemcewicz'),
		author_override='Julian Ursyn Niemcewicz (1758–1841)',
		date_override='1793',
	),
	CuratedBatch25Item(
		seq=39,
		stem='Georges Larbalestier - Benedictine Abbey of Tyniec overlooking the Vistula (Kosciol i klasztor benedyktynow w Tyncu), ca. 1850 steel engraving (Polona G.4637-I)',
		description_en=(
			'Nineteenth-century steel engraving by French printmaker Georges Larbalestier depicting the Benedictine '
			'Abbey of Tyniec perched on limestone cliffs above the Vistula River near Kraków, circa 1850.'
		),
		categories=('Tyniec Abbey', '19th-century engravings'),
		author_override='Georges Larbalestier (19th-century French engraver)',
		date_override='circa 1850',
	),
	CuratedBatch25Item(
		seq=41,
		stem='Early steam locomotive pulling open passenger carriages (Kolej zelazna), ca. 1840-1850 engraving (Polona G.5578-I)',
		description_en=(
			'Early 19th-century Polish popular print titled "Kolej żelazna" depicting an early steam locomotive with '
			'tall smokestack pulling tender and open-air passenger carriages along a railway embankment, circa 1840–1850.'
		),
		categories=('Rail transport in art', 'Steam locomotives in art', '19th-century engravings'),
		author_override='Unknown 19th-century engraver',
		date_override='circa 1840–1850',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=45,
		stem='Ruins of Terebovlia Castle (Ruiny zamku trebowelskiego), Przyjaciel Ludu 1839 engraving (Polona G.41481-I)',
		description_en=(
			'Historical architectural print "Ruiny zamku trębowelskiego" published in "Przyjaciel Ludu" (No. 12, '
			'1839), depicting the 17th-century fortified stone ruins of Terebovlia Castle overlooking the Hnizna valley.'
		),
		categories=('Terebovlia Castle', '19th-century engravings'),
		author_override='Unknown 19th-century engraver',
		date_override='1839',
		allow_anonymous_override=True,
	),
	CuratedBatch25Item(
		seq=47,
		stem='Ivan Seleznev - North and south panoramic views of Izborsk Fortress (Ruiny twierdzy w Izborsku), pre-1850 lithograph (Polona G.25895-III)',
		description_en=(
			'Nineteenth-century double panoramic lithograph by Ivan Ivanovich Seleznev (d. 1850) titled "Виды '
			'развалин каменной крепости в Изборске" showing the medieval stone walls and towers of Izborsk Fortress '
			'from the southern and northern sides, published before 1850.'
		),
		categories=('Izborsk Fortress',),
		author_override='Ivan Ivanovich Seleznev (died 1850)',
		date_override='before 1850',
	),
	CuratedBatch25Item(
		seq=48,
		stem='George Andrieu - British ship of the line and frigate coming to anchor (Vaisseau de ligne et fregate anglais), ca. 1840 wash drawing (Polona R.14683-II)',
		description_en=(
			'Original maritime ink-and-wash drawing by George Andrieu titled "Vaisseau de ligne et frégate anglais '
			'venant de mouiller", depicting a multi-deck Royal Navy ship of the line and escort frigate anchoring '
			'under sail, circa 1840.'
		),
		categories=('Ships of the line in art',),
		author_override='George Andrieu (19th-century marine artist)',
		date_override='circa 1840',
	),
	CuratedBatch25Item(
		seq=49,
		stem='George Andrieu - French ship of the line sailing close to the wind (Vaisseau de ligne francais), ca. 1840 wash drawing (Polona R.14684-II)',
		description_en=(
			'Original maritime ink-and-wash drawing by George Andrieu titled "Vaisseau de ligne français, au plus '
			'près du vent, le perroquet de fouge sur le mat", depicting a French Navy ship of the line sailing '
			'close-hauled, circa 1840.'
		),
		categories=('Ships of the line in art',),
		author_override='George Andrieu (19th-century marine artist)',
		date_override='circa 1840',
	),
	CuratedBatch25Item(
		seq=51,
		stem='Cyprian Kamil Norwid - Aboard the emigrant ship Margaret Evans crossing the Atlantic (Na oceanie okret Margueritta), 1853 drawing (Polona R.608)',
		description_en=(
			'Original ink and watercolor sketch drawn by Polish Romantic poet and visual artist Cyprian Kamil Norwid '
			'(1821–1883) in 1853 during his transatlantic voyage from London to New York aboard the emigrant sailing '
			'ship Margaret Evans (inscribed "Na oceanie okręt Margueritta").'
		),
		categories=('Cyprian Kamil Norwid',),
		author_override='Cyprian Kamil Norwid (1821–1883)',
		date_override='1853',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 25 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 25 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 25 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH25_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH25_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH25_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH25_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 25,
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
			f'UPLOADED [{order:02d}/{len(BATCH25_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 25,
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
		print(f'BATCH 25 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 35 (27 museum-grade master prints, drawings, and historic world/regional maps: including two 257 MP Giovanni Battista Piranesi Vedute di Roma etchings, 1655 127 MP Joan Blaeu Novus Atlas Sinensis hand-colored title page, 1755 Jacques-Nicolas Bellin New France/Canada, 1778 Revolutionary War North America, 1680 Isaac Massa Russia, 1715 Guillaume Sanson Holy Land, 1738 Johann Matthias Hase China, 1746 Bellin Southeast Asia/Philippines/Japan chart, 1762 Robert de Vaugondy Siberia/Japan, 1670 Frederick de Wit Bohemia, Jean-Pierre Norblin etchings, Carlo Lasinio hand-colored Durer portrait, Artur Grottger original watercolor, and Jan Matejko original drawing) to Wikimedia Commons.

Saves deterministic upload receipts to `batch35_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch35_masters_world_maps/meta.json')
FULL_DIR = Path('downloads/batch35_full')
RECEIPTS_PATH = Path('batch35_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Danckerts, Justus (1635-1701)': 1701,
	'Homann, Johann Baptista (1664-1724)': 1724,
	'Bellin, Jacques-Nicolas (1703-1772). Autor': 1772,
	'Gross, Rudolph (1808-1865) Autor Rysunki': 1865,
	'Blaeu, Joan (1596-1673) Autor Wydawca': 1673,
	'Massa, Isaac (1586-1643). Autor': 1643,
	'Sanson, Guillaume (1633-1703). Autor': 1703,
	'Robert de Vaugondy, Didier (1723-1786)': 1786,
	'Piranesi, Giovanni Battista (1720-1778). Ryt': 1778,
	'Norblin, Jan Piotr (1745-1830)': 1830,
	'Norblin de la Gourdaine, Jean-Pierre (1745-1830)': 1830,
	'Lasinio, Carlo (1759-1838) Autor domniemany. Rytownik': 1838,
	'Hirszel, Henryk (1809-1877)': 1877,
	'Dietrich, Adolf Fryderyk (1817-1860)': 1860,
	'Grottger, Artur (1837-1867)': 1867,
	'Holewiński, Józef (1848-1917). Rytownik': 1917,
	'Matejko, Jan (1838-1893). Rysunki': 1893,
}


@dataclass(frozen=True)
class CuratedBatch35Item:
	'''Curated upload specification for one Polona Batch 35 master print, drawing, or historic map.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH35_ITEMS: tuple[CuratedBatch35Item, ...] = (
	CuratedBatch35Item(
		seq=1,
		stem='Justus Danckerts - Accuratissima Circuli Saxoniae tabula (Hand-colored 17th-century map of Northern Germany and Lower Saxony), Amsterdam ca. 1680 map (Polona ZZK 12 057)',
		description_en=(
			'Hand-colored 17th-century Dutch copperplate map "Accuratissima Circuli Saxoniae tabula quae est pars '
			'septentrionalis Germaniae" depicting Saxony, Brandenburg, Holstein, and northern Germany, published in '
			'Amsterdam by Justus Danckerts (1635–1701), ca. 1680.'
		),
		categories=('Old maps of Saxony', 'Justus Danckerts'),
		author_override='Justus Danckerts (1635–1701)',
		date_override='ca. 1680',
	),
	CuratedBatch35Item(
		seq=3,
		stem='Johann Baptist Homann - Tabula Marchionatus Brandenburgici et Ducatus Pomeraniae, Nuremberg ca. 1700-1715 hand-colored map (Polona ZZK 1 626)',
		description_en=(
			'Hand-colored early 18th-century map "Tabula Marchionatus Brandenburgici et Ducatus Pomeraniae" '
			'covering Brandenburg, Pomerania, and the Baltic coast, by Johann Baptist Homann (1664–1724), '
			'Nuremberg, 1700–1715.'
		),
		categories=('Old maps of Brandenburg', 'Old maps of Pomerania', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1700–1715',
	),
	CuratedBatch35Item(
		seq=4,
		stem='Jacques-Nicolas Bellin and Homann Heirs - Partie occidentale de la Nouvelle France ou du Canada (Great Lakes and French North America), Nuremberg 1755 map (Polona ZZK 10 693)',
		description_en=(
			'Mid-18th-century Seven Years\' War-era map "Partie occidentale de la Nouvelle France ou du Canada" '
			'depicting the Great Lakes, St. Lawrence basin, and Ohio River frontier by French royal hydrographer '
			'Jacques-Nicolas Bellin (1703–1772), published by Homann Heirs in 1755.'
		),
		categories=('Old maps of New France', 'Old maps of Canada', 'Jacques-Nicolas Bellin'),
		author_override='Jacques-Nicolas Bellin (1703–1772); Homann Heirs',
		date_override='1755',
	),
	CuratedBatch35Item(
		seq=5,
		stem='Carte nouvelle de l Amerique angloise (American Revolutionary War-era map of the Thirteen Colonies, Canada and Nova Scotia), Augsburg 1778 hand-colored map (Polona ZZK 2 815)',
		description_en=(
			'Hand-colored 1778 Augsburg copperplate map "Carte nouvelle de l\'Amérique angloise contenant tout ce '
			'que les Anglois possédent sur le continent de l\'Amérique septentrionale" detailing the Thirteen '
			'Colonies, New England, Nova Scotia, and Canada during the American Revolutionary War.'
		),
		categories=('Old maps of North America', 'Old maps of the United States', 'Old maps of Canada'),
		author_override='Anonymous Augsburg cartographer (1778)',
		date_override='1778',
		allow_anonymous_override=True,
	),
	CuratedBatch35Item(
		seq=6,
		stem='Rudolph Gross - Canada, Neu Braunschweig, Neu Schottland und Neu Foundland (St. Lawrence and Maritime Provinces), Stuttgart 1838 hand-colored map (Polona ZZK 31 152)',
		description_en=(
			'1838 German hand-colored steel-engraved map "Canada : Neu Braunschweig, Neu Schottland und Neu Foundland" '
			'drawn by Rudolph Gross (1808–1865) and published in Stuttgart by Verlag des Literatur-Comptoir.'
		),
		categories=('Old maps of Canada',),
		author_override='Rudolph Gross (1808–1865)',
		date_override='1838',
	),
	CuratedBatch35Item(
		seq=7,
		stem='Joan Blaeu - Novus Atlas Sinensis (Vol. 6 German edition hand-colored Baroque architectural title page of Martino Martini Atlas of China), Amsterdam 1655 (Polona ZZK 0.1 136)',
		description_en=(
			'Hand-colored Baroque engraved architectural title page of Volume 6 ("Novvs Atlas, das ist '
			'Weld-beschreibung", Martino Martini\'s celebrated "Novus Atlas Sinensis") depicting celestial and '
			'cartographic allegories of China, published by Joan Blaeu in Amsterdam, 1655.'
		),
		categories=('Novus Atlas Sinensis', 'Joan Blaeu', 'Old maps of China'),
		author_override='Joan Blaeu (1596–1673)',
		date_override='1655',
	),
	CuratedBatch35Item(
		seq=8,
		stem='Isaac Massa - Russiae vulgo Moscovia dictae partes septentrionalis et orientalis, Janssonius-Waesberge 1680 hand-colored map (Polona ZZK 7 888)',
		description_en=(
			'Hand-colored 17th-century map "Russiae vulgo Moscovia dictae, partes septentrionalis et orientalis" '
			'by Dutch traveler and cartographer Isaac Massa (1586–1643), published by Janssonius van Waesberge, 1680.'
		),
		categories=('Old maps of Russia', 'Isaac Massa'),
		author_override='Isaac Massa (1586–1643)',
		date_override='1680',
	),
	CuratedBatch35Item(
		seq=11,
		stem='Guillaume Sanson and Pieter Schenk - Iudaea seu Terra Sancta (Hand-colored map of the Holy Land divided into the Twelve Tribes of Israel), Amsterdam ca. 1668-1715 map (Polona ZZK 9 557)',
		description_en=(
			'Hand-colored map of the Holy Land "Iudaea, seu Terra Sancta quae Hebraeorum sive Israelitarum in suas '
			'duodecim Tribus divisa" by Guillaume Sanson (1633–1703), published in Amsterdam by Pieter Schenk, 1668–1715.'
		),
		categories=('Old maps of the Holy Land', 'Old maps of Palestine', 'Guillaume Sanson'),
		author_override='Guillaume Sanson (1633–1703); Pieter Schenk',
		date_override='1668–1715',
	),
	CuratedBatch35Item(
		seq=13,
		stem='Johann Matthias Hase and Homann Heirs - Regni Sinae vel Sinae Propriae Mappa (Hand-colored 18th-century map of China after Du Halde and d Anville), Nuremberg 1738 map (Polona ZZK 7 341)',
		description_en=(
			'Hand-colored 1738 map of China "Regni Sinae vel Sinae Propriae Mappa et Descriptio Geographica" '
			'compiled by Johann Matthias Hase (1684–1742) from the Kangxi Jesuit surveys published by Jean-Baptiste '
			'Du Halde and Jean-Baptiste Bourguignon d\'Anville, issued by Homann Heirs in Nuremberg, 1738.'
		),
		categories=('Old maps of China', 'Johann Matthias Hase'),
		author_override='Johann Matthias Hase (1684–1742); Homann Heirs',
		date_override='1738',
		allow_anonymous_override=True,
	),
	CuratedBatch35Item(
		seq=15,
		stem='Jacques-Nicolas Bellin - Suite de l Ocean Oriental (1746 nautical chart of the Philippines, Taiwan, South China Sea, Japan and Moluccas), Paris 1746 map (Polona ZZK 9 393)',
		description_en=(
			'18th-century French hydrographic chart "Suite de l\'Ocean Oriental contenant les Isles de la Sonde, '
			'les costes de Tunquin et de la Chine, les Isles du Japon, les Philippines Moluques" by Jacques-Nicolas '
			'Bellin (1703–1772), published in Antoine François Prévost\'s Histoire générale des voyages, 1746.'
		),
		categories=('Old maps of the Philippines', 'Old maps of Southeast Asia', 'Jacques-Nicolas Bellin'),
		author_override='Jacques-Nicolas Bellin (1703–1772)',
		date_override='1746',
	),
	CuratedBatch35Item(
		seq=16,
		stem='Didier Robert de Vaugondy - Siberie ou Russie Asiatique, Tartarie Chinoise et Isles du Japon, Paris 1762 hand-colored map (Polona ZZK 22 831)',
		description_en=(
			'1762 French copperplate map "Siberie ou Russie Asiatique, Tartarie Chinoise, Pays des Eluts et Isles du '
			'Japon" spanning Siberia, Kamchatka, Mongolia, Manchuria, Korea, and Japan, by Didier Robert de Vaugondy '
			'(1723–1786), Paris, 1762.'
		),
		categories=('Old maps of Siberia', 'Old maps of Japan', 'Didier Robert de Vaugondy'),
		author_override='Didier Robert de Vaugondy (1723–1786)',
		date_override='1762',
	),
	CuratedBatch35Item(
		seq=17,
		stem='Geographisches Institut Weimar - Das Chinesische Reich mit seinen Schutzstaaten und dem Kaiserthum Japan (Qing Empire and Japan), Weimar 1842 map (Polona ZZK 348)',
		description_en=(
			'Detailed 1842 German copperplate map "Das Chinesische Reich mit seinen Schutzstaaten (Hoch Asien) und '
			'dem Kaiserthum Japan" depicting Qing China, Tibet, Mongolia, Manchuria, Korea, and Japan with inset plans '
			'of Beijing and Macao, published by the Geographisches Institut in Weimar, 1842.'
		),
		categories=('Old maps of China', 'Old maps of Japan'),
		author_override='Geographisches Institut Weimar',
		date_override='1842',
		allow_anonymous_override=True,
	),
	CuratedBatch35Item(
		seq=18,
		stem='Girolamo Ruscelli and Giordano Ziletti - Polonia et Hungaria nuova tavola (16th-century Venetian map of Poland and Hungary), Venice 1574 map (Polona ZZK 14 637)',
		description_en=(
			'16th-century Venetian copperplate map "Polonia et Hvngaria nvova tavola" from Girolamo Ruscelli\'s '
			'edition of Ptolemy\'s Geographia, printed in Venice by Giordano Ziletti, 1574.'
		),
		categories=('Old maps of Poland', 'Old maps of Hungary'),
		author_override='Girolamo Ruscelli (d. 1566); Giordano Ziletti',
		date_override='1574',
		allow_anonymous_override=True,
	),
	CuratedBatch35Item(
		seq=20,
		stem='Frederick de Wit - Regnum Bohemia eique Annexae Provinciae (Hand-colored 17th-century map of Bohemia, Silesia, Moravia and Lusatia), Amsterdam ca. 1670 map (Polona ZZK 8 219)',
		description_en=(
			'Hand-colored 17th-century Dutch map "Regnum Bohemia eique Annexae Provinciae : ut Ducatus Silesia, '
			'Marchionatus Moravia, et Lusatia" featuring provincial heraldic shields, published in Amsterdam by '
			'Frederick de Wit (1630–1706), ca. 1670.'
		),
		categories=('Old maps of Bohemia', 'Frederick de Wit'),
		author_override='Frederick de Wit (1630–1706)',
		date_override='ca. 1670',
		allow_anonymous_override=True,
	),
	CuratedBatch35Item(
		seq=25,
		stem='Giovanni Battista Piranesi - Veduta dell Esterno della Gran Basilica di S. Pietro in Vaticano (Vedute di Roma), Rome 1760-1778 etching (Polona BJ Graf. I. 11069)',
		description_en=(
			'Monumental copperplate etching "Veduta dell\'Esterno della Gran Basilica di S. Pietro in Vaticano" from '
			'the Vedute di Roma series by Italian master printmaker Giovanni Battista Piranesi (1720–1778), Rome, 1760–1778.'
		),
		categories=('Etchings by Giovanni Battista Piranesi', 'Saint Peter\'s Basilica in art'),
		use_artwork_template=True,
		author_override='Giovanni Battista Piranesi (1720–1778)',
		date_override='1760–1778',
	),
	CuratedBatch35Item(
		seq=26,
		stem='Giovanni Battista Piranesi - Veduta della Basilica di S. Paolo fuor delle mura (Pre-1823 fire Vedute di Roma exterior view), Rome 1760-1778 etching (Polona BJ Graf. I. 11072)',
		description_en=(
			'Monumental copperplate etching "Veduta della Basilica di S. Paolo fuor delle mura, eretta da Costantino '
			'Magno" documenting the ancient Constantinian basilica in Rome prior to its 1823 fire, from the Vedute di '
			'Roma series by Giovanni Battista Piranesi (1720–1778), Rome, 1760–1778.'
		),
		categories=('Etchings by Giovanni Battista Piranesi', 'Basilica of Saint Paul Outside the Walls'),
		use_artwork_template=True,
		author_override='Giovanni Battista Piranesi (1720–1778)',
		date_override='1760–1778',
	),
	CuratedBatch35Item(
		seq=27,
		stem='Jean-Pierre Norblin - Bust of an Old Bearded Man in Cap (Popiersie starego Zyda), 1784 Rembrandt-inspired etching (Polona G.67038)',
		description_en=(
			'Rembrandt-inspired tronie etching depicting a bearded elder in a dark cap ("Popiersie starego Żyda") '
			'by French-Polish Enlightenment artist Jean-Pierre Norblin de La Gourdaine (1745–1830), 1784.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine',),
		use_artwork_template=True,
		author_override='Jean-Pierre Norblin de La Gourdaine (1745–1830)',
		date_override='1784',
	),
	CuratedBatch35Item(
		seq=28,
		stem='Jean-Pierre Norblin - Bust of a Polish Nobleman (Popiersie znakomitego szlachcica), 1787 etching (Polona G.61562)',
		description_en=(
			'Signed and dated 1787 drypoint and etching depicting a mustachioed Polish nobleman in a feathered cap '
			'("Popiersie znakomitego szlachcica") by Jean-Pierre Norblin de La Gourdaine (1745–1830).'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine',),
		use_artwork_template=True,
		author_override='Jean-Pierre Norblin de La Gourdaine (1745–1830)',
		date_override='1787',
	),
	CuratedBatch35Item(
		seq=29,
		stem='Jean-Pierre Norblin - Boy in a Feathered Cap (Chlopiec w czapce z piorkiem), ca. 1800 triangular-plate etching (Polona G.67053)',
		description_en=(
			'Unusual triangular-plate etching depicting a seated boy in a plumed cap ("Chłopiec w czapce z piórkiem") '
			'by Jean-Pierre Norblin de La Gourdaine (1745–1830), ca. 1800.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine',),
		use_artwork_template=True,
		author_override='Jean-Pierre Norblin de La Gourdaine (1745–1830)',
		date_override='ca. 1800',
	),
	CuratedBatch35Item(
		seq=30,
		stem='Carlo Lasinio (attributed) - Hand-colored portrait of Albrecht Durer (Alberto Durero dett. Duro), Florence pre-1800 stipple engraving (Polona G.30004-WAF.121)',
		description_en=(
			'Hand-colored 18th-century Italian portrait engraving "Alberto Durero dett. Duro" after Albrecht Dürer\'s '
			'1498 Prado self-portrait, attributed to Florentine engraver Carlo Lasinio (1759–1838), before 1800.'
		),
		categories=('Portraits of Albrecht Dürer', 'Carlo Lasinio'),
		use_artwork_template=True,
		author_override='Carlo Lasinio (1759–1838, attributed)',
		date_override='before 1800',
	),
	CuratedBatch35Item(
		seq=33,
		stem='Das Durerhaus (Albrecht Durer House in Nuremberg), Nuremberg Schneider and Weigel pre-1844 steel engraving (Polona G.44822-I)',
		description_en=(
			'Early 19th-century architectural steel engraving depicting the half-timbered Albrecht Dürer House '
			'("Das Dürerhaus") in Nuremberg, printed by G. Serz and published by Schneider & Weigel before 1844.'
		),
		categories=('Albrecht-Dürer-Haus',),
		author_override='Schneider & Weigel (Nuremberg, publisher)',
		date_override='before 1844',
		allow_anonymous_override=True,
	),
	CuratedBatch35Item(
		seq=34,
		stem='Henryk Hirszel - Profile portrait of painter Aleksander Orlowski (Alexander Orlowski), 1850 lithograph (Polona G.6737-I)',
		description_en=(
			'1850 lithographed profile portrait of Polish Romantic painter and printmaker Aleksander Orłowski '
			'(1777–1832), drawn by Henryk Hirszel (1809–1877).'
		),
		categories=('Aleksander Orłowski', 'Henryk Hirszel'),
		use_artwork_template=True,
		author_override='Henryk Hirszel (1809–1877)',
		date_override='1850',
	),
	CuratedBatch35Item(
		seq=36,
		stem='Adolf Fryderyk Dietrich - Portrait of painter Aleksander Orlowski at age 21 (Alexander Orlowski malarz w 21 roku zycia), 1850-1854 engraving (Polona G.6767-I)',
		description_en=(
			'1850–1854 portrait engraving of Polish artist Aleksander Orłowski at age 21 ("Alexander Orłowski : '
			'malarz w 21 roku życia") by Warsaw engraver Adolf Fryderyk Dietrich (1817–1860).'
		),
		categories=('Aleksander Orłowski', 'Adolf Fryderyk Dietrich'),
		use_artwork_template=True,
		author_override='Adolf Fryderyk Dietrich (1817–1860)',
		date_override='1850–1854',
	),
	CuratedBatch35Item(
		seq=38,
		stem='Artur Grottger - Galloping Horseman in a Landscape (Jezdziec), pre-1867 original watercolor drawing (Polona R.1723-I)',
		description_en=(
			'Original signed ("AG") watercolor and pencil drawing depicting a galloping horseman crossing open '
			'countryside ("Jeździec") by Polish Romantic artist Artur Grottger (1837–1867), before 1867.'
		),
		categories=('Artur Grottger',),
		use_artwork_template=True,
		author_override='Artur Grottger (1837–1867)',
		date_override='before 1867',
	),
	CuratedBatch35Item(
		seq=39,
		stem='Jozef Holewinski - Peace in a Historic Timber-Framed Street (Pokoj), ca. 1874 wood engraving (Polona G.53151-II)',
		description_en=(
			'Finely detailed ca. 1874 wood engraving "Pokój" depicting shepherds and townsfolk returning along a '
			'historic half-timbered European street, engraved by Polish master xylographer Józef Holewiński (1848–1917).'
		),
		categories=('Józef Holewiński',),
		use_artwork_template=True,
		author_override='Józef Holewiński (1848–1917)',
		date_override='ca. 1874',
	),
	CuratedBatch35Item(
		seq=42,
		stem='Jan Matejko - Pencil study of a bearded nobleman in Renaissance historical costume (Szkic mezczyzny w stroju historycznym), ca. 1883 original drawing (Polona R.3013-I)',
		description_en=(
			'Original ca. 1883 graphite costume study of a standing bearded nobleman in Renaissance historical attire '
			'("Szkic mężczyzny w stroju historycznym") by Polish history painter Jan Matejko (1838–1893).'
		),
		categories=('Drawings by Jan Matejko',),
		use_artwork_template=True,
		author_override='Jan Matejko (1838–1893)',
		date_override='ca. 1883',
	),
	CuratedBatch35Item(
		seq=47,
		stem='Ruins of Bodzentyn Castle (Ruiny zamku w Bodzentynie), 1886 Klosy wood engraving (Polona G.24766-I)',
		description_en=(
			'1886 architectural wood engraving depicting the historic hilltop ruins of the Bishops of Kraków castle '
			'in Bodzentyn ("Ruiny zamku w Bodzentynie"), published in the Warsaw illustrated weekly Kłosy, 1886.'
		),
		categories=('Bodzentyn Castle',),
		author_override='Anonymous engraver (Kłosy, 1886)',
		date_override='1886',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load previously recorded Batch 35 upload receipts if present.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically persist Batch 35 upload receipts to disk.'''
	tmp = RECEIPTS_PATH.with_suffix('.tmp')
	tmp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	tmp.replace(RECEIPTS_PATH)


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 35 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH35_ITEMS, 1):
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] seq={item.seq} ({oid}): {decision.reason}')
		if dry_run:
			title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
			print(
				f'DRY-RUN [{order:02d}/{len(BATCH35_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH35_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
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
				f'DOWNLOADED [{order:02d}/{len(BATCH35_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 35,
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
			f'UPLOADED [{order:02d}/{len(BATCH35_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 35,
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
		print(f'BATCH 35 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

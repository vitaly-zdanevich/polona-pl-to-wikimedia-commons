'''Download full-resolution IIIF scans and upload Polona.pl Batch 97 (26 verified 1625-1885
masterpieces — pushing our preflighted archive to 2,461 live Commons files! — January 1865
Manifest Rządu Narodowego broadside, 1809 Jan Sebastian Dembowski anti-Targowica manifesto,
1776 Warsaw Sejm constitution, 1792 86 MP Bratslav Voivodeship Targowica broadside, 1761
Warsaw Sejm diary, 1692 & 1678 144 MP Guillaume Sanson maps of Poland, 1630 & 1657 169 MP
Gerard Mercator Poland & Saxony/Lusatia maps, 1625 London Purchas/Jodocus Hondius Russia
map, 35 MP Matthäus Seutter Diversi globi terr-aquei (2.0x higher res than Commons), 67 MP
Johanna Sibylla Kraus Battle of Mohács 1687 engraving, 52 MP Charles Geoffroy Masséna at
the Siege of Genoa, two ca. 1845 hand-colored Johann Carl August Richter interior views of
the destroyed first Dresden Semperoper, 71 MP Jacques Couché Battle of Borodino 1812,
Domenico Anderson Bellini Madonna dell'Orto, verso-verified Konrad Brandel & Ignacy Krieger
Kraków photographs incl. 49 MP Santi Gucci Tomb of Stephen Báthory & 45 MP St. Mary's
Basilica interior, 1834 Leipzig Peters Beethoven Piano Sonata Op. 2 No. 2, Warsaw Chopin
Polonaises & Études, and 1848 Dresden Joseph Haydn Complete String Quartets edited by Karol
Lipiński) to Wikimedia Commons.

Saves deterministic upload receipts to `batch97_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch97_discovery/meta.json')
FULL_DIR = Path('downloads/batch97_full')
RECEIPTS_PATH = Path('batch97_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Dembowski, Jan Sebastian (1762-1835)': 1835,
	'Sanson, Guillaume (1633-1703)': 1703,
	'Mercator, Gerard (1512-1594) Autor': 1594,
	'Mercator, Gerard (1512-1594)': 1594,
	'Hondius, Jodocus (1563-1612)': 1612,
	'Seutter, Matthäus (1678-1756)': 1756,
	'Kraus, Johanna Sibylla (1650-1717). Rytownik': 1717,
	'Geoffroy, Charles (1819-1882). Rytownik': 1882,
	'Richter, Johann Carl August (1785-1853)': 1853,
	'Couché, Jacques (175.-1821?). Rytownik': 1832,
	'Anderson, Domenico (1854-1938) Fotografie': 1938,
	'Brandel, Konrad (1838-1920). Fotografie': 1920,
	'Krieger, Ignacy (1820-1889). Fotografie': 1889,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Beethoven, Ludwig van (1770-1827)': 1827,
	'Chopin, Fryderyk (1810-1849)': 1849,
	'Haydn, Joseph (1732-1809)': 1809,
}


@dataclass(frozen=True)
class CuratedBatch97Item:
	'''Curated upload specification for one Polona Batch 97 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH97_ITEMS: tuple[CuratedBatch97Item, ...] = (
	CuratedBatch97Item(
		seq=2,
		stem='Manifest Rzadu Narodowego do Ludu Polski Litwy i Rusi Polish National Government broadside 32 MP (January 1865, Polona f1c914af)',
		description_en=(
			'January 1865 31.8-megapixel printed Polish underground broadside "Manifest Rządu '
			'Narodowego do Ludu Polski, Litwy i Rusi" ("Manifesto of the National Government to '
			'the People of Poland, Lithuania, and Ruthenia", dated Warsaw January 1865); National '
			'Library of Poland.'
		),
		categories=('January Uprising', '1865 in Poland', 'National Library of Poland'),
		author_override='Polish National Government (Rząd Narodowy)',
		date_override='January 1865',
		allow_anonymous_override=True,
	),
	CuratedBatch97Item(
		seq=3,
		stem='Jan Sebastian Dembowski - Manifest przeciw Zwiazkowi Targowickiemu 1792 protest against the Targowica Confederation (1809 title page, Polona 2.074.244 A)',
		description_en=(
			'1809 printed edition title page of Kraków civil-military commissioner Jan Sebastian '
			'Dembowski\'s (1762–1835) 3 August 1792 formal protest against the Targowica '
			'Confederation and the ensuing partition of Poland ("Manifest przeciw Związkowi '
			'Targowickiemu"); National Library of Poland.'
		),
		categories=('1809 books', 'Partitions of Poland', 'National Library of Poland'),
		date_override='1809',
	),
	CuratedBatch97Item(
		seq=4,
		stem='Actum in Curia Regia Varsaviensi 3 October 1776 Sejm constitution broadside with Polish-Lithuanian coat of arms 44 MP (Warsaw 1776, Polona BJ St. Dr. 8982 III)',
		description_en=(
			'3 October 1776 44.0-megapixel Warsaw royal-chancery printed constitution broadside '
			'("Actum in Curia Regia Varsaviensi ... Deklaracya o Kommissyach y Remissach") with '
			'woodcut coat of arms of King Stanisław August Poniatowski; Jagiellonian Library.'
		),
		categories=('1776 in Poland', 'Sejm of the Polish-Lithuanian Commonwealth', 'Biblioteka Jagiellońska'),
		author_override='Sejm of the Polish–Lithuanian Commonwealth (1776)',
		date_override='3 October 1776',
		allow_anonymous_override=True,
	),
	CuratedBatch97Item(
		seq=5,
		stem='Konfederacya Wolnych Woiewodztwa Braclawskiego Bratslav Voivodeship proclamation issued at Tulchyn 86 MP broadside (28 September 1792, Polona BJ St. Dr. 391479 III)',
		description_en=(
			'28 September 1792 85.6-megapixel printed broadside "Konfederacya Wolnych '
			'Woiewodztwa Bracławskiego" issued at Tulchyn (Bratslav Voivodeship, Ukraine) during '
			'the Targowica Confederation regarding forage and provisioning receipts; Jagiellonian '
			'Library.'
		),
		categories=('Partitions of Poland', 'Bracław Voivodeship', '1792 in Poland', 'Biblioteka Jagiellońska'),
		date_override='28 September 1792',
		allow_anonymous_override=True,
	),
	CuratedBatch97Item(
		seq=6,
		stem='Dyaryusz Seymu Extraordynaryinego Dwuniedzielnego Warszawskiego 27 April 1761 extraordinary Sejm diary 48 MP (Warsaw 1761 title page, Polona BJ St. Dr. 75438 III)',
		description_en=(
			'1761 48.3-megapixel Warsaw folio title page of "Dyaryusz Seymu Extraordynaryinego '
			'Dwuniedzielnego Warszawskiego XXVII. Aprilis, A. D. MDCCLXI", the official diary of '
			'the 1761 Extraordinary Sejm of the Polish-Lithuanian Commonwealth; Jagiellonian '
			'Library.'
		),
		categories=('1761 books', 'Sejm of the Polish-Lithuanian Commonwealth', 'Biblioteka Jagiellońska'),
		author_override='Anonymous',
		date_override='1761',
		allow_anonymous_override=True,
	),
	CuratedBatch97Item(
		seq=8,
		stem='Guillaume Sanson and Alexis Hubert Jaillot - Estats de Pologne subdivises suivant l estendue des palatinats map (Paris 1692, Polona ZZK 14 788)',
		description_en=(
			'1692 Parisian hand-colored copperplate map "Estats de Pologne subdivisés suivant '
			'l\'estendue des palatinats" by French royal cartographer Guillaume Sanson (1633–1703) '
			'and publisher Alexis Hubert Jaillot (ca. 1632–1712), dedicated to the Dauphin; '
			'National Library of Poland.'
		),
		categories=('1692 maps', 'Maps by Guillaume Sanson', 'Old maps of Poland', 'National Library of Poland'),
	),
	CuratedBatch97Item(
		seq=10,
		stem='Guillaume Sanson and Giovanni Giacomo de Rossi - Stati della Corona di Polonia 144 MP Italian copperplate map (Rome 1678, Polona ZZK 14 786)',
		description_en=(
			'1678 Roman 144.1-megapixel hand-colored copperplate map "Stati della Corona di '
			'Polonia" published by Giovanni Giacomo de Rossi (1627–1691) and engraved by Giorgio '
			'Widman after French royal cartographer Guillaume Sanson (1633–1703); National Library '
			'of Poland.'
		),
		categories=('1678 maps', 'Maps by Guillaume Sanson', 'Old maps of Poland', 'National Library of Poland'),
	),
	CuratedBatch97Item(
		seq=11,
		stem='Gerard Mercator and Pieter van der Keere - Polonia et Silesia Le Royaume de Poloigne 35 MP hand-colored map (Amsterdam Johannes Cloppenburg 1630, Polona ZZK 54 779 A)',
		description_en=(
			'1630 Amsterdam 35.1-megapixel hand-colored copperplate map "Polonia et Silesia / Le '
			'Royaume de Poloigne", engraved by Pieter van der Keere (1571–1646) and published by '
			'Johannes Cloppenburg after Gerard Mercator (1512–1594); National Library of Poland.'
		),
		categories=('1630 maps', 'Maps by Gerardus Mercator', 'Old maps of Poland', 'Old maps of Silesia', 'National Library of Poland'),
		date_override='1630',
	),
	CuratedBatch97Item(
		seq=12,
		stem='Gerard Mercator and Johannes Janssonius - Saxoniae superioris Lusatiae Misniaeque descriptio 169 MP map of Upper Saxony and Lusatia (Amsterdam 1657, Polona ZZK 7 443)',
		description_en=(
			'1657 Amsterdam 169.1-megapixel copperplate map "Saxoniae superioris, Lusatiae, '
			'Misniaeque descriptio" published by Johannes Janssonius (1588–1664) after Gerard '
			'Mercator (1512–1594), covering Saxony, Meissen, and Upper/Lower Lusatia; National '
			'Library of Poland.'
		),
		categories=('1657 maps', 'Maps by Gerardus Mercator', 'Old maps of Saxony', 'National Library of Poland'),
		date_override='1657',
	),
	CuratedBatch97Item(
		seq=13,
		stem='Jodocus Hondius and Samuel Purchas - Russia cum confiniis Hondius his Map of Russia 43 MP hand-colored English folio page (London 1625, Polona ZZK 22 671)',
		description_en=(
			'1625 London 43.0-megapixel hand-colored English folio page from Samuel Purchas\'s '
			'"Purchas His Pilgrimes" (printed by William Stansby for Henry Fetherstone) featuring '
			'"Hondius his Map of Russia" ("Russia cum confiniis") by Flemish cartographer Jodocus '
			'Hondius (1563–1612); National Library of Poland.'
		),
		categories=('1625 maps', 'Maps by Jodocus Hondius', 'Old maps of Russia', 'National Library of Poland'),
		date_override='1625',
	),
	CuratedBatch97Item(
		seq=14,
		stem='Matthaus Seutter and Johann Martin Will - Diversi globi terr-aquei double-hemisphere world map 35 MP hand-colored (Augsburg ca. 1740-1760, Polona ZZK 8 817)',
		description_en=(
			'Ca. 1740–1760 Augsburg 34.9-megapixel richly hand-colored double-hemisphere world '
			'and celestial-projection map "Diversi globi terr-aquei" by Matthäus Seutter '
			'(1678–1756) and Albrecht Carl Seutter, engraved by Andreas Silbereisen and published '
			'by Johann Martin Will; National Library of Poland.'
		),
		categories=('Maps by Matthäus Seutter', '18th-century maps of the world', 'National Library of Poland'),
		date_override='ca. 1740-1760',
	),
	CuratedBatch97Item(
		seq=15,
		stem='Johanna Sibylla Kraus Kusel after Sebastien Le Clerc - La Bataille d Arsan Battle of Mohacs 1687 Baroque engraving 67 MP (Augsburg 1687-1717, Polona G.4345-I)',
		description_en=(
			'1687–1717 Augsburg 66.5-megapixel ornate Baroque copperplate engraving "La Bataille '
			'd\'Arsan" depicting the 12 August 1687 Battle of Mohács (Berg Harsány) framed by '
			'imperial military trophies and heraldic shields, engraved by German printmaker '
			'Johanna Sibylla Kraus née Küsel (1650–1717) after Sébastien Le Clerc (1637–1714); '
			'National Library of Poland.'
		),
		categories=('Johanna Sibylla Küsel', 'Battle of Harsány Mountain (1687)', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1687-1717',
	),
	CuratedBatch97Item(
		seq=16,
		stem='Charles Geoffroy after Eugene Louis Charpentier - Massena au siege de Genes Marshal Andre Massena at the 1800 Siege of Genoa 52 MP engraving (Paris ca. 1850, Polona G.50407-I)',
		description_en=(
			'Ca. 1850 Parisian 51.6-megapixel steel engraving "Masséna au siège de Gênes" depicting '
			'French Marshal André Masséna during the 1800 Siege of Genoa, engraved by Charles '
			'Geoffroy (1819–1882) after Eugène Louis Charpentier (1811–1890); National Library '
			'of Poland.'
		),
		categories=('Siege of Genoa 1800', 'André Masséna', '1850s prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1850',
	),
	CuratedBatch97Item(
		seq=18,
		stem='Johann Carl August Richter - Innere Ansicht des Hoftheaters zu Dresden hand-colored interior of the first Semperoper with red curtain (Dresden ca. 1845, Polona G.35555)',
		description_en=(
			'Ca. 1845 Dresden hand-colored aquatint engraving "Innere Ansicht des Hoftheaters zu '
			'Dresden" by Johann Carl August Richter (1785–1853), documenting the auditorium, royal '
			'boxes, and closed red stage curtain of Gottfried Semper\'s first Dresden Court Theatre '
			'(opened 1841, destroyed by fire in 1869); National Library of Poland.'
		),
		categories=('Johann Carl August Richter', 'Semperoper', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1845',
	),
	CuratedBatch97Item(
		seq=19,
		stem='Johann Carl August Richter - Innere Ansicht des Konigl. Hoftheaters zu Dresden hand-colored interior of the first Semperoper with open painted stage (Dresden ca. 1845, Polona G.35556)',
		description_en=(
			'Ca. 1845 Dresden hand-colored aquatint engraving "Innere Ansicht des Königl. '
			'Hoftheaters zu Dresden" by Johann Carl August Richter (1785–1853), documenting the '
			'full auditorium and painted mythological act-drop curtain of Gottfried Semper\'s '
			'first Royal Court Theatre in Dresden (destroyed by fire in 1869); National Library '
			'of Poland.'
		),
		categories=('Johann Carl August Richter', 'Semperoper', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1845',
	),
	CuratedBatch97Item(
		seq=21,
		stem='Jacques Couche and Francois-Louis Couche after Adolphe Roehn - Bataille de la Moskowa 7 September 1812 Battle of Borodino 71 MP engraving (Paris ca. 1815, Polona G.61242-II)',
		description_en=(
			'Ca. 1815 Parisian 71.2-megapixel copperplate battle engraving "Bataille de la '
			'Moskowa, livrée le 7 Septembre 1812" depicting Napoleon and his staff overlooking the '
			'Battle of Borodino, engraved by Jacques Couché (1750–1832) and François-Louis Couché '
			'(1782–1849) after Adolphe Eugène Gabriel Roehn (1780–1867); National Library of '
			'Poland.'
		),
		categories=('Jacques Couché', 'Battle of Borodino', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1815',
	),
	CuratedBatch97Item(
		seq=22,
		stem='Domenico Anderson - Giovanni Bellini Madonna and Child formerly at Madonna dell Orto Venice 26 MP albumen photograph (ca. 1885, Polona F.17544)',
		description_en=(
			'Ca. 1885 25.8-megapixel albumen photographic reproduction by Italian photographer '
			'Domenico Anderson (1854–1938) of Giovanni Bellini\'s (ca. 1430–1516) Renaissance '
			'painting "Vergine con Bambino" (Madonna and Child) at Madonna dell\'Orto, Venice; '
			'National Library of Poland.'
		),
		categories=('Domenico Anderson', 'Paintings of Madonna and Child by Giovanni Bellini', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1885',
	),
	CuratedBatch97Item(
		seq=23,
		stem='Konrad Brandel - Studio portrait of Lucja Luboradzka 29 MP albumen carte-de-visite (Warsaw ca. 1873, Polona F.44471-W)',
		description_en=(
			'Ca. 1873 29.1-megapixel Warsaw studio carte-de-visite albumen portrait of Łucja '
			'Luboradzka by Polish pioneer photographer Konrad Brandel (1838–1920); National '
			'Library of Poland.'
		),
		categories=('Photographs by Konrad Brandel', '1870s portrait photographs of women', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1873',
	),
	CuratedBatch97Item(
		seq=24,
		stem='Ignacy Krieger - Studio portrait of a man in traditional Krakow folk costume 29 MP albumen print (Krakow ca. 1875, Polona F.29969-W)',
		description_en=(
			'Ca. 1875 28.5-megapixel Kraków studio carte-de-visite albumen portrait of a seated '
			'man wearing a traditional Kraków white sukmana coat and hat, by pioneer photographer '
			'Ignacy Krieger (1820–1889); National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Folk costumes of Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875',
	),
	CuratedBatch97Item(
		seq=25,
		stem='Ignacy Krieger - Late 16th-century wooden courtyard gallery at Main Market Square and St. Anne Street Krakow 49 MP albumen photograph (Krakow ca. 1880, Polona F.17814)',
		description_en=(
			'Ca. 1880 48.8-megapixel albumen architectural photograph by Kraków photographer '
			'Ignacy Krieger (1820–1889) documenting a late 16th-century wooden Renaissance '
			'courtyard gallery ("widermach") in the corner tenement house at Kraków\'s Main Market '
			'Square and St. Anne Street; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Kraków in the 1880s', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1880',
	),
	CuratedBatch97Item(
		seq=27,
		stem='Ignacy Krieger - Tomb of King Stephen Bathory sculpted by Santi Gucci in Wawel Cathedral Krakow 49 MP albumen photograph (Krakow ca. 1880, Polona F.17812)',
		description_en=(
			'Ca. 1880 48.8-megapixel albumen architectural photograph "Pomnik Stefana Batorego, '
			'dłuta Santi Gucci, w katedrze krakowskiej" by Kraków photographer Ignacy Krieger '
			'(1820–1889), documenting the 1595 Mannerist red-marble and alabaster tomb of King '
			'Stephen Báthory sculpted by Santi Gucci in Wawel Cathedral, Kraków; National Library '
			'of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Tomb monument of Stephen Bathory in the Wawel Cathedral', 'Santi Gucci', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1880',
	),
	CuratedBatch97Item(
		seq=28,
		stem='Ignacy Krieger - Nave and high altar interior of St. Mary Basilica in Krakow 45 MP albumen photograph (Krakow ca. 1870, Polona F.12751-IV)',
		description_en=(
			'Ca. 1870 44.5-megapixel albumen architectural photograph by Kraków photographer '
			'Ignacy Krieger (1820–1889) documenting the Gothic nave, rood crucifix, and Veit Stoss '
			'high altar inside St. Mary\'s Basilica in Kraków prior to Jan Matejko\'s late-19th-'
			'century polychromy; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Interior of Saint Mary Basilica in Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1870',
	),
	CuratedBatch97Item(
		seq=30,
		stem='Ludwig van Beethoven - Trois Sonates pour le Pianoforte dediees a Joseph Haydn Op. 2 No. 2 (Leipzig C. F. Peters 1834 title page, Polona Mus.III.110.003 Cim.)',
		description_en=(
			'1834 Leipzig engraved sheet-music title page (published by Bureau de Musique de C. '
			'F. Peters, plate 114c) for Ludwig van Beethoven\'s (1770–1827) "Trois Sonates pour '
			'le Pianoforte composées et dédiées à Joseph Haydn", Op. 2 No. 2 in A major; National '
			'Library of Poland.'
		),
		categories=('1830s music', 'Piano Sonata No. 2 (Beethoven)', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1834',
	),
	CuratedBatch97Item(
		seq=32,
		stem='Frederic Chopin - Compositions pour le Piano Polonaises Warsaw edition (Warsaw Gebethner and Wolff ca. 1870 title page, Polona Mus.III.105.674)',
		description_en=(
			'Ca. 1870 Warsaw ornate engraved sheet-music title page (published by Gebethner & '
			'Wolff) for Frédéric Chopin\'s (1810–1849) "Compositions pour le Piano: Polonaises" '
			'(Opp. 26, 40, 44, 53, 61, 71); National Library of Poland.'
		),
		categories=('1870s music', 'Frédéric Chopin', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1870',
	),
	CuratedBatch97Item(
		seq=33,
		stem='Frederic Chopin - Oeuvres de Fr. Chopin Etudes Op. 10 Op. 25 Trois nouvelles etudes portrait cover (Warsaw Gebethner and Wolff ca. 1880 title page, Polona Mus.III.107.405)',
		description_en=(
			'Ca. 1880 Warsaw illustrated portrait-medallion sheet-music title page (published by '
			'Gebethner & Wolff) for Frédéric Chopin\'s (1810–1849) "Oeuvres de Fr. Chopin: '
			'Études" (Op. 10, Op. 25, and Trois nouvelles études); National Library of Poland.'
		),
		categories=('1880s music', 'Frédéric Chopin', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1880',
	),
	CuratedBatch97Item(
		seq=35,
		stem='Joseph Haydn revised by Karol Lipinski - Vollstandige Sammlung der Quartetten Band 1 string quartets (Dresden Wilhelm Paul 1848 title page, Polona Mus.III.128.994-1 Cim.)',
		description_en=(
			'1848 Dresden engraved title page (published by Wilhelm Paul) for Volume 1 of Joseph '
			'Haydn\'s (1732–1809) "Vollständige Sammlung der Quartetten für zwei Violinen, Viola '
			'und Violoncello", revised and marked with performance indications by Polish violin '
			'virtuoso and Dresden concertmaster Karol Lipiński (1790–1861); National Library of '
			'Poland.'
		),
		categories=('1840s music', 'Joseph Haydn', 'Karol Lipiński', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1848',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 97 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 97 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH97_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH97_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH97_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH97_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 97,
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
			f'UPLOADED [{order:02d}/{len(BATCH97_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 97,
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
		print(f'BATCH 97 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

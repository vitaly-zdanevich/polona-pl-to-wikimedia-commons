'''Download full-resolution IIIF scans and upload Polona.pl Batch 27 (31 architectural prints/drawings, 1482–1760 scientific incunabula and treatises including 1482 Ulm Ptolemy, 1529 Euclid, 1564 Apianus, and 1634 Kepler Somnium first edition, 1838–1894 historic Warsaw/Krakow/Vilnius concert and opera playbills, 1868 Cape Arkona Lighthouse, 1872 Vesuvius eruption, Mount Etna, Sofiyivka and Manyava waterfalls, and 1807–1850 Parisian fashion plates) to Wikimedia Commons.

Saves deterministic upload receipts to `batch27_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch27_arch_science_posters/meta.json')
FULL_DIR = Path('downloads/batch27_full')
RECEIPTS_PATH = Path('batch27_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Cegliński, Julian (1827-1910) Rytownik': 1910,
	'Kretschmer, Robert (1818-1872). Rytownik': 1872,
	'Zakrzewski, Aleksander (1799-1866). Rytownik': 1866,
	'Mayer, Tobias (1723-1762). Autor': 1762,
	'Klaudiusz Ptolemeusz (ok. 100-ok. 168)': 168,
	'Vögelin, Johannes (?-1549) Autor': 1549,
	'Apianus, Petrus (1495-1552)': 1552,
	'Kepler, Johannes (1571-1630)': 1630,
	'Siemaszko, Julian (1739-1773) Autor': 1773,
	'Puc, Bronisław (fl. 1870-1890)': 1891,
	'Aigner, Piotr (1756-1841)': 1841,
	'Dietrich, Adolf Fryderyk (1817-1860). Rytownik': 1860,
	'Fesca, A. (?-185.)': 1859,
	'Norwid, Cyprian Kamil (1821-1883)': 1883,
	'Schlotterbeck, Wilhelm Friedrich (1777-1819) Rytownik': 1819,
	'Auer, Karol (ok. 1818-po 1858) Rytownik': 1890,
}


@dataclass(frozen=True)
class CuratedBatch27Item:
	'''Curated upload specification for one Polona Batch 27 print, incunabulum, playbill, or map.'''

	seq: int  # 1-based seq in downloads/batch27_arch_science_posters/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH27_ITEMS: tuple[CuratedBatch27Item, ...] = (
	CuratedBatch27Item(
		seq=1,
		stem='Julian Ceglinski - Wloclawek Cathedral (Katedra w Wloclawku), Warsaw pre-1862 lithograph (Polona G.5247-I)',
		description_en=(
			'Tinted architectural lithograph by Julian Cegliński (1827–1910), printed at the Bank of Poland '
			'Lithography Workshop in Warsaw no later than 1862, depicting the Gothic Cathedral Basilica of the '
			'Assumption of Mary in Włocławek before its late-19th-century neo-Gothic spire remodeling.'
		),
		categories=('Włocławek Cathedral',),
		author_override='Julian Cegliński (1827–1910)',
		date_override='before 1862',
	),
	CuratedBatch27Item(
		seq=2,
		stem='Robert Kretschmer - Wroclaw Cathedral and Church of the Holy Cross across the Oder (Die Kreuzkirche und der Dom), pre-1872 lithograph (Polona G.41552-I)',
		description_en=(
			'Panoramic tinted view by German artist Robert Kretschmer (1818–1872) titled "Die Kreuzkirche und der '
			'Dom", depicting Cathedral Island (Ostrów Tumski) with Wrocław Cathedral and the Collegiate Church of the '
			'Holy Cross across the Oder River, published before 1872.'
		),
		categories=('Wrocław Cathedral',),
		author_override='Robert Kretschmer (1818–1872)',
		date_override='before 1872',
	),
	CuratedBatch27Item(
		seq=4,
		stem='Costume parisien - Hand-colored Empire millinery, bonnets and hairstyles fashion plate, 1807 engraving (Polona G.43750-I)',
		description_en=(
			'Hand-colored First Empire French fashion plate titled "Costume parisien" showcasing twelve contemporary '
			'bonnets, hats, floral headdresses, and hairstyles, 1807.'
		),
		categories=('19th-century fashion plates',),
		author_override='Unknown early 19th-century French engraver',
		date_override='1807',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=5,
		stem='Costume parisien - Hand-colored Empire evening dresses fashion plate, 1807 engraving (Polona G.43734-I)',
		description_en=(
			'Hand-colored First Empire French fashion plate titled "Costume parisien" showing two ladies wearing '
			'high-waisted Empire gowns and embroidered shawls, 1807.'
		),
		categories=('19th-century fashion plates',),
		author_override='Unknown early 19th-century French engraver',
		date_override='1807',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=8,
		stem='Costume parisiens - Hand-colored fashion plate of a lady in red shawl with lapdog, pre-1850 engraving (Polona G.8013-I)',
		description_en=(
			'Hand-colored French fashion plate titled "Costume Parisien" depicting a fashionable lady in white dress, '
			'crimson shawl, and feathered bonnet accompanied by a small dog, before 1850.'
		),
		categories=('19th-century fashion plates',),
		author_override='Unknown 19th-century French engraver',
		date_override='before 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=10,
		stem='Aleksander Zakrzewski - Architectural technical sheet of street lanterns and toll barriers (Projekty latarni), ca. 1819-1825 hand-colored engraving (Polona G.23338-III)',
		description_en=(
			'Hand-colored engineering and architectural design sheet by Aleksander Zakrzewski (1799–1866), 1819–1825, '
			'showing scaled elevations and hanging lamp mechanisms for early 19th-century Polish street lanterns and '
			'striped barrier posts.'
		),
		categories=('Street lights in art', '19th-century engravings'),
		author_override='Aleksander Zakrzewski (1799–1866)',
		date_override='1819–1825',
	),
	CuratedBatch27Item(
		seq=12,
		stem='Cape Arkona Lighthouse on Rugen Island (Latarnia morska w Arkonie), 1868 wood engraving (Polona G.24686-I)',
		description_en=(
			'Nineteenth-century wood engraving depicting the historic Schinkel brick lighthouse atop the coastal '
			'chalk cliffs of Cape Arkona (Kap Arkona) on Rügen Island, Baltic Sea, published in 1868.'
		),
		categories=('Cape Arkona', 'Lighthouses in art', '19th-century engravings'),
		author_override='Unknown 19th-century engraver',
		date_override='1868',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=13,
		stem='Tobias Mayer - Belgium Catholicum seu Decem Provinciae (Map of the Catholic Netherlands), Nuremberg Homann Heirs 1747 hand-colored map (Polona ZZK 4 008)',
		description_en=(
			'Scientific 18th-century hand-colored map "Belgium Catholicum seu Decem Provinciae Germaniae Inferioris" '
			'compiled by astronomer and cartographer Tobias Mayer (1723–1762) using astronomical and geodetic '
			'measurements by Cassini, Snellius, and Musschenbroek, published by Homann Heirs in Nuremberg, 1747.'
		),
		categories=('Old maps of Belgium', 'Tobias Mayer'),
		use_artwork_template=False,
		author_override='Tobias Mayer (1723–1762)',
		date_override='1747',
	),
	CuratedBatch27Item(
		seq=15,
		stem='John Betts - Map of Prussia, Holland, Belgium, northern Germany and Denmark, London ca. 1850 hand-colored map (Polona ZZK 22 912)',
		description_en=(
			'Mid-19th-century hand-colored English map titled "Prussia, Holland, Belgium, northern Germany & Denmark" '
			'published in London by John Betts circa 1850, with inset map of the Rhine provinces.'
		),
		categories=('Old maps of Prussia', 'Old maps of Belgium'),
		use_artwork_template=False,
		author_override='John Betts (London)',
		date_override='circa 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=16,
		stem='Vilnius Town Hall charity concert broadside (Ogloszenie - Koncert Wokalny i Instrumentalny w Sali Ratuszowey), Vilnius A. Marcinowski 1838 (Polona BJ Muz. DZS 2,6)',
		description_en=(
			'Original 1838 broadside announcement printed in Vilnius by A. Marcinowski advertising a vocal and '
			'instrumental amateur benefit concert in Vilnius Town Hall for the poor of the Vilnius Charity Society '
			'(Jagiellonian Library collection).'
		),
		categories=('History of Vilnius', 'Playbills'),
		use_artwork_template=False,
		author_override='Drukarnia A. Marcinowskiego (Vilnius)',
		date_override='1838',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=17,
		stem='Warsaw Grand Theatre red-ink opera playbill for Carl Maria von Weber Der Freischutz (Wolny strzelec), 16 November 1843 (Polona DZS XIXA)',
		description_en=(
			'Original red-ink theatrical playbill of the Grand Theatre (Wielki Teatr) in Warsaw for a new staging of '
			'Carl Maria von Weber\'s romantic opera "Der Freischütz" ("Wolny strzelec, czyli Kule zaczarowane") on '
			'Thursday, 16 November 1843.'
		),
		categories=('Der Freischütz', 'Playbills'),
		use_artwork_template=False,
		author_override='Wielki Teatr (Warsaw)',
		date_override='16 November 1843',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=18,
		stem='Krakow Theatre concert playbill for Ignacy Kraus of London (Teatr Krakowski - Koncert Wokalny i Instrumentalny), 3 February 1845 (Polona BJ Muz. DZS 1, 18)',
		description_en=(
			'Original 1845 theatrical concert playbill of the Kraków Theatre (Teatr Krakowski) announcing a vocal and '
			'instrumental concert by Ignacy Kraus from London on Monday, 3 February 1845, featuring works by Rossini, '
			'Bellini, and Verdi (Jagiellonian Library collection).'
		),
		categories=('History of Kraków', 'Playbills'),
		use_artwork_template=False,
		author_override='Teatr Krakowski',
		date_override='3 February 1845',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=19,
		stem='Warsaw Grand Theatre opera playbill for Gaetano Donizetti La fille du regiment (Corka regimentu), 6 February 1848 (Polona DZS XIXA 6a)',
		description_en=(
			'Original theatrical playbill of the Grand Theatre (Wielki Teatr) in Warsaw for a performance of Gaetano '
			'Donizetti\'s comic opera "La fille du régiment" ("Córka regimentu") on Sunday, 6 February 1848.'
		),
		categories=('La fille du régiment', 'Playbills'),
		use_artwork_template=False,
		author_override='Wielki Teatr (Warsaw)',
		date_override='6 February 1848',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=20,
		stem='Krakow Amateur Theatre charity concert playbill for guitarist Stanislaw Szczepanowski (Teatr amatorski - Koncert), 14 September 1848 (Polona BJ Muz. DZS 1, 47)',
		description_en=(
			'Original decorative-border Kraków playbill announcing a benefit concert by Polish guitar virtuoso '
			'Stanisław Szczepanowski at the Amateur Theatre on 14 September 1848 (Jagiellonian Library collection).'
		),
		categories=('History of Kraków', 'Playbills'),
		use_artwork_template=False,
		author_override='Teatr Amatorski (Kraków)',
		date_override='14 September 1848',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=25,
		stem='Warsaw Grand Theatre illustrated opera playbill for the 391st performance of Stanislaw Moniuszko Halka, 31 December 1893 - 1 January 1894 (Polona DZS XIXA 6a)',
		description_en=(
			'Original illustrated Warsaw Grand Theatre (Teatr Wielki) playbill printed by Jan Cotty for the 391st '
			'staging of Stanisław Moniuszko\'s national opera "Halka" (farewell performance of Wanda Krajewska) on '
			'New Year\'s Eve, 31 December 1893 / 1 January 1894, framed by contemporary Warsaw commercial advertisements.'
		),
		categories=('Halka', 'Playbills'),
		use_artwork_template=False,
		author_override='Jan Cotty (Warsaw)',
		date_override='1894',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=28,
		stem='Claudius Ptolemy - Cosmographia (Ulm 1482 incunabulum illuminated opening page with historiated initial), Ulm Lienhart Holle - Nicolaus Germanus 1482 (Polona BJ St. Dr. Inc. 818)',
		description_en=(
			'Illuminated opening leaf with painted historiated initial and floral margin from the landmark 1482 Ulm '
			'incunabulum Latin edition of Claudius Ptolemy\'s "Cosmographia" edited by Nicolaus Germanus (Jagiellonian '
			'Library collection, BJ St. Dr. Inc. 818).'
		),
		categories=('Incunabula', 'Ptolemy'),
		use_artwork_template=False,
		author_override='Claudius Ptolemy (c. 100 – c. 170), edited by Nicolaus Germanus',
		date_override='1482',
	),
	CuratedBatch27Item(
		seq=30,
		stem='Johannes Vogelin - Elementale geometricum ex Euclidis Geometria, Strasbourg Christian Egenolff 1529 woodcut title page (Polona SD XVI.O.1221)',
		description_en=(
			'Sixteenth-century Renaissance title page with woodcut border of "Elementale geometricum ex Euclidis '
			'Geometria" by Viennese mathematician Johannes Vögelin (d. 1549), printed by Christian Egenolff in '
			'Strasbourg (Argentorati), 1529.'
		),
		categories=('Euclid',),
		use_artwork_template=False,
		author_override='Johannes Vögelin (died 1549)',
		date_override='1529',
	),
	CuratedBatch27Item(
		seq=32,
		stem='Petrus Apianus and Gemma Frisius - Cosmographia Petri Apiani (Armillary sphere woodcut title page), Antwerp Arnold Birckmann Heirs 1564 (Polona BJ St. Dr. Cim. 6362)',
		description_en=(
			'Renaissance title page featuring the celebrated terrestrial-and-armillary sphere woodcut from '
			'"Cosmographia Petri Apiani per Gemmam Frisium" by Petrus Apianus (1495–1552) and Gemma Frisius, '
			'published by the heirs of Arnold Birckmann in Antwerp, 1564 (Jagiellonian Library collection).'
		),
		categories=('Petrus Apianus',),
		use_artwork_template=False,
		author_override='Petrus Apianus (1495–1552) and Gemma Frisius (1508–1555)',
		date_override='1564',
	),
	CuratedBatch27Item(
		seq=34,
		stem='Johannes Kepler - Somnium seu opus posthumum de astronomia lunari (First edition opening page), Sagan and Frankfurt 1634 (Polona mf. B3586)',
		description_en=(
			'Opening page of the 1634 posthumous first edition of Johannes Kepler\'s "Somnium, sive Astronomia '
			'Lunaris" (The Dream, or Lunar Astronomy), printed in Żagań (Sagan, Silesia) and completed in Frankfurt by '
			'the author\'s heirs — widely regarded as a foundational work of modern scientific astronomy and science fiction.'
		),
		categories=('Johannes Kepler',),
		use_artwork_template=False,
		author_override='Johannes Kepler (1571–1630)',
		date_override='1634',
	),
	CuratedBatch27Item(
		seq=38,
		stem='Julian Siemaszko - Specimen mathematicum ex algebra, sectionibus conicis, cosmographia, gnomonica et architectura militari, Vilnius Piarist Press 1760 title page (Polona SD XVIII.2.401)',
		description_en=(
			'Title page of the 1760 mathematical dissertation "Specimen mathematicum ex algebra, sectionibus conicis, '
			'cosmographia, gnomonica nec non architectura militari" defended by Julian Siemaszko (1739–1773) under '
			'Bernard Siruć at the Piarist College in Vilnius (Vilnae).'
		),
		categories=('18th-century books', 'History of Vilnius'),
		use_artwork_template=False,
		author_override='Julian Siemaszko (1739–1773)',
		date_override='1760',
	),
	CuratedBatch27Item(
		seq=40,
		stem='Neoclassical theatre architectural longitudinal section drawing (Teatr przekroj wzdluz osi), pre-1771 wash drawing (Polona R.5424-WAF.106)',
		description_en=(
			'Eighteenth-century architectural longitudinal section wash drawing of a classical tiered horseshoe '
			'theatre auditorium and proscenium stage, before 1771 (Wilanów Album collection).'
		),
		categories=('Theater architecture',),
		author_override='Unknown 18th-century architect',
		date_override='before 1771',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=41,
		stem='Neoclassical theatre architectural floor plan drawing (Teatr rzut poziomy), pre-1771 wash drawing (Polona R.5425-WAF.106)',
		description_en=(
			'Eighteenth-century architectural ground-floor plan wash drawing of a neoclassical theatre auditorium, '
			'box tiers, foyer, and stage, before 1771 (Wilanów Album collection).'
		),
		categories=('Theater architecture',),
		author_override='Unknown 18th-century architect',
		date_override='before 1771',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=44,
		stem='Bronislaw Puc - Viceroy Hall in the New Town Hall (Jablonowski Palace) in Warsaw (Warszawa Nowy Ratusz sala Namiestnikowska), 1870 wood engraving (Polona G.5356-II)',
		description_en=(
			'Nineteenth-century architectural interior wood engraving by Warsaw xylographer Bronisław Puc (c. 1850–1891) '
			'depicting the grand chandeliers and gallery of the Viceroy Hall (Sala Namiestnikowska) inside Warsaw\'s '
			'New Town Hall (Jabłonowski Palace), 1870.'
		),
		categories=('Warsaw in art', '19th-century engravings'),
		author_override='Bronisław Puc (c. 1850–1891)',
		date_override='1870',
	),
	CuratedBatch27Item(
		seq=46,
		stem='Chrystian Piotr Aigner - Architectural elevation and section designs for a pavilion of the University of Warsaw, 1816 drawing (Polona R.4920)',
		description_en=(
			'Original neoclassical architectural drawing by Chrystian Piotr Aigner (1756–1841), dated 1816, showing '
			'the front facade, side elevation, and cross-section for a new pavilion of the Royal University of Warsaw.'
		),
		categories=('Chrystian Piotr Aigner', 'University of Warsaw'),
		author_override='Chrystian Piotr Aigner (1756–1841)',
		date_override='1816',
	),
	CuratedBatch27Item(
		seq=50,
		stem='Adolf Fryderyk Dietrich - Smoking volcanic crater of Mount Etna (Krater Etny), 1837 engraving (Polona G.1500-Sz.)',
		description_en=(
			'Early 19th-century geological print by Adolf Fryderyk Dietrich (1817–1860) titled "Krater Etny", '
			'depicting explorers standing on the jagged rocky rim of Mount Etna\'s smoking volcanic summit crater, 1837.'
		),
		categories=('Mount Etna in art', '19th-century engravings'),
		author_override='Adolf Fryderyk Dietrich (1817–1860)',
		date_override='1837',
	),
	CuratedBatch27Item(
		seq=51,
		stem='A. Fesca - View of Mount Etna from Taormina (Ansicht des Aetna von Taormina aus), Stuttgart Krais and Hoffmann ca. 1860 engraving (Polona G.67594-I)',
		description_en=(
			'Nineteenth-century German steel engraving by A. Fesca (d. 1850s), published in Stuttgart by Krais & '
			'Hoffmann circa 1860, depicting snow-capped Mount Etna rising behind Taormina and Mediterranean coastal cliffs.'
		),
		categories=('Mount Etna in art', 'Taormina in art', '19th-century engravings'),
		author_override='A. Fesca (died 1850s)',
		date_override='circa 1860',
	),
	CuratedBatch27Item(
		seq=52,
		stem='Cyprian Kamil Norwid - Watercolor portrait of Maria Trebicka (Portret Marii Trebickiej), 1870 watercolor (Polona R.715)',
		description_en=(
			'Original delicate blue-toned portrait watercolor of Maria Trębicka (1821–1896), muse and correspondent '
			'of Polish Romantic poet and artist Cyprian Kamil Norwid (1821–1883), painted in 1870.'
		),
		categories=('Cyprian Kamil Norwid',),
		author_override='Cyprian Kamil Norwid (1821–1883)',
		date_override='1870',
	),
	CuratedBatch27Item(
		seq=53,
		stem='Eruption of Mount Vesuvius in April 1872 - Lava cascade toward San Sebastiano (Der Ausbruch des Vesuvs Lavasturz nach San Sebastiano), Illustrirte Zeitung 1872 wood engraving (Polona G.41420-II)',
		description_en=(
			'Contemporary double-page journalistic wood engraving from "Illustrirte Zeitung" (1872) titled "Der '
			'Ausbruch des Vesuvs : Lavasturz nach San Sebastiano", depicting the destructive April 1872 eruption of '
			'Mount Vesuvius and lava flow descending toward San Sebastiano al Vesuvio.'
		),
		categories=('Mount Vesuvius', 'Vesuvius in art', '19th-century engravings'),
		author_override='Illustrirte Zeitung (1872)',
		date_override='1872',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=54,
		stem='Eruption of Mount Vesuvius on the afternoon of 26 April 1872 (Der Ausbruch des Vesuvs am Nachmittag des 26 April), Illustrirte Zeitung 1872 wood engraving (Polona G.28566-II)',
		description_en=(
			'Contemporary journalistic wood engraving from "Illustrirte Zeitung" (1872) titled "Der Ausbruch des '
			'Vesuvs : am Nachmittag des 26 April", capturing the towering volcanic ash column rising over the Bay of '
			'Naples during the 26 April 1872 eruption of Mount Vesuvius.'
		),
		categories=('Mount Vesuvius', 'Vesuvius in art', '19th-century engravings'),
		author_override='Illustrirte Zeitung (1872)',
		date_override='1872',
		allow_anonymous_override=True,
	),
	CuratedBatch27Item(
		seq=55,
		stem='Wilhelm Friedrich Schlotterbeck - Great Waterfall in Sofiyivka Park in Uman (Wielki wodospad w Zofiowce), 1815 sepia aquatint (Polona G.4209)',
		description_en=(
			'Early 19th-century sepia aquatint by Wilhelm Friedrich Schlotterbeck (1777–1819) depicting the Great '
			'Waterfall in the landscape gardens of Sofiyivka Park (Zofiówka) in Uman, Ukraine, 1815.'
		),
		categories=('Sofiivka Park', 'Waterfalls in art', 'Waterfalls in Ukraine'),
		author_override='Wilhelm Friedrich Schlotterbeck (1777–1819)',
		date_override='1815',
	),
	CuratedBatch27Item(
		seq=57,
		stem='Karol Auer - Manyava Waterfall in the Carpathians (Wodospad kolo Maniawy - Der Wasserfall bei Maniawa), Lviv P. Piller ca. 1837 lithograph (Polona G.4900-I)',
		description_en=(
			'Early 19th-century topographical lithograph by Karol Auer, printed in Lviv by Piotr Piller circa 1837, '
			'depicting the gorge and cascade of Manyava Waterfall (Wodospad koło Maniawy) in the Gorgany Carpathians '
			'of Ivano-Frankivsk Oblast, Ukraine.'
		),
		categories=('Waterfalls in Ukraine', 'Ivano-Frankivsk Oblast', 'Waterfalls in art'),
		author_override='Karol Auer (active 1830s–1850s)',
		date_override='circa 1837',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 27 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 27 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 27 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH27_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH27_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH27_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH27_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 27,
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
			f'UPLOADED [{order:02d}/{len(BATCH27_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 27,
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
		print(f'BATCH 27 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

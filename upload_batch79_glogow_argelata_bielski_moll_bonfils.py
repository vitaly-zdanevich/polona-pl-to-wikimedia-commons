'''Download full-resolution IIIF scans and upload Polona.pl Batch 79 (34 verified 1494-1890 incunabula,
Renaissance astronomy/medicine/chronicles, 160-201 MP Herman Moll/Nicolas Sanson/Warsaw/St. Petersburg maps,
128 MP Italian illuminated Graduale folio, verso-verified Ignacy Krieger & 68 MP Félix Bonfils photography,
35.6 MP Fielding Bodiam Castle aquatint, historic 1777-1810 Polish royal universals & broadsides, and
1795-1890 European/American sheet music: pushing our archive toward 2,000 live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch79_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch79_discovery/meta.json')
FULL_DIR = Path('downloads/batch79_full')
RECEIPTS_PATH = Path('batch79_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Jan z Głogowa (1445-1507)': 1507,
	'Proclus (około 410-485)': 485,
	'Sacro Bosco, Joannes de (ok. 1195-1256) Autor': 1256,
	'Joannes de Sacrobosco (ca 1195-1256)': 1256,
	'Guilelmus Parisiensis (1437-1485)': 1485,
	'Argelata, Petrus de (?-1423) Autor': 1423,
	'Bielski, Joachim (1540-1599)': 1599,
	'Zaborowski, Stanisław (ok. 1470-1530) Autor': 1530,
	'Kromer, Marcin (1512-1589)': 1589,
	'Moll, Herman (ca 1654-1732)': 1732,
	'Kitchin, Thomas (1719-1784)': 1784,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Krieger, Ignacy (1820-1889) Fotografie': 1889,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Bonfils, Félix (1831-1885)': 1885,
	'Finden, Edward Francis (1791-1857) Rytownik': 1857,
	'Fielding, Theodore Henry Adolphus (1781-1851)': 1851,
	'Dietrich, Friedrich Christoph (1779-1847)': 1847,
	'Stanisław August Poniatowski (król Polski ; 1732-1798) Autor': 1798,
	'Waldteufel, Émile (1837-1915)': 1915,
	'King, Matthew Peter (1773-1823). Kompozytor': 1823,
}


@dataclass(frozen=True)
class CuratedBatch79Item:
	'''Curated upload specification for one Polona Batch 79 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH79_ITEMS: tuple[CuratedBatch79Item, ...] = (
	CuratedBatch79Item(
		seq=1,
		stem='Jan z Glogowa - Introductorium astronomie in ephemerides with Poland Lithuania Krakow coats of arms woodcut (Krakow Ungler Lern 1514 title page, Polona 41754710)',
		description_en=(
			'1514 Kraków woodcut title page (printed by Florian Ungler and Wolfgang Lern) of Polish astronomer '
			'and Jagiellonian University professor Jan of Głogów\'s (1445–1507) treatise "Introductorium astronomie '
			'in ephemerides", depicting two angels holding the coats of arms of Poland, Lithuania, and Kraków; '
			'National Library of Poland.'
		),
		categories=('1514 books', 'Jan of Głogów', 'Books about astronomy', 'Books published in Kraków'),
	),
	CuratedBatch79Item(
		seq=2,
		stem='Proclus Diadochus - Sphaera translated by Thomas Linacre (Leipzig Martin Landsberg 1497-1500 incunabulum title page, Polona BJ St. Dr. Inc. 43)',
		description_en=(
			'1497–1500 Leipzig Gothic incunabulum title page (printed by Martin Landsberg) of Neoplatonist '
			'philosopher Proclus\'s (ca. 410–485) astronomical treatise "Sphaera" in the Latin translation by '
			'English humanist Thomas Linacre (ca. 1460–1524); Jagiellonian Library, Kraków.'
		),
		categories=('1500 books', 'Incunabula', 'Proclus', 'Books about astronomy', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch79Item(
		seq=3,
		stem='Johannes de Sacrobosco - Opusculum spericum Sphaera mundi (Leipzig Martin Landsberg ca. 1494 incunabulum title page, Polona 136285675)',
		description_en=(
			'ca. 1494 Leipzig Gothic incunabulum title page (printed by Martin Landsberg) of medieval astronomer '
			'Johannes de Sacrobosco\'s (ca. 1195–1256) "Opusculum spericum" ("De sphaera mundi"); '
			'National Library of Poland.'
		),
		categories=('1494 books', 'Incunabula', 'Johannes de Sacrobosco', 'De sphaera mundi', 'Books about astronomy'),
	),
	CuratedBatch79Item(
		seq=5,
		stem='Johannes de Sacrobosco and Elie Vinet - Sphaera emendata with armillary sphere woodcut (Cologne Maternus Cholinus 1581 title page, Polona SD XVI.O.876)',
		description_en=(
			'1581 Cologne title page with armillary sphere woodcut (printed by Maternus Cholinus) of Johannes de '
			'Sacrobosco\'s "Sphaera emendata" edited with scholia by French Renaissance humanist Élie Vinet '
			'(1509–1587) alongside treatises by Pierio Valeriano (1477–1558) and Pedro Nunes (1502–1578); '
			'National Library of Poland.'
		),
		categories=('1581 books', 'De sphaera mundi', 'Élie Vinet', 'Books published in Cologne', 'Books about astronomy'),
	),
	CuratedBatch79Item(
		seq=6,
		stem='Guilelmus Parisiensis - Postilla Guillermi super Epistolas et Evangelia (Krakow Maciej Szarfenberg 1541 woodcut title page, Polona BJ St. Dr. Cim. 4400)',
		description_en=(
			'1541 Kraków Renaissance architectural woodcut title page (printed by Maciej Szarfenberg) of Guilelmus '
			'Parisiensis\'s (1437–1485) liturgical commentary "Postilla Guillermi super Epistolas et Evangelia"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('1541 books', 'Books published in Kraków', 'Biblioteka Jagiellońska', 'Title pages'),
	),
	CuratedBatch79Item(
		seq=7,
		stem='Petrus de Argelata Pietro d Argellata - Chirurgia (Venice Bonetus Locatellus Octavianus Scotus 1497-1498 incunabulum title page, Polona 136382491)',
		description_en=(
			'22 February 1497/1498 Venetian incunabulum title page with Octavianus Scotus printer\'s mark '
			'(printed by Bonetus Locatellus) of Italian surgeon Pietro d\'Argellata\'s (Petrus de Argelata, '
			'd. 1423) treatise "Chirurgia"; National Library of Poland.'
		),
		categories=('1498 books', 'Incunabula', 'History of surgery', 'Books about medicine'),
	),
	CuratedBatch79Item(
		seq=10,
		stem='Marcin Bielski and Joachim Bielski - Kronika polska full Renaissance woodcut title page (Krakow Jakub Siebeneicher 1597, Polona 75003715)',
		description_en=(
			'1597 Kraków full-resolution Renaissance woodcut title page (printed by Jakub Siebeneicher) of '
			'"Kronika polska, Marcina Bielskiego. Nowo przez Ioachima Bielskiego syna iego wydana", the expanded '
			'Polish chronicle edited and published by Joachim Bielski (1540–1599); Princes Czartoryski Library, '
			'National Museum in Kraków.'
		),
		categories=('1597 books', 'Marcin Bielski', 'Books published in Kraków', '16th-century books from Poland', 'Title pages'),
	),
	CuratedBatch79Item(
		seq=11,
		stem='Stanislaw Zaborowski - De celibatu christianorum et presertim sacerdotum (Krakow Florian Ungler 31 July 1529 title page, Polona SD XVI.O.187)',
		description_en=(
			'31 July 1529 Kraków Renaissance woodcut-border title page (printed by Florian Ungler) of Polish '
			'jurist and grammarian Stanisław Zaborowski\'s (ca. 1470–1530) treatise "De celibatu christianorum '
			'et presertim sacerdotum ac virginum"; National Library of Poland.'
		),
		categories=('1529 books', 'Stanisław Zaborowski', 'Books published in Kraków', '16th-century books from Poland'),
	),
	CuratedBatch79Item(
		seq=12,
		stem='Marcin Kromer - Oratio in funere Sigismundi I regis Poloniae with Royal Eagle woodcut (Krakow Widow of Hieronim Wietor 1548 title page, Polona 11619697)',
		description_en=(
			'1548 Kraków title page with Polish Royal Eagle woodcut (printed by the Widow of Hieronim Wietor) '
			'of Marcin Kromer\'s (1512–1589) funeral oration for King Sigismund I the Old, "Oratio Martini '
			'Cromeri in funere optimi et maximi principis Sigismundi"; National Library of Poland.'
		),
		categories=('1548 books', 'Martinus Cromerus', 'Sigismund I of Poland', 'Books published in Kraków'),
	),
	CuratedBatch79Item(
		seq=13,
		stem='Marcin Kromer - Martini Cromeri Sermones Tres Synodici (Cologne Maternus Cholinus 1566 title page, Polona BJ St. Dr. Cim. 579)',
		description_en=(
			'1566 Cologne title page with Maternus Cholinus printer\'s mark of Polish historian and Prince-Bishop '
			'of Warmia Marcin Kromer\'s (1512–1589) "Martini Cromeri Sermones Tres Synodici"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('1566 books', 'Martinus Cromerus', 'Books published in Cologne', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch79Item(
		seq=14,
		stem='Herman Moll - A new map of the Baltick shewing all the Dominions about it full sheet (London ante 1732, Polona ZZK 9 373)',
		description_en=(
			'Full-sheet hand-colored copperplate map "A new map of the Baltick &c. shewing all the Dominions '
			'about it, with ye great or post roads and principal cross-roads" by Herman Moll (ca. 1654–1732), '
			'covering Scandinavia, the Baltic Sea, Poland-Lithuania, Livonia, and northwestern Russia; '
			'National Library of Poland.'
		),
		categories=('Maps by Herman Moll', 'Old maps of the Baltic Sea', '18th-century maps of Europe'),
	),
	CuratedBatch79Item(
		seq=17,
		stem='Thomas Kitchin - Russia or Moscovy in Europe drawn from the latest authorities (Great Britain ante 1800, Polona ZZK 22 796)',
		description_en=(
			'18th-century British copperplate map "Russia or Moscovy in Europe: drawn from the latest '
			'authorities" by Thomas Kitchin (1719–1784), showing European Russia, Poland, Lithuania, and '
			'neighboring lands; National Library of Poland.'
		),
		categories=('Maps by Thomas Kitchin', '18th-century maps of Russia', '18th-century maps of Europe'),
	),
	CuratedBatch79Item(
		seq=19,
		stem='Nicolas Sanson - Germano-Sarmatia hand-colored antique map (Paris 1655, Polona ZZK 14 800)',
		description_en=(
			'1655 Paris hand-colored copperplate historical map "Germano-Sarmatia in qua Populi maiores Venedi, '
			'et Aestiaei, Peucini, et Bastarnae..." by French royal geographer Nicolas Sanson (1600–1667); '
			'National Library of Poland.'
		),
		categories=('Maps by Nicolas Sanson', '1655 maps', '17th-century maps of Europe', 'Maps of Sarmatia'),
	),
	CuratedBatch79Item(
		seq=20,
		stem='Plan de la ville de Varsovie Napoleonic-era city plan of Warsaw (Paris 1806, Polona ZZK 1 238)',
		description_en=(
			'1806 Paris large-format engraved city plan "Plan de la ville de Varsovie" showing Warsaw along the '
			'Vistula River during the Napoleonic era; National Library of Poland.'
		),
		categories=('1806 maps', 'Old maps of Warsaw'),
	),
	CuratedBatch79Item(
		seq=21,
		stem='Plan de la ville de Dantzig fortress city plan of Gdansk (Leipzig G. G. Sommer 1774, Polona ZZK 7 064)',
		description_en=(
			'1774 Leipzig engraved fortress city plan "Plan de la ville de Dantzig" (G. G. Sommer) showing the '
			'bastion fortifications and waterways of Gdańsk; National Library of Poland.'
		),
		categories=('1774 maps', 'Old maps of Gdańsk'),
	),
	CuratedBatch79Item(
		seq=22,
		stem='Plan de la ville de St Petersbourg hand-colored city plan with Imperial Eagle cartouche (1812, Polona ZZK 21 236)',
		description_en=(
			'1812 hand-colored engraved city plan "Plan de la ville de S.t Pétersbourg" with Imperial Russian '
			'eagle cartouche and multilingual numbered street/landmark index along the Neva delta; '
			'National Library of Poland.'
		),
		categories=('1812 maps', 'Old maps of Saint Petersburg'),
	),
	CuratedBatch79Item(
		seq=27,
		stem='Illuminated Italian Graduale and Antiphonale parchment leaf for St Agnes with Gregorian chant notation (ca. 1401-1600, Polona Rps akc. 16486)',
		description_en=(
			'15th–16th century Italian illuminated parchment liturgical manuscript folio ("Graduale, '
			'antiphonale" fragment) featuring a decorated red initial S ("Stans beata Agnes in medio flamme") '
			'and four-line red Gregorian chant staves with square neumes; National Library of Poland.'
		),
		categories=('Graduals', 'Illuminated manuscripts', 'Gregorian chant', 'National Library of Poland'),
		page_index=1,
	),
	CuratedBatch79Item(
		seq=28,
		stem='Medieval Graduale parchment manuscript fragment with Gregorian chant notation and blue initial (ca. 1401-1800, Polona Rps 12497 IV)',
		description_en=(
			'Medieval-to-early-modern parchment liturgical manuscript leaf ("Graduale" fragment) with Gothic '
			'script, blue decorated initial, and black-and-red Gregorian chant notation; '
			'National Library of Poland.'
		),
		categories=('Graduals', 'Gregorian chant', 'National Library of Poland'),
	),
	CuratedBatch79Item(
		seq=29,
		stem='Ignacy Krieger - Sabre gifted by Pope Innocent XI hunting horn salt cellar and rosary of King John III Sobieski at Czartoryski Museum (Krakow ca. 1885, Polona F.26951)',
		description_en=(
			'ca. 1885 Kraków studio albumen photograph by Ignacy Krieger (1820–1889) depicting historic relics '
			'of King John III Sobieski at the Czartoryski Museum in Kraków: the ceremonial sabre gifted by Pope '
			'Innocent XI, hunting horn, salt cellar, and rosary; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Czartoryski Museum', 'Sabres', 'John III of Poland'),
	),
	CuratedBatch79Item(
		seq=30,
		stem='Ignacy Krieger - Collegium Novum new Jagiellonian University building facade (Krakow 1886, Polona F.17806)',
		description_en=(
			'1886 Kraków albumen photograph by Ignacy Krieger (1820–1889) showing the newly completed neo-Gothic '
			'Collegium Novum main building of Jagiellonian University ("Nowy gmach uniwersytecki"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Collegium Novum', '1886 photographs of Poland'),
	),
	CuratedBatch79Item(
		seq=31,
		stem='Felix Bonfils - Parthenon on the Acropolis of Athens albumen print (ante 1885, Polona F.20399)',
		description_en=(
			'Pre-1885 archival albumen photograph by French photographer Félix Bonfils (1831–1885) depicting the '
			'Parthenon on the Acropolis of Athens, Greece; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Parthenon', '19th-century photographs of Greece'),
	),
	CuratedBatch79Item(
		seq=32,
		stem='Felix Bonfils - Temple of Hephaestus Theseion in Athens albumen print (ante 1885, Polona F.20390)',
		description_en=(
			'Pre-1885 archival albumen photograph by French photographer Félix Bonfils (1831–1885) depicting the '
			'Temple of Hephaestus (Theseion) in Athens, Greece; National Library of Poland.'
		),
		categories=('Félix Bonfils', '19th-century photographs of Greece'),
	),
	CuratedBatch79Item(
		seq=33,
		stem='Felix Bonfils - Parthenon oblique colonnade view on the Acropolis of Athens albumen print (ante 1885, Polona F.20402)',
		description_en=(
			'Pre-1885 archival albumen photograph by French photographer Félix Bonfils (1831–1885) showing an '
			'oblique colonnade view of the Parthenon on the Acropolis of Athens; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Parthenon', '19th-century photographs of Greece'),
	),
	CuratedBatch79Item(
		seq=34,
		stem='Felix Bonfils - Interior of the Church of the Nativity in Bethlehem albumen print (ca. 1875, Polona F.20351)',
		description_en=(
			'ca. 1875 archival albumen photograph by French photographer Félix Bonfils (1831–1885) showing the '
			'nave and sanctuary interior of the Church of the Nativity in Bethlehem; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Church of the Nativity (Bethlehem)'),
	),
	CuratedBatch79Item(
		seq=36,
		stem='Edward Francis Finden - The Areopagus or Mars Hill with the Temple of Theseus Athens (1836 steel engraving, Polona 153009354)',
		description_en=(
			'1836 steel engraving by British engraver Edward Francis Finden (1791–1857) titled "The Areopagus or '
			'Mars Hill: with the Temple of Theseus, Athens"; Provincial Public Library in Lublin.'
		),
		categories=('Edward Francis Finden', 'Areopagus', '1836 prints', 'Athens in art'),
		use_artwork_template=True,
	),
	CuratedBatch79Item(
		seq=37,
		stem='Theodore Henry Adolphus Fielding - Bodiam Castle hand-colored aquatint from British Castles (London Howlett and Brimmer 1825, Polona 66848423)',
		description_en=(
			'1825 hand-colored aquatint plate of Bodiam Castle by English painter and engraver Theodore Henry '
			'Adolphus Fielding (1781–1851) from "British Castles, or a Compendious History of the Ancient '
			'Military Structures of Great Britain" (London: Howlett & Brimmer, 1825); National Library of Poland.'
		),
		categories=('Theodore Henry Adolphus Fielding', 'Bodiam Castle in art', '1825 prints', 'Aquatint'),
		use_artwork_template=True,
	),
	CuratedBatch79Item(
		seq=39,
		stem='Friedrich Christoph Dietrich - View of Marywil Square and Town Hall in Warsaw (Warsaw Dal Trozzo 1827-1828 print, Polona G.33975)',
		description_en=(
			'1827–1828 Warsaw aquatint print by Friedrich Christoph (Fryderyk Krzysztof) Dietrich (1779–1847) '
			'published by Dal Trozzo, "Widok placu przed Marywilem i głównego ratusza w Warszawie = Vue de la '
			'place de Marieville et du palais de la maison de ville"; National Library of Poland.'
		),
		categories=('Fryderyk Krzysztof Dietrich', 'Marywil', 'Warsaw in art', '1820s prints'),
		use_artwork_template=True,
	),
	CuratedBatch79Item(
		seq=41,
		stem='King Stanislaw August Poniatowski - Royal universal to cities of Poland and Lithuania with the Permanent Council (Warsaw 7 March 1777, Polona SD XVIII.3.6235)',
		description_en=(
			'7 March 1777 Warsaw printed royal universal issued by King Stanisław August Poniatowski (1732–1798) '
			'with the Permanent Council ("Rada Nieustająca") addressed to the royal cities of the Polish Crown '
			'and the Grand Duchy of Lithuania; National Library of Poland.'
		),
		categories=('Stanislaus II August of Poland', '1777 in Poland', '1777 documents', '18th-century documents of Poland'),
	),
	CuratedBatch79Item(
		seq=42,
		stem='Duchy of Warsaw Minister of Police proclamation prohibiting gambling (Warsaw 13 February 1810, Polona 57149109)',
		description_en=(
			'13 February 1810 Warsaw official printed broadside of the Minister of Police of the Duchy of Warsaw '
			'reissuing and enforcing the 17 June 1807 prohibition of gambling; National Library of Poland.'
		),
		categories=('Duchy of Warsaw', '1810 in Poland', '1810 documents'),
	),
	CuratedBatch79Item(
		seq=43,
		stem='King Stanislaw August Poniatowski - Royal universal summoning the extraordinary Grodno Sejm (Grodno 6 May 1793, Polona SD XVIII.4.1757)',
		description_en=(
			'6 May 1793 printed royal universal issued in Grodno by King Stanisław August Poniatowski (1732–1798) '
			'summoning the extraordinary Grodno Sejm ("Seym Extra-Ordynaryjny") for 17 June 1793; '
			'National Library of Poland.'
		),
		categories=('Stanislaus II August of Poland', '1793 in Poland', '1793 documents', '18th-century documents of Poland'),
	),
	CuratedBatch79Item(
		seq=44,
		stem='Emile Waldteufel - Pluie d Or Op. 160 Walce wyborowe illustrated lithograph cover (Warsaw M. Arct 1890, Polona Mus.III.115.786)',
		description_en=(
			'1890 Warsaw illustrated floral lithograph cover ("Walce wyborowe E. Waldteufel", published by '
			'M. Arct) for French composer Émile Waldteufel\'s (1837–1915) waltz "Pluie d\'Or" Op. 160; '
			'National Library of Poland.'
		),
		categories=('Émile Waldteufel', 'Waltzes', 'Sheet music from Poland'),
		page_index=1,
	),
	CuratedBatch79Item(
		seq=45,
		stem='Matthew Peter King and Peter Pindar - The Sound of the Harps engraved vocal and harp score (London R. Birchall ca. 1795, Polona Mus.III.127.090)',
		description_en=(
			'ca. 1795 London first-edition engraved sheet music of English composer Matthew Peter King\'s '
			'(1773–1823) "The Sound of the Harps: for one, two or three voices with a harp or piano forte '
			'accompaniment", words by Peter Pindar (John Wolcot, 1738–1819), printed for R. Birchall; '
			'National Library of Poland.'
		),
		categories=('Sheet music from the United Kingdom', 'National Library of Poland'),
	),
	CuratedBatch79Item(
		seq=47,
		stem='The Mazurka Quadrilles and The Cellarius Waltz or New Polski Mazurka engraved piano score (Philadelphia A. Fiot ca. 1850, Polona BJ Muz. 26304 III)',
		description_en=(
			'ca. 1850 Philadelphia engraved piano sheet music "The Mazurka Quadrilles: The Cellarius Waltz or '
			'New Polski Mazurka" published by A. Fiot; Jagiellonian Library, Kraków.'
		),
		categories=('Mazurkas', 'Sheet music from the United States', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch79Item(
		seq=48,
		stem='Polish Patriots March or Marsch der Sensentrager arranged for piano (Philadelphia Lee and Walker ca. 1850, Polona BJ Muz. 26328 III)',
		description_en=(
			'ca. 1850 Philadelphia engraved piano sheet music "Polish Patriot\'s March or Marsch der '
			'Sensenträger" published by Lee & Walker; Jagiellonian Library, Kraków.'
		),
		categories=('Marches (music)', 'Sheet music from the United States', '1850 in Poland', 'Biblioteka Jagiellońska'),
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing upload receipts for resumability.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist deterministic upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 79 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH79_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH79_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH79_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH79_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 79,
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
			f'UPLOADED [{order:02d}/{len(BATCH79_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 79,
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
		print(f'BATCH 79 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

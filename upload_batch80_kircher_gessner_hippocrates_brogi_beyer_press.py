'''Download full-resolution IIIF scans and upload Polona.pl Batch 80 (the 2,000+ LIVE COMMONS FILES
MILESTONE BATCH! 37 verified 1532-1890 Renaissance & Baroque science/medicine/humanism prints,
212 MP Europa & antique Russia/Poland maps, 55-83 MP verso-verified Giacomo Brogi Rome/Paestum/Pavia
and 72 MP Francis Frith Port Said photography, verso-verified Karol Beyer Warsaw portraits,
1735-1890 European sheet music, architectural prints, and 7 Wikidata-linked Tygodnik Illustrowany &
Klosy illustrated periodicals incl. Jan Krzysztof Kluk & Ignacy Feliks Dobrzynski front-page portraits)
to Wikimedia Commons.

Saves deterministic upload receipts to `batch80_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch80_discovery/meta.json')
FULL_DIR = Path('downloads/batch80_full')
RECEIPTS_PATH = Path('batch80_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Kircher, Athanasius (1602-1680)': 1680,
	'Lipsius, Justus (1547-1606)': 1606,
	'Paracelsus (1493-1541)': 1541,
	'Gesner, Conrad (1516-1565)': 1565,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Brogi, Giacomo (1822-1881)': 1881,
	'Frith, Francis (1822-1898)': 1898,
	'Beyer, Karol (1818-1877)': 1877,
	'Beyer, Karol (1818-1877). Fotografie': 1877,
	'Faning, Eaton (1850-1927)': 1927,
	'Thomas, John (1826-1913) Kompozytor': 1913,
	'Ferrari, Giacomo Gotifredo (1763-1842). Kompozytor': 1842,
	'Stevenson, John Andrew (1761-1833). Kompozytor': 1833,
	'Herz, Henri (1803-1888). Kompozytor': 1888,
	'Rolls, Charles (1799-1885). Rytownik': 1885,
	'Finden, Edward Francis (1791-1857) Rytownik': 1857,
	'Łukaszewicz, Jozafat Ignacy (nie przed 1789-1850)': 1850,
}


@dataclass(frozen=True)
class CuratedBatch80Item:
	'''Curated upload specification for one Polona Batch 80 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH80_ITEMS: tuple[CuratedBatch80Item, ...] = (
	CuratedBatch80Item(
		seq=3,
		stem='Athanasius Kircher - Tariffa Kircheriana geometry and arithmetic handbook (Rome Nicolaus Angelus Tinassius 1679 title page, Polona SD XVII.1.7567)',
		description_en=(
			'1679 Rome title page with geometric triangle woodcut (printed by Nicolaus Angelus Tinassius) '
			'of Jesuit polymath Athanasius Kircher\'s (1602–1680) mathematical handbook "Tariffa Kircheriana, '
			'id est inventum aucthoris novum"; National Library of Poland.'
		),
		categories=('1679 books', 'Athanasius Kircher', 'Books published in Rome'),
	),
	CuratedBatch80Item(
		seq=6,
		stem='Athanasius Kircher - Principis Christiani Archetypon Politicum sive Sapientia Regnatrix (Amsterdam Janssonius van Waesberge 1672 title page, Polona SD XVII.4.8159)',
		description_en=(
			'1672 Amsterdam title page (printed by Johannes Janssonius van Waesberge) of Athanasius Kircher\'s '
			'(1602–1680) political treatise "Principis Christiani Archetypon Politicum sive Sapientia Regnatrix"; '
			'National Library of Poland.'
		),
		categories=('1672 books', 'Athanasius Kircher', 'Books published in Amsterdam'),
	),
	CuratedBatch80Item(
		seq=7,
		stem='Justus Lipsius - Politicorum sive Civilis Doctrinae Libri Sex engraved frontispiece (Leiden Joannes Maire 1650, Polona 88165060)',
		description_en=(
			'1650 Leiden engraved allegorical frontispiece (printed by Joannes Maire) of Flemish humanist '
			'Justus Lipsius\'s (1547–1606) political work "Politicorum sive Civilis Doctrinae Libri Sex"; '
			'Franciscan Order Library collection.'
		),
		categories=('1650 books', 'Justus Lipsius', 'Books published in Leiden'),
	),
	CuratedBatch80Item(
		seq=8,
		stem='Paracelsus - Archidoxorum seu de secretis naturae mysteriis libri decem (Basel Peter Perna 1582 title page, Polona SD XVI.O.4388)',
		description_en=(
			'1582 Basel title page (printed by Peter Perna) of Renaissance physician and alchemist Paracelsus\'s '
			'(1493–1541) treatise "Archidoxorum seu de secretis naturae mysteriis libri decem"; '
			'National Library of Poland.'
		),
		categories=('1582 books', 'Paracelsus', 'Books published in Basel', 'Books about medicine'),
	),
	CuratedBatch80Item(
		seq=9,
		stem='Conrad Gessner - Elenchus scriptorum omnium veterum universal bibliography (Basel Johannes Oporinus September 1551 title page, Polona SD XVI.Qu.5321)',
		description_en=(
			'September 1551 Basel title page (printed by Johannes Oporinus) of Swiss naturalist and bibliographer '
			'Conrad Gessner\'s (1516–1565) universal bibliography "Elenchus scriptorum omnium veterum"; '
			'National Library of Poland.'
		),
		categories=('1551 books', 'Conrad Gesner', 'Bibliographies', 'Books published in Basel'),
	),
	CuratedBatch80Item(
		seq=12,
		stem='Hippocrates edited by Piotr Wedelicjusz - Totius Operis Index and Vita Hippocratis Renaissance woodcut title page (Krakow Hieronim Wietor August 1532, Polona BJ St. Dr. Cim. 4389)',
		description_en=(
			'August 1532 Kraków Renaissance woodcut-border title page (edited by Polish physician Piotr '
			'Wedelicjusz of Oborniki, d. 1543; printed by Hieronim Wietor) of Hippocrates\'s medical writings '
			'"Totius Operis Index: Vita Hippocratis ex Sorani Historiis excerpta"; Jagiellonian Library, Kraków.'
		),
		categories=('1532 books', 'Hippocrates', 'Books published in Kraków', 'Books about medicine', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch80Item(
		seq=13,
		stem='Pedanius Dioscorides edited by Conrad Gessner - Euporista de curationibus morborum (Strasbourg Josias Rihel 1565 title page, Polona SD XVI.O.793)',
		description_en=(
			'1565 Strasbourg title page with printer\'s woodcut mark (printed by Josias Rihel) of Greek '
			'pharmacologist Pedanius Dioscorides\'s "Euporista ad Andromachum de curationibus morborum", '
			'edited by Conrad Gessner (1516–1565); National Library of Poland.'
		),
		categories=('1565 books', 'Pedanius Dioscorides', 'Conrad Gesner', 'Books published in Strasbourg', 'Books about medicine'),
		allow_anonymous_override=True,
	),
	CuratedBatch80Item(
		seq=14,
		stem='Muscovy or Russia in Europe hand-colored British map (Bungay C. Brightly and E. Kinnersley 1806, Polona ZZK 22 877)',
		description_en=(
			'1806 Bungay hand-colored copperplate map "Muscovy or Russia in Europe" published by C. Brightly '
			'& E. Kinnersley; National Library of Poland.'
		),
		categories=('1806 maps', '19th-century maps of Russia'),
	),
	CuratedBatch80Item(
		seq=15,
		stem='Europa Religionis Christianae Morum Et Pacis Ac Belli Artium Cultu 212 MP hand-colored Baroque map (Augsburg ca. 1730-1760, Polona ZZK 22 859)',
		description_en=(
			'ca. 1730–1760 Augsburg hand-colored copperplate map of Europe "Europa: Religionis Christianae '
			'Morum Et Pacis Ac Belli Artium Cultu Omnium Terrarum Orbis Partium Praestantissima"; '
			'National Library of Poland.'
		),
		categories=('18th-century maps of Europe', 'Maps made in the 18th century'),
	),
	CuratedBatch80Item(
		seq=22,
		stem='Nicolas Sanson and William Berry - Poland subdivided according to the extent of its severall palatinates (London ca. 1683, Polona ZZK 14 790)',
		description_en=(
			'ca. 1683 London hand-colored copperplate map "Poland subdivided according to the extent of its '
			'severall palatinates" after French royal geographer Nicolas Sanson (1600–1667), published by '
			'William Berry; National Library of Poland.'
		),
		categories=('Maps by Nicolas Sanson', '17th-century maps of Poland', 'Old maps of Poland'),
	),
	CuratedBatch80Item(
		seq=23,
		stem='Giacomo Brogi - Paestum Temple of Hera Basilica ancient Greek ruins 77 MP albumen print (ca. 1875, Polona F.12875)',
		description_en=(
			'ca. 1875 archival albumen photograph by Italian photographer Giacomo Brogi (1822–1881) depicting '
			'the ancient Greek Temple of Hera ("Pesto, basilica") at Paestum, Italy; National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Paestum', '19th-century photographs of Italy'),
	),
	CuratedBatch80Item(
		seq=24,
		stem='Francis Frith - Port Said and entrance to the Suez Canal 72 MP early albumen photograph (Egypt 1856-1860, Polona F.20315)',
		description_en=(
			'1856–1860 early archival albumen photograph by English photographer Francis Frith (1822–1898) '
			'showing sailing ships at Port Said and the entrance to the Suez Canal, Egypt; '
			'National Library of Poland.'
		),
		categories=('Francis Frith', 'Port Said', 'Suez Canal', '19th-century photographs of Egypt'),
	),
	CuratedBatch80Item(
		seq=25,
		stem='Giacomo Brogi - Interior of the Pantheon in Rome 56 MP albumen print (Rome ca. 1870, Polona F.12380)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) showing the coffered dome and '
			'interior colonnade of the Pantheon in Rome ("Roma, Pantheon di Agrippa, interno"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Pantheon (Rome) - Interior', '19th-century photographs of Italy'),
	),
	CuratedBatch80Item(
		seq=26,
		stem='Giacomo Brogi - Piazza del Campidoglio Capitoline Hill viewed from above 55 MP albumen print (Rome ca. 1870, Polona F.12454)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) showing Michelangelo\'s Piazza '
			'del Campidoglio on the Capitoline Hill in Rome ("Roma, Campidoglio preso dall\'alto"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Piazza del Campidoglio (Rome)', '19th-century photographs of Italy'),
	),
	CuratedBatch80Item(
		seq=28,
		stem='Giacomo Brogi - Pantheon facade and Piazza della Rotonda in Rome 56 MP albumen print (Rome ca. 1870, Polona F.12379)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) depicting the portico of the '
			'Pantheon and fountain on Piazza della Rotonda in Rome ("Roma, Pantheon di Agrippa"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Pantheon (Rome)', '19th-century photographs of Italy'),
	),
	CuratedBatch80Item(
		seq=29,
		stem='Giacomo Brogi - Choir of the Certosa di Pavia monastery church 83 MP albumen print (Pavia ca. 1875, Polona F.12896)',
		description_en=(
			'ca. 1875 archival albumen photograph by Giacomo Brogi (1822–1881) showing the Renaissance choir '
			'stalls and high altar of the Certosa di Pavia ("Certosa di Pavia, Coro della Chiesa"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Certosa di Pavia', '19th-century photographs of Italy'),
	),
	CuratedBatch80Item(
		seq=30,
		stem='Karol Beyer - Studio carte-de-visite portrait of Tytus Steinkeller (Warsaw 1861-1863 albumen print, Polona F.81274)',
		description_en=(
			'1861–1863 Warsaw studio carte-de-visite albumen photograph by Polish photographic pioneer Karol '
			'Beyer (1818–1877) portraying Tytus Steinkeller; National Library of Poland.'
		),
		categories=('Karol Beyer', '1860s photographs of Poland'),
	),
	CuratedBatch80Item(
		seq=33,
		stem='Karol Beyer - Studio portrait of Count Andrzej Artur Zamoyski (Warsaw 1861 albumen print, Polona F.68928)',
		description_en=(
			'1861 Warsaw studio albumen photograph by Karol Beyer (1818–1877) portraying Polish statesman and '
			'Agricultural Society president Count Andrzej Artur Zamoyski (1800–1874); National Library of Poland.'
		),
		categories=('Karol Beyer', 'Andrzej Zamoyski', '1860s photographs of Poland'),
	),
	CuratedBatch80Item(
		seq=34,
		stem='Karol Beyer - Peasant family from the vicinity of Wilanow 23 MP albumen photograph (Warsaw ante 1866, Polona F.43336)',
		description_en=(
			'Pre-April 1866 ethnographic studio albumen photograph by Karol Beyer (1818–1877) depicting a '
			'peasant family from the vicinity of Wilanów near Warsaw ("Rodzina chłopska z okolic Wilanowa"); '
			'National Library of Poland.'
		),
		categories=('Karol Beyer', 'Wilanów', '1860s photographs of Poland'),
	),
	CuratedBatch80Item(
		seq=35,
		stem='Karol Beyer - Studio carte-de-visite portrait of art historian Edward Rastawiecki (Warsaw 1857-1860 albumen print, Polona F.119173)',
		description_en=(
			'1857–1860 Warsaw studio carte-de-visite albumen photograph by Karol Beyer (1818–1877) portraying '
			'Polish art historian and patron Baron Edward Rastawiecki (1804–1874); National Library of Poland.'
		),
		categories=('Karol Beyer', 'Edward Rastawiecki', '19th-century photographs of Poland'),
	),
	CuratedBatch80Item(
		seq=36,
		stem='Eaton Faning and Julia Goddard - The Millers Wooing choral ballad Novello Part-Song Book No. 495 (London ca. 1890, Polona Mus.II.21.076)',
		description_en=(
			'ca. 1890 London printed vocal score (Novello\'s Part-Song Book No. 495) of English composer Eaton '
			'Faning\'s (1850–1927) choral ballad "The Miller\'s Wooing", words by Julia Goddard (1825–1896); '
			'National Library of Poland.'
		),
		categories=('Sheet music from the United Kingdom', 'National Library of Poland'),
	),
	CuratedBatch80Item(
		seq=37,
		stem='John Thomas Pencerdd Gwalia - Welsh Melodies with Welsh and English Poetry Vol. 1 (London Addison Hollier and Lucas 1862 title page, Polona Mus.III.86.173)',
		description_en=(
			'1862 London first-edition title page (Addison, Hollier and Lucas) of Welsh harpist and composer '
			'John Thomas\'s (Pencerdd Gwalia, 1826–1913) "Welsh Melodies: with Welsh and English Poetry" Vol. 1, '
			'poetry by John Jones (1796–1857) and Thomas Oliphant (1799–1873); National Library of Poland.'
		),
		categories=('Sheet music from the United Kingdom', 'National Library of Poland'),
	),
	CuratedBatch80Item(
		seq=39,
		stem='Giacomo Gotifredo Ferrari - The Twenty First of May 1811 favorite waltzer for pianoforte or harp (London 1811 title page, Polona Mus.III.147.100)',
		description_en=(
			'1811 London engraved title page (printed for the author) of Italian composer Giacomo Gotifredo '
			'Ferrari\'s (1763–1842) "The Twenty First of May 1811: a new favorite waltzer with a double trio '
			'for the piano forte or harp", dedicated to the Marquis of Hartington; National Library of Poland.'
		),
		categories=('Giacomo Gotifredo Ferrari', 'Sheet music from the United Kingdom', 'National Library of Poland'),
	),
	CuratedBatch80Item(
		seq=40,
		stem='The British Musical Miscellany or the Delightful Grove Vol. V engraved title page (London John Walsh 1735-1736, Polona Mus.I.227-V)',
		description_en=(
			'1735–1736 London engraved title page (printed for and sold by John Walsh) of "The British Musical '
			'Miscellany: or, the Delightful Grove: Being a Collection of Celebrated English and Scotch Songs '
			'by the Best Masters" Vol. V; National Library of Poland.'
		),
		categories=('Sheet music from the United Kingdom', 'National Library of Poland'),
	),
	CuratedBatch80Item(
		seq=42,
		stem='Sir John Andrew Stevenson - And Will He Not Come Again Shakespeares Ophelia glee for three voices (Dublin W. Power ca. 1821 score, Polona Mus.III.127.093)',
		description_en=(
			'ca. 1821 Dublin engraved first-edition vocal score (published by W. Power) of Irish composer Sir '
			'John Andrew Stevenson\'s (1761–1833) glee "And will he not come again (Shakespeare\'s Ophelia)" '
			'for three voices with pianoforte or harp accompaniment; National Library of Poland.'
		),
		categories=('John Andrew Stevenson', 'Sheet music from Ireland', 'National Library of Poland'),
	),
	CuratedBatch80Item(
		seq=43,
		stem='Henri Herz - Les trois Graces Op. 68 No. 3 Cavatines de Bellini Rossini Donizetti illustrated cover (Mainz B. Schott 1832, Polona Mus.III.100.029)',
		description_en=(
			'1832 Mainz/Antwerp illustrated lithograph title page (Les Fils de B. Schott) of pianist-composer '
			'Henri Herz\'s (1803–1888) "Les trois Grâces: Trois Cavatines de Bellini, Rossini, Donizetti '
			'variées pour le pianoforte" Op. 68 No. 3; National Library of Poland.'
		),
		categories=('Henri Herz', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch80Item(
		seq=44,
		stem='Charles Rolls - Portrait of Queen Maria II of Portugal 32 MP stipple engraving (ante 1834, Polona G.31527)',
		description_en=(
			'Pre-1834 stipple engraving by English engraver Charles Rolls (1799–1885) portraying Queen Maria II '
			'of Portugal (1819–1853); National Library of Poland.'
		),
		categories=('Charles Rolls', 'Maria II of Portugal', '1830s prints'),
		use_artwork_template=True,
	),
	CuratedBatch80Item(
		seq=45,
		stem='Edward Francis Finden - Edom Triumphal Arch across the Ravine leading to Petra from The Biblical Keepsake (London ca. 1836 steel engraving, Polona 152963268)',
		description_en=(
			'ca. 1836 steel engraving by British engraver Edward Francis Finden (1791–1857) from "The Biblical '
			'Keepsake" depicting the monumental arch across the Siq ravine approaching Petra ("Edom: Triumphal '
			'Arch across the Ravine which forms one of the approaches to Selah or Petra"); '
			'Provincial Public Library in Lublin.'
		),
		categories=('Edward Francis Finden', 'Petra in art', '1836 prints'),
		use_artwork_template=True,
	),
	CuratedBatch80Item(
		seq=46,
		stem='Jozafat Ignacy Lukaszewicz - Mountainous wooded landscape with travelers watercolor painting (1820-1850, Polona R.29-II)',
		description_en=(
			'1820–1850 watercolor landscape painting with tall trees and mounted travelers by Polish painter '
			'Jozafat Ignacy Łukaszewicz (ca. 1789–1850); National Library of Poland.'
		),
		categories=('19th-century paintings from Poland', 'Landscape paintings from Poland', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch80Item(
		seq=48,
		stem='Renaissance Town Hall in Szydlowiec Ratusz w Szydlowcu lithograph print (1862, Polona G.29992-I)',
		description_en=(
			'1862 lithograph depicting the 17th-century Renaissance Town Hall in Szydłowiec, Poland '
			'("Ratusz w Szydłowcu"); National Library of Poland.'
		),
		categories=('Szydłowiec', '1862 prints', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch80Item(
		seq=50,
		stem='Tygodnik Illustrowany Series 2 Vol. 6 No. 133 illustrated weekly front page (Warsaw Jozef Unger 16 July 1870, Polona a04077b1)',
		description_en=(
			'16 July 1870 front page of the Warsaw illustrated weekly "Tygodnik Illustrowany" (Series 2, '
			'Vol. 6, No. 133), featuring a front-page woodcut biographical portrait; National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', 'National Library of Poland'),
		date_override='1870-07-16',
	),
	CuratedBatch80Item(
		seq=51,
		stem='Tygodnik Illustrowany Series 4 Vol. 11 No. 268 On i Ona after Henryk Siemiradzki (Warsaw Gebethner and Wolff 18 February 1888 front page, Polona 912c73a4)',
		description_en=(
			'18 February 1888 front page of "Tygodnik Illustrowany" (Series 4, Vol. 11, No. 268), featuring a '
			'woodcut illustration "On i Ona" after Henryk Siemiradzki (1843–1902) alongside Józef Ignacy '
			'Kraszewski\'s "Noce bezsenne"; National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', 'National Library of Poland'),
		date_override='1888-02-18',
	),
	CuratedBatch80Item(
		seq=52,
		stem='Tygodnik Illustrowany Series 2 Vol. 3 No. 73 portrait of Polish naturalist Jan Krzysztof Kluk (Warsaw Jozef Unger 22 May 1869 front page, Polona 07010b91)',
		description_en=(
			'22 May 1869 front page of the Warsaw illustrated weekly "Tygodnik Illustrowany" (Series 2, '
			'Vol. 3, No. 73), featuring an engraved portrait and biographical essay on Polish naturalist, '
			'botanist, and entomologist Jan Krzysztof Kluk (1739–1796); National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', 'National Library of Poland'),
		date_override='1869-05-22',
	),
	CuratedBatch80Item(
		seq=53,
		stem='Klosy Vol. 14 No. 350 Ulica w Jerozolimie street in Jerusalem illustrated weekly front page (Warsaw S. Lewental 14 March 1872, Polona 27a2a49c)',
		description_en=(
			'14 March 1872 front page of the Warsaw illustrated weekly "Kłosy" (Vol. 14, No. 350, published by '
			'S. Lewental), featuring a wood engraving titled "Ulica w Jerozolimie" (Street in Jerusalem); '
			'National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'National Library of Poland'),
		date_override='1872-03-14',
	),
	CuratedBatch80Item(
		seq=54,
		stem='Klosy Vol. 1 No. 15 illustrated weekly front page with rural horse fair wood engraving (Warsaw S. Lewental 11 October 1865, Polona 396e4a13)',
		description_en=(
			'11 October 1865 early first-volume front page of the Warsaw illustrated weekly "Kłosy" (Vol. 1, '
			'No. 15, published by S. Lewental), featuring an allegorical masthead and rural horse-market wood '
			'engraving; National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'National Library of Poland'),
		date_override='1865-10-11',
	),
	CuratedBatch80Item(
		seq=55,
		stem='Klosy Vol. 5 No. 121 obituary portrait of Polish composer Ignacy Feliks Dobrzynski (Warsaw S. Lewental 24 October 1867 front page, Polona c9102a10)',
		description_en=(
			'24 October 1867 front page of the Warsaw illustrated weekly "Kłosy" (Vol. 5, No. 121, published '
			'by S. Lewental), featuring a commemorative portrait and obituary biography of Polish Romantic '
			'composer Ignacy Feliks Dobrzyński (1807–1867); National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'National Library of Poland'),
		date_override='1867-10-24',
	),
	CuratedBatch80Item(
		seq=56,
		stem='Klosy Vol. 11 No. 268 portrait of General Charles Cousin-Montauban Comte de Palikao (Warsaw S. Lewental 18 August 1870 front page, Polona 0d482b5a)',
		description_en=(
			'18 August 1870 front page of the Warsaw illustrated weekly "Kłosy" (Vol. 11, No. 268, published '
			'by S. Lewental), featuring a Franco-Prussian War portrait of French general and Prime Minister '
			'Charles Cousin-Montauban, Comte de Palikao ("Hr. Palikao"); National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'National Library of Poland'),
		date_override='1870-08-18',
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
	'''Download full-resolution Polona Batch 80 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH80_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH80_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH80_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH80_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 80,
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
			f'UPLOADED [{order:02d}/{len(BATCH80_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 80,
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
		print(f'BATCH 80 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

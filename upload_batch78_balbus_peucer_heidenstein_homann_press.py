'''Download full-resolution IIIF scans and upload Polona.pl Batch 78 (29 verified 1495-1886 incunabula, Renaissance astronomy/mathematics/history, 188-234 MP Johann Baptist Homann maps, verso-verified 19th-century Warsaw/Kraków/Venice/Rome/Paris photography, and Wikidata-linked Polish periodicals pushing our archive to 1,930 live files: including 1490-1495 Leipzig Hieronymus Balbus incunabulum, 1553 Wittenberg Caspar Peucer Elementa De Circulis Coelestibus, 1556 Paris Oronce Fine De rebus mathematicis, 1557 Venice Aldine Press Girolamo Falletti, 1564 Venice St. Basil, 1565 Geneva Théodore de Bèze, 1583 Kraków Andrzej Patrycy Nidecki, 1584 Kraków Reinhold Heidenstein De bello Moscovitico, 1636 Kraków Faściszewski, 1639 Leiden Johan Bodecher Benningh Epigrammata Americana, 188-234 MP Homann Alsace/Genoa/Upper Saxony maps, 1856 82 MP Karol Beyer, ca. 1865 Jan Mieczkowski Kazimierzowski Palace & Carlo Ponti Venice, ca. 1870 St. Peter's Square & Ignacy Krieger pre-renovation Kraków Cloth Hall, 1876 72 MP Awit Szubert St. Anne's High School tableau, ca. 1885 Paris Palais du Trocadéro & Tour Saint-Jacques, and 8 Wikidata-linked Przyjaciel Ludu, Tygodnik Illustrowany [August Cieszkowski], Kłosy, Wędrowiec, and Lech issues) to Wikimedia Commons.

Saves deterministic upload receipts to `batch78_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch78_discovery/meta.json')
FULL_DIR = Path('downloads/batch78_full')
RECEIPTS_PATH = Path('batch78_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Peucer, Kaspar (1525-1602)': 1602,
	'Fine, Oronce (1494-1555)': 1555,
	'Falletti, Girolamo (1518-1564)': 1564,
	'Bazyli Wielki (święty ; ok. 330-379)': 379,
	'Bèze, Théodore de (1519-1605)': 1605,
	'Nidecki, Andrzej Patrycy (1522-1587)': 1587,
	'Heidenstein, Reinhold (1553-1620)': 1620,
	'Faściszewski, Szymon Ludwik ( -1667)': 1667,
	'Bodecher Benningh, Johan (1606-1642)': 1642,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Homann, Johann Baptista (1664-1724)': 1724,
	'Beyer, Karol (1818-1877)': 1877,
	'Mieczkowski, Jan (1830-1889)': 1889,
	'Ponti, Carlo (1820-1893)': 1893,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Szubert, Awit (1837-1919)': 1919,
}


@dataclass(frozen=True)
class CuratedBatch78Item:
	'''Curated upload specification for one Polona Batch 78 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH78_ITEMS: tuple[CuratedBatch78Item, ...] = (
	CuratedBatch78Item(
		seq=1,
		stem='Hieronymus Balbus Girolamo Balbi - Epigrammata (Leipzig Konrad Kachelofen ca. 1490-1495 incunabulum title page, Polona BJ St. Dr. Inc. 189)',
		description_en=(
			'ca. 1490–1495 Leipzig Gothic incunabulum title page (printed by Konrad Kachelofen) of Venetian '
			'Renaissance humanist and bishop Hieronymus Balbus\'s (Girolamo Balbi, ca. 1450–1535) Latin poetry '
			'collection "Epigrammata"; Jagiellonian Library, Kraków.'
		),
		categories=('1495 books', 'Incunabula', 'Biblioteka Jagiellońska'),
		author_override='Hieronymus Balbus (Girolamo Balbi, ca. 1450–1535)',
		date_override='ca. 1490–1495',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=2,
		stem='Caspar Peucer - Elementa Doctrinae De Circulis Coelestibus Et Primo Motu with armillary sphere woodcut (Wittenberg Johann Krafft 1553 title page, Polona BJ Bien. G. II. 10a)',
		description_en=(
			'1553 Wittenberg Renaissance title page (printed by Johann Krafft) of German astronomer and physician '
			'Caspar Peucer\'s (1525–1602) celestial mechanics textbook "Elementa Doctrinae De Circulis Coelestibus, '
			'Et Primo Motu", featuring an armillary sphere woodcut; Jagiellonian Library, Kraków.'
		),
		categories=('Caspar Peucer', '1553 books', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Caspar Peucer (1525–1602)',
		date_override='1553',
	),
	CuratedBatch78Item(
		seq=3,
		stem='Oronce Fine - De rebus mathematicis hactenus desideratis libri IIII (Paris Michel de Vascosan 1556 first edition title page, Polona SD XVI.F.2170 adl.)',
		description_en=(
			'1556 Paris Renaissance first-edition title page (printed by Michel de Vascosan) of French Royal '
			'Professor of Mathematics Oronce Fine\'s (1494–1555) posthumous mathematical treatise "De rebus '
			'mathematicis, hactenus desideratis libri IIII"; National Library of Poland.'
		),
		categories=('Oronce Fine', '1556 books', 'Books about mathematics'),
		author_override='Oronce Fine (1494–1555)',
		date_override='1556',
	),
	CuratedBatch78Item(
		seq=4,
		stem='Girolamo Falletti - De bello Sicambrico libri IIII Aldine Press dolphin and anchor title page (Venice Paolo Manuzio 1557 first edition, Polona SD Z.A.78 adl.)',
		description_en=(
			'1557 Venice Aldine Press first-edition title page (printed by Paolo Manuzio with the iconic Aldine '
			'dolphin-and-anchor woodcut device) of Italian Renaissance poet-diplomat Girolamo Falletti\'s '
			'(1518–1564) epic "De bello Sicambrico libri IIII"; National Library of Poland.'
		),
		categories=('Aldine Press', '1557 books'),
		author_override='Girolamo Falletti (1518–1564)',
		date_override='1557',
	),
	CuratedBatch78Item(
		seq=5,
		stem='Basil of Caesarea translated by Stanislaw Ilowski - De moribus orationes XXIIII (Venice Giordano Ziletti 1564 title page, Polona SD XVI.O.396 I adl.)',
		description_en=(
			'1564 Venice Renaissance title page (published by Giordano Ziletti) of Saint Basil the Great\'s '
			'(ca. 330–379) "De moribus orationes XXIIII" translated into Latin by Polish humanist Stanisław Iłowski; '
			'National Library of Poland.'
		),
		categories=('Basil of Caesarea', '1564 books'),
		author_override='Basil of Caesarea (ca. 330–379); translated by Stanisław Iłowski (d. 1589)',
		date_override='1564',
	),
	CuratedBatch78Item(
		seq=6,
		stem='Theodore Beza - Tractatus tres de rebus gravissimis scripti (Geneva Jean Crespin 1565 first edition title page, Polona SD XVI.O.551)',
		description_en=(
			'1565 Geneva Reformation first-edition title page (printed by Jean Crespin with his anchor-and-serpent '
			'device) of Protestant theologian Théodore de Bèze\'s (1519–1605) "Tractatus tres de rebus gravissimis '
			'scripti"; National Library of Poland.'
		),
		categories=('Théodore de Bèze', '1565 books'),
		author_override='Théodore de Bèze (1519–1605)',
		date_override='1565',
	),
	CuratedBatch78Item(
		seq=7,
		stem='Andrzej Patrycy Nidecki - Notae in duas M. Tullii Ciceronis orationes dedicated to Jan Zamoyski (Krakow Officina Lazari 1583 title page, Polona 11672049)',
		description_en=(
			'1583 Kraków Renaissance title page (printed by Officina Lazari) of Polish philologist and bishop '
			'Andrzej Patrycy Nidecki\'s (1522–1587) commentary on Cicero\'s orations "Pro Q. Ligario" and "Pro Rege '
			'Deiotaro", dedicated to Chancellor Jan Zamoyski; National Library of Poland.'
		),
		categories=('Andrzej Patrycy Nidecki', '1583 books'),
		author_override='Andrzej Patrycy Nidecki (1522–1587)',
		date_override='1583',
	),
	CuratedBatch78Item(
		seq=8,
		stem='Reinhold Heidenstein - De bello Moscovitico commentariorum lib. sex Livonian War chronicle (Krakow Officina Lazari 1584 first edition title page, Polona SD XVI.F.56)',
		description_en=(
			'1584 Kraków Renaissance first-edition title page (printed by Officina Lazari) of Royal Secretary '
			'Reinhold Heidenstein\'s (1553–1620) celebrated six-book history of King Stefan Batory\'s Livonian War '
			'campaigns, "De bello Moscovitico commentariorum lib. sex"; National Library of Poland.'
		),
		categories=('1584 books', 'Livonian War'),
		author_override='Reinhold Heidenstein (1553–1620)',
		date_override='1584',
	),
	CuratedBatch78Item(
		seq=9,
		stem='Szymon Ludwik Fasciszewski - Orbis Philosophicus Seu Coelum Et Quatuor Elementa (Krakow Franciszek Cezary 1636 title page, Polona BJ St. Dr. 53196 I)',
		description_en=(
			'1636 Kraków Baroque title page (printed by Franciszek Cezary) of Szymon Ludwik Faściszewski\'s '
			'(d. 1667) natural philosophy thesis "Orbis Philosophicus Seu Coelum Et Quatuor Elementa"; Jagiellonian '
			'Library, Kraków.'
		),
		categories=('1636 books', 'Biblioteka Jagiellońska'),
		author_override='Szymon Ludwik Faściszewski (d. 1667)',
		date_override='1636',
	),
	CuratedBatch78Item(
		seq=10,
		stem='Johan Bodecher Benningh - Epigrammata Americana dedicated to Johan Maurits van Nassau-Siegen (Leiden David Lopes de Haro 1639 first edition title page, Polona SD XVII.4.3344 adl.)',
		description_en=(
			'1639 Leiden first-edition title page (published by David Lopes de Haro) of Dutch poet-philosopher '
			'Johan Bodecher Benningh\'s (1606–1642) "Epigrammata Americana", dedicated to Dutch Brazil governor '
			'Count Johan Maurits van Nassau-Siegen; National Library of Poland.'
		),
		categories=('Dutch Brazil', '1639 books'),
		author_override='Johan Bodecher Benningh (1606–1642)',
		date_override='1639',
	),
	CuratedBatch78Item(
		seq=11,
		stem='Johann Baptist Homann - Landgraviatus Alsatiae superioris et inferioris with Margraviate of Baden (Nuremberg pre-1715 234 MP hand-colored map, Polona ZZK 1 867)',
		description_en=(
			'Monumental 234 MP pre-1715 Nuremberg hand-colored copperplate map of Upper and Lower Alsace and Baden '
			'("Landgraviatus Alsatiae tam superioris quam Inferioris cum utroque Marchionatu Badensi") by Johann '
			'Baptist Homann (1664–1724); National Library of Poland.'
		),
		categories=('Johann Baptist Homann', 'Old maps of Alsace'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='pre-1715',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=12,
		stem='Johann Baptist Homann - Status Reipublicae Genuensis Republic of Genoa with harbor panorama (Nuremberg 1715 223 MP hand-colored Baroque map, Polona ZZK 3 858)',
		description_en=(
			'Monumental 223 MP 1715 Nuremberg hand-colored copperplate map of the Republic of Genoa and Liguria '
			'("Status Reipublicae Genuensis") by Johann Baptist Homann (1664–1724), featuring an ornate full-width '
			'engraved harbor panorama of Genoa along the lower border; National Library of Poland.'
		),
		categories=('Johann Baptist Homann', 'Old maps of Genoa'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1715',
	),
	CuratedBatch78Item(
		seq=13,
		stem='Johann Baptist Homann - Circulus Saxoniae Superioris Electorate of Saxony Meissen and Lusatia (Nuremberg pre-1715 188 MP hand-colored map, Polona ZZK 80)',
		description_en=(
			'Monumental 188 MP pre-1715 Nuremberg hand-colored copperplate map of the Upper Saxon Circle ("Circulus '
			'Saxoniae Superioris") including the Electorate of Saxony, Meissen, and Lusatia by Johann Baptist '
			'Homann (1664–1724); National Library of Poland.'
		),
		categories=('Johann Baptist Homann', 'Old maps of Saxony'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='pre-1715',
	),
	CuratedBatch78Item(
		seq=16,
		stem='Karol Beyer - Warsaw Exhibition of Antiquities and Art Objects 1856 Plate 5 historic arms (Warsaw 1856 82 MP early photographic plate, Polona F.120105-IV A)',
		description_en=(
			'Monumental 82 MP 1856 early photographic plate (Plate 5 from the pioneering 1856 Warsaw Exhibition of '
			'Antiquities and Art Objects, "Wystawa starożytności i przedmiotów sztuki w Warszawie 1856") by father '
			'of Polish photography Karol Beyer (1818–1877); National Library of Poland.'
		),
		categories=('Karol Beyer', 'Warsaw in the 1850s'),
		author_override='Karol Beyer (1818–1877)',
		date_override='1856',
	),
	CuratedBatch78Item(
		seq=17,
		stem='Jan Mieczkowski - Kazimierzowski Palace University of Warsaw (Warsaw ca. 1865 albumen photograph, Polona F.96107)',
		description_en=(
			'ca. 1865 Warsaw albumen photograph of the Kazimierzowski Palace (University of Warsaw courtyard) by '
			'Warsaw photographer Jan Mieczkowski (1830–1889), verified by his studio backstamp on the verso; '
			'National Library of Poland.'
		),
		categories=('Jan Mieczkowski', 'Kazimierzowski Palace', 'Warsaw in the 1860s'),
		author_override='Jan Mieczkowski (1830–1889)',
		date_override='ca. 1865',
	),
	CuratedBatch78Item(
		seq=18,
		stem='Carlo Ponti - Panorama of Venice and gondola from San Giorgio Maggiore (Venice ca. 1865 albumen photograph, Polona F.80735-W)',
		description_en=(
			'ca. 1865 Venetian albumen photograph looking across the Bacino di San Marco with a gondola in the '
			'foreground toward St. Mark\'s Campanile and the Doge\'s Palace ("Panorama e Gondola") by Carlo Ponti '
			'(ca. 1820–1893), verified by his green Venetian studio mount on the verso; National Library of Poland.'
		),
		categories=('Carlo Ponti', 'Venice in the 1860s'),
		author_override='Carlo Ponti (ca. 1820–1893)',
		date_override='ca. 1865',
	),
	CuratedBatch78Item(
		seq=19,
		stem='Piazza di San Pietro St. Peter Square and Basilica in Rome (Rome ca. 1870 44 MP albumen photograph, Polona F.20816)',
		description_en=(
			'Large-format 44 MP ca. 1870 elevated albumen photograph of St. Peter\'s Square ("Roma, piazza di S. '
			'Pietro") showing Bernini\'s colonnade, the Vatican obelisk, and St. Peter\'s Basilica; National Library '
			'of Poland.'
		),
		categories=("Saint Peter's Square", '19th-century photographs of Rome'),
		author_override='Anonymous (ca. 1870 Italian photographer)',
		date_override='ca. 1870',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=20,
		stem='Ignacy Krieger - Krakow Cloth Hall Sukiennice before 1875 restoration from northeast (Krakow ca. 1870 44 MP albumen photograph, Polona F.12702-IV)',
		description_en=(
			'Large-format 44 MP ca. 1870 archival albumen photograph of the Kraków Cloth Hall (Sukiennice) viewed '
			'from the northeast prior to Tomasz Pryliński\'s 1875–1879 neo-Gothic arcaded renovation, by Kraków '
			'photographer Ignacy Krieger (1820–1889); National Library of Poland.'
		),
		categories=('Ignacy Krieger', 'Sukiennice', 'Kraków in the 1870s'),
		author_override='Ignacy Krieger (1820–1889)',
		date_override='ca. 1870',
	),
	CuratedBatch78Item(
		seq=22,
		stem='Awit Szubert - St. Anne High School Krakow Gimnazjum sw. Anny Class 8 teachers and students tableau 1876 (Krakow 1876 72 MP composite photograph, Polona F.3919-IVA)',
		description_en=(
			'Monumental 72 MP 1876 photographic portrait tableau of the teachers and 8th-form graduating students of '
			'St. Anne\'s High School (Gimnazjum św. Anny, now Bartłomiej Nowodworski High School) in Kraków by '
			'photographer Awit Szubert (1837–1919); National Library of Poland.'
		),
		categories=('Awit Szubert', 'Schools in Kraków', 'Kraków in the 1870s'),
		author_override='Awit Szubert (1837–1919)',
		date_override='1876',
	),
	CuratedBatch78Item(
		seq=24,
		stem='Palais du Trocadero viewed from Pont d Iena in Paris (Paris ca. 1885 29 MP albumen photograph, Polona F.73035-IV)',
		description_en=(
			'29 MP ca. 1885 albumen architectural photograph of the original Palais du Trocadéro (built for the 1878 '
			'Exposition Universelle and demolished in 1937) and its cascades in Paris; National Library of Poland.'
		),
		categories=('Palais du Trocadéro', 'Paris in the 1880s'),
		author_override='Anonymous (ca. 1885 Parisian photographer)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=25,
		stem='Tour Saint-Jacques and Rue de Rivoli horse carriages in Paris (Paris ca. 1885 29 MP albumen photograph, Polona F.73024-IV)',
		description_en=(
			'29 MP ca. 1885 albumen street photograph of the Flamboyant Gothic Tour Saint-Jacques and horse-drawn '
			'traffic along Rue de Rivoli in Paris; National Library of Poland.'
		),
		categories=('Tour Saint-Jacques', 'Paris in the 1880s'),
		author_override='Anonymous (ca. 1885 Parisian photographer)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=26,
		stem='Przyjaciel Ludu Year 9 Vol. 2 No. 35 Tadeusz Kosciuszko Wawel sarcophagus engraving (Leszno Ernest Gunther 25 February 1843 front page, Polona 443 III czasop.)',
		description_en=(
			'Illustrated front page of the Leszno Polish cultural weekly "Przyjaciel Ludu" (Year 9, Vol. 2, No. 35, '
			'25 February 1843) featuring a woodcut of Tadeusz Kościuszko\'s marble sarcophagus in Wawel Cathedral; '
			'National Library of Poland.'
		),
		categories=('Przyjaciel Ludu', 'Tadeusz Kościuszko'),
		author_override='Ernest Günther (publisher, Leszno)',
		date_override='25 February 1843',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=27,
		stem='Przyjaciel Ludu Year 13 Vol. 2 No. 30 historic seal of Gniezno (Leszno Ernest Gunther 25 July 1846 front page, Polona 443 III czasop.)',
		description_en=(
			'Illustrated front page of "Przyjaciel Ludu" (Year 13, Vol. 2, No. 30, 25 July 1846, published in Leszno '
			'by Ernest Günther) depicting the medieval heraldic seal of the city of Gniezno; National Library of '
			'Poland.'
		),
		categories=('Przyjaciel Ludu',),
		author_override='Ernest Günther (publisher, Leszno)',
		date_override='25 July 1846',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=28,
		stem='Tygodnik Illustrowany Vol. 3 No. 85 portrait of philosopher August Cieszkowski (Warsaw Jozef Unger 11 May 1861 front page, Polona 7993611)',
		description_en=(
			'Illustrated front page of Warsaw\'s "Tygodnik Illustrowany" (Vol. 3, No. 85, 11 May 1861, published by '
			'Józef Unger), featuring a lifetime wood-engraved portrait (drawn by Polkowski after Maksymilian '
			'Fajans) and biographical essay on Polish philosopher and economist August Cieszkowski (1814–1894); '
			'National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', 'August Cieszkowski'),
		author_override='Józef Unger (publisher, Warsaw)',
		date_override='11 May 1861',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=29,
		stem='Klosy Vol. 10 No. 252 illustrated weekly front page (Warsaw S. Lewental 28 April 1870, Polona P.35004 A)',
		description_en=(
			'Illustrated front page of the Warsaw weekly "Kłosy" (Vol. 10, No. 252, 28 April 1870, published by '
			'Salomon Lewental); National Library of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Salomon Lewental (publisher, Warsaw)',
		date_override='28 April 1870',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=30,
		stem='Wedrowiec Series 2 1874 Vol. 9 No. 228 illustrated front page (Warsaw Jozef Unger 2 May 1874, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of Warsaw\'s geographic weekly "Wędrowiec" (Series 2, Vol. 9, No. 228, 2 May '
			'1874, published by Józef Unger); National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Józef Unger (publisher, Warsaw)',
		date_override='2 May 1874',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=31,
		stem='Lech Tygodnik Illustrowany Year 1 No. 13 Lech-Czech-Rus front page (Poznan Jozef Chociszewski 30 March 1878, Polona P.24626 A)',
		description_en=(
			'Front page of the Poznań Polish weekly "Lech: tygodnik illustrowany" (Year 1, No. 13, 30 March 1878, '
			'published by Józef Chociszewski) with lead essay "Lech-Czech-Rus"; National Library of Poland.'
		),
		categories=('Lech (Poznań periodical)',),
		author_override='Józef Chociszewski (publisher, Poznań)',
		date_override='30 March 1878',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=32,
		stem='Wedrowiec Series 3 1881 Vol. 9 No. 231 illustrated front page (Warsaw Jozef Unger 2 June 1881, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of Warsaw\'s weekly "Wędrowiec" (Series 3, Vol. 9, No. 231 / No. 961, 2 June '
			'1881, published by Józef Unger); National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Józef Unger (publisher, Warsaw)',
		date_override='2 June 1881',
		allow_anonymous_override=True,
	),
	CuratedBatch78Item(
		seq=33,
		stem='Klosy Vol. 42 No. 1077 illustrated weekly front page (Warsaw S. Lewental 18 February 1886, Polona P.35004 A)',
		description_en=(
			'Illustrated front page of the Warsaw weekly "Kłosy" (Vol. 42, No. 1077, 18 February 1886, published by '
			'Salomon Lewental); National Library of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Salomon Lewental (publisher, Warsaw)',
		date_override='18 February 1886',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 78 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 78 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 78 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH78_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH78_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH78_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH78_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 78,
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
			f'UPLOADED [{order:02d}/{len(BATCH78_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 78,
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
		print(f'BATCH 78 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

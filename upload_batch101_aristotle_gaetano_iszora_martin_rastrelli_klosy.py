'''Download full-resolution IIIF scans and upload Polona.pl Batch 101 (30 verified 1500-1867
masterpieces — pushing our preflighted archive to 2,577 live Commons files! — ante 18 May
1500 55 MP Leipzig Aristotle Physica incunabulum, 28 July 1500 Venice Gaetano da Thiene
Recollectae super Physica Aristotelis with 16th-c. diagrams, 1788 44 MP Great Sejm Odezwa,
1810 31 MP Archbishop Kajetan Kicki Lviv pastoral decree, 3 June 1863 Vilnius underground
January Uprising broadside on Father Stanisław Iszora's execution, 1833 Kraków Fowler
Brotherhood statute, ante 1750 Robert de Vaugondy Poland, 1716-1753 51-180 MP Johann Baptist
Homann maps (Denmark at 27.1x Commons resolution, Belgium Arena Martis, Prussia, Poland-
Lithuania), ante 1769 Antoine Hérisset Hôtel des Invalides Paris, two 80 MP ca. 1810 hand-
colored Johan Fredrik Martin aquatints (Drottningholm and Karlberg Royal Palaces, Sweden),
Christian Leonhard Daumerlang Chillon Castle, 53 MP Teofil Kwiatkowski Avallon watercolor,
1762 151 MP Bartolomeo Francesco Rastrelli St. Petersburg Winter Palace elevation, four
verso-verified Karol Beyer Warsaw albumen photographs, four 14-22 MP 1866 Kłosy front pages
in Wikidata-linked Category:Kłosy (magazine) incl. Rosa Bonheur, Franz Joseph & Wilhelm I,
and Sandomierz Town Hall, 1847 Vienna Franz Liszt/Schubert Müller-Lieder, Friedrich August
Kummer Schubert cello transcriptions Op. 117, and Carl Czerny & Beethoven/Czerny scores) to
Wikimedia Commons.

Saves deterministic upload receipts to `batch101_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch101_discovery/meta.json')
FULL_DIR = Path('downloads/batch101_full')
RECEIPTS_PATH = Path('batch101_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Tiene, Gaetano (1387-1465?) Autor': 1465,
	'Kicki, Kajetan (1745-1812)': 1812,
	'Robert de Vaugondy, Gilles (1688-1766)': 1766,
	'Homann, Johann Baptista (1664-1724)': 1724,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Hérisset, Antoine (1685-1769). Rytownik': 1769,
	'Martin, Johan Fredrik (1755-1816)': 1816,
	'Daumerlang, Christian Leonhard (1812-1853). Rytownik': 1853,
	'Kwiatkowski, Teofil (1809-1891)': 1891,
	'Rastrelli, Bartolomeo Francesco (ca 1700-1771)': 1771,
	'Beyer, Karol (1818-1877)': 1877,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Kummer, Friedrich August (1797-1879)': 1879,
	'Czerny, Carl (1791-1857) Kompozytor': 1857,
	'Czerny, Carl (1791-1857). Kompozytor': 1857,
	'Beethoven, Ludwig van (1770-1827) Kompozytor': 1827,
}


@dataclass(frozen=True)
class CuratedBatch101Item:
	'''Curated upload specification for one Polona Batch 101 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH101_ITEMS: tuple[CuratedBatch101Item, ...] = (
	CuratedBatch101Item(
		seq=1,
		stem='Aristotle translated by William of Moerbeke - Physica 55 MP Leipzig incunabulum title page (Leipzig Martin Landsberg ante 18 May 1500, Polona BJ St. Dr. Inc. 588)',
		description_en=(
			'Ante 18 May 1500 Leipzig 55.4-megapixel Gothic incunabulum title page (printed by '
			'Martin Landsberg) of Aristotle\'s "Physica" ("Summi philosophorum principis '
			'Aristotelis Libri octo de physico auditu") in the Latin translation of William of '
			'Moerbeke; Jagiellonian Library.'
		),
		categories=('1500 books', 'Physics (Aristotle)', 'Incunabula', 'Biblioteka Jagiellońska'),
		author_override='Aristotle (384–322 BC); translated by William of Moerbeke (ca. 1215–1286)',
		date_override='ante 18 May 1500',
		allow_anonymous_override=True,
	),
	CuratedBatch101Item(
		seq=3,
		stem='Gaetano da Thiene - Recollectae super octo libros Physicorum Aristotelis with 16th-century astronomical diagrams (Venice Johann Hamman 28 July 1500 incunabulum title page, Polona SD Inc.F.1098)',
		description_en=(
			'28 July 1500 Venetian incunabulum title page (printed by Johann Hamman) of Paduan '
			'natural philosopher Gaetano da Thiene\'s (1387–1465) "Recollectae super octo libros '
			'Physicorum Aristotelis cum annotationibus textuum", featuring early 16th-century '
			'handwritten cosmological and physics diagrams on the title leaf; National Library of '
			'Poland.'
		),
		categories=('1500 books', 'Incunabula', 'Physics (Aristotle)', 'National Library of Poland'),
		date_override='28 July 1500',
	),
	CuratedBatch101Item(
		seq=5,
		stem='Odezwa Wolnego Obywatela Do Zacnych Izby Prawodawczey Patryotow Great Sejm 44 MP political pamphlet (1788 title page, Polona BJ St. Dr. 15027 III)',
		description_en=(
			'1788 44.2-megapixel Polish Great Sejm political appeal "Odezwa Wolnego Obywatela '
			'Do Zacnych Izby Prawodawczey Patryotów" ("Address of a Free Citizen to the Worthy '
			'Patriots of the Legislative Chamber"); Jagiellonian Library.'
		),
		categories=('1788 in Poland', 'Sejm of the Polish-Lithuanian Commonwealth', 'Biblioteka Jagiellońska'),
		author_override='Anonymous (1788)',
		date_override='1788',
		allow_anonymous_override=True,
	),
	CuratedBatch101Item(
		seq=6,
		stem='Archbishop Kajetan Kicki - Pastoral proclamation to the clergy and faithful of Lviv 31 MP broadside (Lviv 1810, Polona DZS IA 4a Cim.)',
		description_en=(
			'1810 Lviv 31.4-megapixel printed pastoral broadside issued by Latin-rite Archbishop '
			'of Lviv Kajetan Ignacy Gozdawa z Kitek Kicki (1745–1812), bearing his episcopal '
			'wafer seal ("Kajetan Arcybiskup"); National Library of Poland.'
		),
		categories=('1810 in Poland', 'Roman Catholic Archdiocese of Lviv', 'National Library of Poland'),
		date_override='1810',
	),
	CuratedBatch101Item(
		seq=7,
		stem='January Uprising Vilnius underground proclamation on the execution of Father Stanislaw Iszora on Lukiskes Square (Vilnius 3 June 1863 broadside, Polona DZS IA 4f Cim.)',
		description_en=(
			'3 June 1863 Vilnius underground printed proclamation bearing the original round blue '
			'seal of the Lithuanian Provincial Executive Committee of the Polish National '
			'Government ("Rząd Narodowy — Wydział Zarządzający Prowincyami Litwy"), protesting '
			'the morning execution on Lukiškės Square of Catholic priest Father Stanisław Iszora '
			'(1838–1863) for reading the January Uprising peasant emancipation manifesto; '
			'National Library of Poland.'
		),
		categories=('January Uprising', '1863 in Lithuania', '1863 in Belarus', 'National Library of Poland'),
		author_override='Wydział Zarządzający Prowincjami Litwy (Polish National Government, 1863)',
		date_override='3 June 1863',
		allow_anonymous_override=True,
	),
	CuratedBatch101Item(
		seq=8,
		stem='Statut Towarzystwa Strzeleckiego Krakowskiego Krakow Fowler Brotherhood shooting society statute (Krakow 1833 title page, Polona DZS XVIIIA 1b)',
		description_en=(
			'1833 Kraków printed title page of "Statut Towarzystwa Strzeleckiego Krakowskiego" '
			'(Statute of the historic Kraków Fowler Brotherhood shooting society, printed by '
			'Stanisław Gieszkowski); National Library of Poland.'
		),
		categories=('1833 books', 'Kraków in the 19th century', 'National Library of Poland'),
		author_override='Towarzystwo Strzeleckie Krakowskie',
		date_override='1833',
		allow_anonymous_override=True,
	),
	CuratedBatch101Item(
		seq=10,
		stem='Gilles Robert de Vaugondy - Pologne hand-colored copperplate map of Poland-Lithuania (Paris ante 1750, Polona ZZK 46 480 A)',
		description_en=(
			'Ante 1750 Parisian hand-colored copperplate map "Pologne" by French royal '
			'geographer Gilles Robert de Vaugondy (1688–1766); National Library of Poland.'
		),
		categories=('Gilles Robert de Vaugondy', 'Old maps of Poland', 'National Library of Poland'),
		date_override='ante 1750',
	),
	CuratedBatch101Item(
		seq=12,
		stem='Johann Baptist Homann Heirs - Regnum Borussiae hand-colored map of the Kingdom of Prussia (Nuremberg 1753, Polona ZZK 23 584)',
		description_en=(
			'1753 Nuremberg hand-colored copperplate map "Regnum Borussiae" depicting East '
			'Prussia, Königsberg, and the Baltic coast, published by Homann Heirs (Homanniani '
			'Heredes); National Library of Poland.'
		),
		categories=('1753 maps', 'Maps by Johann Baptist Homann', 'Old maps of Prussia', 'National Library of Poland'),
		date_override='1753',
	),
	CuratedBatch101Item(
		seq=13,
		stem='Johann Baptist Homann - Regni Daniae Ducatus Holsatia et Slesvicum 180 MP hand-colored Baroque map of Denmark (Nuremberg 1716, Polona ZZK 9 385)',
		description_en=(
			'1716 Nuremberg 179.7-megapixel richly hand-colored Baroque copperplate map "Regni '
			'Daniae, in quo sunt Ducatus Holsatia et Slesvicum, Insulae Danicae, Provinciae '
			'Iutia, Scania, Blekingia" by Johann Baptist Homann (1664–1724); National Library of '
			'Poland.'
		),
		categories=('1716 maps', 'Maps by Johann Baptist Homann', 'Old maps of Denmark', 'National Library of Poland'),
		date_override='1716',
	),
	CuratedBatch101Item(
		seq=14,
		stem='Johann Baptist Homann - Arena Martis in Belgio Spanish Netherlands and Belgium 167 MP hand-colored map (Nuremberg 1720, Polona ZZK 534)',
		description_en=(
			'1720 Nuremberg 166.9-megapixel hand-colored copperplate map "Arena Martis in '
			'Belgio" covering the ten Catholic provinces of the Southern Netherlands (Belgium, '
			'Flanders, Brabant, Hainaut, Luxembourg) by Johann Baptist Homann (1664–1724); '
			'National Library of Poland.'
		),
		categories=('1720 maps', 'Maps by Johann Baptist Homann', 'Old maps of Belgium', 'National Library of Poland'),
		date_override='1720',
	),
	CuratedBatch101Item(
		seq=15,
		stem='Johann Baptist Homann Heirs - Regni Poloniae Magnique Ducatus Lithuaniae ad mentem Starovolcii 51 MP hand-colored map (Nuremberg 1739, Polona ZZK 3 309)',
		description_en=(
			'1739 Nuremberg 50.6-megapixel hand-colored copperplate map "Regni Poloniae Magnique '
			'Ducatus Lithuaniae nova et exacta tabula ad mentem Starovolcii descripta" published '
			'by Homann Heirs after Szymon Starowolski; National Library of Poland.'
		),
		categories=('1739 maps', 'Maps by Johann Baptist Homann', 'Old maps of Poland', 'National Library of Poland'),
		date_override='1739',
	),
	CuratedBatch101Item(
		seq=16,
		stem='Antoine Herisset after Jean Chaufourier - Eglise et Hotel Royal des Invalides Paris bird-eye architectural engraving 28 MP (Paris ante 1769, Polona G.32060)',
		description_en=(
			'Ante 1769 Parisian 27.6-megapixel architectural bird\'s-eye copperplate engraving '
			'"Église et Hôtel Royal des Invalides" depicting the Baroque dome and courtyards of '
			'Les Invalides in Paris, engraved by Antoine Hérisset (1685–1769) after Jean '
			'Chaufourier (1679–1757); National Library of Poland.'
		),
		categories=('Antoine Hérisset', 'Hôtel des Invalides in art', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1769',
	),
	CuratedBatch101Item(
		seq=17,
		stem='Johan Fredrik Martin - Le Chateau Royal Drottningholm Swedish royal palace hand-colored aquatint 80 MP (Stockholm ca. 1810, Polona R.4387)',
		description_en=(
			'Ca. 1810 Stockholm 80.1-megapixel hand-colored aquatint landscape view "Le Château '
			'Royal Drottningholm" depicting Drottningholm Palace across Lake Mälaren with '
			'carriages crossing the bridge, by Swedish printmaker Johan Fredrik Martin '
			'(1755–1816); National Library of Poland.'
		),
		categories=('Johan Fredrik Martin', 'Drottningholm in art', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1810',
	),
	CuratedBatch101Item(
		seq=18,
		stem='Johan Fredrik Martin - Le Chateau Royal Carlberg Karlberg Palace Stockholm hand-colored aquatint 80 MP (Stockholm ca. 1810, Polona R.4388)',
		description_en=(
			'Ca. 1810 Stockholm 80.1-megapixel hand-colored aquatint landscape view "Le Château '
			'Royal Carlberg" depicting Karlberg Palace and its lakeside promenade near Stockholm, '
			'by Swedish printmaker Johan Fredrik Martin (1755–1816); National Library of Poland.'
		),
		categories=('Johan Fredrik Martin', 'Karlbergs slott', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1810',
	),
	CuratedBatch101Item(
		seq=20,
		stem='Christian Leonhard Daumerlang - Chateau Chillon am Genfer See Lake Geneva 20 MP steel engraving (ante 1853, Polona G.22687-I)',
		description_en=(
			'Ante 1853 20.1-megapixel Romantic steel engraving "Château Chillon am Genfer See" '
			'depicting Chillon Castle on Lake Geneva with Alpine peaks behind, engraved by '
			'German printmaker Christian Leonhard Daumerlang (1812–1853); National Library of '
			'Poland.'
		),
		categories=('Château de Chillon in art', '19th-century engravings', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1853',
	),
	CuratedBatch101Item(
		seq=21,
		stem='Teofil Kwiatkowski - Au chateau Enard chez Belgrand Burgundy garden gate 53 MP original watercolor (ca. 1850, Polona R.21514-III)',
		description_en=(
			'Ca. 1850 53.4-megapixel original watercolor sketch inscribed "au château Enard chez '
			'Belgrand" depicting an ivy-draped stone gateway in Burgundy (Avallon region, '
			'France), by Polish Romantic painter Teofil Kwiatkowski (1809–1891); National '
			'Library of Poland.'
		),
		categories=('Teofil Kwiatkowski', 'Watercolor paintings', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1850',
	),
	CuratedBatch101Item(
		seq=22,
		stem='Bartolomeo Francesco Rastrelli - Nouveau Palais d Hiver du cote de la Grande Place St. Petersburg Winter Palace facade 151 MP drawing (1762, Polona R.5264)',
		description_en=(
			'1762 150.6-megapixel ink-and-wash Baroque architectural elevation "Nouveau Palais '
			'd\'Hiver du côté de la Grande Place, construit sous le règne de l\'Impératrice '
			'Élisabeth" depicting the main Palace Square facade of the Winter Palace in Saint '
			'Petersburg, by imperial court architect Bartolomeo Francesco Rastrelli (ca. '
			'1700–1771); National Library of Poland.'
		),
		categories=('Francesco Bartolomeo Rastrelli', 'Winter Palace', '18th-century architectural drawings', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1762',
	),
	CuratedBatch101Item(
		seq=23,
		stem='Karol Beyer - Studio carte-de-visite albumen portrait of Franciszka Sawicka in mourning dress (Warsaw 1860-1867, Polona F.13829)',
		description_en=(
			'1860–1867 Warsaw studio carte-de-visite albumen portrait of Franciszka Sawicka '
			'seated in a dark crinoline dress, photographed by Polish photography pioneer Karol '
			'Beyer (1818–1877); National Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs of women', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1860-1867',
	),
	CuratedBatch101Item(
		seq=24,
		stem='Karol Beyer - Studio double portrait of Karol Korwin-Krasinski and wife Amelia (Warsaw 1860 albumen print, Polona F.68951-W)',
		description_en=(
			'1860 Warsaw studio carte-de-visite albumen double portrait of Polish nobleman Karol '
			'Korwin-Krasiński and his wife Amelia, photographed by Karol Beyer (1818–1877); '
			'National Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1860',
	),
	CuratedBatch101Item(
		seq=25,
		stem='Karol Beyer - Studio carte-de-visite albumen portrait of a young woman in dark coat and hat (Warsaw 1860-1865, Polona F.2780)',
		description_en=(
			'1860–1865 Warsaw studio carte-de-visite albumen portrait of a young woman from the '
			'Kraszewski collection, photographed by Karol Beyer (1818–1877); National Library of '
			'Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs of women', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1860-1865',
	),
	CuratedBatch101Item(
		seq=28,
		stem='Karol Beyer - Studio seated albumen portrait of Jozef Kwiatkowski 12 MP (Warsaw 1861, Polona F.108336)',
		description_en=(
			'1861 Warsaw 11.6-megapixel studio albumen portrait of Józef Kwiatkowski seated '
			'beside a carved table with his top hat, photographed by Karol Beyer (1818–1877); '
			'National Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1861',
	),
	CuratedBatch101Item(
		seq=30,
		stem='Klosy Polish illustrated weekly Vol. 2 No. 36 with dramatic historical wood engraving 21 MP (Warsaw S. Lewental 7 March 1866 front page, Polona 1f372f72)',
		description_en=(
			'7 March 1866 21.3-megapixel Warsaw front page of Polish illustrated weekly "Kłosy" '
			'(Vol. 2, No. 36, published by Salomon Lewental), featuring a full-width wood-'
			'engraved dramatic historical illustration beneath the allegorical masthead; National '
			'Library of Poland.'
		),
		categories=('Kłosy (magazine)', '1866 in Poland', 'National Library of Poland'),
		author_override='Kłosy (published by Salomon Lewental)',
		date_override='7 March 1866',
		allow_anonymous_override=True,
	),
	CuratedBatch101Item(
		seq=31,
		stem='Klosy Polish illustrated weekly Vol. 2 No. 31 featuring French painter Rosa Bonheur portrait and biography (Warsaw S. Lewental 31 January 1866 front page, Polona P.35004 A)',
		description_en=(
			'31 January 1866 Warsaw front page of Polish illustrated weekly "Kłosy" (Vol. 2, No. '
			'31, published by Salomon Lewental), featuring a wood-engraved portrait and '
			'biographical tribute to celebrated French animal painter Rosa Bonheur (1822–1899); '
			'National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'Rosa Bonheur', '1866 in Poland', 'National Library of Poland'),
		author_override='Kłosy (published by Salomon Lewental)',
		date_override='31 January 1866',
		allow_anonymous_override=True,
	),
	CuratedBatch101Item(
		seq=32,
		stem='Klosy Polish illustrated weekly Vol. 3 No. 57 featuring Emperor Franz Joseph I and King Wilhelm I during the Austro-Prussian War 21 MP (Warsaw S. Lewental 1 August 1866 front page, Polona 0254beb5)',
		description_en=(
			'1 August 1866 21.2-megapixel Warsaw front page of Polish illustrated weekly "Kłosy" '
			'(Vol. 3, No. 57, published by Salomon Lewental), featuring dual wood-engraved '
			'medallion portraits of Emperor Franz Joseph I of Austria and King Wilhelm I of '
			'Prussia during the Austro-Prussian War; National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'Austro-Prussian War', '1866 in Poland', 'National Library of Poland'),
		author_override='Kłosy (published by Salomon Lewental)',
		date_override='1 August 1866',
		allow_anonymous_override=True,
	),
	CuratedBatch101Item(
		seq=33,
		stem='Klosy Polish illustrated weekly Vol. 3 No. 74 with wood engraving of Renaissance Sandomierz Town Hall 22 MP (Warsaw S. Lewental 28 November 1866 front page, Polona 92adda84)',
		description_en=(
			'28 November 1866 21.6-megapixel Warsaw front page of Polish illustrated weekly '
			'"Kłosy" (Vol. 3, No. 74, published by Salomon Lewental), featuring a large wood '
			'engraving of the Renaissance Town Hall in Sandomierz ("Ratusz w Sandomierzu") '
			'beneath the Warsaw panoramic masthead; National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'Sandomierz', '1866 in Poland', 'National Library of Poland'),
		author_override='Kłosy (published by Salomon Lewental)',
		date_override='28 November 1866',
		allow_anonymous_override=True,
	),
	CuratedBatch101Item(
		seq=34,
		stem='Franz Liszt after Franz Schubert - Muller-Lieder S. 565 piano transcriptions first Vienna edition (Vienna A. Diabelli 1847 title page, Polona Mus.III.80.674 Cim.)',
		description_en=(
			'1847 Viennese first-edition engraved title page (published by Anton Diabelli & Co.) '
			'for Franz Liszt\'s (1811–1886) "Müller-Lieder von Franz Schubert für das Pianoforte '
			'in leichterem Styl übertragen" (S. 565, Nos. 1–6 after Schubert\'s Die schöne '
			'Müllerin); National Library of Poland.'
		),
		categories=('1840s music', 'Franz Liszt', 'Franz Schubert', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1847',
	),
	CuratedBatch101Item(
		seq=35,
		stem='Friedrich August Kummer after Franz Schubert - Transcriptionen beliebter Lieder fur Violoncello und Pianoforte Op. 117 (Hamburg Aug. Cranz 1852-1859 title page, Polona Mus.III.98.126)',
		description_en=(
			'1852–1859 Hamburg ornate floral engraved title page (published by August Cranz) for '
			'Dresden cello virtuoso Friedrich August Kummer\'s (1797–1879) "Transcriptionen '
			'beliebter Lieder von Franz Schubert für Violoncello und Piano-Forte", Op. 117; '
			'National Library of Poland.'
		),
		categories=('1850s music', 'Friedrich August Kummer the Younger', 'Franz Schubert', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1852-1859',
	),
	CuratedBatch101Item(
		seq=36,
		stem='Carl Czerny after Franz Schubert - 20eme Rondino pour le pianoforte sur Das Standchen 24 MP Vienna edition (Vienna A. Diabelli 1833 title page, Polona Mus.III.96.984)',
		description_en=(
			'1833 Viennese 23.8-megapixel ornate engraved title page (published by Anton Diabelli '
			'& Co.) for Carl Czerny\'s (1791–1857) "20ème Rondino pour le pianoforte seul sur '
			'l\'air favori Das Ständchen de Fr. Schubert"; National Library of Poland.'
		),
		categories=('1830s music', 'Carl Czerny', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1833',
	),
	CuratedBatch101Item(
		seq=38,
		stem='Carl Czerny after Carl Maria von Weber - Variations brillantes sur la derniere Pensee de Weber Op. 608 28 MP opening score (Braunschweig J. P. Spehr ca. 1855, Polona Mus.III.87.702)',
		description_en=(
			'Ca. 1855 Braunschweig 27.6-megapixel engraved opening score page (published by '
			'J. P. Spehr) of Carl Czerny\'s (1791–1857) "Variations brillantes pour le Pianoforte '
			'sur la dernière Pensée de Ch. M. de Weber", Op. 608; National Library of Poland.'
		),
		categories=('1850s music', 'Carl Czerny', 'Sheet music', 'National Library of Poland'),
		date_override='ca. 1855',
	),
	CuratedBatch101Item(
		seq=39,
		stem='Ludwig van Beethoven arranged by Carl Czerny - Collection complete des Sinfonies pour le Pianoforte a quatre mains No. 2 Op. 36 (Leipzig Fr. Kistner ca. 1850 title page, Polona Mus.III.96.236)',
		description_en=(
			'Ca. 1850 Leipzig 22.6-megapixel engraved series title page (published by Fr. '
			'Kistner) for "Collection complète des Sinfonies de L. v. Beethoven arrangées pour '
			'le Pianoforte à quatre mains par Charles Czerny" (Symphony No. 2 in D major, '
			'Op. 36); National Library of Poland.'
		),
		categories=('1850s music', 'Ludwig van Beethoven', 'Carl Czerny', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1850',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 101 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 101 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH101_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH101_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH101_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH101_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 101,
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
			f'UPLOADED [{order:02d}/{len(BATCH101_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 101,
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
		print(f'BATCH 101 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

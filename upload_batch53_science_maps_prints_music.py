'''Download full-resolution IIIF scans and upload Polona.pl Batch 53 (33 verified 1534-1893 scientific, botanical, medical, mathematical & heraldic books, monumental 61-379 MP European/Persian/Gulf of Finland/Crimean/Napoleonic antique maps, 1816-1866 architectural prints, and 1810-1893 classical & Polish music scores: including 1534 Frankfurt Johann Wolf/Vögelin Elementale geometricum, 1539 Zürich Froschauer Sextus Placitus De medicina animalium, 1572 Madrid first-edition Juan Fragoso Discursos de las cosas aromáticas, 1664 Amsterdam Giovanni Battista Ferrari Flora, 1685 Lyon Michael Ettmüller Opera omnia, 1731 Paris René-Jacques Croissant de Garengeot Traité des opérations de chirurgie, 1753 Warsaw Hercyk/Jurewicz Demonstratio mathematica, 1757 Zamość Stanisław Józef Duńczewski Herbarz, 1645 203 MP Jonas Scultetus Ducatus Silesiae Wolanus, 1667 210 MP Willem Blaeu Polonia et Silesia, 1742 61 MP Johann Matthias Hase Imperium Partho-Persicum, 1768 191 MP bilingual Latin/Swedish Gulf of Finland hydrographic chart, 1772 197 MP Lotter Poland & Lithuania, 1775 184 MP Güssefeld East Prussia, 1785 353 MP Doetsch Western Russian Empire, 1788 240 MP Carl Schütz Austria-Russia-Ottoman War Theatre, 1788 100 MP Vienna Crimea postal map, 1806 100 MP Weimar Galicia, 1812 379 MP Hannover Northern War Theatre [Napoleon 1812 campaign], Adrian Zingg 62 MP Sonnenstein Castle in Pirna, Kajetan Kielisiński Medyka Palace, Jan Kanty Wojnarowski 176 MP Włodzimierz Potocki monument in Wawel Cathedral, Kaspar Ulrich Huber 57 MP Świdnica Cathedral, plus scores by Józef Elsner, Louis Spohr [1826-1827 Jessonda], Józef Nowakowski/Karol Lipiński, John Field/Muzio Clementi, Joachim Raff/Giacomo Meyerbeer L'Africaine, Theodor Oesten, Karol Kurpiński/Adam Münchheimer, Ignacy Feliks Dobrzyński Les Burgraves, 1878 Bach-Gesellschaft Kirchencantaten catalogue, and 1893 Ferdinand Hummel Mara) to Wikimedia Commons.

Saves deterministic upload receipts to `batch53_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch53_discovery/meta.json')
FULL_DIR = Path('downloads/batch53_full')
RECEIPTS_PATH = Path('batch53_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Fragoso, Juan (1530-1597)': 1597,
	'Ferrari, Giovanni Battista (1584-1655)': 1655,
	'Ettmüller, Michael (1644-1683)': 1683,
	'Croissant de Garengeot, René Jacques (1688-1759)': 1759,
	'Duńczewski, Stanisław (1701-1767) Autor': 1767,
	'Scultetus, Jonas (1603-1664)': 1664,
	'Blaeu, Willem Jansz (1571-1638) Autor Druk': 1638,
	'Hase, Johann Matthias (1684-1742) Autor': 1742,
	'Lotter, Tobias Conrad (1717-1777). Autor': 1777,
	'Güssefeld, Franz Ludwig (1744-1807). Autor': 1807,
	'Schütz, Carl (1745-1800) Autor': 1800,
	'Zingg, Adrian (1734-1816). Rytownik': 1816,
	'Kielisiński, Kajetan Wincenty (1808-1849). Rytownik': 1849,
	'Wojnarowski, Jan Kanty (1815-1876)': 1876,
	'Huber, Kaspar Ulrich (1825-1882). Rytownik': 1882,
	'Elsner, Józef (1769-1854)': 1854,
	'Spohr, Louis (1784-1859)': 1859,
	'Nowakowski, Józef (1800-1865)': 1865,
	'Field, John (1782-1837)': 1837,
	'Raff, Joseph Joachim (1822-1882)': 1882,
	'Oesten, Theodor (1813-1870) Kompozytor': 1870,
	'Kurpiński, Karol (1785-1857)': 1857,
	'Dobrzyński, Ignacy Feliks (1807-1867)': 1867,
	'Bach, Johann Sebastian (1685-1750). Kompozytor': 1750,
	'Hummel, Ferdinand (1855-1928)': 1928,
}


@dataclass(frozen=True)
class CuratedBatch53Item:
	'''Curated upload specification for one Polona Batch 53 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH53_ITEMS: tuple[CuratedBatch53Item, ...] = (
	CuratedBatch53Item(
		seq=1,
		stem='Johann Wolf and Johann Vogelin - Rudimenta arithmetices and Elementale geometricum (Frankfurt Christian Egenolff 1534 woodcut-bordered title page, Polona SD XVI.O.1716 adl.)',
		description_en=(
			'Woodcut-bordered Renaissance title page of "Rudimenta arithmetices" by Johann Wolf (Iohannes Vuolphius '
			'of Hersbruck) together with "Elementale geometricum" extracted from Euclid by Johann Vögelin (d. 1549), '
			'printed in Frankfurt am Main by Christian Egenolff in 1534; National Library of Poland.'
		),
		categories=('16th-century books', 'Books about mathematics'),
		author_override='Johann Wolf; Johann Vögelin (d. 1549)',
		date_override='1534',
		allow_anonymous_override=True,
	),
	CuratedBatch53Item(
		seq=2,
		stem='Sextus Placitus - De medicina animalium with commentary by Gabriel Hummelberg (Zurich Christoph Froschauer 1539 title page, Polona SD Z.A.73 adl.)',
		description_en=(
			'Title page of the 1539 Zürich Renaissance medical edition of Sextus Placitus Papyriensis\'s late-antique '
			'treatise "De medicina animalium, bestiarum, pecorum et avium", edited with scholia by Gabriel Hummelberg '
			'(1487–1544) and printed by Christoph Froschauer in 1539; National Library of Poland.'
		),
		categories=('16th-century books', 'Books about medicine'),
		author_override='Sextus Placitus; Gabriel Hummelberg (1487–1544)',
		date_override='1539',
		allow_anonymous_override=True,
	),
	CuratedBatch53Item(
		seq=3,
		stem='Juan Fragoso - Discursos de las cosas aromaticas arboles y frutales de la India Oriental (Madrid Francisco Sanchez 1572 first edition title page, Polona BJ St. Dr. Cim. 837)',
		description_en=(
			'First-edition 1572 title page of Spanish royal physician and botanist Juan Fragoso\'s (1530–1597) '
			'"Discursos de las cosas aromáticas, árboles y frutales, y de otras muchas medicinas simples que se traen '
			'de la India Oriental", printed in Madrid by Francisco Sánchez in 1572; Jagiellonian Library, Kraków.'
		),
		categories=('16th-century books', 'Books about botany', 'Books about medicine', 'Biblioteka Jagiellońska'),
		author_override='Juan Fragoso (1530–1597)',
		date_override='1572',
	),
	CuratedBatch53Item(
		seq=6,
		stem='Giovanni Battista Ferrari - Flora seu de florum cultura (Amsterdam Johannes Janssonius 1664 title page, Polona SD XVII.3.25202)',
		description_en=(
			'Title page of Jesuit botanist Giovanni Battista Ferrari\'s (1584–1655) classic Baroque floriculture treatise '
			'"Flora, seu de florum cultura libri IV", edited by Bernhard Rottendorff and published in Amsterdam by '
			'Johannes Janssonius in 1664; National Library of Poland.'
		),
		categories=('17th-century books', 'Books about botany', 'Giovanni Battista Ferrari'),
		author_override='Giovanni Battista Ferrari (1584–1655)',
		date_override='1664',
	),
	CuratedBatch53Item(
		seq=7,
		stem='Michael Ettmuller - Opera omnia theoretica et practica (Lyon 1685 two-color folio medical title page, Polona BJ Bien. G. IV. 5)',
		description_en=(
			'Red-and-black folio title page of Leipzig physician Michael Ettmüller\'s (1644–1683) posthumous collected '
			'medical works "Opera omnia theoretica et practica", printed in Lyon in 1685 with contemporary manuscript '
			'provenance inscription; Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Books about medicine', 'Michael Ettmüller', 'Biblioteka Jagiellońska'),
		author_override='Michael Ettmüller (1644–1683)',
		date_override='1685',
	),
	CuratedBatch53Item(
		seq=8,
		stem='Rene-Jacques Croissant de Garengeot - Traite des operations de chirurgie Vol. 2 (Paris Pierre-Michel Huart 1731 title page, Polona BJ Bien. H. I. 13)',
		description_en=(
			'Title page of Volume 2 of the second revised edition of French royal surgeon René-Jacques Croissant de '
			'Garengeot\'s (1688–1759) surgical treatise "Traité des opérations de chirurgie", printed in Paris by '
			'Pierre-Michel Huart in 1731; Jagiellonian Library, Kraków.'
		),
		categories=('18th-century books', 'Books about surgery', 'René-Jacques Croissant de Garengeot', 'Biblioteka Jagiellońska'),
		author_override='René-Jacques Croissant de Garengeot (1688–1759)',
		date_override='1731',
	),
	CuratedBatch53Item(
		seq=9,
		stem='Antoni Hercyk and Stanislaw Jurewicz - Demonstratio mathematica ex geometria et geodaesia (Warsaw Collegium Nobilium 1753 title page with geometric diagram, Polona SD XVIII.2.76 adl.)',
		description_en=(
			'Title page adorned with an inscribed regular-polygon geometric diagram for "Demonstratio mathematica ex '
			'geometria et geodaesia", defended by Antoni Hercyk under mathematics professor Stanisław Jurewicz S.J. '
			'at the Jesuit Collegium Nobilium in Warsaw in 1753; National Library of Poland.'
		),
		categories=('18th-century books', 'Books about mathematics'),
		author_override='Antoni Hercyk; Stanisław Jurewicz S.J.',
		date_override='1753',
		allow_anonymous_override=True,
	),
	CuratedBatch53Item(
		seq=10,
		stem='Stanislaw Jozef Dunczewski - Herbarz wielu domow Korony Polskiey y W. X. Litewskiego Vol. 1 (Zamosc 1757 Polish-Lithuanian armorial title page, Polona SD XVIII.3.1873 I)',
		description_en=(
			'Title page of Volume 1 of Polish astronomer and heraldist Stanisław Józef Duńczewski\'s (1701–1767) '
			'armorial of noble families of the Polish–Lithuanian Commonwealth, "Herbarz wielu domów Korony Polskiej '
			'i W. X. Litewskiego", printed at the Zamość Academy Press in 1757; National Library of Poland.'
		),
		categories=('18th-century books', 'Heraldry of Poland', 'Books about heraldry'),
		author_override='Stanisław Józef Duńczewski (1701–1767)',
		date_override='1757',
	),
	CuratedBatch53Item(
		seq=11,
		stem='Jonas Scultetus - Ducatus Silesiae Wolanus (Amsterdam Johannes Janssonius ca. 1645 203 MP hand-colored map of Duchy of Wolow in Silesia, Polona ZZK 22 691)',
		description_en=(
			'High-resolution 203-megapixel scan of the hand-colored engraved map of the Duchy of Wołów (Wohlau) in '
			'Lower Silesia, "Ducatus Silesiae Wolanus", surveyed by Jonas Scultetus (1603–1664) and published in '
			'Amsterdam by Johannes Janssonius around 1645; National Library of Poland.'
		),
		categories=('Old maps of Silesia', 'Jonas Scultetus'),
		author_override='Jonas Scultetus (1603–1664); Johannes Janssonius (1588–1664)',
		date_override='ca. 1645',
	),
	CuratedBatch53Item(
		seq=12,
		stem='Willem Janszoon Blaeu - Polonia Regnum et Silesia Ducatus (Amsterdam Joan Blaeu ca. 1667 210 MP hand-colored map of Poland and Silesia, Polona ZZK 13 467)',
		description_en=(
			'High-resolution 210-megapixel scan of the hand-colored engraved Baroque map "Polonia Regnum, et Silesia '
			'Ducatus" by Willem Janszoon Blaeu (1571–1638), issued in Amsterdam by Joan Blaeu around 1667 with '
			'crowned Polish–Lithuanian royal coat of arms; National Library of Poland.'
		),
		categories=('Old maps of Poland', 'Old maps of Silesia', 'Willem Blaeu'),
		author_override='Willem Janszoon Blaeu (1571–1638)',
		date_override='ca. 1667',
	),
	CuratedBatch53Item(
		seq=15,
		stem='Johann Matthias Hase - Imperium Partho-Persicum vel Persarum posteriorum (Nuremberg ca. 1742 61 MP historical map of the Parthian and Sasanian Persian Empires, Polona ZZK 5 038)',
		description_en=(
			'High-resolution 61-megapixel scan of German cartographer and historian Johann Matthias Hase\'s (1684–1742) '
			'hand-colored historical map of the Parthian and Sasanian Persian Empires, "Imperium Partho-Persicum vel '
			'Persarum posteriorum", published in Nuremberg around 1742; National Library of Poland.'
		),
		categories=('Old maps of Iran', 'Johann Matthias Hase'),
		author_override='Johann Matthias Hase (1684–1742)',
		date_override='ca. 1742',
	),
	CuratedBatch53Item(
		seq=16,
		stem='Mappa hydrographica exhibens Sinum Finnicum - Hydrographisk charta ofver Finska Wiken (1768 191 MP bilingual Latin-Swedish nautical chart of the Gulf of Finland, Polona ZZK 3 616)',
		description_en=(
			'High-resolution 191-megapixel scan of the 1768 bilingual Latin and Swedish nautical chart of the Gulf of '
			'Finland, "Mappa hydrographica exhibens Sinum Finnicum / Hydrographisk charta öfver Finska Wiken", '
			'detailing soundings, islands, Helsinki, Tallinn, Vyborg, Kronstadt, and Saint Petersburg; National Library of Poland.'
		),
		categories=('Old maps of the Gulf of Finland',),
		author_override='Anonymous cartographer (1768)',
		date_override='1768',
		allow_anonymous_override=True,
	),
	CuratedBatch53Item(
		seq=17,
		stem='Tobias Conrad Lotter - Mappa geographica Regnum Poloniae et Magnum Ducatum Lithuaniae (Augsburg 1764-1772 197 MP hand-colored map of Poland and Lithuania, Polona ZZK 14 848)',
		description_en=(
			'High-resolution 197-megapixel scan of Tobias Conrad Lotter\'s (1717–1777) hand-colored map of the '
			'Polish–Lithuanian Commonwealth, "Mappa geographica ex novissimis observationibus repraesentans Regnum '
			'Poloniae et Magnum Ducatum Lithuaniae", published in Augsburg between 1764 and 1772; National Library of Poland.'
		),
		categories=('Old maps of Poland', 'Old maps of Lithuania', 'Tobias Conrad Lotter'),
		author_override='Tobias Conrad Lotter (1717–1777)',
		date_override='1764–1772',
	),
	CuratedBatch53Item(
		seq=18,
		stem='Franz Ludwig Gussefeld - Tabula Regni Borussiae Borussiam Orientalem exhibens (Nuremberg Homann Heirs 1775 184 MP hand-colored map of East Prussia, Polona ZZK 6 963)',
		description_en=(
			'High-resolution 184-megapixel scan of Franz Ludwig Güssefeld\'s (1744–1807) hand-colored copperplate map '
			'of East Prussia, "Tabula Regni Borussiae, Borussiam Orientalem exhibens", published in Nuremberg by the '
			'Homann Heirs in 1775; National Library of Poland.'
		),
		categories=('Old maps of East Prussia', 'Old maps of Prussia', 'Franz Ludwig Güssefeld'),
		author_override='Franz Ludwig Güssefeld (1744–1807)',
		date_override='1775',
	),
	CuratedBatch53Item(
		seq=19,
		stem='Johann Anton von Doetsch - Imperium Russicum pars occidentalis (Vienna Sebastian Hartl 1785 353 MP hand-colored map of European Russia and bordering states, Polona ZZK 6 204)',
		description_en=(
			'High-resolution 353-megapixel scan of "Imperium Russicum pars occidentalis cum adiacentibus provinciis" '
			'by Johann Anton von Doetsch, published in Vienna by Sebastian Hartl in 1785, showing European Russia, '
			'Finland, the Baltic lands, Poland–Lithuania, Ukraine, and the Black Sea coast; National Library of Poland.'
		),
		categories=('Old maps of Russia', 'Old maps of Eastern Europe'),
		author_override='Johann Anton von Doetsch (fl. 1785)',
		date_override='1785',
		allow_anonymous_override=True,
	),
	CuratedBatch53Item(
		seq=20,
		stem='Carl Schutz - Kriegstheater oder Graenzkarte Oesterreichs Russlands und der Turkei (Vienna Artaria 1788 240 MP hand-colored map of Austro-Turkish and Russo-Turkish War theatre, Polona ZZK 21 237)',
		description_en=(
			'High-resolution 240-megapixel scan of Viennese engraver Carl Schütz\'s (1745–1800) hand-colored war map '
			'"Kriegstheater oder Graenzkarte Oesterreichs, Russlands, und der Türkey", published in Vienna by Artaria '
			'& Compagnie in 1788 during the Austro-Turkish and Russo-Turkish Wars; National Library of Poland.'
		),
		categories=('Old maps of Austria-Hungary', 'Old maps of the Ottoman Empire', 'Old maps of Ukraine', 'Carl Schütz'),
		author_override='Carl Schütz (1745–1800)',
		date_override='1788',
	),
	CuratedBatch53Item(
		seq=21,
		stem='Post-Karte von der Halbinsel Taurien oder Krim (Vienna 1788 100 MP engraved postal map of the Crimean Peninsula, Polona ZZK 1 385)',
		description_en=(
			'High-resolution 100-megapixel scan of the 1788 Viennese engraved postal and road map of the Crimean '
			'Peninsula and Sea of Azov, "Post-Karte von der Halbinsel Taurien oder Krim"; National Library of Poland.'
		),
		categories=('Old maps of Crimea', 'Old maps of Ukraine'),
		author_override='Anonymous cartographer (Vienna, 1788)',
		date_override='1788',
		allow_anonymous_override=True,
	),
	CuratedBatch53Item(
		seq=22,
		stem='Charte von Ost und West Galizien (Weimar Geographisches Institut 1806 100 MP hand-colored map of East and West Galicia, Polona ZZK 6 885)',
		description_en=(
			'High-resolution 100-megapixel scan of the hand-colored map of East and West Galicia, "Charte von Ost '
			'und West Galizien", published in Weimar by the Geographisches Institut in 1806; National Library of Poland.'
		),
		categories=('Old maps of Galicia (Central Europe)', 'Old maps of Poland', 'Old maps of Ukraine'),
		author_override='Geographisches Institut Weimar',
		date_override='1806',
		allow_anonymous_override=True,
	),
	CuratedBatch53Item(
		seq=23,
		stem='Karte vom Nordlichen Kriegstheater enthaltend das Westliche Russland Polen und Preussen (Hannover Gebruder Hahn 1812 379 MP Napoleonic campaign map, Polona ZZK 40 449)',
		description_en=(
			'High-resolution 379-megapixel scan of the monumental 1812 Napoleonic campaign theatre map "Karte vom '
			'Nördlichen Kriegstheater enthaltend das Westliche Russland, ganz Polen und Preussen", issued in Hannover '
			'by Gebrüder Hahn at the outbreak of the French invasion of Russia in 1812; National Library of Poland.'
		),
		categories=('Maps of the Napoleonic Wars', 'French invasion of Russia', 'Old maps of Eastern Europe', 'Old maps of Poland', 'Old maps of Russia'),
		author_override='Gebrüder Hahn (Hannover, 1812)',
		date_override='1812',
		allow_anonymous_override=True,
	),
	CuratedBatch53Item(
		seq=27,
		stem='Adrian Zingg - Sonnenstein Castle in Pirna on the Elbe (pre-1816 62 MP sepia etching, Polona G.30032 WAF.123)',
		description_en=(
			'High-resolution 62-megapixel scan of Swiss-Saxon landscape engraver Adrian Zingg\'s (1734–1816) sepia-toned '
			'etching depicting Sonnenstein Castle overlooking Pirna and the Elbe valley in Saxony, executed before 1816; '
			'National Library of Poland.'
		),
		categories=('Adrian Zingg', 'Schloss Sonnenstein', 'Pirna'),
		use_artwork_template=True,
		author_override='Adrian Zingg (1734–1816)',
		date_override='before 1816',
	),
	CuratedBatch53Item(
		seq=31,
		stem='Kajetan Wincenty Kielisinski - Pawlikowski Palace in Medyka (1838 etching, Polona G.11053 I)',
		description_en=(
			'Architectural landscape etching of the Pawlikowski Palace and park in Medyka (near Przemyśl) by Polish '
			'printmaker Kajetan Wincenty Kielisiński (1808–1849), 1838; National Library of Poland.'
		),
		categories=('Kajetan Kielisiński', 'Medyka'),
		use_artwork_template=True,
		author_override='Kajetan Wincenty Kielisiński (1808–1849)',
		date_override='1838',
	),
	CuratedBatch53Item(
		seq=35,
		stem='Jan Kanty Wojnarowski - Monument of Wlodzimierz Potocki in Wawel Cathedral (Krakow ca. 1855 176 MP architectural lithograph, Polona BJ Graf. I.R. 645)',
		description_en=(
			'High-resolution 176-megapixel scan of Polish artist Jan Kanty Wojnarowski\'s (1815–1876) lithograph of '
			'Bertel Thorvaldsen\'s neoclassical marble monument to Colonel Włodzimierz Potocki (1789–1812) in Wawel '
			'Cathedral, Kraków, executed around 1855; Jagiellonian Library, Kraków.'
		),
		categories=('Włodzimierz Potocki', 'Wawel Cathedral', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		author_override='Jan Kanty Wojnarowski (1815–1876)',
		date_override='ca. 1855',
	),
	CuratedBatch53Item(
		seq=36,
		stem='Kaspar Ulrich Huber - Swidnica Cathedral in Silesia (1866 57 MP engraving, Polona G.29995 I)',
		description_en=(
			'High-resolution 57-megapixel scan of Swiss engraver Kaspar Ulrich Huber\'s (1825–1882) architectural '
			'engraving depicting the Gothic St. Stanislaus and St. Wenceslaus Cathedral in Świdnica (Schweidnitz), '
			'Lower Silesia, 1866; National Library of Poland.'
		),
		categories=('Kaspar Ulrich Huber', 'Świdnica Cathedral'),
		use_artwork_template=True,
		author_override='Kaspar Ulrich Huber (1825–1882)',
		date_override='1866',
	),
	CuratedBatch53Item(
		seq=38,
		stem='Jozef Elsner - Polonaise a quatre mains after Rodolphe Kreutzer Lodoiska (Offenbach Jean Andre ca. 1810 sheet music title page, Polona Mus.II.17.895 Cim.)',
		description_en=(
			'Engraved title page of Polish composer Józef Elsner\'s (1769–1854) four-hand piano "Polonaise" based on '
			'the overture to Rodolphe Kreutzer\'s (1766–1831) opera "Lodoïska", published in Offenbach am Main by '
			'Johann André around 1810; National Library of Poland.'
		),
		categories=('Sheet music', 'Józef Elsner'),
		author_override='Józef Elsner (1769–1854); Rodolphe Kreutzer (1766–1831)',
		date_override='ca. 1810',
	),
	CuratedBatch53Item(
		seq=40,
		stem='Louis Spohr - Jessonda Grosse Oper in 3 Aufzugen vocal score arranged by Ferdinand Spohr (Leipzig C. F. Peters 1826-1827 title page, Polona Mus.II.22.546 Cim.)',
		description_en=(
			'Early engraved Leipzig vocal-score title page of German composer Louis Spohr\'s (1784–1859) grand opera '
			'"Jessonda" (libretto by Eduard Heinrich Gehe, 1793–1850), arranged for piano and voice by Ferdinand Spohr '
			'(1792–1831) and published by Bureau de Musique von C. F. Peters in 1826–1827; National Library of Poland.'
		),
		categories=('Sheet music', 'Louis Spohr'),
		author_override='Louis Spohr (1784–1859); Ferdinand Spohr (1792–1831)',
		date_override='1826–1827',
	),
	CuratedBatch53Item(
		seq=41,
		stem='Jozef Nowakowski - Grande polonaise for piano dedicated to Karol Lipinski (Warsaw A. Brzezina 1827-1828 sheet music title page, Polona Mus.II.21.786 Cim.)',
		description_en=(
			'Engraved Warsaw title page of Polish pianist-composer Józef Nowakowski\'s (1800–1865) "Grande polonaise" '
			'for piano, dedicated to violinist Karol Lipiński (1790–1861) and published in Warsaw by Antoni Brzezina '
			'in 1827–1828; National Library of Poland.'
		),
		categories=('Sheet music', 'Józef Nowakowski', 'Karol Lipiński'),
		author_override='Józef Nowakowski (1800–1865)',
		date_override='1827–1828',
	),
	CuratedBatch53Item(
		seq=42,
		stem='John Field - Rondo for pianoforte dedicated to Muzio Clementi (Warsaw Plachecki 1814-1835 engraved sheet music title page, Polona BJ Muz. 6072 IV)',
		description_en=(
			'Rare Warsaw engraved title page of Irish composer John Field\'s (1782–1837) "Rondo pour le pianoforte", '
			'dedicated to his teacher Muzio Clementi (1752–1832) and engraved by Płachecki at Old Town Square 37 '
			'in Warsaw between 1814 and 1835; Jagiellonian Library, Kraków.'
		),
		categories=('Sheet music', 'John Field (composer)', 'Muzio Clementi', 'Biblioteka Jagiellońska'),
		author_override='John Field (1782–1837)',
		date_override='1814–1835',
	),
	CuratedBatch53Item(
		seq=45,
		stem='Joachim Raff - Illustrations de L Africaine after Giacomo Meyerbeer Op. 121 No. 4 (Berlin Bote & Bock 1866 illustrated lithographic cover, Polona Mus.III.104.543 Cim.)',
		description_en=(
			'Richly illustrated lithographic piano-score cover for Swiss-German composer Joseph Joachim Raff\'s '
			'(1822–1882) "Illustrations de l\'Africaine" Op. 121 No. 4 (after Giacomo Meyerbeer\'s 1865 grand opera), '
			'published in Berlin and Poznań by Ed. Bote & G. Bock in 1866; National Library of Poland.'
		),
		categories=('Sheet music', 'Joachim Raff', 'Giacomo Meyerbeer', "L'Africaine"),
		author_override='Joseph Joachim Raff (1822–1882); Giacomo Meyerbeer (1791–1864)',
		date_override='1866',
	),
	CuratedBatch53Item(
		seq=46,
		stem='Theodor Oesten - Portefeuille de l opera 12 fantaisies elegantes Op. 141 (Berlin Bote & Bock 1866 ornamental sheet music cover, Polona Mus.III.91.875)',
		description_en=(
			'Ornamental title page of German composer Theodor Oesten\'s (1813–1870) piano collection "Portefeuille '
			'de l\'opéra: 12 fantaisies élégantes sur des thèmes favoris", Op. 141, published in Berlin by Ed. Bote & '
			'G. Bock in 1866; National Library of Poland.'
		),
		categories=('Sheet music',),
		author_override='Theodor Oesten (1813–1870)',
		date_override='1866',
	),
	CuratedBatch53Item(
		seq=47,
		stem='Karol Kurpinski arranged by Adam Munchheimer - Dwie piesni polskie Warszawianka and Litwinka (Warsaw A. Dzwonkowski 1860-1867 piano cover, Polona Mus.III.78.788 Cim.)',
		description_en=(
			'Lithographic Warsaw piano-arrangement cover of "Dwie pieśni polskie: No. 1 Warszawianka, No. 2 Litwinka" '
			'by Karol Kurpiński (1785–1857), transcribed for piano by Adam Münchheimer (1830–1904) and published by '
			'A. Dzwonkowski i Sp. in 1860–1867; National Library of Poland.'
		),
		categories=('Sheet music', 'Karol Kurpiński', 'Adam Münchheimer'),
		author_override='Karol Kurpiński (1785–1857); Adam Münchheimer (1830–1904)',
		date_override='1860–1867',
	),
	CuratedBatch53Item(
		seq=48,
		stem='Ignacy Feliks Dobrzynski - Les Burgraves de Victor Hugo Ouverture a grand orchestre Op. 70 (Warsaw Dzwonkowski ca. 1870 orchestral score cover, Polona BJ Muz. 1367 III)',
		description_en=(
			'Ornamental lithographic cover of Polish Romantic composer Ignacy Feliks Dobrzyński\'s (1807–1867) '
			'orchestral overture "Les Burgraves de Victor Hugo" Op. 70 (dedicated to Kazimierz Majewski), published '
			'in Warsaw by Adam Dzwonkowski around 1870; Jagiellonian Library, Kraków.'
		),
		categories=('Sheet music', 'Ignacy Feliks Dobrzyński', 'Biblioteka Jagiellońska'),
		author_override='Ignacy Feliks Dobrzyński (1807–1867)',
		date_override='ca. 1870',
	),
	CuratedBatch53Item(
		seq=50,
		stem='Johann Sebastian Bach - Kirchencantaten thematic index Vol. 15 of Bach-Gesellschaft Ausgabe (Leipzig Bach-Gesellschaft 1878 title page, Polona Mus.III.98.408)',
		description_en=(
			'Title page of the Bach-Gesellschaft thematic catalogue of Johann Sebastian Bach\'s (1685–1750) church '
			'cantatas ("Joh. Seb. Bach\'s Kirchencantaten. Thematisches Verzeichniss", Nos. 1–120), published in '
			'Leipzig by the Bach-Gesellschaft in 1878; National Library of Poland.'
		),
		categories=('Sheet music', 'Johann Sebastian Bach'),
		author_override='Johann Sebastian Bach (1685–1750); Bach-Gesellschaft',
		date_override='1878',
	),
	CuratedBatch53Item(
		seq=57,
		stem='Ferdinand Hummel - Mara Oper in 1 Aufzuge Op. 61 (Berlin Bote & Bock 1893 first edition opera vocal score cover, Polona Mus.III.108.019)',
		description_en=(
			'First-edition 1893 vocal-score cover of German composer Ferdinand Hummel\'s (1855–1928) one-act opera '
			'"Mara" Op. 61 (libretto by Axel Delmar, 1867–1929), published in Berlin by Ed. Bote & G. Bock in 1893; '
			'National Library of Poland.'
		),
		categories=('Sheet music', 'Ferdinand Hummel'),
		author_override='Ferdinand Hummel (1855–1928); Axel Delmar (1867–1929)',
		date_override='1893',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 53 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 53 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 53 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH53_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH53_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH53_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH53_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 53,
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
			f'UPLOADED [{order:02d}/{len(BATCH53_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 53,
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
		print(f'BATCH 53 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

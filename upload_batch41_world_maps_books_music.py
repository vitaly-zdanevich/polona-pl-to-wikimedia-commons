'''Download full-resolution IIIF scans and upload Polona.pl Batch 41 (31 museum-grade 1482-1895 incunabula, Renaissance science/chronicle editions, monumental 111-348 MP antique maps, and first-edition/illustrated classical music scores: including 1482 Venice Pomponius Mela Cosmographia incunabulum, 1508 Krakow Piotr Gaszowiec Computus novus, 1512 Jan of Stobnica Introductio in Ptholomei Cosmographiam, 1521 Maciej of Miechow Chronica Polonorum, 1587 Martin Boregk & 1596 Vaclav Hajek Bohemian Chronicles, 1617 Amsterdam Nicolaus Copernicus Astronomia Instaurata 3rd ed., 1633 Vilnius Academy mathematics thesis, 1567 Olaus Magnus 116 MP Scandinavia, 1636 Mercator Polonia, 1710 348 MP Petrus Schenk Lombardy, 1715 177 MP Homann Ottoman Empire, 1764 Kitchin Russia, 1784 178 MP Captain Cook NW Coast of America & Bering Strait, 1788 Bonne Orbis Vetus, 1794 281 MP Laurie & Whittle Turkey in Europe, 1796 284 MP Konrad Mannert America, 1800 Boulton Southern Africa, 1807 220 MP Gussefeld Russia, plus lifetime/first-edition scores by Ferdinand Ries, Gioachino Rossini, Edward Wolff, Franz Liszt after Chopin, Ignacy Feliks Dobrzynski Chopin Funeral March, Joseph Ascher, Henri Vieuxtemps after Moniuszko, Pyotr Ilyich Tchaikovsky Cherevichki 1885 / Op. 40 / The Seasons 1891, and Camille Saint-Saens Samson et Dalila 1895) to Wikimedia Commons.

Saves deterministic upload receipts to `batch41_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch41_world_maps_books_music/meta.json')
FULL_DIR = Path('downloads/batch41_full')
RECEIPTS_PATH = Path('batch41_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Gaszowiec, Piotr (ca 1430-1474)': 1474,
	'Jan ze Stobnicy (ok. 1470-1530)': 1530,
	'Maciej z Miechowa (ok. 1457-1523)': 1523,
	'Rudomina Dusiacki,Jan Mikołaj (1615-1651). Autor': 1651,
	'Schenk, Petrus (1660-1711)': 1711,
	'Kitchin, Thomas (1719-1784)': 1784,
	'Bonne, Rigobert (1727-1795) Autor': 1795,
	'Mannert, Konrad (1756-1834). Autor': 1834,
	'Güssefeld, Franz Ludwig (1744-1807)': 1807,
	'Ries, Ferdinand (1784-1838)': 1838,
	'Rossini, Gioacchino (1792-1868). Kompozytor': 1868,
	'Wolff, Edward (1816-1880)': 1880,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Dobrzyński, Ignacy Feliks (1807-1867)': 1867,
	'Ascher, Joseph (1829-1869)': 1869,
	'Vieuxtemps, Henri (1820-1881). Kompozytor': 1881,
	'Czajkowski, Piotr (1840-1893)': 1893,
	'Saint-Saëns, Camille (1835-1921) Kompozytor': 1921,
}


@dataclass(frozen=True)
class CuratedBatch41Item:
	'''Curated upload specification for one Polona Batch 41 early book, map, or music score.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH41_ITEMS: tuple[CuratedBatch41Item, ...] = (
	CuratedBatch41Item(
		seq=1,
		stem='Pomponius Mela and Dionysius Periegetes - Cosmographia sive De situ orbis (Venice Erhard Ratdolt 1482 rubricated incunabulum opening leaf, Polona BJ St. Dr. Inc. 2945)',
		description_en=(
			'Opening rubricated leaf with woodcut Renaissance initial from the 1482 Venice incunabulum edition of '
			'Pomponius Mela\'s "Cosmographia, sive De situ orbis" together with Dionysius Periegetes\' "Orbis '
			'Descriptio", printed by Erhard Ratdolt (Venice, 1482); preserved in the Jagiellonian Library, Kraków.'
		),
		categories=('Incunabula', 'Pomponius Mela', 'Biblioteka Jagiellońska'),
		author_override='Pomponius Mela (fl. AD 43) and Dionysius Periegetes; printer Erhard Ratdolt (1442–1528)',
		date_override='1482',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=3,
		stem='Piotr Gaszowiec - Computus novus totius fere astronomiae (Krakow Jan Haller 1508 astronomical treatise with lunar cycle diagram, Polona BJ St. Dr. Cim. 4089)',
		description_en=(
			'Two-color printed folio with red-ink lunar cycle diagram from Polish astronomer and physician Piotr '
			'Gaszowiec\'s (ca. 1430–1474) "Computus nouus totius fere Astronomie fundamentum pulcherrimum '
			'continens", printed in Kraków by Jan Haller, 1508; Jagiellonian Library copy.'
		),
		categories=('16th-century books', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Piotr Gaszowiec (ca. 1430–1474)',
		date_override='1508',
	),
	CuratedBatch41Item(
		seq=4,
		stem='Jan of Stobnica - Introductio in Ptholomei Cosmographiam (Krakow Florian Ungler 1512 Renaissance geographical treatise title page, Polona SD XVI.Qu.1659)',
		description_en=(
			'Title page of the first edition of Polish geographer Jan of Stobnica\'s (Jan ze Stobnicy, ca. '
			'1470–1530) "Introductio in Ptholomei Cosmographiam cum longitudinibus et latitudinibus regionum et '
			'ciuitatum celebriorum", printed in Kraków by Florian Ungler, 1512.'
		),
		categories=('16th-century books', 'Jan of Stobnica'),
		author_override='Jan of Stobnica (Jan ze Stobnicy, ca. 1470–1530)',
		date_override='1512',
	),
	CuratedBatch41Item(
		seq=6,
		stem='Maciej of Miechow (Miechowita) - Chronica Polonorum (Krakow Hieronymus Vietor 1521 woodcut title page with Polish Eagle, Polona SD XVI.F.179 adl.)',
		description_en=(
			'Renaissance architectural woodcut title page with the Polish Eagle and royal heraldry from Maciej of '
			'Miechów\'s (Maciej z Miechowa, ca. 1457–1523) "Chronica Polonorum", printed in Kraków by Hieronymus '
			'Vietor, 1 December 1521.'
		),
		categories=('16th-century books', 'Chronica Polonorum'),
		author_override='Maciej of Miechów (Maciej z Miechowa, ca. 1457–1523)',
		date_override='1521',
	),
	CuratedBatch41Item(
		seq=8,
		stem='Martin Boregk - Behmische Chronica (Wittenberg Zacharias Krafft 1587 two-color Bohemian Chronicle title spread, Polona SD XVI.F.883)',
		description_en=(
			'Red-and-black Renaissance title page spread of Silesian historian Martin Boregk\'s "Behmische '
			'Chronica : Darinnen ordentliche und richtige Beschreibung des Königreichs Behaimb", printed in '
			'Wittenberg by Zacharias Krafft, 1587.'
		),
		categories=('16th-century books', 'History of Bohemia'),
		author_override='Martin Boregk (16th-century Silesian chronicler)',
		date_override='1587',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=9,
		stem='Vaclav Hajek z Libocan - Das Ander Teil der Bohmischen Chronica (Prague 1596 German edition woodcut title page, Polona SD XVI.F.813 II)',
		description_en=(
			'Ornamental woodcut architectural title frame from Part II of the German translation (by Johann Sandel) '
			'of Václav Hájek z Libočan\'s (1499–1553) "Böhmische Chronica", printed in Prague Old Town by Nikolaus '
			'Straus, 1596.'
		),
		categories=('16th-century books', 'History of Bohemia', 'Václav Hájek z Libočan'),
		author_override='Václav Hájek z Libočan (1499–1553), trans. Johann Sandel',
		date_override='1596',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=10,
		stem='Nicolaus Copernicus - Astronomia Instaurata (De revolutionibus orbium coelestium 3rd edition edited by Nicolaus Mulerius, Amsterdam Willem Blaeu 1617 title page, Polona SD XVII.3.4830)',
		description_en=(
			'Title page of the third printed edition of Nicolaus Copernicus\'s (1473–1543) heliocentric treatise '
			'"Nicolai Copernici Torinensis Astronomia instaurata, libris sex comprehensa, qui De revolutionibus '
			'orbium coelestium inscribuntur", edited with commentary by Nicolaus Mulerius (1564–1630) and printed '
			'in Amsterdam by Willem Janszoon Blaeu, 1617.'
		),
		categories=('De revolutionibus', 'Nicolaus Copernicus', '17th-century books', 'Books about astronomy'),
		author_override='Nicolaus Copernicus (1473–1543); editor Nicolaus Mulerius (1564–1630)',
		date_override='1617',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=13,
		stem='Jan Mikolaj Rudomina Dusiacki - Illustriora theoremata et problemata mathematica (Vilnius Academy 1633 optics, geometry and astronomy thesis title page, Polona SD XVII.4.6451)',
		description_en=(
			'Title page of the 1633 Vilnius Academy scientific disputation "Illustriora theoremata et problemata '
			'mathematica ex opticis, geometria, astronomia, sphaera elementari computo ecclesiastico in alma '
			'Academia Vilnensi Societatis Jesu", defended by Jan Mikołaj Rudomina Dusiacki (1615–1651), printed '
			'Typis Academicis in Vilnius, 1633.'
		),
		categories=('17th-century books', 'Books about mathematics', 'Books about astronomy', 'Vilnius University'),
		author_override='Jan Mikołaj Rudomina Dusiacki (1615–1651)',
		date_override='1633',
	),
	CuratedBatch41Item(
		seq=14,
		stem='Jan Czyrnek - Quaestio Mathematica ex Geometria Practica (Krakow Jagiellonian University 1649 geometry treatise title page, Polona BJ St. Dr. 593065 I)',
		description_en=(
			'Title page of Kraków Academy mathematical treatise "Quaestio Mathematica, ex Geometria Practica de '
			'Magnitudinum dimensionibus" by Jan Czyrnek (17th century), printed in Kraków by Franciszek Cezary, '
			'1649; preserved in the Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Books about mathematics', 'Biblioteka Jagiellońska'),
		author_override='Jan Czyrnek (17th-century Kraków mathematician)',
		date_override='1649',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=17,
		stem='Olaus Magnus (attributed) - Scandinavia (1567 Basel Henricpetrina Renaissance woodcut map of Northern Europe and the Baltic Sea, Polona ZZK 10 751)',
		description_en=(
			'16th-century Renaissance woodcut map of Scandinavia, the Baltic Sea, and the North Atlantic attributed '
			'to Olaus Magnus (1490–1557), printed in Basel by Officina Henricpetrina, 1567.'
		),
		categories=('Old maps of Scandinavia', 'Olaus Magnus'),
		author_override='Attributed to Olaus Magnus (1490–1557); Basel, Officina Henricpetrina',
		date_override='1567',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=18,
		stem='Gerardus Mercator (Hondius and Janssonius edition) - Polonia (Hand-colored 17th-century Dutch map of Poland and Lithuania), Amsterdam 1636 map (Polona ZZK 54 778 A)',
		description_en=(
			'Hand-colored 1636 Amsterdam atlas map "Polonia" after Gerardus Mercator (1512–1594), published by '
			'Henricus Hondius and Johannes Janssonius, depicting Poland, Pomerania, Silesia, Prussia, and western '
			'Lithuania.'
		),
		categories=('Old maps of Poland', 'Maps by Gerardus Mercator'),
		author_override='Gerardus Mercator (1512–1594); published by Henricus Hondius & Johannes Janssonius',
		date_override='1636',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=19,
		stem='Pieter Schenk - Lombardia inter Carolum Austriacum Philippumque Andegavensem disputata (Large-format War of Spanish Succession map of Northern Italy), Amsterdam 1710 map (Polona ZZK 2 163)',
		description_en=(
			'Large-scale hand-colored Baroque campaign map "Lombardia inter Carolum Austriacum Philippumque '
			'Andegavensem disputata capto Gallor. generali Villeroy" depicting Northern Italy and Lombardy during '
			'the War of the Spanish Succession, engraved and published in Amsterdam by Pieter Schenk (1660–1711), '
			'1710.'
		),
		categories=('Old maps of Lombardy', 'Old maps of Italy', 'Pieter Schenk'),
		author_override='Pieter Schenk the Elder (1660–1711)',
		date_override='1710',
	),
	CuratedBatch41Item(
		seq=20,
		stem='Johann Baptist Homann - Imperium Turcicum in Europa, Asia et Africa (Hand-colored Baroque map of the Ottoman Empire), Nuremberg ca. 1715 map (Polona ZZK 9 274)',
		description_en=(
			'Hand-colored Baroque copperplate map "Imperium Turcicum : in Europa, Asia et Africa Regiones '
			'Proprias, Tributarias, Clientelaresque sicut et omnes ejusdem Beglirbegatus seu Praefecturas '
			'Generales exhibens", published in Nuremberg by Johann Baptist Homann (1664–1724), ca. 1715.'
		),
		categories=('Old maps of the Ottoman Empire', 'Maps by Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='ca. 1715',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=22,
		stem='Thomas Kitchin - A new and accurate map of the whole Russian Empire in Europe and Asia, London 1764 hand-colored map (Polona ZZK 21 238)',
		description_en=(
			'18th-century British engraved map "A new and accurate map of the whole Russian Empire, as contained '
			'both in Europe and Asia : drawn from authentic Journals, Surveys, and most approved modern maps '
			'regulated by astronomical observations" by Royal Hydrographer Thomas Kitchin (1719–1784), London, 1764.'
		),
		categories=('Old maps of Russia', 'Thomas Kitchin'),
		author_override='Thomas Kitchin (1719–1784)',
		date_override='1764',
	),
	CuratedBatch41Item(
		seq=23,
		stem='Captain James Cook Third Voyage - Chart of the NW Coast of America and NE Coast of Asia explored in 1778 and 1779 (Alaska, Bering Strait and Kamchatka), London 1784 map (Polona ZZK 848)',
		description_en=(
			'Official engraved hydrographic chart "Chart of the NW Coast of America and NE Coast of Asia, explored '
			'in the Years 1778 & 1779" from Captain James Cook\'s Third Voyage (prepared by Lt. Henry Roberts and '
			'engraved for the Admiralty edition published by G. Nicol & T. Cadell), depicting Alaska, the Aleutian '
			'Islands, the Bering Strait, and Kamchatka, London, 1784.'
		),
		categories=('Old maps of Alaska', 'Old maps of the Pacific Ocean', 'James Cook'),
		author_override='Captain James Cook (1728–1779) expedition / Henry Roberts (1757–1796)',
		date_override='1784',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=24,
		stem='Rigobert Bonne - Orbis Vetus (Classical map of the Ancient World from the Atlantic to India), Venice Paolo Santini 1788 map (Polona ZZK 8 795)',
		description_en=(
			'Late 18th-century historical map of the ancient Mediterranean, Europe, North Africa, and Asia ("Orbis '
			'Vetus / a R.to Bona") by French Royal Hydrographer Rigobert Bonne (1727–1795), published in Venice by '
			'Paolo Santini, 1788.'
		),
		categories=('Old maps of the world', 'Rigobert Bonne'),
		author_override='Rigobert Bonne (1727–1795)',
		date_override='1788',
	),
	CuratedBatch41Item(
		seq=25,
		stem='Laurie and Whittle - A new map of Turkey in Europe divided into all its provinces (Balkans, Greece, Aegean and Black Sea), London 1794 map (Polona ZZK 22 861)',
		description_en=(
			'Large-format British copperplate map "A new map of Turkey in Europe divided into all its provinces, '
			'with the adjacent countries in Europe and Asia : drawn chiefly from the maps published by the Imperial '
			'Academy of St. Petersburg", published in London by Laurie & Whittle, 1794.'
		),
		categories=('Old maps of the Ottoman Empire', 'Old maps of the Balkans', 'Old maps of Greece'),
		author_override='Laurie & Whittle (London, publishers)',
		date_override='1794',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=26,
		stem='Konrad Mannert - America nach der zweyten Ausgabe von Arrowsmiths Weltcharte (Large-format German map of the Americas), Nuremberg 1796 map (Polona ZZK 9 126)',
		description_en=(
			'Large-format German globular-projection map of North and South America "America nach der zweyten '
			'Ausgabe von Arrowsmiths Weltcharte und dessen Globular Projection", compiled by German historian and '
			'geographer Konrad Mannert (1756–1834) and published in Nuremberg by Adam Gottlieb Schneider & Weigel, '
			'1796.'
		),
		categories=('Old maps of the Americas', 'Konrad Mannert'),
		author_override='Konrad Mannert (1756–1834)',
		date_override='1796',
	),
	CuratedBatch41Item(
		seq=27,
		stem='Salomon Boulton - Africa with all its states, kingdoms, republics, regions and islands (South half after d Anville with Cape of Good Hope and Madagascar), London Laurie and Whittle 1800 map (Polona ZZK 6 221)',
		description_en=(
			'Large-scale hand-colored British map (southern half sheet) "Africa, with all its states, kingdoms, '
			'republics, regions, islands, &c. improved and enlarged from d\'Anville\'s map" by Salomon Boulton, '
			'showing Central and Southern Africa, Madagascar, and the Indian Ocean, published in London by Laurie '
			'& Whittle, 1800.'
		),
		categories=('Old maps of Africa',),
		author_override='Salomon Boulton (fl. 1787–1800), published by Laurie & Whittle',
		date_override='1800',
		allow_anonymous_override=True,
	),
	CuratedBatch41Item(
		seq=28,
		stem='Franz Ludwig Gussefeld - Charte das Russische Reich und die von den Tatarn bewohnte Lander in Europa und Asia, Nuremberg Homann Heirs 1807 map (Polona ZZK 28 518)',
		description_en=(
			'Hand-colored early 19th-century German map "Charte das Russische Reich und die von den Tatarn '
			'bewohnte Länder in Europa und Asia enthaltend" by cartographer Franz Ludwig Güssefeld (1744–1807), '
			'published in Nuremberg by Homann Heirs (Homannsche Erben), 1807.'
		),
		categories=('Old maps of Russia', 'Franz Ludwig Güssefeld'),
		author_override='Franz Ludwig Güssefeld (1744–1807)',
		date_override='1807',
	),
	CuratedBatch41Item(
		seq=29,
		stem='Ferdinand Ries - Polonaise de l opera Tancred de Rossini Op. 104 No. 1, Warsaw 1823 piano score title page (Polona BJ Muz. 1164 III)',
		description_en=(
			'Early 19th-century Warsaw engraved sheet-music title page for German composer Ferdinand Ries\'s '
			'(1784–1838) "Polonaise de l\'opéra Tancred, de Rossini, arrangé pour le piano-forte, Oeuv. 104 No. 1", '
			'published by F. Klukowski in Warsaw, 1823; Jagiellonian Library copy.'
		),
		categories=('Sheet music', 'Ferdinand Ries', 'Gioachino Rossini', 'Biblioteka Jagiellońska'),
		author_override='Ferdinand Ries (1784–1838)',
		date_override='1823',
	),
	CuratedBatch41Item(
		seq=30,
		stem='Gioachino Rossini - Les soirees musicales (Collection of eight Italian ariettes and four duets), Mainz and Antwerp Schott 1834 first-edition title page (Polona Mus.III.127.218 Cim.)',
		description_en=(
			'First-edition Schott title page of Gioachino Rossini\'s (1792–1868) celebrated vocal collection "Les '
			'soirées musicales : Collection de huit Ariettes et quatre Duos italiens avec accompagnement de Piano", '
			'published in Mainz & Antwerp by B. Schott\'s Söhne, 1834.'
		),
		categories=('Sheet music', 'Gioachino Rossini'),
		author_override='Gioachino Rossini (1792–1868)',
		date_override='1834',
	),
	CuratedBatch41Item(
		seq=34,
		stem='Edward Wolff - Hommage a Chopin reverie nocturne Op. 169, Mainz 1854 piano score title page (Polona Mus.III.128.814 Cim.)',
		description_en=(
			'Ornamental 1854 Schott title page for Polish Romantic pianist and composer Edward Wolff\'s (1816–1880) '
			'"Hommage à Chopin : rêverie nocturne pour piano, Op. 169", published in Mainz by B. Schott\'s Söhne, '
			'1854.'
		),
		categories=('Sheet music', 'Sheet music of Frédéric Chopin'),
		author_override='Edward Wolff (1816–1880)',
		date_override='1854',
	),
	CuratedBatch41Item(
		seq=35,
		stem='Franz Liszt after Frederic Chopin - 6 Chants polonais Op. 74, Berlin Schlesinger 1860 first-edition piano transcription title page (Polona Mus.III.69.287 Cim)',
		description_en=(
			'First-edition title page of Franz Liszt\'s (1811–1886) celebrated solo piano transcription "6 Chants '
			'polonais : Op. 74 de Fr. Chopin" (dedicated to Princess Marie of Hohenlohe), published in Berlin by '
			'A. M. Schlesinger, 1860.'
		),
		categories=('Sheet music', 'Sheet music of Frédéric Chopin', 'Franz Liszt'),
		author_override='Franz Liszt (1811–1886) after Frédéric Chopin (1810–1849)',
		date_override='1860',
	),
	CuratedBatch41Item(
		seq=36,
		stem='Ignacy Feliks Dobrzynski - Marsz zalobny na smierc Fryderyka Chopina (Funeral March on the Death of Chopin with portrait vignette), Warsaw 1861 score title page (Polona Mus.III.102.041 Cim)',
		description_en=(
			'Illustrated Warsaw sheet-music title page featuring a lithographed portrait vignette of Frédéric Chopin '
			'for Polish composer Ignacy Feliks Dobrzyński\'s (1807–1867) "Marsz żałobny na śmierć Fryderyka '
			'Chopina", published by J. Kaufmann i Spółka, Warsaw, 1861.'
		),
		categories=('Sheet music', 'Sheet music of Frédéric Chopin', 'Ignacy Feliks Dobrzyński'),
		author_override='Ignacy Feliks Dobrzyński (1807–1867)',
		date_override='1861',
	),
	CuratedBatch41Item(
		seq=38,
		stem='Joseph Ascher after Gaetano Donizetti - La favorite morceau de concert Op. 74, Mainz Schott ca. 1870 illustrated piano score title page (Polona Mus.III.97.117)',
		description_en=(
			'Lithographed Romantic title page depicting a Gothic abbey courtyard for Dutch-born composer Joseph '
			'Ascher\'s (1829–1869) concert paraphrase "La favorite : de Donizetti : morceau de concert pour piano, '
			'Op. 74", published in Mainz by B. Schott\'s Söhne, ca. 1870.'
		),
		categories=('Sheet music', 'Gaetano Donizetti'),
		author_override='Joseph Ascher (1829–1869) after Gaetano Donizetti (1797–1848)',
		date_override='ca. 1870',
	),
	CuratedBatch41Item(
		seq=40,
		stem='Henri Vieuxtemps after Stanislaw Moniuszko - Halka scene et romance pour violon et piano, Berlin and Posen ca. 1880 score title page (Polona Mus.III.115.625)',
		description_en=(
			'Ornamental title page of Belgian virtuoso violinist Henri Vieuxtemps\'s (1820–1881) concert '
			'transcription "Halka : scène et romance de l\'opéra de Moniuszko pour violon et piano", published in '
			'Berlin and Posen by Ed. Bote & G. Bock, ca. 1880.'
		),
		categories=('Sheet music', 'Henri Vieuxtemps', 'Halka'),
		author_override='Henri Vieuxtemps (1820–1881) after Stanisław Moniuszko (1819–1872)',
		date_override='ca. 1880',
	),
	CuratedBatch41Item(
		seq=42,
		stem='Pyotr Ilyich Tchaikovsky - Cherevichki (Le caprice d Oksane), Moscow 1885 first-edition chromolithographed vocal score cover (Polona Mus.II.21.850)',
		description_en=(
			'First-edition Russian-folk chromolithographed vocal score cover of Pyotr Ilyich Tchaikovsky\'s '
			'(1840–1893) comic-fantastic opera "Cherevichki" ("Черевички" / "Le caprice d\'Oksane", after Nikolai '
			'Gogol\'s "Christmas Eve"), published in Moscow by P. Jurgenson, 1885.'
		),
		categories=('Sheet music', 'Cherevichki (opera)', 'Pyotr Ilyich Tchaikovsky'),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893)',
		date_override='1885',
	),
	CuratedBatch41Item(
		seq=44,
		stem='Pyotr Ilyich Tchaikovsky - 12 Morceaux pour le piano Op. 40, Paris Mackar and Noel ca. 1890 illustrated score cover (Polona Mus.III.120.743)',
		description_en=(
			'Bilingual Russian-French illustrated sheet-music cover for Pyotr Ilyich Tchaikovsky\'s (1840–1893) '
			'"12 Morceaux pour le piano : difficulté moyenne, Op. 40", published in Paris by Mackar & Noël, ca. '
			'1890.'
		),
		categories=('Sheet music', 'Pyotr Ilyich Tchaikovsky'),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893)',
		date_override='ca. 1890',
	),
	CuratedBatch41Item(
		seq=45,
		stem='Pyotr Ilyich Tchaikovsky - The Seasons (Vremena goda, Op. 37bis No. 2 February Maslenitsa), Moscow and Leipzig 1891 illustrated score cover (Polona Mus.III.149.872)',
		description_en=(
			'Floral chromolithographed sheet-music title page for Pyotr Ilyich Tchaikovsky\'s (1840–1893) piano '
			'cycle "The Seasons" ("Времена года" / "Les Saisons", Op. 37bis, No. 2: "February – Maslenitsa"), '
			'published in Moscow and Leipzig by P. Jurgenson, 1891.'
		),
		categories=('Sheet music', 'The Seasons (Tchaikovsky)', 'Pyotr Ilyich Tchaikovsky'),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893)',
		date_override='1891',
	),
	CuratedBatch41Item(
		seq=46,
		stem='Camille Saint-Saens - Samson et Dalila (Opera en 3 actes piano solo reduction), Moscow Gutheil ca. 1895 illustrated score cover (Polona Mus.III.91.827)',
		description_en=(
			'Architectural lithographed title page (Lith. W. Grosse) of the solo piano score reduction of Camille '
			'Saint-Saëns\'s (1835–1921) opera "Samson et Dalila" ("Самсон и Далила", Op. 47), published in Moscow '
			'by A. Gutheil, ca. 1895.'
		),
		categories=('Sheet music', 'Samson et Dalila (opera)', 'Camille Saint-Saëns'),
		author_override='Camille Saint-Saëns (1835–1921)',
		date_override='ca. 1895',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 41 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 41 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 41 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH41_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH41_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH41_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH41_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 41,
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
			f'UPLOADED [{order:02d}/{len(BATCH41_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 41,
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
		print(f'BATCH 41 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

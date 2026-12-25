'''Download full-resolution IIIF scans and upload Polona.pl Batch 91 (34 verified 1483-1883
masterpieces — 23 December 1497 Venice Ibn Zuhr/Avenzoar Liber Teisir & Averroes Colliget
medical incunabulum, 1483 St. Antoninus, 1497-1498 Antonio Guainerio, 20 December 1493
Ptolemy Quadripartitum/Tetrabiblos, 1486 Venice & 1488 Nuremberg Anton Koberger
hand-illuminated Codex Iustinianus Roman Law incunabula with Emperor Justinian miniature,
1516-1518 Kraków Hieronymus Emser, 1597 Piotr Skarga Synod brzeski Union of Brest first
edition, 1549 Mikołaj Rej Kupiec, 1584-1590 Abraham Ortelius Aegean & Thrace maps, 1662
167 MP Joan Blaeu Dnieper River map, 1665-1679 Nicolas & Guillaume Sanson Poland & Lapland
maps, 1759 143 MP Bartolomeo Francesco Rastrelli St. Petersburg Winter Palace elevation
engraving, 105 MP Pierre-François Tardieu Pont du Gard, Endler/Sorrieu/Jacottet prints,
verso-verified Giorgio Sommer Capri Faraglioni & Konrad Brandel portraits (Kajetan
Kraszewski, Jan Królikowski), 68 MP Félix Bonfils Mount Tabor, Benjamin Godard Chopin Op. 66,
1880 Breitkopf & Härtel first critical complete edition of Chopin, and 1836-1849 Sigismond
Thalberg first editions: pushing our archive past 2,300 to 2,314 live files) to Wikimedia
Commons.

Saves deterministic upload receipts to `batch91_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch91_discovery/meta.json')
FULL_DIR = Path('downloads/batch91_full')
RECEIPTS_PATH = Path('batch91_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Ibn Zuhr, Abd al-Malik ibn Abi l-Ala (1091-1162) Autor': 1162,
	'Pierozzi, Antonin (św. ; 1389-1459) Autor': 1459,
	'Emser, Hieronymus (1477-1527)': 1527,
	'Skarga, Piotr (1536-1612)': 1612,
	'Rej, Mikołaj (1505-1569)': 1569,
	'Sanson, Guillaume (1633-1703)': 1703,
	'Blaeu, Joan (1596-1673) Autor Wydawca': 1673,
	'Ortelius, Abraham (1527-1598)': 1598,
	'Sanson, Nicolas (1600-1667) Autor Wydawca': 1667,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Endler, Friedrich Gottlob (1763-1822)': 1822,
	'Rastrelli, Bartolomeo Francesco (ca 1700-1771)': 1771,
	'Sorrieu, Frédéric (1807-1887) Rytownik': 1887,
	'Jacottet, Louis-Julien (1806-1880). Rytownik': 1880,
	'Tardieu, Pierre François (1711-1771) Rytownik': 1771,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Sommer, Giorgio (1834-1914)': 1914,
	'Brandel, Konrad (1838-1920)': 1920,
	'Bonfils, Félix (1831-1885)': 1885,
	'Thalberg, Sigismond (1812-1871)': 1871,
	'Chopin, Fryderyk (1810-1849)': 1849,
	'Godard, Benjamin (1849-1895)': 1895,
}


@dataclass(frozen=True)
class CuratedBatch91Item:
	'''Curated upload specification for one Polona Batch 91 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH91_ITEMS: tuple[CuratedBatch91Item, ...] = (
	CuratedBatch91Item(
		seq=2,
		stem='Ibn Zuhr Avenzoar and Averroes - Abhumeron Abynzoar Liber Teisir and Colliget medical incunabulum (Venice Otinus de Luna 23 December 1497 title page, Polona SD Inc.F.1259)',
		description_en=(
			'23 December 1497 Venetian medical incunabulum title page ("Abhumeron Abynzoar / '
			'Colliget Auerroys", printed by Otinus de Luna) combining Andalusian physician Ibn Zuhr\'s '
			'(Avenzoar, 1091–1162) "Kitab al-Taysir" ("Liber Teisir") and Ibn Rushd\'s (Averroes, '
			'1126–1198) "Colliget"; National Library of Poland.'
		),
		categories=('1497 books', 'Incunabula', 'Avenzoar', 'Averroes', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=3,
		stem='Saint Antoninus of Florence - Confessionale Defecerunt illuminated initial incunabulum (Memmingen Albert Kunne 1483 leaf, Polona SD Inc.Qu.228)',
		description_en=(
			'1483 Memmingen rubricated incunabulum opening folio with red-and-blue painted initial '
			'D (printed by Albert Kunne) of Saint Antoninus of Florence\'s (1389–1459) "Confessionale: '
			'Defecerunt" together with John Chrysostom and Henry of Langenstein; National Library '
			'of Poland.'
		),
		categories=('1483 books', 'Incunabula', 'Saint Antoninus of Florence', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=4,
		stem='Hieronymus Emser - Opuscula Hieronimi Emser ducalis secretarii (Krakow Jan Haller 1516-1518 title page, Polona BJ St. Dr. Cim. 4140)',
		description_en=(
			'1516–1518 Kraków Renaissance title page (printed by Jan Haller) of German Catholic '
			'theologian and Martin Luther antagonist Hieronymus Emser\'s (1477–1527) "Opuscula", '
			'including letters and epitaph for Filippo Beroaldo; 24.6-megapixel scan from the '
			'Jagiellonian Library.'
		),
		categories=('1518 books', 'Hieronymus Emser', '16th-century books from Poland', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch91Item(
		seq=5,
		stem='Antonio Guainerio - Opera medica rubricated Venetian medical incunabulum (Venice Bonetus Locatellus for Octavianus Scotus 1497-1498 opening leaf, Polona SD Inc.F.1737)',
		description_en=(
			'14 February 1497/98 Venetian rubricated medical incunabulum opening leaf (printed by '
			'Bonetus Locatellus for Octavianus Scotus) of Italian physician Antonio Guainerio\'s '
			'(d. ca. 1445) "Opera medica"; National Library of Poland.'
		),
		categories=('1497 books', 'Incunabula', 'History of medicine', 'National Library of Poland'),
		author_override='Antonio Guainerio (d. ca. 1445); printed by Bonetus Locatellus for Octavianus Scotus',
		allow_anonymous_override=True,
	),
	CuratedBatch91Item(
		seq=6,
		stem='Claudius Ptolemy - Quadripartitum Tetrabiblos with Octavianus Scotus woodcut device (Venice Bonetus Locatellus 20 December 1493 incunabulum title page, Polona SD Inc.F.1112)',
		description_en=(
			'20 December 1493 Venetian incunabulum title page with red-and-black woodcut printer\'s '
			'device of Octavianus Scotus (printed by Bonetus Locatellus) for Claudius Ptolemy\'s '
			'"Quadripartitum" ("Tetrabiblos") with treatises by Al-Battani, Al-Razi, Masha\'allah, '
			'and Sahl ibn Bishr; National Library of Poland.'
		),
		categories=('1493 books', 'Incunabula', 'Ptolemy', 'National Library of Poland'),
		author_override='Claudius Ptolemy (ca. 100–170 AD); edited by Girolamo Salio; printed by Bonetus Locatellus',
		allow_anonymous_override=True,
	),
	CuratedBatch91Item(
		seq=7,
		stem='Codex Iustinianus with Glossa ordinaria of Accursius hand-illuminated initial Venetian incunabulum (Venice Antonius de Stanchis 25 July 1486 33 MP folio, Polona SD Inc.F.1530)',
		description_en=(
			'25 July 1486 Venetian red-and-black printed Roman Law incunabulum folio with '
			'hand-illuminated gold-and-blue initial I (printed by Antonius de Stanchis) of the '
			'"Codex Iustinianus" (Code of Justinian) with the "Glossa ordinaria" of Franciscus '
			'Accursius; 33.0-megapixel scan from the National Library of Poland.'
		),
		categories=('1486 books', 'Incunabula', 'Codex Iustinianeus', 'Corpus Iuris Civilis', 'National Library of Poland'),
		author_override='Emperor Justinian I; gloss by Accursius (ca. 1182–1263); printed by Antonius de Stanchis',
		allow_anonymous_override=True,
	),
	CuratedBatch91Item(
		seq=8,
		stem='Codex Iustinianus with Glossa ordinaria of Accursius illuminated Emperor Justinian miniature (Nuremberg Anton Koberger 30 January 1488 incunabulum folio I, Polona SD Inc.F.1744)',
		description_en=(
			'30 January 1488 Nuremberg red-and-black printed Roman Law incunabulum Folio I with '
			'full-color hand-illuminated miniature of Emperor Justinian I enthroned with jurists '
			'(printed by Anton Koberger) of the "Codex Iustinianus" (Code of Justinian) with '
			'Accursius\'s "Glossa ordinaria"; National Library of Poland.'
		),
		categories=('1488 books', 'Incunabula', 'Codex Iustinianeus', 'Corpus Iuris Civilis', 'National Library of Poland'),
		author_override='Emperor Justinian I; gloss by Accursius (ca. 1182–1263); printed by Anton Koberger (ca. 1440–1513)',
		allow_anonymous_override=True,
	),
	CuratedBatch91Item(
		seq=9,
		stem='Piotr Skarga - Synod brzeski Union of Brest first edition with Jesuit IHS emblem (Krakow Andrzej Piotrkowczyk 1597 title page, Polona mf. B17)',
		description_en=(
			'1597 Kraków first edition lace-bordered title page with Jesuit IHS emblem (printed by '
			'Andrzej Piotrkowczyk) of Piotr Skarga\'s (1536–1612) account and defense of the 1596 '
			'Union of Brest, "Synod brzeski"; National Library of Poland.'
		),
		categories=('1597 books', 'Piotr Skarga', 'Union of Brest', '16th-century books from Poland', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=10,
		stem='Mikolaj Rej - Kupiec To jest ksztalt a podobienstwo Sadu Bozego ostatecznego (Konigsberg Jan Seklucjan 1549 Polish Renaissance leaf, Polona BJ St. Dr. Cim. 563)',
		description_en=(
			'1549 Königsberg (Królewiec) surviving first edition Polish verse leaf (printed for '
			'Jan Seklucjan) of Mikołaj Rej\'s (1505–1569) Reformation morality drama "Kupiec"; '
			'Jagiellonian Library.'
		),
		categories=('1549 books', 'Mikołaj Rej', '16th-century books from Poland', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch91Item(
		seq=13,
		stem='Guillaume Sanson after Anders Bure and Isaac Massa - Partie occidentale de la Lapponie suedoise 166 MP map of Lapland (Paris Pierre Mariette 1667, Polona ZZK 12 177)',
		description_en=(
			'1667 Paris copperplate map "Partie occidentale de la Lapponie suédoise" by Guillaume '
			'Sanson (1633–1703) after Anders Bure and Isaac Massa, published by Pierre Mariette; '
			'165.5-megapixel scan from the National Library of Poland.'
		),
		categories=('1667 maps', 'Old maps of Sápmi', 'Old maps of Sweden', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=15,
		stem='Joan Blaeu - Tractus Borysthenis vulgo Dniepr et Niepr dicti Cherkasy to Black Sea 167 MP map of the Dnieper River Ukraine (Amsterdam 1662, Polona ZZK 6 588)',
		description_en=(
			'1662 Amsterdam copperplate map "Tractus Borysthenis, vulgo Dniepr et Niepr dicti: '
			'a civitate Czyrkassi ad ostia et Ilmien lacum" by Joan Blaeu (1596–1673), detailing '
			'the lower Dnieper River rapids, Zaporizhzhia, and Black Sea estuary in Ukraine; '
			'167.3-megapixel scan from the National Library of Poland.'
		),
		categories=('1662 maps', 'Maps by Willem and Johannes Blaeu', 'Old maps of Ukraine', 'Dnieper (river)', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=16,
		stem='Abraham Ortelius - Thraciae Veteris Typus 138 MP Renaissance map of ancient Thrace (Antwerp Officina Plantiniana 1590, Polona ZZK 14 587)',
		description_en=(
			'1590 Antwerp Renaissance copperplate historical map "Thraciae Veteris Typus" by '
			'Abraham Ortelius (1527–1598), printed at the Officina Plantiniana, depicting ancient '
			'Thrace, the Bosphorus, Hellespont, and northern Aegean; 138.1-megapixel scan from the '
			'National Library of Poland.'
		),
		categories=('1590 maps', 'Maps by Abraham Ortelius', 'Old maps of Thrace', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=17,
		stem='Abraham Ortelius - Insularum Aliquot Aegaei Maris Antiqua Descriptio Cyprus and Aegean Islands 136 MP Renaissance map (Antwerp Plantin 1584, Polona ZZK 14 589)',
		description_en=(
			'1584 Antwerp Renaissance copperplate map sheet "Insularum Aliquot Aegaei Maris Antiqua '
			'Descriptio" by Abraham Ortelius (1527–1598, published by Christophe Plantin), '
			'featuring historical maps of Cyprus, Lesbos, Chios, Rhodes, Lemnos, Euboea, Samos, '
			'Icaria, and Kos; 136.3-megapixel scan from the National Library of Poland.'
		),
		categories=('1584 maps', 'Maps by Abraham Ortelius', 'Old maps of Cyprus', 'Old maps of the Aegean Sea', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=18,
		stem='Nicolas Sanson engraved by Jean Somer - Estats de la Couronne de Pologne 157 MP map of Poland Lithuania and Ukraine (Paris 1665, Polona ZZK 54 774 A)',
		description_en=(
			'1665 Paris copperplate map "Estats de la Couronne de Pologne" by French royal '
			'geographer Nicolas Sanson (1600–1667), engraved by Jean Somer, detailing Poland, '
			'Prussia, Lithuania, Volhynia, Podolia, and Ukraine; 157.2-megapixel scan from the '
			'National Library of Poland.'
		),
		categories=('1665 maps', 'Maps by Nicolas Sanson', 'Old maps of Poland', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=19,
		stem='Nicolas and Guillaume Sanson - Estats de la Couronne de Pologne 165 MP hand-colored Baroque map (Paris 1679, Polona ZZK 16 150)',
		description_en=(
			'1679 Paris richly hand-colored Baroque copperplate map "Estats de la Couronne de '
			'Pologne" by Nicolas Sanson (1600–1667) and Guillaume Sanson (1633–1703), engraved by '
			'Jean Somer; 165.3-megapixel scan from the National Library of Poland.'
		),
		categories=('1679 maps', 'Maps by Nicolas Sanson', 'Old maps of Poland', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=20,
		stem='Schloss Waldstein 1 July 1842 Romantic pencil landscape drawing of Valdstejn Castle Bohemia 42 MP (1842, Polona R.20251-II)',
		description_en=(
			'1 July 1842 Romantic pencil landscape drawing "Schloss Waldstein" depicting hilltop '
			'Valdštejn Castle in Bohemia above woodland and village cottages; 41.7-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('1842 drawings', 'Castle Valdštejn', 'National Library of Poland'),
		use_artwork_template=True,
		allow_anonymous_override=True,
	),
	CuratedBatch91Item(
		seq=21,
		stem='Friedrich Gottlob Endler - Schloss Greiffenstein Gryf Castle Lower Silesia 50 MP copperplate engraving (ante 1822, Polona G.8837-I)',
		description_en=(
			'Pre-1822 Silesian copperplate vignette engraving "Schloss Greiffenstein" (Gryf Castle '
			'in Proszówka, Lower Silesia) by Breslau printmaker Friedrich Gottlob Endler '
			'(1763–1822); 50.0-megapixel scan from the National Library of Poland.'
		),
		categories=('Gryf Castle', '19th-century engravings', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch91Item(
		seq=22,
		stem='Das Schloss Brostau Brzostow manor castle near Glogow hand-tinted architectural drawing (ca. 1675-1725, Polona R.4602)',
		description_en=(
			'Ca. 1675–1725 hand-tinted ink and watercolor architectural drawing "Daß Schloß Brostau" '
			'(Brzostów manor in Głogów, Lower Silesia) signed with monogram CFS; National Library of Poland.'
		),
		categories=('17th-century drawings', 'Głogów', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Monogrammist CFS (fl. ca. 1675–1725)',
		allow_anonymous_override=True,
	),
	CuratedBatch91Item(
		seq=23,
		stem='Bartolomeo Francesco Rastrelli - Portion de la decoration de la Grande Salle du nouveau Palais d Hiver St. Petersburg Winter Palace 143 MP elevation (1759, Polona R.5287)',
		description_en=(
			'1759 Baroque architectural interior elevation "Portion de la décoration de la Grande '
			'Salle du nouveau Palais d\'Hiver" by Imperial Russian court architect Bartolomeo '
			'Francesco Rastrelli (ca. 1700–1771), depicting the Rococo wall decoration of the '
			'Winter Palace in Saint Petersburg; 143.3-megapixel scan from the National Library of Poland.'
		),
		categories=('Francesco Bartolomeo Rastrelli', 'Winter Palace', '18th-century architectural drawings', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch91Item(
		seq=24,
		stem='Frederic Sorrieu - Le Pont au Change and Conciergerie on the Seine in Paris 32 MP lithograph (Paris ca. 1840, Polona G.4446-I)',
		description_en=(
			'Ca. 1840 Parisian architectural lithograph "Le Pont au Change" ("Paris Daguerreotype '
			'N° 2") by French printmaker Frédéric Sorrieu (1807–1887), depicting the Pont au Change, '
			'Tour de l\'Horloge, and Conciergerie along the Seine; 31.8-megapixel scan from the '
			'National Library of Poland.'
		),
		categories=('Frédéric Sorrieu', 'Pont au Change in art', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch91Item(
		seq=25,
		stem='Louis-Julien Jacottet - Chateau de Montigny French architectural lithograph 67 MP (Paris 1828-1830, Polona G.61252-III)',
		description_en=(
			'1828–1830 French architectural lithograph "Château de Montigny" by Louis-Julien '
			'Jacottet (1806–1880); 67.2-megapixel scan from the National Library of Poland.'
		),
		categories=('Louis-Julien Jacottet', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch91Item(
		seq=26,
		stem='Pierre-Francois Tardieu - Vue occidentale du Pont du Gard Roman aqueduct panoramic engraving 105 MP (Paris ante 1771, Polona G.32078)',
		description_en=(
			'Pre-1771 wide panoramic copperplate engraving "Vue occidentale du Pont du Gard" '
			'depicting the three-tiered Roman aqueduct bridge over the Gardon river, engraved by '
			'Pierre-François Tardieu (1711–1771); 105.0-megapixel scan from the National Library '
			'of Poland.'
		),
		categories=('Pierre François Tardieu', 'Pont du Gard', '18th-century engravings', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch91Item(
		seq=29,
		stem='Ignacy Krieger - Studio carte-de-visite portrait of a gentleman from the Dobrowolski circle (Krakow ante 8 May 1873 albumen print, Polona F.99784)',
		description_en=(
			'Pre-8 May 1873 Kraków full-length studio carte-de-visite albumen portrait of an '
			'unidentified gentleman from the Dobrowolski circle by Ignacy Krieger (1820–1889); '
			'verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', '1870s portrait photographs of men', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=30,
		stem='Giorgio Sommer - I Faraglioni Capri sea stacks albumen photograph (Naples ca. 1865, Polona F.80793)',
		description_en=(
			'Ca. 1865 albumen photograph No. 2274 "I. Faraglioni (Capri)" by German-Italian '
			'photographer Giorgio Sommer (1834–1914, Naples), showing the iconic coastal sea stacks '
			'of Capri; verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Giorgio Sommer', 'Faraglioni (Capri)', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=31,
		stem='Konrad Brandel - Studio portrait of Polish writer and astronomer Kajetan Kraszewski (Warsaw 1882 albumen carte-de-visite, Polona Kraszewscy 46)',
		description_en=(
			'1882 Warsaw studio albumen carte-de-visite portrait of Polish writer, composer, and '
			'amateur astronomer Kajetan Kraszewski (1827–1896, brother of Józef Ignacy Kraszewski) '
			'by Konrad Brandel (1838–1920, Nowy Świat 59); verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Konrad Brandel', 'Kajetan Kraszewski', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=32,
		stem='Konrad Brandel - Theatrical studio portrait of Polish actor Jan Krolikowski in historical military costume (Warsaw ca. 1875 albumen print, Polona F.454)',
		description_en=(
			'Ca. 1875 Warsaw studio albumen portrait of Polish tragic stage actor Jan Królikowski '
			'(1820–1886) in historical grenadier costume by Konrad Brandel (1838–1920, Nowy Świat '
			'1249); verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Konrad Brandel', 'Jan Walery Królikowski', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=33,
		stem='Felix Bonfils - Mont Thabor ruine et couvent Mount Tabor Galilee 68 MP albumen print (ca. 1875, Polona F.20359)',
		description_en=(
			'Ca. 1875 panoramic albumen photograph "Mont Thabor, ruine et couvent" by French '
			'photographer Félix Bonfils (1831–1885), depicting the summit ruins and monastery of '
			'Mount Tabor in Galilee; 67.7-megapixel scan from the National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Mount Tabor', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=34,
		stem='Sigismond Thalberg - Deuxieme caprice pour le piano-forte Op. 19 first edition (Vienna Tobias Haslinger 1836 title page, Polona Mus.III.153.823)',
		description_en=(
			'1836 Vienna first edition engraved title page (Tobias Haslinger) of piano virtuoso '
			'Sigismond Thalberg\'s (1812–1871) "Deuxième caprice pour le piano-forte", Op. 19; '
			'26.6-megapixel scan from the National Library of Poland.'
		),
		categories=('Sigismund Thalberg', 'Sheet music from Austria', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=35,
		stem='Sigismond Thalberg after Gioachino Rossini - Fantaisie sur La Cenerentola Op. 57 No. 7 opening score (Leipzig Breitkopf and Hartel 1849, Polona Mus.III.153.826)',
		description_en=(
			'1849 Leipzig first edition opening score page (Breitkopf & Härtel) of Sigismond '
			'Thalberg\'s (1812–1871) "Fantaisie sur l\'opéra La Cenerentola de G. Rossini", Op. 57 '
			'No. 7; National Library of Poland.'
		),
		categories=('Sigismund Thalberg', 'La Cenerentola', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=36,
		stem='Frederic Chopin edited by Karl Klindworth - Oeuvres de Fr. Chopin Tome VI Op. 59-72 (Moscow P. Jurgenson 1873-1876 title page, Polona Mus.III.162.511-6)',
		description_en=(
			'1873–1876 Moscow lithographed title page (P. Jurgenson) of "Oeuvres de Fr. Chopin, '
			'Tome VI (Op. 59–72)", critically edited by German pianist Karl Klindworth (1830–1916); '
			'24.0-megapixel scan from the National Library of Poland.'
		),
		categories=('Sheet music of Frédéric Chopin', 'Karl Klindworth', 'Sheet music from Russia', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=37,
		stem='Benjamin Godard - Chopin Lanterne magique Op. 66 Valse score first edition (Paris L. Grus 1882-1883, Polona BJ Muz. 6104 IV)',
		description_en=(
			'1882–1883 Paris first edition opening piano score page (L. Grus & Cie) of French '
			'Romantic composer Benjamin Godard\'s (1849–1895) homage waltz "Chopin" from "Lanterne '
			'magique", Op. 66 (Part 3, No. 2); Jagiellonian Library.'
		),
		categories=('Benjamin Godard', 'Sheet music from France', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch91Item(
		seq=38,
		stem='Frederic Chopin - Friedrich Chopin Werke Erste kritisch durchgesehene Gesamtausgabe Band XII Concertos full score (Leipzig Breitkopf and Hartel 1880 title page, Polona Mus.III.63.594-12)',
		description_en=(
			'1880 Leipzig first critical complete edition orchestral full-score title page '
			'(Breitkopf & Härtel, "Erste kritisch durchgesehene Gesammtausgabe, Band XII: '
			'Concerte und Concertstücke für das Pianoforte mit Begleitung des Orchesters") of '
			'Frédéric Chopin\'s (1810–1849) works for piano and orchestra; 24.3-megapixel scan from '
			'the National Library of Poland.'
		),
		categories=('Sheet music of Frédéric Chopin', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=39,
		stem='Sigismond Thalberg after Gioachino Rossini - Mi manca la voce from Moise Op. 36 No. 3 portrait title page (Berlin A. M. Schlesinger ca. 1840, Polona Mus.III.145.328)',
		description_en=(
			'Ca. 1840 Berlin lithographed portrait title page (A. M. Schlesinger) of Sigismond '
			'Thalberg\'s (1812–1871) piano transcription "Mi manca la voce" from Gioachino '
			'Rossini\'s "Moïse et Pharaon", Op. 36 No. 3, featuring a vignette portrait of Thalberg; '
			'National Library of Poland.'
		),
		categories=('Sigismund Thalberg', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch91Item(
		seq=40,
		stem='Sigismond Thalberg - La Cadence impromptu en forme d etude Op. 36 illustrated title page (Berlin A. M. Schlesinger 1839-1840, Polona Mus.III.153.818)',
		description_en=(
			'1839–1840 Berlin illustrated lithographed title page (A. M. Schlesinger) of Sigismond '
			'Thalberg\'s (1812–1871) "La Cadence: impromptu en forme d\'étude pour le piano", '
			'Op. 36; 25.8-megapixel scan from the National Library of Poland.'
		),
		categories=('Sigismund Thalberg', 'Sheet music from Germany', 'National Library of Poland'),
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
	'''Download full-resolution Polona Batch 91 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH91_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH91_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH91_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH91_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 91,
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
			f'UPLOADED [{order:02d}/{len(BATCH91_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 91,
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
		print(f'BATCH 91 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 51 (29 museum-grade 1494-1894 incunabula, Renaissance science & political treatises, monumental 137-324 MP world & European maps, Old Master & Polish Master engravings/drawings, and Romantic music scores: including 1494 Venice Mondino dei Luzzi Anatomia incunabulum, 1506 Kraków first edition Michael of Breslau Introductorium astronomiae with astronomer woodcut, 1518 Kraków Piotr Gaszowiec Computus novus, 1613 Kraków Giovanni Botero Relatiae Powszechne with Renaissance map of Spain, 1750 Warsaw Stefan Garczyński Anatomia Rzeczypospolitey-Polskiey, 1664 Amsterdam 202 MP Joan Blaeu Magni Mogolis Imperium [Mughal Empire/India], 1636 Amsterdam 163 MP Hondius-Janssonius Magni Ducatus Lithuaniae, 1636 324 MP Mercator Polonia, 1773 London Thomas Kitchin & 1793 Partition of Poland maps, 1832 Leipzig 137 MP Friedrich Wilhelm Streit Afrika, plus 1858-1894 scores by Stanisław Moniuszko/Ogiński, Filipina Brzezińska-Szymanowska, Henryk Wieniawski x2, Frédéric Chopin 1881 first posthumous edition Souvenir de Paganini, Gluck/Francis Planté, Anton Rubinstein x2, Carl Reinecke/Gluck, and prints/drawings by Wenceslaus Hollar x2, Jeremias Falck [45 MP Daniel Dilger & 80 MP Adoration of the Shepherds], Claes Janszoon Visscher after Dürer, Artur Grottger 1850 watercolor, Cyprian Kamil Norwid 1856 drawing, and Wojciech Kossak & Jan Styka 1894 Racławice Panorama Polish & French albums) to Wikimedia Commons.

Saves deterministic upload receipts to `batch51_receipts.json` and skips any item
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
META_A_PATH = Path('downloads/batch51_maps_science_arch/meta.json')
META_B_PATH = Path('downloads/batch51b_masters_music/meta.json')
FULL_DIR = Path('downloads/batch51_full')
RECEIPTS_PATH = Path('batch51_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Mondino dei Liucci (ca 1270-ca 1326)': 1326,
	'Michael Wratislaviensis (ok. 1460-1534)': 1534,
	'Gaszowiec, Piotr (ca 1430-1474)': 1474,
	'Botero, Giovanni (1540-1617)': 1617,
	'Garczyński, Stefan (1690-1755) Jabłonowski, Jan Stanisław (1669-1731)': 1755,
	'Blaeu, Joan (1596-1673) Autor Wydawca': 1673,
	'Mercator, Gerard (1512-1594)': 1594,
	'Kitchin, Thomas (1719-1784)': 1784,
	'Streit, Friedrich Wilhelm (1772-1839). Autor Rysunki': 1839,
	'Moniuszko, Stanisław (1819-1872)': 1872,
	'Brzezińska-Szymanowska, Filipina (1800-1886)': 1886,
	'Wieniawski, Henryk (1835-1880)': 1880,
	'Chopin, Fryderyk (1810-1849)': 1849,
	'Gluck, Christoph Willibald (1714-1787). Kompozytor': 1787,
	"Rubinstejn, Anton Grigor'evič (1829-1894)": 1894,
	'Reinecke, Carl (1824-1910)': 1910,
	'Hollar, Václav (1607-1677). Rytownik': 1677,
	'Falck, Jeremiasz (ca 1610-1677)': 1677,
	'Visscher, Claes Janszoon (1587-1652) Rytownik': 1652,
	'Grottger, Artur (1837-1867)': 1867,
	'Norwid, Cyprian Kamil (1821-1883)': 1883,
	'Kossak, Wojciech (1856-1942)': 1942,
}


@dataclass(frozen=True)
class CuratedBatch51Item:
	'''Curated upload specification for one Polona Batch 51 scan from pool A or B.'''

	pool: str
	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH51_ITEMS: tuple[CuratedBatch51Item, ...] = (
	CuratedBatch51Item(
		pool='A',
		seq=1,
		stem='Mondino dei Luzzi - Anatomia (Venice Girolamo Duranti 1494 incunabulum opening leaf, Polona BJ St. Dr. Inc. 74)',
		description_en=(
			'Opening leaf of the 1494 Venetian Gothic-type incunabulum edition of Mondino dei Luzzi\'s '
			'(ca. 1270–1326) foundational medieval human dissection manual "Anatomia", printed in Venice by '
			'Girolamo Duranti and Vincentius Georgius, 1494; Jagiellonian Library, Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Mondino dei Luzzi', 'Books about anatomy', 'Biblioteka Jagiellońska'),
		author_override='Mondino dei Luzzi (ca. 1270–1326)',
		date_override='1494',
	),
	CuratedBatch51Item(
		pool='A',
		seq=2,
		stem='Michael of Breslau (Michal Falkener) - Introductorium astronomiae Cracoviense elucidans Almanach (Krakow Jan Haller 1506 first edition title page with astronomer woodcut, Polona BJ St. Dr. Cim. 4077)',
		description_en=(
			'First edition 1506 title page featuring a large Renaissance woodcut of an astronomer teaching with '
			'an armillary sphere for Michael of Breslau\'s (Michał Falkener, ca. 1460–1534) "Introductorium '
			'astronomiae Cracoviense elucidans Almanach", printed in Kraków by Jan Haller, 1506; Jagiellonian '
			'Library, Kraków.'
		),
		categories=('16th-century books', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Michael of Breslau / Michał Falkener (ca. 1460–1534)',
		date_override='1506',
	),
	CuratedBatch51Item(
		pool='A',
		seq=3,
		stem='Piotr Gaszowiec - Computus novus et Ecclesiasticus totius fere Astronomiae fundamentum (Krakow Hieronim Wietor 1518 astronomical textbook title page, Polona BJ St. Dr. Cim. 4221)',
		description_en=(
			'Title page of Kraków astronomer and physician Piotr Gaszowiec\'s (ca. 1430–1474) "Computus novus et '
			'Ecclesiasticus totius fere Astronomiae fundamentum", printed in Kraków by Hieronim Wietor, 1518; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('16th-century books', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Piotr Gaszowiec (ca. 1430–1474)',
		date_override='1518',
	),
	CuratedBatch51Item(
		pool='A',
		seq=6,
		stem='Giovanni Botero - Relatiae Powszechne Abo Nowiny Pospolite (Krakow Mikolaj Lob 1613 Polish edition spread with Renaissance woodcut map of Spain, Polona Czartoryski 7697 I)',
		description_en=(
			'Illustrated spread showing a Renaissance woodcut map of the Iberian Peninsula ("Hispaniae '
			'delineatio") in the 1613 Kraków Polish translation of Italian political geographer Giovanni '
			'Botero\'s (1540–1617) "Relazioni Universali" ("Relatiae Powszechne Abo Nowiny Pospolite"), printed '
			'by Mikołaj Lob; Princes Czartoryski Library, Kraków.'
		),
		categories=('17th-century books', 'Giovanni Botero', 'Czartoryski Museum'),
		author_override='Giovanni Botero (1540–1617)',
		date_override='1613',
	),
	CuratedBatch51Item(
		pool='A',
		seq=7,
		stem='Stefan Garczynski - Anatomia Rzeczypospolitey-Polskiey (Warsaw Jozef Andrzej Zaluski 1750 political treatise title page with crowned Polish eagle, Polona BJ St. Dr. 390397 I)',
		description_en=(
			'Title page featuring a baroque crowned Polish eagle engraving of Poznań Voivode Stefan Garczyński\'s '
			'(1690–1755) celebrated economic and political reform treatise "Anatomia Rzeczypospolitey-Polskiey", '
			'published in Warsaw by Józef Andrzej Załuski, 1750; Jagiellonian Library, Kraków.'
		),
		categories=('18th-century books', 'Stefan Garczyński', 'Biblioteka Jagiellońska'),
		author_override='Stefan Garczyński (1690–1755)',
		date_override='1750',
	),
	CuratedBatch51Item(
		pool='A',
		seq=8,
		stem='Joan Blaeu - Magni Mogolis Imperium (Amsterdam 1664 202 MP hand-colored Dutch Golden Age map of the Mughal Empire and India, Polona ZZK 12 164)',
		description_en=(
			'Monumental 202 MP hand-colored Dutch Golden Age copperplate map of the Mughal Empire across northern '
			'India, the Indus, and the Ganges ("Magni Mogolis Imperium"), featuring an allegorical imperial '
			'cartouche and sailing ships in the Arabian Sea and Bay of Bengal, published in Amsterdam by Joan '
			'Blaeu (1596–1673), 1664.'
		),
		categories=('Old maps of India', 'Old maps of the Mughal Empire', 'Joan Blaeu'),
		author_override='Joan Blaeu (1596–1673)',
		date_override='1664',
	),
	CuratedBatch51Item(
		pool='A',
		seq=9,
		stem='Henricus Hondius and Johannes Janssonius - Magni Ducatus Lithuaniae exacta descriptio (Amsterdam 1636 163 MP hand-colored Radziwill-Makowski map of the Grand Duchy of Lithuania, Polona ZZK 18 623)',
		description_en=(
			'Monumental 163 MP hand-colored 1636 Amsterdam map of the Grand Duchy of Lithuania with detailed '
			'lower Dnieper River inset ("Magni Ducatus Lithuaniae caeterarumque regionum illi adjacentium exacta '
			'descriptio"), after the Radziwiłł–Makowski survey, published by Henricus Hondius and Johannes '
			'Janssonius, 1636.'
		),
		categories=('Old maps of Lithuania', 'Old maps of Poland'),
		date_override='1636',
		allow_anonymous_override=True,
	),
	CuratedBatch51Item(
		pool='A',
		seq=10,
		stem='Gerardus Mercator - Polonia (Amsterdam Henricus Hondius and Johannes Janssonius 1636 324 MP copperplate map of Poland, Polona ZZK 14 772)',
		description_en=(
			'Ultra-high-resolution 324 MP Dutch Golden Age copperplate map of the Kingdom of Poland ("Polonia") '
			'by Gerardus Mercator (1512–1594), published in Amsterdam by Henricus Hondius and Johannes '
			'Janssonius, 1636.'
		),
		categories=('Old maps of Poland', 'Gerardus Mercator'),
		author_override='Gerardus Mercator (1512–1594)',
		date_override='1636',
	),
	CuratedBatch51Item(
		pool='A',
		seq=11,
		stem='Thomas Kitchin - Poland shewing the claims of Austria Russia and Prussia (London 1773 copperplate First Partition map, Polona ZZK 46 054)',
		description_en=(
			'1773 London engraved map by Royal Hydrographer Thomas Kitchin (1719–1784) illustrating the First '
			'Partition of Poland ("Poland shewing the claims of Austria, Russia & Prussia").'
		),
		categories=('Old maps of Poland', 'Thomas Kitchin'),
		author_override='Thomas Kitchin (1719–1784)',
		date_override='1773',
	),
	CuratedBatch51Item(
		pool='A',
		seq=12,
		stem='Poland shewing the claims of Russia Prussia and Austria (1793 English Second Partition map of Poland, Polona ZZK 23 575)',
		description_en=(
			'1793 engraved English map depicting the territorial divisions of Poland ("Poland shewing the claims '
			'of Russia, Prussia & Austria: from the best authorities"), 1793.'
		),
		categories=('Old maps of Poland',),
		date_override='1793',
		allow_anonymous_override=True,
	),
	CuratedBatch51Item(
		pool='A',
		seq=13,
		stem='Friedrich Wilhelm Streit - Afrika nach den neuesten vorhandenen Hulfsmitteln (Leipzig J. C. Hinrichs 1832 137 MP hand-colored map of Africa, Polona ZZK 5 297)',
		description_en=(
			'Monumental 137 MP hand-colored 1832 German map of the African continent ("Afrika nach den neuesten '
			'vorhandenen Hülfsmitteln") by cartographer Friedrich Wilhelm Streit (1772–1839), published in '
			'Leipzig by J. C. Hinrichs, 1832.'
		),
		categories=('Old maps of Africa', 'Friedrich Wilhelm Streit'),
		author_override='Friedrich Wilhelm Streit (1772–1839)',
		date_override='1832',
	),
	CuratedBatch51Item(
		pool='B',
		seq=1,
		stem='Stanislaw Moniuszko after Michal Kleofas Oginski - Six polonaises du prince Michel Oginski dedicated to Franz Liszt (Vilnius J. Zawadzki 1858 title page, Polona Mus.III.70.993 Cim.)',
		description_en=(
			'1858 Vilnius J. Zawadzki edition title page of Stanisław Moniuszko\'s (1819–1872) piano '
			'transcription of "Six polonaises du prince Michel Ogiński" (Michał Kleofas Ogiński, 1765–1833), '
			'dedicated to Franz Liszt.'
		),
		categories=('Sheet music', 'Stanisław Moniuszko', 'Michał Kleofas Ogiński'),
		author_override='Stanisław Moniuszko (1819–1872); after Michał Kleofas Ogiński (1765–1833)',
		date_override='1858',
	),
	CuratedBatch51Item(
		pool='B',
		seq=3,
		stem='Filipina Brzezinska-Szymanowska - Spiew bez slow for piano (Warsaw J. Kaufmann 1871 illustrated lithographic sheet music cover, Polona Mus.III.112.563 Cim.)',
		description_en=(
			'Ornate Romantic floral lithographic title page of Polish pianist and composer Filipina '
			'Brzezińska-Szymanowska\'s (1800–1886) "Śpiew bez słów na fortepian" (Song without Words for piano), '
			'published in Warsaw by J. Kaufmann (lithography by J. Mękarski), 1871.'
		),
		categories=('Sheet music',),
		author_override='Filipina Brzezińska-Szymanowska (1800–1886)',
		date_override='1871',
	),
	CuratedBatch51Item(
		pool='B',
		seq=4,
		stem='Henryk Wieniawski - Kuyawiak 2de Mazourka for violin and piano (Berlin A. Furstner ca. 1880 title page, Polona Mus.III.153.785)',
		description_en=(
			'Ca. 1880 Berlin A. Fürstner edition title page of Polish virtuoso violinist and composer Henryk '
			'Wieniawski\'s (1835–1880) celebrated "Kuyawiak: danse nationale polonaise (2de Mazourka)" for violin '
			'and piano.'
		),
		categories=('Sheet music', 'Henryk Wieniawski'),
		author_override='Henryk Wieniawski (1835–1880)',
		date_override='ca. 1880',
	),
	CuratedBatch51Item(
		pool='B',
		seq=5,
		stem='Frederic Chopin - Souvenir de Paganini (Warsaw Echo Muzyczne 1881 first posthumous publication opening score page, Polona Mus.III.127.186-5 Cim.)',
		description_en=(
			'First posthumous edition (Warsaw: "Echo Muzyczne", 1881, marked "dotąd wcale niewydane" / hitherto '
			'unpublished) of Frédéric Chopin\'s (1810–1849) 1829 piano variations "Souvenir de Paganini" (B. 37) '
			'on Niccolò Paganini\'s Carnival of Venice.'
		),
		categories=('Sheet music', 'Frédéric Chopin'),
		author_override='Frédéric Chopin (1810–1849)',
		date_override='1881',
	),
	CuratedBatch51Item(
		pool='B',
		seq=8,
		stem='Christoph Willibald Gluck arranged by Francis Plante - Gavotte Celebre from Iphigenie en Aulide (Paris Heugel ca. 1890 title page, Polona Mus.III.91.660)',
		description_en=(
			'Ca. 1890 Paris Heugel & Cie edition title page of French pianist Francis Planté\'s (1839–1934) '
			'celebrated concert piano transcription of Christoph Willibald Gluck\'s (1714–1787) "Gavotte Célèbre" '
			'from "Iphigénie en Aulide".'
		),
		categories=('Sheet music', 'Christoph Willibald Gluck'),
		author_override='Christoph Willibald Gluck (1714–1787); arranged by Francis Planté (1839–1934)',
		date_override='ca. 1890',
	),
	CuratedBatch51Item(
		pool='B',
		seq=9,
		stem='Anton Rubinstein - Six Preludes Op. 24 No. 5 in G major (Saint Petersburg and Moscow W. Bessel ca. 1890 title page, Polona Mus.III.85.509)',
		description_en=(
			'Ca. 1890 Saint Petersburg & Moscow W. Bessel & Cie edition title page of Anton Rubinstein\'s '
			'(1829–1894) "Six Préludes, Op. 24, No. 5 in G major" for piano.'
		),
		categories=('Sheet music', 'Anton Rubinstein'),
		author_override='Anton Rubinstein (1829–1894)',
		date_override='ca. 1890',
	),
	CuratedBatch51Item(
		pool='B',
		seq=10,
		stem='Henryk Wieniawski - Compositions favorites for violin and piano (Moscow P. Jurgenson ca. 1890 red ornamental cover, Polona Mus.III.98.301)',
		description_en=(
			'Red ornamental Moscow P. Jurgenson edition cover of Henryk Wieniawski\'s (1835–1880) "Compositions '
			'favorites pour violon avec accompagnement de piano", ca. 1890.'
		),
		categories=('Sheet music', 'Henryk Wieniawski'),
		author_override='Henryk Wieniawski (1835–1880)',
		date_override='ca. 1890',
	),
	CuratedBatch51Item(
		pool='B',
		seq=11,
		stem='Anton Rubinstein - Six Preludes Op. 24 No. 1 in A-flat major (Saint Petersburg and Moscow W. Bessel ca. 1890 title page, Polona Mus.III.85.513)',
		description_en=(
			'Ca. 1890 Saint Petersburg & Moscow W. Bessel & Cie edition title page of Anton Rubinstein\'s '
			'(1829–1894) "Six Préludes, Op. 24, No. 1 in A-flat major" for piano.'
		),
		categories=('Sheet music', 'Anton Rubinstein'),
		author_override='Anton Rubinstein (1829–1894)',
		date_override='ca. 1890',
	),
	CuratedBatch51Item(
		pool='B',
		seq=12,
		stem='Carl Reinecke after Christoph Willibald Gluck - Improvisata uber eine Gavotte von Chr. Gluck Op. 125 (Leipzig C. F. Peters ca. 1890 title page, Polona Mus.III.147.029)',
		description_en=(
			'Ornamental coral-red Leipzig C. F. Peters title page of German composer Carl Reinecke\'s (1824–1910) '
			'"Improvisata über eine Gavotte von Chr. Gluck für Pianoforte zu vier Händen, Op. 125", ca. 1890.'
		),
		categories=('Sheet music', 'Carl Reinecke', 'Christoph Willibald Gluck'),
		author_override='Carl Reinecke (1824–1910); after Christoph Willibald Gluck (1714–1787)',
		date_override='ca. 1890',
	),
	CuratedBatch51Item(
		pool='B',
		seq=13,
		stem='Wenceslaus Hollar - Portrait of James Stewart 1st Duke of Richmond after Anthony van Dyck (1645 Baroque portrait etching, Polona G.45472)',
		description_en=(
			'1645 Baroque portrait etching of James Stewart, 1st Duke of Richmond and 4th Duke of Lennox '
			'(1612–1655), by Bohemian-English master printmaker Wenceslaus Hollar (1607–1677) after Anthony van '
			'Dyck.'
		),
		categories=('Wenzel Hollar', 'James Stewart, 1st Duke of Richmond'),
		use_artwork_template=True,
		author_override='Wenceslaus Hollar (1607–1677)',
		date_override='1645',
	),
	CuratedBatch51Item(
		pool='B',
		seq=14,
		stem='Jeremias Falck - Portrait of Gdansk Lutheran theologian Daniel Dilger (Gdansk 1648 45 MP Baroque copperplate engraving, Polona G.30343-WAF.162)',
		description_en=(
			'Crisp 45 MP 1648 Baroque portrait copperplate engraving of Gdańsk Lutheran pastor Daniel Dilger '
			'(1572–1645) by master Gdańsk engraver Jeremias Falck (ca. 1610–1677).'
		),
		categories=('Jeremias Falck',),
		use_artwork_template=True,
		author_override='Jeremias Falck (ca. 1610–1677)',
		date_override='1648',
	),
	CuratedBatch51Item(
		pool='B',
		seq=15,
		stem='Jeremias Falck - Adoration of the Shepherds (ca. 1650 80 MP Baroque nocturnal chiaroscuro engraving, Polona G.24217-III)',
		description_en=(
			'Monumental 80 MP Baroque chiaroscuro copperplate engraving of the Adoration of the Shepherds '
			'("Pokłon Pasterzy") by Gdańsk master printmaker Jeremias Falck (ca. 1610–1677), ca. 1650.'
		),
		categories=('Jeremias Falck',),
		use_artwork_template=True,
		author_override='Jeremias Falck (ca. 1610–1677)',
		date_override='ca. 1650',
	),
	CuratedBatch51Item(
		pool='B',
		seq=16,
		stem='Claes Janszoon Visscher after Albrecht Durer - Das kleine Pferd (The Small Horse) (Pre-1652 Dutch Golden Age copperplate engraving, Polona G.31545-WAF.290)',
		description_en=(
			'Dutch Golden Age copperplate engraving of "Das kleine Pferd" (The Small Horse) after Albrecht '
			'Dürer\'s iconic 1505 engraving, by Claes Janszoon Visscher (1587–1652), before 1652.'
		),
		categories=('Claes Jansz. Visscher (II)',),
		use_artwork_template=True,
		author_override='Claes Janszoon Visscher (1587–1652); after Albrecht Dürer (1471–1528)',
		date_override='before 1652',
	),
	CuratedBatch51Item(
		pool='B',
		seq=17,
		stem='Wenceslaus Hollar - Standing woman in 17th-century costume (1670 Baroque costume etching, Polona G.8423-I)',
		description_en=(
			'1670 Baroque costume etching of a standing woman wearing a broad-brimmed hat by Wenceslaus Hollar '
			'(1607–1677).'
		),
		categories=('Wenzel Hollar',),
		use_artwork_template=True,
		author_override='Wenceslaus Hollar (1607–1677)',
		date_override='1670',
	),
	CuratedBatch51Item(
		pool='B',
		seq=18,
		stem='Artur Grottger - La bonne connaissance horse and dog in stable (1850 34 MP juvenile watercolor and pencil drawing, Polona R.1112)',
		description_en=(
			'Charming 34 MP 1850 pencil and watercolor drawing of a horse greeting a dog in a stable ("La bonne '
			'connaissance"), drawn at age thirteen by Polish Romantic artist Artur Grottger (1837–1867).'
		),
		categories=('Artur Grottger',),
		use_artwork_template=True,
		author_override='Artur Grottger (1837–1867)',
		date_override='1850',
	),
	CuratedBatch51Item(
		pool='B',
		seq=21,
		stem='Cyprian Kamil Norwid - Male head in left profile (1856 original pencil drawing, Polona R.2118)',
		description_en=(
			'1856 original pencil profile portrait study ("Głowa mężczyzny profilem w lewo") by Polish poet, '
			'sculptor, and draughtsman Cyprian Kamil Norwid (1821–1883).'
		),
		categories=('Cyprian Kamil Norwid',),
		use_artwork_template=True,
		author_override='Cyprian Kamil Norwid (1821–1883)',
		date_override='1856',
	),
	CuratedBatch51Item(
		pool='B',
		seq=27,
		stem='Wojciech Kossak and Jan Styka - Raclawice 1794-1894 centenary Raclawice Panorama album cover (Lviv Jakubowski and Zadurowicz 1894 Polish edition, Polona A.1005-Repr.XIX-I-18)',
		description_en=(
			'1894 Lviv centenary photographic portfolio cover of the monumental "Racławice Panorama" painted by '
			'Wojciech Kossak (1856–1942) and Jan Styka (1858–1925) for the 1894 General National Exhibition in '
			'Lviv ("Bitwa pod Racławicami dnia 4 kwietnia 1794").'
		),
		categories=('Wojciech Kossak', 'Jan Styka', 'Racławice Panorama'),
		author_override='Wojciech Kossak (1856–1942); Jan Styka (1858–1925)',
		date_override='1894',
	),
	CuratedBatch51Item(
		pool='B',
		seq=28,
		stem='Wojciech Kossak and Jan Styka - La Bataille de Raclawice 1794-1894 Raclawice Panorama album cover (Lviv Jakubowski and Zadurowicz 1894 French edition, Polona A.970-Repr.XIX-I-2)',
		description_en=(
			'1894 French-language Lviv centenary portfolio cover of the "Racławice Panorama" ("La Bataille de '
			'Racławice livrée le 4 Avril 1794") painted by Wojciech Kossak (1856–1942) and Jan Styka (1858–1925).'
		),
		categories=('Wojciech Kossak', 'Jan Styka', 'Racławice Panorama'),
		author_override='Wojciech Kossak (1856–1942); Jan Styka (1858–1925)',
		date_override='1894',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 51 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 51 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 51 scans, validate rights, and upload to Wikimedia Commons.'''
	meta_a = {int(r['seq']): r for r in json.loads(META_A_PATH.read_text(encoding='utf-8'))}
	meta_b = {int(r['seq']): r for r in json.loads(META_B_PATH.read_text(encoding='utf-8'))}
	pools = {'A': meta_a, 'B': meta_b}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH51_ITEMS, 1):
		row = pools[item.pool][item.seq]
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {item.pool}#{item.seq} ({oid}): {decision.reason}')
		if dry_run:
			title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
			print(
				f'DRY-RUN [{order:02d}/{len(BATCH51_ITEMS)}] OK {item.pool}#{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH51_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[item.page_index]
		local_path = FULL_DIR / f'{order:02d}_{item.pool}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=600)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH51_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 51,
				'pool': item.pool,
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
			f'UPLOADED [{order:02d}/{len(BATCH51_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 51,
			'order': order,
			'pool': item.pool,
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
		print(f'BATCH 51 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

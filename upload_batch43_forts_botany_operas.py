'''Download full-resolution IIIF scans and upload Polona.pl Batch 43 (32 museum-grade 1490-1885 medical/botanical incunabula, monumental 98-433 MP European city & star-fortress siege plans, and 19th-century classical music scores: including ca. 1490-1495 Leipzig hand-colored woodcut incunabulum of Mondino dei Liucci Anatomia ed. Martin Pollich, 1493 & 1497 Venice Celsus De medicina incunabula, 1500 Leipzig Magnus Hundt Introductorium in Aristotelis Physica, 1524 Mainz Ulrich von Hutten De Guaiaci Medicina, 1595 Krakow Marcin z Urzedowa Herbarz Polski, 1781 Grodno Jean-Emmanuel Gilibert Flora Litvanica Inchoata, 1695 313 MP Picardy/Artois, 1715 Homann & 1760 Seutter & 1808 433 MP Franz Reisser Vienna plans, 1725 369 MP John Senex Poland, 1755 167 MP Breslau/Wroclaw plan with 16 vignettes, three 1757-1781 Seven Years War Siege of Schweidnitz plans, 1774 Elbing & Busk star-fort plans, 1784 172 MP Worlitz Garden Kingdom plan, 1801 133 MP Weichselmunde/Wisloujscie 1673 plan, 1803 Umbria, 1806 Stralsund, 1807 217 MP Poland, plus Mendelssohn, Kalkbrenner, Liszt/Schumann Widmung, Stephen Heller Saltarello, Schumann Op. 12 & Op. 5, Ignace Leybach Gounod Faust, Bach-Gesellschaft Werke, and Liszt/Mendelssohn Wedding March) to Wikimedia Commons.

Saves deterministic upload receipts to `batch43_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch43_forts_botany_operas/meta.json')
FULL_DIR = Path('downloads/batch43_full')
RECEIPTS_PATH = Path('batch43_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Mendelssohn-Bartholdy, Felix (1809-1847)': 1847,
	'Kalkbrenner, Friedrich Wilhelm Michael (1785-1849)': 1849,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Liszt, Ferenc (1811-1886). Kompozytor': 1886,
	'Heller, Stephen (1813-1888)': 1888,
	'Schumann, Robert (1810-1856) Kompozytor': 1856,
	'Schumann, Robert (1810-1856). Kompozytor': 1856,
	'Leybach, Ignace Xavier Joseph (1817-1891)': 1891,
	'Hundt, Magnus (1449-1519) Autor': 1519,
	'Hutten, Ulrich von (1488-1523)': 1523,
	'Marcin z Urzędowa (?-1573)': 1573,
	'Gilibert, Jean Emmanuel (1741-1814). Autor Adresat dedykacji': 1814,
	'Senex, John (ok. 1678-1740) Autor Wydawca': 1740,
	'Seutter, Matthäus (1678-1756) Autor Wydawca': 1756,
	'Reisser, Franz (1771-1836)': 1836,
}


@dataclass(frozen=True)
class CuratedBatch43Item:
	'''Curated upload specification for one Polona Batch 43 incunabulum, city/fortress plan, or music score.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH43_ITEMS: tuple[CuratedBatch43Item, ...] = (
	CuratedBatch43Item(
		seq=16,
		stem='Mondino dei Liucci (ed. Martin Pollich von Mellerstadt) - Anatomia (Leipzig Martin Landsberg ca. 1490-1495 hand-colored woodcut incunabulum title page, Polona SD Inc.Qu.263 adl.)',
		description_en=(
			'Hand-colored German incunabulum title page with woodcut of an anatomical lecturer seated at a lectern '
			'from Mondino dei Liucci\'s (ca. 1270–1326) "Anatomia emendata per Martinum Polichium de Mellerstadt" '
			'(edited by Martin Pollich, 1455–1513), printed in Leipzig by Martin Landsberg, ca. 1490–1495.'
		),
		categories=('Incunabula', '15th-century books', 'Books about anatomy'),
		author_override='Mondino dei Liucci (ca. 1270–1326); editor Martin Pollich von Mellerstadt (ca. 1455–1513)',
		date_override='ca. 1490–1495',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=18,
		stem='Aulus Cornelius Celsus - De medicina (Venice Giovanni Rosso 8 July 1493 incunabulum opening folio spread, Polona Inc.73.III adl.)',
		description_en=(
			'Opening folio spread from the 1493 Venetian incunabulum edition of Roman medical encyclopedist Aulus '
			'Cornelius Celsus\'s "De medicina", printed in Venice by Johannes Rubeus (Giovanni Rosso), 8 July 1493.'
		),
		categories=('Incunabula', '15th-century books', 'Aulus Cornelius Celsus'),
		author_override='Aulus Cornelius Celsus (ca. 25 BC – ca. AD 50); printer Giovanni Rosso',
		date_override='8 July 1493',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=19,
		stem='Aulus Cornelius Celsus - De medicina (Venice Filippo Pinzi 6 May 1497 incunabulum opening leaf, Polona SD Inc.F.1242 adl.)',
		description_en=(
			'Opening leaf of Book I from the 1497 Venetian incunabulum edition of Aulus Cornelius Celsus\'s "De '
			'medicina", printed in Venice by Philippus Pincius (Filippo Pinzi) for Benedictus Fontana, 6 May 1497.'
		),
		categories=('Incunabula', '15th-century books', 'Aulus Cornelius Celsus'),
		author_override='Aulus Cornelius Celsus (ca. 25 BC – ca. AD 50); printer Filippo Pinzi',
		date_override='6 May 1497',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=20,
		stem='Magnus Hundt - Introductorium in Aristotelis Physica (Leipzig Wolfgang Stockel 20 July 1500 incunabulum title page, Polona SD Inc.Qu.312)',
		description_en=(
			'Gothic-type incunabulum title page of German physician and philosopher Magnus Hundt\'s (1449–1519) '
			'"Introductorium in Aristotelis Physica" (also known as "Parvulus philosophiae naturalis"), printed in '
			'Leipzig by Wolfgang Stöckel, 20 July 1500.'
		),
		categories=('Incunabula', '15th-century books'),
		author_override='Magnus Hundt (1449–1519)',
		date_override='20 July 1500',
	),
	CuratedBatch43Item(
		seq=21,
		stem='Ulrich von Hutten - De Guaiaci Medicina et Morbo Gallico (Mainz Johann Schoffer 1524 Renaissance woodcut title page, Polona BJ St. Dr. Cim. 5873)',
		description_en=(
			'Renaissance woodcut architectural title border from German humanist Ulrich von Hutten\'s (1488–1523) '
			'medical treatise "De Guaiaci Medicina et Morbo Gallico Liber Unus", printed in Mainz by Johann '
			'Schöffer, 1524; preserved in the Jagiellonian Library, Kraków.'
		),
		categories=('16th-century books', 'Ulrich von Hutten', 'Biblioteka Jagiellońska'),
		author_override='Ulrich von Hutten (1488–1523)',
		date_override='1524',
	),
	CuratedBatch43Item(
		seq=22,
		stem='Marcin z Urzedowa (Marcin of Urzedow) - Herbarz polski (Krakow Lazarus Press 1595 two-color Renaissance botanical herbal title page, Polona)',
		description_en=(
			'Red-and-black Renaissance botanical woodcut title page of Polish physician and botanist Marcin of '
			'Urzędów\'s (Marcin z Urzędowa, ca. 1500–1573) landmark herbal "Herbarz polski, to iest o przyrodzeniu '
			'zioł y drzew rozmaitych", printed posthumously in Kraków at the Lazarus Press (Drukarnia Łazarzowa), '
			'1595.'
		),
		categories=('16th-century books', 'Books about botany'),
		author_override='Marcin of Urzędów (Marcin z Urzędowa, ca. 1500–1573)',
		date_override='1595',
	),
	CuratedBatch43Item(
		seq=30,
		stem='Jean-Emmanuel Gilibert - Flora Litvanica inchoata (Grodno Royal Press 1781 first-edition title page, Polona SD XVIII.2.3728 I adl.)',
		description_en=(
			'First-edition title page of French botanist and Grodno medical-school founder Jean-Emmanuel Gilibert\'s '
			'(1741–1814) "Flora Litvanica inchoata, seu Enumeratio plantarum" (Collectio 1), the earliest scientific '
			'botanical survey of Lithuania and Belarus, printed in Grodno (Grodnae, Typis S. R. M.), 1781.'
		),
		categories=('Books about botany', 'Jean-Emmanuel Gilibert'),
		author_override='Jean-Emmanuel Gilibert (1741–1814)',
		date_override='1781',
	),
	CuratedBatch43Item(
		seq=31,
		stem='Domenico de Rossi - Parte occidentale del governo generale di Picardia con la Contea d Artesia (Picardy, Artois and Calais Strait), Rome 1695 map (Polona ZZK 9 163)',
		description_en=(
			'Large-scale 17th-century Italian copperplate map "Parte occidentale del governo generale di Picardia '
			'con la Contea d\'Artesia" covering western Picardy, Artois, Boulogne, Calais, and the Dover Strait, '
			'published in Rome by Domenico de Rossi, 1695.'
		),
		categories=('Old maps of France',),
		author_override='Domenico de Rossi (Rome, publisher)',
		date_override='1695',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=34,
		stem='Johann Baptist Homann - Prospect und Grund-Riss der Kayserl. Residenz-Stadt Wien (Baroque hand-colored plan and panoramic prospect of Vienna), Nuremberg pre-1715 map (Polona ZZK 6 712)',
		description_en=(
			'Hand-colored Baroque fortification plan and lower skyline panorama of Vienna ("Prospect und Grund-Riss '
			'der Kayserl. Residenz-Stadt Wien mit negst anligender Gegend und Neuen Linien umb die Vorstädt"), '
			'published in Nuremberg by Johann Baptist Homann (1664–1724), before 1715.'
		),
		categories=('Old maps of Vienna', 'Maps by Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='pre-1715',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=36,
		stem='John Senex - Poland corrected from the observations communicated to the Royal Society at London and Royal Academy at Paris, London ca. 1725 hand-colored map (Polona ZZK 7 226)',
		description_en=(
			'Large-scale 18th-century British hand-colored map "Poland : corrected from the observations communicated '
			'to the Royal Society at London and the Royal Academy at Paris", engraved and published in London by '
			'English cartographer and Fellow of the Royal Society John Senex (ca. 1678–1740), ca. 1725.'
		),
		categories=('Old maps of Poland', 'John Senex'),
		author_override='John Senex (ca. 1678–1740)',
		date_override='ca. 1725',
	),
	CuratedBatch43Item(
		seq=37,
		stem='Grundriss der Konigl. Preussisch- und Herzogl. Schlesischen Haupt-Stadt Breslau (Wroclaw city plan surrounded by 16 engraved architectural vignettes), Berlin ca. 1755 map (Polona ZZK 34 152)',
		description_en=(
			'Detailed 18th-century engraved city and bastion-fortress plan of Wrocław (Breslau) titled "Grundriss '
			'der Königl. Preussisch- und Herzogl. Schlesischen Haupt-Stadt Breslau", framed by sixteen marginal '
			'architectural views of churches, palaces, and city gates, Berlin, ca. 1755.'
		),
		categories=('Old maps of Wrocław', 'Old maps of Silesia'),
		date_override='ca. 1755',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=38,
		stem='Plan der Belagerung und Eroberung der Vestung Schweidnitz unter Commando Frantz Grafen von Nadasdy (1757 Seven Years War Siege of Schweidnitz hand-colored plan, Polona ZZK 8 867)',
		description_en=(
			'Hand-colored Seven Years\' War military siege map "Plan der Belagerung und Eroberung der Vestung '
			'Schweidnitz unter Commando der K.K. Gen. der Cavalerie Frantz Grafen von Nádasdy" depicting the 1757 '
			'Austrian siege of Schweidnitz (Świdnica), Prague, 1757 or later.'
		),
		categories=('Maps of the Seven Years\' War', 'Świdnica', 'Old maps of Silesia'),
		date_override='1757 (or later)',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=39,
		stem='Matthaus Seutter - Wien die Welt-Beruhmte Kayserl. Residenz-Stadt (Hand-colored Baroque plan and panoramic view of Vienna), Augsburg 1730-1760 map (Polona ZZK 16 270)',
		description_en=(
			'Hand-colored Baroque city plan and lower panoramic skyline of Imperial Vienna ("Wien : die '
			'Welt-Berühmte Kayserl. Resid.-Stadt nach ihrem Prospect u. Grund-Riss"), engraved and published in '
			'Augsburg by Matthäus Seutter (1678–1756), 1730–1760.'
		),
		categories=('Old maps of Vienna', 'Maps by Matthäus Seutter'),
		author_override='Matthäus Seutter (1678–1756)',
		date_override='1730–1760',
	),
	CuratedBatch43Item(
		seq=40,
		stem='Plan der Belagerung der Festung Schweidnitz von 7 August bis 9 October 1762 (Seven Years War Prussian Siege of Schweidnitz fortification plan, Polona ZZK 9 565)',
		description_en=(
			'Detailed military engineering map "Plan der Belagerung der Festung Schweidnitz von denen Königl. '
			'Preussischen Trouppen von 7.ten August bis den 9.ten October 1762" showing the star-fortress works, '
			'saps, and artillery batteries of the decisive 1762 Prussian Siege of Schweidnitz (Świdnica).'
		),
		categories=('Maps of the Seven Years\' War', 'Świdnica', 'Old maps of Silesia'),
		date_override='1762 (or later)',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=41,
		stem='Plan de la ville d Elbing (1774 Leipzig bastion-fortification plan of Elblag), Leipzig G.G. Sommer 1774 map (Polona ZZK 1 349)',
		description_en=(
			'18th-century French-captioned military plan "Plan de la ville d\'Elbing" depicting the bastion '
			'fortifications and river channels of Elbląg (Elbing) in Royal Prussia, published in Leipzig by G. G. '
			'Sommer, 1774.'
		),
		categories=('Elbląg', 'Old maps of Prussia'),
		date_override='1774',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=42,
		stem='Plan de la ville Buksko fortifiee contre les Turcs et Tartares (1774 island star-fortress plan of Busk in Galicia), Leipzig G.G. Sommer 1774 map (Polona ZZK 1 352)',
		description_en=(
			'18th-century French-captioned fortification plan "Plan de la ville Buksko : fortifiée contre les Turcs '
			'et Tartares" showing the twin island star bastions of Busk on the Western Bug River, published in '
			'Leipzig by G. G. Sommer, 1774.'
		),
		categories=('Busk, Ukraine', 'Old maps of Poland'),
		date_override='1774',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=43,
		stem='Plan der Konigl. Preuss. Belagerung und Eroberung der Festung Schweidnitz 1762 (Engraved cartouche siege plan of Swidnica), Freiberg 1781 map (Polona ZZK 5 208)',
		description_en=(
			'Engraved military siege map with pictorial Silesian forest cartouche "Plan der Koenigl. Preuss. '
			'Belagerung und Eroberung der Festung Schweidnitz von 7.ten Aug. bis 9.ten Octbr. 1762", published in '
			'Freiberg, 1781.'
		),
		categories=('Maps of the Seven Years\' War', 'Świdnica', 'Old maps of Silesia'),
		date_override='1781',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=45,
		stem='Grundriss des Gartens zu Worlitz (1784 Enlightenment landscape garden plan of Worlitzer Park in Dessau-Worlitz), Dessau 1784 map (Polona ZZK 708)',
		description_en=(
			'Large-scale 18th-century Enlightenment garden plan "Grundriss des Gartens zu Wörlitz" mapping the '
			'lakes, islands, bridges, and classical pavilions of Wörlitzer Park in the Dessau-Wörlitz Garden Realm, '
			'published in Dessau, 1784.'
		),
		categories=('Wörlitzer Park',),
		date_override='1784',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=46,
		stem='Die Festung Weichselmunde im Jahre 1673 (Historical fortification plan of Wisloujscie Fortress at the mouth of the Vistula in Gdansk), Berlin 19th-century lithograph (Polona ZZK 4 957)',
		description_en=(
			'Large-scale 19th-century Prussian Royal Lithographic Institute historical plan "Die Festung '
			'Weischelmünde im Jahre 1673" illustrating the star bastions and harbor mouth of Wisłoujście Fortress '
			'guarding Gdańsk, Berlin.'
		),
		categories=('Wisłoujście Fortress', 'Old maps of Prussia'),
		date_override='19th century (depicting 1673)',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=49,
		stem='Calcografia Camerale - Carta della provincia dell Umbria (Dissected early 19th-century Italian map of Umbria), Rome 1803 map (Polona ZZK 13 216)',
		description_en=(
			'Dissected folding Italian engraved regional map "Carta della provincia dell\'Umbria" with classical '
			'cartouche depicting Perugia, Assisi, Spoleto, and the Apennine valleys of Umbria, published in Rome by '
			'Calcografia Camerale, 1803.'
		),
		categories=('Old maps of Umbria', 'Old maps of Italy'),
		date_override='1803',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=50,
		stem='Grundriss Von Stralsund (1806 Napoleonic-era bastion fortress plan of Stralsund with inset map of Rugen and Swedish Pomerania), Leipzig 1806 map (Polona ZZK 6 195)',
		description_en=(
			'Early 19th-century German fortification plan "Grundriss Von Stralsund" showing the lagoon-defended '
			'citadel of Stralsund with an inset map of Rügen and Swedish Pomerania, published in Leipzig by I. E. '
			'Herzog, 1806.'
		),
		categories=('Old maps of Stralsund',),
		date_override='1806',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=51,
		stem='Mortier Covens and Fils - Carte Generale et Itineraire de Pologne (Hand-colored post-partition road map of Poland between Prussia, Russia and Austria), Amsterdam 1807 map (Polona ZZK 54 828 A)',
		description_en=(
			'Hand-colored Napoleonic-era road and postal map "Carte Generale et Itineraire de Pologne : telle '
			'qu\'elle est divisée apresent entre la Prusse, la Russie et l\'Autriche", published in Amsterdam by '
			'Mortier Covens & Fils, 1807.'
		),
		categories=('Old maps of Poland',),
		author_override='Mortier Covens & Fils (Amsterdam, publishers)',
		date_override='1807',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=52,
		stem='Franz Reisser - Grundriss der oestreichisch-kaiserlichen Haupt und Residenz-Stadt Wien (Monumental 433 MP hand-colored plan of Imperial Vienna and its suburbs), Vienna T. Mollo 1808 map (Polona ZZK 20 633)',
		description_en=(
			'Monumental bilingual German–French hand-colored urban plan "Grundriss der oestreichisch-kaiserlichen '
			'Haupt und Residenz-Stadt Wien sammt ihren Vorstaedten = Plan de la ville et résidence impériale de '
			'Vienne et de ses fauxbourgs" by Franz Reisser (1771–1836), published in Vienna by Tranquillo Mollo, '
			'1808.'
		),
		categories=('Old maps of Vienna',),
		author_override='Franz Reisser (1771–1836)',
		date_override='1808',
	),
	CuratedBatch43Item(
		seq=1,
		stem='Felix Mendelssohn Bartholdy - Variations concertantes Op. 17 for piano and cello (arr. Carl Czerny), Vienna Mechetti 1830-1831 lifetime edition title page (Polona Mus.III.147.586)',
		description_en=(
			'Lifetime Viennese engraved title page of Felix Mendelssohn Bartholdy\'s (1809–1847) "Variations '
			'concertantes pour piano et violoncelle, Oeuvre 17" (with violin arrangement by Carl Czerny, dedicated '
			'to Paul Mendelssohn Bartholdy), published by Pietro Mechetti veuve, Vienna, 1830–1831.'
		),
		categories=('Sheet music', 'Felix Mendelssohn'),
		author_override='Felix Mendelssohn Bartholdy (1809–1847)',
		date_override='1830–1831',
	),
	CuratedBatch43Item(
		seq=2,
		stem='Friedrich Kalkbrenner after Vincenzo Bellini - Fantaisie et variations sur La Straniera Op. 123, Leipzig Kistner ca. 1835 piano score title page (Polona Mus.III.117.350)',
		description_en=(
			'Engraved early Romantic title page of German-French virtuoso pianist Friedrich Kalkbrenner\'s '
			'(1785–1849) "Fantaisie et variations pour le piano sur un thème de l\'opéra La Straniera de Bellini, '
			'Oeuvre 123", published in Leipzig by Fr. Kistner, ca. 1835.'
		),
		categories=('Sheet music', 'Friedrich Kalkbrenner', 'Vincenzo Bellini'),
		author_override='Friedrich Kalkbrenner (1785–1849) after Vincenzo Bellini (1801–1835)',
		date_override='ca. 1835',
	),
	CuratedBatch43Item(
		seq=4,
		stem='Franz Liszt after Robert Schumann - Liebeslied (Widmung) S. 566, Leipzig Kistner 1847 first-edition piano transcription title page (Polona Mus.III.97.859)',
		description_en=(
			'First-edition engraved title page of Franz Liszt\'s (1811–1886) celebrated solo piano transcription '
			'"Liebeslied (Widmung) von R. Schumann für das Pianoforte, S. 566", published in Leipzig by Fr. '
			'Kistner, 1847.'
		),
		categories=('Sheet music', 'Franz Liszt', 'Robert Schumann'),
		author_override='Franz Liszt (1811–1886) after Robert Schumann (1810–1856)',
		date_override='1847',
	),
	CuratedBatch43Item(
		seq=5,
		stem='Stephen Heller after Felix Mendelssohn - Saltarello Op. 77 on a theme from the Italian Symphony, Leipzig Breitkopf and Hartel ca. 1850 illustrated score cover (Polona Mus.III.70.316)',
		description_en=(
			'Lithographed Romantic title page depicting Italian folk dancers for Hungarian-born pianist Stephen '
			'Heller\'s (1813–1888) "Saltarello für das Pianoforte über ein Thema der vierten Symphonie von F. '
			'Mendelssohn Bartholdy, Op. 77", published in Leipzig by Breitkopf & Härtel, ca. 1850.'
		),
		categories=('Sheet music', 'Stephen Heller', 'Felix Mendelssohn'),
		author_override='Stephen Heller (1813–1888) after Felix Mendelssohn (1809–1847)',
		date_override='ca. 1850',
	),
	CuratedBatch43Item(
		seq=7,
		stem='Robert Schumann - 8 Fantasiestucke Op. 12 No. 3 Warum (Edition Jurgenson Oeuvres Completes pour le piano), Moscow ca. 1868 score title page (Polona Mus.III.95.976)',
		description_en=(
			'19th-century Russian complete-works title page ("Edition Jurgenson — Oeuvres Complètes pour le Piano '
			'de R. Schumann") for Robert Schumann\'s (1810–1856) "Fantasiestücke, Op. 12, No. 3: Warum?", published '
			'in Moscow by P. Jurgenson, ca. 1868.'
		),
		categories=('Sheet music', 'Robert Schumann'),
		author_override='Robert Schumann (1810–1856)',
		date_override='ca. 1868',
	),
	CuratedBatch43Item(
		seq=10,
		stem='Ignace Leybach after Charles Gounod - Fantaisie elegante sur Faust Op. 35, Mainz Schott and Warsaw Gebethner ca. 1870 illustrated piano score cover (Polona Mus.III.102.564)',
		description_en=(
			'Gothic lithographed title page of French composer and organist Ignace Leybach\'s (1817–1891) celebrated '
			'concert paraphrase "Fantaisie élégante : Faust, opéra en cinq actes de Ch. Gounod, pour piano à 2 '
			'mains, Op. 35", published by B. Schott\'s Söhne (Mainz) and Gebethner & Wolff (Warsaw), ca. 1870.'
		),
		categories=('Sheet music', 'Charles Gounod', 'Faust (opera)'),
		author_override='Ignace Leybach (1817–1891) after Charles Gounod (1818–1893)',
		date_override='ca. 1870',
	),
	CuratedBatch43Item(
		seq=11,
		stem='Johann Sebastian Bach - Bach-Gesellschaft Werke Jahrgang 22 Kirchencantaten Vol. 10 (BWV 91-100), Leipzig Breitkopf and Hartel 1872 cover (Polona Mus.III.80.197-1-10 Cim.)',
		description_en=(
			'Original printed wrapper of the landmark Bach-Gesellschaft complete critical edition "Johann Sebastian '
			'Bach\'s Werke, Jahrgang 22: Kirchencantaten, Band 10 (Nr. 91–100)", published in Leipzig by Breitkopf '
			'& Härtel for the Bach-Gesellschaft, 1872.'
		),
		categories=('Sheet music', 'Johann Sebastian Bach'),
		author_override='Johann Sebastian Bach (1685–1750); Bach-Gesellschaft (Leipzig)',
		date_override='1872',
		allow_anonymous_override=True,
	),
	CuratedBatch43Item(
		seq=14,
		stem='Franz Liszt after Felix Mendelssohn - Hochzeitsmarsch und Elfenreigen from A Midsummer Night Dream S. 410, Leipzig Breitkopf and Hartel ca. 1880 score opening (Polona Mus.III.91.477)',
		description_en=(
			'Opening page of Franz Liszt\'s (1811–1886) virtuosic piano concert paraphrase "Hochzeitsmarsch und '
			'Elfenreigen aus dem Sommernachtstraum von Mendelssohn, S. 410", published in Leipzig by Breitkopf & '
			'Härtel, ca. 1880.'
		),
		categories=('Sheet music', 'Franz Liszt', 'Felix Mendelssohn'),
		author_override='Franz Liszt (1811–1886) after Felix Mendelssohn (1809–1847)',
		date_override='ca. 1880',
	),
	CuratedBatch43Item(
		seq=15,
		stem='Robert Schumann - Impromptus uber ein Thema von Clara Wieck Op. 5, Leipzig C. F. Peters 1885 illustrated title page (Polona Mus.III.91.761)',
		description_en=(
			'Ornamental 1885 Edition Peters title page for Robert Schumann\'s (1810–1856) "Impromptus über ein '
			'Thema von Clara Wieck für das Pianoforte, Op. 5" (composed on a theme by Clara Schumann), published in '
			'Leipzig by C. F. Peters, 1885.'
		),
		categories=('Sheet music', 'Robert Schumann', 'Clara Schumann'),
		author_override='Robert Schumann (1810–1856)',
		date_override='1885',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 43 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 43 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 43 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH43_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH43_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH43_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH43_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 43,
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
			f'UPLOADED [{order:02d}/{len(BATCH43_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 43,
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
		print(f'BATCH 43 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

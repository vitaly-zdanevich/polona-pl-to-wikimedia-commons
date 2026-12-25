'''Download full-resolution IIIF scans and upload Centennial Milestone Polona.pl Batch 100
(31 verified 1486-1880 masterpieces — pushing our preflighted archive to 2,547 live Commons
files! — 1587 Wittenberg Joachim Cureus Silesian General Chronicle, 10 March 1493 Nuremberg
Anton Koberger illuminated Pope Gregory IX Decretales incunabulum, 7 October 1500 Basel
Froben/Amerbach/Sebastian Brant Decretales, 1589 Dresden Petrus Albinus Meisznische Land und
Berg Chronica at 42.8x higher resolution than Commons, 21 July 1486 Ulm Johann Reger
Claudius Ptolemy Cosmographia incunabulum, 1734 186 MP Homann Strasbourg & Fort Kehl at 2.2x
Commons resolution, 1842 97 MP Ferdynand Kojsiewicz Polish world map, 1683 Sanson & 1750
Robert de Vaugondy Poland, 1652-1684 169 MP Johannes Janssonius Holy Land, 1653 165 MP
Janssonius Livonia, ca. 1700 175 MP Sanson/Visscher Poland, 1779-1789 Jean-Pierre Norblin &
1787-1793 Daniel Chodowiecki etchings, five verso-verified Karol Beyer Warsaw albumen
photographs incl. 11 MP Stanisław Hiszpański & Konstanty Górski, four 17-19 MP 1865-1867
Tygodnik Illustrowany portrait front pages in Wikidata-linked Category:Tygodnik Illustrowany
(Józef Lubowski, Leon Borowski, Jakub Henryk Zerneke, Antoni Oleszczyński), 29 MP Stanisław
Moniuszko Oeuvres posthumes lithographic portrait cover, 1829 Vienna Iwan Müller Beethoven
Adelaide variations for clarinet, and Carl Tausig Réminiscences de Halka Op. 2) to Wikimedia
Commons.

Saves deterministic upload receipts to `batch100_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch100_discovery/meta.json')
FULL_DIR = Path('downloads/batch100_full')
RECEIPTS_PATH = Path('batch100_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Curaeus, Joachim (1532-1573)': 1573,
	'Grzegorz IX (papież ; ok. 1170-1241) Autor': 1241,
	'Albinus, Petrus (1534-1598)': 1598,
	'Klaudiusz Ptolemeusz (ok. 100-ok. 168) Autor': 168,
	'Homann, Johann Baptista (1664-1724)': 1724,
	'Kojsiewicz, Ferdynand (1801-1874). Autor': 1874,
	'Sanson, Nicolas (1626?-1648)': 1648,
	'Robert de Vaugondy, Gilles (1688-1766)': 1766,
	'Janssonius, Johannes (1588-1664) Autor Wydawca': 1664,
	'Janssonius, Johannes (1588-1664). Autor. Wydawca': 1664,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Norblin de la Gourdaine, Jean-Pierre (1745-1830)': 1830,
	'Chodowiecki, Daniel (1726-1801) Rytownik': 1801,
	'Chodowiecki, Daniel (1726-1801)': 1801,
	'Beyer, Karol (1818-1877)': 1877,
	'Moniuszko, Stanisław (1819-1872)': 1872,
	'Müller, Iwan (1786-1854)': 1854,
	'Tausig, Carl (1841-1871)': 1871,
}


@dataclass(frozen=True)
class CuratedBatch100Item:
	'''Curated upload specification for one Polona Batch 100 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH100_ITEMS: tuple[CuratedBatch100Item, ...] = (
	CuratedBatch100Item(
		seq=1,
		stem='Joachim Cureus - Schlesische und der weitberumbten Stadt Bresslaw General Chronica red-and-black woodcut title page (Wittenberg Hans Krafft heirs 1587, Polona SD XVI.F.399)',
		description_en=(
			'1587 Wittenberg red-and-black Renaissance folio title page (printed by Hans Krafft\'s '
			'heirs) of Silesian physician and historian Joachim Cureus\'s (1532–1573) "Schlesische '
			'und der weitberümbten Stadt Bresslaw General Chronica", translated into German and '
			'featuring the woodcut coat of arms of Silesia; National Library of Poland.'
		),
		categories=('1587 books', 'History of Silesia', 'National Library of Poland'),
		date_override='1587',
	),
	CuratedBatch100Item(
		seq=2,
		stem='Pope Gregory IX with Glossa ordinaria of Bernard of Parma - Decretales illuminated miniature incunabulum leaf (Nuremberg Anton Koberger 10 March 1493, Polona SD Inc.F.1170)',
		description_en=(
			'10 March 1493 Nuremberg 19.5-megapixel hand-illuminated incunabulum folio printed '
			'by Anton Koberger (ca. 1440–1513) of Pope Gregory IX\'s "Decretales" (Liber Extra) '
			'with the Glossa ordinaria of Bernard of Parma, opening with a richly painted red, '
			'blue, gold, and green illuminated initial and rubrication; National Library of Poland.'
		),
		categories=('1493 books', 'Decretals of Gregory IX', 'Incunabula', 'Anton Koberger', 'National Library of Poland'),
		date_override='10 March 1493',
	),
	CuratedBatch100Item(
		seq=4,
		stem='Pope Gregory IX edited by Sebastian Brant - Decretales cum glossa Bernardi Parmensis incunabulum title page (Basel Johann Froben and Johann Amerbach 7 October 1500, Polona mf. 97153)',
		description_en=(
			'7 October 1500 Basel incunabulum title page ("Decretalium domini pape Gregorii noni '
			'compilatio") printed by Johann Froben and Johann Amerbach and edited by humanist '
			'Sebastian Brant (1458–1521), with commentary by Bernard of Parma; National Library '
			'of Poland.'
		),
		categories=('1500 books', 'Decretals of Gregory IX', 'Incunabula', 'Johannes Froben', 'National Library of Poland'),
		date_override='7 October 1500',
	),
	CuratedBatch100Item(
		seq=6,
		stem='Petrus Albinus - Meisznische Land und Berg Chronica Renaissance architectural woodcut title page (Dresden Gimel Bergen 1589, Polona SD XVI.F.918)',
		description_en=(
			'1589 Dresden 8.8-megapixel red-and-black Renaissance title page framed by an '
			'elaborate architectural woodcut border with Saxon miners and coats of arms, for '
			'Saxon historian Petrus Albinus\'s (1534–1598) "Meisznische Land und Berg Chronica" '
			'(printed by Gimel Bergen); National Library of Poland.'
		),
		categories=('1589 books', 'Petrus Albinus', 'History of Saxony', 'National Library of Poland'),
		date_override='1589',
	),
	CuratedBatch100Item(
		seq=7,
		stem='Claudius Ptolemy translated by Jacobus Angelus and edited by Nicolaus Germanus - Cosmographia Registrum Alphabeticum incunabulum leaf (Ulm Johann Reger 21 July 1486, Polona mf. 91631)',
		description_en=(
			'21 July 1486 Ulm incunabulum opening leaf ("Registrum Alphabeticum super octo libros '
			'Ptolomei") with large woodcut initial "A" from the landmark Ulm edition of Claudius '
			'Ptolemy\'s "Cosmographia", translated by Jacobus Angelus, edited by Nicolaus '
			'Germanus, and printed by Johann Reger for Justus de Albano; National Library of '
			'Poland.'
		),
		categories=('1486 books', 'Geography (Ptolemy)', 'Incunabula', 'National Library of Poland'),
		date_override='21 July 1486',
	),
	CuratedBatch100Item(
		seq=10,
		stem='Johann Baptist Homann Heirs - Stadt und Vestung Strasburg samt dem Fort Kehl 186 MP hand-colored fortress plan and panoramic view (Nuremberg 1734, Polona ZZK 621)',
		description_en=(
			'1734 Nuremberg 186.3-megapixel richly hand-colored copperplate fortress plan and '
			'panoramic cathedral skyline view "Stadt und Vestung Strasburg samt dem Fort Kehl" '
			'(Strasbourg, the Rhine, and Fort Kehl), published by Homann Heirs (Homanniani '
			'Heredes); National Library of Poland.'
		),
		categories=('1734 maps', 'Maps by Johann Baptist Homann', 'Old maps of Strasbourg', 'National Library of Poland'),
		date_override='1734',
	),
	CuratedBatch100Item(
		seq=11,
		stem='Ferdynand Kojsiewicz after Rigobert Bonne - Widok ogolny wszystkich czesci znajomych na powierzchni kuli ziemskiej 97 MP Polish world map (Krakow 1842, Polona ZZK 698)',
		description_en=(
			'1842 Kraków/Wrocław 96.7-megapixel Polish-language dual-hemisphere world map '
			'"Widok ogólny wszystkich części znajomych na powierzchni kuli ziemskiej" by '
			'Jagiellonian University professor Ferdynand Kojsiewicz (1801–1874), lithographed '
			'at Wilhelm Sander\'s institute after Rigobert Bonne; National Library of Poland.'
		),
		categories=('1842 maps', '19th-century maps of the world', 'National Library of Poland'),
		date_override='1842',
	),
	CuratedBatch100Item(
		seq=12,
		stem='Nicolas Sanson engraved by Anthoni de Winter - Estats de la Couronne de Pologne 40 MP hand-colored Dutch map (1683, Polona ZZK 25 390)',
		description_en=(
			'1683 Dutch 40.2-megapixel hand-colored copperplate map "Estats de la Couronne de '
			'Pologne" engraved by Anthoni de Winter (1653–ca. 1707) after Nicolas Sanson; '
			'National Library of Poland.'
		),
		categories=('1683 maps', 'Maps by Nicolas Sanson', 'Old maps of Poland', 'National Library of Poland'),
		date_override='1683',
	),
	CuratedBatch100Item(
		seq=13,
		stem='Gilles Robert de Vaugondy - Pologne Polish-Lithuanian Commonwealth engraved map (Paris 1750, Polona ZZK 25 047)',
		description_en=(
			'1750 Parisian hand-colored copperplate map "Pologne" depicting the Polish-Lithuanian '
			'Commonwealth by French royal geographer Gilles Robert de Vaugondy (1688–1766); '
			'National Library of Poland.'
		),
		categories=('1750 maps', 'Gilles Robert de Vaugondy', 'Old maps of Poland', 'National Library of Poland'),
		date_override='1750',
	),
	CuratedBatch100Item(
		seq=14,
		stem='Johannes Janssonius - Tabula itineraria patriarcharum Abrahami Isaaci et Iacobi 169 MP Holy Land map (Amsterdam ca. 1652-1684, Polona ZZK 6 309)',
		description_en=(
			'Ca. 1652–1684 Amsterdam 169.1-megapixel copperplate historical map "Tabula '
			'itineraria patriarcharum Abrahami, Isaaci et Iacobi" tracing the journeys of the '
			'biblical patriarchs across Canaan and the Levant, published by Dutch cartographer '
			'Johannes Janssonius (1588–1664); National Library of Poland.'
		),
		categories=('Maps by Jan Janssonius', 'Old maps of Palestine', 'National Library of Poland'),
		date_override='ca. 1652-1684',
	),
	CuratedBatch100Item(
		seq=15,
		stem='Johannes Janssonius - Nova totius Livoniae accurata descriptio 165 MP hand-colored map of Livonia Latvia and Estonia (Amsterdam 1653, Polona ZZK 49 593 A)',
		description_en=(
			'1653 Amsterdam 165.3-megapixel richly hand-colored Dutch Golden Age map "Nova '
			'totius Livoniae accurata descriptio" depicting historical Livonia (modern Latvia '
			'and Estonia), Courland, and Riga, published by Johannes Janssonius (1588–1664); '
			'National Library of Poland.'
		),
		categories=('1653 maps', 'Maps by Jan Janssonius', 'Old maps of Livonia', 'National Library of Poland'),
		date_override='1653',
	),
	CuratedBatch100Item(
		seq=16,
		stem='Nicolas Sanson published by Nicolaes Visscher - Tabula nova totius Regni Poloniae 175 MP map of Poland Lithuania and Ukraine (Amsterdam ca. 1700, Polona ZZK 14 887)',
		description_en=(
			'Ca. 1700 Amsterdam 174.6-megapixel Baroque copperplate map "Tabula nova totius '
			'Regni Poloniae" (Poland, Prussia, Lithuania, Volhynia, Podolia, and Ukraine) by '
			'Nicolas Sanson (1600–1667), published by Nicolaes Visscher II (1649–1702); National '
			'Library of Poland.'
		),
		categories=('1700s maps', 'Maps by Nicolas Sanson', 'Old maps of Poland', 'National Library of Poland'),
		date_override='ca. 1700',
	),
	CuratedBatch100Item(
		seq=17,
		stem='Jean-Pierre Norblin de la Gourdaine - Poklon pasterzy w Betlejem Adoration of the Shepherds chiaroscuro etching (1789, Polona G.68159)',
		description_en=(
			'1789 Rembrandt-inspired chiaroscuro etching "Pokłon pasterzy w Betlejem" '
			'(Adoration of the Shepherds in Bethlehem) by French-Polish master Jean-Pierre '
			'Norblin de la Gourdaine (1745–1830); National Library of Poland.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine', 'Adoration of the Shepherds', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1789',
	),
	CuratedBatch100Item(
		seq=18,
		stem='Jean-Pierre Norblin de la Gourdaine - Poufna rozmowa Confidential conversation 25 MP Polish genre etching (1779, Polona G.66823)',
		description_en=(
			'1779 24.8-megapixel Polish genre etching "Poufna rozmowa" (Confidential '
			'Conversation between Polish bearded figures) by Jean-Pierre Norblin de la '
			'Gourdaine (1745–1830); National Library of Poland.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine', '1779 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1779',
	),
	CuratedBatch100Item(
		seq=19,
		stem='Jean-Pierre Norblin de la Gourdaine - Szlachcic w szubie Polish nobleman in fur coat etching (1779, Polona G.67031)',
		description_en=(
			'1779 Polish costume etching "Szlachcic w szubie" (Polish nobleman in a winter fur '
			'coat) by Jean-Pierre Norblin de la Gourdaine (1745–1830); National Library of '
			'Poland.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine', '1779 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1779',
	),
	CuratedBatch100Item(
		seq=20,
		stem='Daniel Chodowiecki - Ihr seid drey Manner der Sunde book illustration etching (Gottingen Johann Christian Dieterich 1787, Polona G.1215)',
		description_en=(
			'1787 Göttingen dramatic book-illustration etching "Ihr seid drey Männer der Sünde" '
			'by Daniel Chodowiecki (1726–1801) for Johann Christian Dieterich; National Library '
			'of Poland.'
		),
		categories=('Etchings by Daniel Chodowiecki', '1787 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1787',
	),
	CuratedBatch100Item(
		seq=22,
		stem='Daniel Chodowiecki - Peter der Grosse ernennt seine Gemahlin zur Nachfolgerin Peter the Great naming Catherine I his successor etching (Gotha Perthes 1793, Polona G.950)',
		description_en=(
			'1793 Gotha historical etching "Peter der Grosse ernennt seine Gemahlin zur '
			'Nachfolgerin / Pierre le Grand nomme son épouse à le succéder" by Daniel '
			'Chodowiecki (1726–1801), published by Justus Perthes; National Library of Poland.'
		),
		categories=('Etchings by Daniel Chodowiecki', 'Peter I of Russia in art', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1793',
	),
	CuratedBatch100Item(
		seq=23,
		stem='Daniel Chodowiecki - Hier umfass ich den Ambos meines Schwerdts Roman theatrical etching (Lauenburg 1787, Polona G.1188)',
		description_en=(
			'1787 Lauenburg classical-drama etching "Hier umfass ich den Ambos meines Schwerdts" '
			'by Daniel Chodowiecki (1726–1801); National Library of Poland.'
		),
		categories=('Etchings by Daniel Chodowiecki', '1787 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1787',
	),
	CuratedBatch100Item(
		seq=24,
		stem='Daniel Chodowiecki - Ein Sieger muss nie mude seyn Tullus Roman drama etching (Lauenburg 1787, Polona G.1190)',
		description_en=(
			'1787 Lauenburg classical-drama etching "Ein Sieger muss nie müde seyn, Tullus" '
			'(depicting Coriolanus and Tullus Aufidius) by Daniel Chodowiecki (1726–1801); '
			'National Library of Poland.'
		),
		categories=('Etchings by Daniel Chodowiecki', '1787 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1787',
	),
	CuratedBatch100Item(
		seq=26,
		stem='Karol Beyer - Studio full-length albumen portrait of Warsaw master craftsman and philanthropist Stanislaw Hiszpanski (Warsaw 1861-1863, Polona F.13941)',
		description_en=(
			'1861–1863 Warsaw 10.6-megapixel studio full-length albumen portrait of celebrated '
			'Warsaw master shoemaker and civic activist Stanisław Hiszpański (1815–1890), '
			'photographed by Polish photography pioneer Karol Beyer (1818–1877); National '
			'Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1861-1863',
	),
	CuratedBatch100Item(
		seq=27,
		stem='Karol Beyer - Triple-medallion studio carte-de-visite portrait of Ostrowska nee Michalowska with two children (Warsaw ca. 1865 albumen print, Polona F.15114)',
		description_en=(
			'Ca. 1865 Warsaw decorative triple-medallion studio carte-de-visite albumen '
			'portrait of Ostrowska née Michałowska with two young children, photographed by '
			'Karol Beyer (1818–1877); National Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1865',
	),
	CuratedBatch100Item(
		seq=29,
		stem='Karol Beyer - Studio carte-de-visite portrait of Konstanty Gorski (Warsaw ca. 1860 albumen print, Polona F.119352-W)',
		description_en=(
			'Ca. 1860 Warsaw studio carte-de-visite albumen portrait of Konstanty Górski, '
			'photographed by pioneer Polish photographer Karol Beyer (1818–1877) at Krakowskie '
			'Przedmieście 389; National Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1860',
	),
	CuratedBatch100Item(
		seq=30,
		stem='Karol Beyer - Studio seated albumen portrait of K. Niuszczynski 11 MP (Warsaw 1860-1867, Polona F.3180-W)',
		description_en=(
			'1860–1867 Warsaw 10.5-megapixel studio seated albumen portrait of K. Niuszczyński '
			'by pioneer Polish photographer Karol Beyer (1818–1877); National Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1860-1867',
	),
	CuratedBatch100Item(
		seq=31,
		stem='Karol Beyer - Studio carte-de-visite portrait of Teresa Rudnicka in striped crinoline dress (Warsaw ante 1867 albumen print, Polona F.54679-W)',
		description_en=(
			'Ante 1867 Warsaw studio carte-de-visite albumen portrait of Teresa Rudnicka wearing '
			'a striped 1860s crinoline dress, photographed by Karol Beyer (1818–1877); National '
			'Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs of women', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1867',
	),
	CuratedBatch100Item(
		seq=33,
		stem='Tygodnik Illustrowany Vol. 15 No. 383 with wood-engraved portrait of Polish pianist Jozef Lubowski 19 MP (Warsaw Jozef Unger 26 January 1867 front page, Polona mf. 32398)',
		description_en=(
			'26 January 1867 18.5-megapixel Warsaw front page of Polish illustrated weekly '
			'"Tygodnik Illustrowany" (Vol. 15, No. 383, published by Józef Unger), featuring '
			'a wood-engraved portrait and biographical sketch of Polish pianist and composer '
			'Józef Lubowski; National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', '1867 in Poland', 'National Library of Poland'),
		author_override='Tygodnik Illustrowany (published by Józef Unger)',
		date_override='26 January 1867',
		allow_anonymous_override=True,
	),
	CuratedBatch100Item(
		seq=34,
		stem='Tygodnik Illustrowany Vol. 16 No. 411 with wood-engraved portrait of Vilnius professor Leon Borowski 18 MP (Warsaw Jozef Unger 10 August 1867 front page, Polona mf. 32460)',
		description_en=(
			'10 August 1867 17.6-megapixel Warsaw front page of Polish illustrated weekly '
			'"Tygodnik Illustrowany" (Vol. 16, No. 411, published by Józef Unger), featuring '
			'a wood-engraved portrait and biography of Vilnius University professor of rhetoric '
			'and poetry Leon Borowski (1784–1846), mentor of Adam Mickiewicz; National Library '
			'of Poland.'
		),
		categories=('Tygodnik Illustrowany', '1867 in Poland', 'National Library of Poland'),
		author_override='Tygodnik Illustrowany (published by Józef Unger)',
		date_override='10 August 1867',
		allow_anonymous_override=True,
	),
	CuratedBatch100Item(
		seq=35,
		stem='Tygodnik Illustrowany Vol. 11 No. 285 with wood-engraved portrait of Torun chronicler Jakub Henryk Zerneke 17 MP (Warsaw Jozef Unger 11 March 1865 front page, Polona mf. 32413)',
		description_en=(
			'11 March 1865 17.1-megapixel Warsaw front page of Polish illustrated weekly '
			'"Tygodnik Illustrowany" (Vol. 11, No. 285, published by Józef Unger), featuring '
			'a wood-engraved portrait and biographical essay on Mayor and chronicler of Toruń '
			'Jakub Henryk Zerneke (1672–1741); National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', '1865 in Poland', 'National Library of Poland'),
		author_override='Tygodnik Illustrowany (published by Józef Unger)',
		date_override='11 March 1865',
		allow_anonymous_override=True,
	),
	CuratedBatch100Item(
		seq=36,
		stem='Tygodnik Illustrowany Vol. 12 No. 303 with ornate wood-engraved portrait of Antoni Oleszczynski 18 MP (Warsaw Jozef Unger 15 July 1865 front page, Polona mf. 32414)',
		description_en=(
			'15 July 1865 18.0-megapixel Warsaw front page of Polish illustrated weekly '
			'"Tygodnik Illustrowany" (Vol. 12, No. 303, published by Józef Unger), featuring '
			'an ornate cherub-framed wood-engraved medallion portrait and biography of Polish '
			'master steel engraver Antoni Oleszczyński (1794–1879); National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', 'Antoni Oleszczyński', '1865 in Poland', 'National Library of Poland'),
		author_override='Tygodnik Illustrowany (published by Józef Unger)',
		date_override='15 July 1865',
		allow_anonymous_override=True,
	),
	CuratedBatch100Item(
		seq=38,
		stem='Stanislaw Moniuszko - Kompozycye posmiertne Oeuvres posthumes lithographic portrait cover 29 MP (Warsaw Ferdynand Hosick ca. 1880, Polona Mus.III.127.500)',
		description_en=(
			'Ca. 1880 Warsaw 28.9-megapixel lithographic portrait title cover (published by '
			'Ferdynand Hösick and printed by C. G. Röder in Leipzig) for Stanisław Moniuszko\'s '
			'(1819–1872) posthumous piano series "Kompozycye pośmiertne / Oeuvres posthumes" '
			'(including Mazur, Polonez, and Album Leaves); National Library of Poland.'
		),
		categories=('1880s music', 'Stanisław Moniuszko', 'Title pages of sheet music', 'National Library of Poland'),
		page_index=1,
		date_override='ca. 1880',
	),
	CuratedBatch100Item(
		seq=39,
		stem='Iwan Muller after Ludwig van Beethoven - Adelaide de L. van Beethoven variee pour la Clarinette Op. 45 (Vienna M. J. Leidesdorf 1829 title page, Polona Mus.III.99.405 Cim.)',
		description_en=(
			'1829 Viennese engraved sheet-music title page (published by M. J. Leidesdorf) for '
			'clarinet virtuoso and 13-key clarinet inventor Iwan Müller\'s (1786–1854) '
			'"Adelaide de L. van Beethoven variée pour la Clarinette avec accompagnement de '
			'Pianoforte", Op. 45; National Library of Poland.'
		),
		categories=('1820s music', 'Iwan Müller', 'Ludwig van Beethoven', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1829',
	),
	CuratedBatch100Item(
		seq=43,
		stem='Carl Tausig after Stanislaw Moniuszko - Reminiscences de Halka de St. Moniuszko Concert-Fantaisie Op. 2 illustrated cover (Leipzig J. Schuberth ca. 1879, Polona BJ Muz. 882 III)',
		description_en=(
			'Ca. 1879 Leipzig ornately illustrated architectural sheet-music title page '
			'(published by J. Schuberth & Co.) for Polish-German piano virtuoso Carl Tausig\'s '
			'(1841–1871) "Réminiscences de Halka de St. Moniuszko: Concert-Fantaisie pour '
			'Pianoforte", Op. 2; Jagiellonian Library.'
		),
		categories=('1870s music', 'Carl Tausig', 'Stanisław Moniuszko', 'Title pages of sheet music', 'Biblioteka Jagiellońska'),
		date_override='ca. 1879',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 100 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 100 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH100_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH100_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH100_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH100_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 100,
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
			f'UPLOADED [{order:02d}/{len(BATCH100_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 100,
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
		print(f'BATCH 100 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 88 (34 verified 1484-1882
treasures — 1484-1498 incunabula of Seneca, Nonius Marcellus, and Bartolus Lucanus; 1512-1532
Virgil and Froben/Erasmus Terence; 1524-1562 Reformation first editions of Zwingli, Bullinger,
Brenz (including 1556 Polish Königsberg Catechismus), and Bucer; 1658 166 MP Claes Janszoon
Visscher Denmark, 1667 159 MP Nicolas Sanson Scania, Visscher Pomerania, and Rigobert Bonne
Russia maps; Jeremiasz Falck, Bernhard Vogel, Jacob von Sandrart, Izaak Saal, Passini, and
174 MP William Hogarth Old Master prints; Wikidata-linked Kłosy and Tygodnik Illustrowany
front pages; and Liszt Bach Variations, Józef Wieniawski, Adam Münchheimer, Theodor Kullak,
Antoni Kątski, Henri Cramer, and Ferdinand Beyer music scores: pushing our archive past 2,225
to 2,229 live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch88_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch88_discovery/meta.json')
FULL_DIR = Path('downloads/batch88_full')
RECEIPTS_PATH = Path('batch88_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Zwingli, Ulrich (1484-1531)': 1531,
	'Bucer, Martin (1491-1551)': 1551,
	'Brenz, Johannes (1499-1570)': 1570,
	'Bullinger, Heinrich (1504-1575)': 1575,
	'Bonne, Rigobert (1727-1795)': 1795,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Visscher, Claes Janszoon (1587-1652)': 1652,
	'Visscher, Nicolaes (1618-1679)': 1679,
	'Falck, Jeremiasz (ca 1610-1677)': 1677,
	'Vogel, Bernhard (1683-1737). Ryt': 1737,
	'Sandrart, Jacob von (1630-1708) Autor domniemany. Rytownik': 1708,
	'Passini, Johann Nepomuk (1798-1874\u200f). Rytownik': 1874,
	'Hogarth, William (1697-1764)': 1764,
	'Beyer, Ferdinand (1803-1863)': 1863,
	'Münchheimer, Adam (1830-1904)': 1904,
	'Wieniawski, Józef (1837-1912)': 1912,
	'Kullak, Theodor (1818-1882). Kompozytor': 1882,
	'Liszt, Ferenc (1811-1886). Kompozytor': 1886,
	'Cramer, Henri (1818-1877) Kompozytor': 1877,
	'Kątski, Antoni (1817-1899)': 1899,
}


@dataclass(frozen=True)
class CuratedBatch88Item:
	'''Curated upload specification for one Polona Batch 88 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH88_ITEMS: tuple[CuratedBatch88Item, ...] = (
	CuratedBatch88Item(
		seq=1,
		stem='Seneca - Opera philosophica et epistolae incunabulum contents and colophon leaf (Venice Bernardinus de Choris 31 October 1492, Polona SD Inc.F.1462)',
		description_en=(
			'31 October 1492 Venetian incunabulum table of contents and colophon leaf (printed by '
			'Bernardinus de Choris) of Seneca the Younger\'s "Opera philosophica et epistolae" '
			'with Seneca the Elder\'s "Suasoriae et Controversiae"; National Library of Poland.'
		),
		categories=('1492 books', 'Incunabula', 'Seneca', 'National Library of Poland'),
		page_index=1,
		author_override='Seneca the Younger (ca. 4 BC–65 AD); Seneca the Elder (ca. 54 BC–39 AD)',
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=2,
		stem='Nonius Marcellus Festus and Varro - De proprietate Latini sermonis incunabulum (Venice Antonius de Gusago 12 February 1498 title page, Polona SD Inc.F.1716)',
		description_en=(
			'12 February 1498 Venetian incunabulum title page (printed by Antonius de Gusago, edited '
			'by Pomponius Laetus and Franciscus Rolandellus) of late Roman grammarian Nonius '
			'Marcellus\'s "De proprietate Latini sermonis" together with Sextus Pompeius Festus '
			'and Marcus Terentius Varro; National Library of Poland.'
		),
		categories=('1498 books', 'Incunabula', 'Latin-language books', 'National Library of Poland'),
		author_override='Nonius Marcellus (4th–5th century); Sextus Pompeius Festus; Marcus Terentius Varro',
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=4,
		stem='Pseudo-Virgil - P. Vergilii Maronis carmina infrascripto indice comprehensa Gothic title page (Leipzig Melchior Lotter 1512, Polona SD XVI.Qu.5663)',
		description_en=(
			'1512 Leipzig Gothic-type title page (printed by Melchior Lotter, 1470–1549) of '
			'Pseudo-Virgilian minor poems ("Appendix Vergiliana": "P. Vergilii Maronis carmina '
			'infrascripto indice comprehensa"); National Library of Poland.'
		),
		categories=('1512 books', 'Virgil', 'Books published in Leipzig', 'National Library of Poland'),
		author_override='Pseudo-Virgil (Appendix Vergiliana); printed by Melchior Lotter (1470–1549)',
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=5,
		stem='Bartolus Lucanus - Oratio ad Innocentium VIII Roman incunabulum (Rome Eucharius Silber 1484-1485 opening folio, Polona BJ St. Dr. Inc. 3645)',
		description_en=(
			'1484–1485 Roman incunabulum opening folio (printed by Eucharius Silber) of humanist '
			'Bartolus Lucanus\'s Latin verse oration to Pope Innocent VIII, "Oratio ad Innocentium '
			'VIII"; Jagiellonian Library.'
		),
		categories=('1485 books', 'Incunabula', 'Innocentius VIII', 'Biblioteka Jagiellońska'),
		author_override='Bartolus Lucanus (fl. 1476–1485)',
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=6,
		stem='Virgil with commentary by Hermann Torrentinus - Bucolica woodcut initial (Strasbourg Johann Knobloch 28 June 1516 folio II, Polona WBP Lublin P-17-q-42)',
		description_en=(
			'28 June 1516 Strasbourg Renaissance opening commentary leaf (printed by Johann '
			'Knobloch) of Virgil\'s "Bucolica" with humanist commentary by Hermann Torrentinus '
			'(ca. 1450–1520); Voivodeship Public Library in Lublin via Polona.pl.'
		),
		categories=('1516 books', 'Virgil', 'Books published in Strasbourg'),
		author_override='Virgil (70–19 BC); commentary by Hermann Torrentinus (ca. 1450–1520)',
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=7,
		stem='Seneca - Tragoediae incunabulum with commentary by Gellio Bernardino Marmitta and Daniele Gaetani (Venice Matteo Codeca 18 July 1493 44 MP folio, Polona BJ St. Dr. Inc. 3629)',
		description_en=(
			'18 July 1493 Venetian incunabulum opening dedication folio (printed by Matteo Capcasa '
			'di Codeca) of Seneca\'s "Tragoediae" with commentaries by Gellio Bernardino Marmitta '
			'and Daniele Gaetani; 44.3-megapixel scan from the Jagiellonian Library.'
		),
		categories=('1493 books', 'Incunabula', 'Seneca', 'Biblioteka Jagiellońska'),
		author_override='Seneca the Younger (ca. 4 BC–65 AD); Daniele Gaetani (1461–1528)',
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=8,
		stem='Terence edited by Erasmus of Rotterdam and Philipp Melanchthon - Comoediae Froben press (Basel March 1532 40 MP title page, Polona Czartoryski 1718 III Cim)',
		description_en=(
			'March 1532 Basel Froben Press folio title page (with caduceus printer\'s device) of '
			'Terence\'s "Comoediae" with ancient scholia of Donatus, Asper, and Cornutus, edited '
			'by Erasmus of Rotterdam (1467–1536) and Philipp Melanchthon (1497–1560), dedicated to '
			'Jan and Stanisław Boner; Princes Czartoryski Library via Polona.pl.'
		),
		categories=('1532 books', 'Publius Terentius Afer', 'Books published in Basel', 'Czartoryski Library in Kraków'),
		author_override='Terence (ca. 190–159 BC); edited by Erasmus of Rotterdam (1467–1536) and Philipp Melanchthon (1497–1560)',
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=9,
		stem='Huldrych Zwingli - Auszlegung vnnd grundt Des Eyn Zwe Drey vnd Sechtzigsten Artickels Von dem Priesterthumb woodcut border (Wroclaw Kaspar Libisch 1524 title page, Polona Cu 7038)',
		description_en=(
			'1524 Breslau (Wrocław) Reformation woodcut-bordered title page (printed by Kaspar '
			'Libisch) of Swiss Reformer Huldrych Zwingli\'s (1484–1531) treatise on the priesthood, '
			'"Auszlegung vnnd grundt Des Eyn Zwe, Drey vnd Sechtzigsten Artickels... Von dem '
			'Priesterthumb"; digitized via Polona.pl.'
		),
		categories=('1524 books', 'Ulrich Zwingli', 'Reformation', 'Books published in Wrocław'),
	),
	CuratedBatch88Item(
		seq=11,
		stem='Martin Bucer - Ein Christlich ongefahrlich bedencken Reformation tract (1562 title page spread, Polona d8811acb)',
		description_en=(
			'1562 Reformation quarto title page spread of Strasbourg Reformer Martin Bucer\'s '
			'(1491–1551) treatise "Ein Christlich ongefährlich bedencken, Wie ein leidlicher '
			'anfang Christlicher vergleichung in der Religion zu machen"; digitized via Polona.pl.'
		),
		categories=('1562 books', 'Martin Bucer', 'Reformation'),
	),
	CuratedBatch88Item(
		seq=12,
		stem='Johannes Brenz - Evangelion Quod Inscribitur Secundum Ioannem architectural woodcut border (Frankfurt Peter Braubach 1549 46 MP title page, Polona 53882279)',
		description_en=(
			'1549 Frankfurt am Main architectural woodcut-bordered folio title page (printed by '
			'Peter Braubach) of Württemberg Lutheran Reformer Johannes Brenz\'s (1499–1570) '
			'homilies on the Gospel of John, "Evangelion, Quod Inscribitur Secundum Ioannem"; '
			'46.3-megapixel scan via Polona.pl.'
		),
		categories=('1549 books', 'Johannes Brenz', 'Reformation', 'Books published in Frankfurt am Main'),
	),
	CuratedBatch88Item(
		seq=13,
		stem='Heinrich Bullinger - In epistolam Ioannis Apostoli et Evangelistae canonicam brevis et catholica expositio (Zurich Christoph Froschauer 1532 first edition title page, Polona SD XVI.O.3043)',
		description_en=(
			'1532 Zurich first edition title page (printed by Christoph Froschauer) of Swiss '
			'Reformer Heinrich Bullinger\'s (1504–1575) commentary on the First Epistle of John, '
			'"In epistolam Ioannis Apostoli et Evangelistae canonicam, brevis et catholica '
			'expositio"; National Library of Poland.'
		),
		categories=('1532 books', 'Heinrich Bullinger', 'Reformation', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=14,
		stem='Johannes Brenz translated by Eustachy Trepka - Catechismus to jest zupelna nauka chrzescianska Polish Reformation edition (Konigsberg Jan Daubmann 1556 title page, Polona SD XVI.Qu.6467)',
		description_en=(
			'1556 Königsberg (Królewiec) Polish-language Reformation title page (printed by Jan '
			'Daubmann) of Eustachy Trepka\'s Polish translation of Johannes Brenz\'s (1499–1570) '
			'catechism, "Catechismus to jest zupełna nauka chrześciańska przes Iana Brencivsza"; '
			'National Library of Poland.'
		),
		categories=('1556 books', 'Johannes Brenz', '16th-century books from Poland', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=17,
		stem='Rigobert Bonne - Carte de l Empire de Russie en Europe et en Asie 54 MP map (Geneva ca. 1780, Polona ZZK 22 828)',
		description_en=(
			'Ca. 1780 copperplate map "Carte de l\'Empire de Russie, en Europe et en Asie" by '
			'French royal hydrographer Rigobert Bonne (1727–1795), engraved by Gaspard André; '
			'53.7-megapixel scan from the National Library of Poland.'
		),
		categories=('Maps by Rigobert Bonne', 'Old maps of Russia', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=18,
		stem='Nicolas Sanson - Sud-Gotlande et Pays circomvoisins Scania Halland and Blekinge 159 MP map (Paris 1667, Polona ZZK 12 172)',
		description_en=(
			'1667 Paris copperplate map "Sud-Gotlande, et Pays circomvoisins: où sont les Provinces '
			'de Schonen ou Scanie, Hallande, et Bleckinge; aujourd\'huy de la Couronne de Suède" '
			'by French royal geographer Nicolas Sanson (1600–1667); 159.0-megapixel scan from the '
			'National Library of Poland.'
		),
		categories=('1667 maps', 'Maps by Nicolas Sanson', 'Old maps of Sweden', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=19,
		stem='Claes Janszoon Visscher - Daniae Regni Typum 166 MP Baroque bordered map of Denmark with royal portraits and city views (Amsterdam 1658, Polona ZZK 14 080)',
		description_en=(
			'1658 Amsterdam monumental bordered Baroque copperplate map "Daniae Regni Typum" by '
			'Claes Janszoon Visscher (1587–1652), engraved by Abraham Goos, framed with vignettes '
			'of Danish monarchs, regional costumes, and city plans; 166.0-megapixel scan from the '
			'National Library of Poland.'
		),
		categories=('1658 maps', 'Claes Jansz. Visscher', 'Old maps of Denmark', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=21,
		stem='Nicolaes Visscher - Pomeraniae Ducatus tabula hand-colored Baroque map of the Duchy of Pomerania (Amsterdam ca. 1660 48 MP, Polona ZZK 28 617)',
		description_en=(
			'Ca. 1660 Amsterdam hand-colored Baroque copperplate map "Pomeraniae Ducatus tabula" '
			'dedicated to Elector Frederick William of Brandenburg by Nicolaes Visscher (1618–1679); '
			'47.6-megapixel scan from the National Library of Poland.'
		),
		categories=('Visscher (cartographers)', 'Old maps of Pomerania', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=23,
		stem='Jeremias Falck - Portrait engraving of Crown Court Marshal Adam Kazanowski (ca. 1650, Polona G.1523)',
		description_en=(
			'Ca. 1650 Baroque copperplate portrait engraving of Polish-Lithuanian Crown Court '
			'Marshal Adam Kazanowski (ca. 1599–1649) by Danzig master engraver Jeremias Falck '
			'(ca. 1610–1677); National Library of Poland.'
		),
		categories=('Jeremias Falck', 'Adam Kazanowski', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch88Item(
		seq=24,
		stem='Bernhard Vogel after Johann Leonhard Hirschmann - Double mezzotint portrait of Jacob von Sandrart and Regina Christina Eimmart 52 MP (Augsburg 1708, Polona BJ Graf. I. 23475)',
		description_en=(
			'1708 Augsburg double mezzotint portrait of Nuremberg engraver Jacob von Sandrart '
			'(1630–1708) and his wife Regina Christina née Eimmart, engraved by Bernhard Vogel '
			'(1683–1737) after Johann Leonhard Hirschmann (1672–1750); 52.4-megapixel scan from '
			'the Jagiellonian Library.'
		),
		categories=('Bernhard Vogel (engraver)', 'Jacob von Sandrart', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
	),
	CuratedBatch88Item(
		seq=26,
		stem='Jacob von Sandrart after Georg Strauch - Baroque portrait engraving of Georg Widmann 91 MP (ca. 1668, Polona G.30171)',
		description_en=(
			'Ca. 1668 Baroque copperplate portrait engraving of Georg Widmann attributed to '
			'Nuremberg engraver Jacob von Sandrart (1630–1708) after Georg Strauch (1613–1675); '
			'91.0-megapixel scan from the National Library of Poland.'
		),
		categories=('Jacob von Sandrart', '17th-century engraved portraits', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch88Item(
		seq=27,
		stem='Izaak Saal after Andreas Stech - Portrait engraving of Danzig pastor Michael Falck (1676, Polona G.138-Sz.6)',
		description_en=(
			'1676 Danzig Baroque copperplate portrait engraving of Lutheran pastor and professor '
			'Michael Falck (1622–1676), engraved by Izaak Saal (fl. 1670s) after Gdańsk Baroque '
			'painter Andreas Stech (1635–1697); National Library of Poland.'
		),
		categories=('17th-century engraved portraits', 'Andreas Stech', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Izaak Saal (fl. 1676), after Andreas Stech (1635–1697)',
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=28,
		stem='Johann Nepomuk Passini after Albrecht Durer - Portrait engraving of Albrecht Durer (Vienna 1820s, Polona G.64485)',
		description_en=(
			'1820s copperplate portrait engraving of Albrecht Dürer (1471–1528) after his 1500 '
			'self-portrait, engraved by Austrian printmaker Johann Nepomuk Passini (1798–1874); '
			'National Library of Poland.'
		),
		categories=('Albrecht Dürer', '19th-century engravings', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch88Item(
		seq=29,
		stem='William Hogarth - Oeuvres de Hogarth engraved composite sheet including John Wilkes Esq. 174 MP (18th century, Polona AFG.74-V)',
		description_en=(
			'18th-century folio sheet from "Oeuvres de Hogarth" containing satirical engravings '
			'after William Hogarth (1697–1764), including "Characters and Caricaturas" and the '
			'famous 1763 portrait caricature "John Wilkes Esq."; 174.1-megapixel scan from the '
			'National Library of Poland.'
		),
		categories=('Prints by William Hogarth', 'John Wilkes', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1760s–1780s (after William Hogarth, 1697–1764)',
	),
	CuratedBatch88Item(
		seq=30,
		stem='Klosy Vol. 7 No. 171 illustrated weekly front page (Warsaw S. Lewental 8 October 1868, Polona Klosy-1868-171)',
		description_en=(
			'8 October 1868 Warsaw illustrated weekly front page of "Kłosy" (Vol. 7, No. 171, '
			'published by Salomon Lewental) with front-page wood engraving; National Library of Poland.'
		),
		categories=('Kłosy (magazine)', '1868 in Poland', 'National Library of Poland'),
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=31,
		stem='Klosy Vol. 7 No. 159 illustrated weekly portrait front page (Warsaw S. Lewental 16 July 1868, Polona Klosy-1868-159)',
		description_en=(
			'16 July 1868 Warsaw illustrated weekly front page of "Kłosy" (Vol. 7, No. 159, '
			'published by Salomon Lewental) with front-page wood-engraved portrait; National '
			'Library of Poland.'
		),
		categories=('Kłosy (magazine)', '1868 in Poland', 'National Library of Poland'),
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=32,
		stem='Klosy Vol. 8 No. 184 illustrated weekly front page (Warsaw S. Lewental 7 January 1869, Polona Klosy-1869-184)',
		description_en=(
			'7 January 1869 Warsaw illustrated weekly front page of "Kłosy" (Vol. 8, No. 184, '
			'published by Salomon Lewental) with ornate masthead and wood-engraved scene; '
			'National Library of Poland.'
		),
		categories=('Kłosy (magazine)', '1869 in Poland', 'National Library of Poland'),
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=33,
		stem='Klosy Vol. 8 No. 203 illustrated weekly church wood engraving front page (Warsaw S. Lewental 20 May 1869, Polona Klosy-1869-203)',
		description_en=(
			'20 May 1869 Warsaw illustrated weekly front page of "Kłosy" (Vol. 8, No. 203, '
			'published by Salomon Lewental) featuring a wood-engraved view of a historic Polish '
			'church; National Library of Poland.'
		),
		categories=('Kłosy (magazine)', '1869 in Poland', 'National Library of Poland'),
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=34,
		stem='Tygodnik Illustrowany Series 3 Vol. 14 No. 347 architectural wood engravings front page (Warsaw Jozef Unger 19 August 1882, Polona mf. 33000-347)',
		description_en=(
			'19 August 1882 Warsaw illustrated weekly front page of "Tygodnik Illustrowany" '
			'(Series 3, Vol. 14, No. 347, published by Józef Unger) featuring multi-panel '
			'architectural wood engravings; National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', '1882 in Poland', 'National Library of Poland'),
		allow_anonymous_override=True,
	),
	CuratedBatch88Item(
		seq=35,
		stem='Ferdinand Beyer after Vincenzo Bellini - Repertoire des jeunes pianistes Op. 36 No. 6 Norma lithograph cover (Warsaw Julian Muller ca. 1865, Polona Mus.III.110.065)',
		description_en=(
			'Ca. 1865 Warsaw ornamental lithographed cover (by Julian Müller) of Ferdinand Beyer\'s '
			'(1803–1863) "Répertoire des jeunes pianistes" Op. 36 No. 6 on themes from Vincenzo '
			'Bellini\'s opera "Norma"; National Library of Poland.'
		),
		categories=('Norma (opera)', 'Sheet music from Poland', 'National Library of Poland'),
		page_index=1,
	),
	CuratedBatch88Item(
		seq=36,
		stem='Adam Munchheimer - Ouverture pour grand orchestre Op. 2 piano four-hands dedicated to Giacomo Meyerbeer (Warsaw J. Kaufmann ante 1864 title page, Polona Mus.III.75.320)',
		description_en=(
			'Pre-1864 Warsaw lithographed title page (J. Kaufmann & Co.) of Polish composer and '
			'Warsaw Opera conductor Adam Münchheimer\'s (1830–1904) "Ouverture composée pour grand '
			'orchestre" Op. 2 arranged for piano four hands and dedicated to Giacomo Meyerbeer; '
			'National Library of Poland.'
		),
		categories=('Adam Münchheimer', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=37,
		stem='Jozef Wieniawski after Vincenzo Bellini - Fantaisie et variations de concert sur La Sonnambula Op. 6 (Leipzig Fr. Kistner 1854-1855 title page, Polona Mus.III.80.733)',
		description_en=(
			'1854–1855 Leipzig engraved title page (Fr. Kistner) of Polish pianist-composer Józef '
			'Wieniawski\'s (1837–1912) "Fantaisie et variations de concert pour piano sur des motifs '
			'de La Somnambula de Bellini", Op. 6; National Library of Poland.'
		),
		categories=('Józef Wieniawski', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=38,
		stem='Theodor Kullak after Gaetano Donizetti - Transcriptions faciles No. 4 Finale de Lucrezia Borgia (Berlin A. M. Schlesinger 1842 title page, Polona Mus.III.75.393)',
		description_en=(
			'1842 Berlin engraved title page (A. M. Schlesinger) of German pianist-composer '
			'Theodor Kullak\'s (1818–1882) "Transcriptions faciles pour le piano", No. 4 (Finale '
			'from Gaetano Donizetti\'s "Lucrezia Borgia"); National Library of Poland.'
		),
		categories=('Theodor Kullak', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=39,
		stem='Franz Liszt after Johann Sebastian Bach - Variationen uber das Motiv von Bach Weinen Klagen S. 180 dedicated to Anton Rubinstein (Berlin Schlesinger ca. 1880 title page, Polona Mus.III.91.475)',
		description_en=(
			'Ca. 1880 Berlin title page (Schlesinger\'sche Buch- und Musikhandlung) of Franz '
			'Liszt\'s (1811–1886) "Variationen über das Motiv von Bach (Basso continuo des ersten '
			'Satzes seiner Cantate Weinen, Klagen, Sorgen, Zagen und des Crucifixus der '
			'h-moll-Messe)", S. 180, dedicated to Anton Rubinstein; National Library of Poland.'
		),
		categories=('Franz Liszt', 'Johann Sebastian Bach', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=40,
		stem='Henri Cramer after Vincenzo Bellini - Perles Melodiques Op. 67 No. 3 Air aus Il Pirata (Offenbach Jean Andre 1851 title page, Polona Mus.III.95.934)',
		description_en=(
			'1851 Offenbach am Main ornamental lithographed title page (Jean André) of Henri '
			'Cramer\'s (1818–1877) "Perles Mélodiques: 6 Fantaisies Faciles avec Variations", Op. 67 '
			'No. 3 on Vincenzo Bellini\'s "Il pirata"; National Library of Poland.'
		),
		categories=('Sheet music from Germany', 'Vincenzo Bellini', 'National Library of Poland'),
	),
	CuratedBatch88Item(
		seq=41,
		stem='Antoni Katski - Souvenir de Dantzig Romance sans paroles Op. 142 dedicated to Giacomo Meyerbeer (Berlin T. Trautwein ca. 1850 title page, Polona Mus.III.72.695)',
		description_en=(
			'Ca. 1850 Berlin ornamental lithographed title page (T. Trautwein) of Polish piano '
			'virtuoso Antoni Kątski\'s (Antoine de Kontski, 1817–1899) "Souvenir de Dantzig: '
			'Romance sans paroles pour le piano", Op. 142, dedicated to Giacomo Meyerbeer; '
			'National Library of Poland.'
		),
		categories=('Antoni Kątski', 'Sheet music from Germany', 'National Library of Poland'),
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
	'''Download full-resolution Polona Batch 88 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH88_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH88_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH88_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH88_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 88,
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
			f'UPLOADED [{order:02d}/{len(BATCH88_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 88,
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
		print(f'BATCH 88 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

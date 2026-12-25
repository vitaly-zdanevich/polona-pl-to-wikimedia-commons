'''Download full-resolution IIIF scans and upload Polona.pl Batch 86 (31 verified 1483-1875
incunabula & Renaissance humanism — 1483 Horace/Poliziano/Landino, 1497-1519 Marsilio Ficino,
1493-1546 Johannes Trithemius, 1589 50.9 MP Marcin Kromer Polonia, 1636 Szymon Starowolski —
1644 164 MP Mercator/Blaeu Balkans, 1715 183 MP Homann Electoral Palatinate, 1748-1831 Robert
de Vaugondy / Zatta / Bew / SDUK maps, 1749 112 MP Paul Angier Hôtel de Ville de Paris,
Chodowiecki, Kielisiński, Balcewicz, 1735 John Walsh & ca. 1860 Nowakowski/Moniuszko scores,
Carlo Naya Veronese, verso-verified Giorgio Sommer Vesuvius Observatory, and 59-69 MP Félix
Bonfils Jerusalem & Baalbek albumen prints: pushing our archive to 2,171 live files) to
Wikimedia Commons.

Saves deterministic upload receipts to `batch86_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch86_discovery/meta.json')
FULL_DIR = Path('downloads/batch86_full')
RECEIPTS_PATH = Path('batch86_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Ficino, Marsilio (1433-1499)': 1499,
	'Trithemius, Johannes (1462-1516)': 1516,
	'Starowolski, Szymon (1588-1656)': 1656,
	'Kromer, Marcin (1512-1589)': 1589,
	'Mercator, Gerard (1512-1594)': 1594,
	'Naya, Carlo (1816-1882). Fotografie': 1882,
	'Kielisiński, Kajetan Wincenty (1808-1849). Rytownik': 1849,
	'Chodowiecki, Daniel (1726-1801). Rytownik': 1801,
	'Nowakowski, Józef (1800-1865)': 1865,
	'Homann, Johann Baptista (1664-1724)': 1724,
	'Robert de Vaugondy, Gilles (1688-1766). Autor': 1766,
	'Robert de Vaugondy, Didier (1723-1786). Autor Wydawca': 1786,
	'Sommer, Giorgio (1834-1914)': 1914,
	'Bonfils, Félix (1831-1885)': 1885,
}


@dataclass(frozen=True)
class CuratedBatch86Item:
	'''Curated upload specification for one Polona Batch 86 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH86_ITEMS: tuple[CuratedBatch86Item, ...] = (
	CuratedBatch86Item(
		seq=1,
		stem='Horace edited by Cristoforo Landino and Angelo Poliziano - Opera incunabulum (Venice Reynaldus de Novimagio 6 September 1483 leaf, Polona SD Inc.F.1720)',
		description_en=(
			'6 September 1483 Venetian incunabulum opening leaf ("Vita Poetae", printed by Reynaldus '
			'de Novimagio) of Horace\'s (65–8 BC) "Opera", edited with commentary by Cristoforo '
			'Landino (1425–1498) and prefaced by an ode by Angelo Poliziano (1454–1494); '
			'National Library of Poland.'
		),
		categories=('1483 books', 'Incunabula', 'Quintus Horatius Flaccus', 'Cristoforo Landino', 'National Library of Poland'),
		author_override='Horace (65–8 BC); Cristoforo Landino (1425–1498); Angelo Poliziano (1454–1494)',
		allow_anonymous_override=True,
	),
	CuratedBatch86Item(
		seq=2,
		stem='Marsilio Ficino - Epistola veritatis de institutione principis ad cardinalem Riarium woodcut border (Basel Thomas Wolff 29 March 1519 title page, Polona SD Z.A.66)',
		description_en=(
			'29 March 1519 Basel Renaissance woodcut-bordered red-and-black title page (printed by '
			'Thomas Wolff) of Florentine Neoplatonist Marsilio Ficino\'s (1433–1499) "Epistola '
			'veritatis de institutione principis ad cardinalem Riarium" together with his orations '
			'and "De officiis"; National Library of Poland.'
		),
		categories=('1519 books', 'Marsilio Ficino', 'Books published in Basel', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=3,
		stem='Marsilio Ficino - De triplici vita De vita libri tres incunabulum (Basel Johannes Amerbach 1498 title page, Polona BJ St. Dr. Inc. 213)',
		description_en=(
			'1498 Basel incunabulum title page (printed by Johannes Amerbach) of Italian Renaissance '
			'humanist Marsilio Ficino\'s (1433–1499) treatise "De triplici vita" ("De vita libri tres", '
			'Three Books on Life) with early humanist manuscript annotation; Jagiellonian Library.'
		),
		categories=('1498 books', 'Incunabula', 'Marsilio Ficino', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch86Item(
		seq=4,
		stem='Johannes Trithemius - De scriptoribus ecclesiasticis with appendices (Cologne Peter Quentel March 1546 title page, Polona SD Z.A.58)',
		description_en=(
			'March 1546 Cologne title page (printed by Peter Quentel) of Benedictine abbot and '
			'bibliographer Johannes Trithemius\'s (1462–1516) foundational bio-bibliography '
			'"De scriptoribus ecclesiasticis", with two appendices including Balthasar Werlin; '
			'National Library of Poland.'
		),
		categories=('1546 books', 'Johannes Trithemius', 'Books published in Cologne', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=5,
		stem='Johannes Trithemius - Epistolarum familiarium libri duo printer device (Hagenau Peter Braubach 1536 title page, Polona SD Z.A.59)',
		description_en=(
			'1536 Hagenau first edition title page (printed by Peter Braubach, with woodcut printer\'s '
			'device) of Benedictine scholar Johannes Trithemius\'s (1462–1516) collected letters '
			'"Epistolarum familiarium libri duo"; National Library of Poland.'
		),
		categories=('1536 books', 'Johannes Trithemius', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=6,
		stem='Johannes Trithemius - De laudibus sanctissimae Annae incunabulum (Leipzig Melchior Lotter 1500 title page, Polona BJ St. Dr. Inc. 112)',
		description_en=(
			'1500 Leipzig Gothic-type incunabulum title page (printed by Melchior Lotter) of '
			'Johannes Trithemius\'s (1462–1516) treatise in praise of Saint Anne, '
			'"De laudibus sanctissimae Annae"; Jagiellonian Library.'
		),
		categories=('1500 books', 'Incunabula', 'Johannes Trithemius', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch86Item(
		seq=7,
		stem='Johannes Trithemius - De statu et ruina monastici ordinis rubricated incunabulum (Leipzig Martin Landsberg 1493 title page, Polona BJ St. Dr. Inc. 254)',
		description_en=(
			'1493 Leipzig rubricated incunabulum title page (printed by Martin Landsberg) of '
			'Johannes Trithemius\'s (1462–1516) monastic reform treatise "De statu et ruina '
			'monastici ordinis"; Jagiellonian Library.'
		),
		categories=('1493 books', 'Incunabula', 'Johannes Trithemius', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch86Item(
		seq=8,
		stem='Marsilio Ficino - Epistolae familiares incunabulum (Nuremberg Anton Koberger 24 February 1497 title page, Polona BJ St. Dr. Inc. 214)',
		description_en=(
			'24 February 1497 Nuremberg incunabulum title page (printed by Anton Koberger) of '
			'Florentine Neoplatonist Marsilio Ficino\'s (1433–1499) collected letters '
			'"Epistolae familiares"; Jagiellonian Library.'
		),
		categories=('1497 books', 'Incunabula', 'Marsilio Ficino', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch86Item(
		seq=9,
		stem='Szymon Starowolski - Stacye zolnierskie abo w wyciaganiu ich z dobr koscielnych potrzebne przestrogi (Krakow Franciszek Cezary 1636 title page, Polona 4cba401f)',
		description_en=(
			'1636 Kraków Polish Baroque title page (printed by Franciszek Cezary) of Polish '
			'polymath, writer, and historian Szymon Starowolski\'s (1588–1656) treatise '
			'"Stacye żołnierskie abo w wyciąganiu ich z dóbr kościelnych potrzebne przestrogi"; '
			'National Library of Poland.'
		),
		categories=('1636 books', 'Szymon Starowolski', '17th-century books from Poland', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=10,
		stem='Marcin Kromer - Polonia sive De origine et rebus gestis Polonorum libri XXX 51 MP royal folio (Cologne Arnold Mylius 1589 title page, Polona 11 III Cim)',
		description_en=(
			'1589 Cologne final author-revised folio title page with Polish-Lithuanian coat-of-arms '
			'woodcut (printed by Arnold Mylius) of Prince-Bishop of Warmia Marcin Kromer\'s '
			'(1512–1589) monumental history "Polonia: sive De origine et rebus gestis Polonorum '
			'libri XXX"; 50.9-megapixel scan from Polona.pl.'
		),
		categories=('1589 books', 'Martinus Cromerus', 'Books published in Cologne', 'History of Poland'),
	),
	CuratedBatch86Item(
		seq=11,
		stem='John Bew - Russia or Moscovy in Europe copperplate map (London 1783 30 MP, Polona ZZK 23 697)',
		description_en=(
			'1783 London copperplate engraved map "Russia or Moscovy in Europe", published by John '
			'Bew (d. 1793), depicting European Russia, Poland, Crimea, and the Baltic to the Caspian '
			'Sea; National Library of Poland.'
		),
		categories=('1783 maps', 'Old maps of Russia', 'National Library of Poland'),
		author_override='John Bew (d. 1793), publisher',
		allow_anonymous_override=True,
	),
	CuratedBatch86Item(
		seq=12,
		stem='Society for the Diffusion of Useful Knowledge - Poland Polska divided into eight palatinates or woiwodies 83 MP hand-colored map (London Baldwin and Cradock 1831, Polona ZZK 26 510)',
		description_en=(
			'1831 London hand-colored steel-engraved map "Poland (Polska) divided into eight '
			'palatinates or woïwodies", engraved by J. & C. Walker and published by Baldwin & '
			'Cradock for the Society for the Diffusion of Useful Knowledge during the November '
			'Uprising; 83.4-megapixel scan from the National Library of Poland.'
		),
		categories=('1831 maps', 'Old maps of Poland', 'Society for the Diffusion of Useful Knowledge (Great Britain)', 'National Library of Poland'),
		author_override='Society for the Diffusion of Useful Knowledge; engraved by J. & C. Walker',
		allow_anonymous_override=True,
	),
	CuratedBatch86Item(
		seq=19,
		stem='Gerard Mercator and Willem Janszoon Blaeu - Walachia Servia Bulgaria Romania 164 MP hand-colored Baroque map of the Balkans (Amsterdam 1644, Polona ZZK 28 517)',
		description_en=(
			'1644 Amsterdam hand-colored Baroque copperplate map "Walachia, Servia, Bulgaria, '
			'Romania", published by Willem Janszoon Blaeu (1571–1638) and Joan Blaeu (1596–1673) '
			'after Gerardus Mercator (1512–1594), depicting the Balkans, Danube basin, and Black '
			'Sea coast; 163.7-megapixel scan from the National Library of Poland.'
		),
		categories=('1644 maps', 'Maps by Gerardus Mercator', 'Maps by Willem and Johannes Blaeu', 'Old maps of the Balkans', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=25,
		stem='Carlo Naya - Paolo Veronese Venezia in trono Gallerie dell Accademia albumen photograph (Venice ca. 1870 28 MP, Polona F.17564)',
		description_en=(
			'Ca. 1870 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Paolo '
			'Veronese\'s (1528–1588) painting "Venezia in trono" at the Gallerie dell\'Accademia '
			'in Venice; 28.2-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Paintings by Paolo Veronese', 'Gallerie dell\'Accademia (Venice)', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=28,
		stem='Franciszek Waclaw Balcewicz - Ex libris bibliothecae personalis P. F. Hilarii Pomian O.P. Baroque heraldic bookplate (ca. 1750 20 MP, Polona E.481)',
		description_en=(
			'Ca. 1750 Polish Baroque copperplate heraldic bookplate ("Ex libris bibliothecae '
			'personalis P. F. Hilarii Pomian O.P.") engraved by Franciszek Wacław Balcewicz '
			'(18th century), showing the Pomian coat of arms; National Library of Poland.'
		),
		categories=('Ex libris', '18th-century engravings', 'National Library of Poland'),
		author_override='Franciszek Wacław Balcewicz (18th century)',
		allow_anonymous_override=True,
	),
	CuratedBatch86Item(
		seq=29,
		stem='Kajetan Wincenty Kielisinski - Six Polish genre figure etchings with bagpiper Jewish merchants beggar and rat-catcher (1836 34 MP, Polona G.11388-I)',
		description_en=(
			'1836 etching plate of six Polish genre compositions (bagpiper, Jewish merchants, '
			'beggar, rat-catcher, cloaked woman, and landscape) by Kajetan Wincenty Kielisiński '
			'(1808–1849) after Jean-Pierre Norblin and Jan Feliks Piwarski; 34.3-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('Kajetan Kielisiński', '1836 etchings', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch86Item(
		seq=32,
		stem='Paul Angier after Jacques Rigaud - A View of the Town-House or Guild Hall of Paris Hotel de Ville 112 MP engraving (London Sayer and Boydell 1749, Polona G.14590)',
		description_en=(
			'1749 London copperplate architectural panorama "A View of the Town-House or Guild Hall '
			'of Paris wherein are seen at a distance Pont Mary & the Wooden Bridge called Pont '
			'Rouge" ("Veue de l\'Hôtel de Ville de Paris"), engraved by Paul Angier (fl. 1749) '
			'after Jacques Rigaud (ca. 1681–1754) and published by Robert Sayer and John Boydell; '
			'112.4-megapixel scan from the National Library of Poland.'
		),
		categories=('Hôtel de Ville de Paris', '1749 engravings', 'Jacques Rigaud', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Paul Angier (fl. 1749), after Jacques Rigaud (ca. 1681–1754)',
		allow_anonymous_override=True,
	),
	CuratedBatch86Item(
		seq=33,
		stem='Daniel Chodowiecki - Die Theilnahme La compassion copperplate engraving (1793 25 MP, Polona G.945)',
		description_en=(
			'1793 copperplate engraving "Die Theilnahme = La compassion" (No. 3) by Polish-German '
			'etcher and illustrator Daniel Nikolaus Chodowiecki (1726–1801); 25.3-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('Prints by Daniel Chodowiecki', '1793 prints', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch86Item(
		seq=37,
		stem='John Walsh - The British Musical Miscellany or the Delightful Grove Vol. IV engraved music collection (London 1735 title page, Polona Mus.I.227-IV)',
		description_en=(
			'1735 London copperplate-engraved title page (printed and sold by John Walsh, '
			'1709–1766, Catherine Street in the Strand) of "The British Musical Miscellany: or, '
			'the Delightful Grove: Being a Collection of Celebrated English, and Scotch Songs", '
			'Volume IV; National Library of Poland.'
		),
		categories=('1735 books', 'Sheet music', 'Books published in London', 'National Library of Poland'),
		author_override='John Walsh (1709–1766), publisher',
		allow_anonymous_override=True,
	),
	CuratedBatch86Item(
		seq=41,
		stem='Jozef Nowakowski after Stanislaw Moniuszko - Szumia jodly na gor szczycie romance from Halka Op. 52 (Warsaw Gustave Gebethner ca. 1860 title page, Polona Mus.III.102.098)',
		description_en=(
			'Ca. 1860 Warsaw lithographed title page (published by Gustave Gebethner & Co.) of '
			'Józef Nowakowski\'s (1800–1865) piano variations Op. 52 on "Szumią jodły na gór '
			'szczycie" from Stanisław Moniuszko\'s (1819–1872) opera "Halka", dedicated to '
			'Józef Wieniawski; National Library of Poland.'
		),
		categories=('Halka', 'Stanisław Moniuszko', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=44,
		stem='Johann Baptist Homann - Exactissima Palatinatus Ad Rhenum Tabula 183 MP hand-colored map of the Electoral Palatinate (Nuremberg ante 1715, Polona ZZK 3 618)',
		description_en=(
			'Pre-1715 Nuremberg hand-colored Baroque copperplate map "Exactissima Palatinatus Ad '
			'Rhenum Tabula" by Johann Baptist Homann (1664–1724), detailing the Electoral '
			'Palatinate on the Rhine, Bishoprics of Worms and Speyer, and Duchy of Zweibrücken; '
			'182.9-megapixel scan from the National Library of Poland.'
		),
		categories=('Maps by Johann Baptist Homann', 'Old maps of Rhineland-Palatinate', 'Electoral Palatinate', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=45,
		stem='Gilles and Didier Robert de Vaugondy - Royaume de Prusse et Prusse Royale ou Polonoise map (Paris ca. 1774 34 MP, Polona ZZK 4 965)',
		description_en=(
			'Ca. 1774 Paris copperplate engraved map "Royaume de Prusse et Prusse Royale ou '
			'Polonoise" by French royal geographers Gilles Robert de Vaugondy (1688–1766) and '
			'Didier Robert de Vaugondy (1723–1786); 34.0-megapixel scan from the National Library '
			'of Poland.'
		),
		categories=('Gilles Robert de Vaugondy', 'Old maps of Prussia', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=46,
		stem='Gilles Robert de Vaugondy - Carte de la Pologne partagee First Partition reissue of 1748 plate (ca. 1773 32 MP, Polona ZZK 31 451)',
		description_en=(
			'Hand-colored copperplate map "Carte de la Pologne : aujourd\'hui partagée entre la '
			'Russie, l\'Empereur et le Roi de Prusse", post-1772 First Partition reissue of French '
			'cartographer Gilles Robert de Vaugondy\'s (1688–1766) 1748 Polish-Lithuanian '
			'Commonwealth plate; 32.2-megapixel scan from the National Library of Poland.'
		),
		categories=('Gilles Robert de Vaugondy', 'Old maps of Poland', 'Partitions of Poland', 'National Library of Poland'),
		date_override='ca. 1773 (reissue of 1748 plate)',
	),
	CuratedBatch86Item(
		seq=47,
		stem='Didier Robert de Vaugondy - Royaume de Pologne 69 MP hand-colored French map of Poland (Paris 1762, Polona ZZK 14 663)',
		description_en=(
			'1762 Paris hand-colored copperplate map "Royaume de Pologne" by French royal '
			'cartographer Didier Robert de Vaugondy (1723–1786), engraved by J. Arrivet and '
			'E. Dussy; 68.5-megapixel scan from the National Library of Poland.'
		),
		categories=('Maps by Didier Robert de Vaugondy', '1762 maps', 'Old maps of Poland', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=48,
		stem='Antonio Zatta and Giovanni Zuliani after Rizzi Zannoni - I Palatinati di Cracowia Leczyca Sieradz Sandomir e Lublino 93 MP map (Venice 1782, Polona ZZK 22 731)',
		description_en=(
			'1782 Venice hand-colored copperplate map "I Palatinati di Cracowia, Łęczyca, Sieradz, '
			'Sandomir, e Lublino", published by Antonio Zatta (1730–1804) and engraved by Giovanni '
			'Zuliani after Giovanni Antonio Rizzi Zannoni\'s Atlas of Poland; 92.9-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('Maps by Antonio Zatta', '1782 maps', 'Old maps of Poland', 'National Library of Poland'),
		author_override='Antonio Zatta (1730–1804); engraved by Giovanni Zuliani after Giovanni Antonio Rizzi Zannoni',
		allow_anonymous_override=True,
	),
	CuratedBatch86Item(
		seq=49,
		stem='Giorgio Sommer - Vesuvio dall Osservatorio Mount Vesuvius from the Vesuvius Observatory albumen print (Naples ca. 1871, Polona F.73766-G)',
		description_en=(
			'Ca. 1871 albumen print No. 6052 "Vesuvio dall\'Osservatorio" by German-Italian '
			'photographer Giorgio Sommer (1834–1914, Naples), showing the smoking cone of Mount '
			'Vesuvius viewed from the Vesuvius Observatory (Osservatorio Vesuviano) prior to the '
			'April 1872 eruption; verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Giorgio Sommer', 'Vesuvius Observatory', 'Mount Vesuvius', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=50,
		stem='Felix Bonfils - Rue de la porte de Jaffa Jerusalem 59 MP albumen print (ca. 1875, Polona F.22693)',
		description_en=(
			'Ca. 1875 albumen photograph "Rue de la porte de Jaffa" in Jerusalem by French '
			'photographer Félix Bonfils (1831–1885), depicting street life near Jaffa Gate; '
			'verso inspected; 58.8-megapixel scan from the National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Historical photographs of Jerusalem', 'Historical images of Jaffa Gate', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=51,
		stem='Felix Bonfils - La rue Chretienne a Jerusalem Christian Quarter street 59 MP albumen print (ca. 1875, Polona F.22692)',
		description_en=(
			'Ca. 1875 albumen photograph "La rue Chrétienne à Jérusalem" by French photographer '
			'Félix Bonfils (1831–1885), depicting merchants and pedestrians along Christian Quarter '
			'Road in Ottoman Jerusalem; verso inspected; 58.7-megapixel scan from the National '
			'Library of Poland.'
		),
		categories=('Félix Bonfils', 'Historical photographs of Jerusalem', 'Christian Quarter, Jerusalem', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=52,
		stem='Felix Bonfils - Baalbek vue de l Acropole Roman sanctuary ruins 69 MP albumen print (ca. 1875, Polona F.20365)',
		description_en=(
			'Ca. 1875 panoramic albumen photograph "Balbek, vue de l\'Acropole (Syrie)" by French '
			'photographer Félix Bonfils (1831–1885), showing the Roman columns of the Temple of '
			'Jupiter and sanctuary ruins at Baalbek (modern Lebanon); 69.1-megapixel scan from the '
			'National Library of Poland.'
		),
		categories=('Baalbek (Photographs by Félix Bonfils)', 'Temple of Jupiter in Baalbek', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=53,
		stem='Felix Bonfils - Baalbek carved peristyle ceiling vault stone 68 MP albumen print (ca. 1875, Polona F.20374)',
		description_en=(
			'Ca. 1875 architectural detail albumen photograph "Balbek, pierre sculptée de la voûte '
			'du péristyle du temple (Syrie)" by French photographer Félix Bonfils (1831–1885), '
			'documenting sculpted Roman coffered stonework at Baalbek; 68.2-megapixel scan from '
			'the National Library of Poland.'
		),
		categories=('Baalbek (Photographs by Félix Bonfils)', 'Baalbek in the 19th century', 'National Library of Poland'),
	),
	CuratedBatch86Item(
		seq=54,
		stem='Felix Bonfils - Baalbek temple circulaire Temple of Venus 69 MP albumen print (ca. 1875, Polona F.20371)',
		description_en=(
			'Ca. 1875 albumen photograph "Balbek, temple circulaire (Syrie)" by French photographer '
			'Félix Bonfils (1831–1885), showing the circular Roman Temple of Venus at Baalbek '
			'(modern Lebanon); 68.9-megapixel scan from the National Library of Poland.'
		),
		categories=('Baalbek (Photographs by Félix Bonfils)', 'Temple of Venus in Baalbek', 'National Library of Poland'),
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
	'''Download full-resolution Polona Batch 86 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH86_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH86_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH86_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH86_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 86,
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
			f'UPLOADED [{order:02d}/{len(BATCH86_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 86,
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
		print(f'BATCH 86 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

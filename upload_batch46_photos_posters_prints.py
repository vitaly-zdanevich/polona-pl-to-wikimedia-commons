'''Download full-resolution IIIF scans and upload Polona.pl Batch 46 (39 museum-grade 1622-1895 historic Polish/Habsburg broadsides & theatre posters, verso-verified 19th-century European photographs, and monumental 102-260 MP Old Master & Polish Master prints: including 1697 Warsaw interregnum royal election broadside, 1772 88 MP First Partition Habsburg Patent by Johann Anton von Pergen, 1788 Kraków charity factory proclamation, 1797 Vilnius Governor Yakov Bulgakov universal, 1845 & 1847 Kraków concert posters, 1860 85 MP Lviv bilingual German/Polish Stereoscopic Exhibition poster, 1873 75 MP Kraków Offenbach Barbe-bleue poster, 1880 Warsaw Polish Painters catalog, 1895 Teatr Wielki Meyerbeer Les Huguenots poster, 14 verso-verified 1860-1895 photographs by Karol Ferdynand Lang, Karol Beyer [1861 Warsaw Municipal Delegation], Josef Löwy [1873 Vienna World's Fair], František Fridrich [Prague Týn Church & Jewish Town Hall], Józef Czechowicz [Vilnius Tuskulany & Green Bridge published by Eliza Orzeszkowa's house], August Stauda [84 MP Vienna Hofburg], hand-tinted 59 MP ca. 1885 Venice Palazzo Vendramin & St. Mark's Basilica, Adolphe Giraudon [Musée Guimet], Edward Trzemeski [1890 Lviv panorama], Walery Eljasz-Radzikowski [1893 High Tatras historians Aleksander Czołowski & Ludwik Finkel], Władysław Maleszewski [68 MP 1895 Rome Baths of Caracalla cyanotype], and 59 MP 1895 Kraków St. Barbara's Church, plus 15 prints & drawings by Jacques Callot, attributed Rembrandt [102 MP David and Jonathan], William Hogarth [172 MP 1753 Analysis of Beauty Plate II], Giovanni Battista Piranesi [253 MP Roman Forum & 260 MP Arch of Titus from the Jagiellonian Library], C. W. Griessmann, Aleksander Orłowski, Jean-Pierre Norblin de La Gourdaine [234 MP Preaching of St. John the Baptist], Michał Płoński, Kajetan Wincenty Kielisiński, and Jan Feliks Piwarski) to Wikimedia Commons.

Saves deterministic upload receipts to `batch46_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch46_photos_posters_prints/meta.json')
FULL_DIR = Path('downloads/batch46_full')
RECEIPTS_PATH = Path('batch46_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Pergen, Johann Anton von (1725-1814) Autor': 1814,
	'Bulgakov, Âkov Ivanovič (1743-1809) Autor': 1809,
	'Lang, Karol Ferdynand (1811-1906)': 1906,
	'Beyer, Karol (1818-1877)': 1877,
	'Löwy, Josef (1834-1902)': 1902,
	'Fridrich, František (1829-1892). Fotografie': 1892,
	'Czechowicz, Józef (1819-1888)': 1888,
	'Stauda, August (1861-1928)': 1928,
	'Giraudon, Adolphe (1849-1929)': 1929,
	'Trzemeski, Edward (1843-1905)': 1905,
	'Eljasz Radzikowski, Walery (1841-1905)': 1905,
	'Maleszewski, Władysław (1869-1941)': 1941,
	'Callot, Jacques (1592-1635)': 1635,
	'Rembrandt (1606-1669) Autor domniemany Rysunki': 1669,
	'Hogarth, William (1697-1764)': 1764,
	'Piranesi, Giovanni Battista (1720-1778). Ryt': 1778,
	'Griessmann, C. W. (1765-1805) Rytownik': 1805,
	'Orłowski, Aleksander (1777-1832)': 1832,
	'Norblin de la Gourdaine, Jean-Pierre (1745-1830)': 1830,
	'Płoński, Michał (1778-1812)': 1812,
	'Kielisiński, Kajetan Wincenty (1808-1849)': 1849,
	'Piwarski, Jan Feliks (1794-1859)': 1859,
}


@dataclass(frozen=True)
class CuratedBatch46Item:
	'''Curated upload specification for one Polona Batch 46 broadside, photograph, or master print.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH46_ITEMS: tuple[CuratedBatch46Item, ...] = (
	CuratedBatch46Item(
		seq=1,
		stem='Obwieszczenie do poparcia wolney elekcyey 1697 (Warsaw Piarist Press 1697 Polish-Lithuanian interregnum royal election broadside, Polona SD XVII.4.15557)',
		description_en=(
			'1697 interregnum royal election broadside printed in Warsaw at the Piarist Press ("Obwieszczenie do '
			'poparcia wolney elekcyey roku Pańskiego 1697"), issued after 5 July 1697 during the contested '
			'election following the death of King John III Sobieski.'
		),
		categories=('Broadsides', '17th-century prints'),
		date_override='1697',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=2,
		stem='Johann Anton von Pergen - Habsburg Imperial-Royal First Partition Patent in Lviv (1772 88 MP Polish-language proclamation with wax seal, Polona SD XVIII.3.3870)',
		description_en=(
			'Official First Partition of Poland Habsburg Imperial-Royal Patent issued in Lviv after 16 November '
			'1772 by Count Johann Anton von Pergen (1725–1814), First Governor and Plenipotentiary Commissioner of '
			'Galicia and Lodomeria, bearing an embossed paper-covered seal.'
		),
		categories=('Broadsides', '18th-century prints', 'Johann Anton von Pergen'),
		author_override='Johann Anton von Pergen (1725–1814)',
		date_override='1772',
	),
	CuratedBatch46Item(
		seq=3,
		stem='Obwieszczenie i prozba Dyrektorow Fabryki Sukienney w Krakowie (Krakow 1788 Enlightenment civic cloth factory charity broadside, Polona BJ St. Dr. 15111 III c)',
		description_en=(
			'Enlightenment civic broadside issued in Kraków in 1788 by the directors of the Kraków Woollen Cloth '
			'Factory established for poor relief ("Obwieszczenie i proźba Dyrektorów Fabryki Sukienney w Krakowie '
			'na fundusz Żebraków założoney"); Jagiellonian Library, Kraków.'
		),
		categories=('Broadsides', '18th-century prints', 'Biblioteka Jagiellońska'),
		date_override='1788',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=4,
		stem='Yakov Ivanovich Bulgakov - Uniwersal Litewskiego Gubernatora (Vilnius April 1797 official broadside proclamation, Polona SD XVIII.3.5693)',
		description_en=(
			'Official Polish-language broadside proclamation ("Uniwersał") issued in Vilnius after 12 April 1797 '
			'by Privy Councillor and Civil Governor of Lithuania Yakov Ivanovich Bulgakov (1743–1809).'
		),
		categories=('Broadsides', '18th-century prints', 'Yakov Bulgakov'),
		author_override='Yakov Ivanovich Bulgakov (1743–1809)',
		date_override='1797-04',
	),
	CuratedBatch46Item(
		seq=5,
		stem='Teatr Krakowski - Concert of Jozef Lubowski and comedy Kochany Dziadunio (Krakow 20 September 1845 playbill poster, Polona BJ Muz. DZS 1 27)',
		description_en=(
			'1845 Kraków Theatre playbill poster announcing the concert of Józef Lubowski (featuring works by '
			'Auber, Donizetti, and Bellini) together with the comedy "Kochany Dziadunio" on Saturday, 20 September '
			'1845; Jagiellonian Library, Kraków.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Theatre posters', 'Biblioteka Jagiellońska'),
		date_override='1845-09-20',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=6,
		stem='Krakow Charity Concert in Sala p. Knotza (Krakow 11 April 1847 musical concert poster, Polona BJ Muz. DZS 1 37)',
		description_en=(
			'1847 Kraków concert poster announcing a charity musical performance for the benefit of the local '
			'poor in Knotz\'s Hall on Sunday, 11 April 1847; Jagiellonian Library, Kraków.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Biblioteka Jagiellońska'),
		date_override='1847-04-11',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=7,
		stem='Vierte Ausstellung der beliebten Stereoscop-Bilder - Czwarta wystawa obrazow stereoskopowych (Lviv M. F. Poremba 1860 85 MP bilingual German-Polish exhibition poster, Polona 224653 IV 128)',
		description_en=(
			'Monumental bilingual German-and-Polish exhibition broadside poster printed in Lviv by M. F. Poremba '
			'in 1860 advertising the Fourth Exhibition of Stereoscopic Photographs ("Vierte Ausstellung der '
			'beliebten Stereoscop-Bilder / Czwarta wystawa ulubionych obrazów stereoskopowych"), listing views '
			'of Constantinople, Egypt, Athens, Switzerland, and Paris.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Lviv in the 1860s'),
		date_override='1860',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=8,
		stem='Teatr Krakowski - Jacques Offenbach Sinobrody (Barbe-bleue) starring H. Majeranowska (Krakow 15 June 1873 75 MP opera poster, Polona 224678 IV 1872-1873 nr 156)',
		description_en=(
			'Large-format Kraków Theatre opera poster announcing the third guest performance of Warsaw Opera '
			'soprano Honorata Majeranowska in Jacques Offenbach\'s comic opera "Sinobrody" ("Barbe-bleue" / '
			'Bluebeard) on Sunday, 15 June 1873.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Theatre posters', 'Jacques Offenbach'),
		date_override='1873-06-15',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=9,
		stem='Katalog obrazow nowoczesnych polskich malarzy w Resursie Kupieckiej (Warsaw Jan Cotty 1880 art exhibition catalog cover, Polona DZS XIXA 3a)',
		description_en=(
			'Printed cover of the 1880 Warsaw exhibition catalog of contemporary Polish painters held at the '
			'Merchants\' Resource Club ("Katalog obrazów nowoczesnych polskich malarzy, których wystawa urządzoną '
			'została w Resursie Kupieckiej"), printed in Warsaw by Jan Cotty, 1880.'
		),
		categories=('19th-century posters', 'Posters of Poland'),
		date_override='1880',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=10,
		stem='Teatr Wielki Warsaw - Giacomo Meyerbeer Hugonoci (Les Huguenots) (Warsaw Jan Cotty 28 September 1895 opera playbill poster with period advertisements, Polona DZS XIXA 6a)',
		description_en=(
			'Illustrated Warsaw Grand Theatre ("Teatr Wielki") playbill poster framed by Belle Époque commercial '
			'advertisements, announcing Giacomo Meyerbeer\'s grand opera "Hugonoci" ("Les Huguenots") on Saturday, '
			'16 (28) September 1895, printed in Warsaw by Jan Cotty.'
		),
		categories=('19th-century posters', 'Posters of Poland', 'Theatre posters', 'Les Huguenots'),
		date_override='1895-09-28',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=11,
		stem='Karol Ferdynand Lang - Lviv Chapel of Our Lady of Czestochowa (Lviv ca. 1860 albumen cabinet photograph from Widoki miasta Lwowa, Polona F.86950-W)',
		description_en=(
			'Early ca. 1860 albumen photograph of the Chapel of Our Lady of Częstochowa in Lviv ("Widoki miasta '
			'Lwowa") by Polish-Galician photographer and November Uprising veteran Karol Ferdynand Lang '
			'(1811–1906).'
		),
		categories=('Lviv in the 1860s', '19th-century photographs of Poland'),
		author_override='Karol Ferdynand Lang (1811–1906)',
		date_override='ca. 1860',
	),
	CuratedBatch46Item(
		seq=12,
		stem='Karol Beyer - Warsaw Municipal Delegation to the Viceroy 1861 (Warsaw 1861 historic group portrait photograph, Polona F.68924-W)',
		description_en=(
			'Historic 1861 group portrait photograph of the Warsaw Municipal Delegation to the Viceroy ("Delegacja '
			'Miejska do namiestnika") during the patriotic demonstrations preceding the January Uprising, by '
			'pioneering Polish photographer Karol Beyer (1818–1877).'
		),
		categories=('Karol Beyer', 'Warsaw in the 1860s', '19th-century photographs of Poland'),
		author_override='Karol Beyer (1818–1877)',
		date_override='1861',
	),
	CuratedBatch46Item(
		seq=14,
		stem='Josef Lowy - Weltausstellung 1873 Wien Nr. 269 Der Jury-Pavillon (Vienna 1873 World Fair albumen photograph, Polona F.119889-AFF.III-150)',
		description_en=(
			'Original 1873 albumen photograph of the Jury Pavilion ("Nr. 269. Der Jury-Pavillon") at the 1873 '
			'Vienna World\'s Fair ("Weltausstellung 1873") by Imperial Austrian court photographer Josef Löwy '
			'(1834–1902).'
		),
		categories=('1873 Vienna World\'s Fair', 'Josef Löwy'),
		author_override='Josef Löwy (1834–1902)',
		date_override='1873',
	),
	CuratedBatch46Item(
		seq=15,
		stem='Frantisek Fridrich - Prague Church of Our Lady before Tyn west facade (Prague ca. 1875 albumen photograph, Polona F.80763-W)',
		description_en=(
			'Ca. 1875 albumen photograph of the Gothic twin towers and west facade of the Church of Our Lady '
			'before Týn in Prague Old Town by leading Czech photographer František Fridrich (1829–1892).'
		),
		categories=('Church of Our Lady in front of Týn', 'František Fridrich', 'Prague in the 1870s'),
		author_override='František Fridrich (1829–1892)',
		date_override='ca. 1875',
	),
	CuratedBatch46Item(
		seq=16,
		stem='Jozef Czechowicz - Lasek Tuskulany near Vilnius (Vilnius ca. 1875 42 MP landscape albumen photograph, Polona F.12743-IV)',
		description_en=(
			'Large-format ca. 1875 albumen landscape photograph of Tuskulėnai (Tuskulany) grove outside Vilnius '
			'by pioneering Lithuanian-Polish photographer Józef Czechowicz (1819–1888).'
		),
		categories=('Józef Czechowicz (photographer)', 'Vilnius in the 1870s'),
		author_override='Józef Czechowicz (1819–1888)',
		date_override='ca. 1875',
	),
	CuratedBatch46Item(
		seq=19,
		stem='Frantisek Fridrich - Prague Jewish Town Hall and Old New Synagogue (Prague ca. 1880 albumen photograph, Polona F.27350-W)',
		description_en=(
			'Ca. 1880 albumen photograph of the Jewish Town Hall ("Židovská radnice") and the Gothic Old New '
			'Synagogue ("Staronová synagoga") in Prague\'s Josefov quarter by Czech photographer František '
			'Fridrich (1829–1892).'
		),
		categories=('Jewish Town Hall (Prague)', 'Old New Synagogue', 'František Fridrich', 'Prague in the 1880s'),
		author_override='František Fridrich (1829–1892)',
		date_override='ca. 1880',
	),
	CuratedBatch46Item(
		seq=20,
		stem='August Stauda - Wien Kaiserliches Burg Hofburg Palace (Vienna ca. 1880 84 MP architectural albumen photograph, Polona F.12900-IV A)',
		description_en=(
			'Monumental architectural albumen photograph of the Imperial Hofburg Palace in Vienna ("Wien, '
			'kaiserliches Burg") by Viennese architectural photographer August Stauda (1861–1928), ca. 1880.'
		),
		categories=('August Stauda', 'Hofburg', 'Vienna in the 1880s'),
		author_override='August Stauda (1861–1928)',
		date_override='ca. 1880',
	),
	CuratedBatch46Item(
		seq=22,
		stem='Jozef Czechowicz - Green Bridge over the Neris in Vilnius (Vilnius 1879-1882 albumen photograph published by Eliza Orzeszkowa House, Polona F.27373-W)',
		description_en=(
			'1879–1882 albumen photograph of the Green Bridge ("Zielony most" / "Žaliasis tiltas") across the '
			'Neris (Wilia) River with St. Raphael Church in Vilnius, photographed by Józef Czechowicz (1819–1888) '
			'and issued by Eliza Orzeszkowa\'s Vilnius publishing house ("Wydawnictwo E. Orzeszkowej i S-ki").'
		),
		categories=('Józef Czechowicz (photographer)', 'Green Bridge (Vilnius)', 'Vilnius in the 1880s'),
		author_override='Józef Czechowicz (1819–1888)',
		date_override='1879–1882',
	),
	CuratedBatch46Item(
		seq=23,
		stem='Venice - Palazzo Vendramin Calergi viewed through arcade along the Grand Canal (ca. 1885 59 MP hand-tinted photograph, Polona F.17499-V)',
		description_en=(
			'Large-format ca. 1885 hand-tinted photograph of the Renaissance Palazzo Vendramin Calergi on the '
			'Grand Canal in Venice framed through a waterfront colonnade.'
		),
		categories=('Palazzo Vendramin Calergi (Venice)', 'Venice in the 1880s'),
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=24,
		stem='Venice - St. Marks Basilica facade at night (ca. 1885 59 MP hand-tinted photograph, Polona F.17498-V)',
		description_en=(
			'Large-format ca. 1885 hand-tinted nocturnal photograph of the western facade of St. Mark\'s Basilica '
			'and the Doge\'s Palace on Piazza San Marco in Venice.'
		),
		categories=('Venice in the 1880s',),
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=25,
		stem='Adolphe Giraudon - Chinese ink landscape scroll at Musee Guimet Paris (Paris ca. 1890 fine-art albumen photograph, Polona F.19215-IIIA)',
		description_en=(
			'Ca. 1890 archival fine-art albumen photograph of a classical Chinese landscape painting at the Musée '
			'Guimet in Paris by French art photographer Adolphe Giraudon (1849–1929).'
		),
		categories=('Musée Guimet', 'Adolphe Giraudon'),
		author_override='Adolphe Giraudon (1849–1929)',
		date_override='ca. 1890',
	),
	CuratedBatch46Item(
		seq=26,
		stem='Edward Trzemeski - Panorama of Lviv from the Citadel 1890 (Lviv 1890 signed albumen photograph, Polona F.62702-II)',
		description_en=(
			'1890 panoramic albumen photograph of Lviv viewed from the Citadel hill ("Lwów z Cytadeli 1890"), '
			'photographed and signed on the verso by Lviv photographer Edward Trzemeski (1843–1905).'
		),
		categories=('Edward Trzemeski', 'Lviv in the 1890s', '19th-century photographs of Poland'),
		author_override='Edward Trzemeski (1843–1905)',
		date_override='1890',
	),
	CuratedBatch46Item(
		seq=28,
		stem='Walery Eljasz-Radzikowski - Historians Aleksander Czolowski and Ludwik Finkel on Polski Grzebien in the High Tatras (1893 alpine photograph, Polona F.9833-G)',
		description_en=(
			'1893 alpine albumen photograph of Polish historians Aleksander Czołowski (1865–1944) and Ludwik '
			'Finkel (1858–1930) resting on the rocky slopes of Polski Grzebień in the High Tatras, photographed '
			'and inscribed on the verso in Dolina Gąsienicowa by painter and mountaineer Walery Eljasz-Radzikowski '
			'(1841–1905).'
		),
		categories=('Aleksander Czołowski', 'Ludwik Finkel', 'Walery Eljasz-Radzikowski', 'High Tatra Mountains', '19th-century photographs of Poland'),
		author_override='Walery Eljasz-Radzikowski (1841–1905)',
		date_override='1893',
	),
	CuratedBatch46Item(
		seq=29,
		stem='Wladyslaw Maleszewski - Baths of Caracalla in Rome (1895 68 MP cyanotype architectural photograph, Polona F.81416-AFF.IV-17)',
		description_en=(
			'Large-format 1895 blue cyanotype photograph of the monumental ancient Roman ruins of the Baths of '
			'Caracalla ("Rzym, Termy Karakalli") by Polish artist and photographer Władysław Maleszewski '
			'(1869–1941).'
		),
		categories=('Baths of Caracalla', 'Cyanotypes', 'Rome in the 1890s', '19th-century photographs of Rome'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch46Item(
		seq=30,
		stem='St. Barbaras Church in Krakow (Krakow Verlag von Kutrzeba and Murczynski 1895 59 MP architectural photograph, Polona F.12660-F.T.IV A)',
		description_en=(
			'Large-format 1895 architectural photograph of the Gothic St. Barbara\'s Church ("Kościół św. '
			'Barbary") and its stone Ogrójec (Garden of Gethsemane) chapel in Kraków Old Town, published in '
			'Kraków by Kutrzeba & Murczyński, 1895.'
		),
		categories=('Church of St. Barbara in Kraków', 'Kraków in the 1890s', '19th-century photographs of Poland'),
		date_override='1895',
		allow_anonymous_override=True,
	),
	CuratedBatch46Item(
		seq=31,
		stem='Jacques Callot - La resurrection (1622-1629 Baroque etching, Polona G.2393-Sz.)',
		description_en=(
			'Baroque etching "La résurrection" (The Resurrection of Christ) by French master printmaker Jacques '
			'Callot (1592–1635), 1622–1629; National Library of Poland.'
		),
		categories=('Jacques Callot', '17th-century prints', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Jacques Callot (1592–1635)',
		date_override='1622–1629',
	),
	CuratedBatch46Item(
		seq=32,
		stem='Jacques Callot - Saint Jacques le Majeur (Paris Israel Henriet 1631 Baroque etching, Polona G.2475-Sz.)',
		description_en=(
			'Baroque etching "Saint Jacques le Majeur" (Saint James the Greater as pilgrim) by French printmaker '
			'Jacques Callot (1592–1635), published in Paris by Israël Henriet, 1631; National Library of Poland.'
		),
		categories=('Jacques Callot', '17th-century prints', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Jacques Callot (1592–1635)',
		date_override='1631',
	),
	CuratedBatch46Item(
		seq=33,
		stem='Attributed to Rembrandt - David and Jonathan (Pre-1669 102 MP Dutch Golden Age pen and wash drawing, Polona R.251-II)',
		description_en=(
			'17th-century Dutch pen-and-ink and brown wash biblical drawing depicting the parting of David and '
			'Jonathan ("Dawid i Jonatan"), attributed to Rembrandt van Rijn (1606–1669) or his circle, before '
			'1669; National Library of Poland (R.251/II).'
		),
		categories=('Rembrandt', 'Drawings by Rembrandt', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Attributed to Rembrandt van Rijn (1606–1669)',
		date_override='before 1669',
	),
	CuratedBatch46Item(
		seq=35,
		stem='William Hogarth - The Analysis of Beauty Plate II (London 5 March 1753 172 MP copperplate engraving, Polona G.44997-AFG.74)',
		description_en=(
			'Ultra-high-resolution 172 MP archival scan of William Hogarth\'s (1697–1764) famous satirical '
			'copperplate engraving "The Analysis of Beauty, Plate II" (Country Dance surrounded by marginal '
			'studies of proportion and expression), engraved and published in London by William Hogarth, 5 March '
			'1753; National Library of Poland.'
		),
		categories=('William Hogarth', 'Analysis of Beauty', '18th-century prints', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='William Hogarth (1697–1764)',
		date_override='1753-03-05',
	),
	CuratedBatch46Item(
		seq=36,
		stem='Giovanni Battista Piranesi - Veduta del Sito ov era l antico Foro Romano (Rome 1756-1778 253 MP Vedute di Roma etching, Polona BJ Graf. I. 11092)',
		description_en=(
			'Ultra-high-resolution 253 MP archival scan of Giovanni Battista Piranesi\'s (1720–1778) monumental '
			'"Veduta del Sito, ov\'era l\'antico Foro Romano" (View of the Roman Forum / Campo Vaccino) from '
			'"Vedute di Roma", Rome, 1756–1778; Jagiellonian Library, Kraków.'
		),
		categories=('Giovanni Battista Piranesi', 'Forum Romanum', '18th-century prints', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		author_override='Giovanni Battista Piranesi (1720–1778)',
		date_override='1756–1778',
	),
	CuratedBatch46Item(
		seq=37,
		stem='Giovanni Battista Piranesi - Veduta dell Arco di Tito (Rome 1760-1778 260 MP Vedute di Roma etching, Polona BJ Graf. I. 11096)',
		description_en=(
			'Ultra-high-resolution 260 MP archival scan of Giovanni Battista Piranesi\'s (1720–1778) monumental '
			'"Veduta dell\'Arco di Tito" (View of the Arch of Titus in Rome) from "Vedute di Roma", Rome, '
			'1760–1778; Jagiellonian Library, Kraków.'
		),
		categories=('Giovanni Battista Piranesi', 'Arch of Titus (Rome)', '18th-century prints', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		author_override='Giovanni Battista Piranesi (1720–1778)',
		date_override='1760–1778',
	),
	CuratedBatch46Item(
		seq=38,
		stem='C. W. Griessmann - Raising of Jairus Daughter (ca. 1785 95 MP chiaroscuro biblical print, Polona G.31592-WAF.295)',
		description_en=(
			'95 MP archival scan of C. W. Griessmann\'s (1765–1805) dramatic chiaroscuro biblical print depicting '
			'Christ raising Jairus\'s daughter ("Wskrzeszenie córki Jaira"), ca. 1785; National Library of Poland.'
		),
		categories=('18th-century prints', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='C. W. Griessmann (1765–1805)',
		date_override='ca. 1785',
	),
	CuratedBatch46Item(
		seq=39,
		stem='Aleksander Orlowski - Ladies and gentlemen in late 18th-century costume (ca. 1800 60 MP sepia ink and wash figure sketches, Polona R.4321-WAF.11)',
		description_en=(
			'Sheet of lively late 18th-century costume figure studies of ladies and gentlemen ("Damy i panowie, '
			'szkice postaci w strojach z końca XVIII wieku") in sepia pen and wash by Polish-Russian Romantic '
			'artist Aleksander Orłowski (1777–1832), ca. 1800; National Library of Poland.'
		),
		categories=('Aleksander Orłowski', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Aleksander Orłowski (1777–1832)',
		date_override='ca. 1800',
	),
	CuratedBatch46Item(
		seq=40,
		stem='Jean-Pierre Norblin de La Gourdaine - Portrait bust of King John III Sobieski (1774-1800 medallion etching, Polona G.67043)',
		description_en=(
			'Rembrandt-inspired medallion portrait etching traditionally identified as King John III Sobieski '
			'("Tzw. portret króla Jana III Sobieskiego") by French-Polish painter and printmaker Jean-Pierre '
			'Norblin de La Gourdaine (1745–1830), 1774–1800; National Library of Poland.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine', '18th-century prints', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Jean-Pierre Norblin de La Gourdaine (1745–1830)',
		date_override='1774–1800',
	),
	CuratedBatch46Item(
		seq=41,
		stem='Michal Plonski - Bearded old man tronie study (1802 Dutch-style etching, Polona G.23970-II)',
		description_en=(
			'1802 Rembrandt-inspired character etching of a bearded old man ("Mężczyzna z długą brodą") by Polish '
			'printmaker and draughtsman Michał Płoński (1778–1812); National Library of Poland.'
		),
		categories=('Michał Płoński', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Michał Płoński (1778–1812)',
		date_override='1802',
	),
	CuratedBatch46Item(
		seq=42,
		stem='Jean-Pierre Norblin de La Gourdaine - Preaching of St. John the Baptist (1808 234 MP master etching, Polona G.67234-Sz.4)',
		description_en=(
			'Ultra-high-resolution 234 MP archival scan of Jean-Pierre Norblin de La Gourdaine\'s (1745–1830) '
			'crowded Rembrandt-inspired master etching "Kazanie św. Jana Chrzciciela" (The Preaching of Saint '
			'John the Baptist), 1808; National Library of Poland.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Jean-Pierre Norblin de La Gourdaine (1745–1830)',
		date_override='1808',
	),
	CuratedBatch46Item(
		seq=43,
		stem='Aleksander Orlowski - Cavalry battle scene (1810-1812 80 MP Romantic wash drawing, Polona R.4311-WAF.9)',
		description_en=(
			'Dynamic 80 MP Romantic wash drawing of a Napoleonic-era cavalry clash ("Scena batalistyczna") by '
			'Aleksander Orłowski (1777–1832), 1810–1812; National Library of Poland.'
		),
		categories=('Aleksander Orłowski', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Aleksander Orłowski (1777–1832)',
		date_override='1810–1812',
	),
	CuratedBatch46Item(
		seq=44,
		stem='Kajetan Wincenty Kielisinski - Self-portrait etching 1837 (1837 39 MP etching, Polona G.66997-I)',
		description_en=(
			'1837 etched self-portrait of Polish Romantic draughtsman, engraver, and Kórnik Library librarian '
			'Kajetan Wincenty Kielisiński (1808–1849); National Library of Poland.'
		),
		categories=('Kajetan Kielisiński', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Kajetan Wincenty Kielisiński (1808–1849)',
		date_override='1837',
	),
	CuratedBatch46Item(
		seq=45,
		stem='Kajetan Wincenty Kielisinski - Portrait of Napoleon Ludwik Kamienski 1841 (1841 etching, Polona G.5945)',
		description_en=(
			'1841 etched portrait of Poznań publisher and patriot Napoleon Ludwik Kamieński (1806–1873) by '
			'Kajetan Wincenty Kielisiński (1808–1849); National Library of Poland.'
		),
		categories=('Kajetan Kielisiński', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Kajetan Wincenty Kielisiński (1808–1849)',
		date_override='1841',
	),
	CuratedBatch46Item(
		seq=46,
		stem='Jan Feliks Piwarski - Portrait of printmaker Michal Plonski (Warsaw Bank Polski Zincography 1851 portrait print, Polona G.6795-I)',
		description_en=(
			'1851 portrait zincograph of Polish printmaker Michał Płoński (1778–1812) by pioneering Polish '
			'lithographer and Warsaw University drawing professor Jan Feliks Piwarski (1794–1859), printed at '
			'the Bank Polski Zincography in Warsaw.'
		),
		categories=('Jan Feliks Piwarski', 'Michał Płoński', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Jan Feliks Piwarski (1794–1859)',
		date_override='1851',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 46 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 46 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 46 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH46_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH46_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH46_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH46_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 46,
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
			f'UPLOADED [{order:02d}/{len(BATCH46_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 46,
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
		print(f'BATCH 46 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

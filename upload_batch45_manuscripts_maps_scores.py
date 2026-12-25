'''Download full-resolution IIIF scans and upload Polona.pl Batch 45 (31 museum-grade 1464-1894 medieval illuminated manuscripts, incunabula, landmark Renaissance astronomy/optics/mathematics treatises, monumental 48-175 MP Baltic & Ukraine maps, and first/early Romantic classical music scores: including 1483 Venice Erhard Ratdolt Eusebius Chronicon with woodcut initial and Collegium Maius Kraków provenance, 1542 Paris Oronce Fine De Mundi sphaera, 1553 Basel Johannes Cuspinian, 1561 Benedykt Herbest Arithmetica linearis, 1564 Antwerp Petrus Apianus & Gemma Frisius Cosmographia, 1571 Wittenberg Johann Fleischer De iridibus, 1572 Basel first printed edition of Ibn al-Haytham/Alhazen & Witelo Opticae thesaurus, 1620 Kraków Jan Brożek Arithmetica integrorum, 1598 Venice 52 MP Prussia & Livonia map, 1638 Amsterdam 175 MP Willem Blaeu Livonia map, ca. 1712 Nuremberg 48 MP Homann Ukraine map, seven 1464-1525 illuminated/rubricated liturgical and chronicle manuscripts including the 32 MP 1482 Missale Gnesnense and the 24 MP 1506-1518 Erasmus Ciołek Pontifical from the Czartoryski Library, plus 1849-1894 scores by Czerny/Verdi, Wilhelm Popp, Josef Strauss/Offenbach, Johannes Brahms, Franz Schubert, Stephen Heller/Weber, Antonín Dvořák 1888 first-edition Op. 80 quartet & Polonaise, Gustav Lange, Josef Franz Wagner, and Edvard Grieg Solveig's Song & Piano Concerto Op. 16) to Wikimedia Commons.

Saves deterministic upload receipts to `batch45_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch45_manuscripts_maps_scores/meta.json')
FULL_DIR = Path('downloads/batch45_full')
RECEIPTS_PATH = Path('batch45_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Eusebius Caesariensis (263?-339)': 339,
	'Fine, Oronce (1494-1555)': 1555,
	'Cuspinianus, Johannes (1473-1529)': 1529,
	'Herbest, Benedykt (ok. 1531-1598) Autor': 1598,
	'Apianus, Petrus (1495-1552)': 1552,
	'Fleischer, Johann (1539-1593)': 1593,
	'Alhazen (965-1039)': 1039,
	'Brożek, Jan (1585-1652)': 1652,
	'Blaeu, Willem Jansz (1571-1638). Autor': 1638,
	'Homann, Johann Baptista (1664-1724). Autor Wydawca': 1724,
	'Czerny, Carl (1791-1857). Kompozytor': 1857,
	'Popp, Wilhelm (1828-1903)': 1903,
	'Strauss, Josef (1827-1870). Kompozytor': 1870,
	'Brahms, Johannes (1833-1897). Kompozytor': 1897,
	'Brahms, Johannes (1833-1897)': 1897,
	'Schubert, Franz (1797-1828)': 1828,
	'Heller, Stephen (1813-1888). Kompozytor': 1888,
	'Dvořák, Antonín (1841-1904). Kompozytor': 1904,
	'Dvořák, Antonín (1841-1904)': 1904,
	'Lange, Gustav (1830-1889) Kompozytor': 1889,
	'Wagner, Joseph Franz (1856-1908)': 1908,
	'Grieg, Edvard (1843-1907). Kompozytor': 1907,
	'Grieg, Edvard (1843-1907)': 1907,
}


@dataclass(frozen=True)
class CuratedBatch45Item:
	'''Curated upload specification for one Polona Batch 45 manuscript, book, map, or music score.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH45_ITEMS: tuple[CuratedBatch45Item, ...] = (
	CuratedBatch45Item(
		seq=1,
		stem='Eusebius of Caesarea - Chronicon (Venice Erhard Ratdolt 1483 incunabulum opening leaf with white-on-black woodcut initial and Collegium Maius Krakow provenance, Polona BJ St. Dr. Inc. 215)',
		description_en=(
			'Opening index folio of Eusebius of Caesarea\'s (ca. 263–339) "Chronicon" featuring Erhard Ratdolt\'s '
			'Venetian floral white-on-black woodcut initial "T" and manuscript provenance inscription of the '
			'Library of Collegium Maius, University of Kraków ("Bibliotheca Collegii Majoris Universitatis '
			'Cracoviensis"), printed in Venice by Erhard Ratdolt and Johannes Lucilius Santritter, 13 September '
			'1483; Jagiellonian Library, Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Eusebius of Caesarea', 'Biblioteka Jagiellońska'),
		page_index=6,
		author_override='Eusebius of Caesarea (ca. 263–339); printer Erhard Ratdolt (1442–1528)',
		date_override='1483-09-13',
	),
	CuratedBatch45Item(
		seq=2,
		stem='Oronce Fine - De Mundi sphaera sive cosmographia (Paris Simon de Colines 1542 Renaissance strapwork woodcut title page, Polona SD XVI.F.2179 adl.)',
		description_en=(
			'Renaissance woodcut border title page of French mathematician and cartographer Oronce Fine\'s '
			'(1494–1555) astronomical and cosmographical treatise "De Mundi sphaera, sive cosmographia, primave '
			'astronomiae parte lib. V", printed in Paris by Simon de Colines, 1542.'
		),
		categories=('16th-century books', 'Oronce Fine', 'Books about astronomy'),
		author_override='Oronce Fine (1494–1555)',
		date_override='1542',
	),
	CuratedBatch45Item(
		seq=3,
		stem='Johannes Cuspinian - De consulibus Romanorum commentarii (Basel Johannes Oporinus 1553 title page, Polona SD Z.A.140)',
		description_en=(
			'Title page with Johannes Oporinus\'s woodcut Arion printer\'s device of Austrian humanist Johannes '
			'Cuspinian\'s (1473–1529) "De consulibus Romanorum commentarii" (including Cassiodorus\'s chronicle '
			'and preface by Nikolaus Gerbel), printed in Basel by Johannes Oporinus, September 1553.'
		),
		categories=('16th-century books',),
		author_override='Johannes Cuspinian (1473–1529)',
		date_override='1553',
	),
	CuratedBatch45Item(
		seq=4,
		stem='Benedykt Herbest - Arithmetica linearis (1561 Renaissance mathematical treatise title page, Polona SD XVI.O.93)',
		description_en=(
			'Title page of Polish humanist and educator Benedykt Herbest\'s (ca. 1531–1598) treatise "Benedicti '
			'Herbesti Neapolitani Arithmetica linearis", 1561.'
		),
		categories=('16th-century books', 'Benedykt Herbest', 'Books about mathematics'),
		author_override='Benedykt Herbest (ca. 1531–1598)',
		date_override='1561',
	),
	CuratedBatch45Item(
		seq=5,
		stem='Petrus Apianus and Gemma Frisius - Cosmographia (Antwerp Birckmann 1564 title page with terrestrial globe woodcut, Polona BJ Cam. L. V. 26)',
		description_en=(
			'Title page featuring a woodcut terrestrial globe of Petrus Apianus\'s (1495–1552) "Cosmographia", '
			'edited and augmented by Dutch mathematician and cartographer Gemma Frisius (1508–1555), printed in '
			'Antwerp by Aegidius Coppenius Diesth for the heirs of Arnold Birckmann, 1564; Jagiellonian Library, '
			'Kraków.'
		),
		categories=('16th-century books', 'Petrus Apianus', 'Gemma Frisius', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Petrus Apianus (1495–1552); Gemma Frisius (1508–1555)',
		date_override='1564',
	),
	CuratedBatch45Item(
		seq=6,
		stem='Johann Fleischer - De iridibus doctrina Aristotelis et Vitellionis (Wittenberg Johann Krafft 1571 rainbow optics treatise title page, Polona SD XVI.O.6411 adl.)',
		description_en=(
			'Title page of Breslau scholar Johann Fleischer\'s (1539–1593) pioneering 1571 optical treatise on '
			'the rainbow, "De iridibus doctrina Aristotelis et Vitellionis certa methodo comprehensa", printed in '
			'Wittenberg by Johann Krafft (Johannes Crato), 1571.'
		),
		categories=('16th-century books', 'Optics', 'Books about optics'),
		author_override='Johann Fleischer (1539–1593)',
		date_override='1571',
	),
	CuratedBatch45Item(
		seq=7,
		stem='Ibn al-Haytham (Alhazen) and Witelo - Opticae thesaurus Alhazeni Arabis libri septem (Basel Episcopius 1572 first printed edition title spread edited by Friedrich Risner, Polona SD XVI.F.828)',
		description_en=(
			'Opening spread and title page of the landmark 1572 Basel first printed edition of Ibn al-Haytham\'s '
			'(Alhazen, 965–1039) "Book of Optics" alongside Polish-Silesian scholar Witelo\'s "Perspectiva": '
			'"Opticae thesaurus Alhazeni Arabis libri septem, nunc primum editi... Item Vitellonis Thuringopoloni '
			'libri X", edited by Friedrich Risner (d. 1580), Basel: Episcopius, 1572.'
		),
		categories=('16th-century books', 'Ibn al-Haytham', 'Optics', 'Books about optics'),
		author_override='Ibn al-Haytham / Alhazen (965–1039); Witelo (ca. 1230–ca. 1314); editor Friedrich Risner (d. 1580)',
		date_override='1572',
	),
	CuratedBatch45Item(
		seq=8,
		stem='Jan Brozek (Joannes Broscius) - Arithmetica integrorum (Krakow 1620 mathematical textbook title page, Polona SD XVII.2.489)',
		description_en=(
			'Title page with early provenance annotations of Polish mathematician, astronomer, and Kraków Academy '
			'rector Jan Brożek\'s (Joannes Broscius, 1585–1652) "Arithmetica integrorum", printed in Kraków at '
			'the Nowodworski Press by Maciej Jędrzejowczyk (Matthias Andreoviensis), 1620.'
		),
		categories=('17th-century books', 'Jan Brożek', 'Books about mathematics'),
		author_override='Jan Brożek (1585–1652)',
		date_override='1620',
	),
	CuratedBatch45Item(
		seq=9,
		stem='Tavola nuova di Prussia et di Livonia (Venice Heirs of Melchior Sessa 1598 copperplate map of Prussia and Livonia, Polona ZZK 14 745)',
		description_en=(
			'Venetian Renaissance copperplate map of Prussia, Pomerania, Lithuania, and Livonia ("Tavola nuova di '
			'Prussia et di Livonia") from Girolamo Ruscelli\'s Italian edition of Ptolemy\'s "Geographia", '
			'published in Venice by the Heirs of Melchior Sessa, 1598.'
		),
		categories=('Old maps of Prussia', 'Old maps of Livonia'),
		date_override='1598',
		allow_anonymous_override=True,
	),
	CuratedBatch45Item(
		seq=10,
		stem='Willem Janszoon Blaeu - Livonia vulgo Lyefland (Amsterdam 1638 monumental 175 MP copperplate map of Livonia, Estonia and Latvia, Polona ZZK 721)',
		description_en=(
			'Monumental copperplate map of historical Livonia (modern Estonia and Latvia), "Livonia vulgo '
			'Lyefland", by Dutch master cartographer Willem Janszoon Blaeu (1571–1638), Amsterdam: Willem and '
			'Joan Blaeu, 1638.'
		),
		categories=('Old maps of Livonia', 'Willem Blaeu'),
		author_override='Willem Janszoon Blaeu (1571–1638)',
		date_override='1638',
	),
	CuratedBatch45Item(
		seq=11,
		stem='Johann Baptist Homann - Ukrania quae et Terra Cosaccorum (Nuremberg ca. 1712 hand-colored baroque map of Ukraine and the Cossack lands, Polona ZZK 27 724)',
		description_en=(
			'Hand-colored baroque copperplate map of Ukraine, the Cossack Hetmanate, Podolia, Volhynia, Crimea, '
			'Moldavia, and Wallachia ("Ukrania quae et Terra Cosaccorum cum vicinis Walachiae, Moldaviae, '
			'Minorisque Tartariae Provinciis"), published in Nuremberg by Johann Baptist Homann (1664–1724), '
			'ca. 1712.'
		),
		categories=('Old maps of Ukraine', 'Maps by Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='ca. 1712',
	),
	CuratedBatch45Item(
		seq=13,
		stem='Graduale (Lesser Poland 1464 medieval illuminated musical manuscript with Gothic notation and decorated initials, Polona Rps BOZ 151)',
		description_en=(
			'Opening leaf of a 1464 medieval Latin Gradual manuscript from Lesser Poland featuring red four-line '
			'musical staves, Gothic chant notation, and red-and-black penwork initials; Zamoyski Entail Library '
			'collection at the National Library of Poland (Rps BOZ 151).'
		),
		categories=('15th-century manuscripts', 'Graduals'),
		date_override='1464',
		allow_anonymous_override=True,
	),
	CuratedBatch45Item(
		seq=14,
		stem='Missale Gnesnense (Poland ca. 1482 gold-and-polychrome illuminated opening folio with historiated initial and floral borders, Polona Rps 3305 III)',
		description_en=(
			'Richly illuminated opening folio of the ca. 1482 "Missale Gnesnense" (Gniezno Missal) in Gothic '
			'two-column script, featuring a gold-leaf historiated initial "A" ("Ad te levavi animam meam", '
			'depicting King David praying to God) and vibrant acanthus-leaf floral marginalia; National Library '
			'of Poland (Rps 3305 III).'
		),
		categories=('15th-century illuminated manuscripts', '15th-century manuscripts', 'Missals'),
		date_override='ca. 1482',
		allow_anonymous_override=True,
	),
	CuratedBatch45Item(
		seq=15,
		stem='Chronica ordinis Fratrum Minorum (1491 medieval Franciscan chronicle manuscript folio, Polona Rps 8084 II)',
		description_en=(
			'Fifteenth-century manuscript leaf from a Latin chronicle of the Franciscan Order ("Chronica ordinis '
			'Fratrum Minorum"), 1491; National Library of Poland (Rps 8084 II).'
		),
		categories=('15th-century manuscripts',),
		date_override='1491',
		allow_anonymous_override=True,
	),
	CuratedBatch45Item(
		seq=16,
		stem='Chronica Polonorum et ducatuum Slesie (ca. 1455-1495 medieval Silesian and Polish chronicle manuscript incipit folio, Polona Rps 3007 III)',
		description_en=(
			'Opening folio with calligraphic Gothic incipit ("Incipit Cronica Polonorum et ducatuum Slesie") of a '
			'15th-century Latin chronicle of Poland and the Duchies of Silesia, ca. 1455–1495; National Library '
			'of Poland (Rps 3007 III).'
		),
		categories=('15th-century manuscripts',),
		date_override='ca. 1455–1495',
		allow_anonymous_override=True,
	),
	CuratedBatch45Item(
		seq=17,
		stem='Pontificale (Poland 15th-century rubricated liturgical manuscript opening leaf with cobalt-blue initial, Polona Rps 12656 III)',
		description_en=(
			'Opening leaf of a 15th-century Polish Latin Pontifical manuscript featuring rubricated liturgical '
			'instructions and a cobalt-blue Lombardic initial "I"; National Library of Poland (Rps 12656 III).'
		),
		categories=('15th-century manuscripts', 'Pontificals'),
		date_override='15th century',
		allow_anonymous_override=True,
	),
	CuratedBatch45Item(
		seq=19,
		stem='Pontyfikal biskupa Erazma Ciolka - Erasmus Ciolek Pontifical (Krakow 1506-1518 Renaissance illuminated royal coronation folio, Polona 1212 V Rkps)',
		description_en=(
			'Full-resolution illuminated folio of the "Pontyfikał biskupa Erazma Ciołka" (Pontifical of Bishop '
			'Erasmus Ciołek), painted in Kraków between 1506 and 1518, depicting the coronation of a Polish king '
			'framed by gold-and-floral Renaissance borders with Bishop Ciołek\'s Sulima coat of arms; Princes '
			'Czartoryski Library, National Museum in Kraków (1212 V Rkps).'
		),
		categories=('16th-century illuminated manuscripts', '16th-century manuscripts', 'Pontificals', 'Czartoryski Museum'),
		date_override='1506–1518',
		allow_anonymous_override=True,
	),
	CuratedBatch45Item(
		seq=20,
		stem='Graduale de Tempore (Krakow ca. 1525 Renaissance calligraphic rubricated opening folio, Polona 3620 V Rkps)',
		description_en=(
			'Calligraphic red-ink Gothic opening leaf ("In nomine domini Ihesu...") of the ca. 1525 Kraków '
			'"Graduale de Tempore" liturgical manuscript; Princes Czartoryski Library, National Museum in Kraków '
			'(3620 V Rkps).'
		),
		categories=('16th-century manuscripts', 'Graduals', 'Czartoryski Museum'),
		date_override='ca. 1525',
		allow_anonymous_override=True,
	),
	CuratedBatch45Item(
		seq=22,
		stem='Carl Czerny after Giuseppe Verdi - Fantaisie sur des Motifs favoris de l Opera Ernani Op. 625 No. 7 (Vienna P. Mechetti 1849 piano score, Polona Mus.III.94.853)',
		description_en=(
			'Opening engraved page of Carl Czerny\'s (1791–1857) "Productions de Salon, Cahier 7: Fantaisie sur '
			'des Motifs favoris de l\'Opéra Ernani de Verdi, Op. 625, No. 7" after Giuseppe Verdi (1813–1901), '
			'published in Vienna by P. Mechetti, 1849.'
		),
		categories=('Sheet music', 'Carl Czerny', 'Ernani (opera)', 'Giuseppe Verdi'),
		author_override='Carl Czerny (1791–1857); after Giuseppe Verdi (1813–1901)',
		date_override='1849',
	),
	CuratedBatch45Item(
		seq=23,
		stem='Wilhelm Popp (H. Alberti) after Giuseppe Verdi - Bouquets de melodies des operas Op. 16 No. 11 Ernani (Hamburg A. Cranz ca. 1860 title page, Polona Mus.III.147.635)',
		description_en=(
			'Ornamental engraved title page of German composer and flutist Wilhelm Popp\'s (1828–1903, published '
			'under his pseudonym H. Alberti) "Bouquets de mélodies des opéras les plus favoris pour piano, Op. 16, '
			'No. 11: Ernani de Verdi", Hamburg: A. Cranz, ca. 1860.'
		),
		categories=('Sheet music', 'Ernani (opera)', 'Giuseppe Verdi'),
		author_override='Wilhelm Popp / H. Alberti (1828–1903); after Giuseppe Verdi (1813–1901)',
		date_override='ca. 1860',
	),
	CuratedBatch45Item(
		seq=24,
		stem='Josef Strauss after Jacques Offenbach - Blaubart-Quadrille Op. 206 (Warsaw J. Muller ca. 1870 piano score, Polona Mus.III.77.968)',
		description_en=(
			'Opening page of Josef Strauss\'s (1827–1870) "Blaubart-Quadrille, Op. 206" on themes from Jacques '
			'Offenbach\'s (1819–1880) comic opera "Barbe-bleue" (Bluebeard), published in Warsaw by J. Müller, '
			'ca. 1870.'
		),
		categories=('Sheet music', 'Josef Strauss', 'Jacques Offenbach'),
		author_override='Josef Strauss (1827–1870); after Jacques Offenbach (1819–1880)',
		date_override='ca. 1870',
	),
	CuratedBatch45Item(
		seq=25,
		stem='Johannes Brahms - Ungarische Tanze Heft 2 (Berlin N. Simrock ca. 1880 four-hand piano score title page, Polona Mus.III.85.836)',
		description_en=(
			'Original Berlin N. Simrock edition title page of Johannes Brahms\'s (1833–1897) "Ungarische Tänze" '
			'(Hungarian Dances), Book 2, for piano four hands, ca. 1880.'
		),
		categories=('Sheet music', 'Johannes Brahms'),
		author_override='Johannes Brahms (1833–1897)',
		date_override='ca. 1880',
	),
	CuratedBatch45Item(
		seq=26,
		stem='Franz Schubert - Schubert-Album Sammlung der Lieder Bd. 1 (Leipzig C. F. Peters 1884 edition by Max Friedlaender title page, Polona Mus.II.23.476)',
		description_en=(
			'Illustrated title page of the "Schubert-Album: Sammlung der Lieder für eine Singstimme mit '
			'Pianofortebegleitung, Band 1" by Franz Schubert (1797–1828), critically edited by Max Friedlaender '
			'(1852–1934), Leipzig: C. F. Peters, 1884.'
		),
		categories=('Sheet music', 'Franz Schubert'),
		author_override='Franz Schubert (1797–1828); editor Max Friedlaender (1852–1934)',
		date_override='1884',
	),
	CuratedBatch45Item(
		seq=27,
		stem='Stephen Heller after Carl Maria von Weber - Fantaisie-Etude sur Robin des Bois (Der Freischutz) Op. 127 (Warsaw Gebethner and Wolff 1886 piano score, Polona Mus.III.89.665)',
		description_en=(
			'Opening page of Hungarian-French Romantic pianist Stephen Heller\'s (1813–1888) "Fantaisie-Étude sur '
			'\'Robin des Bois\' (Der Freischütz) de Ch. M. Weber, Op. 127", published in Warsaw by Gebethner & '
			'Wolff (lithography by Mękarski), 1886.'
		),
		categories=('Sheet music', 'Stephen Heller', 'Der Freischütz'),
		author_override='Stephen Heller (1813–1888); after Carl Maria von Weber (1786–1826)',
		date_override='1886',
	),
	CuratedBatch45Item(
		seq=28,
		stem='Antonin Dvorak - String Quartet in E major Op. 80 (Berlin N. Simrock 1888 first edition parts title page, Polona Mus.III.120.177)',
		description_en=(
			'First edition parts title page of Antonín Dvořák\'s (1841–1904) String Quartet in E major, Op. 80 '
			'(published as "Quartett (E dur) No. 4", catalogued as String Quartet No. 8, B. 57), Berlin: '
			'N. Simrock, 1888.'
		),
		categories=('Sheet music', 'Antonín Dvořák'),
		author_override='Antonín Dvořák (1841–1904)',
		date_override='1888',
	),
	CuratedBatch45Item(
		seq=29,
		stem='Gustav Lange after Franz Schubert - Lieder von Franz Schubert fur das Pianoforte Op. 90 No. 11 Standchen (Berlin C. A. Challier ca. 1890 title page, Polona Mus.III.87.375)',
		description_en=(
			'Decorative lithographic title page of German composer Gustav Lange\'s (1830–1889) piano '
			'transcription "Lieder von Franz Schubert für das Pianoforte, Op. 90, No. 11: Ständchen", published '
			'in Berlin by C. A. Challier & Co., ca. 1890.'
		),
		categories=('Sheet music', 'Gustav Lange', 'Franz Schubert'),
		author_override='Gustav Lange (1830–1889); after Franz Schubert (1797–1828)',
		date_override='ca. 1890',
	),
	CuratedBatch45Item(
		seq=30,
		stem='Johannes Brahms - Piano Quartet No. 1 in G minor Op. 25 (Bonn N. Simrock ca. 1890 score opening page, Polona Mus.III.123.975)',
		description_en=(
			'Engraved opening score page of Johannes Brahms\'s (1833–1897) Piano Quartet No. 1 in G minor, Op. 25 '
			'("Quartett für Pianoforte, Violine, Viola und Violoncello"), published in Bonn by N. Simrock, '
			'ca. 1890.'
		),
		categories=('Sheet music', 'Johannes Brahms'),
		author_override='Johannes Brahms (1833–1897)',
		date_override='ca. 1890',
	),
	CuratedBatch45Item(
		seq=31,
		stem='Josef Franz Wagner - Gigerl (Lalus) March (Warsaw J. Muller 1890 illustrated lithographic sheet music cover, Polona Mus.III.79.388)',
		description_en=(
			'Illustrated Warsaw lithographic cover of Austrian bandmaster and composer Josef Franz Wagner\'s '
			'(1856–1908) march "Gigerl = Laluś: marsz na fortepian", depicting two 1890s Viennese dandies, '
			'published in Warsaw by J. Müller, 1890.'
		),
		categories=('Sheet music', 'Josef Franz Wagner'),
		author_override='Josef Franz Wagner (1856–1908)',
		date_override='1890',
	),
	CuratedBatch45Item(
		seq=32,
		stem='Antonin Dvorak - Polonaise in E-flat major for piano four hands (Leipzig C. F. Peters ca. 1890 ornamental title page, Polona Mus.III.72.429)',
		description_en=(
			'Ornamental salmon-tinted architectural title page of Antonín Dvořák\'s (1841–1904) "Polonaise pour '
			'piano à 4 mains" (B. 100), published in Leipzig by C. F. Peters, ca. 1890.'
		),
		categories=('Sheet music', 'Antonín Dvořák'),
		author_override='Antonín Dvořák (1841–1904)',
		date_override='ca. 1890',
	),
	CuratedBatch45Item(
		seq=34,
		stem='Edvard Grieg - Chanson de Solvejg (Solveigs Song from Peer Gynt) Op. 55 No. 4 (Warsaw Gebethner and Wolff 1893 piano score, Polona Mus.III.86.941)',
		description_en=(
			'Opening page of Norwegian composer Edvard Grieg\'s (1843–1907) "Chanson de Solvejg" (Solveig\'s Song '
			'from "Peer Gynt" Suite No. 2, Op. 55, No. 4), published in Warsaw by Gebethner & Wolff, 1893.'
		),
		categories=('Sheet music', 'Edvard Grieg', 'Peer Gynt (Grieg)'),
		author_override='Edvard Grieg (1843–1907)',
		date_override='1893',
	),
	CuratedBatch45Item(
		seq=35,
		stem='Edvard Grieg - Piano Concerto in A minor Op. 16 (Leipzig C. F. Peters 1894 two-color title page, Polona Mus.III.75.895)',
		description_en=(
			'Two-color red-and-black Edition Peters title page of Norwegian composer Edvard Grieg\'s (1843–1907) '
			'Piano Concerto in A minor, Op. 16 ("Konzert für Pianoforte, Op. 16"), published in Leipzig by '
			'C. F. Peters, 1894.'
		),
		categories=('Sheet music', 'Edvard Grieg'),
		author_override='Edvard Grieg (1843–1907)',
		date_override='1894',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 45 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 45 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 45 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH45_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH45_ITEMS)}] OK seq={item.seq:02d} p{item.page_index} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH45_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[item.page_index]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}_p{item.page_index}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=600)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH45_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 45,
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
			f'UPLOADED [{order:02d}/{len(BATCH45_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 45,
			'order': order,
			'seq': item.seq,
			'object_id': oid,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'page_index': item.page_index,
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
		print(f'BATCH 45 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

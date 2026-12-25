'''Download full-resolution IIIF scans and upload Polona.pl Batch 55 (31 verified 1486-1895 incunabula, Renaissance/Baroque treatises, monumental 38-248 MP antique maps, and 1825-1895 classical & Polish music scores: including 1486 Strasbourg Giovanni Sulpizio da Veroli De arte grammatica incunabulum, 1513 Leipzig Grammatica Pyladis, 1578 Frankfurt Leonard Górecki Descriptio belli Ivoniae, 1619 Rostock Franz Meier Itinerarii Italici, 1649 Kraków Wojciech Wośniowski De Materia Prima, 1659 Strasbourg Theatrum Chemicum Vol. 4, 1674 Oliwa Wojciech Tylkowski Disquisitio physica, 1717 Bautzen Adam Erdmann Mirus Lexicon Antiquitatum Ecclesiasticarum, 1561 Venice Ruscelli Prussia & Livonia, 1634 126 MP Tavernier Anjou, 1652 76 MP Merian Livonia, ca. 1670 Beauplan/Blaeu Podolia, 1686 163 MP Giacomo Cantelli Moldavia & Wallachia, ca. 1696 176 MP Schenk/Valk Neumark, ca. 1770 182 MP Brandenburg & Pomerania, 1782 94 MP Antonio Zatta Red Ruthenia/Podolia/Volhynia, 1822 248 MP Gersdorff Gdańsk/Danzig city plan, 1832 76 MP London SDUK Austrian dominions, plus scores by Friedrich Berr/Weber, Henri Herz/Donizetti & Bellini, Joseph Haydn, Alexander Fesca, Robert Schumann, August Reinhard, Felix Mendelssohn Oedipus Op. 93, Pyotr Shchurovsky Darum! Op. 45, Władysław Żeleński W Tatrach Op. 27, Salomon Jadassohn/Offenbach, and Zygmunt Noskowski Wędrowny grajek Op. 18 & Polonaise élégiaque Op. 22 No. 3) to Wikimedia Commons.

Saves deterministic upload receipts to `batch55_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch55_discovery/meta.json')
FULL_DIR = Path('downloads/batch55_full')
RECEIPTS_PATH = Path('batch55_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Tylkowski, Wojciech (1625-1695)': 1695,
	'Mirus, Adam Erdmann (1656-1727)': 1728,
	'Beauplan, Guillaume le Vasseur de (ok. 1600-1675)': 1675,
	'Cantelli, Giacomo (1643-1695)': 1695,
	'Berr, Friedrich (1794-1838)': 1838,
	'Herz, Henri (1803-1888) Kompozytor': 1888,
	'Herz, Henri (1803-1888). Kompozytor': 1888,
	'Haydn, Joseph (1732-1809)': 1809,
	'Fesca, Alexander (1820-1849). Kompozytor': 1849,
	'Schumann, Robert (1810-1856)': 1856,
	'Reinhard, August (1831-1912)': 1912,
	'Mendelssohn-Bartholdy, Felix (1809-1847)': 1847,
	'Ŝurovskij, Petr Andreevič (1850-1908). Kompozytor': 1908,
	'Żeleński, Władysław (1837-1921)': 1921,
	'Jadassohn, Salomon (1831-1902). Kompozytor': 1902,
	'Noskowski, Zygmunt (1846-1909)': 1909,
}


@dataclass(frozen=True)
class CuratedBatch55Item:
	'''Curated upload specification for one Polona Batch 55 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH55_ITEMS: tuple[CuratedBatch55Item, ...] = (
	CuratedBatch55Item(
		seq=1,
		stem='Giovanni Sulpizio da Veroli - De arte grammatica sive De octo partibus orationis (Strasbourg Johannes Gruninger 1486 Gothic-type incunabulum title page, Polona BJ St. Dr. Inc. 348)',
		description_en=(
			'Title page with early manuscript annotations of Italian Renaissance humanist Giovanni Sulpizio da Veroli\'s '
			'(Johannes Sulpitius Verulanus, fl. 1470–1490) Latin grammar "De arte grammatica, sive De octo partibus '
			'orationis" ("Grammatica Sulpitii verulani cum Vocabulario suo"), printed in Strasbourg by Johannes Grüninger '
			'in 1486; Jagiellonian Library, Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Latin grammar', 'Books about grammar', 'Biblioteka Jagiellońska'),
		author_override='Giovanni Sulpizio da Veroli (fl. 1470–1490)',
		date_override='1486',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=2,
		stem='Giovanni Francesco Boccardo Pylades - Grammatica Pyladis (Leipzig Wolfgang Stockel 1513 red-and-black woodcut title page, Polona SD XVI.Qu.1395 adl.)',
		description_en=(
			'Red-and-black Renaissance title page with a large woodcut of a teacher and pupils for Italian humanist '
			'Giovanni Francesco Boccardo\'s (Pylades Brixianus, ca. 1445–1505) "Grammatica Pyladis", printed in Leipzig '
			'by Wolfgang Stöckel (Wolfgangus Monacensis) in 1513; National Library of Poland.'
		),
		categories=('16th-century books', 'Latin grammar', 'Books about grammar'),
		author_override='Giovanni Francesco Boccardo (Pylades, ca. 1445–1505)',
		date_override='1513',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=4,
		stem='Leonard Gorecki - Descriptio belli Ivoniae voivodae Valachiae (Frankfurt Andreas Wechel 1578 first edition title page, Polona SD XVI.O.329 adl.)',
		description_en=(
			'First-edition 1578 title page of Polish historian Leonard Górecki\'s (ca. 1530–after 1582) Latin chronicle '
			'"Descriptio belli Ivoniae, voivodae Valachiae", recounting the 1574 campaign of Moldavian Prince John III '
			'the Terrible (Ion Vodă cel Cumplit) against the Ottoman Empire, printed in Frankfurt am Main by Andreas '
			'Wechel in 1578; National Library of Poland.'
		),
		categories=('16th-century books',),
		author_override='Leonard Górecki (ca. 1530–after 1582)',
		date_override='1578',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=5,
		stem='Franz Meier - Itinerarii Italici politica ac historica descriptio (Rostock Richel Press 1619 ornamental woodcut-bordered title page, Polona SD XVII.3.16687)',
		description_en=(
			'Ornamental woodcut-bordered title page of Franz Meier\'s political and historical travel account of Italy, '
			'"Itinerarii Italici... politica ac historica descriptio", printed in Rostock in 1619; National Library of Poland.'
		),
		categories=('17th-century books',),
		author_override='Franz Meier (fl. 1619)',
		date_override='1619',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=6,
		stem='Wojciech Karol Wosniowski - Quaestio Physica De Materia Prima (Krakow Franciszek Cezary 1649 Jagiellonian University disputation title page, Polona BJ St. Dr. 53410 I)',
		description_en=(
			'Title page of Kraków scholar Wojciech Karol Wośniowski\'s natural philosophy disputation "Quaestio Physica: '
			'De Materia Prima" at the Jagiellonian University, printed in Kraków by Franciszek Cezary in 1649; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Books about physics', 'Biblioteka Jagiellońska'),
		author_override='Wojciech Karol Wośniowski (fl. 1649)',
		date_override='1649',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=7,
		stem='Theatrum Chemicum Vol. 4 praecipuos selectorum auctorum tractatus de chemiae et lapidis philosophici (Strasbourg Eberhard Zetzner Heirs 1659 title page, Polona SD XVII.3.12044 IV)',
		description_en=(
			'Title page of Volume 4 of the landmark early modern alchemical compendium "Theatrum Chemicum, praecipuos '
			'selectorum auctorum tractatus de chemiae et lapidis philosophici antiquitate", published in Strasbourg '
			'(Argentorati) by the heirs of Eberhard Zetzner in 1659; National Library of Poland.'
		),
		categories=('17th-century books', 'Books about alchemy', 'Theatrum Chemicum'),
		author_override='Eberhard Zetzner Heirs (Strasbourg, 1659)',
		date_override='1659',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=10,
		stem='Wojciech Tylkowski - Disquisitio physica ostenti duorum puerorum in Lithuania (Oliwa Cistercian Monastery Press 1674 title page, Polona SD XVII.1.95)',
		description_en=(
			'Title page of Polish Jesuit polymath Wojciech Tylkowski\'s (1625–1695) treatise "Disquisitio physica '
			'ostenti duorum puerorum" concerning two prodigy children exhibited in Vilnius in 1673, dedicated to Bishop '
			'Mikołaj Stefan Pac and printed at the Oliwa Cistercian Monastery Press in 1674; National Library of Poland.'
		),
		categories=('17th-century books', 'Books about physics'),
		author_override='Wojciech Tylkowski (1625–1695)',
		date_override='1674',
	),
	CuratedBatch55Item(
		seq=12,
		stem='Adam Erdmann Mirus - Lexicon Antiquitatum Ecclesiasticarum (Bautzen David Richter 1717 red-and-black title page, Polona BJ St. Dr. 910436 I)',
		description_en=(
			'Red-and-black Baroque title page of German lexicographer and Zittau Gymnasium vice-rector Adam Erdmann '
			'Mirus\'s (1656–1728) ecclesiastical encyclopedia "Lexicon Antiquitatum Ecclesiasticarum", published in '
			'Bautzen (Budissin) by David Richter in 1717; Jagiellonian Library, Kraków.'
		),
		categories=('18th-century books', 'Biblioteka Jagiellońska'),
		author_override='Adam Erdmann Mirus (1656–1728)',
		date_override='1717',
	),
	CuratedBatch55Item(
		seq=13,
		stem='Girolamo Ruscelli - Tavola nuova di Prussia et di Livonia (Venice Vincenzo Valgrisi 1561 38 MP Renaissance copperplate map of Prussia and Livonia, Polona ZZK 14 746)',
		description_en=(
			'High-resolution 38-megapixel scan of the 1561 Venetian Renaissance copperplate map "Tavola nuova di '
			'Prussia et di Livonia" from Girolamo Ruscelli\'s Italian edition of Ptolemy\'s Geographia, printed in '
			'Venice by Vincenzo Valgrisi in 1561; National Library of Poland.'
		),
		categories=('Old maps of Prussia', 'Old maps of Livonia'),
		author_override='Girolamo Ruscelli (ca. 1518–1566); Vincenzo Valgrisi',
		date_override='1561',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=15,
		stem='Melchior Tavernier - Carte du Duche d Anjou (1634 126 MP Baroque engraved map of the Duchy of Anjou in France, Polona ZZK 10 541)',
		description_en=(
			'High-resolution 126-megapixel scan of the 1634 Baroque engraved regional map of the Duchy of Anjou '
			'("Carte du Duché d\'Anjou") published by royal French cartographer Melchior Tavernier (1594–1665); '
			'National Library of Poland.'
		),
		categories=('Old maps of Anjou', 'Old maps of France'),
		author_override='Melchior Tavernier (1594–1665)',
		date_override='1634',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=16,
		stem='Matthaus Merian Heirs - Livonia vulgo Lyefland (Frankfurt am Main 1652 76 MP engraved map of Livonia, Polona ZZK 4 399)',
		description_en=(
			'High-resolution 76-megapixel scan of the 1652 Frankfurt engraved map of historic Livonia ("Livonia vulgo '
			'Lyefland", modern Latvia and Estonia), published by the heirs of Matthäus Merian; National Library of Poland.'
		),
		categories=('Old maps of Livonia',),
		author_override='Matthäus Merian Heirs (Frankfurt am Main, 1652)',
		date_override='1652',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=17,
		stem='Guillaume Le Vasseur de Beauplan and Joan Blaeu - Ukrainae pars quae Podolia palatinatus vulgo dicitur (Amsterdam ca. 1670 hand-colored map of Podolia, Polona ZZK 1 545)',
		description_en=(
			'Hand-colored Dutch Golden Age map of the Podolian Voivodeship ("Ukrainae pars, quae Podolia palatinatus '
			'vulgo dicitur") surveyed by French engineer Guillaume Le Vasseur de Beauplan (ca. 1600–1675) and published '
			'in Amsterdam by Joan Blaeu around 1670; National Library of Poland.'
		),
		categories=('Old maps of Ukraine', 'Podolia', 'Joan Blaeu'),
		author_override='Guillaume Le Vasseur de Beauplan (ca. 1600–1675); Joan Blaeu (1596–1673)',
		date_override='ca. 1670',
	),
	CuratedBatch55Item(
		seq=18,
		stem='Giacomo Cantelli da Vignola - Descritione delli principati della Moldavia e Valachia (Rome Giovanni Giacomo de Rossi 1686 163 MP Baroque map of Moldavia and Wallachia, Polona ZZK 18 607)',
		description_en=(
			'High-resolution 163-megapixel scan of Italian cartographer Giacomo Cantelli da Vignola\'s (1643–1695) '
			'Baroque copperplate map "Descritione delli principati della Moldavia e Valachia", published in Rome by '
			'Giovanni Giacomo de Rossi in 1686; National Library of Poland.'
		),
		categories=('Old maps of Moldova', 'Old maps of Wallachia', 'Old maps of Romania', 'Giacomo Cantelli da Vignola'),
		author_override='Giacomo Cantelli da Vignola (1643–1695)',
		date_override='1686',
	),
	CuratedBatch55Item(
		seq=20,
		stem='Peter Schenk and Gerard Valk - Marchia Nova vulgo New Marck in Marchia Brandenburg (Amsterdam ca. 1696 176 MP hand-colored map of Neumark, Polona ZZK 46 448 A)',
		description_en=(
			'High-resolution 176-megapixel scan of the hand-colored Dutch copperplate map of Neumark (Nowa Marchia) '
			'in Brandenburg, "Marchia Nova vulgo New Marck in March. Brandenburg", published in Amsterdam by Peter '
			'Schenk and Gerard Valk around 1696; National Library of Poland.'
		),
		categories=('Old maps of Brandenburg', 'Old maps of Poland'),
		author_override='Peter Schenk (1660–1711); Gerard Valk (1652–1726)',
		date_override='ca. 1696',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=22,
		stem='Die Marck Brandenburg samt Hertzogthum Pommern heraldic crest and cartographic sheet (Berlin ca. 1770 182 MP engraving, Polona ZZK 3 310)',
		description_en=(
			'High-resolution 182-megapixel scan of an eighteenth-century Berlin heraldic and cartographic engraving '
			'displaying the coats of arms and territories of Brandenburg, Pomerania, Bayreuth, and Ansbach ("Die Marck '
			'Brandenburg samt Hertzogthum Pommern"), ca. 1770; National Library of Poland.'
		),
		categories=('Old maps of Brandenburg', 'Old maps of Pomerania'),
		author_override='Anonymous Berlin engraver (ca. 1770)',
		date_override='ca. 1770',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=23,
		stem='Antonio Zatta - Li Palatinati della Russia Rossa Podolia e Wolhynia (Venice 1782 94 MP hand-colored map of Red Ruthenia Podolia and Volhynia, Polona ZZK 22 733)',
		description_en=(
			'High-resolution 94-megapixel scan of Venetian publisher Antonio Zatta\'s (1722–1804) hand-colored map '
			'"Li Palatinati della Russia Rossa, Podolia e Wolhynia" (after Rizzi Zannoni\'s Atlas of Poland), published '
			'in Venice in 1782; National Library of Poland.'
		),
		categories=('Old maps of Ukraine', 'Old maps of Poland', 'Podolia', 'Volhynia', 'Antonio Zatta'),
		author_override='Antonio Zatta (1722–1804)',
		date_override='1782',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=24,
		stem='A. Gersdorff - Grundriss der Westpreussischen See Handlungs Stadt und Vestung Danzig (1822 248 MP hand-colored city and fortress plan of Gdansk, Polona ZZK 5 188)',
		description_en=(
			'Monumental 248-megapixel scan of the 1822 hand-colored street and bastion-fortification plan of Gdańsk '
			'(Danzig), "Grundriss der Westpreussischen See Handlungs Stadt und Vestung Danzig", drafted by A. Gersdorff '
			'in 1822; National Library of Poland.'
		),
		categories=('Old maps of Gdańsk', 'Old maps of Prussia'),
		author_override='A. Gersdorff (1822)',
		date_override='1822',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=25,
		stem='Baldwin and Cradock SDUK - Germany IV Austrian Dominions I Bohemia Moravia Austria Styria Illyria Croatia (London 1832 76 MP engraved map, Polona ZZK 22 922)',
		description_en=(
			'High-resolution 76-megapixel scan of the 1832 Society for the Diffusion of Useful Knowledge (SDUK) map '
			'"Germany IV: Austrian Dominions I" depicting Bohemia, Moravia, Austria, Styria, Illyria, Croatia, and '
			'Slavonia, published in London by Baldwin & Cradock in 1832; National Library of Poland.'
		),
		categories=('Old maps of Bohemia', 'Old maps of Moravia', 'Old maps of Austria', 'Old maps of Croatia'),
		author_override='Society for the Diffusion of Useful Knowledge; Baldwin & Cradock (London, 1832)',
		date_override='1832',
		allow_anonymous_override=True,
	),
	CuratedBatch55Item(
		seq=27,
		stem='Friedrich Berr and Alexandre Fessy - Quatrieme fantaisie pour piano et clarinette sur la Valse de Weber (Mainz B. Schott ca. 1825 title page, Polona Mus.III.99.394 Cim.)',
		description_en=(
			'Engraved title page of German-French clarinetist Friedrich Berr\'s (1794–1838) and Alexandre Fessy\'s '
			'(1804–1856) "Quatrième fantaisie pour piano et clarinette sur la Valse de Weber", published in Mainz by '
			'B. Schott\'s Söhne around 1825; National Library of Poland.'
		),
		categories=('Sheet music', 'Friedrich Berr', 'Carl Maria von Weber'),
		author_override='Friedrich Berr (1794–1838); Alexandre Fessy (1804–1856)',
		date_override='ca. 1825',
	),
	CuratedBatch55Item(
		seq=28,
		stem='Henri Herz - Grand Duo Brillant sur L elisir d amore de Donizetti (Leipzig Breitkopf & Hartel 1840-1841 title page, Polona Mus.III.97.006)',
		description_en=(
			'Title page of Austrian-French pianist Henri Herz\'s (1803–1888) "Grand Duo Brillant" on themes from '
			'Gaetano Donizetti\'s opera "L\'elisir d\'amore", published in Leipzig by Breitkopf & Härtel in 1840–1841; '
			'National Library of Poland.'
		),
		categories=('Sheet music', 'Henri Herz', 'Gaetano Donizetti'),
		author_override='Henri Herz (1803–1888); Gaetano Donizetti (1797–1848)',
		date_override='1840–1841',
	),
	CuratedBatch55Item(
		seq=29,
		stem='Henri Herz - Les Sirenes 3 Cantilenes de Bellini Op. 124 No. 3 I Capuleti e i Montecchi (Mainz B. Schott 1843 title page, Polona Mus.III.97.304-3)',
		description_en=(
			'Title page of Henri Herz\'s (1803–1888) four-hand piano variations "Les Sirènes: 3 Cantilènes de Bellini", '
			'Op. 124 No. 3 (on Vincenzo Bellini\'s "I Capuleti e i Montecchi"), published in Mainz by B. Schott\'s '
			'Söhne in 1843; National Library of Poland.'
		),
		categories=('Sheet music', 'Henri Herz', 'Vincenzo Bellini'),
		author_override='Henri Herz (1803–1888); Vincenzo Bellini (1801–1835)',
		date_override='1843',
	),
	CuratedBatch55Item(
		seq=30,
		stem='Joseph Haydn - Oeuvres complets Cahier IV Piano Sonata No. 2 in B-flat major (Leipzig Breitkopf & Hartel 1843 title page, Polona Mus.III.111.571)',
		description_en=(
			'Oblong engraved title page of Joseph Haydn\'s (1732–1809) "Oeuvres complets, Cahier IV" containing Piano '
			'Sonata No. 2 in B-flat major, published in Leipzig by Breitkopf & Härtel in 1843; National Library of Poland.'
		),
		categories=('Sheet music', 'Joseph Haydn'),
		author_override='Joseph Haydn (1732–1809)',
		date_override='1843',
	),
	CuratedBatch55Item(
		seq=31,
		stem='Alexander Fesca - Fantaisie et Variations sur La Sonnambula de Bellini (Braunschweig G. M. Meyer ca. 1850 ornamental title page, Polona Mus.III.87.773)',
		description_en=(
			'Ornamental title page of German Romantic composer Alexander Ernst Fesca\'s (1820–1849) "Fantaisie et '
			'Variations pour le Pianoforte sur des motifs de l\'opéra La Sonnambula de Bellini", published in '
			'Braunschweig by G. M. Meyer around 1850; National Library of Poland.'
		),
		categories=('Sheet music', 'Alexander Fesca', 'Vincenzo Bellini'),
		author_override='Alexander Ernst Fesca (1820–1849); Vincenzo Bellini (1801–1835)',
		date_override='ca. 1850',
	),
	CuratedBatch55Item(
		seq=34,
		stem='Robert Schumann - In der Nacht from Fantasiestucke Op. 12 No. 5 (Moscow P. Jurgenson 1872 Oeuvres completes cover, Polona Mus.III.64.078)',
		description_en=(
			'Moscow P. Jurgenson edition cover of Robert Schumann\'s (1810–1856) "In der Nacht" from "Fantasiestücke" '
			'Op. 12 No. 5 ("Oeuvres complètes pour le piano"), censored and published in Moscow in 1872; National '
			'Library of Poland.'
		),
		categories=('Sheet music', 'Robert Schumann'),
		author_override='Robert Schumann (1810–1856)',
		date_override='1872',
	),
	CuratedBatch55Item(
		seq=36,
		stem='August Reinhard - Concertierende Trios for violoncello harmonium and piano (Berlin Carl Simon 1878 sheet music cover, Polona Mus.III.160.588)',
		description_en=(
			'Title page of German composer and harmonium specialist August Reinhard\'s (1831–1912) "Concertierende '
			'Trios für Violoncello (Violine), Harmonium und Pianoforte", published in Berlin by Carl Simon in 1878; '
			'National Library of Poland.'
		),
		categories=('Sheet music',),
		author_override='August Reinhard (1831–1912)',
		date_override='1878',
	),
	CuratedBatch55Item(
		seq=37,
		stem='Felix Mendelssohn-Bartholdy - Musik zu Oedipus von Sophocles Op. 93 (Leipzig C. F. Peters pre-1878 ornamental vocal score title page, Polona Mus.II.30.820)',
		description_en=(
			'Ornamental engraved title page of Felix Mendelssohn-Bartholdy\'s (1809–1847) incidental music to '
			'Sophocles\'s "Oedipus at Colonus" ("Musik zu Oedipus von Sophocles", Op. 93), published in Leipzig and '
			'Berlin by C. F. Peters not after 1878; National Library of Poland.'
		),
		categories=('Sheet music', 'Felix Mendelssohn'),
		author_override='Felix Mendelssohn-Bartholdy (1809–1847)',
		date_override='not after 1878',
	),
	CuratedBatch55Item(
		seq=38,
		stem='Pyotr Shchurovsky - Darum Reponse au Warum de R. Schumann Fantasiestuck Op. 45 (Saint Petersburg A. Johansen ca. 1880 title page, Polona Mus.III.97.722)',
		description_en=(
			'Title page of Russian composer Pyotr Andreyevich Shchurovsky\'s (P. Schurovsky, 1850–1908) piano fantasy '
			'"Darum! Réponse au \'Warum\' de R. Schumann", Op. 45, published in Saint Petersburg by A. Johansen around '
			'1880; National Library of Poland.'
		),
		categories=('Sheet music', 'Robert Schumann'),
		author_override='Pyotr Andreyevich Shchurovsky (1850–1908)',
		date_override='ca. 1880',
	),
	CuratedBatch55Item(
		seq=40,
		stem='Wladyslaw Zelenski - W Tatrach Im Tatra-Gebirge concert overture Op. 27 (Leipzig Fr. Kistner 1880-1885 orchestral score title page, Polona Mus.III.74.514)',
		description_en=(
			'Bilingual Polish and German title page of Polish Romantic composer Władysław Żeleński\'s (1837–1921) '
			'concert overture "W Tatrach / Im Tatra-Gebirge" Op. 27, published in Leipzig by Fr. Kistner in 1880–1885; '
			'National Library of Poland.'
		),
		categories=('Sheet music', 'Władysław Żeleński'),
		author_override='Władysław Żeleński (1837–1921)',
		date_override='1880–1885',
	),
	CuratedBatch55Item(
		seq=43,
		stem='Salomon Jadassohn after Jacques Offenbach - Orphee aux enfers Potpourri fantasy for piano (Leipzig C. F. Peters ca. 1890 illustrated title page, Polona Mus.III.97.341)',
		description_en=(
			'Engraved neoclassical-bordered title page of German composer and theorist Salomon Jadassohn\'s (1831–1902) '
			'solo piano potpourri fantasy on Jacques Offenbach\'s (1819–1880) operetta "Orphée aux enfers", published '
			'in Leipzig by C. F. Peters around 1890; National Library of Poland.'
		),
		categories=('Sheet music', 'Salomon Jadassohn', 'Jacques Offenbach'),
		author_override='Salomon Jadassohn (1831–1902); Jacques Offenbach (1819–1880)',
		date_override='ca. 1890',
	),
	CuratedBatch55Item(
		seq=44,
		stem='Zygmunt Noskowski - Wedrowny grajek Fahrender Spielmann mazurkas for chorus and piano four hands Op. 18 (Breslau Julius Hainauer 1886-1891 illustrated cover, Polona Mus.III.75.585)',
		description_en=(
			'Bilingual Polish and German illustrated Historicist cover of Polish composer Zygmunt Noskowski\'s '
			'(1846–1909) suite of mazurkas for mixed chorus and piano four hands "Wędrowny grajek / Fahrender '
			'Spielmann" Op. 18, dedicated to the Warsaw Lutnia society and published in Breslau by Julius Hainauer '
			'in 1886–1891; National Library of Poland.'
		),
		categories=('Sheet music', 'Zygmunt Noskowski'),
		author_override='Zygmunt Noskowski (1846–1909)',
		date_override='1886–1891',
	),
	CuratedBatch55Item(
		seq=45,
		stem='Zygmunt Noskowski - Polonaise elegiaque for violin and piano Op. 22 No. 3 (Breslau Julius Hainauer ca. 1895 title page, Polona Mus.III.103.028)',
		description_en=(
			'Title page of Polish composer Zygmunt Noskowski\'s (1846–1909) "Polonaise élégiaque" for violin and piano, '
			'Op. 22 No. 3, published in Breslau by Julius Hainauer around 1895; National Library of Poland.'
		),
		categories=('Sheet music', 'Zygmunt Noskowski'),
		author_override='Zygmunt Noskowski (1846–1909)',
		date_override='ca. 1895',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 55 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 55 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 55 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH55_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH55_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH55_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH55_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 55,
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
			f'UPLOADED [{order:02d}/{len(BATCH55_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 55,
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
		print(f'BATCH 55 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

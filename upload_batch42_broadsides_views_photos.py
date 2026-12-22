'''Download full-resolution IIIF scans and upload Polona.pl Batch 42 (35 museum-grade 1574-1895 royal/revolutionary/Napoleonic broadsides, verso-verified pioneer 19th-century European photographs, and architectural/city views: including 1574 King Henry III of Valois decree, 7 May 1791 Constitution of 3 May proclamation, two 1794 Kosciuszko Uprising broadsides, 21 Nov 1806 Napoleon Berlin Decree bilingual broadside, 1807 Duchy of Warsaw levy proclamation, 1808 Napoleonic Code introduction program, 1857-1877 Krakow/Nowy Sacz/Lviv opera & theatre playbills, 1870 Hermann Heid 76 MP Vienna panorama, 1873 Josef Lowy & Gyorgy Klosz Vienna World Fair prints, 1873 Awit Szubert & 1889 Stanislaw Bizanski Tatra Mountains photographs, 1880 Konrad Brandel Warsaw Krakowskie Przedmiescie, 1895 Wladyslaw Maleszewski Rome cyanotypes, 1895 Wladyslaw Zahorski Krakow Slowacki Theatre, 1747 Bernardo Bellotto 141 MP Dresden panorama, 1777 Kamsetzer Constantinople, 1784 Louis-Jean Desprez Posillipo, 1800 Ponte Santa Trinita elevation, 1819 Stolzman Battle of Vienna Ottoman Banner, 1836 Peschek Gaeta & Naples, 1837 Dietrich Simplon Pass, 1840 pre-restoration Notre-Dame de Paris, 1841 Buckingham Palace with Marble Arch & Mansion House London, 1845 Friedrich Randel Constantinople, 1845 Johann Carl August Richter Dresden, and pre-1850 Greenwich Hospital London) to Wikimedia Commons.

Saves deterministic upload receipts to `batch42_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch42_broadsides_views_photos/meta.json')
FULL_DIR = Path('downloads/batch42_full')
RECEIPTS_PATH = Path('batch42_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Henryk Walezy (król Polski ; 1551-1589)': 1589,
	'Małachowski, Stanisław (1736-1809) Autor': 1809,
	'Kościuszko, Tadeusz (1746-1817)': 1817,
	'Kościuszko, Tadeusz (1746-1817) Autor': 1817,
	'Napoleon I (cesarz Francuzów ; 1769-1821)': 1821,
	'Potocki, Aleksander (1756-1812)': 1812,
	'Heid, Hermann (1834-1891)': 1891,
	'Löwy, Josef (1834-1902)': 1902,
	'Klö̈sz, György (1844-1913)': 1913,
	'Szubert, Awit (1837-1919). Fotografie': 1919,
	'Brandel, Konrad (1838-1920)': 1920,
	'Bizański, Stanisław (1846-1890). Fotografie': 1890,
	'Maleszewski, Władysław (1869-1941)': 1941,
	'Zahorski, Władysław (1858-1927)': 1927,
	'Bellotto, Bernardo (1721-1780) Rytownik': 1780,
	'Kamsetzer, Jan Chrystian (1753-1795)': 1795,
	'Desprez, Louis-Jean (1743-1804). Rysunki': 1804,
	'Stolzman, Karol (1794-1854)': 1854,
	'Peschek, Carl Justus Ludwig (1803-1847). Rytownik': 1847,
	'Dietrich, Adolf Fryderyk (1817-1860). Rytownik': 1860,
	'Randel, Friedrich (1808-1886). Rytownik': 1886,
	'Richter, Johann Carl August (1785-1853)': 1853,
}


@dataclass(frozen=True)
class CuratedBatch42Item:
	'''Curated upload specification for one Polona Batch 42 broadside, photograph, or architectural print.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH42_ITEMS: tuple[CuratedBatch42Item, ...] = (
	CuratedBatch42Item(
		seq=1,
		stem='King Henry III of Valois (Henryk Walezy) - 1574 Polish royal universal tax decree with woodcut Polish-Lithuanian-Valois coat of arms, Krakow broadside (Polona SD XVI.F.1011)',
		description_en=(
			'Renaissance Latin royal proclamation ("Henricus Dei Gratia Rex Poloniae, Magnus Dux Lithuaniae...") '
			'issued by King Henry of Valois (1551–1589) regarding overdue taxes, featuring a woodcut Polish-Lithuanian '
			'and Valois royal coat of arms; printed in Kraków by Mikołaj Szarffenberger, after 12 May 1574.'
		),
		categories=('Henry III of Poland and France', '16th-century books'),
		author_override='King Henry III of Valois (1551–1589)',
		date_override='1574',
	),
	CuratedBatch42Item(
		seq=4,
		stem='Stanislaw Malachowski - Uniwersal dotyczacy ogloszenia Konstytucji 3 Maja (Official 7 May 1791 Sejm Marshal proclamation announcing the Constitution of 3 May 1791), Warsaw broadside (Polona SD XVIII.3.4986)',
		description_en=(
			'Official broadside proclamation issued in Warsaw on 7 May 1791 by Sejm Marshal Stanisław Małachowski '
			'(1736–1809) and Lithuanian Confederation Marshal Kazimierz Nestor Sapieha announcing the adoption of '
			'the Constitution of 3 May 1791 in the Polish–Lithuanian Commonwealth.'
		),
		categories=('Constitution of 3 May 1791',),
		author_override='Stanisław Małachowski (1736–1809)',
		date_override='7 May 1791',
	),
	CuratedBatch42Item(
		seq=6,
		stem='Kommissya Policyi Oboyga Narodow - Uniwersal wzgledem donoszenia o Funduszach Szpitalnych (16 November 1791 Polish-Lithuanian Commonwealth Police Commission hospital decree), Warsaw broadside (Polona SD XVIII.3.5092)',
		description_en=(
			'Printed decree of the Police Commission of the Two Nations ("Kommissya Policyi Oboyga Narodów") '
			'established under the Constitution of 3 May 1791 concerning the reporting and stewardship of public '
			'hospital endowments, Warsaw, after 16 November 1791.'
		),
		categories=('Constitution of 3 May 1791',),
		date_override='November 1791',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=7,
		stem='Tadeusz Kosciuszko - Krygsrecht na Ignacego Winiawskiego (3 July 1794 Kosciuszko Uprising court-martial decree from camp Pracka Wola), Warsaw broadside (Polona SD XVIII.3.7205 adl.)',
		description_en=(
			'Original 1794 Kościuszko Uprising military broadside publishing Supreme Commander Tadeusz Kościuszko\'s '
			'(1746–1817) court-martial sentence ("Krygsrecht na Ignacego Winiawskiego") issued at camp Pracka Wola '
			'on 3 July 1794 following the surrender of Kraków; printed in Warsaw.'
		),
		categories=('Kościuszko Uprising', 'Tadeusz Kościuszko'),
		author_override='Tadeusz Kościuszko (1746–1817)',
		date_override='July 1794',
	),
	CuratedBatch42Item(
		seq=9,
		stem='Tadeusz Kosciuszko - Rapport II narodowi polskiemu (25 April 1794 Kosciuszko Uprising communique from camp Igolomia announcing the liberation of Warsaw), broadside (Polona SD XVIII.3.2012 adl.)',
		description_en=(
			'Original 1794 Kościuszko Uprising printed broadside "Rapport II narodowi polskiemu" issued by Tadeusz '
			'Kościuszko (1746–1817) at camp Igołomia on 25 April 1794 relaying official dispatches from General '
			'Stanisław Mokronowski and Warsaw Mayor Ignacy Wyssogota Zakrzewski.'
		),
		categories=('Kościuszko Uprising', 'Tadeusz Kościuszko'),
		author_override='Tadeusz Kościuszko (1746–1817)',
		date_override='April 1794',
	),
	CuratedBatch42Item(
		seq=10,
		stem='Napoleon I - Berlin Decree of 21 November 1806 establishing the Continental System (Contemporary bilingual Polish and French printed broadside, Polona DZS IA 3a Cim.)',
		description_en=(
			'Contemporary bilingual Polish–French printed edition ("Extrakt z rejestrów Sekretaryatu Narodowego = '
			'Extrait des minutes de la Secrétairerie d\'État") of Emperor Napoleon I\'s (1769–1821) Berlin Decree of '
			'21 November 1806 establishing the Continental Blockade against Great Britain.'
		),
		categories=('Napoleon I of France', 'Napoleonic Wars'),
		author_override='Napoleon I (1769–1821)',
		date_override='21 November 1806',
	),
	CuratedBatch42Item(
		seq=11,
		stem='Kommissya Rzadzaca (Governing Commission of the Duchy of Warsaw) - Proclamation of 21 January 1807 to citizens and generals of the Polish levy, Warsaw broadside (Polona DZS IA 3b Cim.)',
		description_en=(
			'Official broadside with printed seal issued by the newly formed Governing Commission ("Kommissya '
			'Rządząca do Obywatelów y Generałów Pospolitego Ruszenia") in Warsaw on 21 January 1807 during the '
			'Napoleonic War of the Fourth Coalition.'
		),
		categories=('Duchy of Warsaw', 'Napoleonic Wars'),
		date_override='21 January 1807',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=12,
		stem='Aleksander Potocki - Programma uroczystosci wprowadzenia Kodeksu Napoleona (Bilingual Polish-French ceremonial program for the introduction of the Napoleonic Code in the Duchy of Warsaw, 30 April 1808, Polona DZS IA 1 Cim.)',
		description_en=(
			'Bilingual Polish–French official broadside "Programma uroczystości wprowadzenia Kodexu Napoleona = '
			'Programme de la fête d\'introduction du Code de Napoléon", issued in Warsaw by Aleksander Potocki '
			'(1756–1812) on 30 April 1808 to mark the entry into force of the Napoleonic Code in the Duchy of Warsaw.'
		),
		categories=('Duchy of Warsaw', 'Code Napoléon'),
		author_override='Aleksander Potocki (1756–1812)',
		date_override='30 April 1808',
	),
	CuratedBatch42Item(
		seq=15,
		stem='Krakow Polish Theatre touring playbill in Nowy Sacz for Karl Gutzkow Uriel Acosta (Klatwa Rabinow czyli Uriel Akosta), 29 October 1857 poster (Polona 224660 IV 22-42)',
		description_en=(
			'Large-format 19th-century Galician Polish theatre playbill announcing a benefit performance of Karl '
			'Gutzkow\'s five-act tragedy "Uriel Acosta" ("Klątwa Rabinów czyli Uriel Akosta") by the Kraków Polish '
			'Theatre company, printed by Józef Pisz in Nowy Sącz, 29 October 1857; Jagiellonian Library copy.'
		),
		categories=('Theatre posters of Poland', 'Biblioteka Jagiellońska'),
		date_override='29 October 1857',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=16,
		stem='Polish Theatre in Nowy Sacz playbill for Marya Leszczynska Krolowa Francyi and Wisliczanie, 2 October 1859 poster (Polona 224660 IV 22-69)',
		description_en=(
			'Large-format 19th-century Galician Polish theatre playbill for "Marya Leszczyńska Królową Francyi" and '
			'"Wiśliczanie", printed by Józef Pisz in Nowy Sącz, 2 October 1859; preserved in the Jagiellonian '
			'Library, Kraków.'
		),
		categories=('Theatre posters of Poland', 'Biblioteka Jagiellońska'),
		date_override='2 October 1859',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=18,
		stem='Skarbek Theatre in Lviv opera playbill for Vincenzo Bellini I puritani (Purytanie), 8 May 1877 poster (Polona BJ Muz. DZS 3, 31)',
		description_en=(
			'Large-format 1877 Lviv opera playbill from the Count Skarbek Theatre ("W teatrze hr. Skarbka") '
			'announcing Vincenzo Bellini\'s three-act opera "I puritani" ("Purytanie") conducted by Henryk Jarecki, '
			'8 May 1877; Jagiellonian Library copy.'
		),
		categories=('Theatre posters of Poland', 'I puritani', 'Biblioteka Jagiellońska'),
		date_override='8 May 1877',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=19,
		stem='Hermann Heid - Panoramic view of Vienna (Wien), ca. 1870 large-format albumen photograph (Polona F.12995-IV A)',
		description_en=(
			'Large-format ca. 1870 mounted albumen panoramic photograph of Vienna ("Wien") by Austrian chemist and '
			'pioneer photographer Hermann Heid (1834–1891), published by P. Kaeser\'s Kunsthandlung in Vienna.'
		),
		categories=('1870s photographs of Vienna', 'Hermann Heid'),
		author_override='Hermann Heid (1834–1891)',
		date_override='ca. 1870',
	),
	CuratedBatch42Item(
		seq=21,
		stem='Josef Lowy - Weltausstellung 1873 Vienna World Fair Main Entrance (Haupteingang, No. 193), 1873 albumen photograph (Polona F.119893-AFF.III-150)',
		description_en=(
			'Original 1873 mounted albumen photograph (No. 193) showing the grand ceremonial Main Entrance '
			'("Haupteingang") of the 1873 Vienna World\'s Fair ("Weltausstellung 1873"), photographed by Austrian '
			'court photographer Josef Löwy (1834–1902).'
		),
		categories=('1873 Vienna World\'s Fair', 'Josef Löwy', '1870s photographs of Vienna'),
		author_override='Josef Löwy (1834–1902)',
		date_override='1873',
	),
	CuratedBatch42Item(
		seq=22,
		stem='Gyorgy Klosz - Weltausstellung 1873 Vienna World Fair Imperial Pavilion (Kaiserpavillon, No. 67), 1873 albumen photograph (Polona F.119878-AFF.III-150)',
		description_en=(
			'Original 1873 mounted albumen photograph (No. 67) showing the Imperial Pavilion ("Kaiserpavillon") '
			'reflected in its garden basin at the 1873 Vienna World\'s Fair ("Weltausstellung 1873"), photographed by '
			'Hungarian pioneer photographer György Klösz (1844–1913).'
		),
		categories=('1873 Vienna World\'s Fair', 'György Klösz', '1870s photographs of Vienna'),
		author_override='György Klösz (1844–1913)',
		date_override='1873',
	),
	CuratedBatch42Item(
		seq=23,
		stem='Awit Szubert - Z Kotelnicy widok na szereg Tatr naokolo Swinicy (View of the High Tatra Mountains around Swinica from Kotelnica), pre-1873 albumen photograph (Polona F.98012-G)',
		description_en=(
			'Pioneer mountain landscape albumen photograph "Z Kotelnicy widok na szereg Tatr naokoło Świnicy" '
			'depicting the High Tatra panorama around Świnica, captured by Polish mountaineering photographer Awit '
			'Szubert (1837–1919), not later than 1873.'
		),
		categories=('Historical photographs of the Tatra Mountains', 'Awit Szubert'),
		author_override='Awit Szubert (1837–1919)',
		date_override='1873 (or earlier)',
	),
	CuratedBatch42Item(
		seq=24,
		stem='Awit Szubert - Ze szczytu Swinicy widok na wschodnie Tatry (Alpine panorama of the Eastern High Tatras from the summit of Swinica), pre-1873 albumen photograph (Polona F.98011-G)',
		description_en=(
			'Early alpine summit albumen photograph "Ze szczytu Świnicy widok na wschodnie Tatry" looking across the '
			'Eastern High Tatra peaks from the summit of Świnica (2,301 m), captured by pioneer Polish mountain '
			'photographer Awit Szubert (1837–1919), not later than 1873.'
		),
		categories=('Historical photographs of the Tatra Mountains', 'Awit Szubert'),
		author_override='Awit Szubert (1837–1919)',
		date_override='1873 (or earlier)',
	),
	CuratedBatch42Item(
		seq=26,
		stem='Konrad Brandel - Warsaw Krakowskie Przedmiescie looking toward St Anne Church with horse-drawn tram, ca. 1880 albumen photograph (Polona F.20310)',
		description_en=(
			'Historic Warsaw streetscape albumen photograph by Konrad Brandel (1838–1920) showing Krakowskie '
			'Przedmieście street with a horse-drawn tram and carriages passing the Res Sacra Miser building and '
			'St. Anne\'s Church (Kościół św. Anny), ca. 1880.'
		),
		categories=('Historical photographs of Warsaw', 'Konrad Brandel'),
		page_index=2,
		author_override='Konrad Brandel (1838–1920)',
		date_override='ca. 1880',
	),
	CuratedBatch42Item(
		seq=27,
		stem='Stanislaw Bizanski - Tatry Czarny Staw nad Morskiem Okiem (Czarny Staw pod Rysami glacial lake in the High Tatra Mountains), 1889 albumen photograph (Polona F.110096-G)',
		description_en=(
			'Late 19th-century mounted albumen photograph "Tatry : Czarny Staw nad Morskiem Okiem" capturing the '
			'alpine cirque and glacial lake of Czarny Staw pod Rysami in the High Tatras, photographed by Stanisław '
			'Bizański (1846–1890), 1889.'
		),
		categories=('Historical photographs of the Tatra Mountains', 'Czarny Staw pod Rysami', 'Stanisław Bizański'),
		author_override='Stanisław Bizański (1846–1890)',
		date_override='1889',
	),
	CuratedBatch42Item(
		seq=28,
		stem='Wladyslaw Maleszewski - Baths of Caracalla in Rome (Rzym, termy Karakalli), 1895 cyanotype photograph (Polona F.81394-AFF.IV-17)',
		description_en=(
			'1895 cyanotype print depicting the monumental brick vaults of the Baths of Caracalla in Rome, '
			'photographed by Polish engineer and amateur photographer Władysław Maleszewski (1869–1941).'
		),
		categories=('Baths of Caracalla', '19th-century photographs of Rome', 'Cyanotypes'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch42Item(
		seq=29,
		stem='Wladyslaw Maleszewski - Colosseum interior ruins in Rome (Rzym, Koloseum), 1895 cyanotype photograph (Polona F.81403-AFF.IV-17)',
		description_en=(
			'1895 cyanotype print showing the excavated hypogeum and tiered arcades inside the Colosseum in Rome, '
			'photographed by Władysław Maleszewski (1869–1941).'
		),
		categories=('Colosseum', '19th-century photographs of Rome', 'Cyanotypes'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch42Item(
		seq=30,
		stem='Wladyslaw Maleszewski - Roman Forum ruins and Capitoline Hill (Rzym, Forum Romanum), 1895 cyanotype photograph (Polona F.81397-AFF.IV-17)',
		description_en=(
			'1895 cyanotype print looking across the Temple of Saturn and ancient ruins of the Roman Forum toward '
			'the Palazzo Senatorio on the Capitoline Hill in Rome, photographed by Władysław Maleszewski (1869–1941).'
		),
		categories=('Forum Romanum', '19th-century photographs of Rome', 'Cyanotypes'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch42Item(
		seq=31,
		stem='Wladyslaw Zahorski - Juliusz Slowacki Theatre facade in Krakow (Teatr Miejski), 1895 photograph (Polona F.25857-AFF.IV-11)',
		description_en=(
			'Early 1895 photograph of the eclectic Neo-Baroque Juliusz Słowacki Theatre (then Teatr Miejski) in '
			'Kraków, taken two years after its 1893 opening by physician and photographer Władysław Zahorski '
			'(1858–1927).'
		),
		categories=('Juliusz Słowacki Theatre',),
		author_override='Władysław Zahorski (1858–1927)',
		date_override='1895',
	),
	CuratedBatch42Item(
		seq=38,
		stem='Bernardo Bellotto (Canaletto) - Large-scale panoramic etching of Dresden from the right bank of the Elbe, 1747 etching (Polona G.29224-Sz.)',
		description_en=(
			'Monumental 1747 Baroque panoramic etching of Dresden ("Panorama Drezna") seen across the Elbe River '
			'with the Frauenkirche, Hofkirche, and Augustus Bridge, etched by Venetian veduta master Bernardo '
			'Bellotto (1721–1780).'
		),
		categories=('Bernardo Bellotto', 'Dresden in art'),
		use_artwork_template=True,
		author_override='Bernardo Bellotto (1721–1780)',
		date_override='1747',
	),
	CuratedBatch42Item(
		seq=40,
		stem='Jan Chrystian Kamsetzer - Vue de Constantinople prise de l hotel d Allemagne a Pera (1777 wash drawing of Istanbul and the Golden Horn, Polona R.498)',
		description_en=(
			'1777 ink-and-wash panoramic drawing "Vue de Constantinople prise de l\'hôtel d\'Allemagne à Péra" '
			'depicting Istanbul, the Bosphorus, and the Golden Horn from Pera, executed during his diplomatic journey '
			'by Royal Architect Jan Chrystian Kamsetzer (1753–1795).'
		),
		categories=('Jan Chrystian Kamsetzer', 'Istanbul in art'),
		use_artwork_template=True,
		author_override='Jan Chrystian Kamsetzer (1753–1795)',
		date_override='1777',
	),
	CuratedBatch42Item(
		seq=41,
		stem='Louis-Jean Desprez - Crypta Neapolitana (Grotta di Posillipo ancient Roman tunnel in Naples), ca. 1781-1784 watercolor drawing (Polona R.4473-WAF.31)',
		description_en=(
			'Atmospheric late 18th-century ink and watercolor drawing depicting travelers moving through the ancient '
			'Roman road tunnel of the Crypta Neapolitana (Grotta di Posillipo) in Naples, by French architect and '
			'stage designer Louis-Jean Desprez (1743–1804), ca. 1781–1784.'
		),
		categories=('Louis Jean Desprez', 'Posillipo'),
		use_artwork_template=True,
		author_override='Louis-Jean Desprez (1743–1804)',
		date_override='ca. 1781–1784',
	),
	CuratedBatch42Item(
		seq=43,
		stem='Ponte Santa Trinita in Florence - 18th-century architectural elevation and pier plan drawing of Bartolomeo Ammannati Renaissance bridge (Polona R.5077-WAF.71)',
		description_en=(
			'Large-scale 18th-century Italian architectural wash drawing showing the elliptical-arch elevation and '
			'pier plan of Ponte Santa Trinita across the Arno River in Florence (designed by Bartolomeo Ammannati), '
			'between 1750 and 1800.'
		),
		categories=('Ponte Santa Trinita (Florence)',),
		use_artwork_template=True,
		date_override='1750–1800',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=45,
		stem='Karol Stolzman - Choragiew Mahometa (Hand-colored 1819 plate of the Ottoman Grand Vizier standard captured by King John III Sobieski at the Battle of Vienna 1683, Polona G.11041-II)',
		description_en=(
			'Hand-colored 1819 Polish lithographic plate "Chorągiew Mahometa w czasie wyprawy pod Wiedeń przez króla '
			'Jana III-go w roku 1683 zdobyta" illustrating the crimson-and-gold Ottoman war banner captured at the '
			'1683 Battle of Vienna, drawn by military engineer Karol Stolzman (1794–1854).'
		),
		categories=('Battle of Vienna',),
		use_artwork_template=True,
		author_override='Karol Stolzman (1794–1854)',
		date_override='1819',
	),
	CuratedBatch42Item(
		seq=48,
		stem='Carl Justus Ludwig Peschek - Hafen von Gaeta and Camaldulenser Kloster in Neapel (Double Italian coastal and monastic landscape steel engraving, 1836, Polona G.11021-II)',
		description_en=(
			'1836 German double-plate steel engraving depicting the Harbor of Gaeta ("Hafen von Gaeta") above and '
			'the Camaldoli Hermitage overlooking the Bay of Naples ("Camaldulenser Kloster in Neapel") below, '
			'engraved by Carl Justus Ludwig Peschek (1803–1847).'
		),
		categories=('Gaeta', 'Naples in art'),
		use_artwork_template=True,
		author_override='Carl Justus Ludwig Peschek (1803–1847)',
		date_override='1836',
	),
	CuratedBatch42Item(
		seq=49,
		stem='Adolf Fryderyk Dietrich - Gondo Gorge bridge on the Simplon Pass road in the Swiss Alps (Most Gondo na drodze Simplon), 1837 engraving (Polona G.13009-I)',
		description_en=(
			'1837 Romantic alpine engraving depicting the dramatic stone bridge and gallery through the Gondo Gorge '
			'along Napoleon\'s Simplon Pass road in Valais, Switzerland, engraved by Adolf Fryderyk Dietrich '
			'(1817–1860).'
		),
		categories=('Simplonpass',),
		use_artwork_template=True,
		author_override='Adolf Fryderyk Dietrich (1817–1860)',
		date_override='1837',
	),
	CuratedBatch42Item(
		seq=51,
		stem='A. Provost - Cathedrale Notre-Dame de Paris west facade before the Viollet-le-Duc restoration, pre-1840 tinted lithograph (Polona G.4460-I)',
		description_en=(
			'Pre-1840 tinted architectural lithograph of the west facade and square of Notre-Dame de Paris prior to '
			'Eugène Viollet-le-Duc\'s 1844–1864 restoration, drawn by French printmaker A. Provost.'
		),
		categories=('Cathédrale Notre-Dame de Paris in art',),
		use_artwork_template=True,
		author_override='A. Provost (fl. ca. 1830–1850)',
		date_override='1840 (or earlier)',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=52,
		stem='Buckingham Palace with Marble Arch in London, 1841 Victorian steel engraving (Polona G.62130-I)',
		description_en=(
			'1841 steel engraving showing Buckingham Palace in London with John Nash\'s Marble Arch still standing '
			'as its ceremonial courtyard entrance prior to its 1851 relocation to Hyde Park.'
		),
		categories=('Buckingham Palace in art', 'Buckingham Palace'),
		use_artwork_template=True,
		date_override='1841',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=53,
		stem='Mansion House in the City of London, 1841 Victorian steel engraving (Polona G.62128-I)',
		description_en=(
			'1841 steel engraving depicting the Palladian facade and Corinthian portico of Mansion House, official '
			'residence of the Lord Mayor of London, surrounded by early Victorian street traffic.'
		),
		categories=('Mansion House, London',),
		use_artwork_template=True,
		date_override='1841',
		allow_anonymous_override=True,
	),
	CuratedBatch42Item(
		seq=54,
		stem='Friedrich Randel after Thomas Allom - Der Sklaven Markt zu Constantinopel (The Slave Market in Constantinople), pre-1845 German steel engraving (Polona G.30770-WAF.215)',
		description_en=(
			'Large-format German steel engraving "Der Sklaven Markt zu Constantinopel" (after Thomas Allom\'s '
			'"Constantinople and the Scenery of the Seven Churches of Asia Minor"), engraved by Friedrich Randel '
			'(1808–1886), before 1845.'
		),
		categories=('Istanbul in art',),
		use_artwork_template=True,
		author_override='Friedrich Randel (1808–1886) after Thomas Allom (1804–1872)',
		date_override='1845 (or earlier)',
	),
	CuratedBatch42Item(
		seq=56,
		stem='Johann Carl August Richter - Hand-colored panoramic view of Dresden across the Elbe meadows, ca. 1845 etching (Polona G.35551)',
		description_en=(
			'Hand-colored Romantic panoramic view of the skyline of Dresden seen from the surrounding hills and Elbe '
			'meadows, by Dresden artist and printmaker Johann Carl August Richter (1785–1853), ca. 1845.'
		),
		categories=('Dresden in art',),
		use_artwork_template=True,
		author_override='Johann Carl August Richter (1785–1853)',
		date_override='ca. 1845',
	),
	CuratedBatch42Item(
		seq=58,
		stem='Greenwich Hospital from the River Thames in London, pre-1850 maritime engraving (Polona G.11983-I)',
		description_en=(
			'Mid-19th-century engraving showing the twin Baroque domes and colonnades of Greenwich Hospital (now the '
			'Old Royal Naval College) viewed from the River Thames with tall ships and rowboats in the foreground, '
			'before 1850.'
		),
		categories=('Greenwich Hospital',),
		use_artwork_template=True,
		date_override='1850 (or earlier)',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 42 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 42 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 42 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH42_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH42_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH42_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH42_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 42,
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
			f'UPLOADED [{order:02d}/{len(BATCH42_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 42,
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
		print(f'BATCH 42 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

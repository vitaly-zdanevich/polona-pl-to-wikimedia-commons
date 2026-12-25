'''Download full-resolution IIIF scans and upload Polona.pl Batch 64 (33 verified 1830-1895 verso-inspected 19th-century photographs, 1873 Vienna World's Fair prints by Josef Löwy & György Klösz, 65-67 MP Władysław Maleszewski cyanotypes of Rome & Florence, 1830-1887 monumental Polish concert/opera/theatre posters up to 116 MP, and Wikidata-linked 19th-century Polish periodicals: including Awit Szubert 1873 Tatra views, Josef Löwy 1873 Vienna World's Fair Neue Freie Presse Pavilion, György Klösz 1873 Vienna World's Fair Russian Portal, ca. 1880 Kraków Czartoryski Museum winged hussar armor display, ca. 1880 56 MP Florence Loggia del Mercato Nuovo, ca. 1885 62 MP hand-tinted nocturnal Venice canal & Rialto Bridge, 1890-1894 Edward Trzemeski Lviv Mariacki Square & Invalids' House, ca. 1895 Paris Hôtel de Ville & Place de la Concorde stereographs, 1895 65-67 MP Władysław Maleszewski cyanotypes of Rome Trajan's Forum, Rome Colosseum & Florence, 1830 113 MP Warsaw Town Hall Grand Concert poster, two 1846 Warsaw Teatr Wielki Donizetti & comic opera playbills, 1859 86 MP Lviv optical world exhibition poster, 1860 Kraków Polish Theatre & 1873 Nowy Sącz playbills, 1875 bold red Kraków Halka opera poster, 1880 Warsaw Bolshoi Theatre Pan Twardowski ballet poster, 1885 116 MP Warsaw Zygmunt Noskowski Concert poster featuring Teresa Arkel, 1887 Kraków First Great Exhibition of Polish Art catalog, plus Wikidata-linked front pages of Przyjaciel Ludu 1838 & 1847, Tygodnik Illustrowany 1861, Wędrowiec 1873 & 1879, Lech 1878 Kościuszko, and Kłosy 1882 & 1888) to Wikimedia Commons.

Saves deterministic upload receipts to `batch64_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch64_discovery/meta.json')
FULL_DIR = Path('downloads/batch64_full')
RECEIPTS_PATH = Path('batch64_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Szubert, Awit (1837-1919). Fotografie': 1919,
	'Löwy, Josef (1834-1902)': 1902,
	'Klö̈sz, György (1844-1913)': 1913,
	'Trzemeski, Edward (1843-1905). Fotografie': 1905,
	'Maleszewski, Władysław (1869-1941)': 1941,
}


@dataclass(frozen=True)
class CuratedBatch64Item:
	'''Curated upload specification for one Polona Batch 64 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH64_ITEMS: tuple[CuratedBatch64Item, ...] = (
	CuratedBatch64Item(
		seq=1,
		stem='Awit Szubert - Excursion group on Galejdowka in the Tatra Mountains (pre-1873 30 MP albumen print, Polona F.98023-G)',
		description_en=(
			'Mounted 30 MP albumen photograph by pioneering Kraków photographer Awit Szubert (1837–1919) titled '
			'"Na Gałejdówce", depicting a mountain excursion party and Tatra guides in the High Tatras, not later '
			'than 1873; verso inspected clean; National Library of Poland.'
		),
		categories=('Awit Szubert', 'Tatra Mountains', '19th-century photographs of Poland'),
		author_override='Awit Szubert (1837–1919)',
		date_override='before 1873',
	),
	CuratedBatch64Item(
		seq=2,
		stem='Josef Lowy - Weltausstellung 1873 Vienna Worlds Fair Neue Freie Presse pavilion (Vienna 1873 albumen card, Polona F.119890-AFF.III-150)',
		description_en=(
			'1873 albumen photograph by Austrian court photographer Josef Löwy (1834–1902) documenting Pavilion '
			'No. 82 ("Neue freie Presse") at the 1873 Vienna World\'s Fair (Weltausstellung 1873); verso inspected '
			'clean; National Library of Poland.'
		),
		categories=('Josef Löwy', '1873 Vienna World\'s Fair', 'Vienna in the 1870s'),
		author_override='Josef Löwy (1834–1902)',
		date_override='1873',
	),
	CuratedBatch64Item(
		seq=3,
		stem='Gyorgy Klosz - Weltausstellung 1873 Vienna Worlds Fair Russian Portal (Vienna 1873 albumen card, Polona F.119876-AFF.III-150)',
		description_en=(
			'1873 albumen photograph by pioneering Hungarian photographer György Klösz (1844–1913) documenting '
			'No. 235 "Russisches Portal" at the 1873 Vienna World\'s Fair (Weltausstellung 1873); verso inspected '
			'clean; National Library of Poland.'
		),
		categories=('György Klösz', '1873 Vienna World\'s Fair', 'Vienna in the 1870s'),
		author_override='György Klösz (1844–1913)',
		date_override='1873',
	),
	CuratedBatch64Item(
		seq=4,
		stem='Awit Szubert - View from Havran in the Belianske Tatras (pre-1873 21.5 MP albumen print, Polona F.98018-G)',
		description_en=(
			'Mounted 21.5 MP mountain landscape albumen print by Awit Szubert (1837–1919) titled "Widok z Hawrani II: '
			'środek", capturing the dramatic peaks of the Tatra Mountains, not later than 1873; verso inspected clean; '
			'National Library of Poland.'
		),
		categories=('Awit Szubert', 'Tatra Mountains', '19th-century photographs of Poland'),
		author_override='Awit Szubert (1837–1919)',
		date_override='before 1873',
	),
	CuratedBatch64Item(
		seq=6,
		stem='Czartoryski Museum Krakow - historical Polish armor saddles and weapons display (ca. 1880 24 MP albumen print, Polona F.26949-IIIA)',
		description_en=(
			'Mounted 24 MP ca. 1880 archival museum photograph showing historic Polish and Ottoman arms, saddles, '
			'caparisons, and military trophies exhibited in the Czartoryski Museum collection in Kraków; verso '
			'inspected clean; National Library of Poland.'
		),
		categories=('Czartoryski Museum', '19th-century photographs of Poland'),
		author_override='Anonymous (ca. 1880 Kraków photographer)',
		date_override='ca. 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=8,
		stem='Florence - Loggia del Mercato Nuovo Renaissance arcade (ca. 1880 56 MP albumen print, Polona F.12424-IV)',
		description_en=(
			'Large-format 56 MP ca. 1880 albumen photograph titled "Firenze, loggia di Mercato Nuovo (Giov. Batt. '
			'del Tasso 1549-51)", showing the Renaissance market loggia in Florence; verso inspected clean; National '
			'Library of Poland.'
		),
		categories=('Loggia del Mercato Nuovo', 'Florence in the 1880s', '19th-century photographs of Italy'),
		author_override='Anonymous (ca. 1880 Italian photographer)',
		date_override='ca. 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=9,
		stem='Venice canal view at night hand-tinted albumen photograph (ca. 1885 62 MP, Polona F.24995-V)',
		description_en=(
			'Large-format 62 MP ca. 1885 hand-tinted nocturnal albumen photograph showing a Venetian canal, '
			'palazzi, gondolas, and glowing moonlit sky; verso inspected clean; National Library of Poland.'
		),
		categories=('Venice in the 1880s', 'Venice in the 19th century', '19th-century photographs of Italy'),
		author_override='Anonymous (ca. 1885 Venetian photographer)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=10,
		stem='Venice Ponte di Rialto bridge at night hand-tinted albumen photograph (ca. 1885 62 MP, Polona F.24996-V)',
		description_en=(
			'Large-format 62 MP ca. 1885 hand-tinted nocturnal albumen photograph of the Rialto Bridge (Ponte di '
			'Rialto) spanning the Grand Canal in Venice with gondolas below; verso inspected clean; National Library '
			'of Poland.'
		),
		categories=('Ponte di Rialto', 'Venice in the 1880s', '19th-century photographs of Italy'),
		author_override='Anonymous (ca. 1885 Venetian photographer)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=11,
		stem='Edward Trzemeski - Lviv Plac Mariacki Mickiewicz Square (Lviv 1890 27 MP cabinet photograph, Polona F.62697-G)',
		description_en=(
			'Mounted 27 MP 1890 cabinet photograph by prominent Lviv photographer Edward Trzemeski (1843–1905) '
			'showing Plac Mariacki (modern Mickiewicz Square) in Lviv; engraved studio mount verified on verso; '
			'National Library of Poland.'
		),
		categories=('Edward Trzemeski', 'Lviv in the 1890s', 'Lviv in the 19th century'),
		author_override='Edward Trzemeski (1843–1905)',
		date_override='1890',
	),
	CuratedBatch64Item(
		seq=12,
		stem='Edward Trzemeski - Lviv Dom Inwalidow Veterans Home (Lviv pre-1894 27 MP cabinet photograph, Polona F.62701-G)',
		description_en=(
			'Mounted 27 MP cabinet photograph by Lviv photographer Edward Trzemeski (1843–1905) depicting the '
			'historic Lviv Invalids\' House (Dom Inwalidów, designed by Theophil Hansen), not later than 1894; '
			'engraved studio mount verified on verso; National Library of Poland.'
		),
		categories=('Edward Trzemeski', 'Lviv in the 1890s', 'Lviv in the 19th century'),
		author_override='Edward Trzemeski (1843–1905)',
		date_override='before 1894',
	),
	CuratedBatch64Item(
		seq=13,
		stem='Paris Hotel de Ville stereograph card (ca. 1895 albumen stereograph, Polona F.80980-G)',
		description_en=(
			'ca. 1895 yellow-mounted French stereograph photograph showing the reconstructed Neo-Renaissance facade '
			'of the Hôtel de Ville in Paris; verso inspected clean; National Library of Poland.'
		),
		categories=('Hôtel de Ville de Paris', 'Paris in the 1890s', '19th-century photographs of France'),
		author_override='Anonymous (ca. 1895 Paris photographer)',
		date_override='ca. 1895',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=15,
		stem='Wladyslaw Maleszewski - Rome Trajans Forum and Column cyanotype (Rome 1895 65.5 MP blue cyanotype, Polona F.81323-AFF.IV-17)',
		description_en=(
			'Large-format 65.5 MP 1895 blue cyanotype architectural photograph by Polish photographer Władysław '
			'Maleszewski (1869–1941) depicting Trajan\'s Forum, Trajan\'s Column, and the church of Santa Maria di '
			'Loreto in Rome; National Library of Poland.'
		),
		categories=('Cyanotypes', '19th-century photographs of Rome', '19th-century photographs of Italy'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch64Item(
		seq=16,
		stem='Wladyslaw Maleszewski - Rome Colosseum interior arcades cyanotype (Rome 1895 65 MP blue cyanotype, Polona F.81404-AFF.IV-17)',
		description_en=(
			'Large-format 65 MP 1895 blue cyanotype architectural photograph by Polish photographer Władysław '
			'Maleszewski (1869–1941) showing the vaulted interior galleries and arena substructures of the Colosseum '
			'in Rome; National Library of Poland.'
		),
		categories=('Cyanotypes', 'Colosseum', '19th-century photographs of Rome', '19th-century photographs of Italy'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch64Item(
		seq=17,
		stem='Paris Place de la Concorde stereograph card (ca. 1895 albumen stereograph, Polona F.80991-G)',
		description_en=(
			'ca. 1895 yellow-mounted French stereograph photograph ("Paris-Instantané") looking across Place de la '
			'Concorde in Paris with the Luxor Obelisk and fountains; verso inspected clean; National Library of '
			'Poland.'
		),
		categories=('Place de la Concorde (Paris)', 'Paris in the 1890s', '19th-century photographs of France'),
		author_override='Anonymous (ca. 1895 Paris photographer)',
		date_override='ca. 1895',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=18,
		stem='Wladyslaw Maleszewski - Panoramic view of Florence cyanotype (Florence 1895 67 MP blue cyanotype, Polona F.81437-AFF.IV-17)',
		description_en=(
			'Large-format 67 MP 1895 blue cyanotype panoramic photograph by Polish photographer Władysław Maleszewski '
			'(1869–1941) overlooking historic Florence, the Duomo, Palazzo Vecchio, and the Tuscan hills; National '
			'Library of Poland.'
		),
		categories=('Cyanotypes', 'Florence in the 19th century', '19th-century photographs of Italy'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch64Item(
		seq=19,
		stem='Wielki Koncert Wokalny i Instrumentalny 28 February 1830 charity concert poster (1830 113 MP poster, Polona BJ Muz. DZS 2-11)',
		description_en=(
			'Monumental 113 MP 1830 Polish concert poster announcing a Grand Vocal and Instrumental Charity Concert '
			'("Wielki Koncert Wokalny i Instrumentalny") in the Town Hall ("W Sali Ratuszowej") on 28 February 1830 '
			'under director Karelly, featuring works by Rossini, Paganini, and Mercadante; Jagiellonian Library, '
			'Kraków.'
		),
		categories=('Concert posters', '1830 posters', 'Posters of Poland', 'Biblioteka Jagiellońska'),
		author_override='Anonymous (1830 Polish printer)',
		date_override='1830-02-28',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=20,
		stem='Teatr Wielki Warsaw 3 September 1846 playbill - Diabelek Kulawy ballet and Donizetti Corka Regimentu (Warsaw 1846 34 MP poster, Polona DZS XIXA 6b)',
		description_en=(
			'Large-format 34 MP 1846 Warsaw Grand Theatre (Wielki Teatr) playbill announcing a 3 September 1846 '
			'double bill of the comic ballet "Diabełek kulawy" and Gaetano Donizetti\'s opera "Córka regimentu" '
			'(La fille du régiment); National Library of Poland.'
		),
		categories=('Grand Theatre in Warsaw', 'Theatre posters of Poland', '1846 posters', 'Posters of Poland'),
		author_override='Grand Theatre, Warsaw',
		date_override='1846-09-03',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=21,
		stem='Teatr Wielki Warsaw 1 February 1846 red-printed playbill - Wspolka z Szatanem comic opera (Warsaw 1846 24 MP poster, Polona DZS XIXA 6a)',
		description_en=(
			'Red-ink 24 MP 1846 Warsaw Grand Theatre (Wielki Teatr) premiere playbill announcing the 1 February 1846 '
			'first performance of the comic opera "Współka z szatanem" (Auber\'s La part du diable); National '
			'Library of Poland.'
		),
		categories=('Grand Theatre in Warsaw', 'Theatre posters of Poland', '1846 posters', 'Posters of Poland'),
		author_override='Grand Theatre, Warsaw',
		date_override='1846-02-01',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=22,
		stem='Lviv 1859 bilingual optical world exhibition poster printed by M. F. Poremba (Lviv 1859 86 MP broadside, Polona 224653 IV 40)',
		description_en=(
			'Monumental 86 MP 1859 Lviv poster printed by M. F. Poremba advertising the "Druga wielka wystawa '
			'optyczno-plastycznej wystawy światowej" (Urban W. optical panorama exhibition); National Library of '
			'Poland.'
		),
		categories=('1859 posters', '19th-century posters', 'Lviv in the 19th century'),
		author_override='M. F. Poremba printing house (Lviv)',
		date_override='1859',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=23,
		stem='Krakow Polish Theatre under Juliusz Pfeiffer 19 October 1860 playbill with Karol Krolikowski (1860 39 MP poster, Polona 224660 IV 26-19)',
		description_en=(
			'Large-format 39 MP 1860 Polish theatre playbill for the Imperial-Royal Polish Theatre of Kraków under '
			'Juliusz Pfeiffer, announcing a 19 October 1860 performance featuring actor Karol Królikowski in '
			'"Arcydzieło nieznane"; National Library of Poland.'
		),
		categories=('1860 posters', 'Theatre posters of Poland', 'Posters of Poland'),
		author_override='Anonymous (1860 printer)',
		date_override='1860-10-19',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=24,
		stem='Nowy Sacz Polish Theatre playbill - Ulicznik Paryski printed by J. Pisz (Nowy Sacz 1873 59 MP poster, Polona 224660 IV 22-63)',
		description_en=(
			'Large-format 59 MP Polish theatre playbill printed in Nowy Sącz by J. Pisz advertising the four-act '
			'comedy "Ulicznik Paryski" (after Jean-François Bayard); National Library of Poland.'
		),
		categories=('1873 posters', 'Theatre posters of Poland', 'Nowy Sącz', 'Posters of Poland'),
		author_override='J. Pisz printing house (Nowy Sącz)',
		date_override='1873',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=25,
		stem='Stanislaw Moniuszko - Halka Krakow Theatre 28 November 1875 red opera poster (Krakow Drukarnia Czasu 1875 38 MP poster, Polona DZS XIXA 6a)',
		description_en=(
			'Bold red-printed 38 MP Kraków Theatre opera poster printed by Drukarnia "Czasu" announcing the 28 '
			'November 1875 performance of Stanisław Moniuszko\'s Polish national opera "Halka" by the visiting '
			'Polish Opera from Lviv; National Library of Poland.'
		),
		categories=('Halka', 'Stanisław Moniuszko', '1875 posters', 'Posters of Kraków', 'Theatre posters of Poland'),
		author_override='Drukarnia "Czasu" (Kraków)',
		date_override='1875-11-28',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=26,
		stem='Warsaw Bolshoi Theatre 18-30 December 1880 Russian playbill - Pan Twardowski ballet (Warsaw Jan Cotty 1880 poster, Polona DZS XIXA 6b)',
		description_en=(
			'1880 Russian-language Warsaw Grand Theatre ("Большой Театръ") playbill printed by Jan Cotty announcing '
			'the 18 (30) December 1880 performance of Adolf Sonnenfeld\'s grand fantastic ballet "Twardowski" '
			'(Pan Twardowski); National Library of Poland.'
		),
		categories=('Grand Theatre in Warsaw', 'Pan Twardowski', '1880 posters', 'Theatre posters of Poland'),
		author_override='Jan Cotty printing house (Warsaw)',
		date_override='1880-12-30',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=27,
		stem='Zygmunt Noskowski Concert with Teresa Arkel and Stanislaw Barcewicz 22 April 1885 Warsaw poster (Warsaw 1885 116 MP poster, Polona BJ Muz. DZS 5-13)',
		description_en=(
			'Monumental 116 MP Warsaw concert poster announcing the 22 April (4 May) 1885 composer\'s concert of '
			'Zygmunt Noskowski (1846–1909) at Resursa Obywatelska, featuring soprano Teresa Arklowa (Teresa Arkel), '
			'violinist Stanisław Barcewicz, and pianist Aleksander Michałowski; Jagiellonian Library, Kraków.'
		),
		categories=('Zygmunt Noskowski', 'Concert posters', '1885 posters', 'Posters of Poland', 'Biblioteka Jagiellońska'),
		author_override='J. Cotty printing house (Warsaw)',
		date_override='1885-05-04',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=28,
		stem='Katalog Pierwszej Wielkiej Wystawy Sztuki Polskiej w Krakowie September 1887 title page (Krakow K. Bartoszewicz 1887, Polona DZS XIXA 3)',
		description_en=(
			'Title page of the official catalog of the First Great Exhibition of Polish Art in Kraków ("Katalog '
			'Pierwszej Wielkiej Wystawy Sztuki Polskiej w Krakowie, we Wrześniu 1887"), published by Kazimierz '
			'Bartoszewicz and printed by Drukarnia "Czasu" in 1887; National Library of Poland.'
		),
		categories=('1887 books', 'Kraków in the 1880s'),
		author_override='Kazimierz Bartoszewicz (publisher, Kraków)',
		date_override='1887-09',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=29,
		stem='Przyjaciel Ludu Year 4 No. 42 - 21 April 1838 front page with portrait woodcut (Leszno Ernest Gunther 1838, Polona 443 III czasop.)',
		description_en=(
			'Front page of the pioneering Polish illustrated weekly "Przyjaciel Ludu" (Leszno: Ernest Günther), '
			'Year 4, Vol. 2, No. 42 (21 April 1838), featuring an engraved portrait woodcut; National Library of '
			'Poland.'
		),
		categories=('Przyjaciel Ludu',),
		author_override='Przyjaciel Ludu (Leszno: Ernest Günther)',
		date_override='1838-04-21',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=30,
		stem='Przyjaciel Ludu Year 14 No. 13 - 27 March 1847 Church of the Holy Saviour in Krakow cover (Leszno Ernest Gunther 1847, Polona 443 III czasop.)',
		description_en=(
			'Front page of the Polish illustrated weekly "Przyjaciel Ludu" (Leszno: Ernest Günther), Year 14, '
			'Vol. 1, No. 13 (27 March 1847), featuring a woodcut view of the Church of the Holy Saviour in Kraków '
			'(Kościół św. Salwatora); National Library of Poland.'
		),
		categories=('Przyjaciel Ludu',),
		author_override='Przyjaciel Ludu (Leszno: Ernest Günther)',
		date_override='1847-03-27',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=31,
		stem='Tygodnik Illustrowany Vol. 3 No. 80 - 6 April 1861 illustrated weekly front page (Warsaw Jozef Unger 1861, Polona 56dd09e4)',
		description_en=(
			'Illustrated front page of Poland\'s flagship cultural weekly "Tygodnik Illustrowany" (Warsaw: Józef '
			'Unger), Vol. 3, No. 80 (6 April 1861), featuring a full-width woodcut portrait engraving; National '
			'Library of Poland.'
		),
		categories=('Tygodnik Illustrowany',),
		author_override='Tygodnik Illustrowany (Warsaw: Józef Unger)',
		date_override='1861-04-06',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=32,
		stem='Wedrowiec Series 2 Vol. 7 No. 157 - 2 January 1873 illustrated weekly front page (Warsaw Jozef Unger 1873, Polona P.35011 A)',
		description_en=(
			'Front page of the Warsaw geographical and literary weekly "Wędrowiec" (Józef Unger), Series 2, Vol. 7, '
			'No. 157 (2 January 1873), with engraved decorative masthead; National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Wędrowiec (Warsaw: Józef Unger)',
		date_override='1873-01-02',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=33,
		stem='Lech Tygodnik Illustrowany Year 1 No. 22 - 1 June 1878 Tadeusz Kosciuszko front page (Poznan Jozef Chociszewski 1878, Polona P.24626 A)',
		description_en=(
			'Front page of the Poznań Polish illustrated weekly "Lech: tygodnik illustrowany" (edited by Józef '
			'Chociszewski, printed at J. I. Kraszewski\'s press), Year 1, No. 22 (1 June 1878), featuring articles '
			'and bibliography devoted to Tadeusz Kościuszko; National Library of Poland.'
		),
		categories=('Lech (Poznań periodical)', 'Tadeusz Kościuszko'),
		author_override='Lech (Poznań: Józef Chociszewski)',
		date_override='1878-06-01',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=34,
		stem='Wedrowiec Series 3 Vol. 5 No. 126 - 29 May 1879 Wieliczka catastrophe front page (Warsaw Jozef Unger 1879, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of the Warsaw weekly "Wędrowiec" (Józef Unger), Series 3, Vol. 5, No. 126 '
			'(29 May 1879), featuring an engraved folk-costume vignette and report on the Wieliczka Salt Mine '
			'flooding ("Katastrofa w Wieliczce"); National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Wędrowiec (Warsaw: Józef Unger)',
		date_override='1879-05-29',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=35,
		stem='Klosy Vol. 34 No. 867 - 9 February 1882 illustrated weekly front page (Warsaw S. Lewental 1882, Polona P.35004 A)',
		description_en=(
			'Illustrated front page of the Warsaw cultural weekly "Kłosy" (Salomon Lewental), Vol. 34, No. 867 '
			'(9 February 1882), featuring a large genre wood engraving under the classic masthead; National Library '
			'of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Kłosy (Warsaw: Salomon Lewental)',
		date_override='1882-02-09',
		allow_anonymous_override=True,
	),
	CuratedBatch64Item(
		seq=36,
		stem='Klosy Vol. 46 No. 1193 - 10 May 1888 illustrated weekly front page (Warsaw S. Lewental 1888, Polona P.35004 A)',
		description_en=(
			'Illustrated front page of the Warsaw cultural weekly "Kłosy" (Salomon Lewental), Vol. 46, No. 1193 '
			'(10 May 1888), featuring a fine pastoral wood engraving beneath the classic masthead; National Library '
			'of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Kłosy (Warsaw: Salomon Lewental)',
		date_override='1888-05-10',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 64 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 64 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 64 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH64_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH64_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH64_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH64_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 64,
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
			f'UPLOADED [{order:02d}/{len(BATCH64_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 64,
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
		print(f'BATCH 64 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

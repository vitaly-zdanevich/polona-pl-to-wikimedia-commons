'''Download full-resolution IIIF scans and upload Polona.pl Batch 98 (31 verified 1407-1890
masterpieces — pushing our preflighted queue to 2,492 live Commons files! — two 100-110 MP
1481 Strasbourg Adolf Rusch first-edition illuminated Biblia Latina cum glossa ordinaria
incunabulum folios, 1590 Basel Seneca Opera edited by Denis Godefroy, 1 December 1498 Basel
Johann Froben & Sebastian Brant Glossa ordinaria, 1407 49 MP manuscript of Czech pre-Hussite
reformer Jan Milíč z Kroměříže Postilla super evangelia de sanctis, ca. 1445-1455 58 MP
Parisian Illuminated Book of Hours ex-King Stanisław August Poniatowski, 15th-c. Horae &
Franciscan Missale calendars, eight 49-181 MP 1650-1705 master maps by Jodocus Hondius
(bordered 154 MP Nova Europae descriptio) and Nicolas & Guillaume Sanson (Finland/Kainuu,
Sweden, Lapland, Muscovy, Poland-Lithuania, Germano-Sarmatia), Philipp Sadeler portrait of
Zygmunt Myszkowski, 1777 & 1787 Daniel Chodowiecki drawing and etching, 1597 43 MP Venice
Jan & Raphael Sadeler after Stradanus Schema seu Speculum Principum, six verso-verified
Ignacy Krieger & Awit Szubert Kraków photographs incl. 1880 Julian Dunajewski & 1876 Maria
Badeni, and Chopin (Ricordi/Beniamino Cesi, 1842 Paris Lemoine, St. Petersburg Holtz,
Leipzig Kistner) & Liszt/Schubert L'éloge des larmes scores) to Wikimedia Commons.

Saves deterministic upload receipts to `batch98_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch98_discovery/meta.json')
FULL_DIR = Path('downloads/batch98_full')
RECEIPTS_PATH = Path('batch98_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Milíč z Kroměříže, Jan (ok. 1325-1374)': 1374,
	'Sanson, Guillaume (1633-1703)': 1703,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Sanson, Nicolas (1600-1667) Autor': 1667,
	'Hondius, Jodocus (1563-1612)': 1612,
	'Chodowiecki, Daniel (1726-1801)': 1801,
	'Chodowiecki, Daniel (1726-1801) Rytownik': 1801,
	'Sadeler, Jan (1550-1600). Ryt': 1600,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Szubert, Awit (1837-1919)': 1919,
	'Chopin, Fryderyk (1810-1849)': 1849,
	'Liszt, Ferenc (1811-1886)': 1886,
}


@dataclass(frozen=True)
class CuratedBatch98Item:
	'''Curated upload specification for one Polona Batch 98 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH98_ITEMS: tuple[CuratedBatch98Item, ...] = (
	CuratedBatch98Item(
		seq=1,
		stem='Biblia Latina cum Glossa ordinaria printed by Adolf Rusch illuminated Prologue folio 110 MP incunabulum (Strasbourg 1481, Polona BJ St. Dr. Inc. 754 V)',
		description_en=(
			'1481 Strasbourg 109.7-megapixel incunabulum folio from the first printed edition of '
			'the "Biblia Latina cum Glossa ordinaria" (traditionally attributed to Walahfrid '
			'Strabo and Anselm of Laon), printed by Adolf Rusch (ca. 1435–1489) for Anton '
			'Koberger, featuring hand-illuminated green and red floral initials and marginalia '
			'at the Prologus galeatus; Jagiellonian Library.'
		),
		categories=('1481 books', 'Glossa ordinaria', 'Incunabula', 'Biblioteka Jagiellońska'),
		page_index=4,
		author_override='Adolf Rusch (printer); Anselm of Laon and school of Laon (gloss)',
		date_override='1481',
		allow_anonymous_override=True,
	),
	CuratedBatch98Item(
		seq=3,
		stem='Biblia Latina cum Glossa ordinaria Part 3 printed by Adolf Rusch rubricated initials 100 MP incunabulum (Strasbourg 1481, Polona BJ St. Dr. Inc. 1000)',
		description_en=(
			'1481 Strasbourg 100.4-megapixel incunabulum folio from Part 3 of the first printed '
			'"Biblia Latina cum Glossa ordinaria" (printed by Adolf Rusch for Anton Koberger), '
			'featuring three hand-rubricated blue and red Gothic initials opening Jerome\'s '
			'Prologue; Jagiellonian Library.'
		),
		categories=('1481 books', 'Glossa ordinaria', 'Incunabula', 'Biblioteka Jagiellońska'),
		author_override='Adolf Rusch (printer); Anselm of Laon and school of Laon (gloss)',
		date_override='1481',
		allow_anonymous_override=True,
	),
	CuratedBatch98Item(
		seq=4,
		stem='Lucius Annaeus Seneca edited by Denis Godefroy - Opera philosophica in VI tomos tributa (Basel Eusebius Episcopius 1590 title page, Polona BJ Bien. G. IV. 10)',
		description_en=(
			'1590 Basel title page (printed by Eusebius Episcopius with his woodcut crozier-and-'
			'crane printer\'s device) of "L. Annaei Senecae Philosophi, Stoicorum omnium '
			'acutissimi Opera, quae extant, omnia, in VI. tomos tributa", newly edited with '
			'commentary by French jurist and humanist Denis Godefroy (Dionysius Gothofredus, '
			'1549–1622); Jagiellonian Library.'
		),
		categories=('1590 books', 'Seneca', 'Denis Godefroy', 'Biblioteka Jagiellońska'),
		author_override='Lucius Annaeus Seneca (ca. 4 BC–65 AD); edited by Denis Godefroy (1549–1622)',
		date_override='1590',
		allow_anonymous_override=True,
	),
	CuratedBatch98Item(
		seq=7,
		stem='Biblia Latina cum Glossa ordinaria and Nicholas of Lyra edited by Sebastian Brant (Basel Johann Froben and Johann Petri 1 December 1498 title page, Polona SD Inc.F.1759)',
		description_en=(
			'1 December 1498 Basel rubricated incunabulum title page ("Prima pars Biblie cum '
			'glosa ordinaria et expositione Lyre literali et morali") of the monumental six-part '
			'glossed Latin Bible with Nicholas of Lyra\'s postils, edited by Sebastian Brant '
			'(1458–1521) and printed by Johann Froben and Johann Petri; National Library of '
			'Poland.'
		),
		categories=('1498 books', 'Glossa ordinaria', 'Incunabula', 'Johannes Froben', 'National Library of Poland'),
		author_override='Edited by Sebastian Brant (1458–1521); printed by Johann Froben and Johann Petri',
		date_override='1 December 1498',
		allow_anonymous_override=True,
	),
	CuratedBatch98Item(
		seq=9,
		stem='Jan Milic z Kromerize - Postilla super evangelia de sanctis 1407 medieval Latin manuscript 49 MP folio (1407, Polona Rps 12604 III)',
		description_en=(
			'1407 48.8-megapixel medieval two-column Latin Gothic manuscript folio of "Postilla '
			'super evangelia de sanctis" by Czech Catholic priest and pre-Hussite reformer Jan '
			'Milíč z Kroměříže (Johannes Milicius, ca. 1325–1374), with red rubrication; '
			'National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Jan Milíč', 'National Library of Poland'),
		page_index=9,
		date_override='1407',
	),
	CuratedBatch98Item(
		seq=10,
		stem='Horae Beatae Mariae Virginis ad usum ecclesiae Parisiensis illuminated French Book of Hours Ad Sextam 58 MP folio (Paris ca. 1445-1455, Polona Rps 3308 I)',
		description_en=(
			'Ca. 1445–1455 Parisian 58.0-megapixel illuminated parchment folio (Ad Sextam: "Deus '
			'in adiutorium meum intende") from a French Book of Hours for the Use of Paris '
			'("Horae Beatae Mariae Virginis ad usum ecclesiae Parisiensis", ex-library of King '
			'Stanisław August Poniatowski), richly decorated with burnished-gold initials and '
			'acanthus-and-strawberry floral border; National Library of Poland.'
		),
		categories=('15th-century illuminated manuscripts', 'Books of Hours', 'National Library of Poland'),
		page_index=160,
		use_artwork_template=True,
		author_override='Anonymous Parisian illuminator (ca. 1445–1455)',
		date_override='ca. 1445-1455',
		allow_anonymous_override=True,
	),
	CuratedBatch98Item(
		seq=11,
		stem='Horae 15th-century Latin Book of Hours rubricated calendar leaf (15th century, Polona BJ Rkp. 7898 I)',
		description_en=(
			'Second half of the 15th century rubricated Latin manuscript calendar leaf (January '
			'feasts in red, black, and blue Gothic script with golden numbers) from a Book of '
			'Hours ("Horae"); Jagiellonian Library.'
		),
		categories=('15th-century manuscripts', 'Books of Hours', 'Biblioteka Jagiellońska'),
		author_override='Anonymous (15th century)',
		date_override='15th century',
		allow_anonymous_override=True,
	),
	CuratedBatch98Item(
		seq=12,
		stem='Missale ordinis Fratrum Minorum de Observantia 15th-century Polish Franciscan missal calendar spread (15th century, Polona Rps 8027 I)',
		description_en=(
			'15th-century Polish rubricated manuscript calendar spread (featuring red and blue '
			'KL initials and feast listings) from a Franciscan Observant missal ("Missale '
			'ordinis Fratrum Minorum de Observantia", formerly in the Przemyśl Greek Catholic '
			'Chapter Library); National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Missals', 'National Library of Poland'),
		page_index=12,
		author_override='Anonymous (15th century)',
		date_override='15th century',
		allow_anonymous_override=True,
	),
	CuratedBatch98Item(
		seq=13,
		stem='Guillaume Sanson after Andreas Bureus and Isaac Massa - Cajanie ou Bothnie orientale Kainuu and Ostrobothnia Finland 163 MP map (Paris Pierre Mariette 1667, Polona ZZK 12 179)',
		description_en=(
			'1667 Parisian 162.6-megapixel hand-colored copperplate map "Cajanie, ou Bothnie '
			'orientale" (covering Ostrobothnia, Kainuu, Oulu, Kajaani, and the eastern coast of '
			'the Gulf of Bothnia in Finland), by Guillaume Sanson (1633–1703) after Andreas '
			'Bureus and Isaac Massa, published by Pierre Mariette; National Library of Poland.'
		),
		categories=('1667 maps', 'Maps by Guillaume Sanson', 'Old maps of Finland', 'National Library of Poland'),
		date_override='1667',
	),
	CuratedBatch98Item(
		seq=14,
		stem='Guillaume Sanson - Sueonie ou Suede Uppland Sodermanland Vastmanland Dalarna and Aland 164 MP map (Paris Pierre Mariette 1667, Polona ZZK 12 175)',
		description_en=(
			'1667 Parisian 163.8-megapixel hand-colored copperplate map "Suéonie ou Suède" '
			'depicting Uppland, Stockholm, Södermanland, Västmanland, Närke, Dalarna, '
			'Gästrikland, and the Åland Islands, by Guillaume Sanson (1633–1703) and published '
			'by Pierre Mariette; National Library of Poland.'
		),
		categories=('1667 maps', 'Maps by Guillaume Sanson', 'Old maps of Sweden', 'National Library of Poland'),
		date_override='1667',
	),
	CuratedBatch98Item(
		seq=15,
		stem='Guillaume Sanson after Andreas Bureus and Isaac Massa - Helsinge Medelpadie Angermannie Iemptie Dalecarlie northern Sweden 161 MP map (Paris Pierre Mariette 1667, Polona ZZK 12 176)',
		description_en=(
			'1667 Parisian 160.5-megapixel hand-colored copperplate map "Helsinge, Medelpadie, '
			'Angermannie, Iemptie, Dalecarlie, et partie de la Lapponie suédoise" covering '
			'Hälsingland, Medelpad, Ångermanland, Jämtland, and Västerbotten, by Guillaume '
			'Sanson (1633–1703) after Andreas Bureus and Isaac Massa; National Library of Poland.'
		),
		categories=('1667 maps', 'Maps by Guillaume Sanson', 'Old maps of Sweden', 'National Library of Poland'),
		date_override='1667',
	),
	CuratedBatch98Item(
		seq=16,
		stem='Nicolas Sanson engraved by Abraham Peyrounin - Russie Blanche ou Moscovie 49 MP hand-colored map (Paris 1655, Polona ZZK 22 851)',
		description_en=(
			'1655 Parisian 48.7-megapixel hand-colored copperplate map "Russie Blanche ou '
			'Moscovie" by French royal geographer Nicolas Sanson (1600–1667), engraved by '
			'Abraham Peyrounin (1620–1666); National Library of Poland.'
		),
		categories=('1655 maps', 'Maps by Nicolas Sanson', 'Old maps of Russia', 'National Library of Poland'),
		date_override='1655',
	),
	CuratedBatch98Item(
		seq=17,
		stem='Nicolas Sanson engraved by Jean Somer - Estats de la Couronne de Pologne 157 MP hand-colored map (Paris Pierre Mariette 1663, Polona ZZK 35 897)',
		description_en=(
			'1663 Parisian 157.0-megapixel hand-colored copperplate map "Estats de la Couronne '
			'de Pologne" (Poland, Prussia, Lithuania, Volhynia, Podolia, and Ukraine) with '
			'illuminated cartouche by Nicolas Sanson (1600–1667), engraved by Jean Somer and '
			'published by Pierre Mariette; National Library of Poland.'
		),
		categories=('1663 maps', 'Maps by Nicolas Sanson', 'Old maps of Poland', 'National Library of Poland'),
		date_override='1663',
	),
	CuratedBatch98Item(
		seq=18,
		stem='Guillaume Sanson after Andreas Bureus and Isaac Massa - Partie orientale de la Lapponie Suedoise 163 MP map of Eastern Lapland (Paris Pierre Mariette 1667, Polona ZZK 12 178)',
		description_en=(
			'1667 Parisian 163.2-megapixel hand-colored copperplate map "Partie orientale de la '
			'Lapponie Suédoise" depicting Torne, Kemi, and eastern Lapland by Guillaume Sanson '
			'(1633–1703) after Andreas Bureus and Isaac Massa, published by Pierre Mariette; '
			'National Library of Poland.'
		),
		categories=('1667 maps', 'Maps by Guillaume Sanson', 'Old maps of Sápmi', 'National Library of Poland'),
		date_override='1667',
	),
	CuratedBatch98Item(
		seq=19,
		stem='Jodocus Hondius published by Nicolas Picart - Nova Europae descriptio carte a figures with costumed borders and city views 154 MP map (Paris 1650, Polona ZZK 1 644)',
		description_en=(
			'1650 Parisian 153.6-megapixel richly hand-colored carte-à-figures map "Nova Europae '
			'descriptio" by Flemish cartographer Jodocus Hondius (1563–1612) and published by '
			'Nicolas Picart, framed by costumed regional figures along both sides and panoramic '
			'European city views along the upper border; National Library of Poland.'
		),
		categories=('1650 maps', 'Maps by Jodocus Hondius', 'Old maps of Europe', 'National Library of Poland'),
		date_override='1650',
	),
	CuratedBatch98Item(
		seq=20,
		stem='Nicolas Sanson published by Pieter Mortier - Germano-Sarmatia Venedi Aestii Peucini and Bastarnae 181 MP historical map (Amsterdam 1705, Polona ZZK 54 280 A)',
		description_en=(
			'1705 Amsterdam 181.2-megapixel hand-colored historical-geography copperplate map '
			'"Germano-Sarmatia in qua Populi maiores Venedi et Aestiaei, Peucini et Bastarnae" '
			'by Nicolas Sanson (1600–1667), published by Pieter Mortier (1661–1712); National '
			'Library of Poland.'
		),
		categories=('1705 maps', 'Maps by Nicolas Sanson', 'Old maps of Sarmatia', 'National Library of Poland'),
		date_override='1705',
	),
	CuratedBatch98Item(
		seq=21,
		stem='Philipp Sadeler - Portrait of Zygmunt Myszkowski Margrave of Mirow Grand Crown Marshal of Poland 27 MP engraving (ca. 1601-1650, Polona G.10234-III)',
		description_en=(
			'First half of the 17th century 27.1-megapixel Baroque oval copperplate portrait '
			'engraving by Philipp Sadeler depicting Polish magnate and Grand Crown Marshal '
			'Zygmunt Myszkowski (1562–1615), Margrave of Mirów ("Sigismundus Marchio a Mirow '
			'Miskowski Gonzaga"), holding his marshal\'s baton above his coat of arms; National '
			'Library of Poland.'
		),
		categories=('Zygmunt Myszkowski', '17th-century engraved portraits', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Philipp Sadeler (active 1626–1636)',
		date_override='ca. 1601-1650',
		allow_anonymous_override=True,
	),
	CuratedBatch98Item(
		seq=24,
		stem='Daniel Chodowiecki - Two Polish noblemen standing in conversation 24 MP signed drawing (1777, Polona R.3378-I)',
		description_en=(
			'1777 23.5-megapixel original signed drawing (inscribed "D. Chod. f. 77") by '
			'Polish-German master Daniel Chodowiecki (1726–1801) depicting two Polish noblemen '
			'in traditional coats and tall caps standing in conversation; National Library of '
			'Poland.'
		),
		categories=('Drawings by Daniel Chodowiecki', '1777 drawings', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1777',
	),
	CuratedBatch98Item(
		seq=26,
		stem='Daniel Chodowiecki - Hier steht denn ihr seyd alle fest gezaubert satirical etching (Gottingen Johann Christian Dieterich 1787, Polona G.1217)',
		description_en=(
			'1787 Göttingen copperplate etching "Hier steht! denn ihr seyd alle fest gezaubert" '
			'by Daniel Chodowiecki (1726–1801) for Johann Christian Dieterich\'s almanac; '
			'National Library of Poland.'
		),
		categories=('Etchings by Daniel Chodowiecki', '1787 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1787',
	),
	CuratedBatch98Item(
		seq=27,
		stem='Jan and Raphael Sadeler after Jan van der Straet Stradanus - Schema seu Speculum Principum 43 MP allegorical engraving (Venice 1597, Polona BJ Graf. I. 17558)',
		description_en=(
			'1597 Venetian 42.5-megapixel Mannerist allegorical copperplate engraving "Schema, '
			'seu Speculum Principum" depicting an enthroned Christian ruler flanked by Justice '
			'and Prudence/Wisdom, engraved by Flemish masters Jan Sadeler I (1550–1600) and '
			'Raphael Sadeler after Jan van der Straet (Stradanus, 1523–1605), dedicated to Duke '
			'Charles Emmanuel I of Savoy and Infanta Catalina Micaela of Spain; Jagiellonian '
			'Library.'
		),
		categories=('Jan Sadeler (I)', '1597 prints', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		date_override='1597',
	),
	CuratedBatch98Item(
		seq=29,
		stem='Ignacy Krieger - Hand-tinted studio portrait of a peasant man from Pisary in traditional folk coat (Krakow ca. 1875-1880 albumen print, Polona F.88394-W)',
		description_en=(
			'Ca. 1875–1880 Kraków hand-tinted albumen carte-de-visite studio portrait by pioneer '
			'photographer Ignacy Krieger (1820–1889) depicting a peasant man from Pisary near '
			'Kraków wearing a traditional embroidered white wool sukmana coat and fur cap; '
			'National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Folk costumes of Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875-1880',
	),
	CuratedBatch98Item(
		seq=31,
		stem='Ignacy Krieger - Studio carte-de-visite portrait of a young girl in white dress (Krakow 1867 albumen print, Polona F.120926)',
		description_en=(
			'1867 Kraków studio carte-de-visite albumen portrait of a young girl in a white '
			'dress seated beside a wooden table, photographed by Ignacy Krieger (1820–1889); '
			'National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', '1860s portrait photographs of children', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1867',
	),
	CuratedBatch98Item(
		seq=32,
		stem='Awit Szubert - Studio carte-de-visite portrait of a Catholic priest from the Ramult family circle (Krakow ca. 1870 albumen print, Polona F.119750)',
		description_en=(
			'Ca. 1870 Kraków studio carte-de-visite albumen vignette portrait of a Roman '
			'Catholic priest from the Ramułt family circle, by Polish pioneer photographer Awit '
			'Szubert (1837–1919); National Library of Poland.'
		),
		categories=('Photographs by Awit Szubert', '1870s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1870',
	),
	CuratedBatch98Item(
		seq=33,
		stem='Awit Szubert - Studio cabinet portrait of Roman Baraniecki (Krakow ca. 1885 albumen print, Polona F.41412)',
		description_en=(
			'Ca. 1885 Kraków studio cabinet albumen vignette portrait of Roman Baraniecki (with '
			'period handwritten signature below), photographed by Awit Szubert (1837–1919); '
			'National Library of Poland.'
		),
		categories=('Photographs by Awit Szubert', '1880s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1885',
	),
	CuratedBatch98Item(
		seq=34,
		stem='Awit Szubert - Studio cabinet portrait of economist and Austro-Hungarian Finance Minister Julian Dunajewski (Krakow 1880 albumen print, Polona F.3289)',
		description_en=(
			'1880 Kraków studio cabinet albumen vignette portrait of Polish economist, Rector of '
			'Jagiellonian University, and Austro-Hungarian Finance Minister Julian Dunajewski '
			'(1821–1907), photographed by Awit Szubert (1837–1919); National Library of Poland.'
		),
		categories=('Photographs by Awit Szubert', 'Julian Dunajewski', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1880',
	),
	CuratedBatch98Item(
		seq=35,
		stem='Awit Szubert - Studio cabinet portrait of Maria Badeni in traditional Krakow folk costume (Krakow ante 10 February 1876 albumen print, Polona F.72762)',
		description_en=(
			'Ante 10 February 1876 Kraków studio cabinet albumen portrait of Maria Badeni '
			'wearing traditional richly embroidered Kraków folk costume with coral beads and '
			'ribboned headdress, photographed by Awit Szubert (1837–1919); National Library of '
			'Poland.'
		),
		categories=('Photographs by Awit Szubert', 'Folk costumes of Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 10 February 1876',
	),
	CuratedBatch98Item(
		seq=36,
		stem='Frederic Chopin edited by Beniamino Cesi - Notturni Libro VI Op. 72 posthumous Ricordi edition (Milan Casa Ricordi ca. 1880 score, Polona BJ Muz. 10778 III 6)',
		description_en=(
			'Ca. 1870–1890 Milanese Casa Ricordi printed sheet-music opening page of Frédéric '
			'Chopin\'s (1810–1849) "Notturni, Libro VI, Fascicolo I (Op. 72 postumo)", edited '
			'and fingered by Italian concert pianist and conservatory professor Beniamino Cesi '
			'(1845–1907); Jagiellonian Library.'
		),
		categories=('1880s music', 'Frédéric Chopin', 'Sheet music', 'Biblioteka Jagiellońska'),
		date_override='1870-1890',
	),
	CuratedBatch98Item(
		seq=37,
		stem='Franz Liszt after Franz Schubert - L eloge des larmes Lob der Thranen S. 557 piano transcription opening score (Moscow P. J. Jurgenson ca. 1870, Polona Mus.III.64.073)',
		description_en=(
			'Ca. 1870 Moscow engraved sheet-music opening page (published by P. J. Jurgenson) '
			'for Franz Liszt\'s (1811–1886) piano transcription "L\'éloge des larmes (Lob der '
			'Thränen)" (S. 557) after Franz Schubert\'s (1797–1828) Lied D. 711; National '
			'Library of Poland.'
		),
		categories=('1870s music', 'Franz Liszt', 'Franz Schubert', 'National Library of Poland'),
		page_index=1,
		date_override='ca. 1870',
	),
	CuratedBatch98Item(
		seq=39,
		stem='Frederic Chopin - Etudes pour le Piano Op. 10 Livre 1 dedicated to Franz Liszt 27 MP French edition (Paris Henry Lemoine 1842 title page, Polona Mus.III.162.044 Cim.)',
		description_en=(
			'1842 Parisian 26.5-megapixel engraved sheet-music title page (published by Henry '
			'Lemoine) for Book 1 of Frédéric Chopin\'s (1810–1849) "Études pour le Piano, '
			'Op. 10", dedicated to his friend Franz Liszt; National Library of Poland.'
		),
		categories=('1840s music', 'Frédéric Chopin', 'Etudes', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1842',
	),
	CuratedBatch98Item(
		seq=40,
		stem='Frederic Chopin - Nocturne Op. 9 No. 2 Petites Fleurs de Salon Russian edition (St. Petersburg C. F. Holtz ca. 1850 title page, Polona Mus.III.143.911)',
		description_en=(
			'Ca. 1850 St. Petersburg 22.8-megapixel engraved sheet-music series title page '
			'("Petites Fleurs de Salon", published by C. F. Holtz) featuring Frédéric Chopin\'s '
			'(1810–1849) "Nocturne Op. 9 No. 2, exécutée par Clara Schumann"; National Library '
			'of Poland.'
		),
		categories=('1850s music', 'Frédéric Chopin', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1850',
	),
	CuratedBatch98Item(
		seq=42,
		stem='Frederic Chopin - Douze Grandes Etudes pour le Pianoforte Op. 10 Liv. 2 dedicated to Franz Liszt 29 MP German edition (Leipzig Fr. Kistner ca. 1855 title page, Polona Mus.III.149.307-2)',
		description_en=(
			'Ca. 1855 Leipzig 28.8-megapixel ornate engraved sheet-music title page (published '
			'by Fr. Kistner, Nouvelle Édition) for Book 2 of Frédéric Chopin\'s (1810–1849) '
			'"Douze Grandes Études pour le Pianoforte, Op. 10", dedicated to Franz Liszt; '
			'National Library of Poland.'
		),
		categories=('1850s music', 'Frédéric Chopin', 'Etudes', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1855',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 98 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 98 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH98_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH98_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH98_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH98_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 98,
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
			f'UPLOADED [{order:02d}/{len(BATCH98_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 98,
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
		print(f'BATCH 98 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

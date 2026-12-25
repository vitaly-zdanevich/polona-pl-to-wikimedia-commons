'''Download full-resolution IIIF scans and upload Polona.pl Batch 57 (28 verified 1485-1890 incunabula, Renaissance/Baroque chronicles & military architecture treatises, 55-223 MP European maps, and 1800-1890 classical & opera scores: including 1485 Strasbourg Petrus Comestor Historia scholastica incunabulum, 1495-1496 Bologna Scriptores rei militaris incunabulum, 1528 Kraków Jan Łaski Statuta Provinciae Gnesnensis heraldic woodcut title page, 1572 Wittenberg Chronicon Carionis by Melanchthon & Peucer, 1598 Leipzig David Chytraeus Chronicon, 1611 Venice Paolo Beni De Historia, 1619 Kraków Sebastian Miczyński Quaestiones de coeli orbibus, 1643 Leiden Elzevir first edition Nikolaus Goldmann Elementorum Architecturae Militaris, 1684 Kraków Józef Wiśniowski Quaestio anaclastica, 1698 Rome Renato Bona Le Quattro Sette e Nove Chiese di Roma, 1760 Vilnius Piarist Press Krzysztof Szczyt Specimen mathematicum, 1706 Amsterdam 223 MP Pieter Schenk Denmark & Schleswig-Holstein, 1711 London 55 MP Italia Antiqua, 1797-1802 Augsburg 173 MP Lotter/Walch Italy & Sicily/Sardinia/Corsica, 1820 Milan 78 MP d'Anville Italia Antica, 1827 London Hispania, plus scores including ca. 1800 Edinburgh D. Robertson Beauties of Psalmody, 1829-1832 Henri Herz Rossini La Cenerentola, 1848 Henri Roubier Beethoven Pathétique, 1851 Vienna Theodor Döhler Verdi Macbeth Op. 72, 1860 Leipzig Händel-Gesellschaft Vol. 8 Theodora, ca. 1870 Warsaw Sydney Smith Sérénade de Gounod Op. 118, ca. 1870 Warsaw Edward Stefan Łodwigowski Moniuszko Halka Op. 55, ca. 1880 Leipzig C. F. Peters Beethoven Trios/Quartets/Quintets, ca. 1885 Maurycy Dietrich Gounod, 1888 Warsaw Léo Delibes/Zygmunt Noskowski Król powiedział [Le Roi l'a dit], 1889 Leipzig Belaieff first edition Alexander Borodin Prince Igor Overture & Polovtsian Dances, and ca. 1890 Moscow Mikhail Glinka Ruslan and Lyudmila) to Wikimedia Commons.

Saves deterministic upload receipts to `batch57_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch57_discovery/meta.json')
FULL_DIR = Path('downloads/batch57_full')
RECEIPTS_PATH = Path('batch57_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Pierre le Mangeur (1100?-1179?) Autor': 1179,
	'Carion, Johann (1499-1537) Autor': 1537,
	'Chytraeus, David (1531-1600)': 1600,
	'Beni, Paolo (1552-1625)': 1625,
	'Goldmann, Nikolaus (1611-1665)': 1665,
	'Schenk, Peter (1693-1775)': 1775,
	'Lotter, Tobias Conrad (1717-1777)': 1777,
	'Herz, Henri (1803-1888)': 1888,
	'Roubier, Henri (?-1888) Kompozytor': 1888,
	'Döhler, Theodor (1814-1856)': 1856,
	'Händel, Georg Friedrich (1685-1759)': 1759,
	'Smith, Sydney (1839-1889) Kompozytor': 1889,
	'Łodwigowski, Edward Stefan (1815-1895)': 1895,
	'Beethoven, Ludwig van (1770-1827)': 1827,
	'Dietrich, Maurycy (1816-1887)': 1887,
	'Delibes, Léo (1836-1891)': 1891,
	'Borodin, Aleksandr (1833-1887)': 1887,
	'Glinka, Michaił (1804-1857)': 1857,
}


@dataclass(frozen=True)
class CuratedBatch57Item:
	'''Curated upload specification for one Polona Batch 57 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH57_ITEMS: tuple[CuratedBatch57Item, ...] = (
	CuratedBatch57Item(
		seq=1,
		stem='Petrus Comestor - Historia scholastica (Strasbourg Georg Husner 1485 Gothic-type incunabulum title page, Polona SD Inc.F.1370 adl.)',
		description_en=(
			'Gothic-type incunabulum title page of medieval French theologian Petrus Comestor\'s (Pierre le Mangeur, '
			'ca. 1100–ca. 1179) biblical history "Historia scholastica", printed in Strasbourg by Georg Husner (Printer '
			'of the 1483 Jordanus de Quedlinburg) after 24 February 1485; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Petrus Comestor'),
		author_override='Petrus Comestor (ca. 1100–ca. 1179)',
		date_override='1485',
	),
	CuratedBatch57Item(
		seq=3,
		stem='Scriptores rei militaris Vegetius Frontinus Aelian Modestus edited by Filippo Beroaldo (Bologna Franciscus Plato de Benedictis 1495-1496 incunabulum title page, Polona SD Inc.F.1070)',
		description_en=(
			'Title page with early manuscript annotations of the 1495–1496 Bologna incunabulum anthology of classical '
			'Roman and Greek military treatises "Scriptores rei militaris" (Vegetius, Frontinus, Aelian, Modestus), '
			'edited by Filippo Beroaldo (1453–1505) and printed by Franciscus Plato de Benedictis in 1495–1496; '
			'National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Books about the military'),
		author_override='Vegetius; Frontinus; Aelian; Modestus; ed. Filippo Beroaldo (1453–1505)',
		date_override='1495–1496',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=4,
		stem='Jan Laski - Statuta Provinciae Gnesnensis Antiqua et Nova (Krakow Marek Szarfenberg 1528 Renaissance heraldic woodcut title page, Polona BJ St. Dr. Cim. 4354)',
		description_en=(
			'Renaissance title page framed by a rich woodcut heraldic border and coats of arms for Archbishop Jan '
			'Łaski\'s (1456–1531) ecclesiastical code "Statuta Provinciae Gnesnensis Antiqua et Nova", printed in '
			'Kraków by Marek Szarfenberg in 1528; Jagiellonian Library, Kraków.'
		),
		categories=('16th-century books', 'Gniezno', 'Biblioteka Jagiellońska'),
		author_override='Archdiocese of Gniezno / Jan Łaski (1456–1531)',
		date_override='1528',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=5,
		stem='Johann Carion Philipp Melanchthon and Caspar Peucer - Chronicon Carionis (Wittenberg Johann Krafft 1572 woodcut-vignette folio title page, Polona SD XVI.F.2452)',
		description_en=(
			'Folio title page with Renaissance armorial woodcut of the Wittenberg universal history "Chronicon '
			'Carionis", begun by Johann Carion (1499–1537) and expanded by Philipp Melanchthon (1497–1560) and '
			'Caspar Peucer (1525–1602), printed in Wittenberg by Johann Krafft (Iohannes Crato) in 1572; National '
			'Library of Poland.'
		),
		categories=('16th-century books', 'Philipp Melanchthon'),
		author_override='Johann Carion (1499–1537); Philipp Melanchthon (1497–1560); Caspar Peucer (1525–1602)',
		date_override='1572',
	),
	CuratedBatch57Item(
		seq=6,
		stem='David Chytraeus - Chronicon Sachsen und benachbarter nordischer Lander (Leipzig Henning Grosse 1598 red-and-black Fraktur title page, Polona SD XVI.F.759)',
		description_en=(
			'Red-and-black Renaissance Fraktur title page of Lutheran historian and theologian David Chytraeus\'s '
			'(1530–1600) chronicle of Saxony and northern Europe ("D. Davidis Chytraei Chronicon: Was in Sachsen '
			'und benachbarten nordischen und andern Ländern..."), published in Leipzig by Henning Grosse in 1598; '
			'National Library of Poland.'
		),
		categories=('16th-century books', 'David Chyträus'),
		author_override='David Chytraeus (1530–1600)',
		date_override='1598',
	),
	CuratedBatch57Item(
		seq=7,
		stem='Paolo Beni - De Historia Libri Quatuor (Venice Giacomo Vincenzi 1611 Baroque title page, Polona BJ Bien. K. IV. 13)',
		description_en=(
			'First-edition 1611 Venetian title page of Italian humanist and Padua professor Paolo Beni\'s (1552–1625) '
			'historiographical treatise "De Historia Libri Quatuor", printed in Venice by Giacomo Vincenzi in 1611; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Biblioteka Jagiellońska'),
		author_override='Paolo Beni (1552–1625)',
		date_override='1611',
	),
	CuratedBatch57Item(
		seq=8,
		stem='Sebastian Miczynski - Quaestiones ex physiologia et astronomia de coeli orbibus (Krakow Maciej Andrzejowczyk 1619 title page, Polona SD XVII.3.15786)',
		description_en=(
			'Title page of Kraków Academy professor Sebastian Miczyński\'s natural philosophy and astronomy disputation '
			'"Quaestiones altera ex physiologia de natura materiae primae, altera ex astronomia de coeli orbibus, '
			'numero, ordine, situque ac motu", printed in Kraków by Maciej Andrzejowczyk in 1619; National Library '
			'of Poland.'
		),
		categories=('17th-century books', 'Books about astronomy'),
		author_override='Sebastian Miczyński (fl. 1619)',
		date_override='1619',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=9,
		stem='Nikolaus Goldmann - Elementorum Architecturae Militaris Libri IV (Leiden Elzevir Press 1643 first edition fortification title page, Polona BJ St. Dr. 585186 I-1)',
		description_en=(
			'First-edition 1643 Leiden Elzevir Press title page (bearing the classic Elzevir printer\'s device) of '
			'Silesian-born architectural theorist Nikolaus Goldmann\'s (1611–1665) influential fortification treatise '
			'"Elementorum Architecturae Militaris Libri IV", published in Leiden in 1643; Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Books about fortifications', 'Books about the military', 'Books about architecture', 'Biblioteka Jagiellońska'),
		author_override='Nikolaus Goldmann (1611–1665)',
		date_override='1643',
	),
	CuratedBatch57Item(
		seq=10,
		stem='Jozef Wisniowski - Quaestio anaclastica de refractionibus ex astronomia dioptica (Krakow University Press 1684 ornamental title page, Polona SD XVII.4.15368)',
		description_en=(
			'Typographically framed title page of Kraków scholar Józef Wiśniowski\'s optical astronomy disputation '
			'"Quaestio anaclastica de refractionibus ex astronomia dioptica deprompta", printed at the Kraków '
			'University Press in 1684; National Library of Poland.'
		),
		categories=('17th-century books', 'Books about astronomy', 'Books about optics'),
		author_override='Józef Wiśniowski (fl. 1684)',
		date_override='1684',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=11,
		stem='Renato Bona - Le Quattro Sette e Nove Chiese di Roma (Rome Gaetano Zenobi and Giorgio Placho 1698 title page, Polona BK I 161)',
		description_en=(
			'Title page of Italian antiquarian Renato Bona\'s architectural and historical guide to the pilgrimage '
			'basilicas of Rome, "Le Quattro, Sette, e Nove Chiese di Roma", printed in Rome by Gaetano Zenobi and '
			'Giorgio Placho in 1698; Kórnik Library / National Library of Poland.'
		),
		categories=('17th-century books', 'Churches in Rome', 'Books about architecture'),
		author_override='Renato Bona (fl. 1698)',
		date_override='1698',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=12,
		stem='Krzysztof Szczyt - Specimen mathematicum ex architectura militari cosmographia gnomonica et algebra (Vilnius Piarist Press 1760 title page, Polona SD XVIII.2.400)',
		description_en=(
			'Title page of "Specimen mathematicum ex architectura militari, cosmographia, gnomonica et algebra", '
			'defended by Krzysztof Szczyt at the Vilnius Piarist Collegium Nobilium under the patronage of Grand '
			'Hetman Michał Kazimierz Radziwiłł and printed in Vilnius in 1760; National Library of Poland.'
		),
		categories=('18th-century books', 'Books about mathematics', 'Books about fortifications'),
		author_override='Krzysztof Szczyt (fl. 1760)',
		date_override='1760',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=15,
		stem='Pieter Schenk - Dania Regnum Ducatus Holsatia et Slesvicum Insulae Danicae (Amsterdam 1706 223 MP hand-colored map of Denmark and Schleswig-Holstein, Polona ZZK 10 923)',
		description_en=(
			'High-resolution 223-megapixel scan of the 1706 Amsterdam hand-colored engraved map of the Kingdom of '
			'Denmark, Jutland, Danish islands, Scania, and the Duchies of Schleswig and Holstein ("Dania Regnum, '
			'Ducatus Holsatia et Slesvicum") published by Pieter Schenk; National Library of Poland.'
		),
		categories=('Old maps of Denmark', 'Old maps of Schleswig-Holstein', 'Pieter Schenk (II)'),
		author_override='Pieter Schenk (1660–1711 / 1693–1775)',
		date_override='1706',
	),
	CuratedBatch57Item(
		seq=16,
		stem='Italia Antiqua classical map of ancient Roman Italy (London 1711 55 MP hand-colored copperplate map, Polona ZZK 22 813)',
		description_en=(
			'High-resolution 55-megapixel scan of the 1711 London hand-colored engraved historical map of ancient '
			'Italy ("Italia Antiqua") featuring an allegorical wolf-and-twins cartouche; National Library of Poland.'
		),
		categories=('Old maps of Italy',),
		author_override='Anonymous London cartographer (1711)',
		date_override='1711',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=19,
		stem='Tobias Conrad Lotter and Johann Walch - Italia annexis Insulis Sicilia Sardinia et Corsica (Augsburg 1797-1802 173 MP hand-colored map of Italy, Polona ZZK 10 546)',
		description_en=(
			'High-resolution 173-megapixel scan of the hand-colored engraved map of Italy, Sicily, Sardinia, and '
			'Corsica ("Italia: annexis Insulis Sicilia, Sardinia et Corsica"), originally engraved by Tobias Conrad '
			'Lotter (1717–1777) and reissued in Augsburg by Johann Walch between 1797 and 1802; National Library of Poland.'
		),
		categories=('Old maps of Italy', 'Old maps of Sicily', 'Old maps of Sardinia', 'Tobias Conrad Lotter'),
		author_override='Tobias Conrad Lotter (1717–1777); Johann Walch (1757–1815)',
		date_override='1797–1802',
	),
	CuratedBatch57Item(
		seq=20,
		stem='Italia Antica secondo d Anville (Milan Batelli e Fanfani 1820 78 MP hand-colored classical map of Italy, Polona ZZK 22 968)',
		description_en=(
			'High-resolution 78-megapixel scan of the 1820 Milanese hand-colored historical map of ancient Italy '
			'after Jean-Baptiste Bourguignon d\'Anville ("Italia Antica secondo d\'Anville"), published by Batelli '
			'e Fanfani in Milan in 1820; National Library of Poland.'
		),
		categories=('Old maps of Italy',),
		author_override='Batelli e Fanfani (Milan, 1820) after Jean-Baptiste Bourguignon d\'Anville (1697–1782)',
		date_override='1820',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=21,
		stem='Hispania classical map of Roman Spain and Portugal (London Longman Rees Orme Brown and Green 1827 engraved map, Polona ZZK 9 944)',
		description_en=(
			'Engraved historical map of Roman Hispania ("Hispania", modern Spain and Portugal) published in London '
			'by Longman, Rees, Orme, Brown & Green in 1827; National Library of Poland.'
		),
		categories=('Old maps of Spain',),
		author_override='Longman, Rees, Orme, Brown & Green (London, 1827)',
		date_override='1827',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=22,
		stem='D. Robertson - The Beauties of Psalmody collection of sacred music (Edinburgh ca. 1800 engraved pastoral title page, Polona Mus.II.527)',
		description_en=(
			'Engraved title page with pastoral shepherd vignette for "The Beauties of Psalmody: A Collection of '
			'Sacred Music suitable to public or private devotion" containing hymn tunes by Haydn, Handel, Mozart, '
			'and Pleyel, compiled by D. Robertson in Edinburgh around 1800; National Library of Poland.'
		),
		categories=('Sheet music',),
		author_override='D. Robertson (fl. 1800)',
		date_override='ca. 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch57Item(
		seq=23,
		stem='Henri Herz - Variations for piano on La Cenerentola by Rossini Op. 60 (Mainz B. Schott 1829-1832 title page, Polona Mus.III.98.431)',
		description_en=(
			'Engraved title page of Austrian-French pianist Henri Herz\'s (1803–1888) piano variations Op. 60 on '
			'the cavatina from Gioachino Rossini\'s opera "La Cenerentola", published in Mainz by B. Schott\'s '
			'Söhne in 1829–1832; National Library of Poland.'
		),
		categories=('Sheet music', 'Henri Herz', 'Gioachino Rossini'),
		author_override='Henri Herz (1803–1888); Gioachino Rossini (1792–1868)',
		date_override='1829–1832',
	),
	CuratedBatch57Item(
		seq=24,
		stem='Henri Roubier - Ecole Pratique et Progressive des Ouvrages Classiques No. 43 Beethoven Pathetique (Paris S. Richault 1848 title page, Polona Mus.III.97.031)',
		description_en=(
			'Title page of French pianist Henri Roubier\'s (d. 1888) "École Pratique et Progressive des Ouvrages '
			'Classiques pour Piano", No. 43 (Ludwig van Beethoven\'s Sonata Pathétique), published in Paris by '
			'Simon Richault in 1848; National Library of Poland.'
		),
		categories=('Sheet music', 'Ludwig van Beethoven'),
		author_override='Henri Roubier (d. 1888); Ludwig van Beethoven (1770–1827)',
		date_override='1848',
	),
	CuratedBatch57Item(
		seq=25,
		stem='Theodor Dohler - Deux fantaisies sur Macbeth de G. Verdi Op. 72 (Vienna A. Diabelli 1851 sheet music title page, Polona Mus.III.149.882)',
		description_en=(
			'Engraved Viennese title page of German Romantic virtuoso pianist Theodor Döhler\'s (1814–1856) "Deux '
			'fantaisies sur des thèmes de l\'opéra Macbeth de G. Verdi" Op. 72, published in Vienna by Anton '
			'Diabelli & Comp. in 1851; National Library of Poland.'
		),
		categories=('Sheet music', 'Theodor Döhler', 'Giuseppe Verdi'),
		author_override='Theodor Döhler (1814–1856); Giuseppe Verdi (1813–1901)',
		date_override='1851',
	),
	CuratedBatch57Item(
		seq=27,
		stem='George Frideric Handel - Theodora Oratorio Vol. 8 of Handel-Gesellschaft Ausgabe (Leipzig Breitkopf & Hartel 1860 title page, Polona Mus.III.98.397-8)',
		description_en=(
			'Title page of Volume 8 ("Theodora, Oratorium") of the monumental complete edition "G. F. Händel\'s '
			'Werke" edited by Friedrich Chrysander for the Deutsche Händelgesellschaft and printed in Leipzig by '
			'Breitkopf & Härtel in 1860; National Library of Poland.'
		),
		categories=('Sheet music', 'Georg Friedrich Händel'),
		author_override='George Frideric Handel (1685–1759)',
		date_override='1860',
	),
	CuratedBatch57Item(
		seq=28,
		stem='Sydney Smith - Serenade de Gounod Op. 118 piano transcription (Warsaw Gebethner & Wolff ca. 1870 opening score page, Polona Mus.III.87.632)',
		description_en=(
			'Opening engraved piano-score page of English Victorian composer Sydney Smith\'s (1839–1889) concert '
			'transcription "Sérénade de Gounod" Op. 118 (after Charles Gounod, 1818–1893), published in Warsaw '
			'by Gebethner & Wolff around 1870; National Library of Poland.'
		),
		categories=('Sheet music', 'Charles Gounod'),
		author_override='Sydney Smith (1839–1889); Charles Gounod (1818–1893)',
		date_override='ca. 1870',
	),
	CuratedBatch57Item(
		seq=30,
		stem='Edward Stefan Lodwigowski - Reminiscences de l opera Halka de Stanislaw Moniuszko Op. 55 (Warsaw Gebethner & Wolff ca. 1870 opening page, Polona Mus.III.104.407)',
		description_en=(
			'Opening engraved piano-score page of Polish composer Edward Stefan Łodwigowski\'s (1815–1895) '
			'"Réminiscences de l\'opéra Halka de St. Moniuszko" Op. 55, published in Warsaw by Gebethner & Wolff '
			'around 1870; National Library of Poland.'
		),
		categories=('Sheet music', 'Stanisław Moniuszko'),
		author_override='Edward Stefan Łodwigowski (1815–1895); Stanisław Moniuszko (1819–1872)',
		date_override='ca. 1870',
	),
	CuratedBatch57Item(
		seq=32,
		stem='Ludwig van Beethoven - Trios Quartette und Quintette fur Streichinstrumente full score (Leipzig C. F. Peters ca. 1880 ornamental cover, Polona Mus.II.27.911)',
		description_en=(
			'Ornamental classical-bordered Leipzig C. F. Peters score cover for Ludwig van Beethoven\'s (1770–1827) '
			'"Trios, Quartette und Quintette für Streichinstrumente", published around 1880; National Library of Poland.'
		),
		categories=('Sheet music', 'Ludwig van Beethoven'),
		author_override='Ludwig van Beethoven (1770–1827)',
		date_override='ca. 1880',
	),
	CuratedBatch57Item(
		seq=34,
		stem='Maurycy Dietrich after Charles Gounod - Deux melodies de Charles Gounod paraphrases for piano (Warsaw Gustaw Sennewald ca. 1885 title page, Polona Mus.III.104.946)',
		description_en=(
			'Ornamental Warsaw title page of Maurycy Dietrich\'s (1816–1887) piano paraphrases "Deux mélodies de '
			'Charles Gounod" (Envoi de fleurs; Si la mort est le but), published by Gustaw Sennewald around 1885; '
			'National Library of Poland.'
		),
		categories=('Sheet music', 'Charles Gounod'),
		author_override='Maurycy Dietrich (1816–1887); Charles Gounod (1818–1893)',
		date_override='ca. 1885',
	),
	CuratedBatch57Item(
		seq=35,
		stem='Leo Delibes arranged by Zygmunt Noskowski - Krol powiedzial Le Roi l a dit comic opera excerpts (Warsaw Rajchman & Frendler 1888 illustrated cover, Polona Mus.III.80.061)',
		description_en=(
			'Ornate lithographic Warsaw cover of Polish-edition excerpts from Léo Delibes\'s (1836–1891) comic opera '
			'"Król powiedział (Le Roi l\'a dit)", arranged for piano by Zygmunt Noskowski (1846–1909) and published '
			'by Rajchman & Frendler in 1888; National Library of Poland.'
		),
		categories=('Sheet music', 'Léo Delibes', 'Zygmunt Noskowski'),
		author_override='Léo Delibes (1836–1891); Zygmunt Noskowski (1846–1909)',
		date_override='1888',
	),
	CuratedBatch57Item(
		seq=36,
		stem='Alexander Borodin - Prince Igor Overture Polovtsian Dances and March (Leipzig M. P. Belaieff 1889 first edition bilingual Russian-French cover, Polona Mus.III.109.320)',
		description_en=(
			'Bilingual Russian and French ornamental first-edition cover of Alexander Borodin\'s (1833–1887) '
			'"Prince Igor: Overture, Polovtsian Dances and March" (completed and orchestrated by Nikolai '
			'Rimsky-Korsakov, 1844–1908, and Alexander Glazunov, 1865–1936), published in Leipzig by M. P. Belaieff '
			'in 1889; National Library of Poland.'
		),
		categories=('Sheet music', 'Alexander Borodin', 'Prince Igor'),
		author_override='Alexander Borodin (1833–1887); Nikolai Rimsky-Korsakov (1844–1908); Alexander Glazunov (1865–1936)',
		date_override='1889',
	),
	CuratedBatch57Item(
		seq=37,
		stem='Mikhail Glinka - O pole pole aria from Ruslan and Lyudmila for cello and piano (Moscow A. Gutheil ca. 1890 cover, Polona Mus.III.160.868)',
		description_en=(
			'Moscow A. Gutheil edition cover for Mikhail Glinka\'s (1804–1857) celebrated aria "O pole, pole" from '
			'the opera "Ruslan and Lyudmila" arranged for violoncello and piano, published in Moscow around 1890; '
			'National Library of Poland.'
		),
		categories=('Sheet music', 'Mikhail Glinka'),
		author_override='Mikhail Glinka (1804–1857)',
		date_override='ca. 1890',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 57 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 57 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 57 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH57_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH57_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH57_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH57_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 57,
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
			f'UPLOADED [{order:02d}/{len(BATCH57_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 57,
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
		print(f'BATCH 57 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

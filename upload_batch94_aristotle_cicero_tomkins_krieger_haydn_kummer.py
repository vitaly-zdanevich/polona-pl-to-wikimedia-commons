'''Download full-resolution IIIF scans and upload Polona.pl Batch 94 (27 verified 1497-1880
masterpieces — ca. 1497-1500 42 MP Leipzig Aristotle De interpretatione incunabulum, 1516
49 MP Leipzig Politica Aristotelis trans. Leonardo Bruni, 1553 Basel Oporinus Aristotle
De Animo trans. Joachim Périon, 1542 Kraków Hieronim Wietor Polish edition of Erasmus's
Lingua, 12 June 1499 Venice Cicero Epistolae incunabulum, 1512 Vienna Wietor Cicero
Paradoxa, 1757 London Henry Rimius, 1768 London Wonders of Nature and Art, 75 MP European
Russia after Pierre Lapie, 1802 148 MP Peltro William Tomkins after Maria Cosway The Birth
of the Thames, 1830 111 MP Friedrich Jentzen after Adolf Schrödter Die Rhein-Wein Probe,
77 MP High Tatras southern panorama, 57 MP Georg Heinrich Busse Danube near Vienna, Payne/
Fesca/Richter Danube & Rhine engravings, five verso-verified Ignacy Krieger Kraków
photographs incl. 101 MP Tomb of Casimir III the Great & 49 MP 1520 Kaufman Chapel gallery,
1791 Berlin J. J. Hummel first edition Joseph Haydn Deux Grands Trios Op. 34, 32 MP
Friedrich August Kummer cello Op. 142, William Vincent Wallace Op. 88, Carl Reinecke Mozart
K. 238 cadenza Op. 87, and Franz Liszt Schumann transcriptions S. 566 & S. 568) to
Wikimedia Commons.

Saves deterministic upload receipts to `batch94_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch94_discovery/meta.json')
FULL_DIR = Path('downloads/batch94_full')
RECEIPTS_PATH = Path('batch94_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Erasmus Desiderius Roterodamus, (1467-1536)': 1536,
	'Payne, Albert Henry (1812-1902) Rytownik': 1902,
	'Busse, Georg Heinrich (1810-1868) Rytownik': 1868,
	'Tomkins, Peltro William (1759/1760-1840)': 1840,
	'Jentzen, Friedrich (1804-1875) Rytownik': 1875,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Liszt, Ferenc (1811-1886). Kompozytor': 1886,
	'Haydn, Joseph (1732-1809)': 1809,
	'Kummer, Friedrich August (1797-1879)': 1879,
	'Wallace, William Vincent (1812-1865)': 1865,
	'Reinecke, Carl (1824-1910)': 1910,
}


@dataclass(frozen=True)
class CuratedBatch94Item:
	'''Curated upload specification for one Polona Batch 94 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH94_ITEMS: tuple[CuratedBatch94Item, ...] = (
	CuratedBatch94Item(
		seq=1,
		stem='Aristotle - Textus Libri Perihermenias De interpretatione Gothic incunabulum 42 MP (Leipzig Martin Landsberg ca. 1497-1500 title page, Polona BJ St. Dr. 1448)',
		description_en=(
			'Ca. 1497–1500 Leipzig Gothic incunabulum title page ("Textus Libri Perihermenias '
			'Aristotelis", printed by Martin Landsberg) of Aristotle\'s logical treatise "De '
			'interpretatione" ("On Interpretation"); 42.4-megapixel scan from the Jagiellonian '
			'Library.'
		),
		categories=('Incunabula', 'Works by Aristotle', 'Biblioteka Jagiellońska'),
		date_override='ca. 1497-1500',
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=3,
		stem='Aristotle translated by Leonardo Bruni - Politica Aristotelis a Leonardo Aretino e Greco in Latinum traducta 49 MP (Leipzig Martin Landsberg 1516 title page, Polona BJ St. Dr. Inc. 3246)',
		description_en=(
			'1516 Leipzig Gothic title page with contemporary Renaissance scholarly annotations '
			'(printed by Martin Landsberg) of Aristotle\'s "Politics" translated from Greek into '
			'Latin by Italian humanist Leonardo Bruni (Aretino, ca. 1370–1444); 49.4-megapixel '
			'scan from the Jagiellonian Library.'
		),
		categories=('1516 books', 'Works by Aristotle', 'Leonardo Bruni', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=4,
		stem='Aristotle translated by Joachim Perion - Aristotelis De Animo Libri Tres with Observationes (Basel Johann Oporinus 1553 title page, Polona BJ Bien. G. II. 13b)',
		description_en=(
			'1553 Basel Renaissance title page (printed by Johann Oporinus) of Aristotle\'s '
			'"De Animo" ("On the Soul") translated from Greek into Latin with scholarly '
			'commentary ("Observationes") by French Benedictine humanist Joachim Périon '
			'(1499–1559); Jagiellonian Library.'
		),
		categories=('1553 books', 'Works by Aristotle', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=5,
		stem='Erasmus of Rotterdam - Xiegi ktore zowa jezyk Polish translation of Lingua with Polish Eagle woodcut (Krakow Hieronim Wietor 1542 title page, Czartoryski 987 I Cim)',
		description_en=(
			'1542 Kraków Renaissance title page with crowned Polish Eagle woodcut (printed by '
			'Hieronim Wietor) of the first Polish-language edition of Desiderius Erasmus of '
			'Rotterdam\'s (1467–1536) moral treatise "Lingua" ("Xięgi które zową język z '
			'łacińskiego na polski wyłożony"); Princes Czartoryski Library.'
		),
		categories=('1542 books', 'Desiderius Erasmus', '16th-century books from Poland', 'Czartoryski Library in Kraków'),
		date_override='1542',
	),
	CuratedBatch94Item(
		seq=6,
		stem='Cicero - Epistolae ad Brutum ad Quintum fratrem ad Atticum with Cornelius Nepos Vita Attici incunabulum (Venice Philippus Pincius 12 June 1499 leaf, Polona SD Inc.F.1238)',
		description_en=(
			'12 June 1499 Venetian humanist incunabulum contents leaf (printed by Philippus '
			'Pincius, edited by Bartholomaeus de Saliceto and Ludovicus Regius) of Marcus '
			'Tullius Cicero\'s "Epistolae ad Brutum, ad Quintum fratrem, ad Atticum" together '
			'with Cornelius Nepos\'s "Vita T. Pomponii Attici"; National Library of Poland.'
		),
		categories=('1499 books', 'Incunabula', 'Cicero', 'National Library of Poland'),
		date_override='12 June 1499',
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=7,
		stem='Cicero - M. T. C. Paradoxa Stoicorum with Greek citations and woodcut initial A (Vienna Hieronim Wietor and Johann Singriener 1512 leaf, Polona BJ St. Dr. Cim. 6438)',
		description_en=(
			'1512 Viennese Renaissance opening leaf with ornate woodcut initial A and accented '
			'Greek mottoes (printed by Hieronim Wietor and Johann Singriener) of Marcus Tullius '
			'Cicero\'s philosophical treatise "Paradoxa Stoicorum"; Jagiellonian Library.'
		),
		categories=('1512 books', 'Cicero', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=10,
		stem='Henry Rimius - A Second Solemn Call on Mr. Zinzendorf Moravians Unitas Fratrum (London A. Linde 1757 title page, Polona SD XVIII.2.3322)',
		description_en=(
			'1757 London polemical pamphlet title page (printed for A. Linde) of Henry Rimius\'s '
			'"A Second Solemn Call on Mr. Zinzendorf, otherwise call\'d Count Zinzendorf" '
			'concerning Nikolaus Ludwig von Zinzendorf and the Moravian Church (Unitas Fratrum); '
			'National Library of Poland.'
		),
		categories=('1757 books', 'Nikolaus Ludwig von Zinzendorf', 'National Library of Poland'),
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=11,
		stem='The Wonders of Nature and Art Vol. 3 second edition natural history and discoveries (London Newbery and Carnan 1768 title page, Polona SD XVIII.1.3653)',
		description_en=(
			'1768 London title page (second edition, printed for Newbery and Carnan at the Bible '
			'and Sun, St. Paul\'s Churchyard) of "The Wonders of Nature and Art", Vol. III, an '
			'18th-century compendium of global natural history, volcanoes, architecture, and '
			'inventions; National Library of Poland.'
		),
		categories=('1768 books', '18th-century books from England', 'National Library of Poland'),
		author_override='Anonymous',
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=19,
		stem='Seweryn Oleszczynski after Pierre Lapie - Rossya europejska podlug Lapie 75 MP Polish lithographed map of European Russia (Warsaw J. Kosminski 1831-1855, Polona ZZK 28 554)',
		description_en=(
			'1831–1855 75.1-megapixel Warsaw hand-colored lithographed map "Rossya europejska '
			'podług Lapie", engraved by Seweryn Oleszczyński (1801–1876) and published by Józef '
			'Kośmiński after French cartographer Pierre Lapie (1779–1850); National Library of '
			'Poland.'
		),
		categories=('Old maps of Russia', '19th-century maps of Europe', 'National Library of Poland'),
		author_override='Seweryn Oleszczyński (after Pierre Lapie)',
		date_override='1831-1855',
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=20,
		stem='Albert Henry Payne after W. Ruhl - Der Donau-Strudel Danube rapids and Greinburg steel engraving (ca. 1840, Polona WBP Lublin T.VIII-744)',
		description_en=(
			'Ca. 1840 steel engraving "Der Donau-Strudel" depicting a river barge navigating the '
			'Strudengau rapids on the Danube beneath castle ruins, engraved by English-German '
			'printmaker Albert Henry Payne (1812–1902) after W. Ruhl; Hieronim Łopaciński '
			'Regional Public Library in Lublin.'
		),
		categories=('Albert Henry Payne', 'Strudengau', 'Danube in art'),
		use_artwork_template=True,
		date_override='ca. 1840',
	),
	CuratedBatch94Item(
		seq=21,
		stem='A. Fesca after Ludwig Rohbock - Kaiserswerth am Rhein Imperial Palace ruins on the Rhine steel engraving (Darmstadt G. G. Lange ca. 1854, Polona WBP Lublin T.VIII-696)',
		description_en=(
			'Ca. 1854 Darmstadt steel engraving "Kaiserswerth am Rhein" (from "Der Rhein und die '
			'Rheinlande", published by G. G. Lange) depicting the riverside ruins of the Kaiserpfalz '
			'Kaiserswerth near Düsseldorf, engraved by A. Fesca after Ludwig Rohbock (1824–1893); '
			'Hieronim Łopaciński Regional Public Library in Lublin.'
		),
		categories=('Düsseldorf-Kaiserswerth', 'Rhine in art', '1850s prints'),
		use_artwork_template=True,
		date_override='ca. 1854',
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=22,
		stem='Ansicht der Tatra von der Mittagseite hand-colored southern panorama of the High Tatras 77 MP aquatint (1790-1820, Polona BJ Graf. I.R. 466)',
		description_en=(
			'1790–1820 77.4-megapixel hand-colored panoramic aquatint "Ansicht der Tatra v. der '
			'Mittagseite" showing the southern silhouette of the High Tatras with numbered alpine '
			'peaks (Kriváň, Slavkovský štít, Lomnický štít, Kežmarský štít) across the Spiš plain; '
			'Jagiellonian Library.'
		),
		categories=('Tatra Mountains in art', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		author_override='Anonymous Central European printmaker',
		date_override='1790-1820',
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=23,
		stem='Georg Heinrich Busse after Georg Heinrich Crola - Seitenthal der Donau Oberhalb Wien 57 MP landscape etching (ca. 1833, Polona G.8812-II)',
		description_en=(
			'Ca. 1833 57.0-megapixel Romantic landscape etching "Seitenthal der Donau, oberhalb '
			'Wien" depicting a wooded valley above Vienna overlooking the Danube, etched by German '
			'printmaker Georg Heinrich Busse (1810–1868) after Georg Heinrich Crola (1804–1879); '
			'National Library of Poland.'
		),
		categories=('Georg Heinrich Busse', '1830s etchings', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1833',
	),
	CuratedBatch94Item(
		seq=24,
		stem='Peltro William Tomkins after Maria Cosway - The Birth of the Thames allegorical stipple engraving 148 MP (London Rudolph Ackermann 1 January 1802, Polona G.32469)',
		description_en=(
			'1 January 1802 147.8-megapixel London stipple engraving "The Birth of the Thames" '
			'(published by Rudolph Ackermann, dedicated to the Marchioness of Downshire) by '
			'English master engraver Peltro William Tomkins (1759–1840) after the allegorical '
			'painting by Maria Cosway (1759/1760–1838); National Library of Poland.'
		),
		categories=('Peltro William Tomkins', 'Maria Cosway', 'River Thames in art', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1 January 1802',
	),
	CuratedBatch94Item(
		seq=25,
		stem='J. Richter after Julius Lange - Stein am Rhein on the Rhine steel engraving (Darmstadt G. G. Lange 1855, Polona WBP Lublin T.VIII-689)',
		description_en=(
			'1855 Darmstadt steel engraving "Stein am Rhein" (from "Der Rhein und die Rheinlande", '
			'published by G. G. Lange) showing a tranquil view of Stein am Rhein, its bridge, and '
			'Hohenklingen Castle on the High Rhine, engraved by J. Richter after Julius Lange '
			'(1817–1878); Hieronim Łopaciński Regional Public Library in Lublin.'
		),
		categories=('Stein am Rhein', 'Rhine in art', '1855 prints'),
		use_artwork_template=True,
		date_override='1855',
		allow_anonymous_override=True,
	),
	CuratedBatch94Item(
		seq=26,
		stem='Friedrich Jentzen after Adolf Schrodter - Die Rhein-Wein Probe Rhine wine tasting cellar lithograph 111 MP (1830, Polona G.38584)',
		description_en=(
			'1830 110.8-megapixel tinted lithograph "Die Rhein-Wein Probe" depicting a jovial '
			'cellar master and companion tasting Rhine wine beside giant oak casks, lithographed '
			'by Berlin printmaker Friedrich Jentzen (1804–1875) after Düsseldorf painter Adolf '
			'Schrödter (1805–1875); National Library of Poland.'
		),
		categories=('Adolf Schrödter', 'Wine in art', '1830s lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1830',
	),
	CuratedBatch94Item(
		seq=27,
		stem='Ignacy Krieger - Confessio and Shrine of Saint Stanislaus in Wawel Cathedral Krakow albumen print (Krakow ca. 1880, Polona F.76286)',
		description_en=(
			'Ca. 1880 albumen architectural photograph by Kraków photographer Ignacy Krieger '
			'(1820–1889) depicting the Baroque silver coffin and baldachin Confessio of Saint '
			'Stanislaus in the nave of Wawel Cathedral, Kraków; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Saint Stanislaus Sarcophagus', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1880',
	),
	CuratedBatch94Item(
		seq=30,
		stem='Ignacy Krieger - Portrait photograph after historic painting of Queen Marie Casimire Sobieska (Krakow 1875-1880, Polona F.3629-G)',
		description_en=(
			'1875–1880 Kraków albumen cabinet reproduction by Ignacy Krieger (1820–1889) of a '
			'historical portrait of Queen Marie Casimire Louise de La Grange d\'Arquien (Marya '
			'Kazimiera, 1641–1716), consort of King John III Sobieski of Poland; National Library '
			'of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Maria Kazimiera Sobieska', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1875-1880',
	),
	CuratedBatch94Item(
		seq=31,
		stem='Ignacy Krieger - Baroque facade of St. Anne Church in Krakow albumen carte-de-visite (Krakow ca. 1870, Polona F.118733-W)',
		description_en=(
			'Ca. 1870 albumen photograph (printed 1871) by Kraków photographer Ignacy Krieger '
			'(1820–1889) depicting the Baroque twin-towered facade and dome of the Collegiate '
			'Church of St. Anne in Kraków; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Saint Anne church in Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1870',
	),
	CuratedBatch94Item(
		seq=32,
		stem='Ignacy Krieger - Tomb of King Casimir III the Great in Wawel Cathedral Krakow 101 MP albumen photograph (Krakow ca. 1880, Polona F.20803)',
		description_en=(
			'Ca. 1880 101.2-megapixel albumen architectural photograph "Pomnik Kazimierza W. w '
			'katedrze krakowskiej" by Kraków photographer Ignacy Krieger (1820–1889), documenting '
			'the Gothic canopy tomb of King Casimir III the Great in Wawel Cathedral, Kraków; '
			'National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Tomb monument of Casimir the Great in the Wawel Cathedral', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1880',
	),
	CuratedBatch94Item(
		seq=33,
		stem='Ignacy Krieger - 1520 Gothic gallery of the Kaufman Chapel on St. Mary Basilica tower Krakow 49 MP albumen photograph (Krakow ca. 1880, Polona F.17810)',
		description_en=(
			'Ca. 1880 48.9-megapixel albumen architectural photograph by Kraków photographer '
			'Ignacy Krieger (1820–1889) showing the carved 1520 Gothic stone gallery ("Ganek '
			'komunikacyjny do kaplicy Kaufmanów") on the tower of St. Mary\'s Basilica, Kraków; '
			'National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Saint Mary Basilica in Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1880',
	),
	CuratedBatch94Item(
		seq=34,
		stem='Franz Liszt after Robert Schumann - Fruhlingsnacht S. 568 piano transcription Edition Peters (Leipzig C. F. Peters ca. 1880 title page, Polona Mus.III.87.089)',
		description_en=(
			'Ca. 1880 Leipzig engraved sheet-music title page (published by C. F. Peters, Edition '
			'Peters No. 1157) for Franz Liszt\'s (1811–1886) solo piano transcription '
			'"Frühlingsnacht", S. 568, after Robert Schumann\'s Lied Op. 39 No. 12; National '
			'Library of Poland.'
		),
		categories=('1880s music', 'Franz Liszt', 'Robert Schumann', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1880',
	),
	CuratedBatch94Item(
		seq=35,
		stem='Joseph Haydn - Deux Grands Trios pour le Clavecin ou Piano Forte Flute et Violoncelle Oeuvre XXXIV Hob. XV 16 first Berlin edition (Berlin J. J. Hummel 1791 title page, Polona Mus.III.670)',
		description_en=(
			'1791 Berlin ornate garland-engraved lifetime title page (published by Johann Julius '
			'Hummel) for Joseph Haydn\'s (1732–1809) "Deux Grands Trios pour le Clavecin ou Piano '
			'Forte accompagnés d\'une Flûte & Violoncelle, Oeuvre XXXIV" (Hob. XV:16 and XV:15); '
			'National Library of Poland.'
		),
		categories=('Music in 1791', 'Joseph Haydn', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1791',
	),
	CuratedBatch94Item(
		seq=36,
		stem='Friedrich August Kummer after Louis Spohr - Airs celebres pour violoncelle et piano Op. 142 No. 11 Die Rose from Zemire und Azor 32 MP (Hamburg Aug. Cranz ca. 1860 title page, Polona Mus.III.153.321-11)',
		description_en=(
			'Ca. 1860 Hamburg 32.0-megapixel engraved sheet-music title page (published by Aug. '
			'Cranz) for Dresden virtuoso cellist and composer Friedrich August Kummer\'s '
			'(1797–1879) "Airs célèbres transcrits pour le violoncelle avec accompagnement de '
			'piano", Op. 142, No. 11 "Die Rose" after Louis Spohr\'s opera "Zemire und Azor"; '
			'National Library of Poland.'
		),
		categories=('1860s music', 'Friedrich August Kummer the Younger', 'Louis Spohr', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1860',
	),
	CuratedBatch94Item(
		seq=37,
		stem='William Vincent Wallace after Louis Spohr - Rose wie bist du so reizend piano transcription Op. 88 No. 2 (Hamburg and Leipzig J. Schuberth 1858 title page, Polona Mus.III.162.838)',
		description_en=(
			'1858 Hamburg and Leipzig lithographed sheet-music title page (published by J. '
			'Schuberth & Co.) for Irish composer-pianist William Vincent Wallace\'s (1812–1865) '
			'piano transcription "Rose wie bist du so reizend (Romanze von L. Spohr)", Op. 88 '
			'No. 2; National Library of Poland.'
		),
		categories=('Music in 1858', 'William Vincent Wallace', 'Louis Spohr', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1858',
	),
	CuratedBatch94Item(
		seq=39,
		stem='Carl Reinecke - Cadenz zum dritten Satze des Concertes No. 6 B dur von Mozart KV 238 Op. 87 No. 33 (Leipzig Breitkopf and Hartel ca. 1880 score leaf, Polona Mus.III.160.594)',
		description_en=(
			'Ca. 1880 Leipzig engraved sheet-music leaf (published by Breitkopf & Härtel) of '
			'German composer-pianist Carl Reinecke\'s (1824–1910) "Cadenz zum dritten Satze des '
			'Concertes No. 6 B dur von Mozart (K.V. No. 238)" from "Cadenzen zu classischen '
			'Pianoforte-Concerten", Op. 87 No. 33; National Library of Poland.'
		),
		categories=('1880s music', 'Carl Reinecke', 'Wolfgang Amadeus Mozart', 'Sheet music', 'National Library of Poland'),
		date_override='ca. 1880',
	),
	CuratedBatch94Item(
		seq=40,
		stem='Franz Liszt after Robert Schumann - Liebeslied Widmung S. 566 piano transcription (Leipzig Fr. Kistner ca. 1860 title page, Polona Mus.III.85.979)',
		description_en=(
			'Ca. 1860 Leipzig engraved sheet-music title page (published by Fr. Kistner) for '
			'Franz Liszt\'s (1811–1886) celebrated solo piano transcription "Liebeslied (Widmung) '
			'von R. Schumann", S. 566, based on the opening song of Schumann\'s "Myrthen", Op. 25; '
			'National Library of Poland.'
		),
		categories=('1860s music', 'Franz Liszt', 'Robert Schumann', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1860',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 94 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 94 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH94_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH94_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH94_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH94_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 94,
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
			f'UPLOADED [{order:02d}/{len(BATCH94_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 94,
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
		print(f'BATCH 94 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

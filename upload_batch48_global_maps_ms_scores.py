'''Download full-resolution IIIF scans and upload Polona.pl Batch 48 (29 museum-grade 1401-1895 monumental 242-408 MP European & Mediterranean maps, medieval/Renaissance illuminated manuscripts, and classical master music scores: including 1635-1660 Namur, ca. 1683 301 MP Nicolaes Visscher Danube, 1747 Ancient Germany, 1752 Belgica, 1770 408 MP Tobias Conrad Lotter Mediterranean Sea, ca. 1770 242 MP Guillaume Delisle / Lotter Germania, 1401 & ca. 1475 Jagiellonian Biblia Latina manuscripts, ca. 1415 contemporary lifetime Jagiellonian manuscript of Stanisław of Skarbimierz Sermones, 1427 Breviarium Cracoviense, ca. 1445-1455 Breviarium Romanum, 1463 Nicolaus Trąba Statutes, 15th-c. Italian Renaissance white-vine illuminated Cicero Epistolae ad familiares, 1501-1523 Statuta Casimiri Magni painted velvet binding, 1531 Ancona 48 MP gold-leaf Augustinian Antiphonarium from Czartoryski Library, plus 1810-1895 scores by Joseph Gelinek/Haydn, Franz Liszt/Rossini Guillaume Tell & Soirées musicales, Julius Weiss/Beethoven, Handel-Gesellschaft Die Wahl des Herakles & Ottone, Chopin Op. 34 No. 3 & Op. 28 No. 15, Tchaikovsky 1887 first edition Mozartiana Op. 61, Richard Wagner Lohengrin arr. Theodor Uhlig & 1895 Tannhäuser illustrated L'Illustration, Edwin Schultz, Leopold Lewandowski/Mozart Marriage of Figaro, and Beethoven Pathétique Op. 13) to Wikimedia Commons.

Saves deterministic upload receipts to `batch48_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch48_global_maps_ms_scores/meta.json')
FULL_DIR = Path('downloads/batch48_full')
RECEIPTS_PATH = Path('batch48_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Visscher, Nicolaes (1649-1702)': 1702,
	'Lotter, Tobias Conrad (1717-1777) Autor Wydawca': 1777,
	'Delisle, Guillaume (1675-1726)': 1726,
	'Stanisław ze Skarbimierza (ca 1360-1431)': 1431,
	'Jelinek, Josef (1758-1825)': 1825,
	'Liszt, Ferenc (1811-1886). Kompozytor': 1886,
	'Weiss, Julius (1814-1898)': 1898,
	'Händel, Georg Friedrich (1685-1759)': 1759,
	'Chopin, Fryderyk (1810-1849)': 1849,
	'Czajkowski, Piotr (1840-1893)': 1893,
	'Wagner, Richard (1813-1883)': 1883,
	'Schultz, Edwin (1827-1907) Kompozytor': 1907,
	'Lewandowski, Leopold (1831-1896)': 1896,
	'Beethoven, Ludwig van (1770-1827)': 1827,
}


@dataclass(frozen=True)
class CuratedBatch48Item:
	'''Curated upload specification for one Polona Batch 48 map, illuminated manuscript, or classical score.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH48_ITEMS: tuple[CuratedBatch48Item, ...] = (
	CuratedBatch48Item(
		seq=1,
		stem='Namurcum - 17th-century Amsterdam bird-eye plan of fortified Namur at the Sambre and Meuse confluence (1635-1660 map, Polona ZZK 16 777)',
		description_en=(
			'Seventeenth-century Dutch bird\'s-eye copperplate plan of the fortified city and citadel of Namur '
			'("Namurcum") at the confluence of the Sambre and Meuse rivers, Amsterdam, 1635–1660.'
		),
		categories=('Old maps of Namur (city)', 'Old maps of Belgium'),
		date_override='1635–1660',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=2,
		stem='Nicolaes Visscher II - Danubius fluvius Europae maximus a fontibus ad ostia (Amsterdam ca. 1683 301 MP hand-colored baroque map of the entire Danube River, Polona ZZK 7 908)',
		description_en=(
			'Monumental 301 MP hand-colored Dutch Golden Age two-sheet map of the entire Danube River basin from '
			'its Black Forest sources through Vienna, Buda, and Belgrade to the Black Sea ("Danubius, fluvius '
			'Europae maximus, a fontibus ad ostia"), featuring an elaborate baroque allegorical cartouche, '
			'published in Amsterdam by Nicolaes Visscher II (1649–1702), ca. 1683.'
		),
		categories=('Old maps of the Danube', 'Nicolaes Visscher II'),
		author_override='Nicolaes Visscher II (1649–1702)',
		date_override='ca. 1683',
	),
	CuratedBatch48Item(
		seq=3,
		stem='Antient Germany (London 1747 engraved historical map of ancient Germania and the Baltic tribes, Polona ZZK 22 842)',
		description_en=(
			'1747 London copperplate historical map of classical antiquity in Central Europe ("Antient Germany"), '
			'depicting Germanic and Baltic tribes from the Rhine to the Vistula.'
		),
		categories=('Old maps of Germany',),
		date_override='1747',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=4,
		stem='Belgica oder Nieder Teutschland (Halle Johann Justinus Gebauer 1752 engraved map of the Low Countries, Polona ZZK 5 277)',
		description_en=(
			'1752 copperplate map of the historical Low Countries ("Belgica oder Nieder Teutschland"), published '
			'in Halle by Johann Justinus Gebauer, 1752.'
		),
		categories=('Old maps of Belgium', 'Old maps of the Netherlands'),
		date_override='1752',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=5,
		stem='Tobias Conrad Lotter - Carte Geographique representant la Mer Mediterranee (Augsburg 1770 408 MP hand-colored panoramic map of the Mediterranean Sea, Polona ZZK 28 029)',
		description_en=(
			'Ultra-high-resolution 408 MP hand-colored three-sheet panoramic map of the entire Mediterranean Sea '
			'and the Russo-Turkish naval theatre of war ("Carte Géographique représentant la Mer Méditerranée ou '
			'la seconde Partie du Théâtre de la Guerre entre les Russes et les Turcs"), published in Augsburg by '
			'Tobias Conrad Lotter (1717–1777), 1770.'
		),
		categories=('Old maps of the Mediterranean Sea', 'Maps by Tobias Conrad Lotter'),
		author_override='Tobias Conrad Lotter (1717–1777)',
		date_override='1770',
	),
	CuratedBatch48Item(
		seq=6,
		stem='Guillaume Delisle and Tobias Conrad Lotter - Germania secundum observationes Tychonis de Brahe Kepleri Snellii (Augsburg ca. 1770 242 MP hand-colored map of Germany, Polona ZZK 6 666)',
		description_en=(
			'Monumental 242 MP hand-colored map of the Holy Roman Empire and Germany based on the astronomical '
			'observations of Tycho Brahe, Johannes Kepler, and Willebrord Snell ("Germania secundum observationes '
			'Tychonis de Brahe, Kepleri, Snellii"), originally compiled by Guillaume Delisle (1675–1726) and '
			'published in Augsburg by Tobias Conrad Lotter (1717–1777), ca. 1770.'
		),
		categories=('Old maps of Germany', 'Maps by Guillaume Delisle', 'Maps by Tobias Conrad Lotter'),
		author_override='Guillaume Delisle (1675–1726); publisher Tobias Conrad Lotter (1717–1777)',
		date_override='ca. 1770',
	),
	CuratedBatch48Item(
		seq=8,
		stem='Biblia Latina Novum Testamentum cum prologis (1401 medieval glossed Latin New Testament manuscript folio, Polona BJ Rkp. 313 III)',
		description_en=(
			'Medieval 1401 Latin New Testament manuscript leaf with interlinear and marginal glosses ("Biblia '
			'Latina, Novum Testamentum: Matth.–Io., cum prologis et Pseudo-Walafridi Strabonis aliorumque '
			'glossis"); Jagiellonian Library, Kraków (BJ Rkp. 313 III).'
		),
		categories=('15th-century manuscripts', 'Latin Bibles', 'Biblioteka Jagiellońska'),
		date_override='1401',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=10,
		stem='Stanislaw of Skarbimierz - Sermones (ca. 1415 contemporary medieval rubricated manuscript folio from Jagiellonian Library, Polona BJ Rkp. 191 III)',
		description_en=(
			'Contemporary ca. 1415 Gothic two-column rubricated manuscript leaf of "Sermones" by Polish jurist '
			'and first Rector of the restored University of Kraków, Stanisław of Skarbimierz (Stanisław ze '
			'Skarbimierza, ca. 1360–1431); Jagiellonian Library, Kraków (BJ Rkp. 191 III).'
		),
		categories=('15th-century manuscripts', 'Stanisław of Skarbimierz', 'Biblioteka Jagiellońska'),
		author_override='Stanisław of Skarbimierz (ca. 1360–1431)',
		date_override='ca. 1415',
	),
	CuratedBatch48Item(
		seq=11,
		stem='Breviarium Cracoviense (1427 medieval Krakow liturgical manuscript calendar leaf in red and blue, Polona BJ Rkp. 1258 III)',
		description_en=(
			'1427 liturgical calendar leaf in red, blue, and black Gothic script from the "Breviarium '
			'Cracoviense" (Kraków Breviary); Jagiellonian Library, Kraków (BJ Rkp. 1258 III).'
		),
		categories=('15th-century manuscripts', 'Breviaries', 'Biblioteka Jagiellońska'),
		date_override='1427',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=14,
		stem='Breviarium Romanum (ca. 1445-1455 medieval Gothic rubricated manuscript folio, Polona Rps BOZ 65)',
		description_en=(
			'Mid-15th-century rubricated Gothic manuscript folio of a "Breviarium Romanum", ca. 1445–1455; '
			'Zamoyski Entail Library collection at the National Library of Poland (Rps BOZ 65).'
		),
		categories=('15th-century manuscripts', 'Breviaries'),
		date_override='ca. 1445–1455',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=15,
		stem='Statuta synodalia Vieluniensia et Calissiensia Nicolai Traba and Ioannes Calderinus (1463 canon law manuscript folio, Polona BJ Rkp. 343 III)',
		description_en=(
			'1463 medieval Polish canon-law codex leaf containing treatises by Giovanni Calderini (d. 1365) and '
			'the Wieluń–Kalisz Synodal Statutes of Archbishop Mikołaj Trąba; Jagiellonian Library, Kraków '
			'(BJ Rkp. 343 III).'
		),
		categories=('15th-century manuscripts', 'Biblioteka Jagiellońska'),
		date_override='1463',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=16,
		stem='Biblia Latina Novum Testamentum (ca. 1475 Jagiellonian illuminated opening folio with cobalt-blue and vermilion filigree initial, Polona BJ Rkp. 301 III)',
		description_en=(
			'Opening folio of a ca. 1475 Latin New Testament codex with a large cobalt-blue and vermilion '
			'penwork filigree initial "M"; Jagiellonian Library, Kraków (BJ Rkp. 301 III).'
		),
		categories=('15th-century manuscripts', '15th-century illuminated manuscripts', 'Latin Bibles', 'Biblioteka Jagiellońska'),
		date_override='ca. 1475',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=17,
		stem='Cicero - Epistolae ad familiares (15th-century Italian Renaissance white-vine gold-leaf illuminated manuscript opening leaf, Polona Rps 12509 II)',
		description_en=(
			'Fifteenth-century Italian humanist illuminated opening leaf of Marcus Tullius Cicero\'s (106–43 BC) '
			'"Epistolae ad familiares", decorated with a gold-leaf initial "E" and white-vine ("bianchi girari") '
			'floral marginalia and heraldic wreath; National Library of Poland (Rps 12509 II).'
		),
		categories=('15th-century manuscripts', '15th-century illuminated manuscripts', 'Cicero'),
		author_override='Marcus Tullius Cicero (106–43 BC)',
		date_override='15th century',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=18,
		stem='Statuta Casimiri Magni (Poland 1501-1523 Renaissance codex in crimson velvet binding with painted royal portrait of King Casimir III the Great, Polona Rps akc. 23809)',
		description_en=(
			'Early 16th-century Polish legal codex "Statuta Casimiri Magni" (Statutes of King Casimir the Great, '
			'1501–1523) in a crimson velvet binding inset with a painted portrait miniature of King Casimir III '
			'the Great; National Library of Poland (Rps akc. 23809/Przyb. 159/51).'
		),
		categories=('16th-century manuscripts', 'Casimir III of Poland'),
		date_override='1501–1523',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=19,
		stem='Antiphonarium Festivi Ordinis Eremitarum Sancti Augustini (Ancona 1531 48 MP Italian Renaissance gold-leaf illuminated choirbook leaf, Polona 2828 V Rkps)',
		description_en=(
			'Monumental 48 MP Italian Renaissance illuminated choirbook folio from the 1531 Ancona "Antiphonarium '
			'Festivi Ordinis Eremitarum Sancti Augustini" (Augustinian Hermits\' Antiphonary), featuring a rich '
			'polychrome narrative miniature, four-line musical notation, and full gold-leaf floral and jewel '
			'borders; Princes Czartoryski Library, National Museum in Kraków (2828 V Rkps).'
		),
		categories=('16th-century illuminated manuscripts', '16th-century manuscripts', 'Antiphonaries', 'Czartoryski Museum'),
		date_override='1531',
		allow_anonymous_override=True,
	),
	CuratedBatch48Item(
		seq=20,
		stem='Joseph Gelinek after Joseph Haydn - Andante tres favorit de Joseph Haydn avec Variations faciles (Offenbach J. Andre 1810-1811 title page, Polona Mus.II.19.215 Cim.)',
		description_en=(
			'Early engraved title page of Czech-Austrian composer and pianist Abbé Joseph Gelinek\'s (Josef '
			'Jelínek, 1758–1825) "Andante très favorit de Joseph Haydn avec Variations faciles pour le '
			'Piano-Forté", published in Offenbach am Main by Johann André, 1810–1811.'
		),
		categories=('Sheet music', 'Josef Gelinek', 'Joseph Haydn'),
		author_override='Joseph Gelinek (1758–1825); after Joseph Haydn (1732–1809)',
		date_override='1810–1811',
	),
	CuratedBatch48Item(
		seq=21,
		stem='Franz Liszt after Gioachino Rossini - Ouverture de l opera Guillaume Tell transcrite pour le piano (Mainz B. Schott 1842 title page, Polona Mus.III.96.992)',
		description_en=(
			'1842 Mainz B. Schott\'s Söhne edition title page of Franz Liszt\'s (1811–1886) monumental concert '
			'piano transcription of Gioachino Rossini\'s (1792–1868) "Ouverture de l\'opéra Guillaume Tell" '
			'(S. 552).'
		),
		categories=('Sheet music', 'Franz Liszt', 'William Tell (opera)', 'Gioachino Rossini'),
		author_override='Franz Liszt (1811–1886); after Gioachino Rossini (1792–1868)',
		date_override='1842',
	),
	CuratedBatch48Item(
		seq=22,
		stem='Julius Weiss after Beethoven and Schubert - Six morceaux instructives en forme de petites fantaisies (Berlin Ed. Bote and G. Bock 1852 ornamental title page, Polona Mus.III.104.481)',
		description_en=(
			'Ornamental 1852 Berlin Bote & Bock title page of German composer and music publisher Julius Weiss\'s '
			'(1814–1898) "Six morceaux instructives en forme de petites fantaisies sur des mélodies favoris de '
			'L. Beethoven et Fr. Schubert", Berlin, 1852.'
		),
		categories=('Sheet music', 'Ludwig van Beethoven'),
		author_override='Julius Weiss (1814–1898); after Ludwig van Beethoven (1770–1827)',
		date_override='1852',
	),
	CuratedBatch48Item(
		seq=25,
		stem='George Frideric Handel - Die Wahl des Herakles (The Choice of Hercules HWV 69) (Leipzig Breitkopf and Hartel 1864 Handel-Gesellschaft edition cover, Polona Mus.III.98.397-18)',
		description_en=(
			'Gold-stamped black cloth cover of Volume 18 ("Die Wahl des Herakles" / "The Choice of Hercules", '
			'HWV 69) of the historic complete "G. F. Händel\'s Werke" critical edition (edited by Friedrich '
			'Chrysander, 1826–1901), Leipzig: Breitkopf & Härtel, 1864.'
		),
		categories=('Sheet music', 'Georg Friedrich Händel'),
		author_override='George Frideric Handel (1685–1759)',
		date_override='1864',
	),
	CuratedBatch48Item(
		seq=26,
		stem='George Frideric Handel - Ottone Opern Bd. 12 (Leipzig Deutsche Handelgesellschaft 1881 critical edition title page, Polona Mus.III.98.397-66)',
		description_en=(
			'Blackletter title page of Volume 66 (Operas Vol. 12: "Ottone", HWV 15) of "Georg Friedrich Händels '
			'Werke: Ausgabe der Deutschen Händelgesellschaft", edited by Friedrich Chrysander (1826–1901), '
			'Leipzig, 1881.'
		),
		categories=('Sheet music', 'Georg Friedrich Händel', 'Ottone'),
		author_override='George Frideric Handel (1685–1759)',
		date_override='1881',
	),
	CuratedBatch48Item(
		seq=27,
		stem='Frederic Chopin - Valse brillante Op. 34 No. 3 (Warsaw Gebethner and Wolff 1875-1885 score opening page, Polona BJ Muz. 10456 III 4)',
		description_en=(
			'Opening engraved page of Frédéric Chopin\'s (1810–1849) "Valse brillante, Op. 34, No. 3" in F major, '
			'published in Warsaw by Gebethner & Wolff, 1875–1885; Jagiellonian Library, Kraków.'
		),
		categories=('Sheet music', 'Frédéric Chopin', 'Biblioteka Jagiellońska'),
		author_override='Frédéric Chopin (1810–1849)',
		date_override='1875–1885',
	),
	CuratedBatch48Item(
		seq=28,
		stem='Franz Liszt after Gioachino Rossini - Soirees musicales No. 2 La regata veneziana Notturno (Moscow P. Jurgenson ca. 1885 title page, Polona Mus.III.92.249)',
		description_en=(
			'Moscow P. Jurgenson "Compositions célèbres" title page of Franz Liszt\'s (1811–1886) "Soirées '
			'musicales de Rossini, S. 424, No. 2: La regata veneziana (Notturno)", ca. 1885.'
		),
		categories=('Sheet music', 'Franz Liszt', 'Gioachino Rossini'),
		author_override='Franz Liszt (1811–1886); after Gioachino Rossini (1792–1868)',
		date_override='ca. 1885',
	),
	CuratedBatch48Item(
		seq=29,
		stem='Pyotr Ilyich Tchaikovsky - Mozartiana Suite No. 4 Op. 61 (Moscow P. Jurgenson 1887 first edition title page, Polona Mus.II.27.814)',
		description_en=(
			'First edition Moscow P. Jurgenson title page of Pyotr Ilyich Tchaikovsky\'s (1840–1893) Orchestral '
			'Suite No. 4 in G major "Mozartiana", Op. 61 ("4 morceaux de W. A. Mozart"), 1887.'
		),
		categories=('Sheet music', 'Pyotr Ilyich Tchaikovsky', 'Wolfgang Amadeus Mozart'),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893); after Wolfgang Amadeus Mozart (1756–1791)',
		date_override='1887',
	),
	CuratedBatch48Item(
		seq=30,
		stem='Frederic Chopin - Prelude No. 15 in D-flat major Raindrop Op. 28 No. 15 (Saint Petersburg and Moscow V. Bessel 1890 score page, Polona BJ Muz. 10495 III 15)',
		description_en=(
			'1890 Saint Petersburg & Moscow V. Bessel edition score page of Frédéric Chopin\'s (1810–1849) '
			'"Prelude No. 15 in D-flat major" ("Raindrop", Op. 28, No. 15); Jagiellonian Library, Kraków.'
		),
		categories=('Sheet music', 'Frédéric Chopin', 'Biblioteka Jagiellońska'),
		author_override='Frédéric Chopin (1810–1849)',
		date_override='1890',
	),
	CuratedBatch48Item(
		seq=31,
		stem='Richard Wagner - Lohengrin complete vocal score arranged by Theodor Uhlig (Leipzig Breitkopf and Hartel ca. 1890 title page, Polona Mus.II.27.907)',
		description_en=(
			'Leipzig Breitkopf & Härtel title page of the complete vocal score ("Vollständiger Klavierauszug") '
			'of Richard Wagner\'s (1813–1883) romantic opera "Lohengrin", arranged for piano and voice by Wagner\'s '
			'close friend and advocate Theodor Uhlig (1822–1853), ca. 1890.'
		),
		categories=('Sheet music', 'Richard Wagner', 'Lohengrin'),
		author_override='Richard Wagner (1813–1883); vocal score arranged by Theodor Uhlig (1822–1853)',
		date_override='ca. 1890',
	),
	CuratedBatch48Item(
		seq=32,
		stem='Edwin Schultz after Joseph Haydn - Meisterstucke Klassischer Componisten Adagio Cantabile (Berlin C. Simon ca. 1890 portrait-medallion title page, Polona Mus.III.94.536)',
		description_en=(
			'Illustrated composer-portrait medallion cover of German composer Edwin Schultz\'s (1827–1907) '
			'"Meisterstücke Klassischer Componisten" piano arrangement of Joseph Haydn\'s Adagio Cantabile in '
			'A major, Berlin: C. Simon, ca. 1890.'
		),
		categories=('Sheet music', 'Joseph Haydn'),
		author_override='Edwin Schultz (1827–1907); after Joseph Haydn (1732–1809)',
		date_override='ca. 1890',
	),
	CuratedBatch48Item(
		seq=33,
		stem='Leopold Lewandowski after Wolfgang Amadeus Mozart - Polonaise sur des themes de l opera Le mariage de Figaro (Warsaw Gebethner and Wolff ca. 1890 title page, Polona BJ Muz. 9390 III)',
		description_en=(
			'Warsaw Gebethner & Wolff title page of Polish violinist and dance composer Leopold Leon '
			'Lewandowski\'s (1831–1896) "Polonaise sur des thèmes de l\'opéra \'Le mariage de Figaro\' de Mozart", '
			'ca. 1890; Jagiellonian Library, Kraków.'
		),
		categories=('Sheet music', 'Leopold Leon Lewandowski', 'Le nozze di Figaro', 'Wolfgang Amadeus Mozart', 'Biblioteka Jagiellońska'),
		author_override='Leopold Leon Lewandowski (1831–1896); after Wolfgang Amadeus Mozart (1756–1791)',
		date_override='ca. 1890',
	),
	CuratedBatch48Item(
		seq=34,
		stem='Ludwig van Beethoven - Piano Sonata No. 8 in C minor Pathetique Op. 13 (Moscow P. Jurgenson ca. 1890 score opening page, Polona Mus.III.103.003)',
		description_en=(
			'Engraved opening page of Ludwig van Beethoven\'s (1770–1827) Piano Sonata No. 8 in C minor, Op. 13 '
			'("Grande Sonate pathétique"), published in Moscow by P. Jurgenson, ca. 1890.'
		),
		categories=('Sheet music', 'Ludwig van Beethoven', 'Piano Sonata No. 8 (Beethoven)'),
		author_override='Ludwig van Beethoven (1770–1827)',
		date_override='ca. 1890',
	),
	CuratedBatch48Item(
		seq=35,
		stem='Richard Wagner - Tannhauser Act II March (Paris L Illustration 1895 illustrated musical supplement front page, Polona Mus.III.100.113)',
		description_en=(
			'1895 Paris "L\'Illustration" musical supplement front page featuring a detailed stage engraving of '
			'the Wartburg Singers\' Hall in Richard Wagner\'s (1813–1883) opera "Tannhäuser" above the piano '
			'score of the Act II Grand March.'
		),
		categories=('Sheet music', 'Richard Wagner', 'Tannhäuser'),
		author_override='Richard Wagner (1813–1883)',
		date_override='1895',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 48 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 48 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 48 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH48_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH48_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH48_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH48_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 48,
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
			f'UPLOADED [{order:02d}/{len(BATCH48_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 48,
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
		print(f'BATCH 48 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

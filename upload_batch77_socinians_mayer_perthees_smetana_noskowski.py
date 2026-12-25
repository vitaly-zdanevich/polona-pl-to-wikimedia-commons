'''Download full-resolution IIIF scans and upload Polona.pl Batch 77 (28 verified 1486-1891 incunabula, Raków Polish Brethren classics, 119-205 MP Baroque maps & 1746 Sambir saltworks manuscript map, and Czech/French/Polish music scores pushing the archive past 1,900 live files: including 1486 Basel Filelfo & 1493 Strasbourg Carolus Maneken incunabula, 1606 Hanau Bartholomäus Keckermann Systema logicae, 1614 Raków Fausto Sozzini & 1634 Raków Jonasz Szlichtyng, 1627 Kraków Paweł Piasecki, 1630 Amsterdam Samuel Przypkowski De pace et concordia ecclesiae, 1670 Aegidius Strauch De Computo Gregoriano, 1742 164 MP Seutter Bern, 1746 191.5 MP Johann Gottfried Borlach manuscript map of Sambir, 1749 205 MP Tobias Mayer Silesia [14.8x higher res than Commons], 1715-1756 Pomerania, 1773 129 MP Karol de Perthées Poland, 1821 Warsaw Letronne Italy, 1823-1825 Kurpiński & F. K. Ogiński Warsaw first editions, Liszt/Wagner Tannhäuser, ca. 1875 Lemoch, ca. 1880 Paris Bizet Carmen Habanera & Warsaw L'Amour, Prague Smetana Am Seegestade & České tance, Breslau Noskowski Zigeunertanz & Morskie Oko Op. 19, and Kraków Żeleński scores) to Wikimedia Commons.

Saves deterministic upload receipts to `batch77_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch77_discovery/meta.json')
FULL_DIR = Path('downloads/batch77_full')
RECEIPTS_PATH = Path('batch77_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Philelphus, Ioannes Marius (1426-1480)': 1480,
	'Manneken, Carolus (1413-1493)': 1493,
	'Keckermann, Bartłomiej (ok. 1572-1609) Autor': 1609,
	'Socyn, Faust (1539-1604)': 1604,
	'Piasecki, Paweł (1579-1649)': 1649,
	'Przypkowski, Samuel (1592-1670)': 1670,
	'Szlichtyng, Jonasz (1592-1661)': 1661,
	'Strauch, Aegidius (1632-1682)': 1682,
	'Seutter, Matthäus (1678-1756)': 1756,
	'Borlach, Johann Gottfried (1687-1768)': 1768,
	'Mayer, Tobias (1723-1762). Autor': 1762,
	'Perthées, Karol de (1740-1815)': 1815,
	'Grabowski, Stanisław ( -1852)': 1852,
	'Ogiński, Franciszek Ksawery (1801-1837)': 1837,
	'Kurpiński, Karol': 1857,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Lemoch, Jan Nepomucen (1810-1863)': 1863,
	'Bizet, Georges (1838-1875)': 1875,
	'Bizet, Georges (1838-1875). Kompozytor': 1875,
	'Smetana, Bedřich (1824-1884)': 1884,
	'Smetana, Bedřich (1824-1884). Kompozytor': 1884,
	'Żeleński, Władysław (1837-1921)': 1921,
	'Noskowski, Zygmunt (1846-1909)': 1909,
}


@dataclass(frozen=True)
class CuratedBatch77Item:
	'''Curated upload specification for one Polona Batch 77 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH77_ITEMS: tuple[CuratedBatch77Item, ...] = (
	CuratedBatch77Item(
		seq=1,
		stem='Giovanni Mario Filelfo - Novum epistolarium (Basel Johann Amerbach 1486 incunabulum register leaf, Polona BJ St. Dr. Inc. 301)',
		description_en=(
			'1486 Basel incunabulum opening leaf (printed by Johann Amerbach) of Italian humanist Giovanni Mario '
			'Filelfo\'s (1426–1480) Latin letter-writing manual "Novum epistolarium"; Jagiellonian Library, Kraków.'
		),
		categories=('1486 books', 'Incunabula', 'Biblioteka Jagiellońska'),
		author_override='Giovanni Mario Filelfo (1426–1480)',
		date_override='1486',
	),
	CuratedBatch77Item(
		seq=2,
		stem='Carolus Maneken Viruli - Formulae epistolarum (Strasbourg Georg Husner 1493 Gothic incunabulum title page, Polona BJ St. Dr. Inc. 61)',
		description_en=(
			'1493 Strasbourg Gothic incunabulum title page (printed by Georg Husner) of Leuven professor Carolus '
			'Maneken\'s (Carolus Viruli, 1413–1493) celebrated Latin epistolography textbook "Formulae '
			'epistolarum"; Jagiellonian Library, Kraków.'
		),
		categories=('1493 books', 'Incunabula', 'Biblioteka Jagiellońska'),
		author_override='Carolus Maneken (1413–1493)',
		date_override='1493',
	),
	CuratedBatch77Item(
		seq=4,
		stem='Bartholomaus Keckermann - Systema logicae tribus libris adornatum (Hanau Wilhelm Antonius 1606 title page, Polona SD XVII.3.8056 adl.)',
		description_en=(
			'1606 Hanau title page (printed by Wilhelm Antonius) of Gdańsk philosopher and polymath Bartholomäus '
			'Keckermann\'s (ca. 1572–1609) influential logical textbook "Systema logicae, tribus libris adornatum"; '
			'National Library of Poland.'
		),
		categories=('Books about logic', '1606 books'),
		author_override='Bartholomäus Keckermann (ca. 1572–1609)',
		date_override='1606',
	),
	CuratedBatch77Item(
		seq=5,
		stem='Fausto Sozzini - Commentarius In Epistolam Iohannis Apostoli Primam (Rakow Sebastian Sternacki 1614 Polish Brethren press title page, Polona BJ St. Dr. 585211 I)',
		description_en=(
			'1614 Raków title page (printed by Sebastian Sternacki at the Polish Brethren press) of Italian-Polish '
			'Unitarian theologian Fausto Sozzini\'s (Faust Socyn, 1539–1604) "Commentarius In Epistolam Iohannis '
			'Apostoli Primam"; Jagiellonian Library, Kraków.'
		),
		categories=('Fausto Sozzini', 'Polish Brethren', '1614 books', 'Biblioteka Jagiellońska'),
		author_override='Fausto Sozzini (1539–1604)',
		date_override='1614',
	),
	CuratedBatch77Item(
		seq=6,
		stem='Pawel Piasecki - Praxis episcopalis ea quae officium et potestatem episcopi concernunt (Krakow Franciszek Cezary 1627 red-and-black title page, Polona SD W.1.1438)',
		description_en=(
			'1627 Kraków red-and-black Baroque title page (printed by Franciszek Cezary) of Polish bishop and '
			'chronicler Paweł Piasecki\'s (1579–1649) canon law treatise "Praxis episcopalis"; National Library '
			'of Poland.'
		),
		categories=('Paweł Piasecki', '1627 books'),
		author_override='Paweł Piasecki (1579–1649)',
		date_override='1627',
	),
	CuratedBatch77Item(
		seq=7,
		stem='Samuel Przypkowski - Anonymi dissertatio De pace et concordia ecclesiae (Eleutheropolis Amsterdam 1630 Socinian toleration treatise title page, Polona SD XVII.1.543)',
		description_en=(
			'1630 Amsterdam ("Eleutheropoli") edition title page of Polish Brethren thinker Samuel Przypkowski\'s '
			'(1592–1670) landmark religious toleration treatise "Dissertatio de pace et concordia ecclesiae"; '
			'National Library of Poland.'
		),
		categories=('Polish Brethren', '1630 books'),
		author_override='Samuel Przypkowski (1592–1670)',
		date_override='1630',
	),
	CuratedBatch77Item(
		seq=8,
		stem='Jonasz Szlichtyng - Commentarius In Epistolam ad Hebraeos (Rakow Pawel Sternacki 1634 Polish Brethren press title page, Polona BJ St. Dr. 311283 I)',
		description_en=(
			'1634 Raków title page (printed by Paweł Sternacki at the Polish Brethren Academy press) of Socinian '
			'theologian Jonasz Szlichtyng\'s (1592–1661) biblical commentary "Commentarius In Epistolam ad '
			'Hebraeos"; Jagiellonian Library, Kraków.'
		),
		categories=('Jonasz Szlichtyng', 'Polish Brethren', '1634 books', 'Biblioteka Jagiellońska'),
		author_override='Jonasz Szlichtyng (1592–1661)',
		date_override='1634',
	),
	CuratedBatch77Item(
		seq=10,
		stem='Aegidius Strauch - De Computo Gregoriano Seu Stylo Novo Dissertatio (1670 Gregorian calendar treatise title page, Polona BJ St. Dr. 594735 II)',
		description_en=(
			'1670 Baroque title page of Wittenberg-Gdańsk mathematician and chronologist Aegidius Strauch II\'s '
			'(1632–1682) calendar treatise "De Computo Gregoriano, Seu Stylo Novo, Dissertatio"; Jagiellonian '
			'Library, Kraków.'
		),
		categories=('1670 books', 'Biblioteka Jagiellońska'),
		author_override='Aegidius Strauch II (1632–1682)',
		date_override='1670',
	),
	CuratedBatch77Item(
		seq=12,
		stem='Matthaus Seutter - Mappa geographica illustris Helvetiorum Reipublicae Bernensis Canton of Bern (Augsburg 1740-1742 164 MP hand-colored map, Polona ZZK 6 708)',
		description_en=(
			'Monumental 164 MP 1740–1742 Augsburg hand-colored copperplate map of the Republic and Canton of Bern in '
			'Switzerland ("Mappa geographica illustris Helvetiorum Reipublicae Bernensis") by Matthäus Seutter '
			'(1678–1756); National Library of Poland.'
		),
		categories=('Maps by Matthäus Seutter', 'Old maps of the canton of Bern'),
		author_override='Matthäus Seutter (1678–1756)',
		date_override='1740–1742',
	),
	CuratedBatch77Item(
		seq=13,
		stem='Johann Gottfried Borlach - Charta von der Oeconomie Sambor royal saltworks domain (1746 192 MP hand-drawn manuscript map, Polona ZZK 41 626)',
		description_en=(
			'Monumental 192 MP 1746 hand-drawn and watercolor manuscript estate map "Charta von der Oeconomie '
			'Sambor" (Sambir royal saltworks domain in Ruthenia / Galicia) by Polish-Saxon royal mining engineer '
			'Johann Gottfried Borlach (1687–1768); National Library of Poland.'
		),
		categories=('Johann Gottfried Borlach', 'Sambir'),
		author_override='Johann Gottfried Borlach (1687–1768)',
		date_override='1746',
	),
	CuratedBatch77Item(
		seq=14,
		stem='Tobias Mayer and Homann Heirs - Ducatus Silesiae Tabula geographica generalis (Nuremberg 1749 205 MP hand-colored map of Silesia, Polona ZZK 1 566)',
		description_en=(
			'Monumental 205 MP 1749 Nuremberg hand-colored copperplate map of Silesia ("Ducatus Silesiae Tabula '
			'geographica generalis") drawn by celebrated German astronomer-cartographer Tobias Mayer (1723–1762) '
			'and published by Homann Heirs; National Library of Poland.'
		),
		categories=('Tobias Mayer', 'Maps by Homannsche Erben', 'Old maps of Silesia'),
		author_override='Tobias Mayer (1723–1762); Homann Heirs (Nuremberg, 1749)',
		date_override='1749',
	),
	CuratedBatch77Item(
		seq=15,
		stem='Theatrum Belli Pommerani Pomerania and Rugen Baltic theater map (Berlin I. A. Rudiger 1715-1756 119 MP engraved map, Polona ZZK 8 094)',
		description_en=(
			'Monumental 119 MP 18th-century Berlin engraved war-theater map of Pomerania, Rügen, and the Baltic '
			'coast ("Theatrum Belli Pommerani") published by Johann Andreas Rüdiger; National Library of Poland.'
		),
		categories=('Old maps of Pomerania',),
		author_override='Johann Andreas Rüdiger (Berlin publisher, 1715–1756)',
		date_override='1715–1756',
		allow_anonymous_override=True,
	),
	CuratedBatch77Item(
		seq=16,
		stem='Karol de Perthees - Carte Generale et Itineraire de Pologne (Warsaw Michal Groll 1773 129 MP Enlightenment map of Poland, Polona ZZK 283)',
		description_en=(
			'Monumental 129 MP 1773 Warsaw hand-colored copperplate map of Poland ("Carte Générale & Itinéraire de '
			'Pologne") by Royal Cartographer Karol de Perthées (Hermann Karl von Perthées, 1740–1815), published by '
			'Michał Gröll, Royal Bookseller; National Library of Poland.'
		),
		categories=('Karol de Perthées', 'Old maps of Poland'),
		author_override='Karol de Perthées (1740–1815)',
		date_override='1773',
	),
	CuratedBatch77Item(
		seq=17,
		stem='Carte generale de l Italie Mappa Wloch Warsaw bilingual lithographed map (Warsaw Louis Letronne 1821 146 MP map of Italy, Polona ZZK 7 700)',
		description_en=(
			'Monumental 146 MP 1821 Warsaw bilingual French-Polish lithographed map of Italy ("Carte générale de '
			'l\'Italie = Mappa Włoch") printed at Louis Letronne\'s Warsaw lithography press; National Library '
			'of Poland.'
		),
		categories=('Old maps of Italy',),
		author_override='Litografia L. Letronne, Warsaw (1821)',
		date_override='1821',
		allow_anonymous_override=True,
	),
	CuratedBatch77Item(
		seq=18,
		stem='Stanislaw Grabowski - Grande Polonaise pour le piano-forte dedicated to Karol Kurpinski (Warsaw A. Brzezina 1823 title page, Polona BJ Muz. 6074 IV)',
		description_en=(
			'1823 Warsaw lithographed title page (published by Antoni Brzezina & Co.) of Stanisław Grabowski\'s '
			'(d. 1852) "Grande Polonaise pour le piano-forte", dedicated to Polish composer Karol Kurpiński; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('Karol Kurpiński', 'Sheet music', 'Biblioteka Jagiellońska'),
		author_override='Stanisław Grabowski (d. 1852)',
		date_override='1823',
	),
	CuratedBatch77Item(
		seq=19,
		stem='Franciszek Ksawery Oginski - Trois Polonaises pour le forte-piano dedicated to Prince Michal Kleofas Oginski (Warsaw F. Klukowski ca. 1825 title page, Polona Mus.II.21.770 Cim.)',
		description_en=(
			'ca. 1825 Warsaw engraved first-edition title page (published by F. Klukowski) of Franciszek Ksawery '
			'Ogiński\'s (1801–1837) "Trois Polonaises pour le forte-piano", dedicated to composer-statesman Prince '
			'Michał Kleofas Ogiński; National Library of Poland.'
		),
		categories=('Michał Kleofas Ogiński', 'Sheet music'),
		author_override='Franciszek Ksawery Ogiński (1801–1837)',
		date_override='ca. 1825',
	),
	CuratedBatch77Item(
		seq=20,
		stem='Karol Kurpinski - Potpourri czyli Waryacye on Polish national themes dedicated to Jozef Krogulski (Warsaw A. Brzezina 1825 lifetime title page, Polona Mus.III.111.019 Cim.)',
		description_en=(
			'1825 Warsaw lithographed lifetime first-edition title page (published by Antoni Brzezina) of Polish '
			'opera composer Karol Kurpiński\'s (1785–1857) "Potpourri czyli Waryacye z różnych tematów narodowych", '
			'dedicated to seven-year-old pianist prodigy Józef Krogulski; National Library of Poland.'
		),
		categories=('Karol Kurpiński', 'Sheet music'),
		author_override='Karol Kurpiński (1785–1857)',
		date_override='1825',
	),
	CuratedBatch77Item(
		seq=22,
		stem='Franz Liszt after Richard Wagner - Marche de l Opera Tannhauser for solo piano (ca. 1870 engraved score page, Polona Mus.III.84.627)',
		description_en=(
			'ca. 1870 engraved score page of Franz Liszt\'s (1811–1886) concert transcription of the March from '
			'Richard Wagner\'s (1813–1883) opera "Tannhäuser"; National Library of Poland.'
		),
		categories=('Franz Liszt', 'Tannhäuser', 'Richard Wagner', 'Sheet music'),
		author_override='Franz Liszt (1811–1886); after Richard Wagner (1813–1883)',
		date_override='ca. 1870',
	),
	CuratedBatch77Item(
		seq=24,
		stem='Jan Nepomucen Lemoch - Andante de concert pour le piano Op. 7 dedicated to Karolina Elsner (Krakow Juliusz Wildt ca. 1875 title page, Polona BJ Muz. 8816 III)',
		description_en=(
			'ca. 1875 Kraków lithographed title page (published by Juliusz Wildt) of Polish-Bohemian composer Jan '
			'Nepomucen Lemoch\'s (1810–1863) "Andante de concert pour le piano", Op. 7, dedicated to Karolina '
			'Elsner; Jagiellonian Library, Kraków.'
		),
		categories=('Sheet music', 'Biblioteka Jagiellońska'),
		author_override='Jan Nepomucen Lemoch (1810–1863)',
		date_override='ca. 1875',
	),
	CuratedBatch77Item(
		seq=25,
		stem='Georges Bizet - Carmen Opera comique en 4 actes Habanera (Paris Choudens ca. 1880 illustrated cover, Polona Mus.III.63.841)',
		description_en=(
			'ca. 1880 Paris illustrated theatrical vocal-score cover (published by Choudens, Théâtre de l\'Opéra '
			'Comique) for the Habanera from Georges Bizet\'s (1838–1875) opera "Carmen"; National Library of Poland.'
		),
		categories=('Georges Bizet', 'Carmen', 'Sheet music'),
		author_override='Georges Bizet (1838–1875)',
		date_override='ca. 1880',
	),
	CuratedBatch77Item(
		seq=26,
		stem='Franz Liszt after Richard Wagner - Einzug der Gaste auf Wartburg aus Tannhauser (Leipzig Breitkopf and Hartel ca. 1880 Klavier-Bibliothek cover, Polona Mus.III.80.203)',
		description_en=(
			'ca. 1880 Leipzig series cover ("Breitkopf & Härtel\'s Klavier-Bibliothek") for Franz Liszt\'s '
			'(1811–1886) piano transcription "Einzug der Gäste auf Wartburg" from Richard Wagner\'s "Tannhäuser"; '
			'National Library of Poland.'
		),
		categories=('Franz Liszt', 'Tannhäuser', 'Richard Wagner', 'Sheet music'),
		author_override='Franz Liszt (1811–1886); after Richard Wagner (1813–1883)',
		date_override='ca. 1880',
	),
	CuratedBatch77Item(
		seq=27,
		stem='Bedrich Smetana - Na brehu morskem Am Seegestade concert etude Op. 17 (Prague E. Wetzler ca. 1880 lifetime bilingual cover, Polona Mus.III.67.311)',
		description_en=(
			'ca. 1880 Prague bilingual Czech-German lifetime cover (published by E. Wetzler) of Czech composer '
			'Bedřich Smetana\'s (1824–1884) piano concert study "Na břehu mořském / Am Seegestade" (On the '
			'Seashore), Op. 17; National Library of Poland.'
		),
		categories=('Bedřich Smetana', 'Sheet music'),
		author_override='Bedřich Smetana (1824–1884)',
		date_override='ca. 1880',
	),
	CuratedBatch77Item(
		seq=28,
		stem='Wladyslaw Zelenski - Marzenia dziewczyny Polish art song dedicated to his wife Wanda (Krakow S. A. Krzyzanowski ca. 1880 title page, Polona BJ Muz. 3896 III)',
		description_en=(
			'ca. 1880 Kraków lithographed lifetime title page (published by S. A. Krzyżanowski) of Polish composer '
			'Władysław Żeleński\'s (1837–1921) song "Marzenia dziewczyny", dedicated to his wife Wanda; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('Władysław Żeleński', 'Sheet music', 'Biblioteka Jagiellońska'),
		author_override='Władysław Żeleński (1837–1921)',
		date_override='ca. 1880',
	),
	CuratedBatch77Item(
		seq=29,
		stem='Zygmunt Noskowski - Zigeunertanz Taniec cyganski and Ukrainischer Tanz Kolomyjka Op. 20 (Wroclaw Julius Hainauer 1880-1885 first edition cover, Polona Mus.III.79.336-1)',
		description_en=(
			'1880–1885 Breslau (Wrocław) first-edition pink-bordered title page (published by Julius Hainauer) of '
			'Polish composer Zygmunt Noskowski\'s (1846–1909) orchestral ballet music "Zigeunertanz (Taniec cygański) '
			'und Ukrainischer Tanz (Kołomyjka)" from "Die einsame Hütte" ("Chata za wsią"), dedicated to Princess '
			'Marcelina Czartoryska; National Library of Poland.'
		),
		categories=('Zygmunt Noskowski', 'Sheet music'),
		author_override='Zygmunt Noskowski (1846–1909)',
		date_override='1880–1885',
	),
	CuratedBatch77Item(
		seq=30,
		stem='Georges Bizet - Milosc L Amour Polish-French vocal edition (Warsaw F. Hosick ca. 1890 30 MP score page, Polona Mus.III.95.426)',
		description_en=(
			'ca. 1890 Warsaw bilingual Polish-French edition score page (published by Ferdynand Hösick) of Georges '
			'Bizet\'s (1838–1875) vocal piece "Miłość / L\'Amour"; National Library of Poland.'
		),
		categories=('Georges Bizet', 'Sheet music'),
		author_override='Georges Bizet (1838–1875)',
		date_override='ca. 1890',
	),
	CuratedBatch77Item(
		seq=31,
		stem='Bedrich Smetana - Ceske tance Bohmische Tanze Polky Czech Dances for solo piano (Prague F. A. Urbanek ca. 1890 illustrated cover, Polona Mus.III.98.262)',
		description_en=(
			'ca. 1890 Prague bilingual Czech-German illustrated floral title page (published by František Augustin '
			'Urbánek) of Bedřich Smetana\'s (1824–1884) iconic piano cycle "České tance: Polky / Böhmische Tänze" '
			'(Czech Dances); National Library of Poland.'
		),
		categories=('Bedřich Smetana', 'Sheet music'),
		author_override='Bedřich Smetana (1824–1884)',
		date_override='ca. 1890',
	),
	CuratedBatch77Item(
		seq=32,
		stem='Zygmunt Noskowski - Morskie Oko Das Meerauge Concert Overture for Orchestra Op. 19 (Wroclaw Julius Hainauer 1886-1891 first edition cover, Polona Mus.III.80.730 Cim.)',
		description_en=(
			'1886–1891 Breslau (Wrocław) ornamental first-edition title page (published by Julius Hainauer) of '
			'Polish composer Zygmunt Noskowski\'s (1846–1909) Tatra Mountains symphonic concert overture "Morskie '
			'Oko / Das Meerauge", Op. 19; National Library of Poland.'
		),
		categories=('Zygmunt Noskowski', 'Sheet music'),
		author_override='Zygmunt Noskowski (1846–1909)',
		date_override='1886–1891',
	),
	CuratedBatch77Item(
		seq=33,
		stem='Wladyslaw Zelenski - Te rozkwitle cicho drzewa art song to lyrics by Adam Mickiewicz (Krakow S. A. Krzyzanowski 1890-1891 first edition cover, Polona Mus.III.83.317)',
		description_en=(
			'1890–1891 Kraków blue-printed first-edition title page (published by S. A. Krzyżanowski) of Władysław '
			'Żeleński\'s (1837–1921) song "Te rozkwitłe cicho drzewa" set to poetry by Adam Mickiewicz; National '
			'Library of Poland.'
		),
		categories=('Władysław Żeleński', 'Adam Mickiewicz', 'Sheet music'),
		author_override='Władysław Żeleński (1837–1921); lyrics by Adam Mickiewicz (1798–1855)',
		date_override='1890–1891',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 77 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 77 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 77 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH77_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH77_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH77_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH77_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 77,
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
			f'UPLOADED [{order:02d}/{len(BATCH77_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 77,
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
		print(f'BATCH 77 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 81 (36 verified 1497-1890
incunabula, Renaissance humanism & Reformation woodcut title pages, 1700-1825 Vienna/Paris/Riga/
Ottoman/202 MP Homann North America-Mexico maps, 68-70 MP Félix Bonfils Athens monuments photography,
1819-1858 Kraków concert playbills & Marcin Molski, and 1817-1890 Spohr/Kurpiński/Herz/Henselt/Chopin
scores: pushing our archive past 2,035+ live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch81_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch81_discovery/meta.json')
FULL_DIR = Path('downloads/batch81_full')
RECEIPTS_PATH = Path('batch81_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Zell, Heinrich (1518-1564)': 1564,
	'Erasmus Roterodamus (1467-1536)': 1536,
	'Melanchthon, Philipp (1497-1560)': 1560,
	'Melanchthon, Philipp (1497-1560) Autor': 1560,
	'Homann, Johann Baptist (1664-1724). Autor Wydawca': 1724,
	'Homann, Johann Baptist (1664-1724) Autor Wydawca': 1724,
	'Bonfils, Félix (1831-1885)': 1885,
	'Molski, Marcin (1752-1822). Autor': 1822,
	'Herz, Henri (1803-1888)': 1888,
	'Henselt, Adolf von (1814-1889)': 1889,
	'Kurpiński, Karol (1785-1857)': 1857,
	'Spohr, Louis (1784-1859)': 1859,
	'Chopin, Fryderyk (1810-1849)': 1849,
}


@dataclass(frozen=True)
class CuratedBatch81Item:
	'''Curated upload specification for one Polona Batch 81 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH81_ITEMS: tuple[CuratedBatch81Item, ...] = (
	CuratedBatch81Item(
		seq=1,
		stem='Marcus Tullius Cicero edited by Alexander Minutianus - Opera first collected edition (Milan Guillermus Le Signerre 23 November 1498 58 MP incunabulum leaf, Polona Inc.100.IV)',
		description_en=(
			'23 November 1498 Milan incunabulum folio (printed by Guillermus Le Signerre for Alexander '
			'Minutianus, d. 1532) from the first collected edition of Marcus Tullius Cicero\'s "Opera"; '
			'Franciscan Order Library collection.'
		),
		categories=('1498 books', 'Incunabula', 'Cicero', 'Books published in Milan'),
		allow_anonymous_override=True,
	),
	CuratedBatch81Item(
		seq=2,
		stem='Julius Caesar edited by Filippo Beroaldo - Commentarii De bello civili et De bello Gallico (Bologna 1504 54 MP title page, Polona BJ St. Dr. Inc. 2226)',
		description_en=(
			'1504 Bologna Renaissance title page (edited by Italian humanist Filippo Beroaldo the Elder, '
			'1453–1505) of Gaius Julius Caesar\'s "Commentarii De bello civili / De bello Gallico"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('1504 books', 'Julius Caesar', 'Filippo Beroaldo', 'Books published in Bologna', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch81Item(
		seq=3,
		stem='Marcus Tullius Cicero - De oratore cum commento Omniboni Leoniceni (Nuremberg Anton Koberger 26 March 1497 incunabulum title page, Polona SD Inc.F.1281)',
		description_en=(
			'26 March 1497 Nuremberg incunabulum title page (printed by Anton Koberger) of Marcus Tullius '
			'Cicero\'s "De oratore" with commentary by Omnibonus Leonicenus (ca. 1412–1474), edited by '
			'Hieronymus Squarzaficus; National Library of Poland.'
		),
		categories=('1497 books', 'Incunabula', 'Cicero', 'Anton Koberger', 'Books published in Nuremberg'),
		allow_anonymous_override=True,
	),
	CuratedBatch81Item(
		seq=5,
		stem='Heinrich Zell - Genealogia insignium Europae imperatorum regum principum (Konigsberg Johann Daubmann 1563 first edition title page, Polona SD XVI.O.6530)',
		description_en=(
			'1563 Königsberg first-edition title page (printed by Johann Daubmann) of German cartographer, '
			'astronomer, and librarian Heinrich Zell\'s (1518–1564) "Genealogia insignium Europae imperatorum, '
			'regum, principum et a Gothis deducta"; National Library of Poland.'
		),
		categories=('1563 books', '1563 in Poland', '16th-century books from Germany', 'National Library of Poland'),
	),
	CuratedBatch81Item(
		seq=7,
		stem='Erasmus of Rotterdam - Moriae encomium Stultitiae laus Renaissance woodcut border (Strasbourg Matthias Schurer June 1519 title page, Polona BJ St. Dr. Inc. 2784b)',
		description_en=(
			'June 1519 Strasbourg Renaissance woodcut-border title page (printed by Matthias Schürer) of '
			'Desiderius Erasmus\'s (1467–1536) celebrated satire "Moriae encomium, id est Stultitiae laus" '
			'(In Praise of Folly); Jagiellonian Library, Kraków.'
		),
		categories=('1519 books', 'Desiderius Erasmus', 'Stultitiae laus', 'Books published in Strasbourg', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch81Item(
		seq=8,
		stem='Philipp Melanchthon - Institutiones rhetoricae red-and-black woodcut border (Wittenberg Melchior Lotter ca. 1521 title page, Polona SD XVI.Qu.6222)',
		description_en=(
			'ca. 1521 Wittenberg Renaissance red-and-black woodcut-border title page (printed by Melchior '
			'Lotter) of German reformer Philipp Melanchthon\'s (1497–1560) "Institutiones rhetoricae"; '
			'National Library of Poland.'
		),
		categories=('1521 books', 'Philipp Melanchthon', 'Books published in Wittenberg'),
	),
	CuratedBatch81Item(
		seq=9,
		stem='Philipp Melanchthon - Examen eorum qui audiuntur ante ritum publicae ordinationis with portrait woodcut (Wittenberg Johann Krafft 1568 title page, Polona SD XVI.O.3001)',
		description_en=(
			'1568 Wittenberg title page with portrait woodcut medallion (printed by Johann Krafft) of Philipp '
			'Melanchthon\'s (1497–1560) "Examen eorum, qui audiuntur ante ritum publicae ordinationis"; '
			'National Library of Poland.'
		),
		categories=('1568 books', 'Philipp Melanchthon', 'Books published in Wittenberg'),
	),
	CuratedBatch81Item(
		seq=10,
		stem='Erasmus of Rotterdam - De Octo Orationis Partium constructione Renaissance architectural woodcut (Vienna Johann Metzker 1520 title page, Polona BJ St. Dr. Cim. 4744)',
		description_en=(
			'1520 Vienna Renaissance architectural woodcut-border title page (printed by Johann Metzker) of '
			'Desiderius Erasmus\'s (1467–1536) Latin grammar treatise "De Octo Orationis Partium constructione '
			'libellus"; Jagiellonian Library, Kraków.'
		),
		categories=('1520 books', 'Desiderius Erasmus', 'Books published in Vienna', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch81Item(
		seq=11,
		stem='Philipp Melanchthon and Rudolf Agricola - De arte dicendi declamatio woodcut border (Venice Sabbio 1527 title page, Polona SD XVI.O.1262)',
		description_en=(
			'1527 Venice Renaissance woodcut-border title page (printed by Giovanni Antonio Nicolini da Sabbio) '
			'of Philipp Melanchthon\'s (1497–1560) "De arte dicendi declamatio" accompanied by Rudolf '
			'Agricola\'s (1443–1485) "De formando studio"; National Library of Poland.'
		),
		categories=('1527 books', 'Philipp Melanchthon', 'Books published in Venice'),
	),
	CuratedBatch81Item(
		seq=12,
		stem='Philipp Melanchthon - Confessio Fidei Abelis (Wroclaw Andrzej Winkler 1540 title page, Polona BJ St. Dr. Cim. 1156)',
		description_en=(
			'1540 Wrocław (Breslau) title page (printed by Andrzej Winkler) of Philipp Melanchthon\'s '
			'(1497–1560) Reformation pamphlet "Confessio Fidei Abelis"; Jagiellonian Library, Kraków.'
		),
		categories=('1540 books', 'Philipp Melanchthon', 'Books published in Wrocław', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch81Item(
		seq=16,
		stem='Die Donau bei Wien von Klosterneuburg bis zur Lobau Danube river map of Vienna (Vienna 1825 66 MP map, Polona ZZK 28 552)',
		description_en=(
			'1825 Vienna detailed engraved topographic map of the Danube River from Klosterneuburg to Lobau '
			'("Die Donau bei Wien von Klosterneuburg bis zur Lobau"); National Library of Poland.'
		),
		categories=('1825 maps', 'Old maps of Vienna', 'Danube in Vienna'),
	),
	CuratedBatch81Item(
		seq=18,
		stem='Topographische Erklarung des Panorama von Paris 360-degree circular hand-colored panorama key map (ca. 1814 64 MP, Polona ZZK 811)',
		description_en=(
			'ca. 1814 hand-colored circular 360-degree panoramic key map of Paris ("Topographische Erklärung '
			'des Panorama von Paris") identifying monuments around the horizon; National Library of Poland.'
		),
		categories=('1814 maps', 'Old maps of Paris'),
	),
	CuratedBatch81Item(
		seq=19,
		stem='Grundriss der Residenzstadt Wien und der sammtlichen Vorstadte 127 MP engraved city plan of Vienna (Berlin 1783, Polona ZZK 10 508)',
		description_en=(
			'1783 Berlin large-format engraved city plan of Vienna and all its suburbs ("Grundriss der '
			'Residenzstadt Wien, und der saemmtlichen Vorstaedte"); National Library of Poland.'
		),
		categories=('1783 maps', 'Old maps of Vienna'),
	),
	CuratedBatch81Item(
		seq=20,
		stem='Plan von Paris mit seinen nachsten Umgebungen engraved city map of Paris (Prague 1808 72 MP, Polona ZZK 7 227)',
		description_en=(
			'1808 Prague engraved city map of Paris and its immediate surroundings ("Plan von Paris mit '
			'seinen nächsten Umgebungen") with bilingual numbered landmark index; National Library of Poland.'
		),
		categories=('1808 maps', 'Old maps of Paris'),
	),
	CuratedBatch81Item(
		seq=21,
		stem='Campement devant Riga fait l an 1700 le 28 de septembre Great Northern War siege plan of Riga (18th century 43 MP map, Polona ZZK 5 231)',
		description_en=(
			'18th-century engraved military siege plan depicting the 28 September 1700 Saxon encampment and '
			'bombardment lines during the Great Northern War Siege of Riga along the Daugava River '
			'("Campement devant Riga fait l\'an 1700 le 28 de septembre"); National Library of Poland.'
		),
		categories=('Old maps of Riga', 'Great Northern War', '18th-century maps of Latvia'),
	),
	CuratedBatch81Item(
		seq=22,
		stem='Plan de la ville et faubourgs de Paris hand-colored Napoleonic street map (Paris Debray 1808 127 MP, Polona ZZK 817)',
		description_en=(
			'1808 Paris hand-colored engraved street map ("Plan de la ville et faubourgs de Paris: avec tous '
			'les changements, augmentations et embellissemens arrêtés par le Gouvernement", published by '
			'Debray); National Library of Poland.'
		),
		categories=('1808 maps', 'Old maps of Paris'),
	),
	CuratedBatch81Item(
		seq=25,
		stem='Johann Baptist Homann - Europa christiani orbis domina 167 MP hand-colored Baroque map of Europe (Nuremberg 1715, Polona ZZK 28 303)',
		description_en=(
			'1715 Nuremberg hand-colored copperplate map of Europe "Europa christiani orbis domina: in sua '
			'imperia regna et status exacte divisa" by Johann Baptist Homann (1664–1724); '
			'National Library of Poland.'
		),
		categories=('Maps by Johann Baptist Homann', '1715 maps', '18th-century maps of Europe'),
	),
	CuratedBatch81Item(
		seq=26,
		stem='Johann Baptist Homann - Regni Mexicani seu Novae Hispaniae Floridae Novae Angliae Carolinae Virginiae 203 MP hand-colored map (Nuremberg ca. 1715, Polona ZZK 2 814)',
		description_en=(
			'ca. 1715 Nuremberg ultra-high-resolution hand-colored copperplate map "Regni Mexicani seu Novae '
			'Hispaniae, Floridae, Novae Angliae, Carolinae, Virginiae et Pensylvaniae, nec non Insularum '
			'Archipelagi Mexicani" by Johann Baptist Homann (1664–1724), with naval battle and silver-mining '
			'allegorical cartouche; National Library of Poland.'
		),
		categories=('Maps by Johann Baptist Homann', '1715 maps', '18th-century maps of North America', '18th-century maps of Mexico', 'Old maps of Florida'),
	),
	CuratedBatch81Item(
		seq=27,
		stem='Matthaus Merian - Turcicum Imperium Turckische Reych Ottoman Empire copperplate map (Frankfurt 1628 83 MP, Polona ZZK 1 577)',
		description_en=(
			'1628 Frankfurt copperplate map of the Ottoman Empire, Middle East, Egypt, Persia, and Arabia '
			'("Turcicum Imperium = Türckische Reych", published by Matthäus Merian the Elder, 1593–1650); '
			'National Library of Poland.'
		),
		categories=('1628 maps', 'Old maps of the Ottoman Empire'),
	),
	CuratedBatch81Item(
		seq=28,
		stem='Vorstellung des ehemaligen Turkisch-Tatarischen Reichs mittlerer Zeiten historical map of Turkic-Tatar empires (Halle Gebauer 1760 57 MP, Polona ZZK 9 547)',
		description_en=(
			'1760 Halle engraved historical map of medieval Eurasian Turkic-Tatar realms ("Vorstellung des '
			'ehemaligen Türkisch-Tatarischen Reichs mittlerer Zeiten", published by Gebauer); '
			'National Library of Poland.'
		),
		categories=('1760 maps', '18th-century maps of Asia'),
	),
	CuratedBatch81Item(
		seq=29,
		stem='Felix Bonfils - Tower of the Winds Horologion of Andronikos Kyrrhestes in Athens 68 MP albumen print (ante 1885, Polona F.20394)',
		description_en=(
			'Pre-1885 archival albumen photograph by Félix Bonfils (1831–1885) depicting the ancient octagonal '
			'Tower of the Winds (Horologion of Andronikos Kyrrhestes) in Athens, Greece; '
			'National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Tower of the Winds', '19th-century photographs of Greece'),
	),
	CuratedBatch81Item(
		seq=30,
		stem='Felix Bonfils - Erechtheion and Porch of the Caryatids on the Acropolis of Athens 69 MP albumen print (ante 1885, Polona F.20398)',
		description_en=(
			'Pre-1885 archival albumen photograph by Félix Bonfils (1831–1885) depicting the Erechtheion and '
			'Porch of the Caryatids on the Acropolis of Athens, Greece; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Erechtheum', 'Acropolis of Athens', '19th-century photographs of Greece'),
	),
	CuratedBatch81Item(
		seq=32,
		stem='Felix Bonfils - Panoramic view of the Acropolis of Athens and Temple of Hephaestus 71 MP albumen print (ante 1885, Polona F.20384)',
		description_en=(
			'Pre-1885 archival albumen photograph by Félix Bonfils (1831–1885) showing a wide panorama of the '
			'Acropolis of Athens rising behind the Temple of Hephaestus; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Acropolis of Athens', '19th-century photographs of Greece'),
	),
	CuratedBatch81Item(
		seq=33,
		stem='Felix Bonfils - View of the Acropolis of Athens with Temple of Olympian Zeus 68 MP albumen print (ante 1885, Polona F.20386)',
		description_en=(
			'Pre-1885 archival albumen photograph by Félix Bonfils (1831–1885) showing the Acropolis of Athens '
			'with the ruins of the Temple of Olympian Zeus in the foreground; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Acropolis of Athens', '19th-century photographs of Greece'),
	),
	CuratedBatch81Item(
		seq=34,
		stem='Felix Bonfils - Propylaea monumental gateway on the Acropolis of Athens 69 MP albumen print (ante 1885, Polona F.20401)',
		description_en=(
			'Pre-1885 archival albumen photograph by Félix Bonfils (1831–1885) depicting the Propylaea gateway '
			'ruins on the Acropolis of Athens; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Acropolis of Athens', '19th-century photographs of Greece'),
	),
	CuratedBatch81Item(
		seq=35,
		stem='Felix Bonfils - Philopappos Monument on Mouseion Hill in Athens 68 MP albumen print (ante 1885, Polona F.20397)',
		description_en=(
			'Pre-1885 archival albumen photograph by Félix Bonfils (1831–1885) depicting the Roman-era '
			'Philopappos Monument on Mouseion Hill in Athens, Greece; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Philopappos monument', '19th-century photographs of Greece'),
	),
	CuratedBatch81Item(
		seq=36,
		stem='Krakow Redoutensaal farewell concert playbill of Johanna Bierlich and Frau Liebe-Grunberg (Krakow 7 March 1853, Polona BJ Muz. DZS 1-74)',
		description_en=(
			'7 March 1853 bilingual German-Polish Kraków concert playbill announcing the farewell concert of '
			'opera singer Frau Liebe-Grünberg and violinist Johanna Bierlich in the Redoutensaal; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('1853 in Poland', 'Kraków in the 19th century', 'Concert posters', 'Posters of Kraków', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch81Item(
		seq=37,
		stem='Krakow Theatre Redoutensaal concert playbill of pianist Filipina Horodecka (Krakow 25 October 1848, Polona BJ Muz. DZS 1-49)',
		description_en=(
			'25 October 1848 Kraków printed concert playbill announcing the recital of pianist Filipina '
			'Horodecka in the Sala Redutowa of the Kraków Theatre, featuring works by Chopin, Thalberg, and '
			'Meyerbeer; Jagiellonian Library, Kraków.'
		),
		categories=('1848 in Kraków', 'Concert posters', 'Posters of Kraków', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch81Item(
		seq=38,
		stem='Krakow Knotz Hall vocal and instrumental concert playbill of Karolina Fryben (Krakow 28 August 1847 69 MP poster, Polona BJ Muz. DZS 1-38)',
		description_en=(
			'28 August 1847 Kraków printed concert playbill announcing the vocal and instrumental concert of '
			'Karolina Fryben in Knotz Hall prior to her departure for Italy; Jagiellonian Library, Kraków.'
		),
		categories=('1847 in Kraków', 'Concert posters', 'Posters of Kraków', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch81Item(
		seq=39,
		stem='Krakow Knotz Hall vocal and instrumental concert playbill of Wladyslaw Izycki (Krakow 10 December 1847 49 MP poster, Polona BJ Muz. DZS 1-40)',
		description_en=(
			'10 December 1847 Kraków printed concert playbill announcing the vocal and instrumental concert of '
			'Władysław Iżycki in Knotz Hall; Jagiellonian Library, Kraków.'
		),
		categories=('1847 in Kraków', 'Concert posters', 'Posters of Kraków', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch81Item(
		seq=40,
		stem='Marcin Molski - Occasional name-day verse broadside to Supreme Tribunal Judge Dominik Borakowski (Poland 4 August 1819, Polona SD W.2.1291-71)',
		description_en=(
			'4 August 1819 printed occasional name-day poem broadside by Polish soldier and poet Marcin Molski '
			'(1752–1822) dedicated to Supreme Tribunal Judge Dominik Borakowski ("M. M. z powinszowaniem '
			'imienin JW. Dominikowi Borakowskiemu"); National Library of Poland.'
		),
		categories=('Marcin Molski', '1819 in Poland', '1819 documents', 'National Library of Poland'),
	),
	CuratedBatch81Item(
		seq=42,
		stem='Henri Herz after Louis Spohr - Introduction et polonaise de l opera Faust Op. 101 Liv. 2 (Mainz B. Schott ca. 1850 title page, Polona Mus.III.108.180)',
		description_en=(
			'ca. 1850 Mainz lithographed title page (Les Fils de B. Schott) of Henri Herz\'s (1803–1888) '
			'"Introduction et polonaise de l\'opéra Faust de L. Spohr" Op. 101 Liv. 2 for piano; '
			'National Library of Poland.'
		),
		categories=('Henri Herz', 'Louis Spohr', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch81Item(
		seq=44,
		stem='Adolf von Henselt - La Gondola Etude Op. 13 No. 2 for Methode des Methodes of Moscheles and Fetis (Berlin Schlesinger ca. 1880 score, Polona Mus.III.106.872)',
		description_en=(
			'ca. 1880 Berlin engraved piano score (Ad. Mt. Schlesinger) of German Romantic composer Adolf von '
			'Henselt\'s (1814–1889) celebrated étude "La Gondola" Op. 13 No. 2, composed for the "Méthode des '
			'Méthodes" of Ignaz Moscheles and François-Joseph Fétis; National Library of Poland.'
		),
		categories=('Adolf von Henselt', 'Sheet music from Germany', 'National Library of Poland'),
		page_index=1,
	),
	CuratedBatch81Item(
		seq=45,
		stem='Karol Kurpinski - Wielki walc z motywow Webera i Rossiniego Grand Waltz for piano (Warsaw Franciszek Klukowski 1825 title page, Polona Mus.II.28.877)',
		description_en=(
			'1825 Warsaw engraved title page (Franciszek Klukowski Music Shop) of Polish composer Karol '
			'Kurpiński\'s (1785–1857) "Wielki walc z motywów Webera i Rossiniego" for piano; '
			'National Library of Poland.'
		),
		categories=('Karol Kurpiński', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch81Item(
		seq=46,
		stem='Louis Spohr - Grande polonaise pour le violon avec accompagnement de l orchestre Op. 40 first edition (Leipzig C. F. Peters 1817 violin score, Polona BJ Muz. 35244 IV)',
		description_en=(
			'1817 Leipzig first-edition engraved solo violin score (C. F. Peters) of German composer and '
			'violinist Louis Spohr\'s (1784–1859) "Grande polonaise pour le violon avec accompagnement de '
			'l\'orchestre" Op. 40; Jagiellonian Library, Kraków.'
		),
		categories=('Louis Spohr', 'Sheet music from Germany', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch81Item(
		seq=47,
		stem='Frederic Chopin edited by Carl Mikuli - Variation VI from Hexameron Concertstuck (Leipzig Fr. Kistner ca. 1890 score, Polona Mus.III.164.170)',
		description_en=(
			'ca. 1890 Leipzig engraved piano score (Fr. Kistner, edited by Chopin\'s pupil Carl Mikuli, '
			'1821–1897) of Frédéric Chopin\'s (1810–1849) Largo Variation VI from the collaborative concert '
			'piece "Hexaméron" (with Liszt, Thalberg, Pixis, Herz, and Czerny); National Library of Poland.'
		),
		categories=('Frédéric Chopin', 'Sheet music from Germany', 'National Library of Poland'),
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing upload receipts for resumability.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist deterministic upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 81 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH81_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH81_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH81_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH81_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 81,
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
			f'UPLOADED [{order:02d}/{len(BATCH81_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 81,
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
		print(f'BATCH 81 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

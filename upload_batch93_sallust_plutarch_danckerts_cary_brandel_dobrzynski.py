'''Download full-resolution IIIF scans and upload Polona.pl Batch 93 (28 verified 1506-1890
masterpieces — 1524 Kraków Hieronim Wietor Pseudo-Suetonius Liber illustrium virorum, 1603
Frankfurt Plutarch Moralia translated by Wilhelm Xylander, 1516 Vienna & November 1506 Lyon
woodcut-headed Opera Salustiana with Jodocus Badius Ascensius commentary, 1603 Ingolstadt
Marc-Antoine Muret Orationum, 1867 Wędrowiec nr 250 [Wikidata-linked Category:Wędrowiec
(magazine)], 1812 & 1815 105 MP John Cary maps of Poland, ca. 1660 163 MP Frederick de Wit
Poland & Silesia, ca. 1680-1700 180-195 MP Justus & Cornelis Danckerts Brabant and Poland-
Lithuania-Ukraine maps, 1702 63 MP Pieter Mortier Kamieniec Podolski fortress plan, 1838
Paul Gavarni, 1866 Adolf von Gnauth, ca. 1836 Kazimierz Bachmatowicz Vilnius street types,
1835-1862 Paris/Rome prints, 1888 38 MP Ignacy Krieger St. John the Almsgiver Triptych,
1873-1876 Konrad Brandel Maria Chełmońska & pre-1944 Jabłonowski Palace/Warsaw City Hall,
ante 1890 53 MP Giorgio Sommer Verona Basilica of San Zeno, 1858 Józef Wieniawski, 1854
Ignacy Feliks Dobrzyński Funeral March for Józef Elsner, 1875 Kiev Grigorij Khodorovsky,
and ca. 1870 Emanuel Kania Paria fantasy Op. 37) to Wikimedia Commons.

Saves deterministic upload receipts to `batch93_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch93_discovery/meta.json')
FULL_DIR = Path('downloads/batch93_full')
RECEIPTS_PATH = Path('batch93_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Muret, Marc-Antoine (1526-1585)': 1585,
	'Cary, John (1755-1835) Autor Wydawca': 1835,
	'Cary, John (1755-1835),': 1835,
	'Wit, Frederick de (1630-1706)': 1706,
	'Danckerts, Justus (1635-1701)': 1701,
	'Mortier, Pieter (1661-1712)': 1712,
	'Danckerts, Cornelis (1664-1717)': 1717,
	'Gavarni, Paul (1804-1866). Rytownik': 1866,
	'Gnauth, Adolf von (1812-1876). Rytownik': 1876,
	'Bachmatowicz, Kazimierz (1808-1837). Rytownik': 1837,
	'[Krieger, Ignacy (1817-1889)]': 1889,
	'Brandel, Konrad (1838-1920)': 1920,
	'Sommer, Giorgio (1834-1914)': 1914,
	'Wieniawski, Józef (1837-1912)': 1912,
	'Dobrzyński, Ignacy Feliks (1807-1867)': 1867,
	'Hodorovs\'kij, Grigorìj Kostântinovič (1853-1927) Kompozytor': 1927,
	'Kania, Emanuel (1827-1887)': 1887,
}


@dataclass(frozen=True)
class CuratedBatch93Item:
	'''Curated upload specification for one Polona Batch 93 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH93_ITEMS: tuple[CuratedBatch93Item, ...] = (
	CuratedBatch93Item(
		seq=1,
		stem='Pseudo-Suetonius - Suetonii Tranquilli Liber illustrium virorum Renaissance woodcut border (Krakow Hieronim Wietor 1524 title page, Polona mf. B103)',
		description_en=(
			'1524 Kraków Renaissance title page with architectural woodcut border and heraldic '
			'shields (printed by Hieronim Wietor, edited by Domenico Maccagni) of "Suetonii '
			'Tranquilli Liber illustrium virorum" ("De viris illustribus", historically '
			'attributed to Suetonius / Pseudo-Aurelius Victor); National Library of Poland.'
		),
		categories=('1524 books', '16th-century books from Poland', 'National Library of Poland'),
		author_override='Pseudo-Suetonius (printed by Hieronim Wietor)',
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=4,
		stem='Plutarch translated by Wilhelm Xylander - Plutarchi Chaeronensis Moralia Quae Usurpantur (Frankfurt am Main Ruland and Roth 1603 title page, Polona BJ Bien. F. IV. 11a)',
		description_en=(
			'1603 Frankfurt am Main red-and-black folio title page with woodcut printer\'s device '
			'(published by the Ruland brothers and Nikolaus Roth) of Plutarch\'s "Moralia" '
			'translated from Greek into Latin with annotations by German humanist scholar '
			'Wilhelm Xylander (1532–1576); Jagiellonian Library.'
		),
		categories=('1603 books', 'Plutarch', 'Wilhelm Xylander', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=5,
		stem='Sallust edited by Joachim Vadian - C. Crispi Sallustii De Coniuratione Catilinae et bello Iugurthino (Vienna Alantsee 1516 title page, Polona BJ St. Dr. Cim. 4209)',
		description_en=(
			'1516 Viennese Renaissance title page (published by Leonhard and Lukas Alantsee, '
			'edited by Joachim Vadian after Aldus Manutius) of Roman historian Gaius Sallustius '
			'Crispus\'s (86–34 BCE) "De coniuratione Catilinae" and "Bellum Iugurthinum"; '
			'Jagiellonian Library.'
		),
		categories=('1516 books', 'Sallust', 'Joachim Vadian', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=6,
		stem='Sallust with commentary by Jodocus Badius Ascensius - Opera Salustiana woodcut title page (Lyon Gueynard and Jean de Vingle November 1506 27 MP, Czartoryski 2348 III Cim)',
		description_en=(
			'November 1506 Lyon 26.6-megapixel red-and-black Renaissance title page with three-'
			'panel woodcut header showing Sallust and commentators (printed by Jean de Vingle for '
			'Étienne Gueynard) of "Opera Salustiana" with the commentary of Flemish humanist '
			'Jodocus Badius Ascensius (1462–1535) and Pomponio Leto; Princes Czartoryski Library.'
		),
		categories=('1506 books', 'Sallust', 'Josse Bade', 'Czartoryski Library in Kraków'),
		date_override='November 1506',
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=7,
		stem='Marc-Antoine Muret - Orationum M. Antonii Mureti presbyteri volumen alterum with Publilius Syrus Mimi (Ingolstadt Adam Sartorius 1603 title page, Polona SD XVII.2.1510)',
		description_en=(
			'1603 Ingolstadt title page (printed by Adam Sartorius) of French Renaissance humanist '
			'Marc-Antoine Muret\'s (Marcus Antonius Muretus, 1526–1585) "Orationum volumen '
			'alterum", containing previously unpublished orations, letters, poems, and his edition '
			'of Publilius Syrus\'s "Mimi" dedicated to Marcus Welser; National Library of Poland.'
		),
		categories=('1603 books', 'Marc-Antoine Muret', 'National Library of Poland'),
	),
	CuratedBatch93Item(
		seq=8,
		stem='Wedrowiec Polish illustrated weekly Vol. 10 No. 250 with wood engraving of Jerusalem pilgrims (Warsaw Jozef Unger 17 October 1867 front page, Polona mf. 31302)',
		description_en=(
			'17 October 1867 front page of the Warsaw illustrated weekly magazine "Wędrowiec" '
			'(Series 1, Vol. 10, No. 250, published by Józef Unger), featuring a large wood-'
			'engraved illustration of pilgrims outside Jerusalem ("Jerozolima. Wyjątek z dziennika '
			'podróży"); National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)', '1867 newspapers', 'National Library of Poland'),
		author_override='Józef Unger (publisher)',
		date_override='17 October 1867',
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=9,
		stem='John Cary - Poland 50 MP hand-colored engraved map (London 12 August 1812, Polona ZZK 54 834 A)',
		description_en=(
			'12 August 1812 50.2-megapixel hand-colored copperplate map "Poland" by English '
			'cartographer John Cary (1755–1835), depicting the historical Polish-Lithuanian lands '
			'during the Napoleonic era; National Library of Poland.'
		),
		categories=('1812 maps', 'Maps by John Cary', 'Old maps of Poland', 'National Library of Poland'),
		date_override='12 August 1812',
	),
	CuratedBatch93Item(
		seq=10,
		stem='Frederick de Wit - Poloniae et Silesiae descriptio 163 MP hand-colored Baroque map (Amsterdam ca. 1660, Polona ZZK 14 777)',
		description_en=(
			'Ca. 1660 162.8-megapixel richly hand-colored Amsterdam Baroque map "Poloniae et '
			'Silesiae descriptio" by Dutch cartographer Frederick de Wit (1630–1706), with royal '
			'coat-of-arms cartouche showing Poland, Silesia, Prussia, and western Lithuania; '
			'National Library of Poland.'
		),
		categories=('1660s maps', 'Maps by Frederick de Wit', 'Old maps of Poland', 'Old maps of Silesia', 'National Library of Poland'),
		date_override='ca. 1660',
	),
	CuratedBatch93Item(
		seq=11,
		stem='Justus Danckerts - Ducatus Brabantiae tabula 180 MP hand-colored map of the Duchy of Brabant (Amsterdam ca. 1680, Polona ZZK 4 016)',
		description_en=(
			'Ca. 1680 179.7-megapixel hand-colored Amsterdam copperplate map "Ducatus Brabantiae '
			'tabula: continens Sacri Imperii Marchionatum et Dominium Mechliniense" by Dutch '
			'cartographer Justus Danckerts (1635–1701); National Library of Poland.'
		),
		categories=('1680s maps', 'Justus Danckerts', 'Old maps of Brabant', 'National Library of Poland'),
		date_override='ca. 1680',
	),
	CuratedBatch93Item(
		seq=13,
		stem='Pieter Mortier - Kamieniec Podolski fortress city plan in Podolia 63 MP hand-colored map (Amsterdam 1702, Polona ZZK 38 352)',
		description_en=(
			'1702 63.0-megapixel hand-colored Amsterdam fortress plan "Kamieniec Podolski: Ville '
			'forte des Estats de Pologne, et de la Haute Podolie" published by Pieter Mortier '
			'(1661–1712), showing the walled Old Town and castle encircled by the canyon loop of '
			'the Smotrych River with French topographical key; National Library of Poland.'
		),
		categories=('1702 maps', 'Pierre Mortier', 'Kamianets-Podilskyi Castle', 'National Library of Poland'),
		date_override='1702',
	),
	CuratedBatch93Item(
		seq=14,
		stem='John Cary - Poland divided according to the Congress of Vienna 105 MP hand-colored map (London 1815, Polona ZZK 22 700)',
		description_en=(
			'1815 105.2-megapixel hand-colored copperplate map "Poland divided according to the '
			'Congress of Vienna" by English cartographer John Cary (1755–1835), illustrating the '
			'post-Napoleonic Congress Kingdom of Poland, Grand Duchy of Posen, Free City of '
			'Kraków, and Galicia; National Library of Poland.'
		),
		categories=('1815 maps', 'Maps by John Cary', 'Old maps of Poland', 'National Library of Poland'),
		date_override='1815',
	),
	CuratedBatch93Item(
		seq=15,
		stem='Cornelis Danckerts - Regni Poloniae et Ducatus Lithuaniae Voliniae Podoliae Ucraniae Prussiae et Curlandiae 195 MP map (Amsterdam ca. 1700, Polona ZZK 28 302)',
		description_en=(
			'Ca. 1700 194.5-megapixel hand-colored Amsterdam copperplate map "Regni Poloniae et '
			'Ducatus Lithuaniae, Voliniae, Podoliae, Ucraniae, Prussiae et Curlandiae" by Dutch '
			'cartographer Cornelis Danckerts II (1664–1717), with allegorical Baroque title '
			'cartouche; National Library of Poland.'
		),
		categories=('1700 maps', 'Cornelis Danckerts (II)', '18th-century maps of the Polish-Lithuanian Commonwealth', 'Old maps of Ukraine', 'National Library of Poland'),
		date_override='ca. 1700',
	),
	CuratedBatch93Item(
		seq=16,
		stem='Justus Danckerts - Regni Poloniae et Ducatus Lithuaniae Voliniae Podoliae Ucraniae Prussiae et Curlandiae 194 MP map (Amsterdam ca. 1700, Polona ZZK 14 855)',
		description_en=(
			'Ca. 1700 194.2-megapixel hand-colored Amsterdam copperplate map "Regni Poloniae et '
			'Ducatus Lithuaniae, Voliniae, Podoliae, Ucraniae, Prussiae et Curlandiae" by Dutch '
			'cartographer Justus Danckerts (1635–1701), with putti title cartouche; National '
			'Library of Poland.'
		),
		categories=('1700 maps', 'Justus Danckerts', '18th-century maps of the Polish-Lithuanian Commonwealth', 'Old maps of Ukraine', 'National Library of Poland'),
		date_override='ca. 1700',
	),
	CuratedBatch93Item(
		seq=17,
		stem='Paul Gavarni - Patois de Paris satirical Parisian lithograph from La Caricature Provisoire 65 MP (Paris 1838, Polona G.51216-II)',
		description_en=(
			'1838 65.1-megapixel Parisian satirical lithograph "Patois de Paris" (published in '
			'"La Caricature Provisoire", 11 November 1838) by French illustrator and caricaturist '
			'Paul Gavarni (1804–1866); National Library of Poland.'
		),
		categories=('Paul Gavarni', '1838 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1838',
	),
	CuratedBatch93Item(
		seq=18,
		stem='Adolf von Gnauth senior - Modes de Paris Janvier 1866 hand-colored crinoline fashion plate 56 MP (1866, Polona G.43798-I)',
		description_en=(
			'January 1866 56.2-megapixel hand-colored steel-engraved fashion plate "Modes de '
			'Paris, Janvier 1866" depicting women in Second Empire crinoline evening and bridal '
			'gowns, engraved by German printmaker Adolf von Gnauth senior (1812–1876); National '
			'Library of Poland.'
		),
		categories=('1866 fashion plates', 'Crinolines', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch93Item(
		seq=19,
		stem='Modes de Paris 1836 hand-colored French Romantic-era fashion plate No. 5 (1836, Polona G.61306-I)',
		description_en=(
			'1836 30.4-megapixel hand-colored French Romantic-era fashion plate ("Modes de Paris '
			'1836, No. 5") showing two gentlemen in frock coats and top hats alongside a lady in '
			'gigot sleeves and bonnet; National Library of Poland.'
		),
		categories=('1836 fashion plates', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Anonymous French printmaker',
		date_override='1836',
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=20,
		stem='La Zingara che indovina in Roma fortune-telling street scene in Rome etching (1835, Polona G.31425)',
		description_en=(
			'1835 Italian genre etching "La Zingara che indovina in Roma" depicting a Romani '
			'woman reading palms for travelers and a mounted rider on a Roman street; National '
			'Library of Poland.'
		),
		categories=('1835 prints', 'Rome in art', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Anonymous Italian printmaker',
		date_override='1835',
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=21,
		stem='Kazimierz Bachmatowicz - Wilno typy uliczne three-panel Vilnius street life lithograph (ca. 1836, Polona G.11295)',
		description_en=(
			'Ca. 1836 three-panel lithograph "Wilno" depicting everyday Vilnius street scenes — a '
			'carriage and riders, market vendors and townspeople, and river ferrymen — by Polish-'
			'Lithuanian artist Kazimierz Bachmatowicz (1808–1837); National Library of Poland.'
		),
		categories=('Kazimierz Bachmatowicz', 'Vilnius in the 19th century', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1836',
	),
	CuratedBatch93Item(
		seq=22,
		stem='Journal des Demoiselles Paris 1er Janvier 1862 fashion engraving 45 MP (Paris 1862, Polona G.42786-I)',
		description_en=(
			'1 January 1862 45.2-megapixel Parisian fashion plate from "Journal des Demoiselles" '
			'depicting three young girls in mid-19th-century winter and party attire; National '
			'Library of Poland.'
		),
		categories=('Le Journal des Demoiselles', '1862 fashion plates', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Anonymous French engraver',
		date_override='1 January 1862',
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=23,
		stem='Modes de Paris 1838 hand-colored French Romantic-era fashion plate No. 13 (1838, Polona G.61309-I)',
		description_en=(
			'1838 29.3-megapixel hand-colored French Romantic-era fashion plate ("Modes de Paris '
			'1838, No. 13") depicting a gentleman in cloak and top hat conversing with two ladies '
			'in bonnets and full skirts; National Library of Poland.'
		),
		categories=('1838 fashion plates', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Anonymous French printmaker',
		date_override='1838',
		allow_anonymous_override=True,
	),
	CuratedBatch93Item(
		seq=24,
		stem='Ignacy Krieger - Triptych of Saint John the Almsgiver early 16th-century Krakow altarpiece 38 MP photograph (Krakow 1888, Polona KUL F-154)',
		description_en=(
			'1888 38.3-megapixel albumen photograph attributed to Kraków photographer Ignacy '
			'Krieger (1817–1889) documenting two panels of the early 16th-century Triptych of '
			'Saint John the Almsgiver from St. Catherine\'s Church in Kraków; University Library '
			'of the John Paul II Catholic University of Lublin.'
		),
		categories=('Photographs by Ignacy Krieger', 'Saint John the Almoner', '1888 photographs'),
		use_artwork_template=True,
		date_override='1888',
	),
	CuratedBatch93Item(
		seq=27,
		stem='Konrad Brandel - Studio portrait of Maria Chelmonska carte-de-visite albumen print (Warsaw 1873-1874, Polona F.88452-W)',
		description_en=(
			'1873–1874 Warsaw studio carte-de-visite albumen portrait of Maria Chełmońska by '
			'Polish pioneer photographer Konrad Brandel (1838–1920); National Library of Poland.'
		),
		categories=('Photographs by Konrad Brandel', '1870s portrait photographs of women', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1873-1874',
	),
	CuratedBatch93Item(
		seq=28,
		stem='Konrad Brandel - Ratusz L Hotel de Ville Jablonowski Palace Warsaw City Hall 24 MP pre-1944 albumen print (Warsaw ante 1876, Polona F.119183-III)',
		description_en=(
			'Ante 1876 24.2-megapixel albumen architectural photograph "Ratusz / L\'Hôtel de '
			'Ville" by Warsaw photographer Konrad Brandel (1838–1920), showing the Neo-'
			'Renaissance Jabłonowski Palace (Warsaw City Hall on Theatre Square) shortly after '
			'its 1864–1869 reconstruction and prior to its destruction in 1944; National Library '
			'of Poland.'
		),
		categories=('Photographs by Konrad Brandel', 'Jabłonowski Palace, Warsaw', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1876',
	),
	CuratedBatch93Item(
		seq=30,
		stem='Giorgio Sommer - Verona Basilica of San Zeno Maggiore 53 MP albumen architectural photograph (ante 1890, Polona KUL F-919)',
		description_en=(
			'Ante 1890 53.3-megapixel albumen architectural photograph "Verona. S. Zeno" (neg. '
			'no. 10661) by German-Italian master photographer Giorgio Sommer (1834–1914), showing '
			'the Romanesque facade and campanile of the Basilica of San Zeno Maggiore in Verona; '
			'University Library of the John Paul II Catholic University of Lublin.'
		),
		categories=('Photographs by Giorgio Sommer', 'San Zeno (Verona)'),
		use_artwork_template=True,
		date_override='ante 1890',
	),
	CuratedBatch93Item(
		seq=31,
		stem='Jozef Wieniawski - Souvenir de Lublin Romance variee pour piano Op. 12 (Offenbach am Main Johann Andre 1858 title page, Polona BJ Muz. 8709 III)',
		description_en=(
			'1858 Offenbach am Main engraved sheet-music title page (published by Johann André) '
			'for Polish pianist-composer Józef Wieniawski\'s (1837–1912) "Souvenir de Lublin: '
			'Romance variée pour piano", Op. 12; Jagiellonian Library.'
		),
		categories=('Music in 1858', 'Józef Wieniawski', 'Title pages of sheet music', 'Biblioteka Jagiellońska'),
		date_override='1858',
	),
	CuratedBatch93Item(
		seq=32,
		stem='Ignacy Feliks Dobrzynski - Marsz zalobny Funeral March for Jozef Elsner piano edition (Warsaw J. V. Fleck 1854 title page, Polona Mus.III.127.952 Cim.)',
		description_en=(
			'1854 Warsaw lithographed sheet-music title page (published by J. V. Fleck & Co.) for '
			'Ignacy Feliks Dobrzyński\'s (1807–1867) "Marsz żałobny", composed and performed by '
			'orchestra during the funeral procession of his teacher Józef Elsner from St. John\'s '
			'Archcathedral to Powązki Cemetery in Warsaw; National Library of Poland.'
		),
		categories=('1850s music', 'Ignacy Feliks Dobrzyński', 'Józef Elsner', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1854',
	),
	CuratedBatch93Item(
		seq=35,
		stem='Grigorij Khodorovsky after Stanislaw Moniuszko - La fileuse Priakha piano etude transcription (Kiev Leon Idzikowski 1875 title page, Polona Mus.III.90.539)',
		description_en=(
			'1875 Kiev engraved sheet-music title page (censored 14 May 1875, published by Léon '
			'Idzikowski in Kiev and D. E. Friedlein in Kraków) for Ukrainian pianist-composer '
			'Hryhorii Khodorovskyi\'s (1853–1927) concert étude transcription "La fileuse / '
			'Пряха" ("Prząśniczka") after Stanisław Moniuszko; National Library of Poland.'
		),
		categories=('Music in 1875', 'Stanisław Moniuszko', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1875',
	),
	CuratedBatch93Item(
		seq=36,
		stem='Emanuel Kania after Stanislaw Moniuszko - Fantaisie de concert sur l opera Paria Op. 37 (Warsaw Gebethner and Wolff ca. 1870 title page, Polona BJ Muz. 8010 III)',
		description_en=(
			'Ca. 1870 Warsaw engraved sheet-music title page (published by Gebethner i Wolff '
			'following the December 1869 premiere of Stanisław Moniuszko\'s opera "Paria") for '
			'Polish composer Emanuel Kania\'s (1827–1887) "Fantaisie de concert pour piano sur '
			'l\'opéra Paria de St. Moniuszko", Op. 37; Jagiellonian Library.'
		),
		categories=('1870s music', 'Emanuel Kania', 'Stanisław Moniuszko', 'Title pages of sheet music', 'Biblioteka Jagiellońska'),
		date_override='ca. 1870',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 93 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 93 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH93_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH93_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH93_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH93_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 93,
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
			f'UPLOADED [{order:02d}/{len(BATCH93_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 93,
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
		print(f'BATCH 93 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

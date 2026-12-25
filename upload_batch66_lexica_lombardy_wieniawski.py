'''Download full-resolution IIIF scans and upload Polona.pl Batch 66 (23 verified 1493-1894 Renaissance/Baroque lexica, 83-179 MP Lombardy & Quistello maps, and iconic Classical/Romantic scores: including 30 July 1493 Milan George of Trebizond Rhetorica incunabulum, 1541 Kraków Hieronim Wietor Rhetorica ad Herennium, 1562 Kraków Johannes Honter De grammatica, 1564 Königsberg first-edition Jan Mączyński Lexicon Latino-Polonicum, 1606 Antwerp Plantin Justus Lipsius Monita et Exempla Politica, 1612 Venice Calderino Mirani Dictionariolum, 1650 Comenius Lexicon Januale, 1558 83 MP Vincenzo Luchini Lombardy map, 1735-1742 179 MP Homann Heirs Battle of Quistello / Secchia River crossing map, 1830 Leipzig Ignaz Moscheles Fantasie à la Paganini, 1837 Mainz Schott Henri Herz Weber Op. 101, 1839 Mainz Schott first-edition Franz Liszt Nuits d'été à Pausilippe de Donizetti, ca. 1840 Paris Chaillot Gluck Il Telemaco, 1842 Berlin Theodor Kullak Lucrezia Borgia, ca. 1850 Magdeburg Franz Xaver Chwatal La Sonnambula Op. 66, ca. 1865 Warsaw Ferdinand Beyer I Puritani, ca. 1870 Warsaw Ksawery Syrewicz illustrated Gounod Au printemps, ca. 1870 Warsaw Gounod Romeo & Juliet, ca. 1870 Warsaw Gebethner & Wolff Oeuvres de Chopin Op. 50 No. 2, ca. 1880 Warsaw/Moscow Henryk Wieniawski 1re Mazurka, ca. 1890 Berlin Weber 6 Fughetten Op. 1, ca. 1890 Hamburg Heinrich Ernst Kayser Paganini-Studien 24 Capricen, and 1894 Warsaw Benjamin Godard Lanterne magique Op. 66 No. 2 À la Chopin) to Wikimedia Commons.

Saves deterministic upload receipts to `batch66_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch66_discovery/meta.json')
FULL_DIR = Path('downloads/batch66_full')
RECEIPTS_PATH = Path('batch66_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Georgius Trapezuntius (1396-1486) Autor': 1486,
	'Honterus, Johannes (1498-1549)': 1549,
	'Mączyński, Jan (ca 1515-ca 1584)': 1584,
	'Lipsius, Justus (1547-1606)': 1606,
	'Komenský, Jan Amos (1592-1670)': 1670,
	'Moscheles, Ignaz (1794-1870)': 1870,
	'Herz, Henri (1803-1888) Kompozytor': 1888,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Gluck, Christoph Willibald (1714-1787). Kompozytor': 1787,
	'Kullak, Theodor (1818-1882)': 1882,
	'Chwatal, Franz Xaver (1808-1879)': 1879,
	'Beyer, Ferdinand (1803-1863)': 1863,
	'Syrewicz, Ksawery (1838-1891)': 1891,
	'Gounod, Charles (1818-1893)': 1893,
	'Chopin, Fryderyk (1810-1849)': 1849,
	'Wieniawski, Henryk (1835-1880)': 1880,
	'Weber, Carl Maria von (1786-1826). Kompozytor': 1826,
	'Kayser, Heinrich Ernst (1815-1888)': 1888,
	'Godard, Benjamin (1849-1895)': 1895,
}


@dataclass(frozen=True)
class CuratedBatch66Item:
	'''Curated upload specification for one Polona Batch 66 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH66_ITEMS: tuple[CuratedBatch66Item, ...] = (
	CuratedBatch66Item(
		seq=2,
		stem='George of Trebizond Georgius Trapezuntius - Rhetorica (Milan Leonardus Pachel 30 July 1493 illuminated incunabulum leaf, Polona SD Inc.F.1718 adl.)',
		description_en=(
			'Rubricated Milanese Roman-type incunabulum opening leaf with hand-painted blue-and-red initial and '
			'humanist marginalia of Byzantine scholar George of Trebizond\'s (Georgius Trapezuntius, 1396–1486) '
			'"Rhetorica", printed in Milan by Leonardus Pachel on 30 July 1493; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'George of Trebizond'),
		author_override='George of Trebizond (Georgius Trapezuntius, 1396–1486)',
		date_override='1493-07-30',
	),
	CuratedBatch66Item(
		seq=3,
		stem='Rhetorica ad Gaium Herennium Libri IIII (Krakow Hieronim Wietor 1541 Renaissance title page with annotations, Polona SD XVI.O.539 adl.)',
		description_en=(
			'Renaissance title page with extensive contemporary scholarly annotations of the classical Latin '
			'rhetoric treatise "Rhetorica ad Gaium Herennium" (historically attributed to Cicero), printed in Kraków '
			'by Hieronim Wietor in 1541; National Library of Poland.'
		),
		categories=('Rhetorica ad Herennium', '1541 books', '16th-century books'),
		author_override='Anonymous (classical Latin author; printed by Hieronim Wietor, Kraków)',
		date_override='1541',
		allow_anonymous_override=True,
	),
	CuratedBatch66Item(
		seq=4,
		stem='Johannes Honter - De grammatica libri duo (Krakow Scharffenberg 1562 Renaissance title page, Polona SD XVI.O.36)',
		description_en=(
			'Title page of Transylvanian Saxon Renaissance humanist Johannes Honter\'s (1498–1549) Latin grammar '
			'textbook "Ioannis Honteri Coronensis De grammatica libri duo", printed in Kraków at the Scharffenberg '
			'printing house in 1562; National Library of Poland.'
		),
		categories=('Johannes Honterus', '1562 books', '16th-century books'),
		author_override='Johannes Honter (1498–1549)',
		date_override='1562',
	),
	CuratedBatch66Item(
		seq=5,
		stem='Jan Maczynski - Lexicon Latino-Polonicum dedication to King Sigismund II Augustus (Konigsberg Jan Daubmann 1564 first edition, Polona SD XVI.F.375)',
		description_en=(
			'Opening royal dedication leaf to King Sigismund II Augustus from Polish lexicographer Jan Mączyński\'s '
			'(ca. 1515–ca. 1584) landmark first comprehensive Latin-Polish dictionary "Lexicon Latino-Polonicum", '
			'printed in Königsberg by Jan Daubmann in 1564; National Library of Poland.'
		),
		categories=('1564 books', '16th-century books', 'Dictionaries'),
		author_override='Jan Mączyński (ca. 1515–ca. 1584)',
		date_override='1564',
	),
	CuratedBatch66Item(
		seq=7,
		stem='Justus Lipsius - Monita et Exempla Politica Libri Duo (Antwerp Officina Plantiniana Jan Moretus 1606 title page, Polona BJ Bien. K. VII. 8b)',
		description_en=(
			'Large-format 28 MP title page with engraved Plantin compass printer\'s mark of Flemish humanist Justus '
			'Lipsius\'s (1547–1606) political treatise "Monita et Exempla Politica, Libri Duo", printed in Antwerp by '
			'Jan Moretus at the Officina Plantiniana in 1606; Jagiellonian Library, Kraków.'
		),
		categories=('Justus Lipsius', '1606 books', '17th-century books', 'Biblioteka Jagiellońska'),
		author_override='Justus Lipsius (1547–1606)',
		date_override='1606',
	),
	CuratedBatch66Item(
		seq=8,
		stem='Cesare Calderino Mirani - Dictionariolum sive Thesauri Linguae Latinae compendium (Venice Girolamo Polo 1612 title page, Polona 7500 I-1)',
		description_en=(
			'Title page with ornate woodcut Venetian printer\'s mark of Cesare Calderino Mirani\'s "Dictionariolum '
			'sive Thesauri Linguae Latinae compendium", printed in Venice by Girolamo Polo (Hieronymus Polus) in '
			'1612; National Library of Poland.'
		),
		categories=('1612 books', '17th-century books', 'Dictionaries'),
		author_override='Cesare Calderino Mirani (Verona)',
		date_override='1612',
		allow_anonymous_override=True,
	),
	CuratedBatch66Item(
		seq=10,
		stem='John Amos Comenius Jan Amos Komensky - Lexicon Januale Latinae Linguae Sylva (1650 emblem title page, Polona BJ St. Dr. Lexica 46)',
		description_en=(
			'Title page bearing the famous Comenian woodcut emblem ("Omnia sponte fluant, absit violentia rebus") of '
			'Czech philosopher and educator John Amos Comenius\'s (Jan Amos Komenský, 1592–1670) "Lexicon Januale, '
			'hoc est Latinae Linguae Sylva", printed in 1650; Jagiellonian Library, Kraków.'
		),
		categories=('Comenius', '1650 books', '17th-century books', 'Dictionaries', 'Biblioteka Jagiellońska'),
		author_override='John Amos Comenius (Jan Amos Komenský, 1592–1670)',
		date_override='1650',
	),
	CuratedBatch66Item(
		seq=11,
		stem='Vincenzo Luchini - Lombardia Renaissance Italian copperplate map (1558 83 MP map, Polona M-1782)',
		description_en=(
			'Monumental 83 MP 1558 Italian Renaissance Lafreri-school copperplate map of Lombardy and the Po Valley '
			'by Vincenzo Luchini; National Library of Poland.'
		),
		categories=('Old maps of Lombardy', 'Old maps of Italy', '1558 maps'),
		author_override='Vincenzo Luchini (16th-century Italian cartographer)',
		date_override='1558',
		allow_anonymous_override=True,
	),
	CuratedBatch66Item(
		seq=12,
		stem='Homann Heirs - Passage of the Secchia River and Battle of Quistello 15 September 1734 (Nuremberg ca. 1735-1742 179 MP hand-colored military map, Polona ZZK 9 592)',
		description_en=(
			'Monumental 179 MP hand-colored two-register military campaign map published by the Homann Heirs in '
			'Nuremberg (1735–1742), depicting the Imperial crossing of the Secchia River and Battle of Quistello on '
			'15 September 1734 during the War of the Polish Succession; National Library of Poland.'
		),
		categories=('War of the Polish Succession', '18th-century maps of Italy', '1734 in Italy', 'Old maps of Italy'),
		author_override='Homann Heirs (Nuremberg)',
		date_override='1735–1742',
		allow_anonymous_override=True,
	),
	CuratedBatch66Item(
		seq=13,
		stem='Ignaz Moscheles - Fantasie a la Paganini No. 1 for solo piano (Leipzig Friedrich Kistner 1830 first edition title page, Polona Mus.III.100.028)',
		description_en=(
			'Engraved 1830 first-edition title page of Bohemian pianist-composer Ignaz Moscheles\'s (1794–1870) '
			'"Fantasie à la Paganini, pour le pianoforte seul, No. 1", dedicated to Niccolò Paganini and published '
			'in Leipzig by Friedrich Kistner; National Library of Poland.'
		),
		categories=('Ignaz Moscheles', 'Niccolò Paganini', 'Sheet music'),
		author_override='Ignaz Moscheles (1794–1870)',
		date_override='1830',
	),
	CuratedBatch66Item(
		seq=14,
		stem='Henri Herz - Fantaisie a quatre mains on Barcarolle by Carl Maria von Weber Op. 101 (Mainz and Antwerp B. Schott 1837 title page, Polona Mus.III.97.009)',
		description_en=(
			'Engraved 1837 title page of Austrian-French pianist Henri Herz\'s (1803–1888) "Fantaisie à quatre mains '
			'sur une Barcarolle célèbre de C. M. Weber", Op. 101, published in Mainz and Antwerp by B. Schott\'s '
			'Söhne; National Library of Poland.'
		),
		categories=('Henri Herz', 'Carl Maria von Weber', 'Sheet music'),
		author_override='Henri Herz (1803–1888); after Carl Maria von Weber (1786–1826)',
		date_override='1837',
	),
	CuratedBatch66Item(
		seq=15,
		stem='Franz Liszt after Gaetano Donizetti - Nuits d ete a Pausilippe No. 1 Il Barcajuolo (Mainz B. Schott 1839 first edition title page, Polona Mus.III.80.671 Cim.)',
		description_en=(
			'Ornamental 1839 first-edition title page of Franz Liszt\'s (1811–1886) piano transcription of Gaetano '
			'Donizetti\'s "Il Barcajuolo" (No. 1 from "Nuits d\'été à Pausilippe", S. 399), published in Mainz by '
			'B. Schott\'s Söhne; National Library of Poland.'
		),
		categories=('Franz Liszt', 'Gaetano Donizetti', 'Sheet music'),
		author_override='Franz Liszt (1811–1886); after Gaetano Donizetti (1797–1848)',
		date_override='1839',
	),
	CuratedBatch66Item(
		seq=16,
		stem='Christoph Willibald Gluck - Il Telemaco Opera Inedit Part 2 Aria (Paris Chaillot F. Delsarte ca. 1840 score page, Polona Mus.III.127.288-13 Cim.)',
		description_en=(
			'Early French engraved score page of Christoph Willibald Gluck\'s (1714–1787) opera "Il Telemaco (Opéra '
			'Inédit), Parte 2a: Aria", published in Chaillot (Paris) by François Delsarte around 1840; National '
			'Library of Poland.'
		),
		categories=('Christoph Willibald Gluck', 'Sheet music'),
		author_override='Christoph Willibald Gluck (1714–1787)',
		date_override='ca. 1840',
	),
	CuratedBatch66Item(
		seq=17,
		stem='Theodor Kullak after Gaetano Donizetti - Transcriptions faciles No. 4 Finale de Lucrezia Borgia (Berlin A. M. Schlesinger 1842 score page, Polona Mus.III.101.561)',
		description_en=(
			'1842 Berlin engraved piano score page of German pianist-pedagogue Theodor Kullak\'s (1818–1882) '
			'"Transcriptions faciles pour le piano, No. 4: Finale de Lucrezia Borgia de Donizetti", published by '
			'A. M. Schlesinger; National Library of Poland.'
		),
		categories=('Theodor Kullak', 'Gaetano Donizetti', 'Sheet music'),
		author_override='Theodor Kullak (1818–1882); after Gaetano Donizetti (1797–1848)',
		date_override='1842',
	),
	CuratedBatch66Item(
		seq=18,
		stem='Franz Xaver Chwatal - Nouvelles confitures musicales on Bellini La Sonnambula Op. 66 No. 4 (Magdeburg Heinrichshofen ca. 1850 title page, Polona Mus.III.104.467)',
		description_en=(
			'Decorative lithographed title page of Czech-German composer Franz Xaver Chwatal\'s (1808–1879) piano '
			'collection "Nouvelles confitures musicales" (No. 4 on Vincenzo Bellini\'s "La sonnambula", Op. 66), '
			'published in Magdeburg by Heinrichshofen around 1850; National Library of Poland.'
		),
		categories=('Franz Xaver Chwatal', 'Sheet music'),
		author_override='Franz Xaver Chwatal (1808–1879)',
		date_override='ca. 1850',
	),
	CuratedBatch66Item(
		seq=21,
		stem='Ferdinand Beyer - Repertoire des jeunes pianistes on Bellini I Puritani (Warsaw J. Muller ca. 1865 illustrated cover, Polona Mus.III.104.533 Cim.)',
		description_en=(
			'Illustrated Warsaw lithographed cover of German composer and pedagogue Ferdinand Beyer\'s (1803–1863) '
			'"Répertoire des jeunes pianistes: petites fantaisies instructives" on Vincenzo Bellini\'s "I puritani", '
			'printed by J. Müller around 1865; National Library of Poland.'
		),
		categories=('Ferdinand Beyer', 'Sheet music'),
		author_override='Ferdinand Beyer (1803–1863)',
		date_override='ca. 1865',
	),
	CuratedBatch66Item(
		seq=22,
		stem='Ksawery Syrewicz after Charles Gounod - Au printemps melodie for piano (Warsaw J. Muller ca. 1870 illustrated lithographic cover, Polona Mus.III.105.026)',
		description_en=(
			'Atmospheric Romantic lithographed landscape cover of Polish composer Ksawery Syrewicz\'s (1838–1891) '
			'piano transcription "Au printemps: mélodie de Gounod", printed in Warsaw by J. Müller around 1870; '
			'National Library of Poland.'
		),
		categories=('Charles Gounod', 'Sheet music'),
		author_override='Ksawery Syrewicz (1838–1891); after Charles Gounod (1818–1893)',
		date_override='ca. 1870',
	),
	CuratedBatch66Item(
		seq=23,
		stem='Charles Gounod - Romeo i Julia Modlitwa Polish vocal edition (Warsaw Gustaw Sennewald ca. 1870 cover, Polona Mus.III.84.513)',
		description_en=(
			'Ornamental Warsaw vocal score cover from Wilhelm Troszel\'s "Zbiór ulubionych śpiewów" featuring '
			'Charles Gounod\'s (1818–1893) "Romeo i Julia: Modlitwa", published by Gustaw Sennewald around 1870; '
			'National Library of Poland.'
		),
		categories=('Charles Gounod', 'Sheet music'),
		author_override='Charles Gounod (1818–1893)',
		date_override='ca. 1870',
	),
	CuratedBatch66Item(
		seq=24,
		stem='Frederic Chopin - Oeuvres de Chopin Mazurka Op. 50 No. 2 Czyjaz wina (Warsaw Gebethner and Wolff ca. 1870 ornate lithographed cover, Polona BJ Muz. 10294 III)',
		description_en=(
			'Ornate lithographed architectural border cover of "Oeuvres de Chopin" (Mazurka Op. 50 No. 2, "Czyjaż '
			'wina?"), published in Warsaw by Gebethner & Wolff and J. Kaufmann around 1870; Jagiellonian Library, '
			'Kraków.'
		),
		categories=('Frédéric Chopin', 'Sheet music', 'Biblioteka Jagiellońska'),
		author_override='Frédéric Chopin (1810–1849)',
		date_override='ca. 1870',
	),
	CuratedBatch66Item(
		seq=25,
		stem='Henryk Wieniawski - 1re Mazurka for violin and piano (Warsaw Gustaw Sennewald and Moscow P. Jurgenson ca. 1880 title page, Polona BJ Muz. 9290 III)',
		description_en=(
			'Engraved ca. 1880 Warsaw/Moscow/St. Petersburg title page of Polish violin virtuoso Henryk '
			'Wieniawski\'s (1835–1880) "1re Mazurka pour le violon avec accompagnement de piano", jointly published '
			'by Gustaw Sennewald and P. Jurgenson; Jagiellonian Library, Kraków.'
		),
		categories=('Henryk Wieniawski', 'Sheet music', 'Biblioteka Jagiellońska'),
		author_override='Henryk Wieniawski (1835–1880)',
		date_override='ca. 1880',
	),
	CuratedBatch66Item(
		seq=27,
		stem='Carl Maria von Weber - 6 Fughetten Op. 1 edited by Carl Reinecke and Ernst Rudorff (Berlin Schlesinger ca. 1890 cover, Polona Mus.III.77.148)',
		description_en=(
			'Cover of Carl Maria von Weber\'s (1786–1826) earliest published work, "6 Fughetten Op. 1" (from '
			'"C. M. v. Webers Werke: Clavier-Compositionen", edited by Carl Reinecke and Ernst Rudorff), published '
			'in Berlin by Schlesinger around 1890; National Library of Poland.'
		),
		categories=('Carl Maria von Weber', 'Sheet music'),
		author_override='Carl Maria von Weber (1786–1826)',
		date_override='ca. 1890',
	),
	CuratedBatch66Item(
		seq=28,
		stem='Heinrich Ernst Kayser - Paganini-Studien 24 Capricen for violin (Hamburg A. Cranz ca. 1890 yellow cover, Polona Mus.III.99.750)',
		description_en=(
			'Yellow printed cover of German violinist and pedagogue Heinrich Ernst Kayser\'s (1815–1888) '
			'"Paganini-Studien: 24 Capricen für die Violine, als Vorbereitung zu den 24 Capricen von N. Paganini", '
			'published in Hamburg by A. Cranz around 1890; National Library of Poland.'
		),
		categories=('Niccolò Paganini', 'Sheet music'),
		author_override='Heinrich Ernst Kayser (1815–1888)',
		date_override='ca. 1890',
	),
	CuratedBatch66Item(
		seq=31,
		stem='Benjamin Godard - Lanterne magique Op. 66 No. 2 A la Chopin valse (Warsaw M. Arct 1894 cover, Polona Mus.III.103.388)',
		description_en=(
			'1894 Warsaw "Musique Moderne" edition cover published by M. Arct for French composer Benjamin Godard\'s '
			'(1849–1895) waltz "Lanterne magique, Op. 66 No. 2: À la Chopin"; National Library of Poland.'
		),
		categories=('Benjamin Godard', 'Frédéric Chopin', 'Sheet music'),
		author_override='Benjamin Godard (1849–1895)',
		date_override='1894',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 66 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 66 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 66 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH66_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH66_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH66_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH66_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 66,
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
			f'UPLOADED [{order:02d}/{len(BATCH66_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 66,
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
		print(f'BATCH 66 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

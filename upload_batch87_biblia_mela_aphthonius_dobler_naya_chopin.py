'''Download full-resolution IIIF scans and upload Polona.pl Batch 87 (24 verified 1451-1882
treasures — 9 January 1491 Basel Nikolaus Kessler illuminated incunabulum Bible folio,
15th-century Przemyśl Missale manuscript, May 1518 Vienna 38 MP Pomponius Mela edited by
Joachim Vadian, 1598 Frankfurt Aphthonius Progymnasmata with Reinhard Lorich scholia,
1752-1758 London English maps of Prussia and Poland by Gibson/Salmon/Bowen, 106 MP Jiří
Döbler Ansicht von Gaza, 169 MP Dequevauviller Vue de l'Adige, 72 MP Pierre-Charles Canot
Vlissingen after Pillement, Dietrich Belweder Palace, 104-109 MP Carlo Naya pre-1882 albumen
photographs of Giovanni Bellini, Paolo Veronese, Tintoretto, Palma il Giovane, and Benozzo
Gozzoli's pre-WWII Pisa Camposanto fresco, Franz Liszt's complete edition of Beethoven's
Piano Sonatas Op. 28 & Op. 31, the 1833 Leipzig Fr. Kistner first edition of Chopin's Études
Op. 10 dedicated to Franz Liszt, and Karl Klindworth's Moscow Chopin edition: pushing our
archive to 2,195 live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch87_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch87_discovery/meta.json')
FULL_DIR = Path('downloads/batch87_full')
RECEIPTS_PATH = Path('batch87_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Döbler, Jiří (1788-1845) Rytownik': 1845,
	'Dietrich, Fryderyk (1779-1847)': 1847,
	'Dequevauviller, François Nicolas Barthélemy (1745-1807)': 1807,
	'Canot, Pierre-Charles (1710-1777). Rytownik': 1777,
	'Naya, Carlo (1816-1882) Fotografie': 1882,
	'Naya, Carlo (1816-1882). Fotografie': 1882,
	'Beethoven, Ludwig van (1770-1827)': 1827,
	'Chopin, Fryderyk (1810-1849) Kompozytor': 1849,
	'Chopin, Fryderyk (1810-1849). Kompozytor': 1849,
	'Chopin, Fryderyk (1810-1849)': 1849,
}


@dataclass(frozen=True)
class CuratedBatch87Item:
	'''Curated upload specification for one Polona Batch 87 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH87_ITEMS: tuple[CuratedBatch87Item, ...] = (
	CuratedBatch87Item(
		seq=3,
		stem='Latin Missale late 15th-century paper manuscript from Przemysl (ca. 1451-1500 opening folio, Polona Rps 8023 II)',
		description_en=(
			'Late 15th-century Latin Missal ("Missale") paper manuscript opening leaf ("Introitus de '
			'tribus regibus") formerly in the Library of the Greek Catholic Chapter in Przemyśl; '
			'National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Latin-language manuscripts', 'Missals', 'National Library of Poland'),
		allow_anonymous_override=True,
	),
	CuratedBatch87Item(
		seq=7,
		stem='Biblia Latina illuminated incunabulum Prologus in Bibliam Saint Jerome initial F (Basel Nicolaus Kessler 9 January 1491 41 MP leaf, Polona KUL XV.192)',
		description_en=(
			'9 January 1491 Basel incunabulum Latin Bible ("Biblia", printed by Nikolaus Kessler, '
			'ca. 1445–1519) hand-illuminated opening folio ("Prologus in Bibliam — Frater Ambrosius") '
			'with historiated initial F showing Saint Jerome and foliate border; 40.9-megapixel scan '
			'from the Catholic University of Lublin University Library via Polona.pl.'
		),
		categories=('1491 books', 'Incunabula', 'Illuminated manuscripts', 'Bible', 'Books published in Basel'),
		author_override='Printed by Nikolaus Kessler (ca. 1445–1519)',
		allow_anonymous_override=True,
	),
	CuratedBatch87Item(
		seq=8,
		stem='Aphthonius of Antioch with scholia by Reinhard Lorich - Progymnasmata translated by Rudolf Agricola (Frankfurt Egenolff Heirs 1598 title page, Polona BJ Bien. A. VII. 18)',
		description_en=(
			'1598 Frankfurt am Main title page (printed by Christian Egenolff\'s heirs, with woodcut '
			'burning-altar device) of Aphthonius of Antioch\'s "Progymnasmata", translated into Latin '
			'by Rudolf Agricola (1443–1485) and Giovanni Maria Cataneo with scholia by Marburg '
			'humanist Reinhard Lorich (ca. 1510–1564); Jagiellonian Library.'
		),
		categories=('1598 books', 'Books published in Frankfurt am Main', 'Biblioteka Jagiellońska'),
		author_override='Aphthonius of Antioch (4th century); Rudolf Agricola (1443–1485); Reinhard Lorich (ca. 1510–1564)',
		date_override='1598',
		allow_anonymous_override=True,
	),
	CuratedBatch87Item(
		seq=9,
		stem='Pomponius Mela edited by Joachim Vadian - Libri de situ orbis tres Renaissance woodcut border (Vienna Johann Singriener May 1518 38 MP title page, Polona SD XVI.F.383)',
		description_en=(
			'May 1518 Vienna Renaissance architectural woodcut-bordered title page (printed by Johann '
			'Singriener for Lukas Alantsee) of Roman geographer Pomponius Mela\'s "De situ orbis '
			'libri tres", with extensive geographical commentary and letters by Swiss humanist '
			'Joachim Vadian (1484–1551); 38.4-megapixel scan from the National Library of Poland.'
		),
		categories=('1518 books', 'Pomponius Mela', 'Joachim Vadian', 'National Library of Poland'),
		author_override='Pomponius Mela (fl. 43–45 AD); commentary by Joachim Vadian (1484–1551)',
		allow_anonymous_override=True,
	),
	CuratedBatch87Item(
		seq=10,
		stem='John Gibson and Thomas Salmon after Robert de Vaugondy - A new and accurate map of the Kingdom Prussia and Polish Prussia 95 MP (London 1752, Polona ZZK 30 805)',
		description_en=(
			'1752 London hand-colored copperplate map "A new & accurate map of the Kingdom Prussia '
			'and Polish Prussia: from the Sieur Robert\'s atlas with improvements", engraved by John '
			'Gibson (fl. 1750–1792) for Thomas Salmon (1679–1767); 94.6-megapixel scan from the '
			'National Library of Poland.'
		),
		categories=('1752 maps', 'Old maps of Prussia', 'Old maps of Poland', 'National Library of Poland'),
		author_override='Engraved by John Gibson (fl. 1750–1792); edited by Thomas Salmon (1679–1767)',
		allow_anonymous_override=True,
	),
	CuratedBatch87Item(
		seq=12,
		stem='John Gibson and Emanuel Bowen - Poland miniature engraved map published by John Newbery (London 1758, Polona ZZK 14 696)',
		description_en=(
			'1758 London miniature copperplate map "Poland", engraved by John Gibson (fl. 1750–1792) '
			'after Emanuel Bowen (ca. 1693–1767) and published by John Newbery (1713–1767); '
			'National Library of Poland.'
		),
		categories=('1758 maps', 'Old maps of Poland', 'National Library of Poland'),
		author_override='John Gibson (fl. 1750–1792); Emanuel Bowen (ca. 1693–1767); John Newbery (1713–1767)',
		allow_anonymous_override=True,
	),
	CuratedBatch87Item(
		seq=13,
		stem='Thomas Salmon and John Gibson - Poland 78 MP copperplate map of the Polish-Lithuanian Commonwealth (London 1752, Polona ZZK 14 693)',
		description_en=(
			'1752 London copperplate map "Poland", engraved by John Gibson (fl. 1750–1792) for '
			'Thomas Salmon (1679–1767), showing the pre-partition Polish-Lithuanian Commonwealth; '
			'78.1-megapixel scan from the National Library of Poland.'
		),
		categories=('1752 maps', 'Old maps of Poland', 'National Library of Poland'),
		author_override='Thomas Salmon (1679–1767); engraved by John Gibson (fl. 1750–1792)',
		allow_anonymous_override=True,
	),
	CuratedBatch87Item(
		seq=14,
		stem='Jiri Dobler - Ansicht von Gaza View of Gaza 106 MP copperplate engraving (ante 1845, Polona G.35415)',
		description_en=(
			'Pre-1845 engraved Orientalist view "Ansicht von Gaza" by Czech engraver Jiří Döbler '
			'(1788–1845), depicting fortifications, mosque dome, palm trees, and travelers at Gaza; '
			'105.8-megapixel scan from the National Library of Poland.'
		),
		categories=('Gaza City in art', '19th-century engravings', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch87Item(
		seq=15,
		stem='Friedrich Christoph Dietrich - Widok Belwederu w Warszawie Vue de Belveder a Varsovie aquatint (Warsaw Dal Trozzo 1827-1829, Polona G.33969)',
		description_en=(
			'1827–1829 Warsaw aquatint "Widok Belwederu w Warszawie / Vue de Belvéder à Varsovie" '
			'by Friedrich Christoph Dietrich (1779–1847), published by Antoni Dal Trozzo, showing '
			'Belweder Palace and Łazienki gardens in Warsaw; National Library of Poland.'
		),
		categories=('Belweder', 'Fryderyk Krzysztof Dietrich', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch87Item(
		seq=16,
		stem='Francois Nicolas Barthelemy Dequevauviller after Friedrich August Brand - Vue de l Adige 169 MP landscape engraving (Paris ca. 1779, Polona G.34976)',
		description_en=(
			'Ca. 1779 Paris pastoral landscape copperplate engraving "Vue de l\'Adige" by François '
			'Nicolas Barthélemy Dequevauviller (1745–1807) after Friedrich August Brand (1735–1806), '
			'showing cattle, shepherds, and boats along the Adige river valley; 168.6-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('Adige', '18th-century engravings', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch87Item(
		seq=18,
		stem='Pierre-Charles Canot after Jean-Baptiste Pillement - Vue des Environs de Flessingue maritime engraving (ante 1777 72 MP, Polona G.5099-II)',
		description_en=(
			'18th-century maritime copperplate engraving "Vue des Environs de Flessingue" (Vlissingen, '
			'Zeeland) by French-English engraver Pierre-Charles Canot (1710–1777) after Jean-Baptiste '
			'Pillement (1728–1808), depicting Dutch fishing boats under sail; 71.8-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('Pierre-Charles Canot', 'Engravings after Jean-Baptiste Pillement', 'Vlissingen in art', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch87Item(
		seq=21,
		stem='Carlo Naya - Giovanni Bellini Frari Triptych Madonna and Child with Saints 106 MP albumen photograph (Venice ante 1882, Polona F.18027)',
		description_en=(
			'Pre-1882 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Giovanni '
			'Bellini\'s (ca. 1430–1516) Frari Triptych ("Madonna and Child Enthroned with Saints '
			'Nicholas, Peter, Mark, and Benedict") in the sacristy of Santa Maria Gloriosa dei Frari; '
			'verso inspected; 106.3-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Frari triptych by Giovanni Bellini', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=22,
		stem='Carlo Naya - Giovanni Bellini Madonna degli Alberetti Madonna of the Small Trees 109 MP albumen photograph (Venice ante 1882, Polona F.18029)',
		description_en=(
			'Pre-1882 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Giovanni '
			'Bellini\'s (ca. 1430–1516) 1487 painting "Madonna degli Alberetti" (Madonna of the Small '
			'Trees) at the Gallerie dell\'Accademia in Venice; verso inspected; 109.3-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Madonna degli Alberetti by Giovanni Bellini', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=23,
		stem='Carlo Naya - Paolo Veronese Saint Sebastian and the Virgin in Glory San Sebastiano albumen photograph (Venice ca. 1870 28 MP, Polona F.17561)',
		description_en=(
			'Ca. 1870 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Paolo '
			'Veronese\'s (1528–1588) altarpiece "Saint Sebastian and the Virgin in Glory" in the '
			'Church of San Sebastiano, Venice; 28.1-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Paintings by Paolo Veronese', 'San Sebastiano (Venice)', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=24,
		stem='Carlo Naya - Jacopo Tintoretto Madonna dei Tesorieri Madonna Enthroned with Senators 108 MP albumen photograph (Venice ante 1882, Polona F.18051)',
		description_en=(
			'Pre-1882 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Jacopo '
			'Tintoretto\'s (1518–1594) painting "Madonna Enthroned with Venetian Senators" ("Madonna '
			'dei Tesorieri"); verso inspected; 108.3-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Paintings by Jacopo Tintoretto', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=25,
		stem='Carlo Naya - Benozzo Gozzoli Vintage and Drunkenness of Noah fresco at Camposanto Monumentale Pisa 104 MP pre-WWII albumen photograph (ante 1882, Polona F.18069)',
		description_en=(
			'Pre-1882 archival albumen photograph by Carlo Naya (1816–1882) documenting a section of '
			'Benozzo Gozzoli\'s (ca. 1421–1497) Renaissance fresco "Vintage and Drunkenness of Noah" '
			'in the Camposanto Monumentale of Pisa prior to its severe 1944 World War II fire damage; '
			'verso inspected; 103.7-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Camposanto monumentale', 'Benozzo Gozzoli', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=26,
		stem='Carlo Naya - Paolo Veronese Saints Mark and Marcellian Led to Martyrdom San Sebastiano albumen photograph (Venice ca. 1870 29 MP, Polona F.17565)',
		description_en=(
			'Ca. 1870 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Paolo '
			'Veronese\'s (1528–1588) canvas "Saints Mark and Marcellian Led to Martyrdom" ("I tre '
			'fratelli martiri") in the Church of San Sebastiano, Venice; 28.7-megapixel scan from '
			'the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Paintings by Paolo Veronese', 'San Sebastiano (Venice)', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=27,
		stem='Carlo Naya - Jacopo Palma il Giovane Doges Girolamo and Lorenzo Priuli Praying Doge Palace Venice albumen photograph (ca. 1870 28 MP, Polona F.17559)',
		description_en=(
			'Ca. 1870 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Jacopo Palma '
			'il Giovane\'s (ca. 1548–1628) painting "La preghiera dei Dogi Girolamo e Lorenzo Priuli" '
			'in the Doge\'s Palace, Venice; 28.0-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Palma il Giovane', 'Doge\'s Palace (Venice)', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=28,
		stem='Ludwig van Beethoven revised by Franz Liszt - Piano Sonata No. 15 Pastorale Op. 28 complete edition (Wolfenbuttel L. Holle ca. 1860 title page, Polona Mus.III.146.408)',
		description_en=(
			'Ca. 1860 Wolfenbüttel title page (L. Holle, "Erste vollständige Gesammtausgabe unter '
			'Revision von Franz Liszt", Heft 15) of Ludwig van Beethoven\'s (1770–1827) Piano Sonata '
			'No. 15 in D major, Op. 28 ("Pastorale"), edited by Franz Liszt (1811–1886); '
			'National Library of Poland.'
		),
		categories=('Piano Sonata No. 15 (Beethoven)', 'Franz Liszt', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=29,
		stem='Ludwig van Beethoven revised by Franz Liszt - Piano Sonata No. 18 Op. 31 No. 3 complete edition (Wolfenbuttel L. Holle ca. 1860 title page, Polona Mus.III.146.410)',
		description_en=(
			'Ca. 1860 Wolfenbüttel title page (L. Holle, "Erste vollständige Gesammtausgabe unter '
			'Revision von Franz Liszt", Heft 18) of Ludwig van Beethoven\'s (1770–1827) Piano Sonata '
			'No. 18 in E-flat major, Op. 31 No. 3, edited by Franz Liszt (1811–1886); '
			'National Library of Poland.'
		),
		categories=('Piano Sonata No. 18 (Beethoven)', 'Franz Liszt', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=30,
		stem='Frederic Chopin - Douze grandes etudes pour le pianoforte Op. 10 Liv. 1 dedicated to Franz Liszt first German edition (Leipzig Fr. Kistner 1833 title page, Polona Mus.III.94.365)',
		description_en=(
			'1833 Leipzig first German edition engraved title page (Fr. Kistner) of Frédéric '
			'Chopin\'s (1810–1849) "Douze grandes études pour le pianoforte, composées et dédiées '
			'à son ami F. Liszt, Oeuvre 10, Liv. 1"; 22.8-megapixel scan from the National Library '
			'of Poland.'
		),
		categories=('Frédéric Chopin - Opus 10', 'Sheet music of Frédéric Chopin', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=31,
		stem='Frederic Chopin edited by Karl Klindworth - Oeuvres de Fr. Chopin Tome III architectural title page (Moscow P. Jurgenson ca. 1870, Polona Mus.II.28.644-3)',
		description_en=(
			'Ca. 1870 Moscow lithographed architectural title page (P. Jurgenson) of "Oeuvres de '
			'Fr. Chopin, Tome III", critically edited by German pianist and Liszt pupil Karl '
			'Klindworth (1830–1916); National Library of Poland.'
		),
		categories=('Sheet music of Frédéric Chopin', 'Karl Klindworth', 'Sheet music from Russia', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=32,
		stem='Frederic Chopin - Compositions pour le Piano Tome V Warsaw edition (Warsaw Gebethner and Wolff 1864-1867 cover, Polona Mus.III.110.171-5)',
		description_en=(
			'1864–1867 Warsaw printed wrapper cover (Gebethner & Wolff) of Frédéric Chopin\'s '
			'(1810–1849) "Compositions pour le Piano, Tome V" (containing Op. 46 through Op. 61); '
			'25.0-megapixel scan from the National Library of Poland.'
		),
		categories=('Sheet music of Frédéric Chopin', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch87Item(
		seq=33,
		stem='Frederic Chopin - Etude II in F minor Op. 25 No. 2 Chopin Henselt Thalberg Etuden series (Leipzig Breitkopf and Hartel ca. 1860 title page, Polona Mus.III.112.156)',
		description_en=(
			'Ca. 1860 Leipzig ornamental series title page (Breitkopf & Härtel, "Chopin, Henselt, '
			'Thalberg: Etüden für Pianoforte") for Frédéric Chopin\'s (1810–1849) Étude in F minor, '
			'Op. 25 No. 2; National Library of Poland.'
		),
		categories=('Sheet music of Frédéric Chopin', 'Sheet music from Germany', 'National Library of Poland'),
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
	'''Download full-resolution Polona Batch 87 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH87_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH87_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH87_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH87_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 87,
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
			f'UPLOADED [{order:02d}/{len(BATCH87_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 87,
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
		print(f'BATCH 87 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

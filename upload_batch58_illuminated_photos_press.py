'''Download full-resolution IIIF scans and upload Polona.pl Batch 58 (22 verified 1414-1895 medieval & illuminated manuscripts, verso-verified 1864-1895 European photography, and Wikidata-linked 1878 Lech illustrated press: including 1414 42 MP & ca. 1450 62 MP Jagiellonian Biblia Latina manuscripts, 1454 67.6 MP Missale illuminated calendar leaf, ca. 1475-1500 Flemish & ca. 1500 illuminated Horae Beatae Mariae Virginis Books of Hours, 1864 Carl Suck Berlin Photographic Society banquet card, ca. 1870 Fratelli Alinari Florence Duomo stereograph, pre-1873 30 MP Awit Szubert Zakopane portraits of Dr. Tytus Chałubiński's circle and Giewont from Gubałówka, ca. 1875 28 MP Robert Halm Schloss Pillnitz Dresden, ca. 1875 Bay of Naples, ca. 1875 29 MP Józef Kordysz Kyiv Struve Railway Bridge & 28 MP Kyiv Golden Gate ruins, ca. 1875 77 MP Giacomo Brogi Florence Baptistery, ca. 1880 28 MP František Fridrich Prague Powder Tower, ca. 1880 Tatra mountaineers with Dr. K. Krzywicki, ca. 1885 63 MP & 62 MP hand-tinted nocturnal Venice views [Bridge of Sighs & canal], 1893 Stanisław Eljasz-Radzikowski Morskie Oko border dispute relief model, 1895 64 MP Władysław Maleszewski Naples cyanotype, and 1878 Poznań Lech Year 1 Nos. 2 & 21) to Wikimedia Commons.

Saves deterministic upload receipts to `batch58_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch58_discovery/meta.json')
FULL_DIR = Path('downloads/batch58_full')
RECEIPTS_PATH = Path('batch58_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Suck, Carl (1833-1891)': 1891,
	'Szubert, Awit (1837-1919). Fotografie': 1919,
	'Halm, Robert (1828-1910)': 1910,
	'Kordysz, Józef (1824-1896)': 1896,
	'Brogi, Giacomo (1822-1881)': 1881,
	'Fridrich, František (1829-1892). Fotografie': 1892,
	'Eljasz-Radzikowski, Stanisław (1869-1935)': 1935,
	'Maleszewski, Władysław (1869-1941)': 1941,
}


@dataclass(frozen=True)
class CuratedBatch58Item:
	'''Curated upload specification for one Polona Batch 58 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH58_ITEMS: tuple[CuratedBatch58Item, ...] = (
	CuratedBatch58Item(
		seq=1,
		stem='Biblia Latina New Testament with prologues and glosses (1414 42 MP Gothic manuscript opening folio with red initial, Polona BJ Rkp. 305 III)',
		description_en=(
			'High-resolution 42-megapixel scan of the opening Gothic manuscript folio with a large rubricated red '
			'initial from a dated 1414 Latin New Testament ("Biblia Latina: Novum Testamentum cum prologis et '
			'glossulis marginalibus"); Jagiellonian Library, Kraków.'
		),
		categories=('15th-century manuscripts', 'Bible manuscripts', 'Biblioteka Jagiellońska'),
		author_override='Anonymous medieval scribe (1414)',
		date_override='1414',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=4,
		stem='Biblia Latina Old and New Testament with prologues (ca. 1450 62 MP two-column Gothic manuscript folio, Polona BJ Rkp. 287 III)',
		description_en=(
			'High-resolution 62-megapixel scan of a crisp two-column fifteenth-century Gothic manuscript folio of '
			'the complete Latin Bible ("Biblia Latina: Vetus Testamentum, Novum Testamentum cum Prologis"), ca. 1450; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('15th-century manuscripts', 'Bible manuscripts', 'Biblioteka Jagiellońska'),
		author_override='Anonymous medieval scribe (ca. 1450)',
		date_override='ca. 1450',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=5,
		stem='Missale liturgical calendar leaf with red and blue KL initials (1454 67.6 MP medieval manuscript folio, Polona Rps 12500 III)',
		description_en=(
			'High-resolution 67.6-megapixel scan of a rubricated two-column liturgical calendar folio with alternating '
			'red and blue penwork "KL" initials from a dated 1454 medieval "Missale"; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Missals'),
		author_override='Anonymous medieval scribe (1454)',
		date_override='1454',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=7,
		stem='Flemish Illuminated Horae Beatae Mariae Virginis Book of Hours Salutatio Sanctae Faciei Christi (Flanders ca. 1475-1500 floral border illuminated folio, Polona Rps 12518 I)',
		description_en=(
			'Illuminated folio of a late fifteenth-century Flemish Book of Hours ("Horae Beatae Mariae Virginis") '
			'opening the prayer "Salve sancta facies" ("Salutatio Sanctae Faciei Christi") with a gold-and-green '
			'initial and colorful floral, acanthus, and drollery border, Flanders ca. 1475–1500; National Library of Poland.'
		),
		categories=('15th-century illuminated manuscripts', 'Books of Hours'),
		use_artwork_template=True,
		author_override='Anonymous Flemish illuminator (ca. 1475–1500)',
		date_override='ca. 1475–1500',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=8,
		stem='Illuminated Horae Beatae Mariae Virginis Book of Hours with historiated miniature in gold border (ca. 1500 medieval manuscript folio, Polona Rps BOZ 44)',
		description_en=(
			'Illuminated parchment folio with a jewel-toned historiated initial miniature framed in gold leaf from '
			'a ca. 1500 Book of Hours ("Horae Beatae Mariae Virginis"); Zamoyski Library collection, National Library '
			'of Poland.'
		),
		categories=('15th-century illuminated manuscripts', 'Books of Hours'),
		use_artwork_template=True,
		author_override='Anonymous illuminator (ca. 1500)',
		date_override='ca. 1500',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=12,
		stem='Carl Suck - Berlin Photographisches Verein banquet photograph card with wet-plate camera (Berlin 1864 albumen photograph, Polona F.66462-W)',
		description_en=(
			'Early photographic studio souvenir card by Berlin photographer Carl Suck (1833–1891) for the '
			'"Photographisches Verein zu Berlin" (verso bears the banquet Speise-Karte), depicting a sitter posed '
			'beside a wet-plate view camera on tripod and classical bust, 1864; National Library of Poland.'
		),
		categories=('Carl Suck', 'Berlin in the 1860s'),
		author_override='Carl Suck (1833–1891)',
		date_override='1864',
	),
	CuratedBatch58Item(
		seq=14,
		stem='Fratelli Alinari - Cathedral of Santa Maria del Fiore and Brunelleschi dome in Florence (Florence ca. 1870 yellow-mount albumen stereograph, Polona F.80830-G)',
		description_en=(
			'Early yellow-mount albumen stereograph by Fratelli Alinari (Via Nazionale 8, Florence) showing the '
			'Cathedral of Santa Maria del Fiore, Giotto\'s Campanile, and Brunelleschi\'s dome over Florence rooftops, '
			'ca. 1870; National Library of Poland.'
		),
		categories=('Fotografia Alinari', 'Santa Maria del Fiore (Florence)', '19th-century photographs of Italy'),
		author_override='Fratelli Alinari (Florence, ca. 1870)',
		date_override='ca. 1870',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=16,
		stem='Awit Szubert - Family and friends of Dr. Tytus Chalubinski in Zakopane (Zakopane pre-1873 30 MP archival albumen photograph, Polona F.98029-G)',
		description_en=(
			'High-resolution 30-megapixel scan of pioneer Tatra photographer Awit Szubert\'s (1837–1919) outdoor '
			'group portrait of Dr. Tytus Chałubiński\'s family and friends among pine trees in Zakopane, taken not '
			'after 1873; National Library of Poland.'
		),
		categories=('Awit Szubert', 'Tytus Chałubiński', 'Zakopane in the 1870s', 'Zakopane'),
		author_override='Awit Szubert (1837–1919)',
		date_override='not after 1873',
	),
	CuratedBatch58Item(
		seq=17,
		stem='Awit Szubert - View from Gubalowka ridge toward Zakopane and Mount Giewont (Zakopane pre-1873 30 MP landscape albumen photograph, Polona F.98027-G)',
		description_en=(
			'High-resolution 30-megapixel scan of Awit Szubert\'s (1837–1919) early panoramic albumen photograph '
			'from Gubałówka overlooking Zakopane and the silhouette of Mount Giewont in the Tatra Mountains, taken '
			'not after 1873; National Library of Poland.'
		),
		categories=('Awit Szubert', 'Giewont', 'Zakopane in the 1870s', 'Tatra Mountains'),
		author_override='Awit Szubert (1837–1919)',
		date_override='not after 1873',
	),
	CuratedBatch58Item(
		seq=18,
		stem='Robert Halm - Schloss Pillnitz Kapellenflugel near Dresden (ca. 1875 28 MP architectural albumen photograph, Polona F.16240-II)',
		description_en=(
			'High-resolution 28-megapixel scan of Zittau photographer Robert Halm\'s (1828–1910) architectural '
			'albumen photograph of the Chapel Wing (Kapellenflügel) of Pillnitz Castle (Schloss Pillnitz) near '
			'Dresden, ca. 1875; National Library of Poland.'
		),
		categories=('Pillnitz Castle', 'Dresden in the 1870s'),
		author_override='Robert Halm (1828–1910)',
		date_override='ca. 1875',
	),
	CuratedBatch58Item(
		seq=19,
		stem='Naples viewed from the Bay of Naples with boats and harbour (Naples ca. 1875 albumen panorama photograph, Polona F.80730-W)',
		description_en=(
			'Nineteenth-century albumen maritime panorama of Naples viewed from the Bay of Naples with rowing boats '
			'and steamships ("Naples de la mer"), ca. 1875; National Library of Poland.'
		),
		categories=('Naples in the 1870s', '19th-century photographs of Italy'),
		author_override='Anonymous photographer (ca. 1875)',
		date_override='ca. 1875',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=20,
		stem='Jozef Kordysz - Struve Railroad Bridge over the Dnieper River in Kyiv (Kyiv ca. 1875 29 MP archival albumen photograph, Polona F.22578-W)',
		description_en=(
			'High-resolution 29-megapixel scan of Kiev University photographer Józef Kordysz\'s (Joseph Kordysch, '
			'1824–1896) historic albumen photograph of the newly built iron truss Struve Railroad Bridge across the '
			'Dnieper River in Kyiv ("Видъ Кіева. Мостъ желѣзной дороги"), ca. 1875; National Library of Poland.'
		),
		categories=('Joseph Kordysch', 'Struve Railway Bridge', 'Kyiv in the 1870s', '19th-century photographs of Ukraine'),
		author_override='Józef Kordysz (Joseph Kordysch, 1824–1896)',
		date_override='ca. 1875',
	),
	CuratedBatch58Item(
		seq=21,
		stem='Golden Gate ruins in Kyiv before modern reconstruction (Kyiv ca. 1875 28 MP archival albumen photograph, Polona F.22573-W)',
		description_en=(
			'High-resolution 28-megapixel scan of an early ca. 1875 albumen photograph documenting the medieval '
			'brick-and-stone ruins of the Golden Gate of Kyiv (Золоті ворота) enclosed by a wooden fence prior to '
			'twentieth-century reconstruction; National Library of Poland.'
		),
		categories=('Golden Gate (Kyiv)', 'Kyiv in the 1870s', '19th-century photographs of Ukraine'),
		author_override='Anonymous Kyiv photographer (ca. 1875)',
		date_override='ca. 1875',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=23,
		stem='Giacomo Brogi - Baptistery of San Giovanni in Florence (Florence ca. 1875 77 MP large-format albumen photograph, Polona F.12890-IV A)',
		description_en=(
			'High-resolution 77-megapixel scan of Italian architectural photographer Giacomo Brogi\'s (1822–1881) '
			'large-format albumen photograph of the Romanesque octagonal Baptistery of San Giovanni in Florence '
			'("Firenze, chiesa di S. Giovanni o battistero"), ca. 1875; National Library of Poland.'
		),
		categories=('Giacomo Brogi', 'Baptistry (Florence)', '19th-century photographs of Italy'),
		author_override='Giacomo Brogi (1822–1881)',
		date_override='ca. 1875',
	),
	CuratedBatch58Item(
		seq=24,
		stem='Frantisek Fridrich - Powder Tower Prasna brana in Prague (Prague ca. 1880 28 MP albumen photograph, Polona F.27348-W)',
		description_en=(
			'High-resolution 28-megapixel scan of Czech pioneer photographer František Fridrich\'s (1829–1892, studio '
			'stamp verified on verso) albumen photograph of Prague\'s Gothic Powder Tower ("73. Praha – Prašná brána / '
			'Prag – Pulverthurm"), ca. 1880; National Library of Poland.'
		),
		categories=('František Fridrich', 'Prašná brána', 'Prague in the 1880s'),
		author_override='František Fridrich (1829–1892)',
		date_override='ca. 1880',
	),
	CuratedBatch58Item(
		seq=25,
		stem='Tatra Mountains mountaineers and highland guides with Dr. K. Krzywicki (ca. 1880 21.5 MP archival group photograph, Polona F.97891-G)',
		description_en=(
			'High-resolution 21.5-megapixel scan of a ca. 1880 outdoor albumen group photograph of early Polish Tatra '
			'mountaineers and Góral highland guides accompanying Dr. K. Krzywicki ("W Tatrach grono turystów z drem '
			'K. Krzywickim"); National Library of Poland.'
		),
		categories=('Tatra Mountains', 'Zakopane'),
		author_override='Anonymous photographer (ca. 1880)',
		date_override='ca. 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=28,
		stem='Bridge of Sighs Ponte dei Sospiri in Venice nocturnal hand-tinted photograph (Venice ca. 1885 63 MP albumen print, Polona F.24994-V)',
		description_en=(
			'High-resolution 63-megapixel scan of a ca. 1885 nocturnal hand-tinted Venetian albumen photograph '
			'depicting the Bridge of Sighs (Ponte dei Sospiri) and gondolas illuminated under a blue-tinted night '
			'sky; National Library of Poland.'
		),
		categories=('Bridge of Sighs (Venice)', 'Venice in the 1880s', '19th-century photographs of Italy'),
		author_override='Anonymous Venetian photographer (ca. 1885)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=29,
		stem='Venetian canal and arched footbridge nocturnal hand-tinted photograph (Venice ca. 1885 62 MP albumen print, Polona F.24997-V)',
		description_en=(
			'High-resolution 62-megapixel scan of a ca. 1885 hand-tinted nocturnal albumen photograph of a historic '
			'Venetian canal, palazzi, and stone footbridge; National Library of Poland.'
		),
		categories=('Venice in the 1880s', '19th-century photographs of Italy'),
		author_override='Anonymous Venetian photographer (ca. 1885)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=30,
		stem='Stanislaw Eljasz-Radzikowski - Topographic relief model for the Morskie Oko Tatra border dispute (1893 signed photograph, Polona F.19096-G)',
		description_en=(
			'Signed 1893 photograph by Polish physician, artist, and Tatra scholar Stanisław Eljasz-Radzikowski '
			'(1869–1935) documenting a topographic relief model of the High Tatras prepared for the Galician–Hungarian '
			'border dispute over Morskie Oko ("Do sporu o Morskie Oko"); National Library of Poland.'
		),
		categories=('Stanisław Eljasz-Radzikowski', 'Morskie Oko', 'Tatra Mountains'),
		author_override='Stanisław Eljasz-Radzikowski (1869–1935)',
		date_override='1893',
	),
	CuratedBatch58Item(
		seq=31,
		stem='Wladyslaw Maleszewski - Street vendor and urban facade in Naples (Naples 1895 64 MP cyanotype photograph, Polona F.81392 AFF.IV-17)',
		description_en=(
			'High-resolution 64-megapixel scan of Polish amateur photographer Władysław Maleszewski\'s (1869–1941) '
			'blue-toned cyanotype street photograph taken in Naples ("Z Neapolu"), 1895; National Library of Poland.'
		),
		categories=('Naples in the 1890s', '19th-century photographs of Italy', 'Cyanotypes'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch58Item(
		seq=32,
		stem='Lech Tygodnik Ilustrowany Year 1 No. 2 (Poznan Jozef Chociszewski 12 January 1878 front page, Polona 883 III czasop.)',
		description_en=(
			'Front page of the Poznań illustrated weekly "Lech: tygodnik ilustrowany", Year 1, No. 2 (12 January 1878), '
			'edited and published by Józef Chociszewski (1837–1914); Jagiellonian Library, Kraków.'
		),
		categories=('Lech (Poznań periodical)', 'Biblioteka Jagiellońska'),
		author_override='Józef Chociszewski (1837–1914)',
		date_override='1878-01-12',
		allow_anonymous_override=True,
	),
	CuratedBatch58Item(
		seq=33,
		stem='Lech Tygodnik Ilustrowany Year 1 No. 21 featuring letters of Tadeusz Kosciuszko (Poznan Jozef Chociszewski 25 May 1878 front page, Polona 883 III czasop.)',
		description_en=(
			'Illustrated front page of the Poznań weekly "Lech: tygodnik ilustrowany", Year 1, No. 21 (25 May 1878), '
			'featuring historical letters of Tadeusz Kościuszko and a wood-engraved portrait, published by Józef '
			'Chociszewski (1837–1914); Jagiellonian Library, Kraków.'
		),
		categories=('Lech (Poznań periodical)', 'Biblioteka Jagiellońska'),
		author_override='Józef Chociszewski (1837–1914)',
		date_override='1878-05-25',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 58 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 58 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 58 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH58_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH58_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH58_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH58_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 58,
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
			f'UPLOADED [{order:02d}/{len(BATCH58_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 58,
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
		print(f'BATCH 58 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

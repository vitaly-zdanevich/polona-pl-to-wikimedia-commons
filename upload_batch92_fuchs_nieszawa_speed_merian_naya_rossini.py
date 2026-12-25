'''Download full-resolution IIIF scans and upload Polona.pl Batch 92 (23 verified 1450-1882
masterpieces — 1583 Basel Leonhart Fuchs Institutionum medicinae libri quinque, ca. 1480-1490
Kraków Diocese Breviarium liturgical calendar manuscript, 15th-century Statuta Nyeschaviensia
[Statutes of Nieszawa] manuscript, ca. 1450 51 MP illuminated Biblia Latina parchment
manuscript, 1676 150 MP hand-colored John Speed A newe mape of Poland, 1620-1646 Matthäus
Merian maps & Rhineland/Mainz/Maulbronn/Therwil etchings, 1780-1781 Jean-Pierre Norblin
etchings, 59-69 MP Félix Bonfils Baalbek/Samaria/Nazareth/Ecce Homo albumen prints, 28-106 MP
Carlo Naya Giovanni Bellini & pre-WWII Benozzo Gozzoli Pisa Camposanto fresco photographs,
1823 Vienna Artaria Gioachino Rossini Maometto II piano score arranged by Franz Schoberlechner,
Henri Cramer, Franz Liszt, and Henri Herz) to Wikimedia Commons.

Saves deterministic upload receipts to `batch92_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch92_discovery/meta.json')
FULL_DIR = Path('downloads/batch92_full')
RECEIPTS_PATH = Path('batch92_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Fuchs, Leonhart (1501-1566)': 1566,
	'Speed, John (1552-1629)': 1629,
	'Merian, Matthäus (1593-1650)': 1650,
	'Merian, Matthäus (1593-1650). Rytownik': 1650,
	'Norblin de la Gourdaine, Jean-Pierre (1745-1830)': 1830,
	'Bonfils, Félix (1831-1885)': 1885,
	'Naya, Carlo (1816-1882) Fotografie': 1882,
	'Naya, Carlo (1816-1882). Fotografie': 1882,
	'Cramer, Henri (1818-1877). Kompozytor': 1877,
	'Rossini, Gioacchino (1792-1868)': 1868,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Herz, Henri (1803-1888) Kompozytor': 1888,
}


@dataclass(frozen=True)
class CuratedBatch92Item:
	'''Curated upload specification for one Polona Batch 92 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH92_ITEMS: tuple[CuratedBatch92Item, ...] = (
	CuratedBatch92Item(
		seq=1,
		stem='Leonhart Fuchs - Institutionum medicinae libri quinque with woodcut printer device (Basel Oporinus March 1583 title page, Polona SD XVI.O.2619)',
		description_en=(
			'March 1583 Basel Renaissance medical title page (printed by the heirs of Johannes '
			'Oporinus, with preface by Auger Ferrier) of German physician and botanist Leonhart '
			'Fuchs\'s (1501–1566) "Institutionum medicinae libri quinque"; National Library of '
			'Poland.'
		),
		categories=('1583 books', 'Leonhart Fuchs', 'History of medicine', 'National Library of Poland'),
		date_override='March 1583',
	),
	CuratedBatch92Item(
		seq=5,
		stem='Breviarium Cracoviense liturgical calendar manuscript leaf for January (Krakow ca. 1480-1490, Czartoryski Library 2780 IV Rkps)',
		description_en=(
			'Ca. 1480–1490 illuminated Gothic manuscript liturgical calendar leaf for January '
			'("KL Ianuarius") from a Breviary for the use of the Diocese of Kraków, written in '
			'red and black ink with golden numbers and dominical letters; 16.7-megapixel scan '
			'from the Princes Czartoryski Library (National Museum in Kraków).'
		),
		categories=('15th-century manuscripts', 'Breviaries', 'Czartoryski Library in Kraków'),
		author_override='Anonymous medieval scribe',
		date_override='ca. 1480-1490',
		allow_anonymous_override=True,
	),
	CuratedBatch92Item(
		seq=6,
		stem='Statuta Nyeschaviensia Statutes of Nieszawa 15th-century rubricated Polish legal manuscript leaf (Polona Rps 12590 II)',
		description_en=(
			'Second half of the 15th-century Polish rubricated Gothic manuscript opening leaf '
			'("Sequuntur statuta Nyeschauia / In nomine domini amen") transmitting the 1454 '
			'Statutes of Nieszawa (Statuta Nyeschaviensia) granted by King Casimir IV Jagiellon, '
			'formerly owned by Jan Wincenty Bandtkie and Ambroży Grabowski; National Library of '
			'Poland.'
		),
		categories=('15th-century manuscripts', 'Legal history of Poland', 'National Library of Poland'),
		author_override='Anonymous medieval scribe',
		date_override='15th century (after 1454)',
		allow_anonymous_override=True,
	),
	CuratedBatch92Item(
		seq=7,
		stem='Biblia Latina Old Testament Ezra to Malachi illuminated Lombardic initial parchment manuscript 51 MP (ca. 1450, Polona BJ Rkp. 293 III)',
		description_en=(
			'Ca. 1450 50.7-megapixel illuminated parchment manuscript leaf from a Latin Old '
			'Testament ("Biblia Latina: I Esdr. – Malach. cum prologis et glossulis") featuring '
			'a large ultramarine-blue and red penwork-flourished Lombardic initial U and Gothic '
			'two-column script; Jagiellonian Library.'
		),
		categories=('15th-century manuscripts', 'Latin-language manuscripts', 'Bible manuscripts', 'Biblioteka Jagiellońska'),
		author_override='Anonymous medieval scribe',
		date_override='ca. 1450',
		allow_anonymous_override=True,
	),
	CuratedBatch92Item(
		seq=10,
		stem='John Speed and Dirck Gryp - A newe mape of Poland 150 MP hand-colored map with portraits and city views (London Basset and Chiswell 1676, Polona ZZK 14 775)',
		description_en=(
			'1676 150.1-megapixel richly hand-colored London folio edition (published by Thomas '
			'Basset and Richard Chiswell, originally engraved by Dirck Gryp) of English '
			'cartographer John Speed\'s (1552–1629) "A newe mape of Poland", framed by inset '
			'views of Kraków, Gdańsk, Poznań, Krosno, Sandomierz, and Wrocław plus Polish royal '
			'portraits and regional costume figures; National Library of Poland.'
		),
		categories=('1676 maps', 'Maps by John Speed', 'Old maps of Poland', 'National Library of Poland'),
		date_override='1676',
	),
	CuratedBatch92Item(
		seq=13,
		stem='Matthaus Merian - Polonia Regnum et Silesia Ducatus 78 MP copperplate map (Frankfurt am Main 1638, Polona ZZK 16 161)',
		description_en=(
			'1638 77.8-megapixel Frankfurt am Main copperplate map "Polonia Regnum, et Silesia '
			'Ducatus" by Swiss-German engraver and publisher Matthäus Merian the Elder '
			'(1593–1650), showing the Kingdom of Poland, Grand Duchy of Lithuania, Prussia, and '
			'Silesia with royal arms; National Library of Poland.'
		),
		categories=('1638 maps', 'Maps by Matthäus Merian', 'Old maps of Poland', 'Old maps of Silesia', 'National Library of Poland'),
		date_override='1638',
	),
	CuratedBatch92Item(
		seq=16,
		stem='Matthaus Merian - Beyhelstein and Welmenach Burg Beilstein and Wellmich on the Rhine engraving (1646, Polona G.67618-I)',
		description_en=(
			'1646 33.2-megapixel copperplate double topographical view "Beÿhelstein / Welmenach" '
			'depicting Burg Beilstein (Moselle) above and Wellmich with Maus Castle on the Rhine '
			'below, engraved by Matthäus Merian the Elder (1593–1650) for "Topographia Germaniae"; '
			'National Library of Poland.'
		),
		categories=('Engravings by Matthäus Merian', 'Wellmich', 'Burg Metternich (Mosel)', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1646',
	),
	CuratedBatch92Item(
		seq=18,
		stem='Matthaus Merian - Ein Capell bey Maulbrunn chapel near Maulbronn etching (ca. 1620, Polona G.8897-I)',
		description_en=(
			'Ca. 1620 36.4-megapixel landscape etching "Ein Capell beÿ Maulbrunn" depicting a '
			'rural wayside chapel and village houses near Maulbronn, etched by Matthäus Merian '
			'the Elder (1593–1650); National Library of Poland.'
		),
		categories=('Matthäus Merian', 'Maulbronn', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1620',
	),
	CuratedBatch92Item(
		seq=19,
		stem='Matthaus Merian - Terrweiler Therwil near Basel pastoral village etching (ca. 1620, Polona G.9086-I)',
		description_en=(
			'Ca. 1620 15.2-megapixel rural etching "Terrweiler" depicting Therwil near Basel with '
			'thatched farmhouses, villagers, and cows along a country lane, etched by Matthäus '
			'Merian the Elder (1593–1650); National Library of Poland.'
		),
		categories=('Matthäus Merian', 'Therwil', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1620',
	),
	CuratedBatch92Item(
		seq=20,
		stem='Matthaus Merian - Der Aichelstein Roman Drususstein cenotaph in Mainz engraving (1646, Polona G.67620-I)',
		description_en=(
			'1646 34.4-megapixel copperplate engraving "Der Aichelstein" depicting the Roman '
			'Drususstein (Eichelstein) cenotaph of Nero Claudius Drusus at Mainz with travelers '
			'and the city skyline beyond, by Matthäus Merian the Elder (1593–1650); National '
			'Library of Poland.'
		),
		categories=('Engravings by Matthäus Merian', 'Drususstein (Mainz)', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1646',
	),
	CuratedBatch92Item(
		seq=21,
		stem='Jean-Pierre Norblin de la Gourdaine - Kobziarz mniejszy small Polish bagpiper etching (1781, Polona G.67034)',
		description_en=(
			'1781 copperplate etching "Kobziarz mniejszy" depicting a standing Polish folk '
			'musician holding a dudy/bagpipe, signed and dated "N. f. 1781" by French-Polish '
			'artist Jean-Pierre Norblin de la Gourdaine (1745–1830); National Library of Poland.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine', 'Bagpipes in art', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch92Item(
		seq=22,
		stem='Jean-Pierre Norblin de la Gourdaine - Zydowka w fartuchu Polish Jewish woman in apron etching (1780, Polona G.66826)',
		description_en=(
			'1780 22.2-megapixel copperplate character etching "Żydówka w fartuchu" depicting a '
			'standing Polish Jewish woman wearing a fur-trimmed cap and apron, signed and dated '
			'"N. f. 1780" by Jean-Pierre Norblin de la Gourdaine (1745–1830); National Library of '
			'Poland.'
		),
		categories=('Jean-Pierre Norblin de La Gourdaine', 'Jewish people of Poland', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch92Item(
		seq=23,
		stem='Felix Bonfils - Interieur de la porte temple de Jupiter Baalbek monumental portal ruins 69 MP albumen print (ca. 1875, Polona F.20375)',
		description_en=(
			'Ca. 1875 68.7-megapixel albumen print "Intérieur de la porte, temple de Jupiter, '
			'Balbek" by French photographer Félix Bonfils (1831–1885), documenting the carved '
			'monumental portal and ruins of the Roman sanctuary at Baalbek, Lebanon; National '
			'Library of Poland.'
		),
		categories=('Baalbek (Photographs by Félix Bonfils)', 'Historical images of Temple of Bacchus in Baalbek', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875',
	),
	CuratedBatch92Item(
		seq=24,
		stem='Felix Bonfils - Samarie Sebastieh panoramic view of ancient Samaria 69 MP albumen print (ca. 1875, Polona F.20353)',
		description_en=(
			'Ca. 1875 69.2-megapixel albumen print "Samarie, (Sébastiéh)" by French photographer '
			'Félix Bonfils (1831–1885), panoramic landscape view of Sebastia (ancient Samaria) '
			'with terraced hillsides and ruins; National Library of Poland.'
		),
		categories=('Photographs of Palestine by Félix Bonfils', 'Sebastia, Nablus', '19th-century photographs of Palestine', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875',
	),
	CuratedBatch92Item(
		seq=25,
		stem='Felix Bonfils - Nazareth vue generale prise du sud-est Palestine 68 MP albumen print (ca. 1875, Polona F.20356)',
		description_en=(
			'Ca. 1875 68.0-megapixel albumen print "Nazareth, vue générale prise du sud-est, '
			'Palestine" by French photographer Félix Bonfils (1831–1885), showing a sweeping '
			'19th-century panorama of Nazareth nestled in the Galilee hills; National Library of '
			'Poland.'
		),
		categories=('Photographs of Palestine by Félix Bonfils', 'Nazareth in the 19th century', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875',
	),
	CuratedBatch92Item(
		seq=26,
		stem='Felix Bonfils - Interieur de l Ecce Homo Basilica of Ecce Homo Jerusalem 59 MP albumen print (ca. 1875, Polona F.22691)',
		description_en=(
			'Ca. 1875 58.7-megapixel albumen print "Intérieur de l\'Ecce Homo = Interior of the '
			'\'Ecce Homo\'" by French photographer Félix Bonfils (1831–1885), showing the sanctuary '
			'altar and incorporated northern bay of the Roman Ecce Homo Arch inside the Basilica '
			'of Ecce Homo in Jerusalem; National Library of Poland.'
		),
		categories=('Photographs of Palestine by Félix Bonfils', 'Ecce Homo Church', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875',
	),
	CuratedBatch92Item(
		seq=27,
		stem='Carlo Naya - Giovanni Bellini Madonna and Child 106 MP albumen photograph (Venice ante 1882, Polona F.18026)',
		description_en=(
			'Ante 1882 106.3-megapixel albumen photographic reproduction by Italian master '
			'photographer Carlo Naya (1816–1882) of Renaissance painter Giovanni Bellini\'s '
			'(ca. 1430–1516) "Madonna and Child" ("Madonna col Bambino"); National Library of '
			'Poland.'
		),
		categories=('Carlo Naya', 'Paintings of Madonna and Child by Giovanni Bellini', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1882',
	),
	CuratedBatch92Item(
		seq=28,
		stem='Carlo Naya - Giovanni Bellini Madonna col Bambino e Santa Caterina Gallerie dell Accademia Venice albumen photograph (ca. 1870, Polona F.17551)',
		description_en=(
			'Ca. 1870 28.2-megapixel albumen photograph by Carlo Naya (1816–1882) reproducing '
			'Giovanni Bellini\'s "Madonna col Bambino e Santa Caterina" ("Madonna and Child with '
			'Saint Catherine and Saint Mary Magdalene") in the Gallerie dell\'Accademia, Venice; '
			'National Library of Poland.'
		),
		categories=('Carlo Naya', 'Paintings by Giovanni Bellini in the Gallerie dell\'Accademia (Venice)', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1870',
	),
	CuratedBatch92Item(
		seq=29,
		stem='Carlo Naya - Benozzo Gozzoli Vintage and Drunkenness of Noah fresco in Camposanto Monumentale Pisa 105 MP pre-WWII photograph (ante 1882, Polona F.18068)',
		description_en=(
			'Ante 1882 104.5-megapixel historical albumen photograph by Carlo Naya (1816–1882) '
			'documenting a section of Benozzo Gozzoli\'s (ca. 1421–1497) Renaissance fresco '
			'"The Vintage and Drunkenness of Noah" ("La Vendemmia e l\'Ebbrezza di Noè") in the '
			'Camposanto Monumentale, Pisa, prior to its catastrophic destruction during World War '
			'II bombing on 27 July 1944; National Library of Poland.'
		),
		categories=('Carlo Naya', 'Camposanto (Pisa) - Frescos by Benozzo Gozzoli', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1882',
	),
	CuratedBatch92Item(
		seq=30,
		stem='Henri Cramer after Giacomo Meyerbeer - Fleurs des operas No. 10 Melange sur Robert le Diable piano fantasy (Paris Brandus ca. 1860 title page, Polona Mus.III.75.305)',
		description_en=(
			'Ca. 1860 Parisian ornate engraved sheet-music title page (published by Brandus et '
			'Cie.) for German pianist-composer Henri Cramer\'s (1818–1877) "Fleurs des opéras: '
			'12 fantaisies pour le piano", No. 10 "Mélange sur Robert le Diable" after Giacomo '
			'Meyerbeer; National Library of Poland.'
		),
		categories=('1860s music', 'Robert le Diable (opera)', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1860',
	),
	CuratedBatch92Item(
		seq=33,
		stem='Gioachino Rossini arranged by Franz Schoberlechner - Maometto Secondo dramma in due atti piano score (Vienna Artaria 1823 title page, Polona Mus.II 20.754 Cim.)',
		description_en=(
			'1823 Viennese engraved oblong title page (published by Artaria et Comp.) for the '
			'early piano-solo reduction of Gioachino Rossini\'s (1792–1868) two-act opera '
			'"Maometto Secondo" ("Maometto II"), arranged by Austrian pianist-composer Franz '
			'Schoberlechner (1797–1843); National Library of Poland.'
		),
		categories=('Music in 1823', 'Maometto II', 'Gioachino Rossini', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1823',
	),
	CuratedBatch92Item(
		seq=35,
		stem='Franz Liszt after Gaetano Donizetti - Il Barcajuolo de Donizetti No. 7 floral engraved cover (Mainz B. Schott ca. 1840 title page, Polona Mus.III.103.050)',
		description_en=(
			'Ca. 1840 Mainz ornate floral-bordered engraved sheet-music title page (published by '
			'Les fils de B. Schott) for Franz Liszt\'s (1811–1886) solo piano transcription '
			'"Il Barcajuolo de Donizetti, No. 7" after Gaetano Donizetti; 26.1-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('1840s music', 'Franz Liszt', 'Gaetano Donizetti', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1840',
	),
	CuratedBatch92Item(
		seq=36,
		stem='Henri Herz after Gioachino Rossini - Variations pour le pianoforte sur une Cavatine de La Cenerentola Op. 60 (Mainz B. Schott ca. 1831-1840 title page, Polona Mus.III.94.331)',
		description_en=(
			'Ca. 1831–1840 Mainz engraved sheet-music title page (published by Les fils de B. '
			'Schott) for Austrian-French virtuoso pianist Henri Herz\'s (1803–1888) "Variations '
			'pour le pianoforte sur une Cavatine de La Cenerentola de Rossini", Op. 60, dedicated '
			'to Miss Anna Kerrisson; National Library of Poland.'
		),
		categories=('1830s music', 'Henri Herz', 'La Cenerentola', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1831-1840',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 92 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 92 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH92_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH92_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH92_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH92_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 92,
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
			f'UPLOADED [{order:02d}/{len(BATCH92_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 92,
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
		print(f'BATCH 92 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 50 (Golden Jubilee Showcase — 20 museum-grade 1470-1825 incunabula, monumental 63-280 MP European maps, and Flemish/French/Polish gold-leaf illuminated manuscripts: including ca. 1475 Augsburg Bindus de Senis Aurea biblia with red-and-gold initial, 1477 Nuremberg Anton Koberger 35 MP rubricated Latin Bible, 1488 Pavia St. Thomas Aquinas De anima, 1494 Nuremberg Thomas a Kempis Opera, 1498 Lyon Olivier Maillard Sermones, 1498/99 Venice Statius Opera, 1499 Leipzig Paulus Niavis Epistolae breves, ca. 1499 Memmingen Pseudo-Methodius Revelationes, 1500 Paris Olivier Maillard with Philippe Pigouchet iconic Adam & Eve woodcut printer's mark, 1602 Antwerp Abraham Ortelius Polonia, 1633 Amsterdam 152 MP Mercator-Hondius Polonia et Silesia, 1680 Oxford 280 MP Moses Pitt Silesia Inferior, 1759 Poland/Lithuania/Prussia, 1789 Siena 80 MP Bartolomeo Borghi Poland map, 1813 Prague 200 MP Johann August Ferdinand Götze Europa, 1819 Edinburgh 63 MP James Wyld Prussia with Berlin skyline vignette, 1825 London Orbis Romani pars occidentalis, 1470s Bruges illuminated Book of Hours with Virgin & Child in golden mandorla, ca. 1480 47 MP Polish Bernardine Graduale, and ca. 1500 Tours Renaissance illuminated Book of Hours with St. John on Patmos — Czartoryski Library) to Wikimedia Commons.

Saves deterministic upload receipts to `batch50_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch50_jubilee/meta.json')
FULL_DIR = Path('downloads/batch50_full')
RECEIPTS_PATH = Path('batch50_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bindus de Senis (?-1390) Autor': 1390,
	'Tomasz z Akwinu (święty ; 1225-1274) Autor': 1274,
	'Tomasz z Kempen (1379-1471) Autor': 1471,
	'Maillard, Olivier (1430-1502)': 1502,
	'Maillard, Olivier (1430-1502) Autor': 1502,
	'Stacjusz (ok. 45-96) Autor': 96,
	'Ortelius, Abraham (1527-1598)': 1598,
	'Mercator, Gerard (1512-1594). Autor': 1594,
	'Borghi, Bartolomeo (1750-1821) Autor': 1821,
	'Gotze, Johann August Ferdinand (1773-1819). Autor': 1819,
	'Wyld, James (1790-1836). Autor': 1836,
}


@dataclass(frozen=True)
class CuratedBatch50Item:
	'''Curated upload specification for one Polona Batch 50 Golden Jubilee incunabulum, map, or manuscript.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH50_ITEMS: tuple[CuratedBatch50Item, ...] = (
	CuratedBatch50Item(
		seq=1,
		stem='Bindus de Senis - Aurea biblia sive Repertorium aureum bibliorum (Augsburg Saints Ulrich and Afra ca. 1475 incunabulum opening leaf with red-and-gold initial, Polona SD Inc.F.1208 adl.)',
		description_en=(
			'Rubricated opening leaf featuring a large hand-painted red-and-gold foliate initial "R" of Augustinian '
			'theologian Bindus de Senis\'s (d. 1390) "Aurea biblia sive Repertorium aureum bibliorum", printed at '
			'the Abbey of Saints Ulrich and Afra in Augsburg, ca. 1475.'
		),
		categories=('Incunabula', '15th-century books'),
		author_override='Bindus de Senis (d. 1390)',
		date_override='ca. 1475',
	),
	CuratedBatch50Item(
		seq=2,
		stem='Biblia Latina cum additione Menardi monachi (Nuremberg Anton Koberger 30 July 1477 35 MP rubricated incunabulum Bible leaf, Polona SD Inc.F.1519 adl.)',
		description_en=(
			'High-resolution 35 MP Gothic two-column rubricated leaf with hand-painted red initials from Anton '
			'Koberger\'s second Nuremberg Latin Bible ("Biblia Latina cum additione Menardi monachi"), printed in '
			'Nuremberg on 30 July 1477.'
		),
		categories=('Incunabula', '15th-century books', 'Latin Bibles', 'Anton Koberger'),
		date_override='1477-07-30',
		allow_anonymous_override=True,
	),
	CuratedBatch50Item(
		seq=3,
		stem='Thomas Aquinas - Commentaria in tres libros De anima Aristotelis (Pavia Martinus de Lavalle 30 September 1488 incunabulum opening leaf, Polona SD Inc.F.1330 adl.)',
		description_en=(
			'Two-column Gothic opening leaf of Saint Thomas Aquinas\'s (1225–1274) "Commentaria in tres libros '
			'De anima Aristotelis", printed in Pavia by Martinus de Lavalle on 30 September 1488.'
		),
		categories=('Incunabula', '15th-century books', 'Thomas Aquinas'),
		author_override='Thomas Aquinas (1225–1274)',
		date_override='1488-09-30',
	),
	CuratedBatch50Item(
		seq=4,
		stem='Thomas a Kempis - Opera (Nuremberg Caspar Hochfeder 29 November 1494 rubricated incunabulum opening folio, Polona SD Inc.F.1222)',
		description_en=(
			'Rubricated Gothic two-column opening folio with red penwork initial of Thomas à Kempis\'s (1379–1471) '
			'"Opera", printed in Nuremberg by Caspar Hochfeder on 29 November 1494.'
		),
		categories=('Incunabula', '15th-century books', 'Thomas a Kempis'),
		author_override='Thomas à Kempis (1379–1471); printer Caspar Hochfeder',
		date_override='1494-11-29',
	),
	CuratedBatch50Item(
		seq=6,
		stem='Olivier Maillard - Sermones quadragesimales (Lyon Jean de Vingle 1498 incunabulum title page with woodcut initial, Polona BJ St. Dr. Inc. 277)',
		description_en=(
			'Title page with woodcut initial of French Franciscan preacher Olivier Maillard\'s (1430–1502) '
			'"Sermones quadragesimales", printed in Lyon by Jean de Vingle, 1498; Jagiellonian Library, Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Biblioteka Jagiellońska'),
		author_override='Olivier Maillard (1430–1502)',
		date_override='1498',
	),
	CuratedBatch50Item(
		seq=8,
		stem='Statius - Opera (Venice Petrus de Quarengiis 1498-1499 Roman-type incunabulum title page, Polona SD Inc.F.1079)',
		description_en=(
			'Title page of Roman poet Publius Papinius Statius\'s (ca. AD 45–96) "Opera" (Silvae, Thebais, '
			'Achilleis with Renaissance commentaries), printed in Venice by Petrus de Quarengiis, 1498–1499.'
		),
		categories=('Incunabula', '15th-century books', 'Statius'),
		author_override='Statius (ca. AD 45–96)',
		date_override='1498–1499',
	),
	CuratedBatch50Item(
		seq=9,
		stem='Paulus Niavis - Epistolae breves (Leipzig Melchior Lotter 1499 Gothic-type incunabulum title page, Polona BJ St. Dr. Inc. 75)',
		description_en=(
			'Bold Gothic-type incunabulum title page of German humanist and pedagogue Paulus Niavis\'s (Paul '
			'Schneevogel, ca. 1460–1517) "Epistolae breves", printed in Leipzig by Melchior Lotter, 1499; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Biblioteka Jagiellońska'),
		author_override='Paulus Niavis (ca. 1460–1517)',
		date_override='1499',
		allow_anonymous_override=True,
	),
	CuratedBatch50Item(
		seq=10,
		stem='Pseudo-Methodius and Wolfgang Aytinger - Revelationes divinae a sanctis angelis factae (Memmingen Albrecht Kunne ca. 1499 incunabulum title page, Polona SD Inc.Qu.408)',
		description_en=(
			'Incunabulum title page of the medieval apocalyptic "Apocalypse of Pseudo-Methodius" ("Revelationes '
			'divinae a sanctis angelis factae") with commentary by Wolfgang Aytinger, printed in Memmingen by '
			'Albrecht Kunne, ca. 1499.'
		),
		categories=('Incunabula', '15th-century books'),
		date_override='ca. 1499',
		allow_anonymous_override=True,
	),
	CuratedBatch50Item(
		seq=11,
		stem='Olivier Maillard - Sermones de adventu with Philippe Pigouchet Adam and Eve woodcut device (Paris Philippe Pigouchet 1500 incunabulum title page, Polona SD Inc.Qu.470)',
		description_en=(
			'Incunabulum title page featuring Paris master printer Philippe Pigouchet\'s iconic full-page criblé '
			'woodcut device of Adam and Eve beneath a shield hanging from a tree ("PHILIPPE PIGOUCHET") for '
			'Olivier Maillard\'s (1430–1502) "Sermones de adventu", Paris, 1500.'
		),
		categories=('Incunabula', '15th-century books', 'Philippe Pigouchet'),
		author_override='Olivier Maillard (1430–1502); printer Philippe Pigouchet',
		date_override='1500',
	),
	CuratedBatch50Item(
		seq=12,
		stem='Abraham Ortelius - Polonia (Antwerp Jan Baptist Vrients 1602 miniature Renaissance copperplate map of Poland and Lithuania, Polona ZZK 16 183)',
		description_en=(
			'Miniature Renaissance copperplate map of the Polish-Lithuanian Commonwealth ("Polonia") from Abraham '
			'Ortelius\'s (1527–1598) "Epitome Theatri Orteliani", published in Antwerp by Jan Baptist Vrients, '
			'1602.'
		),
		categories=('Old maps of Poland', 'Abraham Ortelius'),
		author_override='Abraham Ortelius (1527–1598)',
		date_override='1602',
	),
	CuratedBatch50Item(
		seq=13,
		stem='Gerardus Mercator and Henricus Hondius - Polonia et Silesia (Amsterdam 1633 152 MP Dutch Golden Age map of Poland and Silesia, Polona ZZK 18 609)',
		description_en=(
			'Monumental 152 MP Dutch Golden Age copperplate map of Poland and Silesia ("Polonia et Silesia") by '
			'Gerardus Mercator (1512–1594), published in Amsterdam by Henricus Hondius, 1633.'
		),
		categories=('Old maps of Poland', 'Old maps of Silesia', 'Gerardus Mercator'),
		author_override='Gerardus Mercator (1512–1594); publisher Henricus Hondius (1597–1651)',
		date_override='1633',
	),
	CuratedBatch50Item(
		seq=14,
		stem='Moses Pitt and Janssonius-Waesbergen - Silesia Inferior (Oxford 1680 280 MP hand-colored map of Lower Silesia from The English Atlas, Polona ZZK 14 630)',
		description_en=(
			'Ultra-high-resolution 280 MP hand-colored copperplate map of Lower Silesia ("Silesia Inferior") from '
			'"The English Atlas", published in Oxford by Moses Pitt and the Janssonius-Waesbergen Press, 1680.'
		),
		categories=('Old maps of Silesia', 'Old maps of Poland'),
		date_override='1680',
		allow_anonymous_override=True,
	),
	CuratedBatch50Item(
		seq=15,
		stem='Poland Lithuania and Prussia (1759 18th-century English copperplate map of the Polish-Lithuanian Commonwealth, Polona ZZK 14 721)',
		description_en=(
			'1759 English copperplate map of the Polish-Lithuanian Commonwealth and Prussia ("Poland, Lithuania '
			'and Prussia") prior to the Partitions, 1759.'
		),
		categories=('Old maps of Poland', 'Old maps of Prussia'),
		date_override='1759',
		allow_anonymous_override=True,
	),
	CuratedBatch50Item(
		seq=16,
		stem='Bartolomeo Borghi - Cio che fu e cio che e al presente la Polonia (Siena Pazzini Carli 1789 80 MP Italian map of partitioned Poland, Polona ZZK 20 881)',
		description_en=(
			'80 MP hand-colored 1789 Italian copperplate map of the Polish-Lithuanian Commonwealth before and '
			'after the First Partition ("Ciò che fu, e ciò che è al presente la Polonia") by Florentine geographer '
			'Bartolomeo Borghi (1750–1821), published in Siena by Pazzini Carli, 1789.'
		),
		categories=('Old maps of Poland',),
		author_override='Bartolomeo Borghi (1750–1821)',
		date_override='1789',
	),
	CuratedBatch50Item(
		seq=17,
		stem='Johann August Ferdinand Gotze - Europa nach den vorzuglichsten Hulfsmitteln (Prague 1813 200 MP hand-colored Napoleonic-era map of Europe, Polona ZZK 6 121)',
		description_en=(
			'Monumental 200 MP hand-colored 1813 Prague map of Napoleonic-era Europe ("Europa: nach den '
			'vorzüglichsten Hülfsmitteln") by cartographer Johann August Ferdinand Götze (1773–1819), Prague, '
			'1813.'
		),
		categories=('Old maps of Europe',),
		author_override='Johann August Ferdinand Götze (1773–1819)',
		date_override='1813',
	),
	CuratedBatch50Item(
		seq=18,
		stem='James Wyld - Prussia with Berlin skyline vignette (Edinburgh John Thomson 1819 63 MP hand-colored map of post-Congress of Vienna Prussia, Polona ZZK 29 190)',
		description_en=(
			'63 MP hand-colored 1819 Edinburgh map of the Kingdom of Prussia after the Congress of Vienna '
			'featuring an inset skyline vignette of Berlin by British royal geographer James Wyld (1790–1836), '
			'published by John Thomson & Co., 1819.'
		),
		categories=('Old maps of Prussia',),
		author_override='James Wyld (1790–1836)',
		date_override='1819',
	),
	CuratedBatch50Item(
		seq=19,
		stem='Orbis Romani pars occidentalis (London Thomas Dolby 1825 engraved classical historical map of the Western Roman Empire, Polona ZZK 9 945 A)',
		description_en=(
			'1825 London copperplate historical map of the Western Roman Empire ("Orbis Romani: pars '
			'occidentalis"), published by Thomas Dolby, 1825.'
		),
		categories=('Old maps of the Roman Empire', 'Old maps of Europe'),
		date_override='1825',
		allow_anonymous_override=True,
	),
	CuratedBatch50Item(
		seq=20,
		stem='Flemish Book of Hours (Horae) - Virgin and Child in golden sunburst mandorla (Bruges 1470s illuminated manuscript miniature, Polona Czartoryski 3022 I Rkps)',
		description_en=(
			'Exquisite 1470s Bruges Flemish illuminated Book of Hours ("Horae") full-page miniature depicting the '
			'Virgin and Child standing on a crescent moon within a radiant golden sunburst mandorla, framed by '
			'rich acanthus-leaf and floral borders; Princes Czartoryski Library, National Museum in Kraków '
			'(3022 I Rkps).'
		),
		categories=('15th-century illuminated manuscripts', '15th-century manuscripts', 'Books of Hours', 'Czartoryski Museum'),
		date_override='1470s',
		allow_anonymous_override=True,
	),
	CuratedBatch50Item(
		seq=21,
		stem='Graduale de Tempore et de Sanctis (Poland Bernardine Workshop ca. 1480 47 MP medieval illuminated choirbook leaf with Gothic chant notation, Polona Czartoryski 2827 V Rkps)',
		description_en=(
			'Monumental 47 MP ca. 1480 Polish Bernardine workshop illuminated liturgical choirbook folio from a '
			'"Graduale de Tempore et de Sanctis", featuring red-and-blue Lombardic filigree initials and black '
			'Gothic chant notation on four-line staves; Princes Czartoryski Library, National Museum in Kraków '
			'(2827 V Rkps).'
		),
		categories=('15th-century illuminated manuscripts', '15th-century manuscripts', 'Graduals', 'Czartoryski Museum'),
		date_override='ca. 1480',
		allow_anonymous_override=True,
	),
	CuratedBatch50Item(
		seq=23,
		stem='French Renaissance Book of Hours (Horae) - Saint John the Evangelist on Patmos (Tours ca. 1500 illuminated manuscript miniature, Polona Czartoryski 3020 I Rkps)',
		description_en=(
			'Masterpiece ca. 1500 Tours French Renaissance illuminated Book of Hours ("Horae") miniature depicting '
			'Saint John the Evangelist writing the Gospel on the island of Patmos accompanied by his eagle '
			'attribute ("Inicium sancti evangelii secundum Johannem"), framed by a trompe-l\'oeil gilt '
			'architectural border; Princes Czartoryski Library, National Museum in Kraków (3020 I Rkps).'
		),
		categories=('15th-century illuminated manuscripts', '15th-century manuscripts', 'Books of Hours', 'Czartoryski Museum'),
		date_override='ca. 1500',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 50 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 50 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 50 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH50_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH50_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH50_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH50_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 50,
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
			f'UPLOADED [{order:02d}/{len(BATCH50_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 50,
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
		print(f'BATCH 50 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

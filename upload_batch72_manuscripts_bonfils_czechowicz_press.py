'''Download full-resolution IIIF scans and upload Polona.pl Batch 72 (24 verified 1421-1885 medieval manuscripts, 19th-century Jerusalem/Florence/Athens/Paris/Vilnius photographs with verified versos, and Wikidata-linked Polish 19th-century illustrated periodicals: including 1421 47 MP Opera varia & ca. 1455-1495 Sermones Gothic manuscripts, 15th-c. 137.5 MP Graduale choirbook with Gregorian square notation, 15th-c. Statuta vislicensia & Statuta Maioris Poloniae of King Casimir the Great, ca. 1860 Paris & ca. 1875 Louvre stereographs, ca. 1870 69-70 MP Félix Bonfils Holy Sepulchre, Mount of Olives & Athens Acropolis albumen prints, ca. 1870 56 MP Fratelli Alinari Giotto's Bell Tower & 60 MP San Miniato Florence panorama, 1879-1882 Józef Czechowicz Vilnius views published by Eliza Orzeszkowa's publishing house, and Wikidata-linked issues of Przyjaciel Ludu, Tygodnik Illustrowany [portraits of Jan Fryderyk Sapieha & Józef Warszewicz], Wędrowiec [portrait of Paul Soleillet], Kurjer Warszawski, and Kłosy [portrait of Wojciech Stattler]) to Wikimedia Commons.

Saves deterministic upload receipts to `batch72_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch72_discovery/meta.json')
FULL_DIR = Path('downloads/batch72_full')
RECEIPTS_PATH = Path('batch72_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bonfils, Félix (1831-1885)': 1885,
	'Czechowicz, Józef (1819-1888)': 1888,
}


@dataclass(frozen=True)
class CuratedBatch72Item:
	'''Curated upload specification for one Polona Batch 72 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH72_ITEMS: tuple[CuratedBatch72Item, ...] = (
	CuratedBatch72Item(
		seq=2,
		stem='Opera varia sermones 1421 Gothic Latin manuscript leaf (1421 47 MP two-column folio, Polona BJ Rkp. 1344 III)',
		description_en=(
			'1421 47 MP medieval two-column Gothic Latin manuscript leaf from "Opera varia (i. a. sermones)" with '
			'red rubrication and marginal glosses; Jagiellonian Library, Kraków.'
		),
		categories=('15th-century manuscripts', 'Biblioteka Jagiellońska'),
		author_override='Anonymous (1421 scribe)',
		date_override='1421',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=3,
		stem='Sermones dominicales et festivales Gothic manuscript opening leaf with red initial H (ca. 1455-1495 rubricated folio, Polona Rps 3022 III)',
		description_en=(
			'Late 15th-century (ca. 1455–1495) Gothic Latin manuscript opening leaf of "Sermones dominicales et '
			'festivales. Sermones de sanctis", decorated with a large red calligraphic initial "H"; National '
			'Library of Poland.'
		),
		categories=('15th-century manuscripts',),
		author_override='Anonymous (15th-century scribe)',
		date_override='ca. 1455–1495',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=4,
		stem='Statuta vislicensia Casimiri Magni 15th-century manuscript of the Wislica Statutes of Casimir the Great (15th century rubricated folio, Polona Rps 12586 II)',
		description_en=(
			'15th-century Gothic Latin legal manuscript opening leaf of the Wiślica Statutes of King Casimir III '
			'the Great ("Statuta vislicensia Casimiri Magni"), a foundational monument of Polish statutory law, '
			'with red-ink rubricated initial; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Statutes of Casimir the Great', 'Casimir III of Poland'),
		author_override='Casimir III the Great (1310–1370); 15th-century scribe',
		date_override='15th century',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=5,
		stem='Graduale de tempore et de sanctis 137.5 MP Gregorian chant choirbook leaf (15th-16th century musical notation folio, Polona BJ Rkp. 1267 V)',
		description_en=(
			'Monumental 137.5 MP 15th/16th-century parchment choirbook leaf from "Graduale de tempore et de '
			'sanctis", displaying four-line Gregorian square musical notation and calligraphic Gothic initials; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('15th-century manuscripts', 'Graduals', 'Gregorian chant', 'Biblioteka Jagiellońska'),
		author_override='Anonymous (15th–16th century scribe)',
		date_override='15th–16th century',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=6,
		stem='Statuta Maioris Poloniae Casimiri Magni 15th-century manuscript of the Greater Poland Statutes of Casimir the Great (15th century folio, Polona Rps 12585 II)',
		description_en=(
			'Late 15th-century (ca. 1451–1500) Gothic legal manuscript opening leaf of the Greater Poland Statutes '
			'of King Casimir III the Great ("Statuta Maioris Poloniae Casimiri Magni"); National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Statutes of Casimir the Great', 'Casimir III of Poland'),
		author_override='Casimir III the Great (1310–1370); 15th-century scribe',
		date_override='ca. 1451–1500',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=8,
		stem='Social life in Second Empire Paris salon gathering stereograph (Paris ca. 1860 stereoscopic albumen card, Polona F.41390-II)',
		description_en=(
			'ca. 1860 Second Empire Parisian stereoscopic albumen photograph on yellow mount depicting a bourgeois '
			'salon gathering ("Życie towarzyskie w Paryżu"); National Library of Poland.'
		),
		categories=('Stereoscopy', 'Paris in the 1860s'),
		author_override='Anonymous (ca. 1860 Parisian photographer)',
		date_override='ca. 1860',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=10,
		stem='Felix Bonfils - Facade du Saint-Sepulcre Church of the Holy Sepulchre Jerusalem (Jerusalem ca. 1870 69 MP albumen photograph, Polona F.20333)',
		description_en=(
			'Monumental 69 MP ca. 1870 albumen photograph of the Romanesque Crusader facade of the Church of the '
			'Holy Sepulchre in Jerusalem ("Façade du Saint-Sépulcre, Jérusalem") by pioneering French Middle East '
			'photographer Félix Bonfils (1831–1885); National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Church of the Holy Sepulchre (Jerusalem)', 'Jerusalem in the 1870s'),
		author_override='Félix Bonfils (1831–1885)',
		date_override='ca. 1870',
	),
	CuratedBatch72Item(
		seq=11,
		stem='Felix Bonfils - Mont des Oliviers Mount of Olives in Jerusalem (Jerusalem ca. 1870 70 MP albumen photograph, Polona F.20328)',
		description_en=(
			'Monumental 70 MP ca. 1870 albumen landscape photograph of the Mount of Olives ("Mont des Oliviers") '
			'in Jerusalem by French photographer Félix Bonfils (1831–1885); National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Mount of Olives', 'Jerusalem in the 1870s'),
		author_override='Félix Bonfils (1831–1885)',
		date_override='ca. 1870',
	),
	CuratedBatch72Item(
		seq=12,
		stem='Fratelli Alinari - Firenze Cattedrale il Campanile Giotto Bell Tower (Florence ca. 1870 56 MP albumen photograph, Polona F.12361-IV)',
		description_en=(
			'Large-format 56 MP ca. 1870 albumen architectural photograph of Giotto\'s Campanile and Florence '
			'Cathedral ("Firenze, cattedrale, il campanile") by Fratelli Alinari, showing the unfinished facade '
			'prior to its late-19th-century marble cladding; National Library of Poland.'
		),
		categories=('Fotografia Alinari', "Giotto's Bell Tower", 'Florence in the 1870s'),
		author_override='Fratelli Alinari (Florence, ca. 1870)',
		date_override='ca. 1870',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=14,
		stem='Panorama of Florence viewed from San Miniato al Monte (Florence ca. 1875 60 MP albumen photograph, Polona F.24163-IVA)',
		description_en=(
			'Large-format 60 MP ca. 1875 albumen panoramic view of Florence from San Miniato al Monte ("Firenze, '
			'veduta da S. Miniato"), capturing the Arno valley, cypress gardens, and the distant Duomo dome; '
			'National Library of Poland.'
		),
		categories=('Florence in the 1870s',),
		author_override='Anonymous (ca. 1875 Italian photographer)',
		date_override='ca. 1875',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=15,
		stem='Galerie des Antiques in the Louvre Palace Paris stereograph (Paris ca. 1875 stereoscopic albumen card, Polona F.80992-G)',
		description_en=(
			'ca. 1875 stereoscopic albumen photograph on orange mount showing the classical sculpture hall "Galerie '
			'des Antiques" inside the Louvre Palace in Paris; National Library of Poland.'
		),
		categories=('Stereoscopy', 'Louvre'),
		author_override='Anonymous (ca. 1875 French photographer)',
		date_override='ca. 1875',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=16,
		stem='Jozef Czechowicz - Statue of Jesus in Snipiskes and Gediminas Hill across the Neris in Vilnius (Vilnius Eliza Orzeszkowa Press 1879-1882 albumen photo, Polona F.27382-W)',
		description_en=(
			'1879–1882 cabinet-card albumen photograph of Vilnius by pioneering photographer Józef Czechowicz '
			'(1819–1888), published by Eliza Orzeszkowa\'s Vilnius publishing house ("Wydawnictwo E. Orzeszkowej i '
			'S-ki w Wilnie"), showing the wayside chapel in Šnipiškės overlooking the Neris River and Gediminas '
			'Hill; National Library of Poland.'
		),
		categories=('Józef Czechowicz (photographer)', 'Vilnius in the 1880s', 'Gediminas Tower'),
		author_override='Józef Czechowicz (1819–1888)',
		date_override='1879–1882',
	),
	CuratedBatch72Item(
		seq=17,
		stem='Jozef Czechowicz - View from Uzupis Zarzecze toward Gediminas Castle Hill in Vilnius (Vilnius Eliza Orzeszkowa Press 1879-1882 albumen photo, Polona F.27384-W)',
		description_en=(
			'1879–1882 albumen photograph of Vilnius by Józef Czechowicz (1819–1888), published by Eliza '
			'Orzeszkowa\'s Vilnius publishing house ("Wydawnictwo E. Orzeszkowej i S-ki w Wilnie"), looking from '
			'Užupis (Zarzecze) across the Vilnia valley toward Gediminas Castle Hill ("Widok z Zarzecza na Górę '
			'Zamkową"); National Library of Poland.'
		),
		categories=('Józef Czechowicz (photographer)', 'Vilnius in the 1880s', 'Gediminas Tower'),
		author_override='Józef Czechowicz (1819–1888)',
		date_override='1879–1882',
	),
	CuratedBatch72Item(
		seq=18,
		stem='Felix Bonfils - General view from the Acropolis over Athens and Areopagus (Athens pre-1885 68 MP albumen photograph, Polona F.20395)',
		description_en=(
			'Monumental 68 MP pre-1885 albumen panoramic photograph taken from the Acropolis overlooking the '
			'Areopagus, the Temple of Hephaestus, and 19th-century Athens by French photographer Félix Bonfils '
			'(1831–1885); National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Acropolis of Athens', 'Athens in the 1880s'),
		author_override='Félix Bonfils (1831–1885)',
		date_override='pre-1885',
	),
	CuratedBatch72Item(
		seq=20,
		stem='Przyjaciel Ludu Year 8 Vol. 2 No. 51 (Leszno Ernest Gunther 18 June 1842 illustrated front page, Polona 443 III czasop.)',
		description_en=(
			'Illustrated front page of the Leszno Polish cultural weekly "Przyjaciel Ludu" (Year 8, Vol. 2, No. 51, '
			'18 June 1842, published by Ernest Günther); National Library of Poland.'
		),
		categories=('Przyjaciel Ludu',),
		author_override='Ernest Günther (publisher, Leszno)',
		date_override='18 June 1842',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=21,
		stem='Przyjaciel Ludu Year 14 Vol. 2 No. 34 church engraving (Leszno Ernest Gunther 21 August 1847 front page, Polona 443 III czasop.)',
		description_en=(
			'Illustrated front page of the Leszno Polish weekly "Przyjaciel Ludu" (Year 14, Vol. 2, No. 34, 21 '
			'August 1847, published by Ernest Günther) featuring a woodcut architectural view of a Gothic church; '
			'National Library of Poland.'
		),
		categories=('Przyjaciel Ludu',),
		author_override='Ernest Günther (publisher, Leszno)',
		date_override='21 August 1847',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=22,
		stem='Tygodnik Illustrowany Vol. 3 No. 76 portrait of Jan Fryderyk Sapieha (Warsaw Jozef Unger 9 March 1861 front page, Polona 7993597)',
		description_en=(
			'Illustrated front page of Warsaw\'s "Tygodnik Illustrowany" (Vol. 3, No. 76, 9 March 1861, published '
			'by Józef Unger), featuring a wood-engraved portrait and biographical feature on Grand Chancellor of '
			'Lithuania Jan Fryderyk Sapieha (1680–1751); National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', 'Jan Fryderyk Sapieha'),
		author_override='Józef Unger (publisher, Warsaw)',
		date_override='9 March 1861',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=23,
		stem='Tygodnik Illustrowany Vol. 3 No. 89 portrait of botanist Jozef Warszewicz (Warsaw Jozef Unger 8 June 1861 front page, Polona 7993628)',
		description_en=(
			'Illustrated front page of Warsaw\'s "Tygodnik Illustrowany" (Vol. 3, No. 89, 8 June 1861, published '
			'by Józef Unger), featuring a lifetime wood-engraved portrait (drawn after a Kraków photograph by '
			'Rzewuski) and biographical profile of Polish-Lithuanian botanist and orchid explorer Józef Warszewicz '
			'(1812–1866); National Library of Poland.'
		),
		categories=('Tygodnik Illustrowany', 'Józef Warszewicz'),
		author_override='Józef Unger (publisher, Warsaw)',
		date_override='8 June 1861',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=24,
		stem='Wedrowiec Series 1 1864 Vol. 3 No. 53 title page (Warsaw Jozef Unger 7 January 1864, Polona P.35011 A)',
		description_en=(
			'Title page of the Warsaw geographic and cultural illustrated weekly "Wędrowiec" (Series 1, Vol. 3, '
			'No. 53, 7 January 1864, published by Józef Unger); National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Józef Unger (publisher, Warsaw)',
		date_override='7 January 1864',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=25,
		stem='Kurjer Warszawski Year 53 No. 103 (Warsaw Gustaw Gebethner 20 May 1873 front page, Polona 508 III czasop.)',
		description_en=(
			'Front page of the historic Polish daily newspaper "Kurjer Warszawski" (Year 53, No. 103, 20 May 1873, '
			'published in Warsaw by Gustaw Gebethner); National Library of Poland.'
		),
		categories=('Kurjer Warszawski',),
		author_override='Gustaw Gebethner (publisher, Warsaw)',
		date_override='20 May 1873',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=26,
		stem='Kurjer Warszawski Year 54 No. 163 (Warsaw Gustaw Gebethner 27 July 1874 front page, Polona 508 III czasop.)',
		description_en=(
			'Front page of the Polish daily newspaper "Kurjer Warszawski" (Year 54, No. 163, 27 July 1874, '
			'published in Warsaw by Gustaw Gebethner); National Library of Poland.'
		),
		categories=('Kurjer Warszawski',),
		author_override='Gustaw Gebethner (publisher, Warsaw)',
		date_override='27 July 1874',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=27,
		stem='Klosy Vol. 21 No. 542 portrait of painter Wojciech Stattler (Warsaw S. Lewental 18 November 1875 front page, Polona P.35004 A)',
		description_en=(
			'Illustrated front page of Warsaw\'s weekly "Kłosy" (Vol. 21, No. 542, 18 November 1875, published by '
			'Salomon Lewental), featuring a memorial wood-engraved portrait of Polish Romantic painter Wojciech '
			'Korneli Stattler (1800–1875) published twelve days after his death; National Library of Poland.'
		),
		categories=('Kłosy (magazine)', 'Wojciech Korneli Stattler'),
		author_override='Salomon Lewental (publisher, Warsaw)',
		date_override='18 November 1875',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=28,
		stem='Wedrowiec Series 3 1878 Vol. 4 No. 92 portrait of African explorer Paul Soleillet (Warsaw Jozef Unger 3 October 1878 front page, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of Warsaw\'s geographic weekly "Wędrowiec" (Series 3, Vol. 4, No. 92 / No. 822, '
			'3 October 1878, published by Józef Unger), featuring a wood-engraved portrait and biographical feature '
			'on French Sahara explorer Paul Soleillet (1842–1886); National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)', 'Paul Soleillet'),
		author_override='Józef Unger (publisher, Warsaw)',
		date_override='3 October 1878',
		allow_anonymous_override=True,
	),
	CuratedBatch72Item(
		seq=29,
		stem='Klosy Vol. 40 No. 1021 (Warsaw S. Lewental 22 January 1885 front page, Polona P.35004 A)',
		description_en=(
			'Front page of the illustrated Warsaw literary weekly "Kłosy" (Vol. 40, No. 1021, 22 January 1885, '
			'published by Salomon Lewental); National Library of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Salomon Lewental (publisher, Warsaw)',
		date_override='22 January 1885',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 72 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 72 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 72 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH72_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH72_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH72_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH72_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 72,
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
			f'UPLOADED [{order:02d}/{len(BATCH72_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 72,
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
		print(f'BATCH 72 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

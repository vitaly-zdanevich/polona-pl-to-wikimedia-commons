'''Download full-resolution IIIF scans and upload Polona.pl Batch 15 (21 all-of-Polona scientific landmarks, world maps, castles, folk costumes, and pre-1906 archival photographs) to Wikimedia Commons.

Saves deterministic upload receipts to `batch15_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch15_science_castles/meta.json')
FULL_DIR = Path('downloads/batch15_full')
RECEIPTS_PATH = Path('batch15_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Kopernik, Mikołaj (1473-1543)': 1543,
	'Heweliusz, Jan (1611-1687)': 1687,
	'Duńczewski, Stanisław (1701-1767) Autor': 1767,
	'Pusch, Maurycy (1828-1902)': 1902,
	'Lepautre, Pierre (1660-1744). Rytownik': 1744,
	'Falda, Giovanni Battista (ca 1643-1678) Rytownik': 1678,
	'Cegliński, Julian (1827-1910)': 1910,
	'Orłowski, Aleksander (1777-1832). Rytownik': 1832,
	'Kielisiński, Kajetan Wincenty (1808-1849). Rytownik': 1849,
	'Weloński, Pius (1849-1931)': 1931,
}


@dataclass(frozen=True)
class CuratedBatch15Item:
	'''Curated upload specification for one Polona Batch 15 landmark scan.'''

	seq: int  # 1-based seq in downloads/batch15_science_castles/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False
	use_artwork_template: bool = False


BATCH15_ITEMS: tuple[CuratedBatch15Item, ...] = (
	CuratedBatch15Item(
		seq=34,
		stem='Nicolaus Copernicus - De revolutionibus orbium coelestium, Nuremberg 1543 first edition title page (Polona S 10618 III)',
		description_en='1543 Nuremberg first-edition title page of Nicolaus Copernicus\'s epoch-making heliocentric treatise "De revolutionibus orbium coelestium, Libri VI" (printed by Johannes Petreius, Nuremberg, 1543).',
		categories=('Nicolaus Copernicus', 'Astronomy', 'Title pages', '16th-century books'),
		author_override='Nicolaus Copernicus (1473–1543)',
		date_override='1543',
	),
	CuratedBatch15Item(
		seq=44,
		stem='Johannes Hevelius - Epistolae II De Motu Lunae Libratorio and Solar Eclipse, Gdansk 1654 title page (Polona BJ St. Dr. 224933 IV)',
		description_en='1654 Gdańsk first-edition title page of Johannes Hevelius\'s "Epistolae II: Prior De Motu Lunae Libratorio ... Posterior De utriusque Luminaris defectu Anni 1654" (printed by Andreas Julius Moller, Gdańsk, 1654).',
		categories=('Johannes Hevelius', 'Astronomy', 'Gdańsk', 'Title pages', '17th-century books'),
		author_override='Johannes Hevelius (1611–1687)',
		date_override='1654',
	),
	CuratedBatch15Item(
		seq=41,
		stem='Stanislaw Dunczewski - Herbarz wielu domow Korony Polskiej i W. X. Litewskiego, Krakow 1757 title page (Polona SD XVIII.3.1873 II)',
		description_en='1757 Kraków title page of Stanisław Józef Duńczewski\'s armorial "Herbarz wielu domów Korony Polskiej y W. X. Litewskiego", documenting noble heraldry of the Crown of Poland and the Grand Duchy of Lithuania.',
		categories=('Heraldry of Poland', 'Heraldry of Belarus', 'Grand Duchy of Lithuania', 'Title pages', '18th-century books'),
		author_override='Stanisław Duńczewski (1701–1767)',
		date_override='1757',
	),
	CuratedBatch15Item(
		seq=1,
		stem='Map of Africa (Antique and classical geography of Africa), ca. 1842 ultra-high-resolution map (Polona ZZK 3 488)',
		description_en='Ca. 1842 ultra-high-resolution (14,798×11,211 px) engraved historical map of Africa showing ancient geographical names and regions.',
		categories=('Old maps of Africa',),
		date_override='ca. 1842',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=3,
		stem='Southern Africa (Afrika Sudliches Blatt), 1866 hand-colored map (Polona 32-IX)',
		description_en='1866 hand-colored German engraved map "Afrika: Südliches Blatt" covering Southern Africa, the Cape Colony, Mozambique, and Madagascar.',
		categories=('Old maps of Africa',),
		date_override='1866',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=4,
		stem='Northwestern Africa (Afrika Nordwestliches Blatt), 1866 hand-colored map (Polona 33-IX)',
		description_en='1866 hand-colored German engraved map "Afrika: Nordwestl. Blatt" covering the Maghreb, Sahara, and West Africa.',
		categories=('Old maps of Africa',),
		date_override='1866',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=5,
		stem='Northeastern Africa (Afrika Nordostliches Blatt), 1866 hand-colored map (Polona 31-IX)',
		description_en='1866 hand-colored German engraved map "Afrika: Nordöstl. Blatt" covering Egypt, the Nile Valley, Nubia, the Red Sea, and Ethiopia.',
		categories=('Old maps of Africa',),
		date_override='1866',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=6,
		stem='North America and the West Indies (Nord America und West Indien), ca. 1800 engraved map (Polona ZZK 21 297)',
		description_en='Ca. 1800 high-resolution engraved map "Nord America und West Indien" depicting North America, Central America, and the Caribbean.',
		categories=('Old maps of North America', 'Old maps of the Caribbean', 'Old maps of the Americas'),
		date_override='ca. 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=8,
		stem='General map of the Americas (America), 1846 ultra-high-resolution map (Polona ZZK 2 816)',
		description_en='1846 ultra-high-resolution (12,733×15,077 px) hand-colored engraved map "America" showing both North and South America.',
		categories=('Old maps of the Americas', 'Old maps of North America', 'Old maps of South America'),
		date_override='1846',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=10,
		stem='Map of South America (Sud America), ca. 1860 ultra-high-resolution map (Polona ZZK 2 785)',
		description_en='Ca. 1860 ultra-high-resolution (14,191×17,366 px) hand-colored engraved map "Süd America" depicting South America.',
		categories=('Old maps of South America', 'Old maps of the Americas'),
		date_override='ca. 1860',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=16,
		stem='Warsaw-Vienna Railway Station in Warsaw by Maurycy Pusch, 1899 archival photograph (Polona F.10268-AFF.I-4)',
		description_en='1899 archival photograph of the historic Warsaw–Vienna Railway Station (Dworzec Kolei Warszawsko-Wiedeńskiej) in Warsaw, photographed by Maurycy Pusch (1828–1902).',
		categories=('Warsaw', 'Historical images of Warsaw', '1899 photographs'),
		author_override='Maurycy Pusch (1828–1902)',
		date_override='1899',
	),
	CuratedBatch15Item(
		seq=17,
		stem='Trans-Baikal Railway bridge piers across the Selenga River, ca. 1905 panoramic photograph (Polona F.24494-III)',
		description_en='Ca. 1905 panoramic archival photograph documenting stone masonry bridge piers under construction for the Trans-Baikal Railway across the Selenga River (Siberia, Russia).',
		categories=('Railway bridges in Russia', '1905 photographs'),
		date_override='ca. 1905',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=18,
		stem='Town Hall (Grafeneckart) and Cathedral street view in Wurzburg, ca. 1900 archival photograph (Polona F-968)',
		description_en='Ca. 1900 archival street photograph showing the historic Grafeneckart Town Hall tower and Würzburg Cathedral (Dom St. Kilian) in Würzburg (Bavaria, Germany).',
		categories=('Würzburg', '1900 photographs'),
		date_override='ca. 1900',
		allow_anonymous_override=True,
	),
	CuratedBatch15Item(
		seq=19,
		stem='Pierre Lepautre - Baroque triumphal ceremonial architecture engraving (Architektura okazjonalna), ca. 1700 (Polona G.57723-II)',
		description_en='Ca. 1700 French Baroque architectural engraving depicting an ornate ephemeral triumphal monument and obelisk, engraved by Pierre Lepautre (1660–1744).',
		categories=('Pierre Lepautre', '17th-century prints', '18th-century prints'),
		author_override='Pierre Lepautre (1660–1744)',
		date_override='ca. 1700',
		use_artwork_template=True,
	),
	CuratedBatch15Item(
		seq=21,
		stem='Neoclassical garden gate dedicated to Flora (Der Flora), ca. 1801 architectural watercolor (Polona R.15335-III)',
		description_en='Ca. 1801 neoclassical architectural garden design watercolor showing an ornamental iron gate inscribed "DER FLORA" flanked by stone piers and urns.',
		categories=('19th-century drawings',),
		date_override='ca. 1801',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch15Item(
		seq=24,
		stem='Giovanni Battista Falda - Quirinal Palace in Rome facade and cross-section engraving, ca. 1678 (Polona G.32109-WAF.352)',
		description_en='Ca. 1678 Roman architectural engraving showing the elevation and cross-section of the Quirinal Palace (Palazzo del Quirinale) in Rome, engraved by Giovanni Battista Falda (ca. 1643–1678).',
		categories=('Quirinal Palace', 'Giovanni Battista Falda', 'Historical images of Rome', '17th-century prints'),
		author_override='Giovanni Battista Falda (ca. 1643–1678)',
		date_override='ca. 1678',
		use_artwork_template=True,
	),
	CuratedBatch15Item(
		seq=26,
		stem='Julian Ceglinski - View of Pulawy Palace from the oxbow lake (Widok zamku w Pulawach od lachy), 1858 lithograph (Polona G.4093-II)',
		description_en='1858 tinted lithograph "Widok zamku w Puławach od łachy" from Album Lubelskie, depicting Czartoryski Palace in Puławy (Poland) by Julian Cegliński (1827–1910).',
		categories=('Puławy', 'Julian Cegliński', '19th-century lithographs'),
		author_override='Julian Cegliński (1827–1910)',
		date_override='1858',
		use_artwork_template=True,
	),
	CuratedBatch15Item(
		seq=27,
		stem='Vyshnivets Palace in Volhynia (Zamek w Wisniowcu) by J. Sosinski, ca. 1870 wood engraving (Polona G.41535-I)',
		description_en='Ca. 1870 wood engraving depicting Vyshnivets Palace (Wiśniowiec, Ternopil Oblast, Ukraine) overlooking the Horyn River, engraved by J. Sosiński (fl. 1869–1879).',
		categories=('Vyshnivets Palace', '19th-century engravings'),
		author_override='J. Sosiński (fl. 1869–1879)',
		date_override='ca. 1870',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch15Item(
		seq=28,
		stem='Wilanow Palace from the garden side (Palac w Wilanowie od strony ogrodu) by Michal Kluczewski, 1874 wood engraving (Polona G.28537-III)',
		description_en='1874 large-format panoramic wood engraving "Pałac w Wilanowie od strony ogrodu" showing Wilanów Royal Palace and Baroque gardens in Warsaw, engraved by Michał Kluczewski (fl. 1869–1890).',
		categories=('Wilanów Palace', 'Warsaw', 'Historical images of Warsaw', '19th-century engravings'),
		author_override='Michał Kluczewski (fl. 1869–1890)',
		date_override='1874',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch15Item(
		seq=29,
		stem='Aleksander Orlowski - Russian village folk dance (Danse Russe Villageoise), 1827 lithograph (Polona G.7825-III)',
		description_en='1827 large-format lithograph "Danse Russe Villageoise" depicting a lively Russian peasant folk dance with balalaika player outside a timber tavern, by Aleksander Orłowski (1777–1832).',
		categories=('Aleksander Orłowski', '19th-century lithographs'),
		author_override='Aleksander Orłowski (1777–1832)',
		date_override='1827',
		use_artwork_template=True,
	),
	CuratedBatch15Item(
		seq=33,
		stem='Pius Welonski - Girl in folk costume with tambourine (Dziewczyna w stroju ludowym z tamburynem), 1898 drawing (Polona R.18904-I)',
		description_en='1898 original pencil-and-wash study of a young woman in traditional folk dress holding a tambourine, by Polish sculptor and draughtsman Pius Weloński (1849–1931).',
		categories=('Pius Weloński', '19th-century drawings'),
		author_override='Pius Weloński (1849–1931)',
		date_override='1898',
		use_artwork_template=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 15 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 15 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full archival scans and upload all 21 curated Batch 15 items sequentially.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH15_ITEMS, 1):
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{order:02d}/{len(BATCH15_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH15_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=420)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH15_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 15,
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
			page_index=0,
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
			f'UPLOADED [{order:02d}/{len(BATCH15_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 15,
			'order': order,
			'seq': item.seq,
			'object_id': oid,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.page_url(0),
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
		print(f'BATCH 15 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

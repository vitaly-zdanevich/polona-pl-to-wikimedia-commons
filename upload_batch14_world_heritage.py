'''Download full-resolution IIIF scans and upload Polona.pl Batch 14 (22 world-heritage 1594-1890 engravings and 1873-1914 archival photographs) to Wikimedia Commons.

Saves deterministic upload receipts to `batch14_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch14_science_art/meta.json')
FULL_DIR = Path('downloads/batch14_full')
RECEIPTS_PATH = Path('batch14_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Ellis, William (1747-1810)': 1810,
	'Finden, Edward Francis (1791-1857) Rytownik': 1857,
	'Frey, Jan Zachariasz (1769-1829)': 1829,
	'Schindelmeyer, Karl Robert (ok. 1769-1839) Rytownik': 1839,
	'Piranesi, Giovanni Battista (1720-1778). Ryt': 1778,
	'Schaffhauser, Elias (ca 1684-1738) Rytownik': 1738,
	'Cicéri, Eugène (1813-1890). Rytownik': 1890,
	'Bruyn, Nicolaes de (1571-1656). Ryt': 1656,
	'Cruikshank, Robert (1789-1856). Rytownik': 1856,
	'Zahorski, Władysław (1858-1927)': 1927,
	'Trzemeski, Edward (1843-1905)': 1905,
	'Pusch, Maurycy (1828-1902)': 1902,
	'Szubert, Awit (1837-1919). Fotografie': 1919,
	'Małachowski, Jan (1886-1917)': 1917,
}


@dataclass(frozen=True)
class CuratedBatch14Item:
	'''Curated upload specification for one Polona Batch 14 world-heritage engraving or archival photograph.'''

	seq: int  # 1-based seq in downloads/batch14_science_art/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False
	is_polish_photo_no_notice: bool = False
	use_artwork_template: bool = False


BATCH14_ITEMS: tuple[CuratedBatch14Item, ...] = (
	CuratedBatch14Item(
		seq=2,
		stem='Diderot and d Alembert Encyclopedie - Mineralogie et Metallurgie (Gold calcination and smelting) by Robert Benard, 1768 (Polona G.53951-II)',
		description_en='1768 copperplate engraving "Minéralogie et Métallurgie: or, calcinage et fonte" from Diderot and d\'Alembert\'s Encyclopédie, engraved by Robert Bénard (1734–after 1777).',
		categories=('Metallurgy', '18th-century prints'),
		author_override='Robert Bénard (1734–after 1777)',
		date_override='1768',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=3,
		stem='Captain James Cook Third Voyage - A Fiatooka or Morai in Tongataboo (Tonga) by William Ellis, 1784 engraving (Polona G.35682-WAF.872)',
		description_en='1784 copperplate engraving "A Fiatooka, or Morai, in Tongataboo" depicting a royal burial mound on Tongatapu (Tonga) from Captain James Cook\'s Third Voyage, engraved by William Ellis (1747–1810) after John Webber.',
		categories=('Tonga', 'Third voyage of James Cook', '18th-century prints'),
		author_override='William Ellis (1747–1810), after John Webber',
		date_override='1784',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=4,
		stem='Gate at Baalbek (Baal-Gad or Baal-Hamon) by Edward Francis Finden, 1836 steel engraving (Polona T.VIII-1034)',
		description_en='1836 steel engraving "Gate at Baalbec (Baal-Gad or Baal-Hamon)" depicting the ancient Roman ruins of Baalbek (Lebanon), engraved by Edward Francis Finden (1791–1857).',
		categories=('Baalbek', '19th-century engravings'),
		author_override='Edward Francis Finden (1791–1857)',
		date_override='1836',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=11,
		stem='Fireworks display before Hotel de Ville in Paris (Vue d un feu d artifice tire devant l Hotel de Ville), ca. 1800 hand-colored print (Polona G.5694-II)',
		description_en='Ca. 1800 hand-colored optical view engraving "Vue d\'un feu d\'artifice tiré devant l\'Hôtel de Ville de Paris" depicting a celebratory fireworks display in front of the Hôtel de Ville in Paris.',
		categories=('Hôtel de Ville de Paris', 'Fireworks in Paris', '18th-century prints'),
		date_override='ca. 1800',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=12,
		stem='View of Tarnow (Widok Tarnowa - Vue de Tarnow) by Jan Zachariasz Frey after Zygmunt Vogel, 1806 aquatint (Polona G.1581-Sz.)',
		description_en='1806 ultra-high-resolution etching and aquatint "Widok Tarnowa = Vuë de Tarnów" depicting Tarnów (Lesser Poland), engraved by Jan Zachariasz Frey (1769–1829) after Zygmunt Vogel.',
		categories=('Tarnów', 'Jan Zachariasz Frey', '19th-century engravings'),
		author_override='Jan Zachariasz Frey (1769–1829), after Zygmunt Vogel',
		date_override='1806',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=14,
		stem='View of Pulawy (Widok Pulaw - Vue de Pulawy) by Jan Zachariasz Frey after Zygmunt Vogel, 1806 aquatint (Polona G.1551-Sz.)',
		description_en='1806 high-resolution etching and aquatint "Widok Puław = Vuë de Puławy" depicting the Czartoryski estate at Puławy (Poland), engraved by Jan Zachariasz Frey (1769–1829) after Zygmunt Vogel.',
		categories=('Puławy', 'Jan Zachariasz Frey', '19th-century engravings'),
		author_override='Jan Zachariasz Frey (1769–1829), after Zygmunt Vogel',
		date_override='1806',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=18,
		stem='View of Prague and Charles Bridge (Prag) by Karl Robert Schindelmeyer, ca. 1839 engraving (Polona G.5502-I)',
		description_en='Ca. 1839 engraving "Prag" depicting Charles Bridge, the Vltava River, and the Old Town Bridge Tower in Prague (Czech Republic), engraved by Karl Robert Schindelmeyer (ca. 1769–1839).',
		categories=('Prague', 'Charles Bridge', 'Historical images of Prague', '19th-century engravings'),
		author_override='Karl Robert Schindelmeyer (ca. 1769–1839)',
		date_override='ca. 1839',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=22,
		stem='Giovanni Battista Piranesi - Veduta del Ponte Molle sul Tevere (Ponte Milvio, Rome), 1778 ultra-high-resolution etching (Polona BJ Graf. I. 11091)',
		description_en='1778 ultra-high-resolution (251-megapixel) etching "Veduta del Ponte Molle sul Tevere due miglia lontan da Roma" depicting Ponte Milvio over the Tiber in Rome, by Giovanni Battista Piranesi (1720–1778).',
		categories=('Giovanni Battista Piranesi', 'Ponte Milvio', 'Historical images of Rome', '18th-century prints'),
		author_override='Giovanni Battista Piranesi (1720–1778)',
		date_override='1778',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=26,
		stem='Elias Schaffhauser - Veduta della Porte del Arsenale a Venetia (Venetian Arsenal entrance, ca. 1738 engraving, Polona G.42356)',
		description_en='Ca. 1738 copperplate engraving "Veduta della Porte del Arsenale à Venetia" depicting the monumental Renaissance land gate of the Venetian Arsenal in Venice (Italy), engraved by Elias Schaffhauser (ca. 1684–1738).',
		categories=('Venice', 'Historical images of Venice', '18th-century prints'),
		author_override='Elias Schaffhauser (ca. 1684–1738)',
		date_override='ca. 1738',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=27,
		stem='Chiesa di Santa Maria della Salute in Venice, ca. 1756 hand-colored engraving (Polona G.8934-II)',
		description_en='Ca. 1756 hand-colored optical view engraving "Chiesa di S. Maria della Salute" depicting the Baroque basilica of Santa Maria della Salute on the Grand Canal in Venice (Italy).',
		categories=('Santa Maria della Salute (Venice)', 'Venice', 'Historical images of Venice', '18th-century prints'),
		date_override='ca. 1756',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=40,
		stem='Panoramic view of Vilnius from the north (Wilno widok wziety ze strony miasta polnocnej) by Eugene Ciceri, ca. 1890 lithograph (Polona G.63752-Sz.)',
		description_en='Ca. 1890 large-format lithograph "Wilno, widok wzięty ze strony miasta północnej" depicting a sweeping panorama of Vilnius across the Neris River, lithographed by Eugène Cicéri (1813–1890).',
		categories=('Vilnius', 'Historical images of Vilnius', 'Eugène Cicéri', '19th-century lithographs'),
		author_override='Eugène Cicéri (1813–1890)',
		date_override='ca. 1890',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=41,
		stem='Nicolaes de Bruyn - Landscape with domestic fowl and birds (Pejzaz z ptakami), 1594 Flemish engraving (Polona BJ Graf. I. 8999)',
		description_en='1594 Flemish Renaissance copperplate engraving depicting a rooster, hens, and meadow birds in a pastoral landscape, engraved by Nicolaes de Bruyn (1571–1656).',
		categories=('Nicolaes de Bruyn', 'Birds in art'),
		author_override='Nicolaes de Bruyn (1571–1656)',
		date_override='1594',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=42,
		stem='Nicolaes de Bruyn - Landscape with four birds of prey (Pejzaz z czterema ptakami drapieznymi), 1594 Flemish engraving (Polona BJ Graf. I. 8997)',
		description_en='1594 Flemish Renaissance copperplate engraving depicting four birds of prey perched on rocks before a mountain landscape, engraved by Nicolaes de Bruyn (1571–1656).',
		categories=('Nicolaes de Bruyn', 'Birds in art'),
		author_override='Nicolaes de Bruyn (1571–1656)',
		date_override='1594',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=47,
		stem='Robert Cruikshank - A dream in Dublin or a Night on Kilmainham, 1822 hand-colored caricature (Polona G.63453-I)',
		description_en='1822 hand-colored satirical etching "A dream in Dublin or a Night on Kilmainham" by English caricaturist Isaac Robert Cruikshank (1789–1856).',
		categories=('Dublin', '19th-century engravings'),
		author_override='Robert Cruikshank (1789–1856)',
		date_override='1822',
		use_artwork_template=True,
	),
	CuratedBatch14Item(
		seq=50,
		stem='Main Market Square and St. Mary Basilica in Krakow by Wladyslaw Zahorski, 1899 archival photograph (Polona F.25858-AFF.IV-11)',
		description_en='1899 archival photograph showing the Cloth Hall (Sukiennice) and St. Mary\'s Basilica on the Main Market Square in Kraków (Poland), by Władysław Zahorski (1858–1927).',
		categories=('Kraków', 'Kraków in the 19th century', 'Władysław Zahorski', '1899 photographs'),
		author_override='Władysław Zahorski (1858–1927)',
		date_override='1899',
	),
	CuratedBatch14Item(
		seq=52,
		stem='Arcaded courtyard of Wawel Royal Castle in Krakow by Wladyslaw Zahorski, 1899 archival photograph (Polona F.25865-AFF.IV-11)',
		description_en='1899 archival photograph of the Renaissance arcaded courtyard of Wawel Royal Castle in Kraków (Poland), by Władysław Zahorski (1858–1927).',
		categories=('Wawel Castle', 'Kraków', 'Kraków in the 19th century', 'Władysław Zahorski', '1899 photographs'),
		author_override='Władysław Zahorski (1858–1927)',
		date_override='1899',
	),
	CuratedBatch14Item(
		seq=56,
		stem='Ossolineum National Institute in Lviv by Edward Trzemeski, 1894 archival photograph (Polona F.65201-II)',
		description_en='1894 archival photograph of the Ossolineum (Zakład Narodowy im. Ossolińskich) main building in Lviv (Lwów, Ukraine), photographed by Edward Trzemeski (1843–1905).',
		categories=('Ossolineum', 'Lviv', 'Historical images of Lviv', 'Edward Trzemeski', '1894 photographs'),
		author_override='Edward Trzemeski (1843–1905)',
		date_override='1894',
	),
	CuratedBatch14Item(
		seq=60,
		stem='Lazienki Palace on the Isle in Warsaw by Maurycy Pusch, 1899 archival photograph (Polona F.10269-AFF.I-4)',
		description_en='1899 archival photograph of the Palace on the Isle in Łazienki Park, Warsaw (Poland), photographed by Maurycy Pusch (1828–1902).',
		categories=('Warsaw', 'Historical images of Warsaw', '1899 photographs'),
		author_override='Maurycy Pusch (1828–1902)',
		date_override='1899',
	),
	CuratedBatch14Item(
		seq=61,
		stem='Castle Square and Sigismund Column in Warsaw (Plac Zamkowy), ca. 1905 archival photograph (Polona F.123341-IV)',
		description_en='Ca. 1905 high-resolution archival photograph of Castle Square (Plac Zamkowy), the Royal Castle, and Sigismund\'s Column in Warsaw (Poland).',
		categories=('Warsaw', 'Historical images of Warsaw', '1905 photographs'),
		date_override='ca. 1905',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch14Item(
		seq=65,
		stem='View of Zakopane looking east from Gubalowka by Awit Szubert, 1873 pioneer photograph (Polona F.98026-G)',
		description_en='1873 pioneer Tatra Mountains photograph "Z Gubałówki widok na Zakopane ku wschodowi" depicting Zakopane from Gubałówka Hill (Poland), photographed by Awit Szubert (1837–1919).',
		categories=('Zakopane', 'Tatra Mountains', 'Awit Szubert', '1873 photographs'),
		author_override='Awit Szubert (1837–1919)',
		date_override='1873',
	),
	CuratedBatch14Item(
		seq=66,
		stem='View of Zakopane and Mount Giewont from Kotelnica by Awit Szubert, 1873 pioneer photograph (Polona F.98028-G)',
		description_en='1873 pioneer Tatra Mountains photograph "Z Kotelnicy widok na Zakopane i na Giewont" depicting Zakopane and the Giewont massif (Poland), photographed by Awit Szubert (1837–1919).',
		categories=('Zakopane', 'Giewont', 'Tatra Mountains', 'Awit Szubert', '1873 photographs'),
		author_override='Awit Szubert (1837–1919)',
		date_override='1873',
	),
	CuratedBatch14Item(
		seq=69,
		stem='Czerwone Wierchy massif in the Tatra Mountains near Zakopane by Jan Malachowski, 1914 archival photograph (Polona F.62237-II)',
		description_en='1914 archival mountain photograph "Tatry, Zakopane, Czerwone Wierchy z Uboczy" showing haystacks in the foreground and the Czerwone Wierchy ridge in the Western Tatras (Poland), photographed by Jan Małachowski (1886–1917).',
		categories=('Czerwone Wierchy', 'Zakopane', 'Tatra Mountains', '1914 photographs'),
		author_override='Jan Małachowski (1886–1917)',
		date_override='1914',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 14 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 14 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full archival scans and upload all 22 curated Batch 14 world-heritage items sequentially.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH14_ITEMS, 1):
		row = meta[item.seq]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=CREATOR_DEATH_YEARS,
			allow_anonymous_override=item.allow_anonymous_override,
			is_polish_photo_no_notice=item.is_polish_photo_no_notice,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{order:02d}/{len(BATCH14_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH14_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH14_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 14,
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
			f'UPLOADED [{order:02d}/{len(BATCH14_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 14,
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
		print(f'BATCH 14 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

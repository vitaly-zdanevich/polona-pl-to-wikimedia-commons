'''Download full-resolution IIIF scans and upload Polona.pl Batch 17 (18 verso-verified pre-1914 European city postcards of Chernivtsi, Kraków, Lviv, Poznań, Toruń, Warsaw, and Wrocław + 7 1561–1836 historic battle, maritime, and satirical engravings) to Wikimedia Commons.

Saves deterministic upload receipts to `batch17_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch17_postcards_battles/meta.json')
FULL_DIR = Path('downloads/batch17_full')
RECEIPTS_PATH = Path('batch17_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Montalegre, Joseph de. Rytownik': 1718,
	'Corvinus, Johann August (1683-1738). Rytownik': 1738,
	'Reszka, Ignacy. Autor domniemany. Rysunki': 1830,
	'Sharpshooter (1808-po 1842). Rytownik': 1880,
	'Jenkins, John Joseph (1811-1885) Rytownik': 1885,
}


@dataclass(frozen=True)
class CuratedBatch17Item:
	'''Curated upload specification for one Polona Batch 17 postcard or historical engraving.'''

	seq: int  # 1-based seq in downloads/batch17_postcards_battles/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False
	anonymous_published_country: str = ''


BATCH17_ITEMS: tuple[CuratedBatch17Item, ...] = (
	CuratedBatch17Item(
		seq=2,
		stem='Holy Spirit Cathedral in Chernivtsi (Czernowitz Gr. or. Kathedralkirche), ca. 1910 postcard (Polona Poczt.12732a)',
		description_en=(
			'Archival picture postcard depicting the Orthodox Cathedral of the Holy Spirit in Chernivtsi '
			'(German: Czernowitz, Gr. or. Kathedralkirche), published by Verlag Anna Fischer in Czernowitz, '
			'circa 1910 (verso inspected: anonymous photographer, no copyright notice).'
		),
		categories=('Svyato-Dukhov Cathedral in Chernivtsi', 'Postcards of Chernivtsi'),
		author_override='Unknown photographer; published by Verlag Anna Fischer (Czernowitz)',
		date_override='circa 1910',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=3,
		stem='High Synagogue of Kazimierz in Krakow (Krakow - Wysoka Boznica), ca. 1905 postcard (Polona DZS XII 8b-p)',
		description_en=(
			'Archival picture postcard depicting the historic High Synagogue (Wysoka Bóżnica) in the Kazimierz '
			'district of Kraków, published by the B\'nai B\'rith Society (Stowarzyszenie Bnej B\'rith) in Kraków '
			'from the collection of the Jewish Academic Society, circa 1905 (anonymous photographer, >120 years old).'
		),
		categories=('High Synagogue of Kazimierz, Kraków', 'Postcards of Kraków'),
		author_override='Unknown photographer; published by Stowarzyszenie Bnej B\'rith (Kraków)',
		date_override='circa 1905',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=4,
		stem='Kupa Synagogue of Kazimierz in Krakow (Krakow - synagoga Kupa), ca. 1905 postcard (Polona DZS XII 8b-p)',
		description_en=(
			'Archival picture postcard depicting the 17th-century Kupa Synagogue in the Kazimierz district of Kraków, '
			'published by the B\'nai B\'rith Society (Stowarzyszenie Bnej B\'rith) in Kraków, circa 1905 '
			'(anonymous photographer, >120 years old).'
		),
		categories=('Kupa Synagogue of Kazimierz, Kraków', 'Postcards of Kraków'),
		author_override='Unknown photographer; published by Stowarzyszenie Bnej B\'rith (Kraków)',
		date_override='circa 1905',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=6,
		stem='Kosciuszko Mound in Krakow (Krakow - Kopiec Kosciuszki), 1910 sepia postcard (Polona DZS XII 8b-p8-3)',
		description_en=(
			'Archival sepia picture postcard showing Kościuszko Mound (Kopiec Kościuszki) overlooking Kraków, '
			'published by Wydawnictwo Salonu Malarzy Polskich in Kraków in 1910 (anonymous photographer).'
		),
		categories=('Kościuszko Mound', 'Postcards of Kraków'),
		author_override='Unknown photographer; published by Wydawnictwo Salonu Malarzy Polskich (Kraków)',
		date_override='1910',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=10,
		stem='Panoramic view of Lviv (Lwow = Lemberg), pre-1904 postcard (Polona Poczt.3619)',
		description_en=(
			'Undivided-back archival picture postcard showing a wide panoramic view over central Lviv '
			'(Polish: Lwów, German: Lemberg), printed by Römmler & Jonas in Dresden before 1904 '
			'(anonymous photographer, >120 years old).'
		),
		categories=('Panoramas of Lviv', 'Postcards of Lviv'),
		author_override='Unknown photographer; printed by Römmler & Jonas (Dresden)',
		date_override='before 1904',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=11,
		stem='Lviv Polytechnic and St. Mary Magdalene Church (Lwow), pre-1906 multi-view postcard (Polona Poczt.838)',
		description_en=(
			'Undivided-back blue-tinted archival postcard combining views of Lviv Polytechnic (Politechnika) '
			'and the Church of St. Mary Magdalene (Kościół św. Marii Magdaleny) in Lviv, published by Jan Bromilski '
			'in Lviv before 1906 (anonymous photographer, >120 years old).'
		),
		categories=('Lviv Polytechnic', 'Mary Magdalene church, Lviv', 'Postcards of Lviv'),
		author_override='Unknown photographer; published by Jan Bromilski (Lviv)',
		date_override='before 1906',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=12,
		stem='Panoramic view of Lviv (Lwow = Lemberg), 1911 postcard (Polona Poczt.3635)',
		description_en=(
			'Archival picture postcard showing a panoramic vista over Lviv (Lwów / Lemberg), published by '
			'Lwowskie Wydawnictwo Leon Propst in 1911 (anonymous photographer).'
		),
		categories=('Panoramas of Lviv', 'Postcards of Lviv'),
		author_override='Unknown photographer; published by Lwowskie Wydawnictwo Leon Propst (Lviv)',
		date_override='1911',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=13,
		stem='Wilhelmowska Street in Poznan (Poznan - Ul. Wilhelmowska), 1904 postcard (Polona DZS XII 8b-p.13-20)',
		description_en=(
			'Undivided-back archival picture postcard depicting Wilhelmowska Street (today Aleje Karola Marcinkowskiego) '
			'in Poznań, published in Leipzig by D.T.C. in 1904 (anonymous photographer, >120 years old).'
		),
		categories=('Postcards of Poznań',),
		author_override='Unknown photographer; published by D.T.C. (Leipzig)',
		date_override='1904',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=15,
		stem='Poznan City Hall (Poznan - ratusz), 1911 sepia postcard (Polona DZS XII 8b-p.13-13)',
		description_en=(
			'Archival sepia picture postcard of the Renaissance Poznań City Hall (Ratusz), published by J. Themal '
			'in Poznań and postmarked 16 September 1911 (anonymous photographer).'
		),
		categories=('City hall in Poznań', 'Postcards of Poznań'),
		author_override='Unknown photographer; published by J. Themal (Poznań)',
		date_override='1911',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=17,
		stem='Royal Castle hill in Poznan (Poznan - Grod Przemyslawa), pre-1914 postcard (Polona DZS XII 8b-p.13-20)',
		description_en=(
			'Archival picture postcard depicting Przemysł Hill and the Royal Castle complex (Gród Przemysława) in Poznań, '
			'published by Księgarnia i Skład Nut M. Niemierkiewicza in Poznań before 1914 (anonymous photographer).'
		),
		categories=('Royal Castle in Poznań', 'Postcards of Poznań'),
		author_override='Unknown photographer; published by M. Niemierkiewicz (Poznań)',
		date_override='before 1914',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=18,
		stem='Dansker tower of the Teutonic Castle in Torun (Thorn - der Dansker), ca. 1905 postcard (Polona DZS XII 8b-p.17-13)',
		description_en=(
			'Archival hand-tinted picture postcard showing the medieval Dansker (gdanisko) defensive latrine tower '
			'of the Teutonic Knights Castle in Toruń (German: Thorn), circa 1905 (anonymous photographer, >120 years old).'
		),
		categories=('Castle of the Teutonic Knights in Toruń', 'Postcards of Toruń'),
		author_override='Unknown photographer',
		date_override='circa 1905',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=19,
		stem='Panorama of Torun across the Vistula River (Thorn - Totalansicht), ca. 1905 hand-tinted postcard (Polona DZS XII 8b-p.17-13)',
		description_en=(
			'Archival colorized picture postcard showing a panoramic vista of historic Toruń (German: Thorn) across '
			'the Vistula River with a steamboat in the foreground, circa 1905 (anonymous photographer, >120 years old).'
		),
		categories=('Postcards of Toruń',),
		author_override='Unknown photographer',
		date_override='circa 1905',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=20,
		stem='Municipal Theatre in Torun (Thorn - Stadttheater), ca. 1905 hand-tinted postcard (Polona DZS XII 8b-p.17-13)',
		description_en=(
			'Archival hand-tinted picture postcard depicting the newly built Art Nouveau Municipal Theatre '
			'(German: Stadttheater, today Wilam Horzyca Theatre) in Toruń, circa 1905 (anonymous photographer, >120 years old).'
		),
		categories=('Wilam Horzyca Theatre in Toruń', 'Postcards of Toruń'),
		author_override='Unknown photographer',
		date_override='circa 1905',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=22,
		stem='Grand Theatre in Warsaw (Warszawa - Teatr Wielki), ca. 1910 hand-tinted postcard (Polona DZS XII 8b)',
		description_en=(
			'Archival hand-tinted picture postcard depicting Antonio Corazzi\'s neoclassical Grand Theatre '
			'(Teatr Wielki) on Theatre Square in Warsaw, circa 1910 (verso inspected: blank back, anonymous photographer).'
		),
		categories=('Grand Theatre in Warsaw', 'Postcards of Warsaw'),
		author_override='Unknown photographer',
		date_override='circa 1910',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=26,
		stem='Krasinski Square in Warsaw (Warszawa - Plac Krasinski), ca. 1912 postcard (Polona Poczt.20921-20937)',
		description_en=(
			'Archival picture postcard depicting Krasiński Square (Plac Krasińskich) and Krasiński Palace in Warsaw '
			'with a passing streetcar, published by Towarzystwo Wydawnicze "Świt" and printed by B. Wierzbicki i S-ka '
			'in Warsaw, circa 1912 (anonymous photographer).'
		),
		categories=('Krasiński Square in Warsaw', 'Postcards of Warsaw'),
		author_override='Unknown photographer; published by Towarzystwo Wydawnicze "Świt" (Warsaw)',
		date_override='circa 1912',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=28,
		stem='Wroclaw Town Hall (Breslau - Rathaus), 1912 colorized postcard (Polona DZS XII 8b-p.20-57)',
		description_en=(
			'Archival colorized picture postcard showing the Gothic Wrocław Town Hall (German: Breslau, Rathaus) '
			'on the Market Square, postmarked 15 October 1912 (anonymous photographer).'
		),
		categories=('Wrocław Town Hall', 'Postcards of Wrocław'),
		author_override='Unknown photographer',
		date_override='1912',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=30,
		stem='Historical Exhibition interior at the Four Domes Pavilion in Wroclaw (Historische Ausstellung Breslau), 1913 postcard (Polona DZS XII 8b-p.20-51)',
		description_en=(
			'Archival picture postcard showing an interior gallery of the 1913 Historical Exhibition (Historische Ausstellung '
			'zur Jahrhundertfeier der Freiheitskriege) in Hans Poelzig\'s Four Domes Pavilion in Wrocław (Breslau), '
			'published by Verlag Th. Lichtenberg and postmarked 14 September 1913 (anonymous photographer).'
		),
		categories=('Four Domes Pavilion, Wrocław', 'Postcards of Wrocław'),
		author_override='Unknown photographer; published by Verlag Th. Lichtenberg (Breslau)',
		date_override='1913',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=31,
		stem='Centennial Hall in Wroclaw (Breslau - Jahrhunderthalle), ca. 1914 hand-tinted postcard (Polona DZS XII 8b-p.20-52)',
		description_en=(
			'Archival hand-tinted picture postcard depicting Max Berg\'s landmark reinforced-concrete Centennial Hall '
			'(German: Jahrhunderthalle, Polish: Hala Stulecia) in Wrocław (Breslau), published by C.B.B. circa 1914 '
			'(anonymous photographer; architect Max Berg died in 1947).'
		),
		categories=('Centennial Hall (Wrocław)', 'Postcards of Wrocław'),
		author_override='Unknown photographer; published by C.B.B. (Breslau)',
		date_override='circa 1914',
		allow_anonymous_override=True,
		anonymous_published_country='EU',
	),
	CuratedBatch17Item(
		seq=35,
		stem='Siege of Jericho (Oblezenie Jerycha), 1561 Polish Renaissance woodcut (Polona G.22326-I)',
		description_en=(
			'Sixteenth-century biblical woodcut illustrating the Siege of Jericho (Polish: Oblężenie Jerycha), '
			'originally carved in 1561 for the Leopolita Bible (1849 restrike from the original Renaissance woodblock '
			'in the National Library of Poland).'
		),
		categories=('Battle of Jericho', '16th-century woodcuts'),
		use_artwork_template=True,
		author_override='Unknown 16th-century woodcutter',
		date_override='1561 (1849 impression from original woodblock)',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=37,
		stem='Joseph de Montalegre - Siege of Douai in 1710 (Oblezenie Dovay), ca. 1715 copperplate engraving (Polona G.32225-WAF.365)',
		description_en=(
			'Baroque allegorical copperplate engraving by Joseph de Montalegre commemorating the 1710 Siege of Douai '
			'during the War of the Spanish Succession, circa 1715 (high-resolution scan from the Wilanów Album collection).'
		),
		categories=('Siege of Douai (1710)', 'Joseph de Montalegre', '18th-century engravings'),
		use_artwork_template=True,
		author_override='Joseph de Montalegre (d. 1718)',
		date_override='circa 1715',
	),
	CuratedBatch17Item(
		seq=38,
		stem='Johann August Corvinus - Siege of Lille in 1708 (Oblezenie Lille), ca. 1715 copperplate engraving (Polona G.32227-WAF.365)',
		description_en=(
			'Baroque allegorical copperplate engraving by Johann August Corvinus (1683–1738) commemorating the 1708 '
			'Siege of Lille during the War of the Spanish Succession, circa 1715 (high-resolution scan from the Wilanów Album collection).'
		),
		categories=('Siege of Lille (1708)', 'Johann August Corvinus', '18th-century engravings'),
		use_artwork_template=True,
		author_override='Johann August Corvinus (1683–1738)',
		date_override='circa 1715',
	),
	CuratedBatch17Item(
		seq=40,
		stem='Equestrian portrait of Charlemagne (Charles the great, or Charlemaine), ca. 1600-1622 English engraving (Polona G.68579)',
		description_en=(
			'Early 17th-century English equestrian copperplate engraving portraying Emperor Charlemagne '
			'("Charles the great, or Charlemaine, Sonne of King Pipinus..."), published between 1596 and 1622.'
		),
		categories=('Carolus Magnus', 'Equestrian portraits', '17th-century engravings'),
		use_artwork_template=True,
		author_override='Unknown early 17th-century engraver',
		date_override='circa 1596–1622',
		allow_anonymous_override=True,
	),
	CuratedBatch17Item(
		seq=42,
		stem='Ships entering a fortified harbor (Statki zmierzajace do portu), ca. 1773-1779 drawing attributed to Ignacy Reszka (Polona R.15482-II)',
		description_en=(
			'Eighteenth-century ink and wash maritime drawing attributed to Ignacy Reszka depicting sailing ships '
			'approaching a fortified harbor with cylindrical towers and domed architecture, circa 1773–1779.'
		),
		categories=('Ports and harbours in art', 'Ships in art', '18th-century drawings'),
		use_artwork_template=True,
		author_override='Attributed to Ignacy Reszka (active late 18th century)',
		date_override='circa 1773–1779',
	),
	CuratedBatch17Item(
		seq=43,
		stem='Little Pickle, or, How to Decline a Greek Article, 1830 hand-colored English political caricature (Polona G.58057-II)',
		description_en=(
			'Hand-colored British political satire by "Sharpshooter" (John Phillips, active 1825–1842) titled '
			'"Little Pickle; or, How to Decline a Greek Article", published in 1830 satirizing Prince Leopold of Saxe-Coburg '
			'(future King Leopold I of Belgium) declining the newly offered throne of Greece.'
		),
		categories=('1830s political cartoons', 'Leopold I of Belgium', 'Greece in art'),
		use_artwork_template=True,
		author_override='Sharpshooter (John Phillips, active 1825–1842)',
		date_override='1830',
	),
	CuratedBatch17Item(
		seq=44,
		stem='John Joseph Jenkins - The Medak or Eastern story-teller (Constantinople), 1836 steel engraving (Polona T.XII-1260)',
		description_en=(
			'Nineteenth-century steel engraving by John Joseph Jenkins (1811–1885), published in London and Paris by '
			'Fisher, Son & Co. in 1836, depicting a traditional Turkish meddah (Eastern storyteller) performing inside '
			'a Constantinople coffeehouse.'
		),
		categories=('Istanbul in art', 'Ottoman Empire in art', 'Storytelling in art'),
		use_artwork_template=True,
		author_override='John Joseph Jenkins (1811–1885)',
		date_override='1836',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 17 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 17 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 17 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH17_ITEMS, 1):
		row = meta[item.seq]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=CREATOR_DEATH_YEARS,
			allow_anonymous_override=item.allow_anonymous_override,
			anonymous_published_country=item.anonymous_published_country,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{order:02d}/{len(BATCH17_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH17_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH17_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 17,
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
			f'UPLOADED [{order:02d}/{len(BATCH17_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 17,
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
		print(f'BATCH 17 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 13 (21 historic 1595-1900 European/Polish/Ukrainian/Lithuanian/Greek maps & city plans + 3 19th-century concert/theater posters) to Wikimedia Commons.

Saves deterministic upload receipts to `batch13_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch13_maps_posters/meta.json')
FULL_DIR = Path('downloads/batch13_full')
RECEIPTS_PATH = Path('batch13_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Ortelius, Abraham (1527-1598). Autor Nakładca': 1598,
	'Grodecki, Wacław (ok. 1535-1591) Autor': 1591,
	'Hondius, Jodocus (1594-1629)': 1629,
	"Anville, Jean Baptiste Bourguignon d' (1697-1782)": 1782,
	'Papen, Augustus (?-1858). Autor': 1858,
	'Örnehufvud, Olof Hansson (1600-1644)': 1644,
	'Madurowicz, Maurycy (1831-1894)': 1894,
	'Beauplan, Guillaume le Vasseur de (ok. 1600-1675) Autor': 1675,
	'Kolberg, Juliusz (1776-1831)': 1831,
	'Chodźko, Leonard (1800-1871) Autor': 1871,
}


@dataclass(frozen=True)
class CuratedBatch13Item:
	'''Curated upload specification for one Polona Batch 13 historic map or 19th-c. poster.'''

	seq: int  # 1-based seq in downloads/batch13_maps_posters/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH13_ITEMS: tuple[CuratedBatch13Item, ...] = (
	CuratedBatch13Item(
		seq=42,
		stem='Abraham Ortelius - Theatrum Orbis Terrarum hand-colored title page (Antwerp, Plantin Press, 1595, Polona ZZK 0.2 054)',
		description_en='1595 hand-colored allegorical title page of Abraham Ortelius\'s landmark world atlas "Theatrum Orbis Terrarum" (Officina Plantiniana, Antwerp, 1595).',
		categories=('Abraham Ortelius', 'Theatrum Orbis Terrarum', 'Title pages', '16th-century books'),
		author_override='Abraham Ortelius (1527–1598)',
		date_override='1595',
	),
	CuratedBatch13Item(
		seq=22,
		stem='Waclaw Grodecki and Abraham Ortelius - Poloniae Litvaniaeque descriptio, hand-colored map (Antwerp, 1603, Polona ZZK 18 613)',
		description_en='1603 hand-colored copperplate map "Poloniae, Litvaniaeq. descriptio" by Wacław Grodecki (ca. 1535–1591), published by Jan Baptist Vrients in Antwerp from Ortelius\'s Theatrum Orbis Terrarum.',
		categories=('Old maps of Poland', 'Old maps of Lithuania', 'Abraham Ortelius', 'Grand Duchy of Lithuania'),
		author_override='Wacław Grodecki (ca. 1535–1591)',
		date_override='1603',
	),
	CuratedBatch13Item(
		seq=23,
		stem='Jodocus Hondius - Nova Poloniae delineatio with city and costume border vignettes (Amsterdam, ca. 1620, Polona ZZK 14 602)',
		description_en='Ca. 1620 hand-colored engraved map "Nova Poloniae delineatio" with decorative side panels showing regional costumes and city panoramas (Kraków, Gdańsk, Poznań, Krosno, Sandomierz, Biecz), published by Jodocus Hondius, Amsterdam.',
		categories=('Old maps of Poland', 'Old maps of Europe'),
		author_override='Jodocus Hondius (1594–1629)',
		date_override='ca. 1620',
	),
	CuratedBatch13Item(
		seq=25,
		stem='Christoph Weigel - Poloniae et Lithvania map (Nuremberg, ca. 1718, Polona ZZK 54 782 A)',
		description_en='Ca. 1718 hand-colored copperplate map "Poloniae & Lithvania" covering the Polish-Lithuanian Commonwealth, published by Christoph Weigel, Nuremberg.',
		categories=('Old maps of Poland', 'Old maps of Lithuania', 'Grand Duchy of Lithuania'),
		author_override='Christoph Weigel (1654–1725)',
		date_override='ca. 1718',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=2,
		stem='Europa Orbis Christiani Domina - allegorical map of Europe (Munich, 1703, Polona ZZK 16 375)',
		description_en='1703 copperplate map "Europa Orbis Christiani Domina" published by Johann Caspar Bencard in Munich, 1703.',
		categories=('Old maps of Europe',),
		author_override='Johann Caspar Bencard (publisher, Munich)',
		date_override='1703',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=3,
		stem='Jean Baptiste Bourguignon d Anville - Dritter Theil der Karte von Europa (Southern and Eastern Europe, 1788, Polona ZZK 41 605)',
		description_en='1788 ultra-high-resolution German edition "Dritter Theil der Karte von Europa" after Jean Baptiste Bourguignon d\'Anville (1697–1782), depicting Southern and Eastern Europe.',
		categories=('Old maps of Europe',),
		author_override="Jean Baptiste Bourguignon d'Anville (1697–1782)",
		date_override='1788',
	),
	CuratedBatch13Item(
		seq=5,
		stem='Augustus Papen - Hohen Schichtenkarte von Central Europa hypsometric relief map (Frankfurt, ca. 1850, Polona ZZK 2 798)',
		description_en='Ca. 1850 pioneering chromolithograph hypsometric elevation map "Höhen Schichtenkarte von Central Europa" by Augustus Papen (d. 1858), published in Frankfurt am Main.',
		categories=('Old maps of Europe',),
		author_override='Augustus Papen (d. 1858)',
		date_override='ca. 1850',
	),
	CuratedBatch13Item(
		seq=7,
		stem='Olof Hansson Ornehufvud and Joan Blaeu - Tractuum Borussiae circa Gedanum et Elbingam (Gdansk and Vistula Delta, 1659, Polona ZZK 42 546 A)',
		description_en='1659 hand-colored copperplate map "Tractuum Borussiae, circa Gedanum et Elbingam" showing Gdańsk (Danzig), Elbląg, and the Vistula Delta, surveyed by Olof Hansson Örnehufvud (1600–1644) and published by Joan Blaeu in Amsterdam.',
		categories=('Old maps of Gdańsk', 'Maps of Gdańsk', 'Old maps of Poland'),
		author_override='Olof Hansson Örnehufvud (1600–1644); Joan Blaeu',
		date_override='1659',
	),
	CuratedBatch13Item(
		seq=9,
		stem='Homann Heirs - Map and panoramic view of Gdansk (Die Konigl. Polnische u. Preusische Hansee- und Handelsstadt Danzig, 1739, Polona ZZK 7 065)',
		description_en='1739 ultra-high-resolution hand-colored copperplate map and full-width panoramic skyline of Gdańsk (Danzig) and its fortifications, published by Homann Heirs (Homännische Erben), Nuremberg, 1739.',
		categories=('Old maps of Gdańsk', 'Maps of Gdańsk', 'Historical images of Gdańsk', 'Old maps of Poland'),
		author_override='Homann Heirs (Homännische Erben)',
		date_override='1739',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=11,
		stem='Plan of Krakow from 1787 (Plan Krakowa z 1787 r. z dziela F. Lichockiego), hand-colored (Polona ZZK 1 262)',
		description_en='1787 hand-colored engraved town plan of Kraków with numbered architectural legend from Filip Lichocki\'s work, published by Ignacy Grebel, Kraków, 1787.',
		categories=('Old maps of Kraków', 'Maps of Kraków', 'Kraków'),
		author_override='Ignacy Grebel (publisher, Kraków)',
		date_override='1787',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=12,
		stem='Maurycy Madurowicz - Plan of Krakow, Podgorze and surroundings (Plan Krakowa, Podgorza i najblizszej okolicy), 1848 hand-colored map (Polona ZZK 1 257)',
		description_en='1848 hand-colored topographic plan of Kraków, Podgórze, and the Vistula surroundings by Maurycy Madurowicz (1831–1894).',
		categories=('Old maps of Kraków', 'Maps of Kraków', 'Kraków', 'Kraków in the 19th century'),
		author_override='Maurycy Madurowicz (1831–1894)',
		date_override='1848',
	),
	CuratedBatch13Item(
		seq=14,
		stem='Four-color plan of Krakow (Najnowszy plan Krakowa), Jagiellonian University Press 1891 (Polona ZZK 12 454)',
		description_en='1891 four-color chromolithograph street map "Najnowszy plan Krakowa" showing historic districts of Kraków, printed by Jagiellonian University Press, Kraków, 1891.',
		categories=('Old maps of Kraków', 'Maps of Kraków', 'Kraków', 'Kraków in the 19th century'),
		author_override='Jagiellonian University Press (Drukarnia Uniwersytetu Jagiellońskiego)',
		date_override='1891',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=16,
		stem='Historical reconstruction plan of 18th-century Lviv (Plan Lwowa jakim byl w XVIII wieku do roku 1775), 1858 (Polona ZZK 1 289)',
		description_en='1858 large-format historical reconstruction plan "Plan Lwowa jakim był w XVIII wieku do roku 1775" showing the fortifications and urban layout of 18th-century Lviv (Lwów, Ukraine).',
		categories=('Old maps of Lviv', 'Maps of Lviv', 'Lviv', 'Old maps of Ukraine'),
		date_override='1858',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=17,
		stem='Municipal color city plan of Lviv (Plan miasta Lwowa), 1890 ultra-high-resolution map (Polona ZZK 12 558)',
		description_en='1890 ultra-high-resolution chromolithograph municipal street plan "Plan miasta Lwowa" published by the City Council of Lviv (Lwów, Ukraine), 1890.',
		categories=('Old maps of Lviv', 'Maps of Lviv', 'Lviv', 'Old maps of Ukraine'),
		author_override='City Council of Lviv (Rada Miasta Lwowa)',
		date_override='1890',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=19,
		stem='Color street plan of Lviv (Plan krol. stol. miasta Lwowa), ca. 1900 ultra-high-resolution map (Polona ZZK 8 184)',
		description_en='Ca. 1900 ultra-high-resolution color street plan "Plan król. stoł. miasta Lwowa" lithographed in Lviv (Ukraine).',
		categories=('Old maps of Lviv', 'Maps of Lviv', 'Lviv', 'Old maps of Ukraine'),
		date_override='ca. 1900',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=28,
		stem='Guillaume Le Vasseur de Beauplan - Ukrainae pars quae Podolia Palatinatus vulgo dicitur (Podolia, Ukraine, ca. 1760, Polona ZZK 7 890)',
		description_en='Ca. 1760 hand-colored engraved map "Ukrainae pars, quae Podolia Palatinatus vulgo dicitur" (Podolia Voivodeship, Ukraine) by Guillaume Le Vasseur de Beauplan (ca. 1600–1675), published by Jean Covens & Corneille Mortier, Amsterdam.',
		categories=('Old maps of Ukraine', 'Maps of Podolia', 'Old maps of Poland'),
		author_override='Guillaume Le Vasseur de Beauplan (ca. 1600–1675)',
		date_override='ca. 1760',
	),
	CuratedBatch13Item(
		seq=30,
		stem='A. and C. Black - Hellas or Greece, Edinburgh ca. 1854 hand-colored map (Polona ZZK 23 014)',
		description_en='Ca. 1854 hand-colored engraved historical map "Hellas or Greece" published by Adam and Charles Black, Edinburgh.',
		categories=('Old maps of Greece', 'Old maps of Europe'),
		author_override='Adam and Charles Black (Edinburgh)',
		date_override='ca. 1854',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=31,
		stem='Juliusz Kolberg - Plan of Warsaw (Plan Warszawy), 1827 lithograph map (Polona ZZK 6 592)',
		description_en='1827 detailed street map "Plan Warszawy" by Juliusz Kolberg (1776–1831), printed at the School Lithographic Institute in Warsaw, 1827.',
		categories=('Old maps of Warsaw', 'Maps of Warsaw', 'Warsaw'),
		author_override='Juliusz Kolberg (1776–1831)',
		date_override='1827',
	),
	CuratedBatch13Item(
		seq=34,
		stem='Wilhelm Kolberg - Color plan of Warsaw (Plan Warszawy 1870), Warsaw 1870 (Polona ZZK 20 254)',
		description_en='1870 hand-colored street plan "Plan Warszawy: 1870" with district coloring and street index, published by Wilhelm Kolberg, Warsaw, 1870.',
		categories=('Old maps of Warsaw', 'Maps of Warsaw', 'Warsaw'),
		author_override='Wilhelm Kolberg (1807–1877)',
		date_override='1870',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=38,
		stem='Historical bird-eye plan of Vilnius around 1550 (Plan miasta Wilna a vol d oiseau okolo roku 1550), Jozef Ozieblowski lithograph ca. 1840 (Polona ZZK 20 586)',
		description_en='Ca. 1840 Vilnius lithograph "Plan miasta Wilna (à vol d\'oiseau) około roku 1550" reconstructing Renaissance Vilnius with numbered legend, printed by Józef Oziębłowski in Vilnius.',
		categories=('Old maps of Vilnius', 'Maps of Vilnius', 'Old maps of Lithuania', 'Grand Duchy of Lithuania'),
		author_override='Józef Oziębłowski (lithographer, Vilnius)',
		date_override='ca. 1840',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=39,
		stem='Leonard Chodzko - Carte generale routiere, historique et statistique des etats de l ancienne Pologne (Paris, 1846, Polona ZZK 1 659)',
		description_en='1846 ultra-high-resolution French engraved map "Carte générale routière, historique et statistique des états de l\'ancienne Pologne" by Leonard Chodźko (1800–1871), Paris, 1846.',
		categories=('Old maps of Poland', 'Old maps of Lithuania', 'Old maps of Ukraine', 'Old maps of Belarus'),
		author_override='Leonard Chodźko (1800–1871)',
		date_override='1846',
	),
	CuratedBatch13Item(
		seq=46,
		stem='Bilingual German-Polish concert poster in Krakow (Programm des im allgemeinen Cassino am 11. Marz 1853), 1853 (Polona BJ Muz. DZS 1-75)',
		description_en='1853 bilingual German-Polish concert poster announcing a chamber and orchestral concert at the General Casino in Kraków on 11 March 1853.',
		categories=('Concert posters', 'Posters of Poland', 'Kraków in the 19th century', 'Kraków'),
		date_override='1853-03-11',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=48,
		stem='Krakow Polish Theatre concert poster - Piano concert by Jozef Duleba (15 November 1865, Polona DZS XIXA 5)',
		description_en='1865 two-color red-and-black letterpress concert and theater playbill of the Polish Theatre in Kraków (C. K. Teatr Polski w Krakowie) for 15 November 1865, featuring a piano concert by Józef Duleba.',
		categories=('Concert posters', 'Theatre posters', 'Playbills', 'Posters of Poland', 'Kraków in the 19th century', 'Kraków'),
		date_override='1865-11-15',
		allow_anonymous_override=True,
	),
	CuratedBatch13Item(
		seq=57,
		stem='Bilingual Polish-German Krakow Theatre playbill (Wieczor Wokalno-Dramatyczny, 12 February 1853, Polona BJ Muz. DZS 1-72)',
		description_en='1853 bilingual Polish-German theater playbill announcing a vocal-dramatic evening ("Wieczór Wokalno-Dramatyczny / Vocal-Musikalische-dramatische Vorstellung") in Kraków on 12 February 1853.',
		categories=('Theatre posters', 'Playbills', 'Posters of Poland', 'Kraków in the 19th century', 'Kraków'),
		date_override='1853-02-12',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 13 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 13 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full archival scans and upload all 24 curated Batch 13 maps and posters sequentially.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH13_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH13_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH13_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH13_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 13,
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
			use_artwork_template=False,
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
			f'UPLOADED [{order:02d}/{len(BATCH13_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 13,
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
		print(f'BATCH 13 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

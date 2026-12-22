'''Download full-resolution IIIF scans and upload Polona.pl Batch 21 (27 all-of-Polona landmarks of 16th-c. Renaissance printing from Venice, Basel, Rome, and Kraków + 17th-19th-c. maps of Bohemia, China, Egypt, India, Japan, Palestine, Russia, Spain, the Danube, and Switzerland up to 225 MP) to Wikimedia Commons.

Saves deterministic upload receipts to `batch21_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch21_world_maps_books/meta.json')
FULL_DIR = Path('downloads/batch21_full')
RECEIPTS_PATH = Path('batch21_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Henryk Walezy (król Polski ; 1551-1589)': 1589,
	'Herburt, Jan (post 1524-1577)': 1577,
	'Zwinger, Theodor (1533-1588) Autor': 1588,
	'Reszka, Stanisław (1544-1600) Autor': 1600,
	'Marulić, Marko': 1524,
	'Actuarius, Ioannes (12..-13..) Autor': 1340,
	'Swanston, George H': 1890,
	'Kiepert, Heinrich (1818-1899)': 1899,
	"Anville, Jean Baptiste Bourguignon d' (1697-1782). Autor": 1782,
	'Visscher, Nicolaes (1618-1679)': 1679,
	'Seutter, Matthäus (1678-1756)': 1756,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Mayer, Tobias (1723-1762)': 1762,
}


@dataclass(frozen=True)
class CuratedBatch21Item:
	'''Curated upload specification for one Polona Batch 21 Renaissance book or world map scan.'''

	seq: int  # 1-based seq in downloads/batch21_world_maps_books/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH21_ITEMS: tuple[CuratedBatch21Item, ...] = (
	CuratedBatch21Item(
		seq=1,
		stem='King Henry III of Poland and France - Royal Edict of Krakow (Edictum de bonis mensae regiae), 12 May 1574 (Polona SD XVI.F.104)',
		description_en=(
			'Renaissance royal edict issued in Kraków on 12 May 1574 by King Henry of Valois (Henry III of Poland '
			'and France, 1551–1589) concerning royal estates ("Edictum de bonis mensae regiae"), printed in Kraków '
			'by Mikołaj Szarfenberger.'
		),
		categories=('Henry III of Poland and France', '16th-century books'),
		author_override='Henry III of Poland and France (1551–1589)',
		date_override='1574-05-12',
	),
	CuratedBatch21Item(
		seq=3,
		stem='Confoederatio senatorum et nobilitatis (Krakow, Sandomierz, and Lublin after King Stephen Bathory), ca. 1590 print (Polona SD XVI.F.258)',
		description_en=(
			'Woodcut royal-eagle colophon page of "Confoederatio senatorum et nobilitatis palatinatuum Cracoviensis, '
			'Sandomiriensis et Lublinensis" following the death of King Stephen Báthory, printed in Kraków by '
			'Mikołaj Szarfenberger circa 1590.'
		),
		categories=('16th-century books',),
		author_override='Printed by Mikołaj Szarfenberger (Kraków)',
		date_override='circa 1590',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=5,
		stem='Jan Herburt - Chronica sive Historiae Polonicae Compendiosa Descriptio, Basel Oporinus 1571 title page (Polona 169 II Cim)',
		description_en=(
			'Sixteenth-century title page of Polish historian and jurist Jan Herburt\'s (1524–1577) Latin chronicle '
			'of Poland "Chronica sive Historiae Polonicae Compendiosa... Descriptio", printed in Basel by Ex Officina '
			'Oporiniana in 1571.'
		),
		categories=('Jan Herburt', '16th-century books', 'Title pages'),
		author_override='Jan Herburt (1524–1577)',
		date_override='1571',
	),
	CuratedBatch21Item(
		seq=7,
		stem='Johannes Pistorius - Artis Cabalisticae hoc est Reconditae Theologiae et Philosophiae Tomus I, Basel 1587 title page (Polona SD XVI.F.2392)',
		description_en=(
			'Title page of the landmark Renaissance Kabbalah anthology "Artis Cabalisticae: hoc est Reconditae '
			'Theologiae et Philosophiae Scriptorum Tomus I" edited by Johannes Pistorius, printed in Basel by '
			'Sebastian Henricpetri in April 1587.'
		),
		categories=('Kabbalah', '16th-century books', 'Title pages'),
		author_override='Edited by Johannes Pistorius (1546–1608); printed by Sebastian Henricpetri (Basel)',
		date_override='1587-04',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=9,
		stem='Stanislaw Reszka - Vita D. Stanislai Hosii Cardinalis (Biography of Cardinal Hosius), Rome 1587 title page (Polona SD XVI.O.199)',
		description_en=(
			'Sixteenth-century Roman biography of Polish Counter-Reformation Cardinal Stanisław Hozjusz (Hosius) '
			'written by Stanisław Reszka (1544–1600), printed in Rome by Giacomo Torneri, Zannetti & Ruffinelli in 1587.'
		),
		categories=('Stanisław Hozjusz', '16th-century books', 'Title pages'),
		author_override='Stanisław Reszka (1544–1600)',
		date_override='1587',
	),
	CuratedBatch21Item(
		seq=13,
		stem='Marko Marulic - Quinquaginta parabolae (Fifty Parables), Venice 1510 lifetime first edition title page (Polona Inc.3.I adl.)',
		description_en=(
			'Rare 1510 Venetian lifetime first-edition title page of "Quinquaginta parabolae" (Fifty Parables) by '
			'Croatian Renaissance humanist and "Father of Croatian Literature" Marko Marulić (1450–1524), printed in '
			'Venice by Laurentius de Rosis after 22 August 1510.'
		),
		categories=('Marko Marulić', '16th-century books', 'Title pages'),
		author_override='Marko Marulić (1450–1524)',
		date_override='1510',
	),
	CuratedBatch21Item(
		seq=14,
		stem='Johannes Zacharias Actuarius - De urinis libri septem, Venice Bernardinus Vitalis 1519 Renaissance medical edition (Polona SD XVI.Qu.2142)',
		description_en=(
			'Renaissance Latin medical title page of Byzantine court physician Johannes Zacharias Actuarius\'s '
			'(ca. 1275–ca. 1330) seven-book treatise "De urinis", printed in Venice by Bernardinus Vitalis on '
			'10 November 1519.'
		),
		categories=('16th-century books', 'Title pages'),
		author_override='Johannes Zacharias Actuarius (ca. 1275–ca. 1330)',
		date_override='1519-11-10',
	),
	CuratedBatch21Item(
		seq=17,
		stem='Johannes Janssonius - Bohemia in suas partes geographice distincta, Amsterdam 1630 map (Polona ZZK 9 164)',
		description_en=(
			'Ultra-high-resolution (163 MP) 17th-century Dutch baroque copperplate map of Bohemia ("Bohemia in suas '
			'partes geographice distincta"), engraved and published in Amsterdam by Johannes Janssonius in 1630.'
		),
		categories=('17th-century maps of Bohemia',),
		author_override='Johannes Janssonius (1588–1664)',
		date_override='1630',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=19,
		stem='Matthaus Merian - Bohemia copperplate map, Frankfurt am Main ca. 1650 (Polona ZZK 444)',
		description_en=(
			'Seventeenth-century engraved map of the Kingdom of Bohemia from "Topographia Bohemiae, Moraviae et '
			'Silesiae" by Matthäus Merian (1593–1650), published in Frankfurt am Main circa 1650.'
		),
		categories=('17th-century maps of Bohemia',),
		author_override='Matthäus Merian (1593–1650)',
		date_override='circa 1650',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=21,
		stem='Athanasius Kircher - Tabula Geodoborica Itinerum in Cataium (Jesuit overland routes across Asia to China), Amsterdam 1667 map (Polona ZZK 23 737)',
		description_en=(
			'Ultra-high-resolution (136 MP) 17th-century copperplate map from Athanasius Kircher\'s "China Illustrata" '
			'(Amsterdam, 1667) charting Jesuit overland expedition routes across Persia, India, Tibet, and China '
			'("Tabula Geodoborica Itinerum a variis in Cataium susceptorum").'
		),
		categories=('17th-century maps of China', 'Athanasius Kircher'),
		author_override='Athanasius Kircher (1602–1680)',
		date_override='1667',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=22,
		stem='China Proper (hand-colored early 19th-century British map of Qing China), Polona ZZK 22 986',
		description_en=(
			'Hand-colored early 19th-century British engraved map of the provinces of "China Proper" during the '
			'Qing dynasty, showing the Great Wall, Yangtze and Yellow Rivers, and coastal cities.'
		),
		categories=('19th-century maps of China',),
		author_override='Unknown early 19th-century British cartographer',
		date_override='early 19th century',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=23,
		stem='Charte von China nach Murdochischer Projection, Weimar Geographisches Institut 1804 hand-colored map (Polona ZZK 7 905)',
		description_en=(
			'Monumental 225-megapixel (16,224×13,845 px) hand-colored German map of China in Murdoch\'s conical '
			'projection ("Charte von China nach Murdochischer Projection"), published in Weimar by the Geographisches '
			'Institut in 1804.'
		),
		categories=('19th-century maps of China',),
		author_override='Verlag des Geographischen Instituts (Weimar)',
		date_override='1804',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=24,
		stem='George H. Swanston - China (with insets of Canton, Shanghai, and Amoy), Fullarton ca. 1854-1862 map (Polona ZZK 22 996)',
		description_en=(
			'Ultra-high-resolution (155 MP) mid-19th-century engraved map of China by George H. Swanston, published '
			'in Edinburgh, London, and Dublin by A. Fullarton & Co. (1854–1862), featuring detailed inset plans of '
			'Canton (Guangzhou), Shanghai, and Amoy (Xiamen).'
		),
		categories=('19th-century maps of China',),
		author_override='George H. Swanston (active 1850s–1860s)',
		date_override='1854–1862',
	),
	CuratedBatch21Item(
		seq=26,
		stem='Africa Antiqua et Aegyptus (Classical North Africa and Egypt), New York 1814 engraved map (Polona ZZK 9 943)',
		description_en=(
			'Early American classical-geography copperplate map "Africa Antiqua et Ægyptus" showing Roman North Africa, '
			'Cyrenaica, and the Nile Valley, published in New York by R. M\'Dermut & D. D. Arden in 1814.'
		),
		categories=('Old maps of Egypt',),
		author_override='Published by R. M\'Dermut & D. D. Arden (New York)',
		date_override='1814',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=27,
		stem='Heinrich Kiepert - Aegyptus (Ancient Egypt and Nile Valley), Berlin Dietrich Reimer ca. 1877 hand-colored map (Polona ZZK 18 412)',
		description_en=(
			'Hand-colored historical map of Ancient Egypt ("Karten zur alten Geschichte. 3, Ægypten") by German '
			'geographer Heinrich Kiepert (1818–1899), published in Berlin by Dietrich Reimer circa 1877.'
		),
		categories=('Old maps of Egypt', 'Heinrich Kiepert'),
		author_override='Heinrich Kiepert (1818–1899)',
		date_override='circa 1877',
	),
	CuratedBatch21Item(
		seq=30,
		stem='Jean-Baptiste Bourguignon d Anville - Atlas Antiquus Danvillianus, Nuremberg 1784 title page (Polona ZZK 0.67)',
		description_en=(
			'Eighteenth-century title page of "Atlas Antiquus Danvillianus" compiling twelve classical-world maps by '
			'Jean-Baptiste Bourguignon d\'Anville (1697–1782), published in Nuremberg by Christoph Weigel & Schneider in 1784.'
		),
		categories=('Jean-Baptiste Bourguignon d\'Anville', 'Title pages'),
		author_override='Jean-Baptiste Bourguignon d\'Anville (1697–1782)',
		date_override='1784',
	),
	CuratedBatch21Item(
		seq=31,
		stem='A Map of India showing the route of H.R.H. the Prince of Wales, 1875 engraved map (Polona ZZK 2 013)',
		description_en=(
			'Victorian engraved railway and travel map titled "A map of India: showing the route of H. R. H. the '
			'Prince of Wales" (the 1875–1876 Indian tour of the future King Edward VII), published in 1875.'
		),
		categories=('19th-century maps of India',),
		author_override='Unknown 19th-century British cartographer',
		date_override='1875',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=33,
		stem='Central and Western Honshu, Japan (Hondo), Paris Librairie Hachette 1877 engraved map (Polona ZZK 3 466)',
		description_en=(
			'Meiji-era French cartographic sheet depicting central and western Honshu (Kyoto, Osaka, and Seto Inland '
			'Sea region), published in Paris by Librairie Hachette et Cie in 1877.'
		),
		categories=('19th-century maps of Japan',),
		author_override='Librairie Hachette et Cie (Paris)',
		date_override='1877',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=34,
		stem='Southeastern Honshu and Tokyo Bay, Japan (Hondo), Paris Librairie Hachette 1877 engraved map (Polona ZZK 3 465)',
		description_en=(
			'Meiji-era French cartographic sheet depicting southeastern Honshu, Mount Fuji, Yokohama, and Tokyo Bay, '
			'published in Paris by Librairie Hachette et Cie in 1877.'
		),
		categories=('19th-century maps of Japan',),
		author_override='Librairie Hachette et Cie (Paris)',
		date_override='1877',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=35,
		stem='Administrative map of the Japanese Archipelago (Japonia), Paris Librairie Hachette 1877 engraved map (Polona ZZK 3 467)',
		description_en=(
			'Meiji-era French administrative overview map of the Japanese archipelago from Hokkaido to Kyushu with '
			'prefectural index table, published in Paris by Librairie Hachette et Cie in 1877.'
		),
		categories=('19th-century maps of Japan',),
		author_override='Librairie Hachette et Cie (Paris)',
		date_override='1877',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=37,
		stem='Palaestina (Historical map of Palestine with inset of Jerusalem), Bibliographisches Institut ca. 1850 (Polona ZZK 9 548)',
		description_en=(
			'Mid-19th-century German historical map of Palestine ("Palaestina") with an inset city plan of ancient '
			'Jerusalem, published by the Bibliographisches Institut in Hildburghausen circa 1850.'
		),
		categories=('19th-century maps of Palestine',),
		author_override='Bibliographisches Institut (Hildburghausen)',
		date_override='circa 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch21Item(
		seq=39,
		stem='Nicolaes Visscher - Moscoviae seu Russiae Magnae generalis tabula, Amsterdam 1677 hand-colored map (Polona ZZK 12 153)',
		description_en=(
			'Ultra-high-resolution (153 MP) hand-colored 17th-century Dutch map of Muscovy, Russia, Scandinavia, and '
			'the Polish-Lithuanian Commonwealth ("Moscoviae seu Russiae Magnae generalis tabula") by Nicolaes Visscher '
			'(1618–1679), published in Amsterdam in 1677.'
		),
		categories=('17th-century maps of Russia',),
		author_override='Nicolaes Visscher (1618–1679)',
		date_override='1677',
	),
	CuratedBatch21Item(
		seq=41,
		stem='Matthaus Seutter - Moscoviae seu Russiae Magnae generalis tabula, Augsburg pre-1756 hand-colored map (Polona ZZK 9 475)',
		description_en=(
			'Ultra-high-resolution (160 MP) hand-colored 18th-century copperplate map of the Russian Empire, Poland, '
			'and Scandinavia ("Moscoviae seu Russiae Magnae generalis tabula") by imperial geographer Matthäus Seutter '
			'(1678–1756), published in Augsburg before 1756.'
		),
		categories=('18th-century maps of Russia', 'Matthäus Seutter'),
		author_override='Matthäus Seutter (1678–1756)',
		date_override='before 1756',
	),
	CuratedBatch21Item(
		seq=46,
		stem='Nicolaes Visscher - Exactissima Tabula Danubii Fluvii Pars Superior (Upper Danube River), Amsterdam ca. 1679 hand-colored map (Polona ZZK 9 313)',
		description_en=(
			'Monumental 211-megapixel (15,726×13,419 px) hand-colored 17th-century map of the Upper Danube basin from '
			'its sources through Swabia, Bavaria, Switzerland, Austria, and Hungary to Bratislava ("Exactissima Tabula '
			'Danubii Fluvii Pars Superior") by Nicolaes Visscher (1618–1679), Amsterdam, circa 1679.'
		),
		categories=('17th-century maps of the Danube',),
		author_override='Nicolaes Visscher (1618–1679)',
		date_override='circa 1679',
	),
	CuratedBatch21Item(
		seq=47,
		stem='Johann Baptist Homann - Danubii Fluminis Pars Superior (Upper Danube, Bavaria, Austria, and Switzerland), Nuremberg ca. 1730 map (Polona ZZK 9 311)',
		description_en=(
			'Monumental 222-megapixel (15,870×13,966 px) hand-colored baroque map of the Upper Danube from Donaueschingen '
			'to Pressburg/Bratislava ("Danubii Fluminis Pars Superior") showing Swabia, Bavaria, Austria, Tyrol, and '
			'Switzerland, published in Nuremberg by Johann Baptist Homann\'s workshop circa 1730.'
		),
		categories=('18th-century maps of the Danube', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='circa 1730',
	),
	CuratedBatch21Item(
		seq=48,
		stem='Tobias Mayer - Helvetia Tredecim Statibus Liberis (Thirteen Cantons of Switzerland), Nuremberg Homann Heirs 1751 hand-colored map (Polona ZZK 2 824)',
		description_en=(
			'Ultra-high-resolution (147 MP) hand-colored Enlightenment map of the Old Swiss Confederacy ("Helvetia '
			'Tredecim Statibus Liberis, quos cantones vocant, composita") drafted by astronomer and cartographer '
			'Tobias Mayer (1723–1762) and published in Nuremberg by Homann Heirs in 1751.'
		),
		categories=('18th-century maps of Switzerland', 'Tobias Mayer'),
		author_override='Tobias Mayer (1723–1762)',
		date_override='1751',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 21 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 21 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 21 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH21_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH21_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH21_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=480)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH21_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 21,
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
			f'UPLOADED [{order:02d}/{len(BATCH21_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 21,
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
		print(f'BATCH 21 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

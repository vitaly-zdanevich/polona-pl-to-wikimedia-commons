'''Download full-resolution IIIF scans and upload Polona.pl Batch 7 (19 archival 1913-1930 Belarusian maps) to Wikimedia Commons.

Saves deterministic upload receipts to `batch7_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch7_maps_1906_1930/meta.json')
FULL_DIR = Path('downloads/batch7_full')
RECEIPTS_PATH = Path('batch7_receipts.json')


@dataclass(frozen=True)
class CuratedBatch7Item:
	'''Curated upload specification for one Polona Batch 7 1913-1930 Belarusian map.'''

	idx: int
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	author_override: str
	date_override: str
	anonymous_published_country: str


BATCH7_ITEMS: tuple[CuratedBatch7Item, ...] = (
	CuratedBatch7Item(
		idx=19,
		stem='WIG road map of Northeastern Poland and Western Belarus (Mapa drozni obszaru polnocno-wschodniego Polski), 1924 (Polona ZZK 24 250)',
		description_en='1924 multicolor road and communications map of Northeastern Poland / Western Belarus ("Mapa drożni obszaru północno-wschodniego Polski") covering Vilnius, Hrodna, Navahrudak, Baranavičy, Brest, and Pinsk; published by the Polish Military Geographical Institute (WIG), Warsaw, 1924.',
		description_be='Шматколерная дарожная карта паўночна-ўсходняй часткі II Рэчы Паспалітай / Заходняй Беларусі («Mapa drożni obszaru północno-wschodniego Polski»), якая ахоплівае Вільню, Гродна, Навагрудак, Баранавічы, Брэст і Пінск; выдадзена Ваенным геаграфічным інстытутам (WIG), Варшава, 1924 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny', '20th-century maps of Belarus', 'Old maps of Belarus', '1924 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1924',
		anonymous_published_country='PL',
	),
	CuratedBatch7Item(
		idx=24,
		stem='Homiel (Gomel), 1915 German General Staff color topographic map (Polona ZZK S-5 626 A)',
		description_en='1915 multicolor topographic map sheet "Gomel" (Homiel and surroundings, southeastern Belarus) published by the Cartographic Department of the Deputy General Staff of the German Army, Berlin, 1915.',
		description_be='Шматколерная тапаграфічная карта «Gomel» (Гомель і ваколіцы, паўднёва-ўсходняя Беларусь) 1915 года, выдадзеная Картаграфічным аддзелам Генеральнага штаба Германіі, Берлін.',
		categories=('Maps of Gomel', 'Maps of Gomel Region', 'Gomel', '20th-century maps of Belarus', 'Old maps of Belarus', '1915 maps'),
		author_override='Kartographische Abteilung des Stellvertretenden Generalstabes der Armee',
		date_override='1915',
		anonymous_published_country='EU',
	),
	CuratedBatch7Item(
		idx=26,
		stem='WIG 1-300000 operational map - Babrujsk (Bobrujsk), 1929 (Polona ZZK S-1 077 A)',
		description_en='High-resolution archival scan of the 1929 Polish Military Geographical Institute (WIG) 1:300,000 operational map sheet "Bobrujsk" (Babrujsk and surroundings, Mahilioŭ Region, Belarus).',
		description_be='Архіўны скан высокага разрознення аператыўнай карты Польскага ваеннага геаграфічнага інстытута (WIG) маштабу 1:300 000, аркуш «Bobrujsk» (Бабруйск і ваколіцы, Магілёўская вобласць, Беларусь), 1929 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny (1:300 000 scale)', 'Maps of Babrujsk', 'Babrujsk', '20th-century maps of Belarus', '1929 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1929',
		anonymous_published_country='PL',
	),
	CuratedBatch7Item(
		idx=18,
		stem='Baranavicy (S 29 Baranowitschi), 1917 German General Staff topographic map (Polona ZZK S-12 635 A)',
		description_en='1917 World War I topographic map sheet "S 29. Baranowitschi (Baranowicze)" (Baranavičy and surroundings, Brest Region, Belarus) published by the Cartographic Department of the Deputy General Staff of the German Army, Berlin, 1917.',
		description_be='Тапаграфічная карта часоў Першай сусветнай вайны «S 29. Baranowitschi (Baranowicze)» (Баранавічы і ваколіцы, Брэсцкая вобласць, Беларусь) 1917 года, Картаграфічны аддзел Генеральнага штаба Германіі, Берлін.',
		categories=('Maps of Baranavičy', 'Baranavičy', '20th-century maps of Belarus', 'Old maps of Belarus', '1917 maps'),
		author_override='Kartographische Abteilung des Stellvertretenden Generalstabes der Armee',
		date_override='1917',
		anonymous_published_country='EU',
	),
	CuratedBatch7Item(
		idx=21,
		stem='WIG 1-100000 tactical map - Niasviz (Nieswiez Pas 36 Slup 43), 1930 (Polona ZZK S-4 473 A)',
		description_en='1930 Polish Military Geographical Institute (WIG) 1:100,000 tactical map sheet "Nieśwież" (Pas 36, Słup 43 — Niasviž and surroundings, Minsk Region, Belarus).',
		description_be='Тактычная карта Польскага ваеннага геаграфічнага інстытута (WIG) маштабу 1:100 000, аркуш «Nieśwież» (Pas 36 Słup 43 — Нясвіж і ваколіцы, Мінская вобласць, Беларусь), 1930 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny (1:100 000 scale)', 'Niasviž', '20th-century maps of Belarus', '1930 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1930',
		anonymous_published_country='PL',
	),
	CuratedBatch7Item(
		idx=16,
		stem='Special map of European Russia - Sheet 15 Minsk (Spec. karta Evropejskoj Rossii), pre-1918 (Polona ZZK S-22 337)',
		description_en='Pre-1918 large-format Imperial Russian General Staff topographic map "Special Map of European Russia, Sheet 15: Minsk" (Minsk and central Belarus), Military Topographical Department of the General Staff, Petrograd.',
		description_be='Вялікафарматная тапаграфічная карта «Спецыяльная карта Еўрапейскай Расіі, аркуш 15: Мінск» (Мінск і цэнтральная Беларусь), Ваенна-тапаграфічны аддзел Галоўнага штаба, Петраград, да 1918 года.',
		categories=('Old maps of Minsk', '20th-century maps of Belarus', 'Old maps of Belarus', '1918 maps'),
		author_override='Military Topographical Department of the General Staff (Военно-топографический отдел Главного штаба)',
		date_override='before 1918',
		anonymous_published_country='RU',
	),
	CuratedBatch7Item(
		idx=28,
		stem='Kobryn (P33 Kobryn), 1914 Prussian General Staff topographic map (Polona ZZK S-28 796 A)',
		description_en='1914 topographic map sheet "P33. Kobryń" (Kobryn and surroundings, Brest Region, Belarus) published by the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin, 1914.',
		description_be='Тапаграфічная карта «P33. Kobryń» (Кобрын і ваколіцы, Брэсцкая вобласць, Беларусь) 1914 года, Каралеўская пруская земская здымка, Берлін.',
		categories=('Maps of Kobryn', 'Kobryn', 'Preußische Landesaufnahme', '20th-century maps of Belarus', 'Old maps of Belarus', '1914 maps'),
		author_override='Königliche Preußische Landesaufnahme',
		date_override='1914',
		anonymous_published_country='EU',
	),
	CuratedBatch7Item(
		idx=30,
		stem='Drahicyn and Kobryn County (Q33 Drohiczyn, Kreis Kobryn), 1915 Prussian General Staff topographic map (Polona ZZK S-12 652 A)',
		description_en='1915 topographic map sheet "Q33. Drohiczyn, Kreis Kobryń" (Drahičyn and eastern Kobryn County, Brest Region, Belarus) published by the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin, 1915.',
		description_be='Тапаграфічная карта «Q33. Drohiczyn, Kreis Kobryń» (Драгічын і Кобрынскі павет, Брэсцкая вобласць, Беларусь) 1915 года, Каралеўская пруская земская здымка, Берлін.',
		categories=('Drahičyn', 'Maps of Kobryn', 'Preußische Landesaufnahme', '20th-century maps of Belarus', 'Old maps of Belarus', '1915 maps'),
		author_override='Königliche Preußische Landesaufnahme',
		date_override='1915',
		anonymous_published_country='EU',
	),
	CuratedBatch7Item(
		idx=32,
		stem='Kobryn (J 3 Kobrin), 1920 Polish Military Geographical Institute map (Polona ZZK S-3 147 A)',
		description_en='1920 Polish Military Geographical Institute (Instytut Wojskowo-Geograficzny) topographic map sheet "J 3. Kobrin" (Kobryn and surroundings, Brest Region, Belarus), Warsaw, 1920.',
		description_be='Тапаграфічная карта Польскага ваенна-геаграфічнага інстытута 1920 года, аркуш «J 3. Kobrin» (Кобрын і ваколіцы, Брэсцкая вобласць, Беларусь), Варшава.',
		categories=('Maps by Wojskowy Instytut Geograficzny', 'Maps of Kobryn', 'Kobryn', '20th-century maps of Belarus', '1920 maps'),
		author_override='Instytut Wojskowo-Geograficzny (WIG)',
		date_override='1920',
		anonymous_published_country='PL',
	),
	CuratedBatch7Item(
		idx=33,
		stem='Kobryn (Kobrin Zone D Kol. XXXI), 1916 Austro-Hungarian k.u.k. topographic map (Polona ZZK S-5 789 A)',
		description_en='1916 Austro-Hungarian Imperial and Royal Military Geographical Institute (k.u.k. Militärgeographisches Institut, Vienna) topographic map sheet "Kobrin, Zone D. Kol. XXXI" (Kobryn, Brest Region, Belarus).',
		description_be='Аўстра-венгерская тапаграфічная карта «Kobrin, Zone D. Kol. XXXI» (Кобрын, Брэсцкая вобласць, Беларусь) 1916 года, Імператарскі і каралеўскі ваенна-геаграфічны інстытут, Вена.',
		categories=('Maps of Kobryn', 'Kobryn', '20th-century maps of Belarus', 'Old maps of Belarus', '1916 maps'),
		author_override='k.u.k. Militärgeographisches Institut (Vienna)',
		date_override='1916',
		anonymous_published_country='EU',
	),
	CuratedBatch7Item(
		idx=35,
		stem='WIG 1-100000 tactical map - Vaukavysk (Wolkowysk A 36 B 39), 1926 (Polona ZZK S-28 834 A)',
		description_en='1926 Polish Military Geographical Institute (WIG) 1:100,000 tactical map sheet "Wołkowysk" (A 36 B 39 — Vaŭkavysk and surroundings, Hrodna Region, Belarus), Warsaw, 1926.',
		description_be='Тактычная карта Польскага ваеннага геаграфічнага інстытута (WIG) маштабу 1:100 000, аркуш «Wołkowysk» (A 36 B 39 — Ваўкавыск і ваколіцы, Гродзенская вобласць, Беларусь), Варшава, 1926 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny (1:100 000 scale)', 'Maps of Vaŭkavysk', 'Vaŭkavysk', '20th-century maps of Belarus', '1926 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1926',
		anonymous_published_country='PL',
	),
	CuratedBatch7Item(
		idx=39,
		stem='Vaukavysk (P 29 Wolkowysk), 1915 Prussian General Staff topographic map (Polona ZZK S-31 474 A)',
		description_en='1915 multicolor topographic map sheet "P 29. Wolkowyßsk" (Vaŭkavysk and surroundings, Hrodna Region, Belarus) published by the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin, 1915.',
		description_be='Шматколерная тапаграфічная карта «P 29. Wolkowyßsk» (Ваўкавыск і ваколіцы, Гродзенская вобласць, Беларусь) 1915 года, Каралеўская пруская земская здымка, Берлін.',
		categories=('Maps of Vaŭkavysk', 'Vaŭkavysk', 'Preußische Landesaufnahme', '20th-century maps of Belarus', 'Old maps of Belarus', '1915 maps'),
		author_override='Königliche Preußische Landesaufnahme',
		date_override='1915',
		anonymous_published_country='EU',
	),
	CuratedBatch7Item(
		idx=42,
		stem='WIG 1-100000 tactical map - Braslau (Braslaw IX-22, A 26 B 44), 1922 (Polona ZZK S-2 646 A)',
		description_en='1922 Polish Military Geographical Institute (WIG) 1:100,000 tactical map sheet "Brasław" (IX-22, A 26 B 44 — Brasłaŭ and the Brasłaŭ Lakes, Viciebsk Region, Belarus), Warsaw, 1922.',
		description_be='Тактычная карта Польскага ваеннага геаграфічнага інстытута (WIG) маштабу 1:100 000, аркуш «Brasław» (IX-22, A 26 B 44 — Браслаў і Браслаўскія азёры, Віцебская вобласць, Беларусь), Варшава, 1922 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny (1:100 000 scale)', 'Braslaŭ', '20th-century maps of Belarus', '1922 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1922',
		anonymous_published_country='PL',
	),
	CuratedBatch7Item(
		idx=43,
		stem='Maladziecna (Molodetschno), 1916 German General Staff color topographic map (Polona ZZK S-5 481)',
		description_en='1916 multicolor topographic map sheet "Molodetschno" (Maładziečna and surroundings, Minsk Region, Belarus) published by the Cartographic Department of the Deputy General Staff of the German Army, Berlin, 1916.',
		description_be='Шматколерная тапаграфічная карта «Molodetschno» (Маладзечна і ваколіцы, Мінская вобласць, Беларусь) 1916 года, Картаграфічны аддзел Генеральнага штаба Германіі, Берлін.',
		categories=('Maps of Maladziečna', 'Maladziečna', '20th-century maps of Belarus', 'Old maps of Belarus', '1916 maps'),
		author_override='Kartographische Abteilung des Stellvertretenden Generalstabes der Armee',
		date_override='1916',
		anonymous_published_country='EU',
	),
	CuratedBatch7Item(
		idx=9,
		stem='Three-verst topographic map XIV-22 - Asmiany, Svencionys and Viliejka Uyezds (Vilna Governorate), 1916 (Polona ZZK S-7 287 A)',
		description_en='1916 Imperial Russian General Staff three-verst topographic map sheet XIV-22 covering Ašmiany, Švenčionys, and Viliejka Uyezds of Vilna Governorate (northwestern Belarus), Petrograd, 1916.',
		description_be='Трохвёрстная тапаграфічная карта Галоўнага штаба Расійскай імперыі, аркуш XIV-22 (Ашмянскі, Свянцянскі і Вілейскі паветы Віленскай губерні, паўночна-заходняя Беларусь), Петраград, 1916 год.',
		categories=('Ašmiany', 'Viliejka', '20th-century maps of Belarus', 'Old maps of Belarus', '1916 maps'),
		author_override='Military Topographical Department of the General Staff (Военно-топографический отдел Главного штаба)',
		date_override='1916',
		anonymous_published_country='RU',
	),
	CuratedBatch7Item(
		idx=10,
		stem='Three-verst topographic map XIV-23 - Viliejka and Barysau Uyezds (Vilna and Minsk Governorates), 1916 (Polona ZZK S-7 288 A)',
		description_en='1916 Imperial Russian General Staff three-verst topographic map sheet XIV-23 covering Viliejka and Barysaŭ Uyezds of Vilna and Minsk Governorates (Belarus), Petrograd, 1916.',
		description_be='Трохвёрстная тапаграфічная карта Галоўнага штаба Расійскай імперыі, аркуш XIV-23 (Вілейскі і Барысаўскі паветы Віленскай і Мінскай губерняў, Беларусь), Петраград, 1916 год.',
		categories=('Viliejka', 'Maps of Barysaŭ', '20th-century maps of Belarus', 'Old maps of Belarus', '1916 maps'),
		author_override='Military Topographical Department of the General Staff (Военно-топографический отдел Главного штаба)',
		date_override='1916',
		anonymous_published_country='RU',
	),
	CuratedBatch7Item(
		idx=11,
		stem='Three-verst topographic map XX-18 - Slonim and Vaukavysk Uyezds (Grodno Governorate), 1913 (Polona ZZK S-7 348 A)',
		description_en='1913 Imperial Russian General Staff three-verst topographic map sheet XX-18 covering Słonim and Vaŭkavysk Uyezds of Grodno Governorate (western Belarus), Petrograd, 1913.',
		description_be='Трохвёрстная тапаграфічная карта Галоўнага штаба Расійскай імперыі, аркуш XX-18 (Слонімскі і Ваўкавыскі паветы Гродзенскай губерні, заходняя Беларусь), 1913 год.',
		categories=('Maps of Slonim', 'Maps of Vaŭkavysk', '20th-century maps of Belarus', 'Old maps of Belarus', '1913 maps'),
		author_override='Military Topographical Department of the General Staff (Военно-топографический отдел Главного штаба)',
		date_override='1913',
		anonymous_published_country='RU',
	),
	CuratedBatch7Item(
		idx=12,
		stem='Three-verst topographic map XVIII-18 - Slonim and Lida Uyezds (Grodno and Vilna Governorates), 1915 (Polona ZZK S-7 327 A)',
		description_en='1915 Imperial Russian General Staff three-verst topographic map sheet XVIII-18 covering Słonim and Lida Uyezds of Grodno and Vilna Governorates (western Belarus), Petrograd, 1915.',
		description_be='Трохвёрстная тапаграфічная карта Галоўнага штаба Расійскай імперыі, аркуш XVIII-18 (Слонімскі і Лідскі паветы Гродзенскай і Віленскай губерняў, заходняя Беларусь), Петраград, 1915 год.',
		categories=('Maps of Slonim', 'Maps of Lida', 'Lida', '20th-century maps of Belarus', 'Old maps of Belarus', '1915 maps'),
		author_override='Military Topographical Department of the General Staff (Военно-топографический отдел Главного штаба)',
		date_override='1915',
		anonymous_published_country='RU',
	),
	CuratedBatch7Item(
		idx=15,
		stem='Three-verst topographic map XVI-15 - Hrodna Uyezd (Grodno, Suwalki and Vilna Governorates), 1916 (Polona ZZK S-7 311 A)',
		description_en='1916 Imperial Russian General Staff three-verst topographic map sheet XVI-15 covering Hrodna (Grodno), Trakai, Augustów, and Sejny Uyezds (northwestern Belarus borderlands), Petrograd, 1916.',
		description_be='Трохвёрстная тапаграфічная карта Галоўнага штаба Расійскай імперыі, аркуш XVI-15 (Гродзенскі, Троцкі, Аўгустоўскі і Сейненскі паветы), Петраград, 1916 год.',
		categories=('Old maps of Hrodna', '20th-century maps of Belarus', 'Old maps of Belarus', '1916 maps'),
		author_override='Military Topographical Department of the General Staff (Военно-топографический отдел Главного штаба)',
		date_override='1916',
		anonymous_published_country='RU',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 7 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 7 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
	'''Download full archival scans and upload all 19 curated Batch 7 maps sequentially.'''
	meta = json.loads(META_PATH.read_text(encoding='utf-8'))
	by_idx = {int(row['idx']): row for row in meta}
	client = PolonaClient(timeout=30)
	FULL_DIR.mkdir(parents=True, exist_ok=True)

	receipts = load_receipts()
	done_oids = {str(r['object_id']) for r in receipts if r.get('status') in ('uploaded', 'skipped_sha1')}

	for order_num, spec in enumerate(BATCH7_ITEMS, 1):
		raw_row = by_idx[spec.idx]
		rec = parse_search_hit(raw_row['raw_search_hit'], raw_row['raw_object_json'])
		if rec.object_id in done_oids:
			print(f'SKIP already processed [{order_num:02d}/{len(BATCH7_ITEMS)}] {rec.object_id}', flush=True)
			continue

		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			anonymous_published_country=spec.anonymous_published_country,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order_num:02d}] ({rec.title}): {decision.reason}')

		tile0 = rec.tiles[0]
		local_path = FULL_DIR / f'{order_num:02d}_map_{spec.idx:02d}_{rec.object_id[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10000:
			raw_bytes = local_path.read_bytes()
			sha1_hex = hashlib.sha1(raw_bytes).hexdigest()
			sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.time()
			raw_bytes, sha1_hex, sha256_hex = client.download_image(tile0.image_url('max'), local_path, timeout=240)
			print(
				f'DOWNLOADED [{order_num:02d}/{len(BATCH7_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {time.time() - t0:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			w, h = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1_hex)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order_num:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'idx': spec.idx,
				'object_id': rec.object_id,
				'old_id': rec.old_id,
				'status': 'skipped_sha1',
				'existing_titles': dup_sha1,
				'sha1': sha1_hex,
			})
			save_receipts(receipts)
			continue

		target_filename = commons_ops.sanitize_commons_filename(spec.stem, '.jpg')
		wikitext = commons_ops.build_commons_wikitext(
			rec,
			decision,
			description_en=spec.description_en,
			description_be=spec.description_be,
			categories=spec.categories,
			page_index=0,
			use_artwork_template=False,
			author_override=spec.author_override,
			date_override=spec.date_override,
		)
		summary = (
			f'Upload archival public-domain scan from Polona.pl ({w}×{h} px, {rec.call_number or rec.object_id}): '
			f'{rec.title}'
		)

		t_up = time.time()
		uploaded = commons_ops.upload_to_commons(local_path, target_filename, wikitext, summary)
		print(
			f'UPLOADED [{order_num:02d}/{len(BATCH7_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) '
			f'in {time.time() - t_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'idx': spec.idx,
			'object_id': rec.object_id,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.item_url,
			'commons_title': uploaded['title'],
			'commons_url': uploaded['url'],
			'sha1': uploaded['sha1'],
			'sha256': sha256_hex,
			'width': uploaded['width'],
			'height': uploaded['height'],
			'bytes': uploaded['size'],
			'license': decision.license_wikitext,
			'status': 'uploaded',
		})
		save_receipts(receipts)
		time.sleep(2.0)

	uploaded_count = len([r for r in receipts if r.get('status') == 'uploaded'])
	print(f'BATCH 7 COMPLETE: {uploaded_count} uploaded', flush=True)


if __name__ == '__main__':
	main()

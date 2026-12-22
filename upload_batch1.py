'''Download full-resolution IIIF scans and upload Polona.pl Batch 1 (Belarusian historical prints & maps) to Wikimedia Commons.

Saves deterministic upload receipts to `batch1_receipts.json` and skips any item
already uploaded or whose exact archival SHA-1 already exists on Commons.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

from PIL import Image

import commons_ops
from polona_client import PolonaClient, parse_search_hit
import rights


Image.MAX_IMAGE_PIXELS = None
META_PATH = Path('downloads/batch1_belarus_visual/meta.json')
FULL_DIR = Path('downloads/batch1_belarus_visual/full')
RECEIPTS_PATH = Path('batch1_receipts.json')


@dataclass(frozen=True)
class CuratedItem:
	'''Curated upload specification for one Polona Batch 1 item.'''

	idx: int
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	author_death_years: dict[str, int] | None = None
	allow_anonymous_override: bool = False
	anonymous_published_country: str = ''
	use_artwork_template: bool = False


BATCH1_ITEMS: tuple[CuratedItem, ...] = (
	CuratedItem(
		idx=1,
		stem='Old wooden granary (lamus) near Sapockin, 1878 (Polona G.4809-I)',
		description_en='Woodcut engraving of an old wooden granary (lamus) near Sapockin (Hrodna Region, Belarus), after a drawing by Franciszek Tegazzo; published in Tygodnik Illustrowany, 1878, no. 150, p. 304.',
		description_be='Дрэварыт старога драўлянага лямуса каля Сапоцкіна (Гродзенскі раён, Беларусь) паводле малюнка Францішка Тэгаца; апублікавана ў часопісе «Tygodnik Illustrowany», 1878, № 150, с. 304.',
		categories=('Sapockin', 'Hrodna District', 'Granaries in Belarus', 'Tygodnik Illustrowany', 'Franciszek Tegazzo', '1878 engravings'),
		author_override='Unknown engraver, after {{Creator:Franciszek Tegazzo}}',
		date_override='1878',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=2,
		stem='Niasviz Castle, 1882 woodcut by Pawel Boczkowski after Heliodor Guminski (Polona G 5043-II)',
		description_en='Woodcut engraving of Niasviž Castle (Belarus) by Paweł Boczkowski (1855–1905) after a drawing by Heliodor Władysław Gumiński (1822–1898), 1882.',
		description_be='Дрэварыт Нясвіжскага замка (Беларусь) працы Паўла Бачкоўскага (1855–1905) паводле малюнка Геліядора Уладзіслава Гумінскага (1822–1898), 1882 год.',
		categories=('Niasviž Castle Complex', 'Historical images of Niaśviž', 'Paweł Boczkowski', '1882 engravings'),
		author_override='Paweł Boczkowski (1855–1905), after Heliodor Władysław Gumiński (1822–1898)',
		date_override='1882',
		author_death_years={'Boczkowski, Paweł (fl. ca 1875-1905)': 1905},
		use_artwork_template=True,
	),
	CuratedItem(
		idx=3,
		stem='Lithuanian and Belarusian children (Litwin i Bialorusin) by Antoni Kamienski, 1912 (Polona G.7794-I)',
		description_en='Lithograph "Lithuanian and Belarusian" (Litwin i Białorusin) depicting peasant children, by Antoni Kamieński (1860–1933); from the album "Szkice z Puszczy Białowieskiej...", Warsaw, 1912.',
		description_be='Літаграфія «Ліцвін і беларус» (Litwin i Białorusin) працы Антонія Каменскага (1860–1933); з альбома «Szkice z Puszczy Białowieskiej...», Варшава, 1912 год.',
		categories=('Antoni Kamieński', 'Belarusians', 'Lithuanians', '1912 lithographs'),
		author_override='{{Creator:Antoni Kamieński}}',
		date_override='1912',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=5,
		stem='Former Town Hall in Mahiliou (Byly ratusz w Mohylewie), 19th-century engraving (Polona G.5030-I)',
		description_en='19th-century periodical woodcut engraving depicting the former Town Hall of Mahilioŭ (Mogilev, Belarus).',
		description_be='Дрэварыт XIX стагоддзя з часопіса з выявай былой ратушы ў Магілёве (Беларусь).',
		categories=('City Hall in Mahilioŭ', 'Mogilev'),
		date_override='1850–1900',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=6,
		stem='Album Widokow Historycznych Polski title sheet with Varacevicy manor by Napoleon Orda and Alojzy Misierowicz (Polona G.5304-II)',
		description_en='Title sheet of "Album Widoków Historycznych Polski" with a lithograph vignette of the Varacevičy (Worocewicze) manor (Belarus) by Alojzy Misierowicz (1825–1905) after a drawing from nature by Napoleon Orda (1807–1883), printed by Maksymilian Fajans, Warsaw, 1873–1883.',
		description_be='Тытульны аркуш «Альбома гістарычных краявідаў Польшчы» з літаграфічнай віньеткай сядзібы ў Варацэвічах (Беларусь) працы Алаіза Місяровіча (1825–1905) паводле малюнка з натуры Напалеона Орды (1807–1883), Варшава, 1873–1883.',
		categories=('Napoleon Orda', 'Alojzy Misierowicz', 'Varacevičy'),
		author_override='{{Creator:Alojzy Misierowicz}}, after {{Creator:Napoleon Orda}}',
		date_override='1873–1883',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=7,
		stem='Susa Fortress (Svssa Arx, 1579), 1837 lithograph after Stanislaw Pacholowiecki (Polona ZZK 5 087)',
		description_en='1837 lithograph copy by Jean François Davignon of "Svssa Arx" — the 1579 Livonian War fortress of Suša (Belarus) originally drawn by Stanisław Pachołowiecki and engraved in Rome in 1580 by Giovanni Battista de Cavalieri; published by the Imperial Academy of Sciences, Saint Petersburg, 1837.',
		description_be='Літаграфічная копія 1837 года працы Жана Франсуа Давіньёна «Svssa Arx» — план крэпасці Суша часоў Лівонскай вайны (1579, Беларусь) паводле арыгінала Станіслава Пахалавецкага і гравюры Джавані Батысты дэ Кавальеры (Рым, 1580); выдадзена Імператарскай акадэміяй навук, Санкт-Пецярбург, 1837.',
		categories=('Stanisław Pachołowiecki', 'Siege of Polotsk (1579)', 'Suša', '1837 prints'),
		author_override='Jean François Davignon (fl. 1807–1850), after Stanisław Pachołowiecki (fl. 1582) and Giovanni Battista de Cavalieri (ca. 1525–1601)',
		date_override='1837 (original 1579/1580)',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=8,
		stem='Sokal Fortress (Socolvm Arx, 1579), 1837 lithograph after Stanislaw Pacholowiecki (Polona ZZK 5 088)',
		description_en='1837 lithograph copy by Jean François Davignon of "Socolvm Arx" — the 1579 Livonian War fortress of Sokał (Sakališča, Belarus) originally drawn by Stanisław Pachołowiecki and engraved in Rome in 1580 by Giovanni Battista de Cavalieri; published by the Imperial Academy of Sciences, Saint Petersburg, 1837.',
		description_be='Літаграфічная копія 1837 года працы Жана Франсуа Давіньёна «Socolvm Arx» — план крэпасці Сокал (Сакалішча, Беларусь) часоў Лівонскай вайны (1579) паводле арыгінала Станіслава Пахалавецкага і гравюры Джавані Батысты дэ Кавальеры (Рым, 1580); Санкт-Пецярбург, 1837.',
		categories=('Stanisław Pachołowiecki', 'Siege of Polotsk (1579)', '1837 prints'),
		author_override='Jean François Davignon (fl. 1807–1850), after Stanisław Pachołowiecki (fl. 1582) and Giovanni Battista de Cavalieri (ca. 1525–1601)',
		date_override='1837 (original 1579/1580)',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=9,
		stem='Landscape from Duboje (Pejzaz z Duboi) by Jozef Pankiewicz, 1899 etching (Polona G.50877-II)',
		description_en='Signed 1899 etching depicting a landscape in Duboje (Pinsk District, Brest Region, Belarus) by Polish painter and printmaker Józef Pankiewicz (1866–1940).',
		description_be='Падпісаны афорт 1899 года з выявай пейзажа ў Дубоі (Пінскі раён, Брэсцкая вобласць, Беларусь) працы польскага мастака і графіка Юзафа Панкевіча (1866–1940).',
		categories=('Józef Pankiewicz', 'Pinsk District', '1899 etchings'),
		author_override='{{Creator:Józef Pankiewicz}}',
		date_override='1899',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=10,
		stem='Historical city seal of Mahiliou (SIGILLVM CIVITATIS MOHILOVIENSIS), pre-1900 engraving (Polona G.57673-I)',
		description_en='Pre-1900 engraving depicting the historical city seal of Mahilioŭ (Mogilev, Belarus) with the Latin legend "SIGILLVM CIVITATIS MOHILOVIENSIS".',
		description_be='Гравюра (да 1900 года) з выявай гістарычнай гарадской пячаткі Магілёва (Беларусь) з лацінскім надпісам «SIGILLVM CIVITATIS MOHILOVIENSIS».',
		categories=('Coats of arms of Mahilioŭ', 'Seals of Belarus', 'Mogilev'),
		date_override='before 1900',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=11,
		stem='Basilian Church in Bycien (Kosciol ks. Bazylianow w Byteniu), 1862 woodcut after Bronislaw Podbielski (Polona G.4759-I)',
		description_en='Woodcut engraving of the Basilian monastery church in Bycień (Ivacevičy District, Brest Region, Belarus) after a drawing on wood by Bronisław Podbielski (1839–1890); published in Tygodnik Illustrowany, 1862, no. 122, p. 40.',
		description_be='Дрэварыт базыльянскай царквы ў Быцені (Івацэвіцкі раён, Брэсцкая вобласць, Беларусь) паводле малюнка на дрэве Браніслава Падбельскага (1839–1890); апублікавана ў «Tygodnik Illustrowany», 1862, № 122, с. 40.',
		categories=('Bycień', 'Historical images of Bycień', 'Ivacevičy District', 'Bronisław Podbielski', 'Tygodnik Illustrowany', '1862 engravings'),
		author_override='Unknown engraver, after {{Creator:Bronisław Podbielski}}',
		date_override='1862',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=12,
		stem='Ruins of Mir Castle (Zwaliska zamku w Mirze) by Kazimierz Pomianowski, ca. 1875-1890 (Polona G.27774-I)',
		description_en='Woodcut engraving of the ruins of Mir Castle (Belarus) by Kazimierz Pomianowski (active ca. 1875–1896), originally published in the Warsaw illustrated press (Kłosy or Tygodnik Illustrowany), ca. 1875–1890.',
		description_be='Дрэварыт руінаў Мірскага замка (Беларусь) працы Казіміра Памяноўскага (дзейны каля 1875–1896), першапачаткова апублікаваны ў варшаўскіх ілюстраваных часопісах («Kłosy» або «Tygodnik Illustrowany»), каля 1875–1890.',
		categories=('Mir Castle Complex', 'Historical images of Mir', 'Kazimierz Pomianowski'),
		author_override='Kazimierz Pomianowski (fl. ca. 1875–1896)',
		date_override='ca. 1875–1890',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedItem(
		idx=13,
		stem='Turoula Fortress (Tvrovlia Arx, 1579), 1837 lithograph after Stanislaw Pacholowiecki (Polona ZZK 5 083)',
		description_en='1837 lithograph copy by Jean François Davignon of "Tvrovlia Arx" — the 1579 Livonian War fortress of Turoŭla (Belarus) originally drawn by Stanisław Pachołowiecki and engraved in Rome in 1580 by Giovanni Battista de Cavalieri; published by the Imperial Academy of Sciences, Saint Petersburg, 1837.',
		description_be='Літаграфічная копія 1837 года працы Жана Франсуа Давіньёна «Tvrovlia Arx» — план крэпасці Туроўля (Беларусь) часоў Лівонскай вайны (1579) паводле арыгінала Станіслава Пахалавецкага і гравюры Джавані Батысты дэ Кавальеры (Рым, 1580); Санкт-Пецярбург, 1837.',
		categories=('Stanisław Pachołowiecki', 'Siege of Polotsk (1579)', 'Turoŭlia', '1837 prints'),
		author_override='Jean François Davignon (fl. 1807–1850), after Stanisław Pachołowiecki (fl. 1582) and Giovanni Battista de Cavalieri (ca. 1525–1601)',
		date_override='1837 (original 1579/1580)',
		use_artwork_template=True,
	),
	CuratedItem(
		idx=20,
		stem='Minsk (North N 35), British General Staff Ordnance Survey map, 1915 (Polona ZZK S-7 200)',
		description_en='1915 color lithographed topographic map "Minsk (North N 35)" published by the Geographical Section, General Staff (Ordnance Survey), London, 1915.',
		description_be='Каляровая літаграфічная тапаграфічная карта «Minsk (North N 35)» 1915 года, выдадзеная Геаграфічным аддзелам Генеральнага штаба Вялікабрытаніі (Ordnance Survey), Лондан.',
		categories=('Old maps of Minsk', 'Maps of Minsk', '20th-century maps of Belarus', '1915 maps'),
		author_override='Geographical Section, General Staff (Ordnance Survey)',
		date_override='1915',
		anonymous_published_country='EU',
	),
	CuratedItem(
		idx=25,
		stem='WIG 1-300000 operational map - Viliejka (Wilejka), 1924 (Polona ZZK S-1 179 A)',
		description_en='High-resolution archival scan of the 1924 Polish Military Geographical Institute (WIG) 1:300,000 operational map sheet "Wilejka" (Viliejka and surroundings, Belarus).',
		description_be='Архіўны скан высокага разрознення аператыўнай карты Польскага ваеннага геаграфічнага інстытута (WIG) маштабу 1:300 000, аркуш «Wilejka» (Вілейка і ваколіцы, Беларусь), 1924 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny (1:300 000 scale)', 'Viliejka', '20th-century maps of Belarus', '1924 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1924',
		anonymous_published_country='PL',
	),
	CuratedItem(
		idx=26,
		stem='WIG 1-300000 operational map - Minsk, 1929 (Polona ZZK S-20 835 A)',
		description_en='High-resolution archival scan of the 1929 Polish Military Geographical Institute (WIG) 1:300,000 operational map sheet "Mińsk" (Minsk and surroundings, Belarus).',
		description_be='Архіўны скан высокага разрознення аператыўнай карты Польскага ваеннага геаграфічнага інстытута (WIG) маштабу 1:300 000, аркуш «Mińsk» (Мінск і ваколіцы, Беларусь), 1929 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny (1:300 000 scale)', 'Old maps of Minsk', '20th-century maps of Belarus', '1929 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1929',
		anonymous_published_country='PL',
	),
	CuratedItem(
		idx=27,
		stem='Layout plan of the uyezd town of Dzisna across the Dzisnienka River (Vilna Governorate), 1890 manuscript map (Polona ZZK 1 200)',
		description_en='1890 color manuscript city layout plan of the uyezd town of Dzisna across the Dzisnienka River in Vilna Governorate (now Viciebsk Region, Belarus), scale ca. 1:4,300, drawn by Aleksandr Bagenskii.',
		description_be='Каляровы рукапісны план планіроўкі павятовага горада Дзісна за ракой Дзісненкай Віленскай губерні (цяпер Віцебская вобласць, Беларусь), 1890 год, маштаб каля 1:4 300, аўтар Аляксандр Багенскі.',
		categories=('Dzisna', '19th-century maps of Belarus', 'Old maps of Belarus', '1890 maps'),
		author_override='Aleksandr Bagenskii (Александр Багенский)',
		date_override='1890',
		allow_anonymous_override=True,
	),
	CuratedItem(
		idx=28,
		stem='Davyd-Haradok (Dawidgrodek), 1895 Prussian General Staff topographic map (Polona ZZK S-5 624 A)',
		description_en='1895 color topographic map of Davyd-Haradok (Dawidgródek / David-Gorodok, Brest Region, Belarus) published by the Cartographic Department of the Royal Prussian Land Survey (Kgl. Preuß. Landesaufnahme), Berlin.',
		description_be='Каляровая тапаграфічная карта Давыд-Гарадка і ваколіц (Брэсцкая вобласць, Беларусь) 1895 года, выдадзеная Картаграфічным аддзелам Каралеўскай прускай земскай здымкі, Берлін.',
		categories=('Davyd-Haradok', '19th-century maps of Belarus', 'Old maps of Belarus', '1895 maps'),
		author_override='Kartographische Abteilung der Königlich Preußischen Landesaufnahme',
		date_override='1895',
		anonymous_published_country='EU',
	),
	CuratedItem(
		idx=29,
		stem='WIG 1-300000 operational map - Navahrudak (Nowogrodek, sheet 47), 1928 (Polona ZZK S-20 833 A)',
		description_en='High-resolution archival scan of the 1928 Polish Military Geographical Institute (WIG) 1:300,000 operational map sheet 47 "Nowogródek" (Navahrudak and surroundings, Belarus).',
		description_be='Архіўны скан высокага разрознення аператыўнай карты Польскага ваеннага геаграфічнага інстытута (WIG) маштабу 1:300 000, аркуш 47 «Nowogródek» (Навагрудак і ваколіцы, Беларусь), 1928 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny (1:300 000 scale)', 'Navahrudak', 'Maps of Navahrudak', '20th-century maps of Belarus', '1928 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1928',
		anonymous_published_country='PL',
	),
	CuratedItem(
		idx=30,
		stem='Mazyr (Mosyr), 1915 German General Staff topographic map (Polona ZZK S-5 625 A)',
		description_en='1915 two-color topographic map "Mosyr" (Mazyr and surroundings, Homiel Region, Belarus) published by the Cartographic Department of the Deputy General Staff of the German Army, Berlin, 1915.',
		description_be='Двухколерная тапаграфічная карта «Mosyr» (Мазыр і ваколіцы, Гомельская вобласць, Беларусь) 1915 года, выдадзеная Картаграфічным аддзелам Генеральнага штаба Германіі, Берлін.',
		categories=('Mazyr', '20th-century maps of Belarus', 'Old maps of Belarus', '1915 maps'),
		author_override='Kartographische Abteilung des Stellvertretenden Generalstabes der Armee',
		date_override='1915',
		anonymous_published_country='EU',
	),
	CuratedItem(
		idx=31,
		stem='WIG 1-300000 operational map - Brest-on-the-Bug (Brzesc nad Bugiem), 1928 (Polona ZZK S-28 405 A)',
		description_en='High-resolution archival scan of the 1928 Polish Military Geographical Institute (WIG) 1:300,000 operational map sheet "Brześć nad Bugiem" (Brest and surroundings, Belarus).',
		description_be='Архіўны скан высокага разрознення аператыўнай карты Польскага ваеннага геаграфічнага інстытута (WIG) маштабу 1:300 000, аркуш «Brześć nad Bugiem» (Брэст і ваколіцы, Беларусь), 1928 год.',
		categories=('Maps by Wojskowy Instytut Geograficzny (1:300 000 scale)', '20th-century maps of Brest', '20th-century maps of Belarus', '1928 maps'),
		author_override='Wojskowy Instytut Geograficzny (WIG)',
		date_override='1928',
		anonymous_published_country='PL',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 1 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 1 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
	'''Download full archival scans and upload all curated Batch 1 items sequentially.'''
	meta = json.loads(META_PATH.read_text(encoding='utf-8'))
	by_idx = {int(row['idx']): row for row in meta}
	client = PolonaClient()
	FULL_DIR.mkdir(parents=True, exist_ok=True)

	receipts = load_receipts()
	done_oids = {str(r['object_id']) for r in receipts if r.get('status') in ('uploaded', 'skipped_sha1')}

	for spec in BATCH1_ITEMS:
		raw_row = by_idx[spec.idx]
		rec = parse_search_hit(raw_row['raw_search_hit'], raw_row['raw_object_json'])
		if rec.object_id in done_oids:
			print(f'SKIP already processed #{spec.idx:02d} {rec.object_id}', flush=True)
			continue

		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=spec.author_death_years,
			allow_anonymous_override=spec.allow_anonymous_override,
			anonymous_published_country=spec.anonymous_published_country,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected #{spec.idx:02d} ({rec.title}): {decision.reason}')

		tile0 = rec.tiles[0]
		local_path = FULL_DIR / f'{spec.idx:02d}_{rec.object_id[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10000:
			raw_bytes = local_path.read_bytes()
			import hashlib
			sha1_hex = hashlib.sha1(raw_bytes).hexdigest()
			sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.time()
			raw_bytes, sha1_hex, sha256_hex = client.download_image(tile0.image_url('max'), local_path, timeout=240)
			print(
				f'DOWNLOADED #{spec.idx:02d} {len(raw_bytes) / 1048576:.2f} MiB in {time.time() - t0:.1f}s '
				f'({tile0.width}x{tile0.height})',
				flush=True,
			)

		with Image.open(local_path) as im:
			w, h = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1_hex)
		if dup_sha1:
			print(f'SKIP SHA1 dup #{spec.idx:02d}: {dup_sha1}', flush=True)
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
			use_artwork_template=spec.use_artwork_template,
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
			f'UPLOADED #{spec.idx:02d} -> {uploaded["title"]} ({uploaded["width"]}x{uploaded["height"]}, '
			f'{uploaded["size"] / 1048576:.2f} MiB) in {time.time() - t_up:.1f}s',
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

	print(f'BATCH 1 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	main()

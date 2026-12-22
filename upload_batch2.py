'''Download full-resolution IIIF scans and upload Polona.pl Batch 2 (19 archival Belarusian prints & drawings) to Wikimedia Commons.

Combines zero-duplicate curated items from `downloads/batch2_belarus_prints/meta.json`
and `downloads/batch5_belarus_cities/meta.json`, saves deterministic receipts to
`batch2_receipts.json`, and checks exact SHA-1 before every upload.
'''

from dataclasses import dataclass, replace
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
B2_META = Path('downloads/batch2_belarus_prints/meta.json')
B5_META = Path('downloads/batch5_belarus_cities/meta.json')
FULL_DIR = Path('downloads/batch2_full')
RECEIPTS_PATH = Path('batch2_receipts.json')


@dataclass(frozen=True)
class CuratedPrint:
	'''Curated upload specification for one Polona Batch 2 print or drawing.'''

	source_pool: str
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
	published_pre_cutoff: bool = True
	end_year_override: int | None = None


BATCH2_ITEMS: tuple[CuratedPrint, ...] = (
	CuratedPrint(
		source_pool='b2',
		idx=2,
		stem='Battle of Vitebsk (1812), steel engraving by Auguste Francois Ales after Jean Sorieul, ca. 1850 (Polona G.7625-I)',
		description_en='Mid-19th-century steel engraving depicting the Battle of Vitebsk (1812) between French and Russian troops, engraved by Auguste François Alès (1797–1878) after Jean Sorieul (1824–1871).',
		description_be='Сталёвая гравюра сярэдзіны XIX стагоддзя з выявай бітвы пад Віцебскам (1812) паміж французскімі і расійскімі войскамі; гравёр Агюст Франсуа Алес (1797–1878) паводле Жана Сар’ёля (1824–1871).',
		categories=('Battle of Vitebsk (1812)', 'Viciebsk', '1850s prints'),
		author_override='Auguste François Alès (1797–1878), after Jean Sorieul (1824–1871)',
		date_override='ca. 1850',
	),
	CuratedPrint(
		source_pool='b2',
		idx=5,
		stem='Mahiliou on the Dnieper (Mohylew nad Dnieprem), 1868 woodcut by Andrzej Jan Dudrak after Adolf Kozarski (Polona G.27779-I)',
		description_en='1868 woodcut view of Mahilioŭ (Mogilev, Belarus) on the Dnieper River, engraved by Andrzej Jan Dudrak (1835–ante 1873) after Adolf Kozarski (ca. 1836–ante 1911); published in Tygodnik Illustrowany, 1868.',
		description_be='Дрэварыт 1868 года з краявідам Магілёва над Дняпром працы Анджэя Яна Дудрака (1835–да 1873) паводле малюнка Адольфа Казарскага; апублікавана ў «Tygodnik Illustrowany», 1868.',
		categories=('Historical images of Mahilioŭ', 'Mogilev', 'Tygodnik Illustrowany', '1868 engravings'),
		author_override='Andrzej Jan Dudrak (1835–before 1873), after Adolf Kozarski (ca. 1836–before 1911)',
		date_override='1868',
	),
	CuratedPrint(
		source_pool='b2',
		idx=10,
		stem='Krasny Fortress (Crasna Arx, 1579), 1837 lithograph after Stanislaw Pacholowiecki (Polona ZZK 5 086)',
		description_en='1837 lithograph copy by Jean François Davignon of "Crasna Arx" — the 1579 Livonian War fortress of Krasny (Belarus) originally drawn by Stanisław Pachołowiecki and engraved in Rome in 1580 by Giovanni Battista de Cavalieri; Imperial Academy of Sciences, Saint Petersburg, 1837.',
		description_be='Літаграфічная копія 1837 года працы Жана Франсуа Давіньёна «Crasna Arx» — план крэпасці Краснае часоў Лівонскай вайны (1579, Беларусь) паводле арыгінала Станіслава Пахалавецкага і гравюры Джавані Батысты дэ Кавальеры (Рым, 1580).',
		categories=('Stanisław Pachołowiecki', 'Siege of Polotsk (1579)', '1837 prints'),
		author_override='Jean François Davignon (fl. 1807–1850), after Stanisław Pachołowiecki (fl. 1582) and Giovanni Battista de Cavalieri (ca. 1525–1601)',
		date_override='1837 (original 1579/1580)',
	),
	CuratedPrint(
		source_pool='b2',
		idx=11,
		stem='Sitna Fortress (Sitna Arx, 1579), 1837 lithograph after Stanislaw Pacholowiecki (Polona ZZK 5 084)',
		description_en='1837 lithograph copy by Jean François Davignon of "Sitna Arx" — the 1579 Livonian War fortress of Sitna (Vialikaje Sitna, Belarus) originally drawn by Stanisław Pachołowiecki and engraved in Rome in 1580 by Giovanni Battista de Cavalieri; Saint Petersburg, 1837.',
		description_be='Літаграфічная копія 1837 года працы Жана Франсуа Давіньёна «Sitna Arx» — план крэпасці Сітна (Вялікае Сітна, Беларусь) часоў Лівонскай вайны (1579) паводле Станіслава Пахалавецкага і Джавані Батысты дэ Кавальеры.',
		categories=('Stanisław Pachołowiecki', 'Siege of Polotsk (1579)', '1837 prints'),
		author_override='Jean François Davignon (fl. 1807–1850), after Stanisław Pachołowiecki (fl. 1582) and Giovanni Battista de Cavalieri (ca. 1525–1601)',
		date_override='1837 (original 1579/1580)',
	),
	CuratedPrint(
		source_pool='b2',
		idx=13,
		stem='Architectural design of a residential house in Braslau by Juliusz Klos, 1924 (Polona R.3420-III)',
		description_en='Signed 1924 architectural perspective drawing "Projekt baraku kawalerskiego w Brasławiu" (officials residential colony in Brasłaŭ, Viciebsk Region, Belarus) by Polish architect and art historian Juliusz Kłos (1881–1933).',
		description_be='Падпісаны архітэктурны праект 1924 года («Projekt baraku kawalerskiego w Brasławiu» — урадавая калонія ў Браславе, Віцебская вобласць, Беларусь) працы архітэктара Юліуша Клоса (1881–1933).',
		categories=('Braslaŭ', 'Juliusz Kłos', '1924 drawings in Belarus'),
		author_override='{{Creator:Juliusz Kłos}}',
		date_override='1924',
		published_pre_cutoff=False,
	),
	CuratedPrint(
		source_pool='b2',
		idx=14,
		stem='Siege of Polotsk (1579) - Obsidio et expugnatio munitiss. Arcis Polocensis, 1837 lithograph after Stanislaw Pacholowiecki (Polona G.10989-II)',
		description_en='1837 archival lithograph by Jean François Davignon of "Obsidio et expugnatio munitiss. Arcis Polocensis per Sereniss. Stephanum Poloniae Regem" — the 1579 Siege of Polotsk (Belarus) originally drawn by Stanisław Pachołowiecki and engraved in Rome in 1580 by Giovanni Battista de Cavalieri.',
		description_be='Архіўная літаграфія 1837 года працы Жана Франсуа Давіньёна «Obsidio et expugnatio munitiss. Arcis Polocensis» — план аблогі Полацка 1579 года войскамі Стэфана Баторыя паводле Станіслава Пахалавецкага і гравюры Джавані Батысты дэ Кавальеры (1580).',
		categories=('Stanisław Pachołowiecki', 'Siege of Polotsk (1579)', 'Polotsk', '1837 prints'),
		author_override='Jean François Davignon (fl. 1807–1850), after Stanisław Pachołowiecki (fl. 1582) and Giovanni Battista de Cavalieri (ca. 1525–1601)',
		date_override='1837 (original 1579/1580)',
		allow_anonymous_override=True,
	),
	CuratedPrint(
		source_pool='b2',
		idx=15,
		stem='Kaziany Fortress (Cossianvm Arx, 1579), 1837 lithograph after Stanislaw Pacholowiecki (Polona ZZK 5 085)',
		description_en='1837 lithograph copy by Jean François Davignon of "Cossianvm Arx" — the 1579 Livonian War fortress of Kaziany (Belarus) originally drawn by Stanisław Pachołowiecki and engraved in Rome in 1580 by Giovanni Battista de Cavalieri; Saint Petersburg, 1837.',
		description_be='Літаграфічная копія 1837 года працы Жана Франсуа Давіньёна «Cossianvm Arx» — план крэпасці Казяны часоў Лівонскай вайны (1579, Беларусь) паводле Станіслава Пахалавецкага і Джавані Батысты дэ Кавальеры.',
		categories=('Stanisław Pachołowiecki', 'Siege of Polotsk (1579)', '1837 prints'),
		author_override='Jean François Davignon (fl. 1807–1850), after Stanisław Pachołowiecki (fl. 1582) and Giovanni Battista de Cavalieri (ca. 1525–1601)',
		date_override='1837 (original 1579/1580)',
	),
	CuratedPrint(
		source_pool='b2',
		idx=16,
		stem='Ex-libris of the Babrujsk School Library (Biblioteki Bobruiskago Uchilishcha), pre-1900 (Polona E.868)',
		description_en='Pre-1900 typographic bookplate (ex-libris) of the Babrujsk School Library ("Библиотеки Бобруйскаго Училища", Belarus).',
		description_be='Друкаваны экслібрыс бібліятэкі Бабруйскага вучылішча (да 1900 года, Беларусь).',
		categories=('Babrujsk', 'Ex libris'),
		date_override='not after 1900',
	),
	CuratedPrint(
		source_pool='b2',
		idx=20,
		stem='Portrait of Prince Narimantas Gleb of Pinsk, lithograph by Jozef Loski, pre-1885 (Polona G.26091-I)',
		description_en='19th-century lithograph portrait of Prince Narimantas (Gleb) of Pinsk (son of Gediminas) by Józef Łoski (1827–1885), printed by J. V. Fleck & Co., not after 1885.',
		description_be='Літаграфічны партрэт пінскага князя Нарымунта Глеба працы Юзафа Лоскага (1827–1885), выдадзены літаграфіяй J. V. Fleck & Co. не пазней за 1885 год.',
		categories=('Narimantas, Prince of Pinsk', 'Józef Łoski', 'Pinsk', 'Polotsk'),
		author_override='{{Creator:Józef Łoski}}',
		date_override='not after 1885',
	),
	CuratedPrint(
		source_pool='b2',
		idx=22,
		stem='Miraculous Icon of Our Lady in Vaukavysk church, pre-1900 print (Polona G.8337)',
		description_en='Pre-1900 devotional print "Prawdziwy wizerunek cudownego obrazu Najświętszej Panny Maryi w cerkwi wołkowieckiej" depicting the miraculous icon of Our Lady in Vaŭkavysk (Hrodna Region, Belarus), published by A. Planck.',
		description_be='Дэвацыйная гравюра (да 1900 года) з выявай цудатворнага абраза Найсвяцейшай Панны Марыі ў царкве Ваўкавыска (Гродзенская вобласць, Беларусь).',
		categories=('Vaŭkavysk',),
		date_override='before 1900',
	),
	CuratedPrint(
		source_pool='b2',
		idx=24,
		stem='Landscape with the Basilian church and monastery in Zyrovicy, 1879 engraving by Aleksandra Kuhlewein after Napoleon Orda (Polona G.44771-I)',
		description_en='1879 woodcut engraving depicting the landscape with the Basilian monastery and church in Žyrovičy (Slonim District, Hrodna Region, Belarus), engraved by Aleksandra Kühlewein after a drawing by Napoleon Orda (1807–1883); published in Tygodnik Illustrowany, 1879.',
		description_be='Дрэварыт 1879 года з краявідам Жыровіцкага базыльянскага манастыра і царквы (Слонімскі раён, Гродзенская вобласць, Беларусь); гравёр Аляксандра Кюлевайн паводле малюнка Напалеона Орды; «Tygodnik Illustrowany», 1879.',
		categories=('Žyrovicy', 'Žyrovičy monastery', 'Napoleon Orda', 'Tygodnik Illustrowany', '1879 engravings'),
		author_override='Aleksandra Kühlewein, after {{Creator:Napoleon Orda}}',
		date_override='1879',
		allow_anonymous_override=True,
	),
	CuratedPrint(
		source_pool='b2',
		idx=25,
		stem='Battle of Polotsk (1812) - Schlacht bei Polotsk, 19th-century steel engraving (Polona T.XI-1199)',
		description_en='19th-century steel engraving and etching "Schlacht bei Potolsk / Bataille de Potolsk" depicting the 1812 Battle of Polotsk (Belarus).',
		description_be='Сталёвая гравюра і афорт XIX стагоддзя «Schlacht bei Potolsk / Bataille de Potolsk» з выявай бітвы пад Полацкам 1812 года.',
		categories=('Battle of Polack (1812, August)', 'Polotsk'),
		date_override='19th century (after 1812)',
		end_year_override=1900,
	),
	CuratedPrint(
		source_pool='b2',
		idx=29,
		stem='Crossing of the Berezina (1812), steel engraving by Jean-Jacques Outhwaite after Eugene Louis Charpentier, ca. 1850 (Polona G.7487-I)',
		description_en='Mid-19th-century steel engraving "Passage de la Bérésina" depicting Napoleon\'s 1812 Crossing of the Berezina (Belarus), engraved by Jean-Jacques Outhwaite (1836–1877) after Eugène Louis Charpentier (1811–1890).',
		description_be='Сталёвая гравюра сярэдзіны XIX стагоддзя «Passage de la Bérésina» з выявай пераправы цераз Бярэзіну ў 1812 годзе (Беларусь); гравёр Жан-Жак Утуэйт (1836–1877) паводле Эжэна Луі Шарпанцье (1811–1890).',
		categories=('Battle of Berezina', '1850s prints'),
		author_override='Jean-Jacques Outhwaite (1836–1877), after Eugène Louis Charpentier (1811–1890)',
		date_override='ca. 1850',
	),
	CuratedPrint(
		source_pool='b5',
		idx=4,
		stem='Les Enfants de Paris devant Witepsk (1812), steel engraving by Jean-Jacques Outhwaite after Horace Vernet, pre-1856 (Polona G.7624-I)',
		description_en='High-resolution archival scan of the steel engraving "Les Enfants de Paris devant Witepsk" depicting French and Russian troops at Vitebsk (Belarus) in 1812, engraved by Jean-Jacques Outhwaite (1836–1877) after Horace Vernet (1789–1863), not after 1856.',
		description_be='Сталёвая гравюра высокага разрознення «Les Enfants de Paris devant Witepsk» з выявай баёў пад Віцебскам у 1812 годзе; гравёр Жан-Жак Утуэйт (1836–1877) паводле Араса Вернэ (1789–1863), не пазней за 1856 год.',
		categories=('Battle of Vitebsk (1812)', 'Horace Vernet', 'Viciebsk', '1850s prints'),
		author_override='Jean-Jacques Outhwaite (1836–1877), after {{Creator:Horace Vernet}}',
		date_override='not after 1856',
	),
	CuratedPrint(
		source_pool='b5',
		idx=5,
		stem='Ex-libris of the Pinsk Real School Library (Biblioteka Pinskago Realnago Uchilishcha), ca. 1910 (Polona E.6617)',
		description_en='Circa 1910 typographic bookplate (ex-libris) of the Pinsk Real School Library ("Библиотека Пинскаго Реальнаго Училища", Brest Region, Belarus).',
		description_be='Друкаваны экслібрыс бібліятэкі Пінскага рэальнага вучылішча (каля 1910 года, Брэсцкая вобласць, Беларусь).',
		categories=('Pinsk', 'Ex libris'),
		date_override='ca. 1910',
		anonymous_published_country='BY',
	),
	CuratedPrint(
		source_pool='b5',
		idx=7,
		stem='Pinczuki (Polessians of Pinsk) by Jan Nepomucen Lewicki, pre-1841 lithograph (Polona G.7728-I)',
		description_en='Ultra-high-resolution archival scan of the lithograph "Pińczuki" depicting Polessian folk types from the Pinsk region (Belarus) in a wooden dugout boat, by Jan Nepomucen Lewicki (1795–1871), not after 1841.',
		description_be='Архіўны скан высокага разрознення літаграфіі «Pińczuki» (палешукі Піншчыны ў чаўне) працы Яна Непамуцэна Лявіцкага (1795–1871), не пазней за 1841 год.',
		categories=('Jan Nepomucen Lewicki', 'Pinsk', 'Historical images of Pinsk', '1841 prints'),
		author_override='{{Creator:Jan Nepomucen Lewicki}}',
		date_override='not after 1841',
	),
	CuratedPrint(
		source_pool='b5',
		idx=9,
		stem='Cathedral of Saint Stanislaus in Mahiliou (Katedra w Mohylewie) by Edward Karol Nicz, pre-1900 engraving (Polona G.27777-I)',
		description_en='Pre-1900 woodcut engraving depicting the Cathedral of Saint Stanislaus in Mahilioŭ (Mogilev, Belarus) by Edward Karol Nicz (1851–1916).',
		description_be='Дрэварыт (да 1900 года) з выявай кафедральнага касцёла Святога Станіслава ў Магілёве (Беларусь) працы Эдварда Караля Ніча (1851–1916).',
		categories=('Church of Saint Stanislaus in Mahilioŭ', 'Historical images of Mahilioŭ', 'Mogilev', 'Edward Nicz'),
		author_override='{{Creator:Edward Nicz}}',
		date_override='before 1900',
	),
	CuratedPrint(
		source_pool='b5',
		idx=14,
		stem='Archaeological jewelry and arrowheads excavated near Lida, 1885 engraving after Wladyslaw Klejn (Polona G.58462-II)',
		description_en='1885 periodical woodcut plate "Wykopaliska w Lidzkiem" depicting archaeological jewelry, battle axe, and arrowheads excavated near Lida (Hrodna Region, Belarus), after drawings by Władysław Klejn (1867–1952).',
		description_be='Дрэварыт 1885 года «Wykopaliska w Lidzkiem» з выявай археалагічных упрыгажэнняў, сякеры і наканечнікаў стрэл з раскопак каля Ліды (Гродзенская вобласць, Беларусь) паводле малюнкаў Уладзіслава Клейна (1867–1952).',
		categories=('Lida', 'Lida District', 'Archaeology in Belarus', '1885 engravings'),
		author_override='Unknown engraver, after Władysław Klejn (1867–1952)',
		date_override='1885',
	),
	CuratedPrint(
		source_pool='b5',
		idx=17,
		stem='Lugubri Lugubria, 1685 baroque copperplate engraving by Aliaksandr Tarasievic (Polona G.252)',
		description_en='1685 baroque allegorical funeral copperplate engraving "Lugubri Lugubria. Siste gradum, mortemq[ue] magni..." by Belarusian-Ukrainian master engraver Aliaksandr Tarasievič (Aleksander Tarasowicz, ca. 1640–1727), associated with Słuck.',
		description_be='Барочная алегарычная медзярытная гравюра 1685 года «Lugubri Lugubria» працы беларуска-ўкраінскага гравёра Аляксандра Тарасевіча (каля 1640–1727), звязаная са Слуцкам.',
		categories=('Aliaksandr Tarasievič', '1685 engravings'),
		author_override='{{Creator:Aliaksandr Tarasievič}}',
		date_override='1685',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 2 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 2 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
	'''Download full archival scans and upload all curated Batch 2 items sequentially.'''
	pools = {
		'b2': {int(r['idx']): r for r in json.loads(B2_META.read_text(encoding='utf-8'))},
		'b5': {int(r['idx']): r for r in json.loads(B5_META.read_text(encoding='utf-8'))},
	}
	client = PolonaClient()
	FULL_DIR.mkdir(parents=True, exist_ok=True)

	receipts = load_receipts()
	done_oids = {str(r['object_id']) for r in receipts if r.get('status') in ('uploaded', 'skipped_sha1')}

	for spec in BATCH2_ITEMS:
		raw_row = pools[spec.source_pool][spec.idx]
		rec = parse_search_hit(raw_row['raw_search_hit'], raw_row['raw_object_json'])
		if spec.end_year_override is not None and rec.end_year is None:
			rec = replace(rec, end_year=spec.end_year_override)
		if rec.object_id in done_oids:
			print(f'SKIP already processed {spec.source_pool}#{spec.idx:02d} {rec.object_id}', flush=True)
			continue

		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=spec.author_death_years,
			allow_anonymous_override=spec.allow_anonymous_override,
			anonymous_published_country=spec.anonymous_published_country,
			published_pre_cutoff=spec.published_pre_cutoff,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected {spec.source_pool}#{spec.idx:02d} ({rec.title}): {decision.reason}')

		tile0 = rec.tiles[0]
		local_path = FULL_DIR / f'{spec.source_pool}_{spec.idx:02d}_{rec.object_id[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10000:
			raw_bytes = local_path.read_bytes()
			sha1_hex = hashlib.sha1(raw_bytes).hexdigest()
			sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.time()
			raw_bytes, sha1_hex, sha256_hex = client.download_image(tile0.image_url('max'), local_path, timeout=240)
			print(
				f'DOWNLOADED {spec.source_pool}#{spec.idx:02d} {len(raw_bytes) / 1048576:.2f} MiB in {time.time() - t0:.1f}s '
				f'({tile0.width}x{tile0.height})',
				flush=True,
			)

		with Image.open(local_path) as im:
			w, h = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1_hex)
		if dup_sha1:
			print(f'SKIP SHA1 dup {spec.source_pool}#{spec.idx:02d}: {dup_sha1}', flush=True)
			receipts.append({
				'pool': spec.source_pool,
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
			use_artwork_template=True,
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
			f'UPLOADED {spec.source_pool}#{spec.idx:02d} -> {uploaded["title"]} ({uploaded["width"]}x{uploaded["height"]}, '
			f'{uploaded["size"] / 1048576:.2f} MiB) in {time.time() - t_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'pool': spec.source_pool,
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

	print(f'BATCH 2 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	main()

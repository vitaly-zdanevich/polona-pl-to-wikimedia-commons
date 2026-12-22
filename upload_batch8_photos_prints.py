'''Download full-resolution IIIF scans and upload Polona.pl Batch 8 (10 archival Belarusian photos + 9 pre-1906 prints/watercolors) to Wikimedia Commons.

Saves deterministic upload receipts to `batch8_receipts.json` and skips any item
already uploaded or whose exact archival SHA-1 already exists on Commons.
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
META_PATH = Path('downloads/batch8_photos_prints/meta.json')
FULL_DIR = Path('downloads/batch8_full')
RECEIPTS_PATH = Path('batch8_receipts.json')


@dataclass(frozen=True)
class CuratedBatch8Item:
	'''Curated upload specification for one Polona Batch 8 photograph or print.'''

	pool: str  # 'photos' or 'prints'
	idx: int  # 1-based index
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	author_death_years: dict[str, int] | None = None
	is_polish_photo_no_notice: bool = False
	anonymous_published_country: str = ''
	use_artwork_template: bool = False


BATCH8_ITEMS: tuple[CuratedBatch8Item, ...] = (
	CuratedBatch8Item(
		pool='photos',
		idx=13,
		stem='Interior of Kaloza Church (Saints Boris and Gleb) in Hrodna by Wladyslaw Zahorski, ca. 1903 (Polona F.26050-AFF.IV-11)',
		description_en='Ca. 1903 archival photograph of the interior of the 12th-century Kałoža Church (Church of Saints Boris and Gleb) in Hrodna (Grodno, Belarus), by Władysław Zahorski (1858–1927).',
		description_be='Архіўная фатаграфія інтэр’ера Каложскай (Барысаглебскай) царквы XII стагоддзя ў Гродне (Беларусь) працы Уладзіслава Загорскага (1858–1927), каля 1903 года.',
		categories=('Kaloža Church', 'Historical images of Hrodna', 'Władysław Zahorski', '1903 photographs'),
		author_override='Władysław Zahorski (1858–1927)',
		date_override='ca. 1903',
	),
	CuratedBatch8Item(
		pool='photos',
		idx=14,
		stem='Kaloza Church (Saints Boris and Gleb) presbytery in Hrodna by Wladyslaw Zahorski, ca. 1903 (Polona F.26046-AFF.IV-11)',
		description_en='Ca. 1903 archival photograph of the presbytery and exterior of the 12th-century Kałoža Church (Church of Saints Boris and Gleb) in Hrodna (Grodno, Belarus), by Władysław Zahorski (1858–1927).',
		description_be='Архіўная фатаграфія прэзбітэрыя і знешняга выгляду Каложскай (Барысаглебскай) царквы XII стагоддзя ў Гродне (Беларусь) працы Уладзіслава Загорскага (1858–1927), каля 1903 года.',
		categories=('Kaloža Church', 'Historical images of Hrodna', 'Władysław Zahorski', '1903 photographs'),
		author_override='Władysław Zahorski (1858–1927)',
		date_override='ca. 1903',
	),
	CuratedBatch8Item(
		pool='photos',
		idx=15,
		stem='Historic street in Hrodna (Grodno) by Wladyslaw Zahorski, ca. 1903 (Polona F.26045-AFF.IV-11)',
		description_en='Ca. 1903 archival photograph of a historic street in Hrodna (Grodno, Belarus), by Władysław Zahorski (1858–1927).',
		description_be='Архіўная фатаграфія адной з гістарычных вуліц Гродна (Беларусь) працы Уладзіслава Загорскага (1858–1927), каля 1903 года.',
		categories=('Historical images of Hrodna', 'Hrodna', 'Władysław Zahorski', '1903 photographs'),
		author_override='Władysław Zahorski (1858–1927)',
		date_override='ca. 1903',
	),
	CuratedBatch8Item(
		pool='photos',
		idx=11,
		stem='Single-story wooden residential house in Hrodna (Grodno), ca. 1925 architectural survey photograph (Polona F.17954-AFF.III-44)',
		description_en='Ca. 1925 Polish architectural survey photograph of a single-story wooden residential house in Hrodna (Grodno, Belarus).',
		description_be='Архітэктурная фатаграфія аднапавярховага драўлянага жылога дома ў Гродне (Беларусь), каля 1925 года.',
		categories=('Historical images of Hrodna', 'Wooden houses in Belarus', '1925 in Belarus'),
		date_override='ca. 1925',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch8Item(
		pool='photos',
		idx=18,
		stem='Floor plan of a single-story wooden house in Hrodna (Dom w Grodnie - Plan), ca. 1925 (Polona F.17955-AFF.III-44)',
		description_en='Ca. 1925 architectural floor plan ("Dom w Grodnie — Plan") of a single-story wooden residential house in Hrodna (Grodno, Belarus).',
		description_be='Архітэктурны план аднапавярховага драўлянага жылога дома ў Гродне («Dom w Grodnie — Plan», Беларусь), каля 1925 года.',
		categories=('Historical images of Hrodna', 'Wooden houses in Belarus', '1925 in Belarus'),
		date_override='ca. 1925',
		anonymous_published_country='PL',
	),
	CuratedBatch8Item(
		pool='photos',
		idx=19,
		stem='Railway residential building near Hrodna station, ca. 1925 photograph (Polona F.17956-AFF.III-44)',
		description_en='Ca. 1925 archival architectural photograph of a multi-story railway workers\' residential house near the railway station in Hrodna (Grodno, Belarus).',
		description_be='Архіўная фатаграфія жылога дома чыгуначнікаў каля вакзала ў Гродне (Беларусь), каля 1925 года.',
		categories=('Historical images of Hrodna', 'Hrodna', '1925 in Belarus'),
		date_override='ca. 1925',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch8Item(
		pool='photos',
		idx=23,
		stem='Jozef Pilsudski with military officers after Mass at Minsk Cathedral, September 1919 photograph (Polona F.59420-IV)',
		description_en='1919 archival silver-gelatin photograph showing Józef Piłsudski with military officers outside the Cathedral of the Holy Name of Mary in Minsk (Belarus) after Mass celebrated by Bishop Zygmunt Łoziński in September 1919.',
		description_be='Архіўная фатаграфія 1919 года: Юзаф Пілсудскі з групай вайскоўцаў пасля набажэнства, адпраўленага біскупам Зыгмунтам Лазінскім у Мінскім кафедральным касцёле ў верасні 1919 года.',
		categories=('1919 in Minsk', 'Historical images of Minsk', 'Józef Piłsudski', '1919 photographs'),
		date_override='1919-09',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch8Item(
		pool='photos',
		idx=31,
		stem='Architectural elevation design of Pinsk railway station building, 1923 (Polona F.17950-AFF.III-44)',
		description_en='1923 architectural elevation design of the railway station building in Pinsk (Brest Region, Belarus).',
		description_be='Архітэктурны праект фасада будынка чыгуначнага вакзала ў Пінску (Брэсцкая вобласць, Беларусь), 1923 год.',
		categories=('Historical images of Pinsk', 'Railway stations in Pinsk District', 'Pinsk', '1923 in Belarus'),
		date_override='1923',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch8Item(
		pool='photos',
		idx=54,
		stem='Waclaw Borowy and companions on Mindouh (Mindaugas) Hill in Navahrudak, July 1924 photograph (Polona F.48224-AFF.I-45)',
		description_en='July 1924 silver-gelatin photograph showing Polish literary historian Wacław Borowy (second from right) with companions on Mindoŭh (Mindaugas) Hill in Navahrudak (Nowogródek, Hrodna Region, Belarus).',
		description_be='Архіўная фатаграфія ліпеня 1924 года: гісторык літаратуры Вацлаў Баровы (другі справа) з падарожнікамі на гары Міндоўга ў Навагрудку (Гродзенская вобласць, Беларусь).',
		categories=('Mindoŭh Hill, Navahrudak', 'Navahrudak', 'Wacław Borowy', '1924 photographs'),
		date_override='1924-07',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch8Item(
		pool='photos',
		idx=58,
		stem='Hunting Trophy Hall inside Niasviz Castle, 1927 archival photograph (Polona F.106108)',
		description_en='1927 archival silver-gelatin photograph of the Hunting Trophy Hall inside Niasviž Castle (Radziwiłł residence, Minsk Region, Belarus).',
		description_be='Архіўная фатаграфія 1927 года: Паляўнічая (Трафейная) зала ў інтэр’еры Нясвіжскага замка Радзівілаў (Мінская вобласць, Беларусь).',
		categories=('Interior of Niasviž Castle', 'Niasviž Castle Complex', 'Historical images of Niaśviž', '1927 photographs'),
		date_override='1927',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=1,
		stem='Peasants from the surroundings of Hrodna (Z okolic Grodna - Environs de Grodno) by Antoine Maurin after Heliodor Guminski, ca. 1855 (Polona G.60319-II)',
		description_en='Ca. 1855 color lithograph "Z okolic Grodna = Environs de Grodno" depicting Belarusian peasant costumes near Hrodna (Grodno, Belarus), lithographed by Antoine Maurin (1793–1860) after a drawing by Heliodor Władysław Gumiński (1822–1898).',
		description_be='Каляровая літаграфія «Z okolic Grodna = Environs de Grodno» (каля 1855 года) з выявай народных строяў сялян з ваколіц Гродна (Беларусь); літаграфія Антуана Марэна (1793–1860) паводле малюнка Геліядора Уладзіслава Гумінскага (1822–1898).',
		categories=('Historical images of Hrodna', 'Traditional clothing of Belarus', 'Ethnography of Belarus', 'Antoine Maurin'),
		author_override='Antoine Maurin (1793–1860), after Heliodor Władysław Gumiński (1822–1898)',
		date_override='ca. 1855',
		use_artwork_template=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=7,
		stem='Kaloza Church near Hrodna (Koloza pod Grodnem), 1878 woodcut after Zygmunt Gloger (Polona G.5193-I)',
		description_en='1878 woodcut engraving "Kołoża pod Grodnem" depicting the 12th-century Kałoža Church (Saints Boris and Gleb) on the Niemen riverbank in Hrodna (Belarus), after a drawing from nature by Zygmunt Gloger (1845–1910); published in Tygodnik Ilustrowany, 20 April 1878, no. 121, p. 256.',
		description_be='Дрэварыт 1878 года «Kołoża pod Grodnem» з выявай Каложскай царквы на беразе Нёмана ў Гродне (Беларусь) паводле малюнка з натуры Зыгмунта Глогера (1845–1910); «Tygodnik Ilustrowany», 20 красавіка 1878, № 121, с. 256.',
		categories=('Kaloža Church', 'Historical images of Hrodna', '1878 engravings'),
		author_override='Unknown engraver, after Zygmunt Gloger (1845–1910)',
		date_override='1878-04-20',
		use_artwork_template=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=8,
		stem='Ex libris of the Hrodna Dominican Convent Library (Bibliothecae Conventus Grodnensis Ordinis Praedicatorum), pre-1782 (Polona E.17294 Kot.)',
		description_en='Pre-1782 printed typographic bookplate (ex libris) reading "Bibliothecae Conventus Grodnensis Ordinis Praedicatorum" from the library of the Dominican Convent in Hrodna (Grodno, Belarus).',
		description_be='Друкаваны экслібрыс (да 1782 года) «Bibliothecae Conventus Grodnensis Ordinis Praedicatorum» бібліятэкі кляштара дамініканцаў у Гродне (Беларусь).',
		categories=('Ex libris of Belarus', 'Ex libris', 'Dominican Order in Belarus', 'Hrodna'),
		date_override='before 1782',
		use_artwork_template=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=15,
		stem='Ex libris of the Minsk Girls Gymnasium Student Library, ca. 1900 (Polona E.6297)',
		description_en='Ca. 1900 lithographed library bookplate (ex libris) of the Student Library of the Minsk Girls\' Gymnasium ("Uchenicheskaia Biblioteka Minskoi Zhenskoi Gimnazii, srednii vozrast"), Minsk, Belarus.',
		description_be='Літаграфічны экслібрыс (каля 1900 года) вучнёўскай бібліятэкі Мінскай жаночай гімназіі (Мінск, Беларусь).',
		categories=('Ex libris of Belarus', 'Ex libris', 'Historical images of Minsk', 'Minsk'),
		date_override='ca. 1900',
		use_artwork_template=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=32,
		stem='Navahrudak Castle ruins (Le Chateau de Nowogrodek en Lituanie) by Auguste Francois Ales, Paris 1838 (Polona G.5575-I)',
		description_en='1838 steel engraving "Le Château de Nowogrodek en Lituanie" depicting the ruins of Navahrudak Castle (Hrodna Region, Belarus), engraved by Auguste François Alès (1797–1878) and printed by Imprimerie de Leclerc, Paris, 1838.',
		description_be='Сталярыт 1838 года «Le Château de Nowogrodek en Lituanie» з выявай руінаў Навагрудскага замка (Гродзенская вобласць, Беларусь) працы Агюста Франсуа Алеса (1797–1878), Парыж, 1838 год.',
		categories=('Navahradak Castle', 'Navahrudak', '1838 engravings'),
		author_override='Auguste François Alès (1797–1878)',
		date_override='1838',
		use_artwork_template=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=48,
		stem='Traditional Polesian black polished clay pottery from Mir village, ca. 1900 ethnographic watercolor (Polona R.5819-I)',
		description_en='Ca. 1900 ethnographic ink-and-watercolor drawing "Garnki z gliny czarnej z wypolerowanymi ozdobami, wieś Mir na Polesiu" documenting traditional Polesian black polished clay vessels from Mir village in Polesia (Belarus).',
		description_be='Этнаграфічны акварэльны малюнак (каля 1900 года) традыцыйных палескіх чорнаглянцавых (чорнадымленых) гліняных гаршкоў з вёскі Мір на Палессі (Беларусь).',
		categories=('Pottery of Belarus', 'Ethnography of Belarus', 'Polesia'),
		date_override='ca. 1900',
		use_artwork_template=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=50,
		stem='Traditional Polesian black polished clay pottery from Aziaty (Oziaty, Kobryn County), ca. 1900 ethnographic watercolor (Polona R.5818-I)',
		description_en='Ca. 1900 ethnographic ink-and-watercolor drawing "Garnki z gliny czarnej z wypolerowanymi ozdobami, wieś Oziaty, pow. Kobryński na Polesiu" documenting traditional Polesian black polished clay pottery from Aziaty (Žabinka District, Brest Region, Belarus).',
		description_be='Этнаграфічны акварэльны малюнак (каля 1900 года) традыцыйных палескіх чорнадымленых гліняных гаршкоў з вёскі Азяты Кобрынскага павета (цяпер Жабінкаўскі раён, Брэсцкая вобласць, Беларусь).',
		categories=('Pottery of Belarus', 'Ethnography of Belarus', 'Polesia'),
		date_override='ca. 1900',
		use_artwork_template=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=53,
		stem='Traditional Polesian red folk embroidery patterns (Hafty poleskie), pre-1900 ethnographic watercolor (Polona R.5820-I)',
		description_en='Pre-1900 ethnographic watercolor plate "Hafty poleskie" documenting traditional red geometric folk embroidery patterns from Polesia (Belarus).',
		description_be='Этнаграфічны акварэльны малюнак (да 1900 года) «Hafty poleskie» з узорамі традыцыйнай палескай народнай вышыўкі (Беларусь).',
		categories=('Embroidery of Belarus', 'Ethnography of Belarus', 'Polesia'),
		date_override='before 1900',
		use_artwork_template=True,
	),
	CuratedBatch8Item(
		pool='prints',
		idx=58,
		stem='View of Bialowieza (Vue de Bialowieza) by Friedrich Christoph Dietrich after Jakub Sokolowski, 1828 aquatint (Polona G.24698-II)',
		description_en='1828 aquatint engraving "Vue de Białowieża" depicting Białowieża and the Białowieża Forest, engraved by Friedrich Christoph Dietrich (1779–1847) after a drawing by Jakub Sokołowski (1784–1837).',
		description_be='Акватынта 1828 года «Vue de Białowieża» з выявай Белавежы і Белавежскай пушчы працы Фрыдрыха Крыстафа Дытрыха (1779–1847) паводле малюнка Якуба Сакалоўскага (1784–1837).',
		categories=('Białowieża', 'Białowieża Forest', '1828 prints'),
		author_override='Friedrich Christoph Dietrich (1779–1847), after Jakub Sokołowski (1784–1837)',
		date_override='1828',
		use_artwork_template=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 8 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 8 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
	'''Download full archival scans and upload all 20 curated Batch 8 photographs and prints sequentially.'''
	data = json.loads(META_PATH.read_text(encoding='utf-8'))
	pools = {
		'photos': {i + 1: row for i, row in enumerate(data['photos'])},
		'prints': {i + 1: row for i, row in enumerate(data['prints'])},
	}
	client = PolonaClient(timeout=30)
	FULL_DIR.mkdir(parents=True, exist_ok=True)

	receipts = load_receipts()
	done_oids = {str(r['object_id']) for r in receipts if r.get('status') in ('uploaded', 'skipped_sha1')}

	for order_num, spec in enumerate(BATCH8_ITEMS, 1):
		raw_row = pools[spec.pool][spec.idx]
		rec = parse_search_hit(raw_row['raw_search_hit'], raw_row['raw_object_json'])
		if rec.object_id in done_oids:
			print(f'SKIP already processed [{order_num:02d}/{len(BATCH8_ITEMS)}] {rec.object_id}', flush=True)
			continue

		if rec.end_year is None:
			ys = spec.date_override[:4]
			if ys.isdigit():
				yr = int(ys)
				rec = replace(rec, start_year=yr, end_year=yr)

		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=spec.author_death_years,
			is_polish_photo_no_notice=spec.is_polish_photo_no_notice,
			anonymous_published_country=spec.anonymous_published_country,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order_num:02d}] ({rec.title}): {decision.reason}')

		tile0 = rec.tiles[0]
		local_path = FULL_DIR / f'{order_num:02d}_{spec.pool}_{spec.idx:02d}_{rec.object_id[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10000:
			raw_bytes = local_path.read_bytes()
			sha1_hex = hashlib.sha1(raw_bytes).hexdigest()
			sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.time()
			raw_bytes, sha1_hex, sha256_hex = client.download_image(tile0.image_url('max'), local_path, timeout=240)
			print(
				f'DOWNLOADED [{order_num:02d}/{len(BATCH8_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'pool': spec.pool,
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
			f'UPLOADED [{order_num:02d}/{len(BATCH8_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) '
			f'in {time.time() - t_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'idx': spec.idx,
			'pool': spec.pool,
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
	print(f'BATCH 8 COMPLETE: {uploaded_count} uploaded', flush=True)


if __name__ == '__main__':
	main()

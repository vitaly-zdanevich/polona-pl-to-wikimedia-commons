'''Download full-resolution IIIF scans and upload Polona.pl Batch 3 (13 archival Belarusian photographs 1898-1927 + 8 classic Belarusian first-edition covers 1517-1925) to Wikimedia Commons.

Saves deterministic receipts to `batch3_receipts.json` and checks exact SHA-1
before every upload.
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
POOLS_MAP = {
	'b3': Path('downloads/batch3_belarus_photos/meta.json'),
	'3b': Path('downloads/batch3b_belarus_photos/meta.json'),
	'b4': Path('downloads/batch4_belarusian_print/meta.json'),
	'4b': Path('downloads/batch4b_belarusian_classics/meta.json'),
	'4c': Path('downloads/batch4c_belarusian_first_editions/meta.json'),
}
FULL_DIR = Path('downloads/batch3_full')
RECEIPTS_PATH = Path('batch3_receipts.json')


@dataclass(frozen=True)
class CuratedItem:
	'''Curated upload specification for one Polona Batch 3 photograph or book cover.'''

	source_pool: str
	idx: int
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	tile_index: int = 0
	author_override: str = ''
	date_override: str = ''
	author_death_years: dict[str, int] | None = None
	is_polish_photo_no_notice: bool = False
	anonymous_published_country: str = ''


BATCH3_ITEMS: tuple[CuratedItem, ...] = (
	# --- 13 Zero-Duplicate Archival Belarusian Photographs (1898-1927) ---
	CuratedItem(
		source_pool='b3',
		idx=1,
		stem='Transporting floorboards by boat on the flooded Lan River near Ludwikow, May 1927 (Polona F.14266-II)',
		description_en='Archival photograph of transporting wooden floorboards by boat across the flooded Łań River to the Border Protection Corps battalion in Ludwików (Polesie, Belarus), May 1927.',
		description_be='Архіўны фотаздымак перавозкі дошак лодкамі па разлітай рацэ Лань да батальёна ў Людвікове (Палессе, Беларусь), май 1927 года.',
		categories=('1927 in Belarus',),
		date_override='May 1927',
		is_polish_photo_no_notice=True,
	),
	CuratedItem(
		source_pool='b3',
		idx=14,
		stem='Stankiewicz manor house porch with family in Hory, 1899 photograph by Wladyslaw Zahorski (Polona F.25767)',
		description_en='1899 photograph of the wooden manor porch with family and children on the Stankiewicz estate in Hory (Góry, Belarus), photographed by Władysław Zahorski (1858–1927).',
		description_be='Фотаздымак 1899 года ганка сядзібнага дома Станкевічаў у Гарах (Беларусь) з сям’ёй і дзецьмі, аўтар Уладзіслаў Загорскі (1858–1927).',
		categories=('Władysław Zahorski', '1899 in Belarus'),
		author_override='{{Creator:Władysław Zahorski}}',
		date_override='1899',
	),
	CuratedItem(
		source_pool='b3',
		idx=20,
		stem='Haymaking on the Stankiewicz estate in Hory, 1899 photograph (Polona F.25754)',
		description_en='1899 archival photograph of peasants haymaking on the Stankiewicz estate in Hory (Góry, Belarus).',
		description_be='Архіўны фотаздымак 1899 года сенакосу ў маёнтку Станкевічаў у Гарах (Беларусь).',
		categories=('1899 in Belarus',),
		date_override='1899',
	),
	CuratedItem(
		source_pool='b3',
		idx=25,
		stem='Lasnaja (Lesna) railway station architectural ground-floor plan, ca. 1925 (Polona F.17935-AFF.III-44)',
		description_en='Photographic reproduction of the architectural ground-floor plan (scale 1:100) of the interwar railway station in Laśnaja (Leśna, Baranavičy District, Brest Region, Belarus), ca. 1925.',
		description_be='Фотарэпрадукцыя архітэктурнага плана першага паверха (маштаб 1:100) чыгуначнай станцыі Лясная (Баранавіцкі раён, Брэсцкая вобласць, Беларусь), каля 1925 года.',
		categories=('Baranavičy District', 'Railway stations in Belarus', '1925 in Belarus'),
		date_override='ca. 1925',
		is_polish_photo_no_notice=True,
	),
	CuratedItem(
		source_pool='3b',
		idx=4,
		tile_index=1,
		stem='Baroque vault interior of the Church of Saint Jude Thaddeus in Lucaj, ca. 1911 photograph (Polona F.59985-IIIA)',
		description_en='Circa 1911 archival photograph of the baroque painted vault and pilasters inside the Catholic Church of Saint Jude Thaddeus in Łučaj (Pastavy District, Viciebsk Region, Belarus).',
		description_be='Архіўны фотаздымак каля 1911 года барочных скляпенняў і пілястраў у інтэр’еры касцёла Святога Тадэвуша ў Лучаі (Пастаўскі раён, Віцебская вобласць, Беларусь).',
		categories=('Church of Saint Thaddaeus in Lučaj',),
		date_override='ca. 1911',
		anonymous_published_country='BY',
	),
	CuratedItem(
		source_pool='3b',
		idx=5,
		stem='Old oak tree on the Stankiewicz estate in Hory, 1898 photograph by Wladyslaw Zahorski (Polona F.25776)',
		description_en='1898 photograph of an ancient oak tree on the Stankiewicz estate in Hory (Góry, Belarus), photographed by Władysław Zahorski (1858–1927).',
		description_be='Фотаздымак 1898 года старога дуба ў маёнтку Станкевічаў у Гарах (Беларусь), аўтар Уладзіслаў Загорскі (1858–1927).',
		categories=('Władysław Zahorski', '1898 in Belarus'),
		author_override='{{Creator:Władysław Zahorski}}',
		date_override='1898',
	),
	CuratedItem(
		source_pool='3b',
		idx=13,
		stem='Column of World War I refugees near Sluck, 1915 photograph (Polona F.90705)',
		description_en='1915 archival World War I photograph showing a column of horse-drawn carts of civilian refugees (bieżeństwo) moving near Sluck (Minsk Region, Belarus).',
		description_be='Архіўны фотаздымак часоў Першай сусветнай вайны 1915 года: калона абозаў бежанцаў каля Слуцка (Мінская вобласць, Беларусь).',
		categories=('Sluck', '1915 in Belarus', 'Poland in World War I'),
		date_override='1915',
		anonymous_published_country='BY',
	),
	CuratedItem(
		source_pool='3b',
		idx=18,
		stem='Construction of military settlers colony in Viercialiski (Hrodna District), June 1922 photograph (Polona F.14274-II)',
		description_en='Archival photograph showing the construction of military settlers\' farmsteads (osadnictwo wojskowe, plots 13–20) in Vierciališki (Wiercieliszki, Hrodna District, Belarus), photographed up to 25 June 1922.',
		description_be='Архіўны фотаздымак будаўніцтва ваенных асадніцкіх гаспадарак (надзелы 13–20) у Верцялішках (Гродзенскі раён, Беларусь), чэрвень 1922 года.',
		categories=('Vierciališki', 'Hrodna District', '1922 in Belarus'),
		date_override='June 1922',
		is_polish_photo_no_notice=True,
	),
	CuratedItem(
		source_pool='3b',
		idx=22,
		stem='Young peasant woman with wooden rake near Halsany, 1899 ethnographic photograph by Wladyslaw Zahorski (Polona F.25789)',
		description_en='1899 ethnographic portrait of a young peasant woman in traditional dress holding a wooden rake near Halšany (Holszany, Ašmiany District, Hrodna Region, Belarus), photographed by Władysław Zahorski (1858–1927).',
		description_be='Этнаграфічны фотапартрэт 1899 года маладой сялянкі ў традыцыйным строі з драўлянымі граблямі каля Гальшан (Ашмянскі раён, Гродзенская вобласць, Беларусь), аўтар Уладзіслаў Загорскі (1858–1927).',
		categories=('Haĺšany', 'Ašmiany District', 'Władysław Zahorski', '1899 in Belarus'),
		author_override='{{Creator:Władysław Zahorski}}',
		date_override='1899',
	),
	CuratedItem(
		source_pool='3b',
		idx=23,
		stem='Great Fire in Brest-Litovsk during the 1915 World War I retreat (Polona F.90641)',
		description_en='1915 archival World War I photograph of the great fire and smoldering ruins of Brest-Litovsk (Brest, Belarus) during the Great Retreat of August 1915.',
		description_be='Архіўны фотаздымак 1915 года пажару ў Брэст-Літоўску падчас Першай сусветнай вайны (жнівень 1915 года).',
		categories=('Brest (Belarus)', '1915 in Belarus', 'Poland in World War I'),
		date_override='1915',
		anonymous_published_country='BY',
	),
	CuratedItem(
		source_pool='3b',
		idx=25,
		stem='Polish Red Cross aid station in Voucyn, 1915 World War I photograph (Polona F.90570)',
		description_en='1915 archival World War I photograph of a Red Cross aid station cottage along a village road in Voŭčyn (Wołczyn, Kamianiec District, Brest Region, Belarus).',
		description_be='Архіўны фотаздымак 1915 года дома аддзялення Чырвонага Крыжа ў Воўчыне (Камянецкі раён, Брэсцкая вобласць, Беларусь) падчас Першай сусветнай вайны.',
		categories=('Voŭčyn', 'Kamieniec District', '1915 in Belarus', 'Poland in World War I'),
		date_override='1915',
		anonymous_published_country='BY',
	),
	CuratedItem(
		source_pool='3b',
		idx=28,
		stem='Pinsk railway station architectural ground-floor plan, ca. 1923 (Polona F.17951-AFF.III-44)',
		description_en='Photographic reproduction of the architectural ground-floor plan for the interwar Pinsk railway station building (Brest Region, Belarus), ca. 1923.',
		description_be='Фотарэпрадукцыя архітэктурнага плана першага паверха будынка чыгуначнага вакзала ў Пінску (Брэсцкая вобласць, Беларусь), каля 1923 года.',
		categories=('Pinsk', 'Railway stations in Pinsk District', 'Railway stations in Belarus'),
		date_override='ca. 1923',
		is_polish_photo_no_notice=True,
	),
	CuratedItem(
		source_pool='3b',
		idx=29,
		stem='Park pond on the Stankiewicz estate in Hory, 1899 photograph (Polona F.25759-AFF.IV-11)',
		description_en='1899 archival photograph of the landscaped park pond on the Stankiewicz estate in Hory (Góry, Belarus).',
		description_be='Архіўны фотаздымак 1899 года паркавай сажалкі ў маёнтку Станкевічаў у Гарах (Беларусь).',
		categories=('1899 in Belarus',),
		date_override='1899',
	),
	# --- 8 Classic Belarusian Literary First-Edition Covers & Imprints (1517-1925) ---
	CuratedItem(
		source_pool='4c',
		idx=12,
		stem='Biblia Ruska by Francysk Skaryna (Prague, 1517-1519) - leaf from the Jagiellonian Library copy (Polona BJ St. Dr. Cim. 5490)',
		description_en='High-resolution archival scan of a printed leaf from "Biblia Ruska" (Book of Genesis / Бытие), translated and printed in Prague in 1517–1519 by pioneering Belarusian printer Francysk Skaryna (ca. 1490–1551); held at the Jagiellonian Library, Kraków.',
		description_be='Архіўны скан высокага разрознення старонкі «Бібліі Рускай» (Кніга Быцця), перакладзенай і надрукаванай у Празе ў 1517–1519 гадах Францыскам Скарынам; з фондаў Ягелонскай бібліятэкі ў Кракаве.',
		categories=('Francysk Skaryna', 'Belarusian books', '16th-century books'),
		author_override='Francysk Skaryna (ca. 1490–1551)',
		date_override='1517–1519',
	),
	CuratedItem(
		source_pool='b4',
		idx=6,
		stem='Pan Tadeusz in Belarusian translated by Alaksandar Jelski (Lwow, 1892 first edition title page) (Polona 113.494)',
		description_en='Title page of the first edition of Book I of Adam Mickiewicz\'s "Pan Tadeusz" translated into Belarusian ("Pan Tadeusz. Paemat Adama Mickiewicza... pierakłaŭ na biełaruskuju haworku A. J." — Alaksandar Jelski, 1834–1916), Lwów, 1892.',
		description_be='Тытульны аркуш першага выдання кнігі 1 паэмы Адама Міцкевіча «Пан Тадэвуш» у перакладзе на беларускую мову Аляксандра Ельскага (1834–1916), Львоў, 1892 год.',
		categories=('Pan Tadeusz', 'Adam Mickiewicz', 'Belarusian books', '1892 books'),
		author_override='{{Creator:Adam Mickiewicz}}; translated by Alaksandar Jelski (1834–1916)',
		date_override='1892',
		author_death_years={'Mickiewicz, Adam (1798-1855)': 1916},
	),
	CuratedItem(
		source_pool='b4',
		idx=11,
		stem='Hutarki ab haspadarcy (Nasa Niva edition, Wilno 1909 cover) (Polona 324.885)',
		description_en='Front cover of the 1909 Belarusian Łacinka agricultural booklet "Hutarki ab haspadarcy" by Antoni Sempołowski (1847–1936), translated by Antoś Asina (A. Karnicki), published by Wydawnictwo "Našaj Niwy" (no. 9), printed by M. Kuchta, Wilno, 1909.',
		description_be='Вокладка беларускай лацінкавай брашуры «Hutarki ab haspadarcy» Антонія Сямпалоўскага ў перакладзе Антося Асіны (А. Карніцкага), выдавецтва «Нашай Нівы» (№ 9), Вільня, 1909 год.',
		categories=('Nasha Niva', 'Belarusian books', '1909 books'),
		author_override='Antoni Sempołowski (1847–1936); translated by A. Karnicki',
		date_override='1909',
	),
	CuratedItem(
		source_pool='4c',
		idx=10,
		stem='Dzie dusy (Dzvie dusy) by Maksim Harecki, Wilno 1919 first edition cover (Polona 236.392)',
		description_en='Front cover of the 1919 first edition of the landmark Belarusian novella "Dzvie dušy" (Дзьве душы) by Maksim Harecki (1893–1938), Wilno, 1919.',
		description_be='Вокладка першага выдання аповесці Максіма Гарэцкага (1893–1938) «Дзьве душы», Вільня, 1919 год.',
		categories=('Books by Maksim Harecki', 'Maksim Harecki', 'Belarusian books', '1919 books'),
		author_override='{{Creator:Maksim Harecki}}',
		date_override='1919',
	),
	CuratedItem(
		source_pool='4b',
		idx=11,
		stem='Anton (Abrazy zyccia) by Maksim Harecki, Wilno 1919 first edition cover (Polona 540.959)',
		description_en='Front cover of the 1919 first edition of "Anton (Abrazy žyćcia)" by Maksim Harecki (1893–1938), printed by Švyturys press, Wilno, 1919.',
		description_be='Вокладка першага выдання кнігі Максіма Гарэцкага (1893–1938) «Антон (Абразы жыцьця)», Вільня, друкарня «Швітурыс», 1919 год.',
		categories=('Books by Maksim Harecki', 'Maksim Harecki', 'Belarusian books', '1919 books'),
		author_override='{{Creator:Maksim Harecki}}',
		date_override='1919',
	),
	CuratedItem(
		source_pool='b4',
		idx=12,
		stem='Historyja bielaruskaje litaratury by Maksim Harecki, Wilno 1920 first edition cover (Polona 524.828)',
		description_en='Front cover of the 1920 first edition of "Historyja biełaruskaje litaratury" (Гісторыя беларускае літэратуры) — the first systematic history of Belarusian literature, by Maksim Harecki (1893–1938), Wilno, 1920.',
		description_be='Вокладка першага выдання працы Максіма Гарэцкага (1893–1938) «Гісторыя беларускае літэратуры», Вільня, 1920 год.',
		categories=('Books by Maksim Harecki', 'Maksim Harecki', 'Belarusian books', '1920 books'),
		author_override='{{Creator:Maksim Harecki}}',
		date_override='1920',
	),
	CuratedItem(
		source_pool='4b',
		idx=10,
		stem='Maje kolady by Alies Harun, Wilno 1920 first edition cover (Polona 1.564.113)',
		description_en='Front cover of the 1920 first edition of "Maje kolady" (Мае коляды) by Belarusian poet Aleś Harun (Alaksandar Prušynski, 1887–1920), published by U. Znamjaroŭski, printed by Cooperative Society "Druk", Wilno, 1920.',
		description_be='Вокладка першага выдання кнігі Алеся Гаруна (1887–1920) «Мае коляды», выдавецтва У. Знамяроўскага, друкарня «Друк», Вільня, 1920 год.',
		categories=('Books by Alieś Harun', 'Alieś Harun', 'Belarusian books', '1920 books'),
		author_override='{{Creator:Alieś Harun}}',
		date_override='1920',
	),
	CuratedItem(
		source_pool='4c',
		idx=11,
		stem='Doktar Francisak Skaryna - piersy drukar bielaruski by Adam Stankievic, Wilno 1925 cover (Polona 500.058)',
		description_en='Front cover of the 1925 Belarusian Łacinka monograph "Doktar Francišak Skaryna — pieršy drukar biełaruski (1525–1925)" by Adam Stankievič (1882–1949), published by "Krynica", Wilno, 1925.',
		description_be='Вокладка кнігі Адама Станкевіча (1882–1949) «Doktar Francišak Skaryna — pieršy drukar biełaruski (1525–1925)», выдавецтва «Крыніца», Вільня, 1925 год.',
		categories=('Books by Adam Stankievič', 'Adam Stankievič', 'Francysk Skaryna', 'Belarusian books', '1925 books'),
		author_override='Adam Stankievič (1882–1949)',
		date_override='1925',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 3 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 3 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
	'''Download full archival scans and upload all curated Batch 3 items sequentially.'''
	pools = {
		k: {int(r['idx']): r for r in json.loads(p.read_text(encoding='utf-8'))}
		for k, p in POOLS_MAP.items()
	}
	client = PolonaClient()
	FULL_DIR.mkdir(parents=True, exist_ok=True)

	receipts = load_receipts()
	done_oids = {str(r['object_id']) for r in receipts if r.get('status') in ('uploaded', 'skipped_sha1')}

	for spec in BATCH3_ITEMS:
		raw_row = pools[spec.source_pool][spec.idx]
		rec = parse_search_hit(raw_row['raw_search_hit'], raw_row['raw_object_json'])
		if rec.object_id in done_oids:
			print(f'SKIP already processed {spec.source_pool}#{spec.idx:02d} {rec.object_id}', flush=True)
			continue

		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=spec.author_death_years,
			is_polish_photo_no_notice=spec.is_polish_photo_no_notice,
			anonymous_published_country=spec.anonymous_published_country,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected {spec.source_pool}#{spec.idx:02d} ({rec.title}): {decision.reason}')

		tile = rec.tiles[spec.tile_index]
		local_path = FULL_DIR / f'{spec.source_pool}_{spec.idx:02d}_t{spec.tile_index}_{rec.object_id[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10000:
			raw_bytes = local_path.read_bytes()
			sha1_hex = hashlib.sha1(raw_bytes).hexdigest()
			sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.time()
			raw_bytes, sha1_hex, sha256_hex = client.download_image(tile.image_url('max'), local_path, timeout=240)
			print(
				f'DOWNLOADED {spec.source_pool}#{spec.idx:02d} (t{spec.tile_index}) '
				f'{len(raw_bytes) / 1048576:.2f} MiB in {time.time() - t0:.1f}s',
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
			page_index=spec.tile_index,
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
			f'UPLOADED {spec.source_pool}#{spec.idx:02d} -> {uploaded["title"]} ({uploaded["width"]}x{uploaded["height"]}, '
			f'{uploaded["size"] / 1048576:.2f} MiB) in {time.time() - t_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'pool': spec.source_pool,
			'idx': spec.idx,
			'tile_index': spec.tile_index,
			'object_id': rec.object_id,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.page_url(spec.tile_index),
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

	print(f'BATCH 3 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	main()

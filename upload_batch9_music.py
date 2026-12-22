'''Download full-resolution IIIF scans and upload Polona.pl Batch 9 (20 archival 1824-1880 Belarusian/Polish-Lithuanian sheet music title pages by Oginski, Orda, and Moniuszko) to Wikimedia Commons.

Saves deterministic upload receipts to `batch9_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch9_press_culture/meta.json')
FULL_DIR = Path('downloads/batch9_full')
RECEIPTS_PATH = Path('batch9_receipts.json')

COMPOSER_DEATH_YEARS: dict[str, int] = {
	'Ogiński, Michał Kleofas (1765-1833)': 1833,
	'Ogiński, Michał Kleofas (1765-1833). Kompozytor': 1833,
	'Orda, Napoleon (1807-1883)': 1883,
	'Moniuszko, Stanisław (1819-1872)': 1872,
	'Moniuszko, Stanisław (1819-1872). Kompozytor': 1872,
}


@dataclass(frozen=True)
class CuratedBatch9Item:
	'''Curated upload specification for one Polona Batch 9 19th-century sheet music title page.'''

	idx: int  # 1-based index in meta['music']
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	author_override: str
	date_override: str


BATCH9_ITEMS: tuple[CuratedBatch9Item, ...] = (
	CuratedBatch9Item(
		idx=3,
		stem='Michal Kleofas Oginski - Collection de Polonaises pour le Piano Forte, title page with portrait (Warsaw, ca. 1826, Polona Mus.III.127.320 Cim.)',
		description_en='Ca. 1826 first-edition sheet music title page of "Collection de Polonaises composées pour le Piano Forte par le Prince M. Ogiński" with a lithograph portrait of Michał Kleofas Ogiński (1765–1833), published by A. Brzezina, Warsaw.',
		description_be='Тытульная старонка прыжыццёвага нотнага выдання «Collection de Polonaises composées pour le Piano Forte par le Prince M. Ogiński» з літаграфічным партрэтам Міхала Клеафаса Агінскага (1765–1833), выдавецтва А. Бжэзіны, Варшава, каля 1826 года.',
		categories=('Michał Kleofas Ogiński', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='ca. 1826',
	),
	CuratedBatch9Item(
		idx=5,
		stem='Michal Kleofas Oginski - 2 Walzers pour le piano-forte, title page (Florence, 1824, Polona BJ Muz. 893 III)',
		description_en='1824 lifetime sheet music title page of "2 Walzers composées pour le Piano-Forte par M. O." by Michał Kleofas Ogiński (1765–1833), published by Joseph Lorenzi, Florence, 1824.',
		description_be='Тытульная старонка прыжыццёвага нотнага выдання «2 Walzers composées pour le Piano-Forte par M. O.» Міхала Клеафаса Агінскага (1765–1833), выдавецтва Джузэпэ Ларэнцы, Фларэнцыя, 1824 год.',
		categories=('Michał Kleofas Ogiński', 'Waltzes', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='1824',
	),
	CuratedBatch9Item(
		idx=9,
		stem='Michal Kleofas Oginski - Romanza Odi di un uom che muore, title page (Milan, 1827, Polona BJ Muz. 896 III)',
		description_en='1827 lifetime sheet music title page of "Romanza: Odi di un uom che muore" by Michał Kleofas Ogiński (1765–1833), published by Giovanni Ricordi, Milan and Florence, 1827.',
		description_be='Тытульная старонка прыжыццёвага нотнага выдання «Romanza: Odi di un uom che muore» Міхала Клеафаса Агінскага (1765–1833), выдавецтва Рыкордзі, Мілан і Фларэнцыя, 1827 год.',
		categories=('Michał Kleofas Ogiński', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='1827',
	),
	CuratedBatch9Item(
		idx=8,
		stem='Michal Kleofas Oginski - Polonaise favorite pour piano forte, title page (Offenbach, ca. 1835, Polona Mus.II.20.880 Cim.)',
		description_en='Ca. 1835 engraved sheet music title page of "Polonaise favorite pour Piano-Forte composée par Mr. le Comte d\'Oginsky" by Michał Kleofas Ogiński (1765–1833), published by Johann André, Offenbach am Main.',
		description_be='Гравіраваная тытульная старонка нотнага выдання «Polonaise favorite pour Piano-Forte composée par Mr. le Comte d\'Oginsky» Міхала Клеафаса Агінскага (1765–1833), Офенбах-на-Майне, каля 1835 года.',
		categories=('Michał Kleofas Ogiński', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='ca. 1835',
	),
	CuratedBatch9Item(
		idx=4,
		stem='Michal Kleofas Oginski - Vier National Polonoisen fur das Piano-Forte, title page (Prague, 1844, Polona BJ Muz. 2199 III)',
		description_en='1844 sheet music title page of "Vier National Polonoisen für das Piano-Forte componirt vom Grafen Oginsky" by Michał Kleofas Ogiński (1765–1833), published by Marco Berra, Prague, 1844.',
		description_be='Тытульная старонка нотнага выдання «Vier National Polonoisen für das Piano-Forte componirt vom Grafen Oginsky» Міхала Клеафаса Агінскага (1765–1833), Прага, 1844 год.',
		categories=('Michał Kleofas Ogiński', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='1844',
	),
	CuratedBatch9Item(
		idx=7,
		stem='Michal Kleofas Oginski - Cztery ulubione polonezy No. 4, illustrated title page (Warsaw, ca. 1860, Polona Mus.III.154.988)',
		description_en='Ca. 1860 illustrated sheet music title page of "Cztery ulubione polonezy skomponowane na fortepian przez Xięcia Michała Ogińskiego, No. 4" showing a couple dancing a polonaise, published by J. Kaufmann, Warsaw.',
		description_be='Ілюстраваная тытульная старонка нотнага выдання «Cztery ulubione polonezy skomponowane na fortepian przez Xięcia Michała Ogińskiego, No. 4» з выявай пары ў танцы паланэз, Варшава, каля 1860 года.',
		categories=('Michał Kleofas Ogiński', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='ca. 1860',
	),
	CuratedBatch9Item(
		idx=11,
		stem='Michal Kleofas Oginski - Seize polonaises favorites pour piano a 4 mains, title page (Kyiv, ca. 1870, Polona BJ Muz. 2661 III)',
		description_en='Ca. 1870 ornate illustrated sheet music title page of "Polonaises favorites" (16 polonaises for piano four hands) by Michał Kleofas Ogiński (1765–1833), published by Leon Idzikowski, Kyiv.',
		description_be='Аздобленная тытульная старонка нотнага выдання «Polonaises favorites» (16 паланэзаў для фартэпіяна ў чатыры рукі) Міхала Клеафаса Агінскага (1765–1833), выдавецтва Л. Ідзікоўскага, Кіеў, каля 1870 года.',
		categories=('Michał Kleofas Ogiński', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='ca. 1870',
	),
	CuratedBatch9Item(
		idx=1,
		stem='Michal Kleofas Oginski - Douze Polonaises pour le pianoforte No. 2, Vilnius portrait edition (ca. 1880, Polona Mus.III.98.230)',
		description_en='Ca. 1880 Vilnius sheet music title page of "Douze Polonaises pour le pianoforte, No. 2" with a lithograph portrait of Michał Kleofas Ogiński (1765–1833), published by Maurycy Orgelbrand, Vilnius.',
		description_be='Віленская тытульная старонка нотнага выдання «Douze Polonaises pour le pianoforte, No. 2» з літаграфічным партрэтам Міхала Клеафаса Агінскага (1765–1833), выдавецтва М. Аргельбранда, Вільня, каля 1880 года.',
		categories=('Michał Kleofas Ogiński', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='ca. 1880',
	),
	CuratedBatch9Item(
		idx=10,
		stem='Michal Kleofas Oginski - Les Adieux a la Patrie (Polonaise celebre), title page (Krakow and Leipzig, ca. 1880, Polona Mus.III.73.312)',
		description_en='Ca. 1880 sheet music title page of "Les Adieux à la Patrie. Polonaise célèbre par le Prince Michel Ogiński" (Polonaise in A minor, Farewell to the Homeland), published by J. Wildt, Kraków / C. Schulze, Leipzig.',
		description_be='Тытульная старонка нотнага выдання знакамітага паланэза «Развітанне з Радзімай» («Les Adieux à la Patrie») Міхала Клеафаса Агінскага (1765–1833), Кракаў — Лейпцыг, каля 1880 года.',
		categories=('Michał Kleofas Ogiński', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833)',
		date_override='ca. 1880',
	),
	CuratedBatch9Item(
		idx=12,
		stem='Michal Kleofas Oginski and Stanislaw Moniuszko - Six Polonaises transcrites pour le piano, Vilnius title page (ca. 1880, Polona Mus.III.81.446 Cim.)',
		description_en='Ca. 1880 Vilnius sheet music title page of "Six Polonaises du Prince Michel Ogiński transcrites pour le piano par Stanislas Moniuszko" (dedicated to Franz Liszt), published by Józef Zawadzki, Vilnius.',
		description_be='Віленская тытульная старонка нотнага выдання «Six Polonaises du Prince Michel Ogiński transcrites pour le piano par Stanislas Moniuszko» (пералажэнне Станіслава Манюшкі, прысвечанае Ферэнцу Лісту), выдавецтва Ю. Завадскага, Вільня, каля 1880 года.',
		categories=('Michał Kleofas Ogiński', 'Stanisław Moniuszko', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Michał Kleofas Ogiński (1765–1833); transcribed by Stanisław Moniuszko (1819–1872)',
		date_override='ca. 1880',
	),
	CuratedBatch9Item(
		idx=14,
		stem='Napoleon Orda - La Cellule Polonaise pour le piano, Hrodna title page (1866, Polona Mus.III.111.064 Cim.)',
		description_en='1866 Hrodna (Grodno) sheet music title page of "La Cellule: Polonaise pour le piano composée et dédiée à ma femme Irène par Napoléon Orda" (1807–1883), published by Joseph Zagajewski, Hrodna (Grodno, Belarus), 1866.',
		description_be='Гродзенская тытульная старонка нотнага выдання «La Cellule: Polonaise pour le piano» Напалеона Орды (1807–1883), прысвечанага яго жонцы Ірэне; выдавецтва Юзафа Загаеўскага, Гродна (Беларусь), 1866 год.',
		categories=('Napoleon Orda', 'Polonaise', 'Historical images of Hrodna', 'Hrodna', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus'),
		author_override='Napoleon Orda (1807–1883)',
		date_override='1866',
	),
	CuratedBatch9Item(
		idx=13,
		stem='Napoleon Orda - Deux Polonaises pour le piano op. 10, Paris title page (ca. 1840, Polona Mus.III.128.982 Cim.)',
		description_en='Ca. 1840 Paris first-edition sheet music title page of "Deux Polonaises pour le piano, op. 10" by Napoleon Orda (1807–1883), dedicated to Madame Barbara Pietraszko, published by Chabal, Paris.',
		description_be='Парыжская тытульная старонка першага нотнага выдання «Deux Polonaises pour le piano, op. 10» Напалеона Орды (1807–1883), выдавецтва Chabal, Парыж, каля 1840 года.',
		categories=('Napoleon Orda', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Napoleon Orda (1807–1883)',
		date_override='ca. 1840',
	),
	CuratedBatch9Item(
		idx=18,
		stem='Napoleon Orda - Trois Mazurkas pour le piano forte op. 4, Paris title page (ca. 1840, Polona Mus.III.128.983 Cim.)',
		description_en='Ca. 1840 Paris first-edition sheet music title page of "Trois Mazurkas pour le piano forte, op. 4" by Napoleon Orda (1807–1883), published by Chabal, Paris.',
		description_be='Парыжская тытульная старонка першага нотнага выдання «Trois Mazurkas pour le piano forte, op. 4» Напалеона Орды (1807–1883), выдавецтва Chabal, Парыж, каля 1840 года.',
		categories=('Napoleon Orda', 'Mazurkas', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Napoleon Orda (1807–1883)',
		date_override='ca. 1840',
	),
	CuratedBatch9Item(
		idx=15,
		stem='Napoleon Orda - Polonez odbijany na fortepian, title page (Warsaw, 1860-1875, Polona BJ Muz. 506 III)',
		description_en='1860–1875 sheet music title page of "Polonez odbijany na fortepian" by Napoleon Orda (1807–1883), dedicated to Countess Maria née Sapieha Branicka, published by Gustaw Sennewald, Warsaw.',
		description_be='Тытульная старонка нотнага выдання «Polonez odbijany na fortepian» Напалеона Орды (1807–1883), прысвечанага графіні Марыі з Сапегаў Браніцкай; выдавецтва Г. Сеневальда, Варшава, 1860–1875 гады.',
		categories=('Napoleon Orda', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Napoleon Orda (1807–1883)',
		date_override='1860–1875',
	),
	CuratedBatch9Item(
		idx=20,
		stem='Napoleon Orda - Polonez posuwisty na fortepian, title page (Warsaw, 1873, Polona BJ Muz. 504 III)',
		description_en='1873 sheet music title page of "Polonez posuwisty na fortepian" by Napoleon Orda (1807–1883), dedicated to Julia née Princess Drucka-Lubecka Pusłowska, published by Gustaw Sennewald, Warsaw, 1873.',
		description_be='Тытульная старонка нотнага выдання «Polonez posuwisty na fortepian» Напалеона Орды (1807–1883), прысвечанага Юліі з князёў Друцкіх-Любецкіх Пуслоўскай; Варшава, 1873 год.',
		categories=('Napoleon Orda', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Napoleon Orda (1807–1883)',
		date_override='1873',
	),
	CuratedBatch9Item(
		idx=23,
		stem='Napoleon Orda - Zorza polnocna 4go lutego polonez na fortepian, title page (Warsaw, 1872, Polona BJ Muz. 505 III)',
		description_en='1872 sheet music title page of "Zorza północna 4go lutego: polonez na fortepian" by Napoleon Orda (1807–1883), published by Gustaw Sennewald, Warsaw, 1872.',
		description_be='Тытульная старонка нотнага выдання «Zorza północna 4go lutego: polonez na fortepian» Напалеона Орды (1807–1883), выдавецтва Г. Сеневальда, Варшава, 1872 год.',
		categories=('Napoleon Orda', 'Polonaise', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Napoleon Orda (1807–1883)',
		date_override='1872',
	),
	CuratedBatch9Item(
		idx=25,
		stem='Stanislaw Moniuszko - Widma sceny liryczne z poematu A. Mickiewicza Dziady, title page (Warsaw, 1865, Polona Mus.III.65.939 Cim.)',
		description_en='1865 first-edition sheet music title page of "Widma: sceny liryczne z poematu A. Mickiewicza Dziady" (Phantoms, lyrical scenes after Adam Mickiewicz\'s Dziady) by Stanisław Moniuszko (1819–1872), piano reduction by the composer, published by Gebethner i Wolff, Warsaw, 1865.',
		description_be='Тытульная старонка першага нотнага выдання кантаты «Прывіды» («Widma: sceny liryczne z poematu A. Mickiewicza Dziady») Станіслава Манюшкі (1819–1872) паводле паэмы Адама Міцкевіча «Дзяды», Варшава, 1865 год.',
		categories=('Stanisław Moniuszko', 'Adam Mickiewicz', 'Dziady', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Stanisław Moniuszko (1819–1872)',
		date_override='1865',
	),
	CuratedBatch9Item(
		idx=26,
		stem='Stanislaw Moniuszko - Lirnik wioskowy sielanka Wladyslawa Syrokomli, Vilnius title page (1858, Polona BJ Muz. 32434 III-4)',
		description_en='1858 Vilnius first-edition sheet music title page of "Lirnik wioskowy: sielanka Władysława Syrokomli" (four songs set to lyrics by Belarusian-born poet Władysław Syrokomla / Uładzisłaŭ Syrakomla) by Stanisław Moniuszko (1819–1872), published by Józef Zawadzki, Vilnius, 1858.',
		description_be='Віленская тытульная старонка першага нотнага выдання «Lirnik wioskowy: sielanka Władysława Syrokomli» Станіслава Манюшкі (1819–1872) на словы Уладзіслава Сыракомлі, выдавецтва Юзафа Завадскага, Вільня, 1858 год.',
		categories=('Stanisław Moniuszko', 'Władysław Syrokomla', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Stanisław Moniuszko (1819–1872)',
		date_override='1858',
	),
	CuratedBatch9Item(
		idx=31,
		stem='Stanislaw Moniuszko - Matysek gaweda W. Syrokomli, Vilnius title page (1857, Polona BJ Muz. 32434 III-11)',
		description_en='1857 Vilnius first-edition sheet music title page of "Matysek: gawęda W. Syrokomli" set to lyrics by Władysław Syrokomla (Uładzisłaŭ Syrakomla) by Stanisław Moniuszko (1819–1872), published by Józef Zawadzki, Vilnius, 1857.',
		description_be='Віленская тытульная старонка першага нотнага выдання «Matysek: gawęda W. Syrokomli» Станіслава Манюшкі (1819–1872) на словы Уладзіслава Сыракомлі, выдавецтва Юзафа Завадскага, Вільня, 1857 год.',
		categories=('Stanisław Moniuszko', 'Władysław Syrokomla', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Stanisław Moniuszko (1819–1872)',
		date_override='1857',
	),
	CuratedBatch9Item(
		idx=32,
		stem='Stanislaw Moniuszko - Piosnki sielskie Kukulka (z Piosnek wiesniaczych Jana Czeczota), Vilnius title page (ca. 1880, Polona Mus.III.63.144-2)',
		description_en='Ca. 1880 Vilnius sheet music title page of "Piosnki sielskie: Kukułka (z Piosnek wieśniaczych J. Czeczota)" from the Fifth Songbook by Stanisław Moniuszko (1819–1872), set to Belarusian folk-inspired lyrics collected by Jan Czeczot (Jan Čačot, 1796–1847), published by Józef Zawadzki, Vilnius.',
		description_be='Віленская тытульная старонка нотнага выдання «Piosnki sielskie: Kukułka» з пятага спеўніка Станіслава Манюшкі (1819–1872) на словы з «Сялянскіх песень» Яна Чачота (1796–1847), выдавецтва Юзафа Завадскага, Вільня, каля 1880 года.',
		categories=('Stanisław Moniuszko', 'Jan Czeczot', 'Title pages of sheet music', 'Sheet music', 'Music of Belarus', 'Music of Poland'),
		author_override='Stanisław Moniuszko (1819–1872)',
		date_override='ca. 1880',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 9 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 9 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full archival scans and upload all 20 curated Batch 9 sheet music title pages sequentially.'''
	meta = json.loads(META_PATH.read_text(encoding='utf-8'))
	music = meta['music']
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'already_exists'}}

	for seq, item in enumerate(BATCH9_ITEMS, 1):
		row = music[item.idx - 1]
		oid = row['object_id']
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		death_years = dict(COMPOSER_DEATH_YEARS)
		if item.idx == 12:
			# Transcribed by Stanislaw Moniuszko (1819-1872); use the later death year conservatively
			death_years['Ogiński, Michał Kleofas (1765-1833)'] = 1872
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=death_years,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{seq:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{seq:02d}/{len(BATCH9_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{seq:02d}/{len(BATCH9_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{seq:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=300)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{seq:02d}/{len(BATCH9_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{seq:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 9,
				'seq': seq,
				'idx': item.idx,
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
			description_be=item.description_be,
			categories=item.categories,
			page_index=0,
			use_artwork_template=False,
			author_override=item.author_override,
			date_override=item.date_override,
		)
		target_title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
		summary = (
			f'Upload archival public-domain 19th-century sheet music title page from Polona.pl '
			f'({width}×{height} px, {rec.call_number or rec.object_id}): {rec.title}'
		)

		t1 = time.monotonic()
		uploaded = commons_ops.upload_to_commons(
			local_path,
			target_title,
			wikitext,
			summary,
		)
		dt_up = time.monotonic() - t1
		print(
			f'UPLOADED [{seq:02d}/{len(BATCH9_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 9,
			'seq': seq,
			'idx': item.idx,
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
		print(f'BATCH 9 COMPLETE: {len([r for r in receipts if r["status"] == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

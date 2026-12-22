'''Embed verified Batch 7 high-resolution archival maps into zero-body-image Belarusian county Wikipedia articles.

Saves deterministic receipts to `wave4_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave4_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	heading: str
	filename: str
	caption: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='be-tarask',
		title='Нясьвіскі павет (1919—1939)',
		heading='== Дзеяпіс ==',
		filename='WIG 1-100000 tactical map - Niasviz (Nieswiez Pas 36 Slup 43), 1930 (Polona ZZK S-4 473 A).jpg',
		caption='Тактычная карта WIG 1:100 000: Нясьвіж і Нясьвіскі павет (1930)',
		summary='Дададзеная архіўная тактычная карта Нясьвіскага павету WIG (1930) з Вікісховішча',
	),
	WikiEmbed(
		lang='be',
		title='Драгічынскі павет',
		heading='== Адміністрацыйны падзел ==',
		filename='Drahicyn and Kobryn County (Q33 Drohiczyn, Kreis Kobryn), 1915 Prussian General Staff topographic map (Polona ZZK S-12 652 A).jpg',
		caption='Тапаграфічная карта Драгічына і ваколіц (1915)',
		summary='Дададзеная архіўная тапаграфічная карта Драгічына і ваколіц (1915) з Вікісховішча',
	),
	WikiEmbed(
		lang='uk',
		title='Слонімський повіт',
		heading='== Історія ==',
		filename='Three-verst topographic map XX-18 - Slonim and Vaukavysk Uyezds (Grodno Governorate), 1913 (Polona ZZK S-7 348 A).jpg',
		caption='Трьохверстна топографічна карта Слонімського та Волковиського повітів Гродненської губернії (1913)',
		summary='Додано архівну трьохверстну карту Слонімського повіту (1913) з Вікісховища',
	),
	WikiEmbed(
		lang='ru',
		title='Волковысский уезд',
		heading='== История ==',
		filename='Vaukavysk (P 29 Wolkowysk), 1915 Prussian General Staff topographic map (Polona ZZK S-31 474 A).jpg',
		caption='Топографическая карта Волковыска и Волковысского уезда (1915)',
		summary='Добавлена архивная топографическая карта Волковысского уезда (1915) с Викисклада',
	),
	WikiEmbed(
		lang='ru',
		title='Гродненский уезд',
		heading='== История ==',
		filename='Three-verst topographic map XVI-15 - Hrodna Uyezd (Grodno, Suwalki and Vilna Governorates), 1916 (Polona ZZK S-7 311 A).jpg',
		caption='Трёхвёрстная топографическая карта Гродненского уезда (1916)',
		summary='Добавлена архивная трёхвёрстная карта Гродненского уезда (1916) с Викисклада',
	),
	WikiEmbed(
		lang='ru',
		title='Кобринский уезд',
		heading='== История ==',
		filename='Kobryn (P33 Kobryn), 1914 Prussian General Staff topographic map (Polona ZZK S-28 796 A).jpg',
		caption='Топографическая карта Кобрина и Кобринского уезда (1914)',
		summary='Добавлена архивная топографическая карта Кобринского уезда (1914) с Викисклада',
	),
	WikiEmbed(
		lang='ru',
		title='Слонимский уезд',
		heading='== История ==',
		filename='Three-verst topographic map XX-18 - Slonim and Vaukavysk Uyezds (Grodno Governorate), 1913 (Polona ZZK S-7 348 A).jpg',
		caption='Трёхвёрстная топографическая карта Слонимского и Волковысского уездов Гродненской губернии (1913)',
		summary='Добавлена архивная трёхвёрстная карта Слонимского уезда (1913) с Викисклада',
	),
	WikiEmbed(
		lang='ru',
		title='Лидский уезд',
		heading='== История ==',
		filename='Three-verst topographic map XVIII-18 - Slonim and Lida Uyezds (Grodno and Vilna Governorates), 1915 (Polona ZZK S-7 327 A).jpg',
		caption='Трёхвёрстная топографическая карта Лидского и Слонимского уездов (1915)',
		summary='Добавлена архивная трёхвёрстная карта Лидского уезда (1915) с Викисклада',
	),
)


def main() -> None:
	'''Insert verified thumbnail embeds into target Wikipedia articles sequentially.'''
	receipts: list[dict[str, Any]] = json.loads(RECEIPTS_PATH.read_text(encoding='utf-8')) if RECEIPTS_PATH.exists() else []
	done = {(r['lang'], r['title']) for r in receipts}
	sites: dict[str, Any] = {}

	for item in EMBEDS:
		key = (item.lang, item.title)
		if key in done:
			print(f'SKIP already embedded {item.lang}:{item.title}', flush=True)
			continue
		if item.lang not in sites:
			sites[item.lang] = pywikibot.Site(item.lang, 'wikipedia')
		site = sites[item.lang]
		page = pywikibot.Page(site, item.title)
		text = page.text
		if item.filename in text:
			print(f'ALREADY PRESENT {item.lang}:{item.title}', flush=True)
			receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'already_present'})
			RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
			continue
		if item.heading not in text:
			raise RuntimeError(f'Heading {item.heading!r} not found in {item.lang}:{item.title}')
		file_ns = site.namespace(6)
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		new_text = text.replace(item.heading, f'{item.heading}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} -> {item.filename}', flush=True)
		receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'embedded'})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)
	print(f'WAVE 4 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

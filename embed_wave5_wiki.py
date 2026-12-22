'''Embed verified Batch 8 archival photographs and ethnographic watercolors into zero-body-image Wikipedia articles.

Saves deterministic receipts to `wave5_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave5_wiki_receipts.json')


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
		lang='be',
		title='Азяты',
		heading='== Славутасці ==',
		filename='Traditional Polesian black polished clay pottery from Aziaty (Oziaty, Kobryn County), ca. 1900 ethnographic watercolor (Polona R.5818-I).jpg',
		caption='Традыцыйная чорнадымленая кераміка з вёскі Азяты, этнаграфічны акварэльны малюнак (каля 1900)',
		summary='Дададзеная архіўная этнаграфічная акварэль керамікі з вёскі Азяты (каля 1900) з Вікісховішча',
	),
	WikiEmbed(
		lang='be-tarask',
		title='Азяты',
		heading='== Насельніцтва ==',
		filename='Traditional Polesian black polished clay pottery from Aziaty (Oziaty, Kobryn County), ca. 1900 ethnographic watercolor (Polona R.5818-I).jpg',
		caption='Традыцыйная чорнадымленая кераміка зь вёскі Азяты, этнаграфічны акварэльны малюнак (каля 1900)',
		summary='Дададзеная архіўная этнаграфічная акварэль керамікі зь вёскі Азяты (каля 1900) зь Вікісховішча',
	),
	WikiEmbed(
		lang='ru',
		title='Озяты',
		heading='== История ==',
		filename='Traditional Polesian black polished clay pottery from Aziaty (Oziaty, Kobryn County), ca. 1900 ethnographic watercolor (Polona R.5818-I).jpg',
		caption='Традиционная чернолощёная керамика из деревни Озяты, этнографическая акварель (около 1900)',
		summary='Добавлена архивная этнографическая акварель керамики из деревни Озяты (около 1900) с Викисклада',
	),
	WikiEmbed(
		lang='uk',
		title='Пінськ (станція)',
		heading='== Історія ==',
		filename='Architectural elevation design of Pinsk railway station building, 1923 (Polona F.17950-AFF.III-44).jpg',
		caption='Архітектурний проєкт фасаду будівлі залізничного вокзалу станції Пінськ (1923)',
		summary='Додано архівний архітектурний проєкт вокзалу станції Пінськ (1923) з Вікісховішча',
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
	print(f'WAVE 5 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

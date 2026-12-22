'''Embed verified Batch 9 Oginski Les Adieux a la Patrie sheet music title page into Wikipedia articles lacking sheet music illustrations.

Saves deterministic receipts to `wave6_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave6_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	anchor: str
	filename: str
	caption: str
	summary: str


OGINSKI_FILE = 'Michal Kleofas Oginski - Les Adieux a la Patrie (Polonaise celebre), title page (Krakow and Leipzig, ca. 1880, Polona Mus.III.73.312).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='be-tarask',
		title='Разьвітаньне з Радзімай',
		anchor='{{Слухаць',
		filename=OGINSKI_FILE,
		caption='Тытульная старонка нотнага выданьня «Les Adieux à la Patrie» Міхала Клеафаса Агінскага (каля 1880)',
		summary='Дададзеная архіўная тытульная старонка нотнага выданьня «Разьвітаньне з Радзімай» (каля 1880) зь Вікісховішча',
	),
	WikiEmbed(
		lang='uk',
		title='Прощання з Батьківщиною',
		anchor='== ',
		filename=OGINSKI_FILE,
		caption='Титульна сторінка нотного видання «Les Adieux à la Patrie» Міхала Клеофаса Оґінського (близько 1880)',
		summary='Додано архівну титульну сторінку нотного видання «Прощання з Батьківщиною» (бл. 1880) з Вікісховішча',
	),
	WikiEmbed(
		lang='pl',
		title='Pożegnanie Ojczyzny',
		anchor='== Kwestia autorstwa ==',
		filename=OGINSKI_FILE,
		caption='Strona tytułowa wydania nutowego „Les Adieux à la Patrie” Michała Kleofasa Ogińskiego (ok. 1880)',
		summary='Dodano archiwalną stronę tytułową wydania nutowego „Pożegnania Ojczyzny” (ok. 1880) z Wikimedia Commons',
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
		file_ns = site.namespace(6)
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		if item.anchor == '{{Слухаць':
			new_text = text.replace('{{Слухаць', f'{embed_line}\n{{{{Слухаць', 1)
		elif item.anchor == '== ':
			idx = text.find('\n== ')
			if idx == -1:
				raise RuntimeError(f'No section heading found in {item.lang}:{item.title}')
			end_h = text.find('\n', idx + 1)
			new_text = text[:end_h + 1] + embed_line + '\n' + text[end_h + 1:]
		else:
			if item.anchor not in text:
				raise RuntimeError(f'Anchor {item.anchor!r} not found in {item.lang}:{item.title}')
			new_text = text.replace(item.anchor, f'{item.anchor}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} -> {item.filename}', flush=True)
		receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'embedded'})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)
	print(f'WAVE 6 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

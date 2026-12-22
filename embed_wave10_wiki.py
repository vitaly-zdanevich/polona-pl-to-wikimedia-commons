'''Embed verified Batch 14 world-heritage engravings and archival photographs into low-image Wikipedia articles.

Saves deterministic receipts to `wave10_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave10_wiki_receipts.json')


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
		lang='en',
		title='Nicolaes de Bruyn',
		heading='==Subjects from his own designs==',
		filename='Nicolaes de Bruyn - Landscape with four birds of prey (Pejzaz z czterema ptakami drapieznymi), 1594 Flemish engraving (Polona BJ Graf. I. 8997).jpg',
		caption='Landscape with four birds of prey, engraving by Nicolaes de Bruyn (1594)',
		summary='Add 1594 engraving by Nicolaes de Bruyn (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='uk',
		title='Едвард Тшемеський',
		heading='== Творчість ==',
		filename='Ossolineum National Institute in Lviv by Edward Trzemeski, 1894 archival photograph (Polona F.65201-II).jpg',
		caption='Будівля Оссолінеуму у Львові, фотографія Едварда Тшемеського (1894)',
		summary='Додано архівну фотографію Оссолінеуму у Львові (1894) роботи Едварда Тшемеського з Вікісховішча',
	),
	WikiEmbed(
		lang='pl',
		title='Most Mulwijski',
		heading='== Historia ==',
		filename='Giovanni Battista Piranesi - Veduta del Ponte Molle sul Tevere (Ponte Milvio, Rome), 1778 ultra-high-resolution etching (Polona BJ Graf. I. 11091).jpg',
		caption='Widok Mostu Mulwijskiego na akwaforcie Giovanniego Battisty Piranesiego (1778)',
		summary='Dodano archiwalną akwafortę G. B. Piranesiego (1778) z Wikimedia Commons',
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
	print(f'WAVE 10 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

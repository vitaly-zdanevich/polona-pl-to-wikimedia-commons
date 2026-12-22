'''Embed verified Batch 17 historical engravings into low-image Wikipedia articles (pl:Oblężenie Douai (1710), uk:Меддах).

Saves deterministic receipts to `wave13_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave13_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	anchor: str
	insert_before: bool
	filename: str
	caption: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='pl',
		title='Oblężenie Douai (1710)',
		anchor='== Zobacz też ==',
		insert_before=True,
		filename='Joseph de Montalegre - Siege of Douai in 1710 (Oblezenie Dovay), ca. 1715 copperplate engraving (Polona G.32225-WAF.365).jpg',
		caption='Oblężenie Douai (1710) na miedziorycie Josepha de Montalegre (ok. 1715)',
		summary='Dodano miedzioryt Josepha de Montalegre z ok. 1715 roku przedstawiający oblężenie Douai (Wikimedia Commons)',
	),
	WikiEmbed(
		lang='uk',
		title='Меддах',
		anchor='== Історія ==',
		insert_before=False,
		filename='John Joseph Jenkins - The Medak or Eastern story-teller (Constantinople), 1836 steel engraving (Polona T.XII-1260).jpg',
		caption='Меддах (східний оповідач) у Константинополі, гравюра Джона Джозефа Дженкінса (1836)',
		summary='Додано гравюру Дж. Дж. Дженкінса 1836 року із зображенням меддаха у Константинополі (Вікісховище)',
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
		if item.anchor not in text:
			raise RuntimeError(f'Anchor {item.anchor!r} not found in {item.lang}:{item.title}')
		file_ns = site.namespace(6)
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		if item.insert_before:
			new_text = text.replace(item.anchor, f'{embed_line}\n\n{item.anchor}', 1)
		else:
			new_text = text.replace(item.anchor, f'{item.anchor}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} -> {item.filename}', flush=True)
		receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'embedded'})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)
	print(f'WAVE 13 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

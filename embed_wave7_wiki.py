'''Embed verified Batch 11 18th-century printing-house title pages into zero/low-image Belarusian Wikipedia articles.

Saves deterministic receipts to `wave7_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave7_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	anchor: str
	filename: str
	caption: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='be',
		title='Гродзенская каралеўская друкарня',
		anchor="'''Гродзенская каралеўская друкарня'''",
		filename='Acte de Demarcation des Limites entre l Empire de Russie et le Royaume de Prusse, Hrodna Royal Printing House 1796 (Polona BJ St. Dr. 392492 III).jpg',
		caption='Тытульная старонка выдання Гродзенскай каралеўскай друкарні (1796)',
		summary='Дададзеная тытульная старонка выдання Гродзенскай каралеўскай друкарні (1796) з Вікісховішча',
	),
	WikiEmbed(
		lang='be',
		title='Нясвіжская друкарня (XVIII стагоддзе)',
		anchor="'''Нясвіжская друкарня'''",
		filename='Jan Hercyk - Brevis theoria motus corporum projectorum, Niasviz Radziwill Printing House 1766 (Polona SD XVIII.2.50).jpg',
		caption='Тытульная старонка фізічнага трактата «Brevis theoria motus corporum projectorum», надрукаванага ў Нясвіжскай друкарні (1766)',
		summary='Дададзеная тытульная старонка выдання Нясвіжскай друкарні XVIII ст. (1766) з Вікісховішча',
	),
	WikiEmbed(
		lang='be',
		title='Полацкая друкарня',
		anchor='== Выданні ==',
		filename='Kalendarz polocki na rok 1797, title page printed by Jesuit College Printing House in Polotsk (Polona SD XVIII.1.5).jpg',
		caption='Тытульная старонка выдання «Kalendarz połocki na rok 1797», надрукаванага ў Полацкай друкарні (1797)',
		summary='Дададзеная тытульная старонка «Полацкага календара на 1797 год» з Вікісховішча',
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
		if item.anchor.startswith('=='):
			new_text = text.replace(item.anchor, f'{item.anchor}\n{embed_line}', 1)
		else:
			new_text = text.replace(item.anchor, f'{embed_line}\n{item.anchor}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} -> {item.filename}', flush=True)
		receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'embedded'})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)
	print(f'WAVE 7 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

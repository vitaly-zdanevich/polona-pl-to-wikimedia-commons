'''Embed verified Batch 14 and Batch 15 scans into low-image Wikipedia articles (pl:Jan Zachariasz Frey, pl:Maurycy Pusch, uk:Ян Гевелій).

Saves deterministic receipts to `wave11_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave11_wiki_receipts.json')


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
		title='Jan Zachariasz Frey',
		anchor='W 1805 r. przeniósł się do Warszawy,',
		insert_before=True,
		filename='View of Tarnow (Widok Tarnowa - Vue de Tarnow) by Jan Zachariasz Frey after Zygmunt Vogel, 1806 aquatint (Polona G.1581-Sz.).jpg',
		caption='Widok Tarnowa, akwatinta Jana Zachariasza Freya według rysunku Zygmunta Vogla (1806)',
		summary='Dodano akwatintę Jana Zachariasza Freya według rysunku Zygmunta Vogla (1806) z Wikimedia Commons',
	),
	WikiEmbed(
		lang='pl',
		title='Maurycy Pusch',
		anchor='== Życiorys ==',
		insert_before=False,
		filename='Warsaw-Vienna Railway Station in Warsaw by Maurycy Pusch, 1899 archival photograph (Polona F.10268-AFF.I-4).jpg',
		caption='Dworzec Kolei Warszawsko-Wiedeńskiej w Warszawie na fotografii Maurycego Puscha (1899)',
		summary='Dodano archiwalną fotografię Warszawy z 1899 roku autorstwa Maurycego Puscha z Wikimedia Commons',
	),
	WikiEmbed(
		lang='uk',
		title='Ян Гевелій',
		anchor='== Життєпис ==',
		insert_before=False,
		filename='Johannes Hevelius - Epistolae II De Motu Lunae Libratorio and Solar Eclipse, Gdansk 1654 title page (Polona BJ St. Dr. 224933 IV).jpg',
		caption='Титульна сторінка праці Яна Гевелія «Epistolae II» про лібрацію Місяця та сонячне затемнення (Гданськ, 1654)',
		summary='Додано титульну сторінку праці Яна Гевелія «Epistolae II» (Гданськ, 1654) з Вікісховища',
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
			new_text = text.replace(item.anchor, f'{embed_line}\n{item.anchor}', 1)
		else:
			new_text = text.replace(item.anchor, f'{item.anchor}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} -> {item.filename}', flush=True)
		receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'embedded'})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)
	print(f'WAVE 11 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

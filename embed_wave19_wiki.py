'''Embed verified Batch 25 prints and drawings into low-image Wikipedia articles (en:Koporye, en:George Bickham the Elder, en:Vallombrosa Abbey, pl:Michał Kluczewski).

Saves deterministic receipts to `wave19_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave19_wiki_receipts.json')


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
		title='Koporye',
		heading='== History ==',
		filename='Ivan Seleznev - View of Koporye medieval stone fortress (Twierdza Koporie), pre-1850 lithograph (Polona G.26339-III).jpg',
		caption='Lithograph of Koporye Fortress by Ivan Seleznev (before 1850)',
		summary='Add pre-1850 historical lithograph of Koporye Fortress by Ivan Seleznev (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='George Bickham the Elder',
		heading='==Publications==',
		filename='George Bickham the Elder - A General Plan of the most Noble House and Gardens of the Earl Temple at Stowe, London 1753 engraving (Polona G.32155-WAF.355).jpg',
		caption='Engraved plan of Stowe House and Gardens by George Bickham the Elder (1753)',
		summary='Add 1753 engraved plan of Stowe House and Gardens by George Bickham the Elder (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Vallombrosa Abbey',
		heading='==History==',
		filename='Julian Ursyn Niemcewicz - View of Vallombrosa Abbey in Tuscany (Klasztor Vallombrosa), 1793 wash drawing (Polona R.4365).jpg',
		caption='View of Vallombrosa Abbey by Julian Ursyn Niemcewicz (1793 wash drawing)',
		summary='Add 1793 wash drawing of Vallombrosa Abbey by Julian Ursyn Niemcewicz (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Michał Kluczewski',
		heading='==Życiorys==',
		filename='Michal Kluczewski - Fire at the Cieszkowski Coal Mine in Dabrowa Gornicza (Pozar kopalni Cieszkowski), pre-1890 wood engraving (Polona G.4748-I).jpg',
		caption='Drzeworyt Michała Kluczewskiego przedstawiający pożar kopalni „Cieszkowski” w Dąbrowie Górniczej (przed 1890)',
		summary='Dodanie historycznego drzeworytu Michała Kluczewskiego sprzed 1890 r. (Polona.pl / Wikimedia Commons)',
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
		if item.filename in text or item.filename.replace(' ', '_') in text:
			print(f'SKIP filename already in {item.lang}:{item.title}', flush=True)
			continue
		if item.heading not in text:
			raise RuntimeError(f'Heading {item.heading!r} not found in {item.lang}:{item.title}')
		file_ns = 'Plik' if item.lang == 'pl' else 'File'
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		new_text = text.replace(item.heading, f'{item.heading}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} <- {item.filename}', flush=True)
		receipts.append({
			'lang': item.lang,
			'title': item.title,
			'file': item.filename,
			'revid': page.latest_revision_id,
		})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(2.0)

	print(f'WAVE 19 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

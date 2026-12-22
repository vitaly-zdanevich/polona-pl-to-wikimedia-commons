'''Embed verified Batch 18 Renaissance science landmarks into low-image Wikipedia articles (en:Jacopo Berengario da Carpi, en:Nicholas Mercator).

Saves deterministic receipts to `wave14_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave14_wiki_receipts.json')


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
		title='Jacopo Berengario da Carpi',
		heading='==Legacy==',
		filename='Jacopo Berengario da Carpi - Carpi commentaria super anatomia Mundini, Bologna 1521 first edition title page (Polona SD XVI.Qu.2130).jpg',
		caption='Title page of Berengario da Carpi\'s 1521 Bologna first edition of \'\'Commentaria super anatomia Mundini\'\'',
		summary='Add 1521 Bologna first-edition title page of Commentaria super anatomia Mundini (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Nicholas Mercator',
		heading='==Works==',
		filename='Nicolaus Mercator - Astronomia Sphaerica Decem Problematis, Gdansk 1651 first edition title page (Polona BJ St. Dr. 588463 I).jpg',
		caption='Title page of Mercator\'s \'\'Astronomia Sphaerica Decem Problematis\'\' (Gdańsk, 1651)',
		summary='Add 1651 Gdansk first-edition title page of Nicolaus Mercator Astronomia Sphaerica (Polona.pl / Wikimedia Commons)',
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
	print(f'WAVE 14 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

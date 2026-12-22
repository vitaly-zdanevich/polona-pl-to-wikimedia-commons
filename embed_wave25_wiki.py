'''Embed verified Batch 31 archival photographs and cartography into low-image Wikipedia articles (en:Antonina Hoffmann, pl:Antonina Hoffmann, en:Richard Blome).

Saves deterministic receipts to `wave25_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave25_wiki_receipts.json')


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
		title='Antonina Hoffmann',
		heading='==Career==',
		filename='Walery Rzewuski - Actress Antonina Hoffmann as Gulda in Jozef Korzeniowski drama Cyganie, Krakow 1868 studio photograph (Polona F.99947-W).jpg',
		caption='Antonina Hoffmann as Gulda in Józef Korzeniowski\'s \'\'Cyganie\'\', photographed by Walery Rzewuski in Kraków (1868)',
		summary='Add 1868 Walery Rzewuski theatrical studio photograph of Antonina Hoffmann (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Antonina Hoffmann',
		heading='== Życiorys ==',
		filename='Walery Rzewuski - Actress Antonina Hoffmann as Gulda in Jozef Korzeniowski drama Cyganie, Krakow 1868 studio photograph (Polona F.99947-W).jpg',
		caption='Antonina Hoffmann jako Gulda w dramacie \'\'Cyganie\'\' Józefa Korzeniowskiego, fotografia Walerego Rzewuskiego (Kraków, 1868)',
		summary='Dodanie historycznej fotografii teatralnej Antoniny Hoffmann autorstwa Walerego Rzewuskiego z 1868 r. (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Richard Blome',
		heading='==Works==',
		filename='Richard Blome - A Mapp of the Estates of the Crowne of Poland (Poland, Lithuania, Prussia, Volhynia and Podolia), London 1669 hand-colored map (Polona ZZK 54 773 A).jpg',
		caption='\'\'A Mapp of the Estates of the Crowne of Poland\'\', printed in London for Richard Blome (1669)',
		summary='Add 1669 hand-colored map printed for Richard Blome in London (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 25 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

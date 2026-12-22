'''Embed verified Batch 23 engravings into low-image English Wikipedia articles (en:Thomas Milton, en:London Colosseum, en:William Finden, en:Edward Francis Finden).

Saves deterministic receipts to `wave17_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave17_wiki_receipts.json')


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
		title='Thomas Milton',
		heading='==Works==',
		filename='Thomas Milton after Luigi Mayer - City of Rosetta in Egypt, London ca. 1801 hand-colored aquatint (Polona G.35621-WAF.861).jpg',
		caption='Hand-colored aquatint \'\'City of Rosetta\'\' engraved by Thomas Milton after Luigi Mayer (London, 1801)',
		summary='Add 1801 hand-colored aquatint engraved by Thomas Milton after Luigi Mayer (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='London Colosseum',
		heading='==History==',
		filename='T. Cox - The Colosseum in Regent Park, London (Coliseum, Regents Park), ca. 1837 steel engraving (Polona G.65493-I).jpg',
		caption='Steel engraving of the London Colosseum in Regent\'s Park by T. Cox (circa 1837)',
		summary='Add ca. 1837 steel engraving of the London Colosseum in Regent Park (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='William Finden',
		heading='==Life==',
		filename='William Finden - Jerusalem with the walls (The Biblical Keepsake), London 1836 steel engraving (Polona T.VIII-1046).jpg',
		caption='Steel engraving of Jerusalem and its walls by William Finden from \'\'The Biblical Keepsake\'\' (1836)',
		summary='Add 1836 steel engraving of Jerusalem by William Finden (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Edward Francis Finden',
		heading='==Works==',
		filename='Edward Francis Finden - Church of the Holy Sepulchre courtyard in Jerusalem, London 1836 steel engraving (Polona T.VIII-1071).jpg',
		caption='Steel engraving of the Church of the Holy Sepulchre in Jerusalem by Edward Francis Finden (1836)',
		summary='Add 1836 steel engraving of Jerusalem by Edward Francis Finden (Polona.pl / Wikimedia Commons)',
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
	print(f'WAVE 17 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 24 engravings and drawings into low-image Wikipedia articles (pl:Jan Styfi, en:Michał Stachowicz).

Saves deterministic receipts to `wave18_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave18_wiki_receipts.json')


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
		lang='pl',
		title='Jan Styfi',
		heading='== Życiorys ==',
		filename='Jan Styfi after Jan Matejko - Astronomer Copernicus Conversation with God (Mikolaj Kopernik), Warsaw 1874 wood engraving (Polona G.7328).jpg',
		caption='Drzeworyt sztorcowy Jana Styfiego według obrazu Jana Matejki \'\'Astronom Kopernik, czyli rozmowa z Bogiem\'\' (Warszawa, 1874)',
		summary='Dodanie historycznego drzeworytu Jana Styfiego z 1874 r. według obrazu Jana Matejki (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Michał Stachowicz',
		heading='== Biography ==',
		filename='Michal Stachowicz - Tadeusz Kosciuszko at the Battle of Maciejowice (10 October 1794), ca. 1800 drawing (Polona R.202).jpg',
		caption='Drawing by Michał Stachowicz depicting Tadeusz Kościuszko at the Battle of Maciejowice (circa 1800)',
		summary='Add ca. 1800 Battle of Maciejowice drawing by Michał Stachowicz (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 18 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

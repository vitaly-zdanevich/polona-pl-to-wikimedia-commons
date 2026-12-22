'''Embed verified Batch 27 prints into low-image English Wikipedia articles (en:Somnium (novel), en:Tobias Mayer).

Saves deterministic receipts to `wave21_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave21_wiki_receipts.json')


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
		title='Somnium (novel)',
		heading='==Publication history==',
		filename='Johannes Kepler - Somnium seu opus posthumum de astronomia lunari (First edition opening page), Sagan and Frankfurt 1634 (Polona mf. B3586).jpg',
		caption='Opening page of the 1634 first edition of Johannes Kepler\'s \'\'Somnium, sive Astronomia Lunaris\'\' (Sagan and Frankfurt)',
		summary='Add opening page of the 1634 first edition of Kepler Somnium (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Tobias Mayer',
		heading='==Career==',
		filename='Tobias Mayer - Belgium Catholicum seu Decem Provinciae (Map of the Catholic Netherlands), Nuremberg Homann Heirs 1747 hand-colored map (Polona ZZK 4 008).jpg',
		caption='Map of the Catholic Netherlands (\'\'Belgium Catholicum\'\') compiled by Tobias Mayer using astronomical observations (Nuremberg: Homann Heirs, 1747)',
		summary='Add 1747 Tobias Mayer Homann Heirs astronomical-geodetic map Belgium Catholicum (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 21 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

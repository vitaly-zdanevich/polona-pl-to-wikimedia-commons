'''Embed verified Batch 28 historical engravings into low-image English Wikipedia articles (en:Louis-Joseph Masquelier, en:Paul Girardet, en:Barclay Viewforth Church).

Saves deterministic receipts to `wave22_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave22_wiki_receipts.json')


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
		lang='en',
		title='Louis-Joseph Masquelier',
		anchor="'''Louis-Joseph Masquelier'''",
		insert_before=True,
		filename='Louis-Joseph Masquelier - Panoramic view of Constantinople across the Golden Horn (Widok Konstantynopola), pre-1811 engraving (Polona G.5319-II).jpg',
		caption='Copperplate panoramic view of Constantinople across the Golden Horn engraved by Louis-Joseph Masquelier (before 1811)',
		summary='Add pre-1811 copperplate panorama of Constantinople engraved by Louis-Joseph Masquelier (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Paul Girardet',
		anchor='== Life and work ==',
		insert_before=False,
		filename='Paul Girardet - Dos de Mayo Uprising in Madrid on 2 May 1808 (Madrid el 2 de Mayo 1808), ca. 1850 steel engraving (Polona G.7479-I).jpg',
		caption='Steel engraving \'\'Madrid el 2 de Mayo 1808\'\' (Dos de Mayo Uprising) by Paul Girardet (circa 1850)',
		summary='Add ca. 1850 Dos de Mayo Uprising steel engraving by Paul Girardet (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Barclay Viewforth Church',
		anchor='==Architecture==',
		insert_before=False,
		filename='Barclay Free Church in Edinburgh (Miss Barclay Free Church Edinburgh), Illustrated London News 1864 wood engraving (Polona G.24923-I).jpg',
		caption='Wood engraving of Barclay Free Church in Edinburgh upon its completion (\'\'The Illustrated London News\'\', 1864)',
		summary='Add 1864 Illustrated London News wood engraving of Barclay Free Church in Edinburgh (Polona.pl / Wikimedia Commons)',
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
		if item.anchor not in text:
			raise RuntimeError(f'Anchor {item.anchor!r} not found in {item.lang}:{item.title}')
		file_ns = 'Plik' if item.lang == 'pl' else 'File'
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		if item.insert_before:
			new_text = text.replace(item.anchor, f'{embed_line}\n{item.anchor}', 1)
		else:
			new_text = text.replace(item.anchor, f'{item.anchor}\n{embed_line}', 1)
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

	print(f'WAVE 22 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 39 maritime cartography and engravings into zero/low-image English Wikipedia articles (en:Timothy Stansfeld Engleheart [first image], en:Anton Francesco Lucini, en:Pietro Bonato).

Saves deterministic receipts to `wave33_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave33_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	anchor: str
	place_before: bool
	filename: str
	caption: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Timothy Stansfeld Engleheart',
		anchor='==References==',
		place_before=True,
		filename='Timothy Stansfeld Engleheart - Engraved portrait of Swedish naturalist Carl Linnaeus wearing the Order of the Polar Star, 1849 engraving (Polona G.7123-I).jpg',
		caption='Engraved portrait of Carl Linnaeus by Timothy Stansfeld Engleheart (1849)',
		summary='Add 1849 engraved portrait of Carl Linnaeus by Timothy Stansfeld Engleheart (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Anton Francesco Lucini',
		anchor='Lucini worked at a series of engravings',
		place_before=True,
		filename='Anton Francesco Lucini after Sir Robert Dudley - Carta particolare dell mare Baltico (Dell Arcano del Mare Baltic Sea Mercator nautical chart), Florence 1647 map (Polona ZZK 18 595).jpg',
		caption='Baltic Sea chart (\'\'Carta particolare dell mare Baltico\'\') engraved by Anton Francesco Lucini for Sir Robert Dudley\'s \'\'Dell\'Arcano del Mare\'\' (Florence, 1647)',
		summary='Add 1647 Baltic Sea chart from Dell Arcano del Mare engraved by Anton Francesco Lucini (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Pietro Bonato',
		anchor='==References==',
		place_before=True,
		filename='Pietro Bonato - Werther contemplating Charlotte wedding ring (Goethe Sorrows of Young Werther), pre-1820 stipple engraving (Polona G.8345-III).jpg',
		caption='\'\'Werter contemplating on Charlotte\'s wedding ring\'\', stipple engraving by Pietro Bonato',
		summary='Add stipple engraving by Pietro Bonato illustrating Goethe Sorrows of Young Werther (Polona.pl / Wikimedia Commons)',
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
		embed_line = f'[[File:{item.filename}|thumb|{item.caption}]]'
		if item.place_before:
			new_text = text.replace(item.anchor, f'{embed_line}\n\n{item.anchor}', 1)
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

	print(f'WAVE 33 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

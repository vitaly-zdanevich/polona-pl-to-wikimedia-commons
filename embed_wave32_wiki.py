'''Embed verified Batch 38 cartography and architectural engravings into zero/low-image Wikipedia articles (en:Jean de Beaurain [first image], de:Georg Michael Kurz).

Saves deterministic receipts to `wave32_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave32_wiki_receipts.json')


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
		title='Jean de Beaurain',
		heading='== Biography ==',
		filename='Jean de Beaurain - Bataille d Entzheim pres de Strasbourg (1674 Battle of Entzheim tactical military map), Paris 1782 engraving (Polona ZZK 143).jpg',
		caption='Tactical military plan of the 1674 Battle of Entzheim near Strasbourg by Jean de Beaurain (Paris, 1782)',
		summary='Add 1782 tactical military plan of the Battle of Entzheim by Jean de Beaurain (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Georg Michael Kurz',
		heading='== Leben ==',
		filename='Georg Michael Kurz - Strasbourg Municipal Theatre on Place Broglie (Das Theater zu Strasburg), Darmstadt G. G. Lange 1855 steel engraving (Polona T.VIII-687).jpg',
		caption='Stahlstich von Georg Michael Kurz: \'\'Das Theater zu Strasburg\'\' (Darmstadt, G. G. Lange, 1855)',
		summary='Stahlstich von Georg Michael Kurz aus dem Verlag G. G. Lange (1855) ergänzt (Polona.pl / Wikimedia Commons)',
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
		if item.lang == 'de':
			embed_line = f'[[Datei:{item.filename}|mini|{item.caption}]]'
		else:
			embed_line = f'[[File:{item.filename}|thumb|{item.caption}]]'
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

	print(f'WAVE 32 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

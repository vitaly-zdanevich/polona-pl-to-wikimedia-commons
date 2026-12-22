'''Embed verified Batch 44 Franciszek Florian Czaki Spis map into zero-image Wikipedia articles (en:Franciszek Florian Czaki [first image], pl:Franciszek Czaki (kartograf) [first image]).

Saves deterministic receipts to `wave38_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave38_wiki_receipts.json')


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
	thumb_kw: str = 'thumb'
	file_prefix: str = 'File'


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Franciszek Florian Czaki',
		anchor='==External links==',
		place_before=True,
		filename='Franciszek Florian Czaki - Tabula particularis praefecturae Scepusiensis (Large-scale ca. 1760 map of the Polish Starostwo of Spis and Zips in the Tatra foothills), ca. 1760 map (Polona ZZK 1 562).jpg',
		caption='Map of the Polish Starostwo of Spiš (\'\'Tabula particularis praefecturae Scepusiensis\'\'), compiled by Franciszek Florian Czaki (ca. 1760)',
		summary='Add ca. 1760 map of Spis compiled by Franciszek Florian Czaki (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Franciszek Czaki (kartograf)',
		anchor='Jeden z najwybitniejszych kartografów',
		place_before=True,
		filename='Franciszek Florian Czaki - Tabula particularis praefecturae Scepusiensis (Large-scale ca. 1760 map of the Polish Starostwo of Spis and Zips in the Tatra foothills), ca. 1760 map (Polona ZZK 1 562).jpg',
		caption='Mapa starostwa spiskiego (\'\'Tabula particularis praefecturae Scepusiensis\'\') opracowana przez Franciszka Floriana Czakiego (ok. 1760)',
		summary='Dodanie mapy starostwa spiskiego opracowanej przez Franciszka Floriana Czakiego (ok. 1760, Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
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
		embed_line = f'[[{item.file_prefix}:{item.filename}|{item.thumb_kw}|{item.caption}]]'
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

	print(f'WAVE 38 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

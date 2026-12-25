'''Embed verified Batch 58 Polona scans into low-image direct-subject Wikipedia articles:
- en:Struve Railroad Bridge (ca. 1875 29 MP Józef Kordysz albumen photograph of the Struve Railroad Bridge in Kyiv)
- pl:Józef Kordysz (ca. 1875 29 MP Józef Kordysz photograph of the Kyiv Railway Bridge)
- pl:Stanisław Eljasz-Radzikowski (1893 signed photograph of Tatra relief model for the Morskie Oko border dispute)

Saves deterministic receipts to `wave52_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave52_wiki_receipts.json')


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
		title='Struve Railroad Bridge',
		anchor='==History==',
		place_before=False,
		filename='Jozef Kordysz - Struve Railroad Bridge over the Dnieper River in Kyiv (Kyiv ca. 1875 29 MP archival albumen photograph, Polona F.22578-W).jpg',
		caption='Struve Railroad Bridge over the Dnieper River in Kyiv photographed by Józef Kordysz (ca. 1875)',
		summary='Add ca. 1875 albumen photograph of Struve Railroad Bridge by Józef Kordysz (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Józef Kordysz',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Jozef Kordysz - Struve Railroad Bridge over the Dnieper River in Kyiv (Kyiv ca. 1875 29 MP archival albumen photograph, Polona F.22578-W).jpg',
		caption='Józef Kordysz, \'\'Kijów, most kolejowy\'\' (most Struvego na Dnieprze), ok. 1875',
		summary='Dodanie fotografii Józefa Kordysza przedstawiającej most kolejowy w Kijowie z ok. 1875 r. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='pl',
		title='Stanisław Eljasz-Radzikowski',
		anchor='== Wybrane publikacje ==',
		place_before=False,
		filename='Stanislaw Eljasz-Radzikowski - Topographic relief model for the Morskie Oko Tatra border dispute (1893 signed photograph, Polona F.19096-G).jpg',
		caption='Fotografia modelu plastycznego Tatr wykonana przez Stanisława Eljasza-Radzikowskiego w 1893 r. w związku ze [[Spór o Morskie Oko|sporem o Morskie Oko]]',
		summary='Dodanie fotografii Stanisława Eljasza-Radzikowskiego z 1893 r. związanej ze sporem o Morskie Oko (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 52 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 34 19th-century archival photographs into low-image Wikipedia articles (uk:Кордиш Йосип [first image on article], pl:Józef Kordysz, pl:Józef Czechowicz (fotograf)).

Saves deterministic receipts to `wave28_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave28_wiki_receipts.json')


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
		lang='uk',
		title='Кордиш Йосип',
		anchor='В [[1868]] р. відкрив фотографію',
		place_before=True,
		filename='Jozef Kordysz - Main facade of St. Vladimir University (Red University Building) in Kyiv, ca. 1875 archival photograph (Polona F.22575-W).jpg',
		caption='Йосип Кордиш. Головний корпус [[Київський національний університет імені Тараса Шевченка|Університету св. Володимира]] в Києві, бл. 1875',
		summary='Додано архівну фотографію Київського університету св. Володимира авторства Йосипа Кордиша, бл. 1875 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Józef Kordysz',
		anchor='Był żonaty z Leonią',
		place_before=True,
		filename='Jozef Kordysz - Main facade of St. Vladimir University (Red University Building) in Kyiv, ca. 1875 archival photograph (Polona F.22575-W).jpg',
		caption='Józef Kordysz, \'\'Uniwersytet św. Włodzimierza w Kijowie\'\', ok. 1875',
		summary='Dodanie archiwalnej fotografii Uniwersytetu św. Włodzimierza w Kijowie autorstwa Józefa Kordysza z ok. 1875 r. (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Józef Czechowicz (fotograf)',
		anchor='== Ojciec wileńskiej fotografii ==',
		place_before=False,
		filename='Jozef Czechowicz - Panorama of Vilnius viewed from Pohulanka (Widok na Wilno z Pohulanki), 1879-1882 archival photograph published by E. Orzeszkowa (Polona F.27386-W).jpg',
		caption='Józef Czechowicz, \'\'Widok na Wilno z Pohulanki\'\', 1879–1882',
		summary='Dodanie archiwalnej fotografii panoramy Wilna z Pohulanki autorstwa Józefa Czechowicza z lat 1879–1882 (Polona.pl / Wikimedia Commons)',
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
		file_ns = 'Plik' if item.lang == 'pl' else ('Файл' if item.lang == 'uk' else 'File')
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		if item.place_before:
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

	print(f'WAVE 28 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

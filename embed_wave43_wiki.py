'''Embed verified Batch 49 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Gabriel Rzączyński [first image on article!] (1721 Sandomierz Historia Naturalis Curiosa Regni Poloniae title page)
- pl:Gabriel Rzączyński (1721 Sandomierz Historia Naturalis Curiosa Regni Poloniae title page)
- pl:Lech (tygodnik) [first image on article! infobox + commons category] (5 January 1878 inaugural No. 1 front page)
- de:Samuel Grosser (1696 Geographia Quadripartita title page)

Saves deterministic receipts to `wave43_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave43_wiki_receipts.json')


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
	infobox_mode: bool = False
	commons_cat: str = ''


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Gabriel Rzączyński',
		anchor='== References ==',
		place_before=True,
		filename='Gabriel Rzaczynski - Historia Naturalis Curiosa Regni Poloniae Magni Ducatus Litvaniae (Sandomierz Jesuit Press 1721 first edition title page, Polona SD XVIII.2.2908).jpg',
		caption='Title page of Gabriel Rzączyński\'s \'\'Historia Naturalis Curiosa Regni Poloniae, Magni Ducatus Litvaniae\'\' (Sandomierz, 1721)',
		summary='Add 1721 first edition title page of Gabriel Rzączyński Historia Naturalis (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Gabriel Rzączyński',
		anchor='== Twórczość ==',
		place_before=False,
		filename='Gabriel Rzaczynski - Historia Naturalis Curiosa Regni Poloniae Magni Ducatus Litvaniae (Sandomierz Jesuit Press 1721 first edition title page, Polona SD XVIII.2.2908).jpg',
		caption='Strona tytułowa pierwszego wydania \'\'Historia Naturalis Curiosa Regni Poloniae, Magni Ducatus Litvaniae\'\' Gabriela Rzączyńskiego (Sandomierz, 1721)',
		summary='Dodanie strony tytułowej pierwszego wydania Historia Naturalis z 1721 r. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='pl',
		title='Lech (tygodnik)',
		anchor=' |grafika               = ',
		place_before=False,
		filename='Lech Tygodnik Ilustrowany (Poznan Jozef Chociszewski 5 January 1878 Year 1 No. 1 inaugural issue front page, Polona 883 III czasop.).jpg',
		caption='Pierwsza strona numeru 1 tygodnika „Lech” z 5 stycznia 1878 roku',
		summary='Dodanie skanu pierwszej strony inauguracyjnego numeru 1 z 5 stycznia 1878 r. i linku do kategorii Commons (Polona.pl / Wikimedia Commons)',
		infobox_mode=True,
		commons_cat='Category:Lech (Poznań periodical)',
	),
	WikiEmbed(
		lang='de',
		title='Samuel Grosser',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Samuel Grosser - Otium Ulysseum Geographia Quadripartita (Frankfurt and Leipzig 1696 two-color Baroque title page, Polona SD XVII.4.3339).jpg',
		caption='Titelblatt von Samuel Grossers \'\'Otium Ulysseum ... Geographia Quadripartita\'\' (Frankfurt und Leipzig, 1696)',
		summary='Titelblatt von Samuel Grossers Geographia Quadripartita (1696) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Insert verified thumbnail or infobox embeds into target Wikipedia articles sequentially.'''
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
		if item.infobox_mode:
			new_text = text.replace(
				' |grafika               = \n |opis grafiki          = ',
				f' |grafika               = {item.filename}\n |opis grafiki          = {item.caption}',
				1,
			)
			if item.commons_cat and ' |commons               = \n' in new_text:
				new_text = new_text.replace(
					' |commons               = \n',
					f' |commons               = {item.commons_cat}\n',
					1,
				)
			if new_text == text:
				raise RuntimeError(f'Infobox replacement made no change on {item.lang}:{item.title}')
		else:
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

	print(f'WAVE 43 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

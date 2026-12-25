'''Embed verified Batch 70 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Fabio Berardi (engraver) [first image!] (ca. 1762 Venice Joseph Wagner press etching Non manca scorta a viaggiator sagace)
- de:Giovan Antonio Rusconi (1660 Venice woodcut title page of I dieci libri d'architettura)
- en:Giovan Antonio Rusconi (1660 Venice woodcut title page of I dieci libri d'architettura)
- pl:Piotr Gaszowiec (1514 Kraków Florian Ungler title page of Computus novus et ecclesiasticus)
- pl:Wojciech Tylkowski (1692 Poznań Jesuit Press title page of Geometria practica curiosa)

Saves deterministic receipts to `wave64_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave64_wiki_receipts.json')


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
		title='Fabio Berardi (engraver)',
		anchor='==Sources==',
		place_before=True,
		filename='Fabio Berardi - Non manca scorta a viaggiator sagace classical ruins (Venice Joseph Wagner ca. 1762 29 MP etching, Polona G.42064).jpg',
		caption='\'\'Non manca scorta a viaggiator sagace\'\', etching by Fabio Berardi published in Venice by Joseph Wagner (ca. 1762)',
		summary='Add ca. 1762 Venetian etching by Fabio Berardi published by Joseph Wagner (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Giovan Antonio Rusconi',
		anchor='== Rusconis „Della Architettura“ ==',
		place_before=False,
		filename='Giovan Antonio Rusconi - I dieci libri d architettura secondo i precetti di Vitruvio (Venice Nicolini and Valvasense 1660 woodcut title page, Polona A.660).jpg',
		caption='Holzschnitt-Titelblatt der venezianischen Ausgabe von Giovan Antonio Rusconis \'\'I dieci libri d\'architettura\'\' (Venedig, 1660)',
		summary='Titelblatt der venezianischen Ausgabe von Rusconis I dieci libri d\'architettura (1660) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Giovan Antonio Rusconi',
		anchor='== Editions ==',
		place_before=False,
		filename='Giovan Antonio Rusconi - I dieci libri d architettura secondo i precetti di Vitruvio (Venice Nicolini and Valvasense 1660 woodcut title page, Polona A.660).jpg',
		caption='Woodcut title page of the 1660 Venetian edition of Giovan Antonio Rusconi\'s \'\'I dieci libri d\'architettura\'\'',
		summary='Add 1660 Venetian woodcut title page of Giovan Antonio Rusconi\'s I dieci libri d\'architettura (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Piotr Gaszowiec',
		anchor='== Dzieła ==',
		place_before=False,
		filename='Piotr Gaszowiec - Computus novus et ecclesiasticus totius fere Astronomiae (Krakow Florian Ungler and Wolfgang Lern 1514 heraldic woodcut title page, Polona BJ St. Dr. Cim. 4828).jpg',
		caption='Strona tytułowa krakowskiego wydania dzieła astronomicznego \'\'Computus novus et ecclesiasticus\'\' Piotra Gaszowca (Florian Ungler i Wolfgang Lern, 1514)',
		summary='Dodano stronę tytułową wydania Computus novus et ecclesiasticus Piotra Gaszowca z 1514 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='pl',
		title='Wojciech Tylkowski',
		anchor='== Życiorys ==',
		place_before=False,
		filename='Wojciech Tylkowski - Geometria practica curiosa in tres libros divisa (Poznan Jesuit Press 1692 title page, Polona BJ St. Dr. 56266 I).jpg',
		caption='Strona tytułowa traktatu matematycznego \'\'Geometria practica curiosa\'\' Wojciecha Tylkowskiego (Poznań, Drukarnia Jezuitów, 1692)',
		summary='Dodano stronę tytułową traktatu Geometria practica curiosa (Poznań, 1692) Wojciecha Tylkowskiego (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 64 Wikipedia thumbnail embeds and write deterministic receipts.'''
	receipts: list[dict[str, Any]] = []
	sites: dict[str, Any] = {}
	for emb in EMBEDS:
		if emb.lang not in sites:
			sites[emb.lang] = pywikibot.Site(emb.lang, 'wikipedia')
		page = pywikibot.Page(sites[emb.lang], emb.title)
		if not page.exists():
			raise RuntimeError(f'Page does not exist: {emb.lang}:{emb.title}')
		if page.isRedirectPage():
			raise RuntimeError(f'Page is redirect: {emb.lang}:{emb.title} -> {page.getRedirectTarget().title()}')
		text = page.text
		if emb.filename in text:
			print(f'SKIP already embedded: {emb.lang}:{emb.title}', flush=True)
			receipts.append({
				'lang': emb.lang,
				'title': emb.title,
				'filename': emb.filename,
				'status': 'already_present',
			})
			continue
		if emb.anchor not in text:
			raise RuntimeError(f'Anchor not found in {emb.lang}:{emb.title}: {emb.anchor!r}')
		snippet = f'[[{emb.file_prefix}:{emb.filename}|{emb.thumb_kw}|{emb.caption}]]'
		if emb.place_before:
			new_text = text.replace(emb.anchor, f'{snippet}\n\n{emb.anchor}', 1)
		else:
			new_text = text.replace(emb.anchor, f'{emb.anchor}\n{snippet}', 1)
		page.text = new_text
		page.save(summary=emb.summary, minor=False)
		rev_id = page.latest_revision_id
		print(f'EMBEDDED {emb.lang}:{emb.title} rev={rev_id}', flush=True)
		receipts.append({
			'lang': emb.lang,
			'title': emb.title,
			'filename': emb.filename,
			'revision_id': rev_id,
			'diff_url': f'https://{emb.lang}.wikipedia.org/w/index.php?diff={rev_id}',
			'status': 'embedded',
		})
		time.sleep(2.0)
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 64 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

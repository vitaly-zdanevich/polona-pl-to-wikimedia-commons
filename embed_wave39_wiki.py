'''Embed verified Batch 45 Polona scans into low-image (1-image) direct-subject Wikipedia articles:
- en:Jan Brożek (1620 Arithmetica integrorum title page)
- pl:Jan Brożek (1620 Arithmetica integrorum title page)
- en:String Quartet No. 8 (Dvořák) (1888 Simrock first edition Op. 80 title page)
- de:Wilhelm Popp (Komponist) (ca. 1860 H. Alberti / Ernani title page)
- en:Gustav Lange (ca. 1890 Lieder von Franz Schubert Op. 90 No. 11 title page)

Saves deterministic receipts to `wave39_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave39_wiki_receipts.json')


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
		title='Jan Brożek',
		anchor='===Mathematics===',
		place_before=False,
		filename='Jan Brozek (Joannes Broscius) - Arithmetica integrorum (Krakow 1620 mathematical textbook title page, Polona SD XVII.2.489).jpg',
		caption='Title page of Jan Brożek\'s \'\'Arithmetica integrorum\'\' (Kraków, 1620)',
		summary='Add 1620 title page of Jan Brożek\'s Arithmetica integrorum (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Jan Brożek',
		anchor='== Twórczość naukowa ==',
		place_before=False,
		filename='Jan Brozek (Joannes Broscius) - Arithmetica integrorum (Krakow 1620 mathematical textbook title page, Polona SD XVII.2.489).jpg',
		caption='Strona tytułowa podręcznika matematycznego Jana Brożka \'\'Arithmetica integrorum\'\' (Kraków, 1620)',
		summary='Dodanie strony tytułowej Arithmetica integrorum Jana Brożka z 1620 r. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='String Quartet No. 8 (Dvořák)',
		anchor='== Structure ==',
		place_before=True,
		filename='Antonin Dvorak - String Quartet in E major Op. 80 (Berlin N. Simrock 1888 first edition parts title page, Polona Mus.III.120.177).jpg',
		caption='Title page of the 1888 first edition published by N. Simrock in Berlin as Op. 80',
		summary='Add 1888 N. Simrock first edition title page of Dvořák\'s String Quartet in E major, Op. 80 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Wilhelm Popp (Komponist)',
		anchor='== Werke ==',
		place_before=False,
		filename='Wilhelm Popp (H. Alberti) after Giuseppe Verdi - Bouquets de melodies des operas Op. 16 No. 11 Ernani (Hamburg A. Cranz ca. 1860 title page, Polona Mus.III.147.635).jpg',
		caption='Titelblatt von Wilhelm Popps unter dem Pseudonym H. Alberti erschienenen \'\'Bouquets de mélodies\'\', Op. 16 Nr. 11 (\'\'Ernani\'\', um 1860)',
		summary='Titelblatt einer um 1860 unter dem Pseudonym H. Alberti erschienenen Ausgabe ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Gustav Lange',
		anchor='==Music==',
		place_before=False,
		filename='Gustav Lange after Franz Schubert - Lieder von Franz Schubert fur das Pianoforte Op. 90 No. 11 Standchen (Berlin C. A. Challier ca. 1890 title page, Polona Mus.III.87.375).jpg',
		caption='Title page of Gustav Lange\'s piano transcription \'\'Lieder von Franz Schubert\'\', Op. 90, No. 11 (Berlin, ca. 1890)',
		summary='Add title page of Gustav Lange\'s Op. 90 piano transcription of Schubert Lieder (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 39 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

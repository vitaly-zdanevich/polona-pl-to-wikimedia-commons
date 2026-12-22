'''Embed verified Batch 33 scientific treatises, armorials, and cartography into low-image Wikipedia articles (pl:Wojciech Tylkowski, pl:Stanisław Józef Duńczewski, en:Matthäus Seutter, de:Ambrosius Rhode).

Saves deterministic receipts to `wave27_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave27_wiki_receipts.json')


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
		lang='pl',
		title='Wojciech Tylkowski',
		heading='== Życiorys ==',
		filename='Wojciech Tylkowski - Physicae Curiosae Pars Sexta (Aristotelis Mechanica), Oliwa Monastery 1680 title page (Polona BJ Bien. B. IV. 9).jpg',
		caption='Karta tytułowa szóstej części dzieła \'\'Physicae Curiosae\'\' Wojciecha Tylkowskiego (\'\'Aristotelis Mechanica\'\', Oliwa 1680)',
		summary='Dodanie karty tytułowej dzieła Wojciecha Tylkowskiego z 1680 r. (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Stanisław Józef Duńczewski',
		heading='== Twórczość ==',
		filename='Stanislaw Jozef Dunczewski - Herbarz wielu domow Korony Polskiey y W. X. Litewskiego Vol. 1, Zamosc 1757 title page (Polona SD XVIII.3.1500 I).jpg',
		caption='Karta tytułowa tomu I \'\'Herbarza wielu domów Korony Polskiej i W. X. Litewskiego\'\' Stanisława Józefa Duńczewskiego (Zamość 1757)',
		summary='Dodanie karty tytułowej Herbarza Stanisława Józefa Duńczewskiego z 1757 r. (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Matthäus Seutter',
		heading='==Biography==',
		filename='Matthaus Seutter and Tobias Conrad Lotter - Africa juxta navigationes et observationes recentissimas, Augsburg ca. 1740 hand-colored map (Polona ZZK 8 812).jpg',
		caption='Hand-colored map of Africa by Matthäus Seutter, published with Tobias Conrad Lotter in Augsburg (ca. 1740)',
		summary='Add ca. 1740 hand-colored map of Africa by Matthäus Seutter (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Ambrosius Rhode',
		heading='== Werkauswahl ==',
		filename='Ambrosius Rhodius - Optica Ambrosii Rhodii cui additus est tractatus De crepusculis, Wittenberg 1611 title page (Polona SD XVII.2.7668 adl.).jpg',
		caption='Titelseite der \'\'Optica Ambrosii Rhodii\'\' (Wittenberg 1611)',
		summary='Titelseite der Erstausgabe von Ambrosius Rhodes Optica (Wittenberg 1611) ergänzt (Polona.pl / Wikimedia Commons)',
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
		if item.lang == 'pl':
			embed_line = f'[[Plik:{item.filename}|thumb|{item.caption}]]'
		elif item.lang == 'de':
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

	print(f'WAVE 27 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

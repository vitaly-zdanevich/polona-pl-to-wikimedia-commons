'''Embed verified Batch 26 historic first/lifetime music editions into 1-image English Wikipedia articles (en:Slavonic Dances, en:Euryanthe, en:St. Paul (oratorio), en:Antigone (Mendelssohn), en:Grandes Études de Paganini).

Saves deterministic receipts to `wave20_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave20_wiki_receipts.json')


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
		title='Slavonic Dances',
		heading='==Composition==',
		filename='Antonin Dvorak - Slavische Tanze (Slavonic Dances Op. 46 Heft 2, four-hand piano), Berlin N. Simrock 1878 first edition (Polona Mus.III.163.894).jpg',
		caption='Opening page of the 1878 first edition of Dvořák\'s \'\'Slavonic Dances\'\', Op. 46, Book II (Berlin: N. Simrock)',
		summary='Add 1878 first edition score of Dvorak Slavonic Dances Op. 46 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Euryanthe',
		heading='== Performance history ==',
		filename='Carl Maria von Weber - Euryanthe (Grand romantic opera in three acts), Wolfenbuttel L. Holle 1869 complete edition title page (Polona Mus.III.162.536).jpg',
		caption='Title page of Carl Maria von Weber\'s \'\'Euryanthe\'\' complete edition (Wolfenbüttel: L. Holle, 1869)',
		summary='Add 1869 complete edition title page of Weber Euryanthe (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='St. Paul (oratorio)',
		heading='==Background==',
		filename='Felix Mendelssohn-Bartholdy - Paulus oratorio Recitativ und Arioso vocal score, Bonn N. Simrock ca. 1840 lifetime edition (Polona Mus.III.94.247).jpg',
		caption='Lifetime edition of recitatives, arias, and duets from Mendelssohn\'s \'\'Paulus\'\' (Bonn: N. Simrock, circa 1840)',
		summary='Add ca. 1840 lifetime Simrock edition of Mendelssohn Paulus oratorio (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Antigone (Mendelssohn)',
		heading='==Background==',
		filename='Felix Mendelssohn-Bartholdy - Musik zu Antigone von Sophokles Op. 55, Leipzig and Berlin C. F. Peters pre-1878 illustrated score cover (Polona Mus.II.30.819).jpg',
		caption='Illustrated C. F. Peters score cover for Mendelssohn\'s \'\'Antigone\'\', Op. 55 (Leipzig and Berlin, before 1878)',
		summary='Add pre-1878 illustrated C. F. Peters score cover for Mendelssohn Antigone Op. 55 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Grandes Études de Paganini',
		heading='==Études==',
		filename='Franz Liszt - Grandes Etudes de Paganini (dedicated to Clara Schumann), Leipzig Breitkopf and Hartel ca. 1870 lifetime score (Polona Mus.III.94.922).jpg',
		caption='Lifetime Breitkopf & Härtel edition of Franz Liszt\'s \'\'Grandes Études de Paganini\'\', dedicated to Clara Schumann (Leipzig, circa 1870)',
		summary='Add ca. 1870 lifetime Breitkopf & Hartel edition cover of Liszt Grandes Etudes de Paganini (Polona.pl / Wikimedia Commons)',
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
		file_ns = 'Plik' if item.lang == 'pl' else 'File'
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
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

	print(f'WAVE 20 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

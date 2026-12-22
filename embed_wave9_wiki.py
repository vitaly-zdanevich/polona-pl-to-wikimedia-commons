'''Embed verified Batch 13 archival maps (Beauplan Podolia & Leonard Chodzko 1846) into zero/low-image Wikipedia articles.

Saves deterministic receipts to `wave9_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave9_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	heading: str
	filename: str
	caption: str
	summary: str


CHODZKO_FILE = 'Leonard Chodzko - Carte generale routiere, historique et statistique des etats de l ancienne Pologne (Paris, 1846, Polona ZZK 1 659).jpg'
PODOLIA_FILE = 'Guillaume Le Vasseur de Beauplan - Ukrainae pars quae Podolia Palatinatus vulgo dicitur (Podolia, Ukraine, ca. 1760, Polona ZZK 7 890).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='be',
		title='Падольскае ваяводства',
		heading='== Апісанне ==',
		filename=PODOLIA_FILE,
		caption='Карта Падольскага ваяводства Гіёма Левасёра дэ Баплана (выданне Ковенса і Марцье, каля 1760)',
		summary='Дададзеная архіўная карта Падольскага ваяводства Г. Баплана (каля 1760) з Вікісховішча',
	),
	WikiEmbed(
		lang='be',
		title='Леанард Ходзька',
		heading='== Творчасць ==',
		filename=CHODZKO_FILE,
		caption='Гістарычна-статыстычная і дарожная карта былой Рэчы Паспалітай працы Леанарда Ходзькі (Парыж, 1846)',
		summary='Дададзеная архіўная карта Леанарда Ходзькі (Парыж, 1846) з Вікісховішча',
	),
	WikiEmbed(
		lang='pl',
		title='Leonard Chodźko',
		heading='== Dzieła ==',
		filename=CHODZKO_FILE,
		caption='Mapa drogowa, historyczna i statystyczna dawnej Rzeczypospolitej opracowana przez Leonarda Chodźkę (Paryż, 1846)',
		summary='Dodano archiwalną mapę autorstwa Leonarda Chodźki (Paryż, 1846) z Wikimedia Commons',
	),
	WikiEmbed(
		lang='en',
		title='Leonard Chodźko',
		heading='==Works==',
		filename=CHODZKO_FILE,
		caption="''Carte générale routière, historique et statistique des états de l'ancienne Pologne'' by Leonard Chodźko (Paris, 1846)",
		summary='Add 1846 map by Leonard Chodźko (Polona.pl / Wikimedia Commons) to Works section',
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
		if item.filename in text:
			print(f'ALREADY PRESENT {item.lang}:{item.title}', flush=True)
			receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'already_present'})
			RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
			continue
		if item.heading not in text:
			raise RuntimeError(f'Heading {item.heading!r} not found in {item.lang}:{item.title}')
		file_ns = site.namespace(6)
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		new_text = text.replace(item.heading, f'{item.heading}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} -> {item.filename}', flush=True)
		receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'embedded'})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)
	print(f'WAVE 9 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

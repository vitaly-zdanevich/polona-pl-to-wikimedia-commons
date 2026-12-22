'''Embed verified Batch 36 natural-history first editions into zero/low-image Wikipedia articles (en:Anton Schneeberger [first image], en:Paweł Czenpiński [first image], pl:Paweł Czempiński).

Saves deterministic receipts to `wave30_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave30_wiki_receipts.json')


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
		title='Anton Schneeberger',
		heading='==Life==',
		filename='Anton Schneeberger - Catalogus medicamentorum simplicium (1556 Krakow first edition with Polish plant names), Krakow Lazarz Andrysowicz 1556 title page (Polona SD XVI.O.119).jpg',
		caption='Title page of Anton Schneeberger\'s \'\'Catalogus medicamentorum simplicium\'\' (Kraków, 1556), including Polish vernacular plant names',
		summary='Add 1556 Kraków first-edition title page of Anton Schneeberger Catalogus medicamentorum simplicium (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Paweł Czenpiński',
		heading='== Life and work ==',
		filename='Pawel Czenpinski and Krzysztof Kluk - Zoologia czyli Zwierzetopismo dla Szkol Narodowych, Warsaw 1789 first-edition title page (Polona BJ St. Dr. 588733 I).jpg',
		caption='First-edition title page of \'\'Zoologia czyli Zwierzętopismo, dla Szkół Narodowych\'\' (Warsaw, 1789), coauthored by Paweł Czenpiński',
		summary='Add 1789 first-edition title page of Pawel Czenpinski Zoologia dla Szkol Narodowych (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Paweł Czempiński',
		heading='== Życiorys ==',
		filename='Pawel Czenpinski and Krzysztof Kluk - Zoologia czyli Zwierzetopismo dla Szkol Narodowych, Warsaw 1789 first-edition title page (Polona BJ St. Dr. 588733 I).jpg',
		caption='Karta tytułowa pierwszego wydania podręcznika \'\'Zoologia czyli Zwierzętopismo, dla Szkół Narodowych\'\' (Warszawa 1789)',
		summary='Dodanie karty tytułowej pierwszego wydania podręcznika Zoologia czyli Zwierzętopismo z 1789 r. (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 30 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

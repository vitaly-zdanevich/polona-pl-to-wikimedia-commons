'''Embed verified Batch 46 Polona scans into low-image (1-image) direct-subject Wikipedia articles:
- en:Aleksander Czołowski (1893 High Tatras photograph of Czołowski and Ludwik Finkel by Walery Eljasz-Radzikowski)
- en:Ludwik Finkel (1893 High Tatras photograph of Czołowski and Ludwik Finkel by Walery Eljasz-Radzikowski)
- pl:Karol Ferdynand Lang (ca. 1860 Lviv chapel photograph from Widoki miasta Lwowa)
- en:Yakov Bulgakov (1797 Vilnius gubernatorial broadside proclamation)

Saves deterministic receipts to `wave40_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave40_wiki_receipts.json')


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
		title='Aleksander Czołowski',
		anchor='==Works==',
		place_before=True,
		filename='Walery Eljasz-Radzikowski - Historians Aleksander Czolowski and Ludwik Finkel on Polski Grzebien in the High Tatras (1893 alpine photograph, Polona F.9833-G).jpg',
		caption='Aleksander Czołowski and [[Ludwik Finkel]] on Polski Grzebień in the High Tatras, photographed by [[Walery Eljasz-Radzikowski]] (1893)',
		summary='Add 1893 High Tatras photograph of Aleksander Czołowski and Ludwik Finkel by Walery Eljasz-Radzikowski (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Ludwik Finkel',
		anchor='== Selected publications ==',
		place_before=True,
		filename='Walery Eljasz-Radzikowski - Historians Aleksander Czolowski and Ludwik Finkel on Polski Grzebien in the High Tatras (1893 alpine photograph, Polona F.9833-G).jpg',
		caption='[[Aleksander Czołowski]] and Ludwik Finkel on Polski Grzebień in the High Tatras, photographed by [[Walery Eljasz-Radzikowski]] (1893)',
		summary='Add 1893 High Tatras photograph of Ludwik Finkel and Aleksander Czołowski by Walery Eljasz-Radzikowski (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Karol Ferdynand Lang',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Karol Ferdynand Lang - Lviv Chapel of Our Lady of Czestochowa (Lviv ca. 1860 albumen cabinet photograph from Widoki miasta Lwowa, Polona F.86950-W).jpg',
		caption='Fotografia kaplicy Matki Boskiej Częstochowskiej we Lwowie z serii \'\'Widoki miasta Lwowa\'\' wykonana w zakładzie Karola Ferdynanda Langa (ok. 1860)',
		summary='Dodanie fotografii ze lwowskiego zakładu Karola Ferdynanda Langa z ok. 1860 r. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Yakov Bulgakov',
		anchor='==See also==',
		place_before=True,
		filename='Yakov Ivanovich Bulgakov - Uniwersal Litewskiego Gubernatora (Vilnius April 1797 official broadside proclamation, Polona SD XVIII.3.5693).jpg',
		caption='Official Polish-language broadside proclamation (\'\'Uniwersał\'\') issued in Vilnius by Yakov Bulgakov as Civil Governor of Lithuania (April 1797)',
		summary='Add April 1797 Vilnius gubernatorial broadside proclamation issued by Yakov Bulgakov (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 40 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

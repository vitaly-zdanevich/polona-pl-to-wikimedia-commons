'''Embed verified Batch 22 literary first editions into low-image Wikipedia articles (en:Kordian, pl:Król-Duch, en:Gespräche mit Goethe).

Saves deterministic receipts to `wave16_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave16_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	anchor: str
	insert_before: bool
	filename: str
	caption: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Kordian',
		anchor='==History==',
		insert_before=False,
		filename='Juliusz Slowacki - Kordjan (Kordian), Paris A. Pinard 1834 first edition title page (Polona I 84.738 Cim).jpg',
		caption='Title page of the 1834 Paris first edition of \'\'Kordian\'\' (\'\'Kordjan\'\') by Juliusz Słowacki',
		summary='Add 1834 Paris first-edition title page of Juliusz Slowacki Kordian (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Król-Duch',
		anchor='== Linki zewnętrzne ==',
		insert_before=True,
		filename='Juliusz Slowacki - Krol-Duch (King-Spirit), Paris and Leipzig 1847 first edition cover (Polona III 79.969 A Cim.).jpg',
		caption='Okładka pierwszego wydania \'\'Króla-Ducha\'\' Juliusza Słowackiego (Paryż–Lipsk, 1847)',
		summary='Dodano okładkę pierwszego wydania Króla-Ducha z 1847 roku (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Gespräche mit Goethe',
		anchor='== Translations and influence ==',
		insert_before=False,
		filename='Johann Peter Eckermann - Gesprache mit Goethe in den letzten Jahren seines Lebens Part 3, Magdeburg 1848 first edition (Polona 1.563.725).jpg',
		caption='Title page of the 1848 Magdeburg first edition of Part 3 of Eckermann\'s \'\'Gespräche mit Goethe\'\'',
		summary='Add 1848 Magdeburg first-edition title page of Eckermann Gesprache mit Goethe Part 3 (Polona.pl / Wikimedia Commons)',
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
		if item.anchor not in text:
			raise RuntimeError(f'Anchor {item.anchor!r} not found in {item.lang}:{item.title}')
		file_ns = site.namespace(6)
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		if item.insert_before:
			new_text = text.replace(item.anchor, f'{embed_line}\n\n{item.anchor}', 1)
		else:
			new_text = text.replace(item.anchor, f'{item.anchor}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} -> {item.filename}', flush=True)
		receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'embedded'})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)
	print(f'WAVE 16 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 64 Polona scans into low-image direct-subject Wikipedia articles:
- en:Tygodnik Illustrowany (6 April 1861 Vol. 3 No. 80 illustrated front page)
- en:Teresa Arkel (22 April 1885 116 MP Warsaw Zygmunt Noskowski concert poster billing Teresa Arkel)
- pl:Teresa Arklowa (22 April 1885 116 MP Warsaw Zygmunt Noskowski concert poster billing Teresa Arklowa)

Saves deterministic receipts to `wave58_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave58_wiki_receipts.json')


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
		title='Tygodnik Illustrowany',
		anchor='== History ==',
		place_before=False,
		filename='Tygodnik Illustrowany Vol. 3 No. 80 - 6 April 1861 illustrated weekly front page (Warsaw Jozef Unger 1861, Polona 56dd09e4).jpg',
		caption='Front page of \'\'Tygodnik Illustrowany\'\', Vol. 3, No. 80 (6 April 1861), published in Warsaw by [[Józef Unger]]',
		summary='Add 6 April 1861 front page of Tygodnik Illustrowany (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Teresa Arkel',
		anchor='== Career ==',
		place_before=False,
		filename='Zygmunt Noskowski Concert with Teresa Arkel and Stanislaw Barcewicz 22 April 1885 Warsaw poster (Warsaw 1885 116 MP poster, Polona BJ Muz. DZS 5-13).jpg',
		caption='1885 Warsaw concert poster billing soprano Teresa Arkel (\'\'Pani Teresa Arklowa\'\') as featured soloist at [[Zygmunt Noskowski]]\'s concert alongside [[Stanisław Barcewicz]] and [[Aleksander Michałowski]]',
		summary='Add 1885 Warsaw concert poster featuring Teresa Arkel (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Teresa Arklowa',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Zygmunt Noskowski Concert with Teresa Arkel and Stanislaw Barcewicz 22 April 1885 Warsaw poster (Warsaw 1885 116 MP poster, Polona BJ Muz. DZS 5-13).jpg',
		caption='Afisz koncertu [[Zygmunt Noskowski|Zygmunta Noskowskiego]] w Warszawie z 22 kwietnia (4 maja) 1885 roku z udziałem Teresy Arklowej, [[Stanisław Barcewicz|Stanisława Barcewicza]] i [[Aleksander Michałowski|Aleksandra Michałowskiego]]',
		summary='Dodano afisz warszawskiego koncertu Zygmunta Noskowskiego z 1885 roku z udziałem Teresy Arklowej (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 58 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 58 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

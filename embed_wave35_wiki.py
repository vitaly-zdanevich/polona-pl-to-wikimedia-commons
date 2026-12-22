'''Embed verified Batch 41 sheet-music covers and antique cartography into zero/low-image Wikipedia articles (pl:Edward Wolff [first image], en:The Seasons (Tchaikovsky), ru:Черевички (опера), en:Konrad Mannert).

Saves deterministic receipts to `wave35_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave35_wiki_receipts.json')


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
		lang='pl',
		title='Edward Wolff',
		anchor='== Życiorys ==',
		place_before=False,
		filename='Edward Wolff - Hommage a Chopin reverie nocturne Op. 169, Mainz 1854 piano score title page (Polona Mus.III.128.814 Cim.).jpg',
		caption='Strona tytułowa utworu \'\'Hommage à Chopin\'\' op. 169 Edwarda Wolffa (Moguncja, 1854)',
		summary='Dodanie strony tytułowej wydania utworu „Hommage à Chopin” op. 169 Edwarda Wolffa (1854) z Polona.pl / Wikimedia Commons',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='The Seasons (Tchaikovsky)',
		anchor='== Background ==',
		place_before=False,
		filename='Pyotr Ilyich Tchaikovsky - The Seasons (Vremena goda, Op. 37bis No. 2 February Maslenitsa), Moscow and Leipzig 1891 illustrated score cover (Polona Mus.III.149.872).jpg',
		caption='Illustrated 1891 P. Jurgenson title page of Tchaikovsky\'s \'\'The Seasons\'\' (\'\'Vremena goda\'\', Op. 37bis, No. 2 \'\'February: Maslenitsa\'\')',
		summary='Add 1891 illustrated P. Jurgenson title page of Tchaikovsky The Seasons Op. 37bis (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='ru',
		title='Черевички (опера)',
		anchor='== Действующие лица ==',
		place_before=True,
		filename='Pyotr Ilyich Tchaikovsky - Cherevichki (Le caprice d Oksane), Moscow 1885 first-edition chromolithographed vocal score cover (Polona Mus.II.21.850).jpg',
		caption='Обложка первого издания клавира оперы «Черевички» (Москва, изд. П. Юргенсона, 1885)',
		summary='Добавлена обложка первого издания клавира оперы «Черевички» 1885 года (Polona.pl / Викисклад)',
		thumb_kw='thumb',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='en',
		title='Konrad Mannert',
		anchor='==Works==',
		place_before=True,
		filename='Konrad Mannert - America nach der zweyten Ausgabe von Arrowsmiths Weltcharte (Large-format German map of the Americas), Nuremberg 1796 map (Polona ZZK 9 126).jpg',
		caption='Konrad Mannert\'s 1796 map of the Americas (\'\'America nach der zweyten Ausgabe von Arrowsmiths Weltcharte\'\', Nuremberg)',
		summary='Add 1796 map of the Americas compiled by Konrad Mannert (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 35 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 54 Polona scans into zero-image direct-subject Polish Wikipedia articles (all 3 are first images on their articles!):
- pl:Andrzej z Kokorzyna [first image!] (ca. 1425-1450 rubricated Gothic manuscript folio of Tractatus super officium missae)
- pl:Wędrowiec (czasopismo) [first image in Czasopismo infobox!] (24 February 1881 illustrated front page No. 217)
- pl:Zamek na Czorsztynie [first image!] (21 December 1884 Złoczów Polish Theatre playbill for Kurpiński's opera)

Saves deterministic receipts to `wave48_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave48_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail or infobox embed.'''

	lang: str
	title: str
	filename: str
	caption: str
	summary: str
	mode: str = 'section'
	anchor: str = ''
	place_before: bool = False
	thumb_kw: str = 'thumb'
	file_prefix: str = 'Plik'


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='pl',
		title='Andrzej z Kokorzyna',
		anchor='== Twórczość ==',
		place_before=False,
		filename='Andrzej z Kokorzyna - Tractatus super officium missae dedicated to Bishop Zbigniew Olesnicki (ca. 1425-1450 illuminated Gothic manuscript incipit folio, Polona Rps BOZ 1097).jpg',
		caption='Karta początkowa średniowiecznego rękopisu traktatu Andrzeja z Kokorzyna \'\'Tractatus super officium missae\'\' dedykowanego biskupowi [[Zbigniew Oleśnicki (kardynał)|Zbigniewowi Oleśnickiemu]] (ok. 1425–1450)',
		summary='Dodanie karty początkowej XV-wiecznego rękopisu traktatu Andrzeja z Kokorzyna (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Wędrowiec (czasopismo)',
		mode='infobox_pl_czasopismo',
		filename='Wedrowiec Series 3 Vol. 9 No. 217 (Warsaw Jozef Unger 24 February 1881 illustrated front page, Polona P.35011 A).jpg',
		caption='Strona tytułowa tygodnika „Wędrowiec”, nr 217 z 24 lutego 1881',
		summary='Dodanie strony tytułowej tygodnika „Wędrowiec” z 1881 r. do infoboksu (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Zamek na Czorsztynie',
		anchor='== Treść ==',
		place_before=False,
		filename='Teatr Polski w Zloczowie playbill for Karol Kurpinski opera Zamek na Czorsztynie (Zolochiv O. Zukerkandel 21 December 1884 pink theatre poster, Polona 224660 IV 40-18).jpg',
		caption='Afisz Teatru Polskiego w [[Złoczów|Złoczowie]] z 21 grudnia 1884 zapowiadający wystawienie opery Karola Kurpińskiego \'\'Zamek na Czorsztynie\'\'',
		summary='Dodanie afisza teatralnego z 1884 r. zapowiadającego operę Zamek na Czorsztynie (Polona.pl / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Insert verified embeds into target Wikipedia articles sequentially.'''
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
		if item.mode == 'infobox_pl_czasopismo':
			target = ' |grafika               = \n |opis grafiki          = '
			repl = f' |grafika               = {item.filename}\n |opis grafiki          = {item.caption}'
			if target not in text:
				raise RuntimeError(f'Infobox target not found in {item.lang}:{item.title}')
			new_text = text.replace(target, repl, 1)
		else:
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

	print(f'WAVE 48 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 67 Polona scans into low-image direct-subject Wikipedia articles:
- en:Bernhard Romberg (20 December 1824 82 MP Vilnius Town Hall concert poster)
- en:Il turco in Italia (4 July 1837 Warsaw Teatr Wielki opera playbill)
- de:Alessandro Stradella (Oper) (20 June 1846 Warsaw Teatr Wielki red premiere playbill)
- pl:Alessandro Franchi (13 April 1878 Lech Year 1 No. 15 engraved portrait front page)

Saves deterministic receipts to `wave61_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave61_wiki_receipts.json')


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
		title='Bernhard Romberg',
		anchor='===Later life===',
		place_before=False,
		filename='Bernhard Romberg Vilnius Town Hall cello concert poster 20 December 1824 (Vilnius 1824 82 MP poster, Polona BJ Muz. DZS 2-17).jpg',
		caption='Concert poster for Bernhard Romberg\'s 20 December 1824 cello concert at [[Vilnius Town Hall]] with his children Karl and Bernardine',
		summary='Add 20 December 1824 Vilnius Town Hall concert poster for Bernhard Romberg (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Il turco in Italia',
		anchor='==Performance history==',
		place_before=False,
		filename='Teatr Wielki Warsaw 4 July 1837 opera playbill - Gioachino Rossini Turek we Wloszech Il turco in Italia (Warsaw 1837 25 MP poster, Polona DZS XIXA 6a).jpg',
		caption='1837 [[Grand Theatre, Warsaw]] playbill for Rossini\'s \'\'Il turco in Italia\'\' (\'\'Turek we Włoszech\'\', 4 July 1837)',
		summary='Add 1837 Grand Theatre Warsaw playbill for Rossini\'s Il turco in Italia (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Alessandro Stradella (Oper)',
		anchor='== Werkgeschichte ==',
		place_before=False,
		filename='Teatr Wielki Warsaw 20 June 1846 red premiere playbill - Friedrich von Flotow Alexander Stradella (Warsaw 1846 23 MP poster, Polona DZS XIXA 6a).jpg',
		caption='Theaterzettel der Warschauer Erstaufführung von \'\'Alessandro Stradella\'\' am [[Teatr Wielki (Warschau)|Teatr Wielki]] (20. Juni 1846)',
		summary='Theaterzettel der Warschauer Erstaufführung von Alessandro Stradella (1846) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Alessandro Franchi',
		anchor='== Bibliografia ==',
		place_before=True,
		filename='Lech Tygodnik Illustrowany Year 1 No. 15 - 13 April 1878 Cardinal Alessandro Franchi portrait front page (Poznan Jozef Chociszewski 1878, Polona P.24626 A).jpg',
		caption='Portret kardynała Alessandro Franchiego na pierwszej stronie poznańskiego tygodnika „Lech” (R. 1, nr 15, 13 kwietnia 1878)',
		summary='Dodano portret kardynała Alessandro Franchiego z tygodnika „Lech” (1878) (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 61 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 61 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

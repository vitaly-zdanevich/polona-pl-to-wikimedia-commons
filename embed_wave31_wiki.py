'''Embed verified Batch 37 Renaissance books, cartography, and illustrated sheet music into zero/low-image Wikipedia articles (de:Erasmus Stella [first image], en:Rigobert Bonne, en:Diederich Krug).

Saves deterministic receipts to `wave31_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave31_wiki_receipts.json')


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
		lang='de',
		title='Erasmus Stella',
		heading='== Leben und Wirken ==',
		filename='Erasmus Stella - De Borussiae antiquitatibus libri duo, Basel Johann Froben March 1518 Renaissance woodcut title page (Polona SD XVI.Qu.1471 adl.).jpg',
		caption='Titelseite von Erasmus Stellas \'\'De Borussiae antiquitatibus libri duo\'\' (Basel, Johann Froben, 1518)',
		summary='Titelseite der Erstausgabe von Erasmus Stellas De Borussiae antiquitatibus (Basel 1518) ergänzt (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Rigobert Bonne',
		heading='==Principal works==',
		filename='Rigobert Bonne - Mappa Galliae antiquae (Historical map of Roman Gaul), Venice P. Santini 1789 map (Polona ZZK 8 798).jpg',
		caption='\'\'Mappa Galliae antiquae\'\' by Rigobert Bonne, published in Venice by P. Santini (1789)',
		summary='Add 1789 Venice edition of Rigobert Bonne historical map of Roman Gaul (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Diederich Krug',
		heading='==External links==',
		filename='Diederich Krug after Franz Schubert - Schubert-Album (Lieder von Franz Schubert Op. 237 No. 12 Fruhlingssehnsucht), Braunschweig C. Weinholtz ca. 1870 illustrated cover (Polona Mus.III.163.589).jpg',
		caption='Illustrated cover of Diederich Krug\'s \'\'Schubert-Album\'\' piano arrangements, Op. 237 No. 12 (Braunschweig, ca. 1870)',
		summary='Add ca. 1870 illustrated sheet-music cover by Diederich Krug (Polona.pl / Wikimedia Commons)',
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
		if item.lang == 'de':
			embed_line = f'[[Datei:{item.filename}|mini|{item.caption}]]'
		else:
			embed_line = f'[[File:{item.filename}|thumb|{item.caption}]]'
		if item.heading == '==External links==':
			new_text = text.replace(item.heading, f'{embed_line}\n\n{item.heading}', 1)
		else:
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

	print(f'WAVE 31 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

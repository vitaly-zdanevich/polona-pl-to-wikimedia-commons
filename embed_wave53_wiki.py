'''Embed verified Batch 59 Polona scans into low-image direct-subject Wikipedia articles:
- en:Jan of Stobnica (1513 Kraków Florian Ungler Introductio in Ptholomei Cosmographiam title page)
- en:Historia Naturalis Brasiliae (1648 Elzevir 76.5 MP first-edition typographic title page)
- de:Daniel Schwenter (1625 Nuremberg Geometriae Practicae Novae engraved architectural title page)

Saves deterministic receipts to `wave53_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave53_wiki_receipts.json')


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
		title='Jan of Stobnica',
		anchor='== Works ==',
		place_before=False,
		filename='Jan ze Stobnicy - Introductio in Ptholomei Cosmographiam (Krakow Florian Ungler 1513 Renaissance title page, Polona SD XVI.Qu.6456).jpg',
		caption='Title page of Jan of Stobnica\'s \'\'Introductio in Ptholomei Cosmographiam\'\' (Kraków: Florian Ungler, 1513)',
		summary='Add 1513 Kraków title page of Jan of Stobnica\'s Introductio in Ptholomei Cosmographiam (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Historia Naturalis Brasiliae',
		anchor='== The work ==',
		place_before=False,
		filename='Willem Piso and Georg Marcgraf - Historia Naturalis Brasiliae (Amsterdam Louis Elzevir and Leiden Frans Hackius 1648 76.5 MP first edition title page, Polona BJ Cam. L. XV. 2a).jpg',
		caption='First-edition typographic title page of \'\'Historia Naturalis Brasiliae\'\' by Willem Piso and Georg Marcgraf (Amsterdam & Leiden: Elzevir / Hackius, 1648)',
		summary='Add 1648 Elzevir first-edition typographic title page of Historia Naturalis Brasiliae (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Daniel Schwenter',
		anchor='== Werke ==',
		place_before=False,
		filename='Daniel Schwenter - Geometriae Practicae Novae et Auctae Tractatus Vol. 1 (Nuremberg Simon Halbmayer 1625 engraved architectural title page, Polona BK II 002-1).jpg',
		caption='Gestochenes Titelblatt von Daniel Schwenters \'\'Geometriae Practicae Novae et Auctae Tractatus\'\', Band 1 (Nürnberg, 1625)',
		summary='Titelblatt von Daniel Schwenters Geometriae Practicae Novae (Nürnberg, 1625) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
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

	print(f'WAVE 53 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

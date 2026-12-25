'''Embed verified Batch 72 Polona scans into zero/low-image direct-subject Wikipedia articles:
- fr:Józef Warszewicz [first image!] (1861 Tygodnik Illustrowany No. 89 lifetime front-page portrait & biography)
- en:Józef Warszewicz (1861 Tygodnik Illustrowany No. 89 lifetime front-page portrait)
- en:Statutes of Casimir the Great (15th-century Statuta vislicensia Casimiri Magni manuscript leaf)
- pl:Statuty Kazimierza Wielkiego (15th-century Statuta Maioris Poloniae Casimiri Magni manuscript leaf)
- pl:Józef Czechowicz (fotograf) (1879-1882 Vilnius view published by Eliza Orzeszkowa's publishing house)
- de:Paul Soleillet (1878 Wędrowiec No. 92 contemporary front-page portrait & feature)
- de:Wojciech Stattler (1875 Kłosy No. 542 memorial front-page portrait)

Saves deterministic receipts to `wave66_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave66_wiki_receipts.json')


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
		lang='fr',
		title='Józef Warszewicz',
		anchor='== Biographie ==',
		place_before=False,
		filename='Tygodnik Illustrowany Vol. 3 No. 89 portrait of botanist Jozef Warszewicz (Warsaw Jozef Unger 8 June 1861 front page, Polona 7993628).jpg',
		caption='Portrait de Józef Warszewicz en une de l\'hebdomadaire \'\'Tygodnik Illustrowany\'\' (Varsovie, 8 juin 1861)',
		summary='Ajout du portrait d\'époque de Józef Warszewicz paru dans Tygodnik Illustrowany (1861) (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Józef Warszewicz',
		anchor='== Life ==',
		place_before=False,
		filename='Tygodnik Illustrowany Vol. 3 No. 89 portrait of botanist Jozef Warszewicz (Warsaw Jozef Unger 8 June 1861 front page, Polona 7993628).jpg',
		caption='Lifetime wood-engraved portrait and biographical feature on Józef Warszewicz on the front page of \'\'Tygodnik Illustrowany\'\' (Warsaw, 8 June 1861)',
		summary='Add 1861 lifetime front-page portrait of Józef Warszewicz from Tygodnik Illustrowany (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Statutes of Casimir the Great',
		anchor='==Statutes==',
		place_before=False,
		filename='Statuta vislicensia Casimiri Magni 15th-century manuscript of the Wislica Statutes of Casimir the Great (15th century rubricated folio, Polona Rps 12586 II).jpg',
		caption='15th-century Gothic Latin manuscript leaf of the Wiślica Statutes of Casimir the Great (\'\'Statuta vislicensia Casimiri Magni\'\', National Library of Poland)',
		summary='Add 15th-century manuscript leaf of Statuta vislicensia Casimiri Magni (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Statuty Kazimierza Wielkiego',
		anchor='=== Statut wielkopolski ===',
		place_before=False,
		filename='Statuta Maioris Poloniae Casimiri Magni 15th-century manuscript of the Greater Poland Statutes of Casimir the Great (15th century folio, Polona Rps 12585 II).jpg',
		caption='XV-wieczny rękopis statutu wielkopolskiego Kazimierza Wielkiego (\'\'Statuta Maioris Poloniae Casimiri Magni\'\', Biblioteka Narodowa)',
		summary='Dodano XV-wieczny rękopis statutu wielkopolskiego Kazimierza Wielkiego (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='pl',
		title='Józef Czechowicz (fotograf)',
		anchor='== Ojciec wileńskiej fotografii ==',
		place_before=False,
		filename='Jozef Czechowicz - View from Uzupis Zarzecze toward Gediminas Castle Hill in Vilnius (Vilnius Eliza Orzeszkowa Press 1879-1882 albumen photo, Polona F.27384-W).jpg',
		caption='Widok z Zarzecza na Górę Zamkową w Wilnie – fotografia Józefa Czechowicza wydana przez Wydawnictwo E. Orzeszkowej i S-ki (1879–1882)',
		summary='Dodano fotografię Wilna autorstwa Józefa Czechowicza (1879-1882) (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Paul Soleillet',
		anchor='== Leben ==',
		place_before=False,
		filename='Wedrowiec Series 3 1878 Vol. 4 No. 92 portrait of African explorer Paul Soleillet (Warsaw Jozef Unger 3 October 1878 front page, Polona P.35011 A).jpg',
		caption='Zeitgenössisches Porträt Paul Soleillets auf der Titelseite der Warschauer Zeitschrift \'\'Wędrowiec\'\' (3. Oktober 1878)',
		summary='Zeitgenössisches Porträt Paul Soleillets aus der Zeitschrift Wędrowiec (1878) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Wojciech Stattler',
		anchor='== Leben ==',
		place_before=False,
		filename='Klosy Vol. 21 No. 542 portrait of painter Wojciech Stattler (Warsaw S. Lewental 18 November 1875 front page, Polona P.35004 A).jpg',
		caption='Holzstichporträt Wojciech Stattlers auf der Titelseite der Warschauer Wochenschrift \'\'Kłosy\'\' vom 18. November 1875',
		summary='Holzstichporträt Wojciech Stattlers aus der Zeitschrift Kłosy (1875) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 66 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 66 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

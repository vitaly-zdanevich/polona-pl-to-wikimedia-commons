'''Embed verified Batch 76 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:De Arte Cabalistica [first image!] (March 1517 Hagenau first edition title page of Johannes Reuchlin's De arte cabalistica)
- en:Giovanni Francesco Pico della Mirandola (1612 Strasbourg title page of Strix sive De ludificatione daemonum)
- de:Gianfrancesco Pico della Mirandola (1612 Strasbourg title page of Strix sive De ludificatione daemonum)
- de:Theodor Zwinger der Ältere (1604 Basel title page of Theatri humanae vitae Vol. 25)
- en:Johann Ignaz von Felbiger (1751 Nuremberg 200 MP map of the Diocese of Wrocław drawn by Felbiger)
- pl:Jan Tyssowski (25 February 1846 original Kraków Uprising Dictator proclamation)
- de:Krakauer Aufstand (25 February 1846 original Kraków Uprising Dictator proclamation)
- pl:Stanisław Węgrzecki (13 May 1794 original Kościuszko Uprising proclamation)

Saves deterministic receipts to `wave70_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave70_wiki_receipts.json')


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
		title='De Arte Cabalistica',
		anchor='==See also==',
		place_before=True,
		filename='Johannes Reuchlin - De arte cabalistica libri tres Leoni X dicati (Hagenau Thomas Anshelm March 1517 42 MP first edition woodcut title page, Polona SD XVI.F.1715 adl.).jpg',
		caption='Title page of the March 1517 Hagenau first edition of Johannes Reuchlin\'s \'\'De arte cabalistica\'\' (Thomas Anshelm)',
		summary='Add March 1517 Hagenau first edition title page of Johannes Reuchlin\'s De arte cabalistica (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Giovanni Francesco Pico della Mirandola',
		anchor='==Selected works==',
		place_before=False,
		filename='Gianfrancesco Pico della Mirandola - Strix sive De ludificatione daemonum dialogi tres (Strasbourg Paul Ledertz 1612 title page, Polona SD XVII.3.8039 adl.).jpg',
		caption='Title page of the 1612 Strasbourg edition of Gianfrancesco Pico della Mirandola\'s witchcraft dialogue \'\'Strix, sive De ludificatione daemonum\'\'',
		summary='Add 1612 Strasbourg title page of Gianfrancesco Pico della Mirandola\'s Strix (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Gianfrancesco Pico della Mirandola',
		anchor='== Ausgaben ==',
		place_before=False,
		filename='Gianfrancesco Pico della Mirandola - Strix sive De ludificatione daemonum dialogi tres (Strasbourg Paul Ledertz 1612 title page, Polona SD XVII.3.8039 adl.).jpg',
		caption='Titelblatt der Straßburger Ausgabe von Gianfrancesco Pico della Mirandolas \'\'Strix, sive De ludificatione daemonum\'\' (1612)',
		summary='Titelblatt der Straßburger Ausgabe von Strix (1612) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Theodor Zwinger der Ältere',
		anchor='== Werke ==',
		place_before=False,
		filename='Theodor Zwinger - Theatri humanae vitae Vol. 25 de vita hominis solitaria (Basel Sebastian Henricpetri 1604 title page, Polona SD XVII.4.6287 XXV adl.).jpg',
		caption='Titelblatt des 25. Bandes von Theodor Zwingers Enzyklopädie \'\'Theatrum humanae vitae\'\' (Basel: Sebastian Henricpetri, 1604)',
		summary='Titelblatt von Theodor Zwingers Theatrum humanae vitae (Basel, 1604) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Johann Ignaz von Felbiger',
		anchor='==Life==',
		place_before=False,
		filename='Johann Ignaz von Felbiger and Homann Heirs - Amplissimi Episcopatus Wratislaviensis Diocese of Wroclaw (Nuremberg 1751 200 MP hand-colored map, Polona ZZK 5 632).jpg',
		caption='1751 map of the Diocese of Wrocław (\'\'Amplissimi Episcopatus Wratislaviensis\'\') drawn by Johann Ignaz von Felbiger and published by Homann Heirs',
		summary='Add 1751 map of the Diocese of Wrocław drawn by Johann Ignaz von Felbiger (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Jan Tyssowski',
		anchor='== Życiorys ==',
		place_before=False,
		filename='Krakow Uprising 25 February 1846 proclamation Dyktator do Narodu Polskiego signed by Jan Tyssowski (Krakow 1846 original broadside, Polona DZS IA 2d Cim.).jpg',
		caption='Oryginalna odezwa dyktatora Jana Tyssowskiego \'\'Dyktator do Narodu Polskiego\'\' z 25 lutego 1846 roku (Biblioteka Narodowa)',
		summary='Dodano oryginalną odezwę dyktatora Jana Tyssowskiego z 25 lutego 1846 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Krakauer Aufstand',
		anchor='== Verlauf ==',
		place_before=False,
		filename='Krakow Uprising 25 February 1846 proclamation Dyktator do Narodu Polskiego signed by Jan Tyssowski (Krakow 1846 original broadside, Polona DZS IA 2d Cim.).jpg',
		caption='Originalproklamation des Diktators Jan Tyssowski vom 25. Februar 1846 während des Krakauer Aufstands (\'\'Dyktator do Narodu Polskiego\'\')',
		summary='Originalproklamation Jan Tyssowskis vom 25. Februar 1846 ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Stanisław Węgrzecki',
		anchor='== Życiorys ==',
		place_before=False,
		filename='Kosciuszko Uprising 13 May 1794 proclamation signed by Stanislaw Wegrzecki Obwieszczenie Deputacji (Warsaw 1794 original broadside, Polona SD W.4.263).jpg',
		caption='Obwieszczenie Deputacji z 13 maja 1794 roku w okresie insurekcji kościuszkowskiej, podpisane przez Stanisława Węgrzeckiego',
		summary='Dodano obwieszczenie z 13 maja 1794 roku podpisane przez Stanisława Węgrzeckiego (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 70 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 70 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

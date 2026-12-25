'''Embed verified Batch 82 Polona scans into zero/low-image direct-subject Wikipedia articles:
- pl:Flis, to jest Spuszczanie statków Wisłą i inszymi rzekami do niej przypadającymi [first image!] (1595 Kraków first edition title page)
- pl:Józef Jarecki [first image!] (ca. 1865 Warsaw piano galop cover on Verdi's Un ballo in maschera)
- en:De casibus virorum illustrium (ca. 1520 Paris woodcut title page of Boccaccio's De casibus)
- en:Genealogia Deorum Gentilium (1511 Venice woodcut title page of Boccaccio's Genealogiae)
- en:François Hotman (1588 Lyon title page of Vetus-renovatus commentarius in quatuor libros institutionum)
- fr:François Hotman (1588 Lyon title page of Vetus-renovatus commentarius in quatuor libros institutionum)
- en:Franz Hünten (1838 Mainz title page of Trois Thèmes Élégants Op. 94 No. 2)
- de:Franz Hünten (1838 Mainz title page of Trois Thèmes Élégants Op. 94 No. 2)
- fr:Franz Hünten (1838 Mainz title page of Trois Thèmes Élégants Op. 94 No. 2)
- de:Sebastian Fabian Klonowic (1595 Kraków first edition title page of Flis)

Saves deterministic receipts to `wave76_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave76_wiki_receipts.json')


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
		title='Flis, to jest Spuszczanie statków Wisłą i inszymi rzekami do niej przypadającymi',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Sebastian Fabian Klonowic - Flis to jest Spuszczanie statkow Wisla Vistula rafting poem (Krakow Sebastian Sternacki 1595 first edition title page, Polona Cim. 5118).jpg',
		caption='Strona tytułowa pierwszego wydania poematu \'\'Flis\'\' Sebastiana Fabiana Klonowica (Kraków, drukarnia Sebastiana Sternackiego, 1595)',
		summary='Dodano stronę tytułową pierwszego wydania poematu Flis z 1595 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='pl',
		title='Józef Jarecki',
		anchor='== Kompozycje ==',
		place_before=False,
		filename='Jozef Jarecki after Giuseppe Verdi - Galop z opery Bal maskowy Un ballo in maschera for piano (Warsaw J. Muller ca. 1865 cover, Polona Mus.III.84.516).jpg',
		caption='Okładka wydania nutowego \'\'Galopu z opery J. Verdiego Bal maskowy\'\' w opracowaniu Józefa Jareckiego (Warszawa, J. Müller, ok. 1865)',
		summary='Dodano okładkę wydania nutowego Józefa Jareckiego z ok. 1865 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='De casibus virorum illustrium',
		anchor='==Overview==',
		place_before=False,
		filename='Giovanni Boccaccio - De casibus illustrium virorum libri novem woodcut title page (Paris Jean Gourmont and Jean Petit ca. 1520, Polona SD XVI.F.1786a).jpg',
		caption='Title page of the ca. 1520 Paris edition of Giovanni Boccaccio\'s \'\'De casibus illustrium virorum\'\' (Jean Gourmont and Jean Petit)',
		summary='Add ca. 1520 Paris title page of Giovanni Boccaccio\'s De casibus illustrium virorum (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Genealogia Deorum Gentilium',
		anchor='== Overview ==',
		place_before=False,
		filename='Giovanni Boccaccio - Genealogiae deorum gentilium with St Bartholomew woodcut (Venice Agostino Zani 15 November 1511 title page, Polona SD XVI.F.3166).jpg',
		caption='Title page of the 1511 Venice edition of Giovanni Boccaccio\'s \'\'Genealogiae deorum gentilium\'\' (Agostino Zani)',
		summary='Add 1511 Venice title page of Giovanni Boccaccio\'s Genealogiae deorum gentilium (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='François Hotman',
		anchor='== Work ==',
		place_before=False,
		filename='Francois Hotman - Vetus-renovatus commentarius in quatuor libros institutionum iuris civilis (Lyon Antonius Candidus 1588 title page, Polona SD XVI.F.1490).jpg',
		caption='Title page of François Hotman\'s Roman-law commentary \'\'Vetus-renovatus commentarius in quatuor libros institutionum iuris civilis\'\' (Lyon, 1588)',
		summary='Add 1588 Lyon title page of Francois Hotman\'s Roman-law commentary (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='fr',
		title='François Hotman',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Francois Hotman - Vetus-renovatus commentarius in quatuor libros institutionum iuris civilis (Lyon Antonius Candidus 1588 title page, Polona SD XVI.F.1490).jpg',
		caption='Page de titre du commentaire de droit romain de François Hotman \'\'Vetus-renovatus commentarius in quatuor libros institutionum iuris civilis\'\' (Lyon, 1588)',
		summary='Ajout de la page de titre du commentaire de droit romain de François Hotman (Lyon, 1588, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Franz Hünten',
		anchor='==Bibliography==',
		place_before=True,
		filename='Franz Hunten - Trois Themes Elegants Op. 94 No. 2 Theme du Crociato de Meyerbeer (Mainz B. Schott 1838 title page, Polona Mus.III.95.914).jpg',
		caption='Title page of Franz Hünten\'s \'\'Trois Thèmes Élégants\'\' Op. 94 No. 2 for piano (Mainz: B. Schott, 1838)',
		summary='Add 1838 Mainz title page of Franz Hunten\'s Trois Themes Elegants Op. 94 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Franz Hünten',
		anchor='== Literatur ==',
		place_before=True,
		filename='Franz Hunten - Trois Themes Elegants Op. 94 No. 2 Theme du Crociato de Meyerbeer (Mainz B. Schott 1838 title page, Polona Mus.III.95.914).jpg',
		caption='Titelblatt von Franz Hüntens \'\'Trois Thèmes Élégants\'\' op. 94 Nr. 2 für Klavier (Mainz, B. Schott, 1838)',
		summary='Titelblatt von Franz Hüntens Trois Thèmes Élégants op. 94 (Mainz, 1838) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Franz Hünten',
		anchor='== Bibliographie ==',
		place_before=True,
		filename='Franz Hunten - Trois Themes Elegants Op. 94 No. 2 Theme du Crociato de Meyerbeer (Mainz B. Schott 1838 title page, Polona Mus.III.95.914).jpg',
		caption='Page de titre des \'\'Trois Thèmes Élégants\'\' op. 94 n° 2 pour piano de Franz Hünten (Mayence, B. Schott, 1838)',
		summary='Ajout de la page de titre des Trois Thèmes Élégants op. 94 de Franz Hünten (1838, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Sebastian Fabian Klonowic',
		anchor='== Literatur ==',
		place_before=True,
		filename='Sebastian Fabian Klonowic - Flis to jest Spuszczanie statkow Wisla Vistula rafting poem (Krakow Sebastian Sternacki 1595 first edition title page, Polona Cim. 5118).jpg',
		caption='Titelblatt der Krakauer Erstausgabe von Sebastian Fabian Klonowics Weichselflößer-Poem \'\'Flis\'\' (1595)',
		summary='Titelblatt der Erstausgabe von Sebastian Fabian Klonowics Flis (Krakau, 1595) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 76 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 76 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 92 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Statutes of Nieszawa [first image!] (15th-century Statuta Nyeschaviensia manuscript leaf)
- pl:Statuty nieszawskie [first image!] (15th-century Statuta Nyeschaviensia manuscript leaf)
- de:Statut von Nieszawa [first image!] (15th-century Statuta Nyeschaviensia manuscript leaf)
- ru:Нешавские статуты [first image!] (15th-century Statuta Nyeschaviensia manuscript leaf)
- uk:Нешавські статути 1454 року [first image!] (15th-century Statuta Nyeschaviensia manuscript leaf)
- fr:Maometto II [first image on 31 KB article!] (1823 Vienna Artaria Maometto Secondo piano score arr. Franz Schoberlechner)
- en:Maometto II (1823 Vienna Artaria Maometto Secondo piano score arr. Franz Schoberlechner)
- de:Maometto II (1823 Vienna Artaria Maometto Secondo piano score arr. Franz Schoberlechner)
- de:Franz Schoberlechner (1823 Vienna Artaria Maometto Secondo piano reduction by Franz Schoberlechner)
- fr:Henri Herz (ca. 1831-1840 Mainz Schott Variations sur La Cenerentola Op. 60)
- en:Camposanto Monumentale (ante 1882 105 MP Carlo Naya pre-WWII photo of Benozzo Gozzoli's Vintage and Drunkenness of Noah fresco)
- de:Camposanto Monumentale (ante 1882 105 MP Carlo Naya pre-WWII photo of Benozzo Gozzoli's Vintage and Drunkenness of Noah fresco)

Saves deterministic receipts to `wave86_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave86_wiki_receipts.json')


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
		title='Statutes of Nieszawa',
		anchor='The \'\'\'Nieszawa Statutes\'\'\'',
		place_before=True,
		filename='Statuta Nyeschaviensia Statutes of Nieszawa 15th-century rubricated Polish legal manuscript leaf (Polona Rps 12590 II).jpg',
		caption='15th-century Polish rubricated manuscript opening leaf of the \'\'Statuta Nyeschaviensia\'\' (National Library of Poland)',
		summary='Add 15th-century manuscript leaf of the Statutes of Nieszawa (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='pl',
		title='Statuty nieszawskie',
		anchor='\'\'\'Statuty nieszawskie 1454\'\'\'',
		place_before=True,
		filename='Statuta Nyeschaviensia Statutes of Nieszawa 15th-century rubricated Polish legal manuscript leaf (Polona Rps 12590 II).jpg',
		caption='Karta początkowa XV-wiecznego rękopisu \'\'Statuta Nyeschaviensia\'\' ze zbiorów [[Biblioteka Narodowa (Warszawa)|Biblioteki Narodowej]]',
		summary='Dodanie XV-wiecznego rękopisu statutów nieszawskich ze zbiorów Biblioteki Narodowej (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Statut von Nieszawa',
		anchor='\'\'\'Statut von Nieszawa\'\'\'',
		place_before=True,
		filename='Statuta Nyeschaviensia Statutes of Nieszawa 15th-century rubricated Polish legal manuscript leaf (Polona Rps 12590 II).jpg',
		caption='Rubriziertes Eröffnungsblatt einer Handschrift der \'\'Statuta Nyeschaviensia\'\' aus dem 15. Jahrhundert (Polnische Nationalbibliothek)',
		summary='Handschriftenblatt der Statuta Nyeschaviensia (15. Jh.) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='ru',
		title='Нешавские статуты',
		anchor='\'\'\'Не́шавские стату́ты 1454',
		place_before=True,
		filename='Statuta Nyeschaviensia Statutes of Nieszawa 15th-century rubricated Polish legal manuscript leaf (Polona Rps 12590 II).jpg',
		caption='Начальный лист польской рукописи \'\'Statuta Nyeschaviensia\'\' XV века (Национальная библиотека Польши)',
		summary='Добавлен начальный лист рукописи Нешавских статутов XV века (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='uk',
		title='Нешавські статути 1454 року',
		anchor='\'\'\'Неша́вські стату́ти 1454\'\'\'',
		place_before=True,
		filename='Statuta Nyeschaviensia Statutes of Nieszawa 15th-century rubricated Polish legal manuscript leaf (Polona Rps 12590 II).jpg',
		caption='Початковий аркуш польського рукопису \'\'Statuta Nyeschaviensia\'\' XV століття (Національна бібліотека Польщі)',
		summary='Додано початковий аркуш рукопису Нешавських статутів XV ст. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='fr',
		title='Maometto II',
		anchor='=== Révision de Venise et autres productions en Europe, 1822–1826 ===',
		place_before=False,
		filename='Gioachino Rossini arranged by Franz Schoberlechner - Maometto Secondo dramma in due atti piano score (Vienna Artaria 1823 title page, Polona Mus.II 20.754 Cim.).jpg',
		caption='Page de titre de la réduction pour piano seul de \'\'Maometto Secondo\'\' arrangée par [[Franz Schoberlechner]] (Vienne, Artaria, 1823)',
		summary='Ajout de la page de titre de la partition viennoise de 1823 de Maometto Secondo (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Maometto II',
		anchor='=== The Venice version and other productions in Europe, 1823–1826 ===',
		place_before=False,
		filename='Gioachino Rossini arranged by Franz Schoberlechner - Maometto Secondo dramma in due atti piano score (Vienna Artaria 1823 title page, Polona Mus.II 20.754 Cim.).jpg',
		caption='Title page of the 1823 Viennese solo-piano reduction of \'\'Maometto Secondo\'\' arranged by Franz Schoberlechner (Artaria)',
		summary='Add 1823 Viennese Artaria piano score title page of Maometto Secondo (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Maometto II',
		anchor='== Werkgeschichte ==',
		place_before=False,
		filename='Gioachino Rossini arranged by Franz Schoberlechner - Maometto Secondo dramma in due atti piano score (Vienna Artaria 1823 title page, Polona Mus.II 20.754 Cim.).jpg',
		caption='Titelseite des Wiener Klavierauszugs zu \'\'Maometto Secondo\'\' in der Bearbeitung von [[Franz Schoberlechner]] (Artaria, 1823)',
		summary='Titelseite des Wiener Klavierauszugs von Maometto Secondo (Artaria 1823) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Franz Schoberlechner',
		anchor='== Leben und Werk ==',
		place_before=False,
		filename='Gioachino Rossini arranged by Franz Schoberlechner - Maometto Secondo dramma in due atti piano score (Vienna Artaria 1823 title page, Polona Mus.II 20.754 Cim.).jpg',
		caption='Titelseite von Schoberlechners Klavierbearbeitung von [[Gioachino Rossini]]s Oper \'\'[[Maometto II|Maometto Secondo]]\'\' (Wien, Artaria, 1823)',
		summary='Titelseite von Schoberlechners Klavierbearbeitung von Rossinis Maometto Secondo (Wien 1823) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Henri Herz',
		anchor='== Biographie ==',
		place_before=False,
		filename='Henri Herz after Gioachino Rossini - Variations pour le pianoforte sur une Cavatine de La Cenerentola Op. 60 (Mainz B. Schott ca. 1831-1840 title page, Polona Mus.III.94.331).jpg',
		caption='Page de titre des \'\'Variations pour le pianoforte sur une Cavatine de La Cenerentola de Rossini\'\', op. 60 d\'Henri Herz (Mayence, B. Schott, vers 1831–1840)',
		summary='Ajout de la page de titre des Variations sur La Cenerentola op. 60 d\'Henri Herz (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Camposanto Monumentale',
		anchor='==Frescoes==',
		place_before=False,
		filename='Carlo Naya - Benozzo Gozzoli Vintage and Drunkenness of Noah fresco in Camposanto Monumentale Pisa 105 MP pre-WWII photograph (ante 1882, Polona F.18068).jpg',
		caption='Pre-World War II albumen photograph by [[Carlo Naya]] (ante 1882) documenting [[Benozzo Gozzoli]]\'s \'\'Vintage and Drunkenness of Noah\'\' fresco in the Camposanto before the 1944 fire',
		summary='Add pre-1882 Carlo Naya photograph of Benozzo Gozzoli\'s destroyed Camposanto fresco (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Camposanto Monumentale',
		anchor='Vor der schweren Zerstörung des Camposanto durch die Bomben',
		place_before=True,
		filename='Carlo Naya - Benozzo Gozzoli Vintage and Drunkenness of Noah fresco in Camposanto Monumentale Pisa 105 MP pre-WWII photograph (ante 1882, Polona F.18068).jpg',
		caption='Historische Aufnahme von [[Carlo Naya]] (vor 1882): Ausschnitt aus [[Benozzo Gozzoli]]s Fresko \'\'Weinlese und Trunkenheit Noahs\'\' im Camposanto vor der Zerstörung 1944',
		summary='Historische Aufnahme von Carlo Naya (vor 1882) eines 1944 zerstörten Gozzoli-Freskos ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 86 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 86 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

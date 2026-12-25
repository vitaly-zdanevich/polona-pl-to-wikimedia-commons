'''Embed verified Batch 80 Polona scans into zero/low-image direct-subject Wikipedia articles:
- fr:Jan Krzysztof Kluk [first image!] (1869 Tygodnik Illustrowany front-page portrait & biography)
- en:John Andrew Stevenson (ca. 1821 Dublin first-edition score of And Will He Not Come Again)
- en:Henri Herz (1832 Mainz illustrated cover of Les trois Grâces Op. 68 No. 3)
- en:Giacomo Gotifredo Ferrari (1811 London engraved title page of The Twenty First of May 1811)
- de:John Thomas (Harfenist) (1862 London first-edition title page of Welsh Melodies Vol. 1)
- en:John Thomas (harpist) (1862 London first-edition title page of Welsh Melodies Vol. 1)
- de:Andrzej Artur Zamoyski (1861 Warsaw Karol Beyer studio photograph)
- en:Edward Rastawiecki (1857-1860 Warsaw Karol Beyer carte-de-visite photograph)
- ru:Добжиньский, Игнаций Феликс (1867 Kłosy front-page obituary portrait & biography)
- fr:Ignacy Feliks Dobrzyński (1867 Kłosy front-page obituary portrait & biography)

Saves deterministic receipts to `wave74_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave74_wiki_receipts.json')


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
		title='Jan Krzysztof Kluk',
		anchor='== Biographie ==',
		place_before=False,
		filename='Tygodnik Illustrowany Series 2 Vol. 3 No. 73 portrait of Polish naturalist Jan Krzysztof Kluk (Warsaw Jozef Unger 22 May 1869 front page, Polona 07010b91).jpg',
		caption='Portrait gravé et notice biographique de Jan Krzysztof Kluk en première page de l\'hebdomadaire varsovien \'\'Tygodnik Illustrowany\'\' (22 mai 1869)',
		summary='Ajout du portrait gravé de Jan Krzysztof Kluk paru dans Tygodnik Illustrowany en 1869 (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='John Andrew Stevenson',
		anchor='==Music==',
		place_before=False,
		filename='Sir John Andrew Stevenson - And Will He Not Come Again Shakespeares Ophelia glee for three voices (Dublin W. Power ca. 1821 score, Polona Mus.III.127.093).jpg',
		caption='First-edition Dublin score of Sir John Andrew Stevenson\'s glee \'\'And Will He Not Come Again (Shakespeare\'s Ophelia)\'\' (W. Power, ca. 1821)',
		summary='Add ca. 1821 Dublin first-edition score of Sir John Andrew Stevenson\'s And Will He Not Come Again (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Henri Herz',
		anchor='==Works==',
		place_before=False,
		filename='Henri Herz - Les trois Graces Op. 68 No. 3 Cavatines de Bellini Rossini Donizetti illustrated cover (Mainz B. Schott 1832, Polona Mus.III.100.029).jpg',
		caption='Illustrated lithograph title page of Henri Herz\'s \'\'Les trois Grâces\'\' Op. 68 No. 3 (Mainz: B. Schott, 1832)',
		summary='Add 1832 illustrated title page of Henri Herz\'s Les trois Graces Op. 68 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Giacomo Gotifredo Ferrari',
		anchor='==Principal works==',
		place_before=False,
		filename='Giacomo Gotifredo Ferrari - The Twenty First of May 1811 favorite waltzer for pianoforte or harp (London 1811 title page, Polona Mus.III.147.100).jpg',
		caption='Engraved London title page of Giacomo Gotifredo Ferrari\'s \'\'The Twenty First of May 1811\'\' for pianoforte or harp (1811)',
		summary='Add 1811 London engraved title page of Giacomo Gotifredo Ferrari\'s The Twenty First of May 1811 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='John Thomas (Harfenist)',
		anchor='== Diskografie ==',
		place_before=True,
		filename='John Thomas Pencerdd Gwalia - Welsh Melodies with Welsh and English Poetry Vol. 1 (London Addison Hollier and Lucas 1862 title page, Polona Mus.III.86.173).jpg',
		caption='Titelblatt der Londoner Erstausgabe von John Thomas’ Sammlung \'\'Welsh Melodies\'\', Band 1 (1862)',
		summary='Titelblatt der Erstausgabe von John Thomas’ Welsh Melodies (London, 1862) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='John Thomas (harpist)',
		anchor='==Publications==',
		place_before=False,
		filename='John Thomas Pencerdd Gwalia - Welsh Melodies with Welsh and English Poetry Vol. 1 (London Addison Hollier and Lucas 1862 title page, Polona Mus.III.86.173).jpg',
		caption='First-edition title page of John Thomas\'s \'\'Welsh Melodies, with Welsh and English Poetry\'\', Vol. 1 (London: Addison, Hollier & Lucas, 1862)',
		summary='Add 1862 London first-edition title page of John Thomas\'s Welsh Melodies Vol. 1 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Andrzej Artur Zamoyski',
		anchor='== Leben ==',
		place_before=False,
		filename='Karol Beyer - Studio portrait of Count Andrzej Artur Zamoyski (Warsaw 1861 albumen print, Polona F.68928).jpg',
		caption='Atelierporträt von Graf Andrzej Artur Zamoyski, aufgenommen von [[Karol Beyer]] in Warschau (1861)',
		summary='Atelierfotografie von Andrzej Artur Zamoyski von Karol Beyer (Warschau, 1861) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Edward Rastawiecki',
		anchor='==Works==',
		place_before=False,
		filename='Karol Beyer - Studio carte-de-visite portrait of art historian Edward Rastawiecki (Warsaw 1857-1860 albumen print, Polona F.119173).jpg',
		caption='Carte-de-visite studio photograph of Edward Rastawiecki by [[Karol Beyer]] (Warsaw, 1857–1860)',
		summary='Add 1857-1860 Warsaw Karol Beyer studio photograph of Edward Rastawiecki (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='ru',
		title='Добжиньский, Игнаций Феликс',
		anchor='== Биография ==',
		place_before=False,
		filename='Klosy Vol. 5 No. 121 obituary portrait of Polish composer Ignacy Feliks Dobrzynski (Warsaw S. Lewental 24 October 1867 front page, Polona c9102a10).jpg',
		caption='Некролог и гравированный портрет Игнация Феликса Добжиньского на первой полосе варшавского еженедельника \'\'Kłosy\'\' (24 октября 1867)',
		summary='Добавлен некролог и портрет Игнация Феликса Добжиньского из журнала Kłosy (1867, Polona.pl / Wikimedia Commons)',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='fr',
		title='Ignacy Feliks Dobrzyński',
		anchor='== Biographie ==',
		place_before=False,
		filename='Klosy Vol. 5 No. 121 obituary portrait of Polish composer Ignacy Feliks Dobrzynski (Warsaw S. Lewental 24 October 1867 front page, Polona c9102a10).jpg',
		caption='Portrait commémoratif et notice nécrologique d\'Ignacy Feliks Dobrzyński en une de l\'hebdomadaire varsovien \'\'Kłosy\'\' (24 octobre 1867)',
		summary='Ajout du portrait nécrologique d\'Ignacy Feliks Dobrzyński paru dans Kłosy en 1867 (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
)


def main() -> None:
	'''Apply Wave 74 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 74 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

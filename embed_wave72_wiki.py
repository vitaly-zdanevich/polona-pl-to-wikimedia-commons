'''Embed verified Batch 78 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Hieronymus Balbus [first image!] (ca. 1490-1495 Leipzig incunabulum title page of Epigrammata)
- de:Girolamo Balbi [first image!] (ca. 1490-1495 Leipzig incunabulum title page of Epigrammata)
- ru:Гейденштейн, Рейнгольд [first image!] (1584 Kraków first edition title page of De bello Moscovitico)
- de:Reinhold Heidenstein [first image!] (1584 Kraków first edition title page of De bello Moscovitico)
- pl:Reinhold Heidenstein (1584 Kraków first edition title page of De bello Moscovitico)
- en:Caspar Peucer (1553 Wittenberg title page of Elementa Doctrinae De Circulis Coelestibus)
- de:Andrzej Patrycy Nidecki (1583 Kraków title page of Notae in duas M. Tullii Ciceronis orationes)
- de:August Cieszkowski (1861 Tygodnik Illustrowany lifetime front-page portrait & feature)

Saves deterministic receipts to `wave72_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave72_wiki_receipts.json')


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
		title='Hieronymus Balbus',
		anchor='==Scholar==',
		place_before=False,
		filename='Hieronymus Balbus Girolamo Balbi - Epigrammata (Leipzig Konrad Kachelofen ca. 1490-1495 incunabulum title page, Polona BJ St. Dr. Inc. 189).jpg',
		caption='Title page of the ca. 1490–1495 Leipzig incunabulum edition of Hieronymus Balbus\'s \'\'Epigrammata\'\' (Konrad Kachelofen)',
		summary='Add ca. 1490-1495 Leipzig incunabulum title page of Hieronymus Balbus\'s Epigrammata (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Girolamo Balbi',
		anchor='== Leben ==',
		place_before=False,
		filename='Hieronymus Balbus Girolamo Balbi - Epigrammata (Leipzig Konrad Kachelofen ca. 1490-1495 incunabulum title page, Polona BJ St. Dr. Inc. 189).jpg',
		caption='Titelblatt der Leipziger Inkunabelausgabe von Girolamo Balbis \'\'Epigrammata\'\' (Konrad Kachelofen, um 1490–1495)',
		summary='Titelblatt der Leipziger Inkunabelausgabe von Girolamo Balbis Epigrammata (um 1490-1495) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='ru',
		title='Гейденштейн, Рейнгольд',
		anchor='=== Избранные сочинения ===',
		place_before=False,
		filename='Reinhold Heidenstein - De bello Moscovitico commentariorum lib. sex Livonian War chronicle (Krakow Officina Lazari 1584 first edition title page, Polona SD XVI.F.56).jpg',
		caption='Титульный лист первого краковского издания труда Рейнгольда Гейденштейна \'\'De bello Moscovitico commentariorum lib. sex\'\' (1584)',
		summary='Добавлен титульный лист первого издания De bello Moscovitico (Краков, 1584) Рейнгольда Гейденштейна (Polona.pl / Wikimedia Commons)',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='de',
		title='Reinhold Heidenstein',
		anchor='== Werkauswahl ==',
		place_before=False,
		filename='Reinhold Heidenstein - De bello Moscovitico commentariorum lib. sex Livonian War chronicle (Krakow Officina Lazari 1584 first edition title page, Polona SD XVI.F.56).jpg',
		caption='Titelblatt der Krakauer Erstausgabe von Reinhold Heidensteins \'\'De bello Moscovitico commentariorum lib. sex\'\' (1584)',
		summary='Titelblatt der Erstausgabe von Reinhold Heidensteins De bello Moscovitico (1584) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Reinhold Heidenstein',
		anchor='=== Ważniejsze dzieła ===',
		place_before=False,
		filename='Reinhold Heidenstein - De bello Moscovitico commentariorum lib. sex Livonian War chronicle (Krakow Officina Lazari 1584 first edition title page, Polona SD XVI.F.56).jpg',
		caption='Strona tytułowa pierwszego wydania \'\'De bello Moscovitico commentariorum lib. sex\'\' Reinholda Heidensteina (Kraków, Drukarnia Łazarzowa, 1584)',
		summary='Dodano stronę tytułową pierwszego wydania De bello Moscovitico Reinholda Heidensteina z 1584 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Caspar Peucer',
		anchor='==Works (incomplete)==',
		place_before=False,
		filename='Caspar Peucer - Elementa Doctrinae De Circulis Coelestibus Et Primo Motu with armillary sphere woodcut (Wittenberg Johann Krafft 1553 title page, Polona BJ Bien. G. II. 10a).jpg',
		caption='Title page of Caspar Peucer\'s \'\'Elementa Doctrinae De Circulis Coelestibus\'\' with armillary sphere woodcut (Wittenberg: Johann Krafft, 1553)',
		summary='Add 1553 Wittenberg title page of Caspar Peucer\'s Elementa Doctrinae De Circulis Coelestibus (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Andrzej Patrycy Nidecki',
		anchor='== Leben ==',
		place_before=False,
		filename='Andrzej Patrycy Nidecki - Notae in duas M. Tullii Ciceronis orationes dedicated to Jan Zamoyski (Krakow Officina Lazari 1583 title page, Polona 11672049).jpg',
		caption='Titelblatt von Andrzej Patrycy Nideckis Cicero-Kommentar \'\'Notae in duas M. Tullii Ciceronis orationes\'\' (Krakau, 1583)',
		summary='Titelblatt von Andrzej Patrycy Nideckis Cicero-Kommentar (Krakau, 1583) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='August Cieszkowski',
		anchor='== Philosophie ==',
		place_before=False,
		filename='Tygodnik Illustrowany Vol. 3 No. 85 portrait of philosopher August Cieszkowski (Warsaw Jozef Unger 11 May 1861 front page, Polona 7993611).jpg',
		caption='Zeitgenössisches Porträt August Cieszkowskis auf der Titelseite der Warschauer Wochenschrift \'\'Tygodnik Illustrowany\'\' (11. Mai 1861)',
		summary='Zeitgenössisches Porträt August Cieszkowskis aus Tygodnik Illustrowany (1861) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 72 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 72 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

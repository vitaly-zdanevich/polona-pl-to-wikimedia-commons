'''Embed verified Batch 77 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Carolus Maneken [first image!] (1493 Strasbourg Georg Husner incunabulum title page of Formulae epistolarum)
- pl:Karol de Perthées [first image!] (1773 Warsaw 129 MP Carte Générale & Itinéraire de Pologne)
- en:Samuel Przypkowski (1630 Amsterdam title page of Dissertatio de pace et concordia ecclesiae)
- pl:Samuel Przypkowski (1630 Amsterdam title page of Dissertatio de pace et concordia ecclesiae)
- en:Jonasz Szlichtyng (1634 Raków title page of Commentarius in Epistolam ad Hebraeos)
- pl:Jonasz Szlichtyng (1634 Raków title page of Commentarius in Epistolam ad Hebraeos)
- de:Aegidius Strauch II. (1670 title page of De Computo Gregoriano)
- en:Bartholomäus Keckermann (1606 Hanau title page of Systema logicae)
- de:Bartholomäus Keckermann (1606 Hanau title page of Systema logicae)
- de:Zygmunt Noskowski (1886-1891 Breslau first edition cover of Morskie Oko / Das Meerauge Op. 19)
- en:Zygmunt Noskowski (1886-1891 Breslau first edition cover of Morskie Oko / Das Meerauge Op. 19)
- de:Władysław Żeleński (1890-1891 Kraków first edition cover of Te rozkwitłe cicho drzewa)

Saves deterministic receipts to `wave71_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave71_wiki_receipts.json')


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
		title='Carolus Maneken',
		anchor='==Notes==',
		place_before=True,
		filename='Carolus Maneken Viruli - Formulae epistolarum (Strasbourg Georg Husner 1493 Gothic incunabulum title page, Polona BJ St. Dr. Inc. 61).jpg',
		caption='Title page of the 1493 Strasbourg incunabulum edition of Carolus Maneken\'s \'\'Formulae epistolarum\'\' (Georg Husner)',
		summary='Add 1493 Strasbourg incunabulum title page of Carolus Maneken\'s Formulae epistolarum (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Karol de Perthées',
		anchor='== Życiorys ==',
		place_before=False,
		filename='Karol de Perthees - Carte Generale et Itineraire de Pologne (Warsaw Michal Groll 1773 129 MP Enlightenment map of Poland, Polona ZZK 283).jpg',
		caption='\'\'Carte Générale & Itinéraire de Pologne\'\' Karola de Perthéesa (Warszawa, Michał Gröll, 1773)',
		summary='Dodano mapę Polski Karola de Perthéesa z 1773 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Samuel Przypkowski',
		anchor='==Works==',
		place_before=False,
		filename='Samuel Przypkowski - Anonymi dissertatio De pace et concordia ecclesiae (Eleutheropolis Amsterdam 1630 Socinian toleration treatise title page, Polona SD XVII.1.543).jpg',
		caption='Title page of the 1630 Amsterdam (\'\'Eleutheropolis\'\') edition of Samuel Przypkowski\'s \'\'Dissertatio de pace et concordia ecclesiae\'\'',
		summary='Add 1630 Amsterdam title page of Samuel Przypkowski\'s De pace et concordia ecclesiae (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Samuel Przypkowski',
		anchor='=== Ważniejsze utwory ===',
		place_before=False,
		filename='Samuel Przypkowski - Anonymi dissertatio De pace et concordia ecclesiae (Eleutheropolis Amsterdam 1630 Socinian toleration treatise title page, Polona SD XVII.1.543).jpg',
		caption='Strona tytułowa traktatu Samuela Przypkowskiego \'\'Dissertatio de pace et concordia ecclesiae\'\' (Amsterdam, 1630)',
		summary='Dodano stronę tytułową traktatu Samuela Przypkowskiego De pace et concordia ecclesiae (1630) (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Jonasz Szlichtyng',
		anchor='== Major works ==',
		place_before=False,
		filename='Jonasz Szlichtyng - Commentarius In Epistolam ad Hebraeos (Rakow Pawel Sternacki 1634 Polish Brethren press title page, Polona BJ St. Dr. 311283 I).jpg',
		caption='Title page of the 1634 Raków edition of Jonasz Szlichtyng\'s \'\'Commentarius in Epistolam ad Hebraeos\'\' (Paweł Sternacki)',
		summary='Add 1634 Raków title page of Jonasz Szlichtyng\'s Commentarius in Epistolam ad Hebraeos (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Jonasz Szlichtyng',
		anchor='=== Ważniejsze prace ===',
		place_before=False,
		filename='Jonasz Szlichtyng - Commentarius In Epistolam ad Hebraeos (Rakow Pawel Sternacki 1634 Polish Brethren press title page, Polona BJ St. Dr. 311283 I).jpg',
		caption='Strona tytułowa rakowskiego wydania \'\'Commentarius in Epistolam ad Hebraeos\'\' Jonasza Szlichtynga (Paweł Sternacki, 1634)',
		summary='Dodano stronę tytułową rakowskiego wydania dzieła Jonasza Szlichtynga z 1634 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Aegidius Strauch II.',
		anchor='== Werke ==',
		place_before=False,
		filename='Aegidius Strauch - De Computo Gregoriano Seu Stylo Novo Dissertatio (1670 Gregorian calendar treatise title page, Polona BJ St. Dr. 594735 II).jpg',
		caption='Titelblatt von Aegidius Strauchs kalenderkundlicher Schrift \'\'De Computo Gregoriano, seu Stylo Novo, Dissertatio\'\' (1670)',
		summary='Titelblatt von Aegidius Strauchs De Computo Gregoriano (1670) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Bartholomäus Keckermann',
		anchor='==Publications==',
		place_before=False,
		filename='Bartholomaus Keckermann - Systema logicae tribus libris adornatum (Hanau Wilhelm Antonius 1606 title page, Polona SD XVII.3.8056 adl.).jpg',
		caption='Title page of the 1606 Hanau edition of Bartholomäus Keckermann\'s \'\'Systema logicae\'\' (Wilhelm Antonius)',
		summary='Add 1606 Hanau title page of Bartholomäus Keckermann\'s Systema logicae (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Bartholomäus Keckermann',
		anchor='== Werkauswahl ==',
		place_before=False,
		filename='Bartholomaus Keckermann - Systema logicae tribus libris adornatum (Hanau Wilhelm Antonius 1606 title page, Polona SD XVII.3.8056 adl.).jpg',
		caption='Titelblatt der Hanauer Ausgabe von Bartholomäus Keckermanns \'\'Systema logicae\'\' (Wilhelm Antonius, 1606)',
		summary='Titelblatt der Hanauer Ausgabe von Bartholomäus Keckermanns Systema logicae (1606) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Zygmunt Noskowski',
		anchor='== Werke ==',
		place_before=False,
		filename='Zygmunt Noskowski - Morskie Oko Das Meerauge Concert Overture for Orchestra Op. 19 (Wroclaw Julius Hainauer 1886-1891 first edition cover, Polona Mus.III.80.730 Cim.).jpg',
		caption='Titelblatt der Erstausgabe von Zygmunt Noskowskis Konzertouvertüre \'\'Das Meerauge\'\' (\'\'Morskie Oko\'\', op. 19; Breslau: Julius Hainauer)',
		summary='Titelblatt der Erstausgabe von Zygmunt Noskowskis Konzertouvertüre Das Meerauge (op. 19) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Zygmunt Noskowski',
		anchor='==Selected works==',
		place_before=False,
		filename='Zygmunt Noskowski - Morskie Oko Das Meerauge Concert Overture for Orchestra Op. 19 (Wroclaw Julius Hainauer 1886-1891 first edition cover, Polona Mus.III.80.730 Cim.).jpg',
		caption='First-edition cover of Zygmunt Noskowski\'s orchestral concert overture \'\'Morskie Oko\'\' (\'\'Das Meerauge\'\'), Op. 19 (Breslau: Julius Hainauer)',
		summary='Add first-edition cover of Zygmunt Noskowski\'s Morskie Oko Op. 19 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Władysław Żeleński',
		anchor='== Werke ==',
		place_before=False,
		filename='Wladyslaw Zelenski - Te rozkwitle cicho drzewa art song to lyrics by Adam Mickiewicz (Krakow S. A. Krzyzanowski 1890-1891 first edition cover, Polona Mus.III.83.317).jpg',
		caption='Titelblatt der Erstausgabe von Władysław Żeleńskis Lied \'\'Te rozkwitłe cicho drzewa\'\' nach Adam Mickiewicz (Krakau, 1890/91)',
		summary='Titelblatt der Erstausgabe eines Liedes von Władysław Żeleński (1890/91) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 71 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 71 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 62 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Gobelinus Person [first image!] (1599 Frankfurt Wechel first edition of Cosmodromium)
- de:Gobelin Person (1599 Frankfurt Wechel first edition of Cosmodromium)
- pl:Piotr Praczlewicz [first image!] (1680 Kraków 32 MP Quaestio physica thesis)
- en:Aubert Le Mire (1613 Cologne Ordinis Praemonstratensis Chronicon)
- fr:Aubert Le Mire (1613 Cologne Ordinis Praemonstratensis Chronicon)
- de:Aubertus Miraeus (1613 Cologne Ordinis Praemonstratensis Chronicon)
- pl:Adam Freytag (1631 Leiden Elzevir first edition of Architectura militaris nova et aucta)
- de:Adam Freitag (1631 Leiden Elzevir first edition of Architectura militaris nova et aucta)

Saves deterministic receipts to `wave56_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave56_wiki_receipts.json')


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
		title='Gobelinus Person',
		anchor='==Works==',
		place_before=False,
		filename='Gobelinus Persona - Cosmodromium hoc est Chronicon Universale (Frankfurt Wechel 1599 first edition title page, Polona SD XVI.F.3120 adl.).jpg',
		caption='Title page of the first printed edition of Gobelinus Person\'s \'\'Cosmodromium\'\' (Frankfurt: Heirs of Andreas Wechel, 1599)',
		summary='Add 1599 Frankfurt first-edition title page of Gobelinus Person\'s Cosmodromium (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Gobelin Person',
		anchor='== Werke ==',
		place_before=False,
		filename='Gobelinus Persona - Cosmodromium hoc est Chronicon Universale (Frankfurt Wechel 1599 first edition title page, Polona SD XVI.F.3120 adl.).jpg',
		caption='Titelblatt des Erstdrucks des \'\'Cosmodromium\'\' von Gobelin Person (Frankfurt am Main: Andreas Wechels Erben, 1599)',
		summary='Titelblatt des Erstdrucks des Cosmodromium (Frankfurt 1599) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Piotr Praczlewicz',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Piotr Praczlewicz - Quaestio physica De concursu causae primae (Krakow University Press 1680 32 MP title page, Polona SD XVII.4.16157).jpg',
		caption='Strona tytułowa rozprawy Piotra Praczlewicza \'\'Quaestio physica De concursu causae primae\'\' (Kraków: Drukarnia Uniwersytecka, 1680)',
		summary='Dodano stronę tytułową rozprawy Piotra Praczlewicza z 1680 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Aubert Le Mire',
		anchor='===History and ecclesiastical history===',
		place_before=False,
		filename='Aubertus Miraeus Aubert Le Mire - Ordinis Praemonstratensis Chronicon (Cologne Bernardus Gualterus 1613 title page, Polona SD XVII.2.1051 adl.).jpg',
		caption='Title page of Aubert Le Mire\'s \'\'Ordinis Praemonstratensis Chronicon\'\' (Cologne: Bernardus Gualterus, 1613)',
		summary='Add 1613 Cologne title page of Aubert Le Mire\'s Ordinis Praemonstratensis Chronicon (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='fr',
		title='Aubert Le Mire',
		anchor='=== Histoire et histoire ecclésiastique ===',
		place_before=False,
		filename='Aubertus Miraeus Aubert Le Mire - Ordinis Praemonstratensis Chronicon (Cologne Bernardus Gualterus 1613 title page, Polona SD XVII.2.1051 adl.).jpg',
		caption='Page de titre de l\'\'Ordinis Praemonstratensis Chronicon\'\' d\'Aubert Le Mire (Cologne, Bernardus Gualterus, 1613)',
		summary='Ajout de la page de titre de l\'Ordinis Praemonstratensis Chronicon (Cologne, 1613) d\'Aubert Le Mire (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Aubertus Miraeus',
		anchor='== Publikationen (Auswahl) ==',
		place_before=False,
		filename='Aubertus Miraeus Aubert Le Mire - Ordinis Praemonstratensis Chronicon (Cologne Bernardus Gualterus 1613 title page, Polona SD XVII.2.1051 adl.).jpg',
		caption='Titelblatt des \'\'Ordinis Praemonstratensis Chronicon\'\' von Aubertus Miraeus (Köln: Bernardus Gualterus, 1613)',
		summary='Titelblatt des Ordinis Praemonstratensis Chronicon (Köln 1613) von Aubertus Miraeus ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Adam Freytag',
		anchor='== Bibliografia ==',
		place_before=True,
		filename='Adam Freytag - Architectura militaris nova et aucta dedication to Wladyslaw IV (Leiden Bonaventura and Abraham Elzevir 1631 first edition, Polona SD XVII.4.1564).jpg',
		caption='Karta dedykacyjna królewiczowi [[Władysław IV Waza|Władysławowi Zygmuntowi]] z pierwszego wydania dzieła Adama Freytaga \'\'Architectura militaris nova et aucta\'\' (Lejda: Elzewirowie, 1631)',
		summary='Dodano kartę dedykacyjną pierwszego wydania Architectura militaris nova et aucta (Lejda 1631) Adama Freytaga (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Adam Freitag',
		anchor='== Werke ==',
		place_before=False,
		filename='Adam Freytag - Architectura militaris nova et aucta dedication to Wladyslaw IV (Leiden Bonaventura and Abraham Elzevir 1631 first edition, Polona SD XVII.4.1564).jpg',
		caption='Widmungsblatt an Prinz [[Władysław IV. Wasa]] aus der Erstausgabe von Adam Freitags \'\'Architectura militaris nova et aucta\'\' (Leiden: Elzevier, 1631)',
		summary='Widmungsblatt der Erstausgabe von Architectura militaris nova et aucta (Leiden 1631) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 56 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 56 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 81 Polona scans into zero/low-image direct-subject Wikipedia articles:
- pl:Marcin Molski [first image! 22.9 KB article!] (1819 original occasional verse broadside)
- de:Heinrich Zell [first image!] (1563 Königsberg first edition title page of Genealogia insignium Europae)
- en:Heinrich Zell [first image!] (1563 Königsberg first edition title page of Genealogia insignium Europae)
- fr:Adolph von Henselt [first image!] (ca. 1880 Berlin engraved score of La Gondola Op. 13 No. 2)
- en:Filippo Beroaldo (1504 Bologna 54 MP title page of Caesar Commentarii edited by Filippo Beroaldo)
- de:Filippo Beroaldo der Ältere (1504 Bologna 54 MP title page of Caesar Commentarii edited by Filippo Beroaldo)
- en:Hexaméron (musical composition) (ca. 1890 Leipzig score of Chopin's Variation VI from Hexaméron)
- de:Karol Kurpiński (1825 Warsaw title page of Wielki walc z motywów Webera i Rossiniego)

Saves deterministic receipts to `wave75_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave75_wiki_receipts.json')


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
		title='Marcin Molski',
		anchor='== Twórczość ==',
		place_before=False,
		filename='Marcin Molski - Occasional name-day verse broadside to Supreme Tribunal Judge Dominik Borakowski (Poland 4 August 1819, Polona SD W.2.1291-71).jpg',
		caption='Oryginalny druk okolicznościowy Marcina Molskiego z 4 sierpnia 1819 roku dedykowany sędziemu Dominikowi Borakowskiemu',
		summary='Dodano oryginalny druk okolicznościowy Marcina Molskiego z 1819 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Heinrich Zell',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Heinrich Zell - Genealogia insignium Europae imperatorum regum principum (Konigsberg Johann Daubmann 1563 first edition title page, Polona SD XVI.O.6530).jpg',
		caption='Titelblatt der Königsberger Erstausgabe von Heinrich Zells \'\'Genealogia insignium Europae imperatorum, regum, principum\'\' (Johann Daubmann, 1563)',
		summary='Titelblatt der Königsberger Erstausgabe von Heinrich Zells Genealogia insignium Europae (1563) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Heinrich Zell',
		anchor='== Works ==',
		place_before=False,
		filename='Heinrich Zell - Genealogia insignium Europae imperatorum regum principum (Konigsberg Johann Daubmann 1563 first edition title page, Polona SD XVI.O.6530).jpg',
		caption='Title page of the 1563 Königsberg first edition of Heinrich Zell\'s \'\'Genealogia insignium Europae imperatorum, regum, principum\'\' (Johann Daubmann)',
		summary='Add 1563 Konigsberg first edition title page of Heinrich Zell\'s Genealogia insignium Europae (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='fr',
		title='Adolph von Henselt',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Adolf von Henselt - La Gondola Etude Op. 13 No. 2 for Methode des Methodes of Moscheles and Fetis (Berlin Schlesinger ca. 1880 score, Polona Mus.III.106.872).jpg',
		caption='Partition gravée de l\'étude \'\'La Gondola\'\' op. 13 n° 2 d\'Adolph von Henselt, composée pour la \'\'Méthode des Méthodes\'\' de Moscheles et Fétis (Berlin, Schlesinger)',
		summary='Ajout de la partition gravée de La Gondola op. 13 n° 2 d\'Adolph von Henselt (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Filippo Beroaldo',
		anchor='==Work==',
		place_before=False,
		filename='Julius Caesar edited by Filippo Beroaldo - Commentarii De bello civili et De bello Gallico (Bologna 1504 54 MP title page, Polona BJ St. Dr. Inc. 2226).jpg',
		caption='Title page of the 1504 Bologna edition of Julius Caesar\'s \'\'Commentarii\'\' edited by Filippo Beroaldo',
		summary='Add 1504 Bologna title page of Caesar\'s Commentarii edited by Filippo Beroaldo (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Filippo Beroaldo der Ältere',
		anchor='== Schriften (Auswahl) ==',
		place_before=False,
		filename='Julius Caesar edited by Filippo Beroaldo - Commentarii De bello civili et De bello Gallico (Bologna 1504 54 MP title page, Polona BJ St. Dr. Inc. 2226).jpg',
		caption='Titelblatt der 1504 in Bologna erschienenen, von Filippo Beroaldo herausgegebenen Ausgabe von Caesars \'\'Commentarii\'\'',
		summary='Titelblatt der 1504 von Filippo Beroaldo herausgegebenen Caesar-Ausgabe ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Hexaméron (musical composition)',
		anchor='==References==',
		place_before=True,
		filename='Frederic Chopin edited by Carl Mikuli - Variation VI from Hexameron Concertstuck (Leipzig Fr. Kistner ca. 1890 score, Polona Mus.III.164.170).jpg',
		caption='Score of Frédéric Chopin\'s \'\'Largo\'\' Variation VI from \'\'Hexaméron\'\', edited by Carl Mikuli (Leipzig: Fr. Kistner, ca. 1890)',
		summary='Add score of Chopin\'s Variation VI from Hexameron edited by Carl Mikuli (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Karol Kurpiński',
		anchor='== Leben und Wirken ==',
		place_before=False,
		filename='Karol Kurpinski - Wielki walc z motywow Webera i Rossiniego Grand Waltz for piano (Warsaw Franciszek Klukowski 1825 title page, Polona Mus.II.28.877).jpg',
		caption='Titelblatt von Karol Kurpińskis \'\'Wielki walc\'\' nach Motiven von Weber und Rossini (Warschau, Franciszek Klukowski, 1825)',
		summary='Titelblatt von Karol Kurpińskis Wielki walc (Warschau, 1825) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 75 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 75 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

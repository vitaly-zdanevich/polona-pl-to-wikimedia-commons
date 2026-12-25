'''Embed verified Batch 60 (1,500+ Diamond Jubilee Milestone!) Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Themistius [first image on 16.6 KB article!] (1500 Venice Johannes Hamman Paraphrasis in Aristotelem incunabulum)
- de:Asconius Pedianus [first image on 10.4 KB article!] (1496-1500 Venice Commentarii in orationes Ciceronis incunabulum)
- en:Quintus Asconius Pedianus [first image on article!] (1496-1500 Venice Commentarii in orationes Ciceronis incunabulum)
- en:Masawaih al-Mardini (31 January 1479 Venice Opera medicinalia incunabulum leaf)
- de:Slawische Tänze (1878 Berlin N. Simrock first-edition color cover of Dvořák's Slavische Tänze Op. 46)
- en:Friedrich Grützmacher (1854-1855 Leipzig C. F. Peters Collection de Fantaisies des Opéras)
- de:Friedrich Grützmacher (1854-1855 Leipzig C. F. Peters Collection de Fantaisies des Opéras)
- en:Pro Marcello (ca. 1495 Leipzig incunabulum title page edited by Paulus Niavis)

Saves deterministic receipts to `wave54_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave54_wiki_receipts.json')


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
		title='Themistius',
		anchor='==Editions==',
		place_before=False,
		filename='Themistius - Paraphrasis in Aristotelem translated by Ermolao Barbaro (Venice Johannes Hamman 1500 incunabulum title page, Polona SD Inc.F.1260 adl.).jpg',
		caption='Title page of the 1500 Venetian incunabulum edition of Themistius\'s \'\'Paraphrasis in Aristotelem\'\' translated by [[Ermolao Barbaro]] (Johannes Hamman)',
		summary='Add 1500 Venice incunabulum title page of Themistius\'s Paraphrasis in Aristotelem (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Asconius Pedianus',
		anchor='== Ausgaben und Übersetzungen ==',
		place_before=False,
		filename='Quintus Asconius Pedianus - Commentarii in orationes Ciceronis (Venice Christophorus de Pensis 1496-1500 incunabulum title page, Polona SD Inc.F.1386 adl.).jpg',
		caption='Titelblatt der venezianischen Inkunabelausgabe von Asconius Pedianus\' \'\'Commentarii in orationes Ciceronis\'\' (Venedig: Christophorus de Pensis, 1496–1500)',
		summary='Titelblatt der venezianischen Inkunabelausgabe (1496–1500) von Asconius Pedianus ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Quintus Asconius Pedianus',
		anchor='==Editions==',
		place_before=False,
		filename='Quintus Asconius Pedianus - Commentarii in orationes Ciceronis (Venice Christophorus de Pensis 1496-1500 incunabulum title page, Polona SD Inc.F.1386 adl.).jpg',
		caption='Title leaf of the 1496–1500 Venetian incunabulum edition of Asconius Pedianus\'s \'\'Commentarii in orationes Ciceronis\'\' (Christophorus de Pensis)',
		summary='Add 1496-1500 Venetian incunabulum title leaf of Asconius Pedianus\'s commentaries on Cicero (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Masawaih al-Mardini',
		anchor='==References==',
		place_before=True,
		filename='Mesue the Younger Masawaih al-Mardini - Opera medicinalia (Venice Reynaldus de Novimagio 31 January 1479 Gothic incunabulum leaf, Polona SD Inc.F.1038a adl.).jpg',
		caption='Leaf from the 1479 Venetian incunabulum edition of Mesue the Younger\'s \'\'Opera medicinalia\'\' (Reynaldus de Novimagio, 31 January 1479)',
		summary='Add 1479 Venice incunabulum leaf of Mesue the Younger\'s Opera medicinalia (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Slawische Tänze',
		anchor='=== Opus 46 ===',
		place_before=False,
		filename='Antonin Dvorak - Slavische Tanze Slavonic Dances Op. 46 Book 1 for piano four hands (Berlin N. Simrock 1878 first edition color cover, Polona Mus.III.163.893).jpg',
		caption='Farbiges Titelblatt der Erstausgabe von Antonín Dvořáks \'\'Slawischen Tänzen\'\' op. 46, Heft 1 für Klavier zu vier Händen (Berlin: N. Simrock, 1878)',
		summary='Titelblatt der Berliner Erstausgabe der Slawischen Tänze op. 46 (1878) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Friedrich Grützmacher',
		anchor='==Performance style==',
		place_before=True,
		filename='Friedrich Grutzmacher - Collection de Fantaisies des Operas for violoncello and piano (Leipzig C. F. Peters 1854-1855 title page, Polona Mus.III.84.957).jpg',
		caption='Title page of Friedrich Grützmacher\'s \'\'Collection de Fantaisies des Opéras\'\' for violoncello and piano (Leipzig: C. F. Peters, 1854–1855)',
		summary='Add 1854-1855 C. F. Peters title page of Friedrich Grützmacher\'s Collection de Fantaisies des Opéras (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Friedrich Grützmacher',
		anchor='== Werke ==',
		place_before=False,
		filename='Friedrich Grutzmacher - Collection de Fantaisies des Operas for violoncello and piano (Leipzig C. F. Peters 1854-1855 title page, Polona Mus.III.84.957).jpg',
		caption='Titelblatt von Friedrich Grützmachers \'\'Collection de Fantaisies des Opéras\'\' für Violoncello und Klavier (Leipzig: C. F. Peters, 1854–1855)',
		summary='Titelblatt von Friedrich Grützmachers Collection de Fantaisies des Opéras (1854–1855) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Pro Marcello',
		anchor='==References==',
		place_before=True,
		filename='Marcus Tullius Cicero - Pro Marcello oratio edited by Paulus Niavis (Leipzig Martin Landsberg ca. 1495 incunabulum title page, Polona BJ St. Dr. Inc. 223).jpg',
		caption='Title page of a ca. 1495 Leipzig incunabulum edition of Cicero\'s \'\'Pro Marcello\'\' edited by [[Paulus Niavis]] (Martin Landsberg)',
		summary='Add ca. 1495 Leipzig incunabulum title page of Cicero\'s Pro Marcello (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 54 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

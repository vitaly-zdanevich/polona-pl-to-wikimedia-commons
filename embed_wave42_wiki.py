'''Embed verified Batch 48 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Stanisław of Skarbimierz [first image on article!] (ca. 1415 contemporary Jagiellonian manuscript of Sermones)
- de:The Choice of Hercules [first image on article!] (1864 Handel-Gesellschaft Die Wahl des Herakles cover)
- en:The Choice of Hercules (Handel) (1864 Handel-Gesellschaft Die Wahl des Herakles cover)
- en:Joseph Gelinek (1810-1811 Offenbach Haydn Variations title page)
- de:Joseph Gelinek (1810-1811 Offenbach Haydn Variations title page)
- en:Theodor Uhlig (ca. 1890 Breitkopf & Härtel Lohengrin vocal score arranged by Theodor Uhlig)

Saves deterministic receipts to `wave42_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave42_wiki_receipts.json')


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
		title='Stanisław of Skarbimierz',
		anchor='==References==',
		place_before=True,
		filename='Stanislaw of Skarbimierz - Sermones (ca. 1415 contemporary medieval rubricated manuscript folio from Jagiellonian Library, Polona BJ Rkp. 191 III).jpg',
		caption='Contemporary ca. 1415 medieval manuscript leaf of Stanisław of Skarbimierz\'s \'\'Sermones\'\' in the [[Jagiellonian Library]]',
		summary='Add ca. 1415 Jagiellonian Library manuscript leaf of Stanisław of Skarbimierz Sermones (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='The Choice of Hercules',
		anchor='== Entstehung ==',
		place_before=True,
		filename='George Frideric Handel - Die Wahl des Herakles (The Choice of Hercules HWV 69) (Leipzig Breitkopf and Hartel 1864 Handel-Gesellschaft edition cover, Polona Mus.III.98.397-18).jpg',
		caption='Einband der Erstausgabe von \'\'Die Wahl des Herakles\'\' in der Gesamtausgabe der Deutschen Händelgesellschaft (Leipzig, 1864)',
		summary='Einband der Händelgesellschaft-Ausgabe von 1864 ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='The Choice of Hercules (Handel)',
		anchor='==Dramatis personae==',
		place_before=True,
		filename='George Frideric Handel - Die Wahl des Herakles (The Choice of Hercules HWV 69) (Leipzig Breitkopf and Hartel 1864 Handel-Gesellschaft edition cover, Polona Mus.III.98.397-18).jpg',
		caption='Cover of the 1864 \'\'Händel-Gesellschaft\'\' complete edition volume (\'\'Die Wahl des Herakles\'\', Leipzig: Breitkopf & Härtel)',
		summary='Add 1864 Handel-Gesellschaft edition cover of The Choice of Hercules (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Joseph Gelinek',
		anchor='==References==',
		place_before=True,
		filename='Joseph Gelinek after Joseph Haydn - Andante tres favorit de Joseph Haydn avec Variations faciles (Offenbach J. Andre 1810-1811 title page, Polona Mus.II.19.215 Cim.).jpg',
		caption='Title page of Abbé Joseph Gelinek\'s piano variations on a favorite Andante by [[Joseph Haydn]] (Offenbach: J. André, 1810–1811)',
		summary='Add 1810-1811 Offenbach edition title page of Joseph Gelinek Haydn Variations (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Joseph Gelinek',
		anchor='== Literatur ==',
		place_before=True,
		filename='Joseph Gelinek after Joseph Haydn - Andante tres favorit de Joseph Haydn avec Variations faciles (Offenbach J. Andre 1810-1811 title page, Polona Mus.II.19.215 Cim.).jpg',
		caption='Titelblatt von Abbé Joseph Gelineks Klaviervariationen über ein Andante von [[Joseph Haydn]] (Offenbach: J. André, 1810–1811)',
		summary='Titelblatt von Joseph Gelineks Haydn-Variationen (Offenbach, 1810–1811) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Theodor Uhlig',
		anchor='==Uhlig and Wagner==',
		place_before=False,
		filename='Richard Wagner - Lohengrin complete vocal score arranged by Theodor Uhlig (Leipzig Breitkopf and Hartel ca. 1890 title page, Polona Mus.II.27.907).jpg',
		caption='Title page of the complete Breitkopf & Härtel vocal score of Richard Wagner\'s \'\'[[Lohengrin (opera)|Lohengrin]]\'\', arranged by Theodor Uhlig',
		summary='Add Breitkopf & Härtel Lohengrin vocal score title page arranged by Theodor Uhlig (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 42 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 53 Polona scans into zero/low-image direct-subject Wikipedia articles:
- fr:René-Jacques Croissant de Garengeot [first image on article!] (1731 Paris Traité des opérations de chirurgie title page)
- de:Jessonda [first image on article!] (1826-1827 Leipzig C. F. Peters vocal score title page)
- en:Jessonda (1826-1827 Leipzig C. F. Peters vocal score title page)
- de:Johann Matthias Hase (ca. 1742 Imperium Partho-Persicum map)
- en:Ferdinand Hummel (1893 Berlin first-edition Mara Op. 61 vocal score cover)
- en:Theodore Oesten (1866 Berlin Portefeuille de l'opéra Op. 141 cover)
- de:Theodor Oesten (1866 Berlin Portefeuille de l'opéra Op. 141 cover)

Saves deterministic receipts to `wave47_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave47_wiki_receipts.json')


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
		title='René-Jacques Croissant de Garengeot',
		anchor='==Œuvres==',
		place_before=False,
		filename='Rene-Jacques Croissant de Garengeot - Traite des operations de chirurgie Vol. 2 (Paris Pierre-Michel Huart 1731 title page, Polona BJ Bien. H. I. 13).jpg',
		caption='Page de titre du tome 2 du \'\'Traité des opérations de chirurgie\'\' de René-Jacques Croissant de Garengeot (Paris, 1731)',
		summary='Ajout de la page de titre du Traité des opérations de chirurgie (Paris, 1731, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Jessonda',
		anchor='== Entstehung und Rezeption ==',
		place_before=False,
		filename='Louis Spohr - Jessonda Grosse Oper in 3 Aufzugen vocal score arranged by Ferdinand Spohr (Leipzig C. F. Peters 1826-1827 title page, Polona Mus.II.22.546 Cim.).jpg',
		caption='Titelblatt des frühen Klavierauszugs von Louis Spohrs Oper \'\'Jessonda\'\' (Leipzig: C. F. Peters, 1826–1827)',
		summary='Titelblatt des frühen Klavierauszugs von Jessonda (Leipzig, 1826–1827) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Jessonda',
		anchor='==Performance history==',
		place_before=False,
		filename='Louis Spohr - Jessonda Grosse Oper in 3 Aufzugen vocal score arranged by Ferdinand Spohr (Leipzig C. F. Peters 1826-1827 title page, Polona Mus.II.22.546 Cim.).jpg',
		caption='Title page of the early Leipzig vocal score of Louis Spohr\'s \'\'Jessonda\'\', arranged by Ferdinand Spohr (C. F. Peters, 1826–1827)',
		summary='Add 1826-1827 Leipzig vocal score title page of Louis Spohr\'s Jessonda (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Johann Matthias Hase',
		anchor='== Schriften und Dissertationsbetreuungen ==',
		place_before=False,
		filename='Johann Matthias Hase - Imperium Partho-Persicum vel Persarum posteriorum (Nuremberg ca. 1742 61 MP historical map of the Parthian and Sasanian Persian Empires, Polona ZZK 5 038).jpg',
		caption='Historische Karte des Parther- und Sassanidenreichs (\'\'Imperium Partho-Persicum\'\') von Johann Matthias Hase (Nürnberg, um 1742)',
		summary='Historische Karte Imperium Partho-Persicum (um 1742) von Johann Matthias Hase ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Ferdinand Hummel',
		anchor='==References==',
		place_before=True,
		filename='Ferdinand Hummel - Mara Oper in 1 Aufzuge Op. 61 (Berlin Bote & Bock 1893 first edition opera vocal score cover, Polona Mus.III.108.019).jpg',
		caption='First-edition Berlin vocal-score cover of Ferdinand Hummel\'s one-act opera \'\'Mara\'\', Op. 61 (Bote & Bock, 1893)',
		summary='Add 1893 first-edition vocal score cover of Ferdinand Hummel\'s opera Mara (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Theodore Oesten',
		anchor='==Partial list of piano compositions==',
		place_before=False,
		filename='Theodor Oesten - Portefeuille de l opera 12 fantaisies elegantes Op. 141 (Berlin Bote & Bock 1866 ornamental sheet music cover, Polona Mus.III.91.875).jpg',
		caption='Ornamental Berlin title page of Theodor Oesten\'s \'\'Portefeuille de l\'opéra\'\', Op. 141 (Bote & Bock, 1866)',
		summary='Add 1866 Berlin sheet music cover of Theodor Oesten\'s Portefeuille de l\'opéra Op. 141 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Theodor Oesten',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Theodor Oesten - Portefeuille de l opera 12 fantaisies elegantes Op. 141 (Berlin Bote & Bock 1866 ornamental sheet music cover, Polona Mus.III.91.875).jpg',
		caption='Titelblatt von Theodor Oestens \'\'Portefeuille de l\'opéra\'\' op. 141 (Berlin: Bote & Bock, 1866)',
		summary='Titelblatt von Theodor Oestens Portefeuille de l\'opéra op. 141 (1866) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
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

	print(f'WAVE 47 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

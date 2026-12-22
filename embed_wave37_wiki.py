'''Embed verified Batch 43 incunabula and sheet-music covers into zero/low-image Wikipedia articles (de:Magnus Hundt [first image], en:Ignace Leybach [first image], fr:Ignace Leybach [first image], de:Martin Pollich).

Saves deterministic receipts to `wave37_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave37_wiki_receipts.json')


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
		lang='de',
		title='Magnus Hundt',
		anchor='== Leben und Wirken ==',
		place_before=False,
		filename='Magnus Hundt - Introductorium in Aristotelis Physica (Leipzig Wolfgang Stockel 20 July 1500 incunabulum title page, Polona SD Inc.Qu.312).jpg',
		caption='Titelblatt der Leipziger Inkunabel \'\'Introductorium in Aristotelis Physica\'\' von Magnus Hundt (Wolfgang Stöckel, 20. Juli 1500)',
		summary='Ergänzung des Titelblatts der Leipziger Inkunabel „Introductorium in Aristotelis Physica“ von Magnus Hundt (1500, Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Ignace Leybach',
		anchor='==Career==',
		place_before=False,
		filename='Ignace Leybach after Charles Gounod - Fantaisie elegante sur Faust Op. 35, Mainz Schott and Warsaw Gebethner ca. 1870 illustrated piano score cover (Polona Mus.III.102.564).jpg',
		caption='Illustrated title page of Ignace Leybach\'s \'\'Fantaisie élégante\'\' on Gounod\'s \'\'Faust\'\', Op. 35 (Schott, ca. 1870)',
		summary='Add ca. 1870 illustrated Schott title page of Ignace Leybach Fantaisie elegante on Gounod Faust Op. 35 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='fr',
		title='Ignace Leybach',
		anchor='== Biographie ==',
		place_before=False,
		filename='Ignace Leybach after Charles Gounod - Fantaisie elegante sur Faust Op. 35, Mainz Schott and Warsaw Gebethner ca. 1870 illustrated piano score cover (Polona Mus.III.102.564).jpg',
		caption='Page de titre illustrée de la \'\'Fantaisie élégante\'\' sur le \'\'Faust\'\' de Gounod, op. 35 d\'Ignace Leybach (Schott, vers 1870)',
		summary='Ajout de la page de titre illustrée de la « Fantaisie élégante » sur Faust op. 35 d\'Ignace Leybach (vers 1870, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Martin Pollich',
		anchor='=== Leipziger Zeit ===',
		place_before=False,
		filename='Mondino dei Liucci (ed. Martin Pollich von Mellerstadt) - Anatomia (Leipzig Martin Landsberg ca. 1490-1495 hand-colored woodcut incunabulum title page, Polona SD Inc.Qu.263 adl.).jpg',
		caption='Kolorierter Titelholzschnitt der von Martin Pollich herausgegebenen Leipziger Inkunabel der \'\'Anatomia\'\' des Mondino dei Liucci (um 1490–1495)',
		summary='Ergänzung des kolorierten Titelholzschnitts der von Martin Pollich herausgegebenen Anatomia-Inkunabel (Leipzig, um 1490–1495, Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 37 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

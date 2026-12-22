'''Embed verified Batch 40 lithograph, map, and historical engraving into low-image Wikipedia articles (pl:Moritz Scholtz, fr:Edme Mentelle, de:Belagerung von Danzig (1807)).

Saves deterministic receipts to `wave34_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave34_wiki_receipts.json')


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
		title='Moritz Scholtz',
		anchor='Scholtz wykonywał także dagerotypy portretowe',
		place_before=True,
		filename='Moritz Scholtz - Observatorium w Warszawie (Astronomical Observatory of the University of Warsaw from Widoki Warszawy), 1840-1841 lithograph (Polona G.847-sz.).jpg',
		caption='Moritz Scholtz, \'\'Observatorium w Warszawie\'\' (plansza 9 z serii \'\'Widoki Warszawy\'\'), litografia, 1840–1841',
		summary='Dodanie litografii Moritza Scholtza „Observatorium w Warszawie” (1840–1841) ze zbiorów Biblioteki Narodowej (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='fr',
		title='Edme Mentelle',
		anchor='== Biographie ==',
		place_before=False,
		filename='Edme Mentelle - Pays-Bas en 4 feuilles (Large-scale 18th-century French dissected map of the Low Countries), Paris ca. 1780-1799 map (Polona ZZK 20 615).jpg',
		caption='\'\'Pays-Bas en 4 feuilles\'\', carte gravée et publiée à Paris par Edme Mentelle à la fin du {{s-|XVIII}}.',
		summary='Ajout de la carte « Pays-Bas en 4 feuilles » publiée à Paris par Edme Mentelle (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Belagerung von Danzig (1807)',
		anchor='== Belagerung ==',
		place_before=False,
		filename='Charles Beyer - Siege de Dantzig (Siege of Danzig 1807 during the War of the Fourth Coalition), ca. 1835 French steel engraving (Polona G.7521-I).jpg',
		caption='\'\'Siège de Dantzig\'\', historischer Stich von Charles Beyer zur Belagerung von Danzig 1807 (um 1835)',
		summary='Ergänzung eines historischen Stichs von Charles Beyer zur Belagerung von Danzig 1807 (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 34 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

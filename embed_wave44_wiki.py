'''Embed verified Batch 50 (Golden Jubilee) Polona scans into zero/low-image direct-subject Wikipedia articles:
- fr:Olivier Maillard [first image on article!] (1500 Paris Philippe Pigouchet Sermones de adventu title page)
- de:Paulus Niavis [first image on article!] (1499 Leipzig Melchior Lotter Epistolae breves title page)
- fr:Philippe Pigouchet (1500 Paris Philippe Pigouchet Adam & Eve woodcut printer's device)

Saves deterministic receipts to `wave44_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave44_wiki_receipts.json')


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
		title='Olivier Maillard',
		anchor='== Biographie ==',
		place_before=False,
		filename='Olivier Maillard - Sermones de adventu with Philippe Pigouchet Adam and Eve woodcut device (Paris Philippe Pigouchet 1500 incunabulum title page, Polona SD Inc.Qu.470).jpg',
		caption='Page de titre des \'\'Sermones de adventu\'\' d\'Olivier Maillard, imprimés à Paris par [[Philippe Pigouchet]] en 1500',
		summary='Ajout de la page de titre de l\'incunable des Sermones de adventu (Paris, Philippe Pigouchet, 1500, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Paulus Niavis',
		anchor='== Werke ==',
		place_before=False,
		filename='Paulus Niavis - Epistolae breves (Leipzig Melchior Lotter 1499 Gothic-type incunabulum title page, Polona BJ St. Dr. Inc. 75).jpg',
		caption='Titelblatt der Inkunabel \'\'Epistolae breves\'\' von Paulus Niavis (Leipzig: Melchior Lotter, 1499)',
		summary='Titelblatt der Leipziger Inkunabel Epistolae breves (1499) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Philippe Pigouchet',
		anchor='==Biographie==',
		place_before=False,
		filename='Olivier Maillard - Sermones de adventu with Philippe Pigouchet Adam and Eve woodcut device (Paris Philippe Pigouchet 1500 incunabulum title page, Polona SD Inc.Qu.470).jpg',
		caption='Marque typographique gravée sur bois de Philippe Pigouchet sur la page de titre des \'\'Sermones de adventu\'\' d\'[[Olivier Maillard]] (Paris, 1500)',
		summary='Ajout de la marque typographique de Philippe Pigouchet de 1500 (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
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

	print(f'WAVE 44 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

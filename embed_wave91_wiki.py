'''Embed verified Batch 97 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 91: 2 zero-image targets — de:Klaviersonate Nr. 2 (Beethoven)
and de:Johanna Sibylla Küsel), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave91_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave91_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly zero-image, direct-subject Wikipedia thumbnail embed.'''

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
		title='Klaviersonate Nr. 2 (Beethoven)',
		anchor='== Aufbau ==',
		place_before=False,
		filename='Ludwig van Beethoven - Trois Sonates pour le Pianoforte dediees a Joseph Haydn Op. 2 No. 2 (Leipzig C. F. Peters 1834 title page, Polona Mus.III.110.003 Cim.).jpg',
		caption='Titelseite der Ausgabe von C. F. Peters (Leipzig 1834)',
		summary='Titelseite der Ausgabe Leipzig 1834 (C. F. Peters) in bislang unbebilderten Artikel ergänzt',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Johanna Sibylla Küsel',
		anchor='== Leben ==',
		place_before=False,
		filename='Johanna Sibylla Kraus Kusel after Sebastien Le Clerc - La Bataille d Arsan Battle of Mohacs 1687 Baroque engraving 67 MP (Augsburg 1687-1717, Polona G.4345-I).jpg',
		caption='\'\'La Bataille d\'Arsan\'\', Kupferstich von Johanna Sibylla Kraus geb. Küsel nach Sébastien Le Clerc',
		summary='Kupferstich von Johanna Sibylla Kraus geb. Küsel in bislang unbebilderten Artikel ergänzt',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 91 zero-image Wikipedia embeds and write deterministic receipts.'''
	receipts: list[dict[str, Any]] = []
	sites: dict[str, Any] = {}
	for emb in EMBEDS:
		ok_zero, reason = wiki_zero_image_guard.check_live_zero_images(emb.lang, emb.title)
		if not ok_zero:
			print(f'SKIP not zero-image ({reason}): {emb.lang}:{emb.title}', flush=True)
			receipts.append({
				'lang': emb.lang,
				'title': emb.title,
				'filename': emb.filename,
				'status': 'skipped_has_images',
				'reason': reason,
			})
			continue
		if emb.lang not in sites:
			sites[emb.lang] = pywikibot.Site(emb.lang, 'wikipedia')
		page = pywikibot.Page(sites[emb.lang], emb.title)
		text = page.text
		if emb.filename in text:
			print(f'SKIP already embedded: {emb.lang}:{emb.title}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'status': 'already_present'})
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
		time.sleep(2.5)
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 91 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

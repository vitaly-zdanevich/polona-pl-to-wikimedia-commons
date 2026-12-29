'''Embed verified Batch 190 Polona scan strictly into verified zero-image direct-subject
Wikipedia articles (Wave 136: 2 zero-image targets — en:Johann Herolt and de:Johannes Herolt),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave136_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave136_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	caption: str
	anchor: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Johann Herolt',
		filename='Johann Herolt - Sermones Discipuli de tempore et de sanctis rubricated incunabulum leaf (Strasbourg Martin Flach 1488, Polona SD Inc.F.1394).jpg',
		caption='Rubricated incunabulum leaf of Johann Herolt\'s \'\'Sermones Discipuli\'\' (Strasbourg, Martin Flach, 1488)',
		anchor='==Works==',
		summary='Add 1488 Strasbourg incunabulum leaf of Johann Herolt\'s Sermones Discipuli (Polona)',
	),
	WikiEmbed(
		lang='de',
		title='Johannes Herolt',
		filename='Johann Herolt - Sermones Discipuli de tempore et de sanctis rubricated incunabulum leaf (Strasbourg Martin Flach 1488, Polona SD Inc.F.1394).jpg',
		caption='Rubriziertes Inkunabelblatt der \'\'Sermones Discipuli\'\' von Johannes Herolt (Straßburg, Martin Flach, 1488)',
		anchor='== Ausgaben ==',
		summary='Inkunabelblatt der Sermones Discipuli von Johannes Herolt (Straßburg 1488, Polona) ergänzt',
	),
)


def thumb_markup(lang: str, filename: str, caption: str) -> str:
	'''Format localized Wikipedia thumbnail syntax.'''
	if lang == 'de':
		return f'[[Datei:{filename}|mini|{caption}]]'
	if lang == 'fr':
		return f'[[Fichier:{filename}|vignette|{caption}]]'
	if lang == 'pl':
		return f'[[Plik:{filename}|thumb|{caption}]]'
	if lang == 'ru':
		return f'[[Файл:{filename}|мини|{caption}]]'
	if lang in {'uk', 'be', 'be-tarask'}:
		return f'[[Файл:{filename}|міні|{caption}]]'
	return f'[[File:{filename}|thumb|{caption}]]'


def main() -> None:
	'''Idempotently embed Wave 136 zero-image targets and write deterministic receipts.'''
	receipts: list[dict] = []
	sites: dict[str, pywikibot.Site] = {}
	for emb in EMBEDS:
		site = sites.setdefault(emb.lang, pywikibot.Site(emb.lang, 'wikipedia'))
		page = pywikibot.Page(site, emb.title)
		text = page.text
		if emb.filename in text:
			print(f'SKIP already present: {emb.lang}:{emb.title}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'rev_id': page.latest_revision_id, 'status': 'embedded'})
			continue
		ok_zero, reason = wiki_zero_image_guard.check_live_zero_images(emb.lang, emb.title)
		if not ok_zero:
			print(f'SKIP not zero-image ({reason}): {emb.lang}:{emb.title}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'status': 'skipped_has_images', 'reason': reason})
			continue
		if emb.anchor not in text:
			raise RuntimeError(f'Anchor not found in {emb.lang}:{emb.title}: {emb.anchor!r}')
		snippet = thumb_markup(emb.lang, emb.filename, emb.caption)
		page.text = text.replace(emb.anchor, f'{emb.anchor}\n{snippet}', 1)
		page.save(summary=emb.summary, minor=False)
		rev_id = page.latest_revision_id
		print(f'EMBEDDED {emb.lang}:{emb.title} rev={rev_id}', flush=True)
		receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'rev_id': rev_id, 'status': 'embedded'})
		time.sleep(2.5)
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 136 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

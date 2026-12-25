'''Embed verified Batch 98 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 92: 3 zero-image targets — en:Adolf Rusch, de:Adolf Rusch,
and en:Glossa Ordinaria), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave92_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave92_wiki_receipts.json')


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
		title='Adolf Rusch',
		filename='Biblia Latina cum Glossa ordinaria printed by Adolf Rusch illuminated Prologue folio 110 MP incunabulum (Strasbourg 1481, Polona BJ St. Dr. Inc. 754 V).jpg',
		caption='Illuminated opening folio of the \'\'Biblia Latina cum Glossa ordinaria\'\' printed by Adolf Rusch in Strasbourg (1481)',
		anchor='== Life and work ==',
		summary='Add 1481 Strasbourg Adolf Rusch Biblia Latina cum Glossa ordinaria folio to unillustrated article',
	),
	WikiEmbed(
		lang='de',
		title='Adolf Rusch',
		filename='Biblia Latina cum Glossa ordinaria printed by Adolf Rusch illuminated Prologue folio 110 MP incunabulum (Strasbourg 1481, Polona BJ St. Dr. Inc. 754 V).jpg',
		caption='Seite aus der von Adolf Rusch gedruckten \'\'Biblia Latina cum Glossa ordinaria\'\' (Straßburg 1481)',
		summary='Druckbeispiel der von Adolf Rusch gedruckten Biblia Latina (Straßburg 1481) in bislang unbebilderten Artikel ergänzt',
		anchor='== Leben und Werk ==',
	),
	WikiEmbed(
		lang='en',
		title='Glossa Ordinaria',
		filename='Biblia Latina cum Glossa ordinaria printed by Adolf Rusch illuminated Prologue folio 110 MP incunabulum (Strasbourg 1481, Polona BJ St. Dr. Inc. 754 V).jpg',
		caption='Opening folio of the first printed edition of the \'\'Biblia Latina cum Glossa ordinaria\'\' (Strasbourg, Adolf Rusch, 1481)',
		anchor='==Editions==',
		summary='Add 1481 editio princeps folio of the Glossa Ordinaria to unillustrated article',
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
	'''Idempotently embed Wave 92 zero-image targets and write deterministic receipts.'''
	receipts: list[dict] = []
	sites: dict[str, pywikibot.Site] = {}
	for emb in EMBEDS:
		ok_zero, reason = wiki_zero_image_guard.check_live_zero_images(emb.lang, emb.title)
		if not ok_zero:
			print(f'SKIP not zero-image ({reason}): {emb.lang}:{emb.title}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'status': 'skipped_has_images', 'reason': reason})
			continue
		site = sites.setdefault(emb.lang, pywikibot.Site(emb.lang, 'wikipedia'))
		page = pywikibot.Page(site, emb.title)
		text = page.text
		if emb.filename in text:
			print(f'SKIP already present: {emb.lang}:{emb.title}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'status': 'already_present'})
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
	print(f'WAVE 92 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

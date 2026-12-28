'''Embed verified Batch 174 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 129: 3 zero-image targets — en:Krzysztof Warszewicki,
pl:Krzysztof Warszewicki, en:Thomas of Ireland),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave129_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave129_wiki_receipts.json')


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
		title='Krzysztof Warszewicki',
		filename='Krzysztof Warszewicki - Paradoxa 19 MP Renaissance title page (Krakow Officina Lazari 1598, Polona SD XVI.Qu.462 adl.).jpg',
		caption='Title page of Krzysztof Warszewicki\'s \'\'Paradoxa\'\' (Kraków, Officina Lazari, 1598)',
		anchor='==Biography==',
		summary='Add 1598 Kraków title page of Krzysztof Warszewicki\'s Paradoxa (Polona)',
	),
	WikiEmbed(
		lang='pl',
		title='Krzysztof Warszewicki',
		filename='Krzysztof Warszewicki - Paradoxa 19 MP Renaissance title page (Krakow Officina Lazari 1598, Polona SD XVI.Qu.462 adl.).jpg',
		caption='Strona tytułowa dzieła Krzysztofa Warszewickiego „Paradoxa” (Kraków, Drukarnia Łazarzowa, 1598)',
		anchor='== Życiorys ==',
		summary='Dodano stronę tytułową dzieła Krzysztofa Warszewickiego „Paradoxa” z 1598 roku (Polona)',
	),
	WikiEmbed(
		lang='en',
		title='Thomas of Ireland',
		filename='Thomas of Ireland - Manipulus florum seu Sententiae Patrum incunabulum title page (Venice Giovanni Rosso ca. 1494, Polona SD Inc.Qu.106).jpg',
		caption='Title page of an incunabulum edition of Thomas of Ireland\'s \'\'Manipulus florum\'\' (Venice, Giovanni Rosso, ca. 1494)',
		anchor="===''Manipulus florum''===",
		summary='Add ca. 1494 Venice incunabulum title page of Thomas of Ireland\'s Manipulus florum (Polona)',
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
	'''Idempotently embed Wave 129 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 129 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

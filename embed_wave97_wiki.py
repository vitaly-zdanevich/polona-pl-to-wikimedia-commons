'''Embed verified Batch 103 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 97: 2 zero-image targets — pl:Sebastian z Felsztyna and
pl:Antoni Walewski), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave97_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave97_wiki_receipts.json')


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
		lang='pl',
		title='Sebastian z Felsztyna',
		filename='Sebastian z Felsztyna - Opusculum Musices Renaissance music theory treatise 21 MP title page (Krakow Hieronim Wietor 1534, Polona BJ St. Dr. Cim. 5455).jpg',
		caption='Karta tytułowa traktatu \'\'Opusculum Musices\'\' Sebastiana z Felsztyna (Kraków, drukarnia Hieronima Wietora, 1534, Biblioteka Jagiellońska)',
		anchor='== Twórczość ==',
		summary='Dodano kartę tytułową traktatu Opusculum Musices (Kraków, 1534) do nieilustrowanego artykułu',
	),
	WikiEmbed(
		lang='pl',
		title='Antoni Walewski',
		filename='Tygodnik Illustrowany Vol. 8 No. 220 12 December 1863 front page with portrait of Polish historian Antoni Walewski (Warsaw Jozef Unger 1863, Polona mf. 32992).jpg',
		caption='Drzeworytowy portret Antoniego Walewskiego na pierwszej stronie „Tygodnika Illustrowanego” (nr 220 z 12 grudnia 1863)',
		anchor='== Życiorys ==',
		summary='Dodano portret Antoniego Walewskiego z Tygodnika Illustrowanego (1863) do nieilustrowanego artykułu',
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
	'''Idempotently embed Wave 97 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 97 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

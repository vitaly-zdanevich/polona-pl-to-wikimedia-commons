'''Embed verified Batch 266 Polona scan strictly into verified zero-image direct-subject
Wikipedia articles (Wave 173: 2 zero-image targets — de:Caelius Aurelianus,
pl:Caelius Aurelianus), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave173_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave173_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


AURELIANUS_FILE = 'Caelius Aurelianus and Oribasius - Tardarum passionum libri V editio princeps Basel 1529 title page (Polona SD XVI.F.886).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='de',
		title='Caelius Aurelianus',
		filename=AURELIANUS_FILE,
		old_block='== Leben ==\n',
		new_block=(
			'== Leben ==\n'
			f'[[Datei:{AURELIANUS_FILE}|mini|Titelblatt der Erstausgabe von Caelius Aurelianus’ „Tardarum passionum libri V“ (Basel 1529)]]\n'
		),
		summary='Titelblatt der Basler Erstausgabe von 1529 (Polona) ergänzt',
	),
	WikiEmbed(
		lang='pl',
		title='Caelius Aurelianus',
		filename=AURELIANUS_FILE,
		old_block="'''Caelius Aurelianus'''",
		new_block=(
			f'[[Plik:{AURELIANUS_FILE}|mały|Strona tytułowa bazylejskiego pierwodruku „Tardarum passionum libri V” Caeliusa Aurelianusa (1529)]]\n'
			"'''Caelius Aurelianus'''"
		),
		summary='Dodano stronę tytułową bazylejskiego pierwodruku z 1529 roku (Polona / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 173 zero-image targets and write deterministic receipts.'''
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
		if emb.old_block not in text:
			raise RuntimeError(f'Anchor block not found in {emb.lang}:{emb.title}')
		page.text = text.replace(emb.old_block, emb.new_block, 1)
		page.save(summary=emb.summary, minor=False)
		rev_id = page.latest_revision_id
		print(f'EMBEDDED {emb.lang}:{emb.title} rev={rev_id}', flush=True)
		receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'rev_id': rev_id, 'status': 'embedded'})
		time.sleep(2.5)
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 173 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

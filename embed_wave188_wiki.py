'''Embed verified Batches 328-329 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 188: 2 zero-image targets — en:Racovian Catechism and
de:Pelbart von Temeswar), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave188_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave188_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


RACOVIAN_FILE = 'De Rakousche-Catechismus Dutch translation of the Racovian Catechism title page Rakow 1659 (Polona BJ St. Dr. 311367 I).jpg'
PELBART_FILE = 'Pelbartus of Temesvar - Sermones Pomerii de tempore P. I-II incunabulum title page Hagenau 1498 (Polona Inc.261.II).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Racovian Catechism',
		filename=RACOVIAN_FILE,
		old_block='{{Short description|Nontrinitarian statement of Christian faith from the 17th century}}\n',
		new_block=(
			'{{Short description|Nontrinitarian statement of Christian faith from the 17th century}}\n'
			f"[[File:{RACOVIAN_FILE}|thumb|Title page of ''De Rakousche-Catechismus'', the 1659 Dutch edition of the Racovian Catechism with Raków imprint]]\n"
		),
		summary='Add 1659 Dutch edition title page of the Racovian Catechism (Jagiellonian Library / Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Pelbart von Temeswar',
		filename=PELBART_FILE,
		old_block="'''Pelbart von Temeswar'''",
		new_block=(
			f"[[Datei:{PELBART_FILE}|mini|Titelseite von Pelbarts ''Sermones Pomerii de tempore'' (Hagenau, 1498)]]\n"
			"'''Pelbart von Temeswar'''"
		),
		summary='Titelseite der Erstausgabe der Sermones Pomerii de tempore (Hagenau 1498, Polona / Wikimedia Commons) ergänzt',
	),
)


def main() -> None:
	'''Idempotently embed Wave 188 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 188 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

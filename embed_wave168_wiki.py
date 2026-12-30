'''Embed verified Batch 256 Polona scan strictly into a verified zero-image direct-subject
Wikipedia article (Wave 168: 1 zero-image target — en:Paganino Paganini),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave168_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave168_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


PAGANINI_FILE = "Battista Trovamala - Summa casuum conscientiae incunabulum leaf with Paganino Paganini woodcut printer's device (Venice Paganino Paganini 1499, Polona SD Inc.Qu.221).jpg"

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Paganino Paganini',
		filename=PAGANINI_FILE,
		old_block='|name=Paganino Paganini\n',
		new_block=(
			'|name=Paganino Paganini\n'
			f'|image={PAGANINI_FILE}\n'
			"|caption=Woodcut printer's device of Paganino Paganini in his 1499 Venice incunabulum edition of Battista Trovamala's ''Summa casuum conscientiae''\n"
		),
		summary="Add Paganino Paganini's 1499 Venice woodcut printer's device (Polona / National Library of Poland)",
	),
)


def main() -> None:
	'''Idempotently embed Wave 168 zero-image target and write deterministic receipts.'''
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
	print(f'WAVE 168 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 297 Polona scan strictly into a verified zero-image direct-subject
Wikipedia article (Wave 182: 1 zero-image target — pl:Mateusz Bembus),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave182_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave182_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


BEMBUS_FILE = 'Mateusz Bembus - Wizerunk szlachcica prawdziwego Andrzej Bobola funeral sermon Vilnius 1629 title page (Polona SD XVII.3.16569).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='pl',
		title='Mateusz Bembus',
		filename=BEMBUS_FILE,
		old_block='== Twórczość ==\n',
		new_block=(
			'== Twórczość ==\n'
			f"[[Plik:{BEMBUS_FILE}|mały|Karta tytułowa ''Wizerunku szlachcica prawdziwego'' Mateusza Bembusa (Wilno 1629)]]\n"
		),
		summary='Dodano kartę tytułową wileńskiego wydania „Wizerunku szlachcica prawdziwego” Mateusza Bembusa z 1629 roku (Polona / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 182 zero-image target and write deterministic receipts.'''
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
	print(f'WAVE 182 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

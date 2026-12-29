'''Embed verified Batch 208 Polona scan strictly into a verified zero-image direct-subject
Wikipedia article (Wave 144: 1 zero-image target — en:Peter Schenk the Younger),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave144_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave144_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	anchor: str
	insertion: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Peter Schenk the Younger',
		filename='Peter Schenk the Younger - Regni Hungariae Graeciae Moreae totius Danubii 189 MP hand-colored map (Amsterdam ca. 1720, Polona ZZK 85).jpg',
		anchor='| name = Peter Schenk the Younger',
		insertion=(
			'| name = Peter Schenk the Younger\n'
			'| image = Peter Schenk the Younger - Regni Hungariae Graeciae Moreae totius Danubii 189 MP hand-colored map (Amsterdam ca. 1720, Polona ZZK 85).jpg\n'
			"| caption = ''Regni Hungariae, Graeciae, Moreae, totius Danubii'' (Amsterdam, {{circa|1720}})"
		),
		summary='Add ca. 1720 map by Peter Schenk the Younger to infobox (Polona)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 144 zero-image target and write deterministic receipts.'''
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
		page.text = text.replace(emb.anchor, emb.insertion, 1)
		page.save(summary=emb.summary, minor=False)
		rev_id = page.latest_revision_id
		print(f'EMBEDDED {emb.lang}:{emb.title} rev={rev_id}', flush=True)
		receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'rev_id': rev_id, 'status': 'embedded'})
		time.sleep(2.5)
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 144 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

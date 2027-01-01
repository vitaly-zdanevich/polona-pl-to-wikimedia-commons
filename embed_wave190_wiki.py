'''Embed verified Batches 336 and 339 Polona scans strictly into verified zero-image
direct-subject Wikipedia articles (Wave 190: 3 zero-image targets —
en:Stephen Baron (friar), de:Johannes von Werden (Franziskaner), and
en:Nicolaus Vernulaeus), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave190_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave190_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


STEPHEN_BARON_FILE = 'Stephen Baron - Sermones declamati coram alma universitate Cantabrigiensi title page Paris ca 1520 (Polona Inc.6.I adl.).jpg'
JOHANNES_WERDEN_FILE = 'Ioannes de Verdena - Sermones Dormi secure hand-colored woodcut title page Hagenau 1493 (Polona BJ St. Dr. Inc. 327).jpg'
VERNULAEUS_FILE = 'Nicolaus Vernulaeus - Rhetorum Collegii Porcensis Academiae Lovaniensis Orationes title page Cologne 1663 (Polona SD XVII.1.706).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Stephen Baron (friar)',
		filename=STEPHEN_BARON_FILE,
		old_block='==Works==\n',
		new_block=(
			'==Works==\n'
			f"[[File:{STEPHEN_BARON_FILE}|thumb|Title page of Stephen Baron's ''Sermones declamati coram alma universitate Cantabrigiensi'' and ''Tractatulus de regimine principum'' (Paris, ca. 1520)]]\n"
		),
		summary='Add ca. 1520 Paris title page of Stephen Baron Sermones and De regimine principum (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Johannes von Werden (Franziskaner)',
		filename=JOHANNES_WERDEN_FILE,
		old_block='== Leben ==\n',
		new_block=(
			'== Leben ==\n'
			f"[[Datei:{JOHANNES_WERDEN_FILE}|mini|Handkolorierter Holzschnitt auf der Titelseite der ''Sermones Dormi secure'' (Hagenau, 1493)]]\n"
		),
		summary='Titelseite der Sermones Dormi secure mit handkoloriertem Holzschnitt (Hagenau, 1493, Polona / Wikimedia Commons) ergänzt',
	),
	WikiEmbed(
		lang='en',
		title='Nicolaus Vernulaeus',
		filename=VERNULAEUS_FILE,
		old_block='===Orations and panegyrics===\n',
		new_block=(
			'===Orations and panegyrics===\n'
			f"[[File:{VERNULAEUS_FILE}|thumb|Title page of Nicolaus Vernulaeus's ''Rhetorum Collegii Porcensis inclytae Academiae Lovaniensis Orationes'' (Cologne, 1663)]]\n"
		),
		summary='Add 1663 Cologne title page of Nicolaus Vernulaeus Orationes (Polona / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 190 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 190 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

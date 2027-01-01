'''Embed verified Batches 358 and 359 Polona scans strictly into verified
zero-image direct-subject Wikipedia articles (Wave 193: 2 zero-image targets —
de:Jakob von Paradies and pl:Charles Ogier), guarded at runtime by
`wiki_zero_image_guard`.

Saves deterministic receipts to `wave193_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave193_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


JAKOB_FILE = 'Jakob von Paradies Jakub z Paradyza - De valore et utilitate missarum pro defunctis incunabulum title page Lubeck Matthaus Brandis 1493 (Polona BJ St. Dr. Inc. 33).jpg'
OGIER_FILE = 'Charles Ogier - Caroli Ogerii Ephemerides sive Iter Danicum Suecicum Polonicum title page Paris 1656 (Polona SD XVII.3.4431).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='de',
		title='Jakob von Paradies',
		filename=JAKOB_FILE,
		old_block='== Werke ==\n',
		new_block=(
			'== Werke ==\n'
			f"[[Datei:{JAKOB_FILE}|mini|Titelseite von ''De valore et utilitate missarum pro defunctis'' (Lübeck, Matthäus Brandis, 1493)]]\n"
		),
		summary='Titelseite der Lübecker Inkunabel von De valore et utilitate missarum pro defunctis (1493, Polona / Wikimedia Commons) ergänzt',
	),
	WikiEmbed(
		lang='pl',
		title='Charles Ogier',
		filename=OGIER_FILE,
		old_block='== Publikacje ==\n',
		new_block=(
			'== Publikacje ==\n'
			f"[[Plik:{OGIER_FILE}|mały|Strona tytułowa pierwszego wydania ''Ephemerides, sive Iter Danicum, Suecicum, Polonicum'' Charles’a Ogiera (Paryż, 1656)]]\n"
		),
		summary='Dodano stronę tytułową paryskiego wydania Ephemerides (1656, Polona / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 193 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 193 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

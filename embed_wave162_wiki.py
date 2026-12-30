'''Embed verified Batch 242 Polona scan strictly into verified zero-image direct-subject
Wikipedia articles (Wave 162: 2 zero-image targets — en:Nemesius, de:Matthias Schürer),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave162_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave162_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Nemesius',
		filename='Nemesius of Emesa attributed to Gregory of Nyssa - Libri Octo De Homine De Anima woodcut border title page (Strasbourg Matthias Schurer 1512, Polona SD Inc.F.1286).jpg',
		old_block="'''Nemesius of Emesa'''",
		new_block=(
			"[[File:Nemesius of Emesa attributed to Gregory of Nyssa - Libri Octo De Homine De Anima woodcut border title page (Strasbourg Matthias Schurer 1512, Polona SD Inc.F.1286).jpg|thumb|1512 Strasbourg Renaissance woodcut title page of Nemesius's ''De natura hominis'' (then attributed to Gregory of Nyssa), printed by Matthias Schürer]]\n"
			"'''Nemesius of Emesa'''"
		),
		summary="Add 1512 Strasbourg Renaissance title page of Nemesius's De natura hominis (Polona)",
	),
	WikiEmbed(
		lang='de',
		title='Matthias Schürer',
		filename='Nemesius of Emesa attributed to Gregory of Nyssa - Libri Octo De Homine De Anima woodcut border title page (Strasbourg Matthias Schurer 1512, Polona SD Inc.F.1286).jpg',
		old_block="'''Matthias Schürer'''",
		new_block=(
			"[[Datei:Nemesius of Emesa attributed to Gregory of Nyssa - Libri Octo De Homine De Anima woodcut border title page (Strasbourg Matthias Schurer 1512, Polona SD Inc.F.1286).jpg|mini|Titelblatt mit Holzschnittbordüre aus Matthias Schürers Straßburger Offizin (Nemesios von Emesa, ''De homine'', 1512)]]\n"
			"'''Matthias Schürer'''"
		),
		summary='Titelblatt eines Straßburger Drucks von Matthias Schürer (1512, Polona) ergänzt',
	),
)


def main() -> None:
	'''Idempotently embed Wave 162 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 162 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

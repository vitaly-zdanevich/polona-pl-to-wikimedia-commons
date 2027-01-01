'''Embed verified Batches 373 and 376 Polona scans strictly into verified
zero-image direct-subject Wikipedia articles (Wave 196: 3 zero-image targets —
en:Marianus Scotus, pl:Georg Stuchs, and de:Georg Stuchs), guarded at runtime
by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave196_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave196_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


MARIANUS_FILE = 'Marianus Scotus and Martin of Opava - Chronica first-edition title page Basel Johann Oporinus 1559 (Polona 28 III Cim).jpg'
STUCHS_FILE = 'Missale Caminense heraldic bishop woodcut title page Schneeberg Georg Stuchs 1506 39 MP (Polona SD XVI.F.3191).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Marianus Scotus',
		filename=MARIANUS_FILE,
		old_block="'''Marianus Scotus'''",
		new_block=(
			f"[[File:{MARIANUS_FILE}|thumb|1559 Basel first printed edition title page of Marianus Scotus's ''Chronica'', published by Johann Oporinus]]\n"
			"'''Marianus Scotus'''"
		),
		summary='Add 1559 Basel first printed edition title page of Marianus Scotus Chronica (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Georg Stuchs',
		filename=STUCHS_FILE,
		old_block=' |grafika                   = \n |opis grafiki              = \n',
		new_block=(
			f' |grafika                   = {STUCHS_FILE}\n'
			" |opis grafiki              = Strona tytułowa ''Missale Caminense'' (druk: Georg Stuchs, 1506)\n"
		),
		summary='Dodano stronę tytułową Missale Caminense z 1506 roku z oficyny Georga Stuchsa (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Georg Stuchs',
		filename=STUCHS_FILE,
		old_block='== Werk ==\n',
		new_block=(
			'== Werk ==\n'
			f"[[Datei:{STUCHS_FILE}|mini|Titelseite des ''Missale Caminense'' (gedruckt von Georg Stuchs, 1506)]]\n"
		),
		summary='Titelseite des Missale Caminense (gedruckt von Georg Stuchs, 1506, Polona / Wikimedia Commons) ergänzt',
	),
)


def main() -> None:
	'''Idempotently embed Wave 196 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 196 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

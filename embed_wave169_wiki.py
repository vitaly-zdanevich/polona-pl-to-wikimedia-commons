'''Embed verified Batch 257 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 169: 2 zero-image targets — en:Matthew of Kraków, pl:Karol Bernstein),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave169_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave169_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


MATTHEW_FILE = 'Matthew of Krakow - Confessionale de modo confitendi et de puritate conscientiae woodcut title page (Cologne Martin von Werden 1508, Polona SD XVI.O.4939).jpg'
BERNSTEIN_FILE = 'Franz Schubert translated by Jan Checinski - Corka rybaka pictorial lithographed 12 MP cover (Warsaw Karol Bernstein ca. 1855, Polona Mus.III.99.370 Cim.).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Matthew of Kraków',
		filename=MATTHEW_FILE,
		old_block='==Works==\n',
		new_block=(
			'==Works==\n'
			f"[[File:{MATTHEW_FILE}|thumb|1508 Cologne woodcut title page of ''Confessionale ... de modo confitendi et de puritate conscientiae'' (printed under the traditional attribution to Thomas Aquinas, authored by Matthew of Kraków)]]\n"
		),
		summary="Add 1508 Cologne woodcut title page of Matthew of Kraków's De puritate conscientiae (Polona / National Library of Poland)",
	),
	WikiEmbed(
		lang='pl',
		title='Karol Bernstein',
		filename=BERNSTEIN_FILE,
		old_block=' |grafika                   = \n |opis grafiki              = \n',
		new_block=(
			f' |grafika                   = {BERNSTEIN_FILE}\n'
			" |opis grafiki              = Litografowana okładka nutowa ''Córki rybaka'' Franza Schuberta wydanej nakładem Karola Bernsteina w Warszawie (ok. 1855)\n"
		),
		summary='Dodano okładkę warszawskiego wydania nutowego z nakładu Karola Bernsteina (ok. 1855, Polona / BN)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 169 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 169 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

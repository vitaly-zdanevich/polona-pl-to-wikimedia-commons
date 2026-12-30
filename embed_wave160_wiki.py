'''Embed verified Batch 239 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 160: 2 zero-image targets — de:Johann Reinboth,
pl:Kasper Hochfeder), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave160_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave160_wiki_receipts.json')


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
		lang='de',
		title='Johann Reinboth',
		filename='Theodor Mollmann under Johann Reinboth - Exercitationum Ethicarum Duodecima et Ultima De Virtutibus Intellectualibus title page (Rostock Johann Richel heirs 1636, Polona BJ Bien.F.IV.2-12).jpg',
		old_block='== Leben ==\n',
		new_block=(
			'== Leben ==\n'
			'[[Datei:Theodor Mollmann under Johann Reinboth - Exercitationum Ethicarum Duodecima et Ultima De Virtutibus Intellectualibus title page (Rostock Johann Richel heirs 1636, Polona BJ Bien.F.IV.2-12).jpg|mini|Titelblatt einer unter dem Vorsitz Johann Reinboths gehaltenen Rostocker Disputation (1636)]]\n'
		),
		summary='Titelblatt einer Rostocker Disputation unter Johann Reinboth (1636, Polona) ergänzt',
	),
	WikiEmbed(
		lang='pl',
		title='Kasper Hochfeder',
		filename='Francesco Filelfo - Breviores elegantioresque Epistolae early Krakow title page (Krakow Kasper Hochfeder 1505, Polona BJ St.Dr.Cim.4838).jpg',
		old_block='Prawdopodobnie przed 1503',
		new_block=(
			"[[Plik:Francesco Filelfo - Breviores elegantioresque Epistolae early Krakow title page (Krakow Kasper Hochfeder 1505, Polona BJ St.Dr.Cim.4838).jpg|thumb|Karta tytułowa druku z krakowskiej oficyny Kaspra Hochfedera (Francesco Filelfo, ''Epistolae'', 1505)]]\n"
			'Prawdopodobnie przed 1503'
		),
		summary='Dodano kartę tytułową krakowskiego druku Kaspra Hochfedera z 1505 r. (Polona)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 160 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 160 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

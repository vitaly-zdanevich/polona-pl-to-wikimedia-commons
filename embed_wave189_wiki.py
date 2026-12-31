'''Embed verified Batch 330 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 189: 2 zero-image targets — ru:Пядышев, Василий Петрович and
de:Georg Wosegin), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave189_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave189_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


PYADYSHEV_FILE = 'Vasily Pyadyshev - General map of Vilnius Governorate Generalnaia karta Vilenskoi gubernii St. Petersburg 1829 84 MP (Polona ZZK 13 809).jpg'
WOSEGIN_FILE = 'Georg Wosegin and Nicolaus Parschitz - Disputatio medica De Ictero title page Konigsberg 1652 (Polona BJ Cam. M. IX. 18 18).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='ru',
		title='Пядышев, Василий Петрович',
		filename=PYADYSHEV_FILE,
		old_block='Из работ его известны:\n',
		new_block=(
			f'[[Файл:{PYADYSHEV_FILE}|мини|Генеральная карта Виленской губернии работы В. П. Пядышева (1829)]]\n'
			'Из работ его известны:\n'
		),
		summary='Добавлена генеральная карта Виленской губернии В. П. Пядышева (1829, Polona / Викисклад)',
	),
	WikiEmbed(
		lang='de',
		title='Georg Wosegin',
		filename=WOSEGIN_FILE,
		old_block='== Werke ==\n',
		new_block=(
			'== Werke ==\n'
			f"[[Datei:{WOSEGIN_FILE}|mini|Titelseite von Georg Wosegins ''Disputatio medica de ictero'' (Königsberg, 1652)]]\n"
		),
		summary='Titelseite der Königsberger Disputatio medica de ictero (1652, Polona / Wikimedia Commons) ergänzt',
	),
)


def main() -> None:
	'''Idempotently embed Wave 189 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 189 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

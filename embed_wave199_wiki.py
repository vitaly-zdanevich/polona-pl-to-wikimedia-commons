'''Embed verified Batches 391, 394, and 395 Polona scans strictly into verified
zero-image direct-subject Wikipedia articles (Wave 199: 3 zero-image targets —
de:Antoine Goudin, pl:Carl Heinrich Studt, and pl:Antoni Jerzykowski), guarded
at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave199_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave199_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


GOUDIN_FILE = 'Antoine Goudin - Philosophia iuxta Divi Thomae dogmata title page Bologna 1680 (Polona 7729 I 1).jpg'
STUDT_FILE = 'Carl Heinrich Studt - Plan von Breslau color city map Wroclaw 1853 106 MP (Polona M-472).jpg'
JERZYKOWSKI_FILE = 'Antoni Jerzykowski - Mapa dawnej Rzeczypospolitej Polskiej color edition Gniezno Lange 1874 110 MP (Polona ZZK 6 967).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='de',
		title='Antoine Goudin',
		filename=GOUDIN_FILE,
		old_block="'''Antoine Goudin'''",
		new_block=(
			f"[[Datei:{GOUDIN_FILE}|mini|Titelblatt der ''Philosophia juxta inconcussa tutissimaque Divi Thomae dogmata'' von Antoine Goudin (Bologna, 1680)]]\n"
			"'''Antoine Goudin'''"
		),
		summary='Titelblatt der Philosophia juxta Divi Thomae dogmata von Antoine Goudin (Bologna 1680, Polona / Wikimedia Commons) ergänzt',
	),
	WikiEmbed(
		lang='pl',
		title='Carl Heinrich Studt',
		filename=STUDT_FILE,
		old_block='== Poświadczone dzieła ==\n',
		new_block=(
			'== Poświadczone dzieła ==\n'
			f"[[Plik:{STUDT_FILE}|mały|''Plan von Breslau'' autorstwa Carla Heinricha Studta (Wrocław, 1853)]]\n"
		),
		summary='Dodano plan Wrocławia z 1853 roku autorstwa Carla Heinricha Studta (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Antoni Jerzykowski',
		filename=JERZYKOWSKI_FILE,
		old_block='== Wybrane publikacje ==\n',
		new_block=(
			'== Wybrane publikacje ==\n'
			f"[[Plik:{JERZYKOWSKI_FILE}|mały|''Mapa dawnej Rzeczypospolitej Polskiej'' autorstwa Antoniego Jerzykowskiego (Gniezno, 1874)]]\n"
		),
		summary='Dodano Mapę dawnej Rzeczypospolitej Polskiej Antoniego Jerzykowskiego z 1874 roku (Polona / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 199 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 199 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

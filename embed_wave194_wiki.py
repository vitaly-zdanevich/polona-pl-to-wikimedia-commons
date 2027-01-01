'''Embed verified Batches 361, 362, and 365 Polona scans strictly into verified
zero-image direct-subject Wikipedia articles (Wave 194: 4 zero-image targets —
de:Isaac de La Peyrère, en:Mikołaj Cichowski, pl:Mikołaj Cichowski, and
en:Fronton du Duc), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave194_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave194_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


PEYRERE_FILE = 'Isaac de La Peyrere - Prae-Adamitae first-edition title page 1655 (Polona BJ St. Dr. Teol. 3597 I).jpg'
CICHOWSKI_FILE = 'Mikolaj Cichowski - Epistola Paraenetica ad Ionam Schlichting title page Krakow 1655 (Polona BJ St. Dr. 39015 I).jpg'
FRONTON_FILE = 'Saint John Chrysostom edited by Fronton du Duc - Opera Omnia Vol. 1 title page Antwerp 1614 (Polona 2076 1).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='de',
		title='Isaac de La Peyrère',
		filename=PEYRERE_FILE,
		old_block='== Werke ==\n',
		new_block=(
			'== Werke ==\n'
			f"[[Datei:{PEYRERE_FILE}|mini|Titelseite der Erstausgabe von ''Prae-Adamitae'' (1655)]]\n"
		),
		summary='Titelseite der Erstausgabe von Prae-Adamitae (1655, Polona / Wikimedia Commons) ergänzt',
	),
	WikiEmbed(
		lang='en',
		title='Mikołaj Cichowski',
		filename=CICHOWSKI_FILE,
		old_block='== Works ==\n',
		new_block=(
			'== Works ==\n'
			f"[[File:{CICHOWSKI_FILE}|thumb|Title page of Mikołaj Cichowski's ''Epistola Paraenetica'' printed in Kraków (1655)]]\n"
		),
		summary='Add 1655 Kraków title page of Mikołaj Cichowski Epistola Paraenetica (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Mikołaj Cichowski',
		filename=CICHOWSKI_FILE,
		old_block='== Twórczość ==\n',
		new_block=(
			'== Twórczość ==\n'
			f"[[Plik:{CICHOWSKI_FILE}|mały|Strona tytułowa ''Epistola Paraenetica'' Mikołaja Cichowskiego (Kraków, 1655)]]\n"
		),
		summary='Dodano stronę tytułową krakowskiego wydania Epistola Paraenetica (1655, Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Fronton du Duc',
		filename=FRONTON_FILE,
		old_block='==Works==\n',
		new_block=(
			'==Works==\n'
			f"[[File:{FRONTON_FILE}|thumb|Title page of Saint John Chrysostom's ''Opera Omnia'' (Vol. 1, Antwerp, 1614), edited by Fronton du Duc]]\n"
		),
		summary='Add 1614 Antwerp title page of John Chrysostom Opera Omnia edited by Fronton du Duc (Polona / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 194 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 194 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 254 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 166: 5 zero-image targets — en:Johannes Campensis,
de:Johannes Campensis, en:Marcello Squarcialupi, pl:Aleksy Rodecki, pl:Simone Simoni),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave166_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave166_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


CAMPENSIS_FILE = 'Johannes Campensis - Enchiridion Psalmorum woodcut Renaissance title page (Lyon Sebastien Gryphius 1534, Polona BJ St.Dr.Cim.1376).jpg'
SQUARCIALUPI_FILE = 'Marcello Squarcialupi - Simonis Simonii Lucensis polemical treatise 18 MP title page (Krakow Aleksy Rodecki 1588, Polona BJ St.Dr.Cim.5116).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Johannes Campensis',
		filename=CAMPENSIS_FILE,
		old_block='==Life==\n',
		new_block=(
			'==Life==\n'
			f"[[File:{CAMPENSIS_FILE}|thumb|Title page of Johannes Campensis's ''Enchiridion Psalmorum'' (Lyon, Sébastien Gryphius, 1534)]]\n"
		),
		summary="Add 1534 Lyon title page of Johannes Campensis's Enchiridion Psalmorum (Polona / Jagiellonian Library)",
	),
	WikiEmbed(
		lang='de',
		title='Johannes Campensis',
		filename=CAMPENSIS_FILE,
		old_block='== Leben und Werk ==\n',
		new_block=(
			'== Leben und Werk ==\n'
			f"[[Datei:{CAMPENSIS_FILE}|mini|hochkant|Titelblatt des ''Enchiridion Psalmorum'' von Johannes Campensis (Lyon 1534)]]\n"
		),
		summary="Titelblatt des ''Enchiridion Psalmorum'' von Johannes Campensis (Lyon 1534, Polona) ergänzt",
	),
	WikiEmbed(
		lang='en',
		title='Marcello Squarcialupi',
		filename=SQUARCIALUPI_FILE,
		old_block='{{Short description|Italian physician and astronomer}}\n',
		new_block=(
			'{{Short description|Italian physician and astronomer}}\n'
			f"[[File:{SQUARCIALUPI_FILE}|thumb|Title page of Marcello Squarcialupi's polemical work ''Simonis Simonii Lucensis...'' (Kraków, Aleksy Rodecki, 1588)]]\n"
		),
		summary="Add 1588 Kraków title page of Marcello Squarcialupi's work (Polona / Jagiellonian Library)",
	),
	WikiEmbed(
		lang='pl',
		title='Aleksy Rodecki',
		filename=SQUARCIALUPI_FILE,
		old_block=' |grafika                   = \n |opis grafiki              = \n',
		new_block=(
			f' |grafika                   = {SQUARCIALUPI_FILE}\n'
			" |opis grafiki              = Karta tytułowa druku z oficyny Aleksego Rodeckiego w Krakowie (''Simonis Simonii Lucensis...'', 1588)\n"
		),
		summary='Dodano kartę tytułową druku z krakowskiej oficyny Aleksego Rodeckiego z 1588 roku (Polona / BJ)',
	),
	WikiEmbed(
		lang='pl',
		title='Simone Simoni',
		filename=SQUARCIALUPI_FILE,
		old_block=' |grafika                   = \n |opis grafiki              = \n',
		new_block=(
			f' |grafika                   = {SQUARCIALUPI_FILE}\n'
			" |opis grafiki              = Karta tytułowa polemicznego pisma Marcello Squarcialupiego przeciwko Simone Simoniemu (''Simonis Simonii Lucensis...'', Kraków 1588)\n"
		),
		summary='Dodano kartę tytułową polemicznego druku z 1588 roku dotyczącego Simone Simoniego (Polona / BJ)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 166 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 166 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batches 350, 352, and 353 Polona scans strictly into verified
zero-image direct-subject Wikipedia articles (Wave 192: 4 zero-image targets —
en:Julius Döring, de:Heinrich von Gorkum, en:Valentinus Smalcius, and
en:Karl Friedrich Vollrath Hoffmann), guarded at runtime by
`wiki_zero_image_guard`.

Saves deterministic receipts to `wave192_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave192_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


DORING_FILE = 'Julius Doring - Schweden Schantze an der Wardau archaeological site survey map Mitau 1885 (Polona ZZK 3 412).jpg'
GORKUM_FILE = 'Heinrich von Gorkum - Tractatus consultatorii woodcut-initial title page Cologne Quentel 1503 (Polona BJ St. Dr. Inc. 239).jpg'
SMALCIUS_FILE = 'Walenty Smalc Valentinus Smalcius - Defensio brevis anonymi cuiusdam title page Rakow Sebastian Sternacki 1612 (Polona SD XVII.2.1212a adl.).jpg'
HOFFMANN_FILE = 'Karl Friedrich Vollrath Hoffmann - Allgemeiner Atlas uber alle Theile der Erde double-hemisphere world map Stuttgart 1837 114 MP (Polona ZZK 0.289).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Julius Döring',
		filename=DORING_FILE,
		old_block='== Archaeology ==\n',
		new_block=(
			'== Archaeology ==\n'
			f"[[File:{DORING_FILE}|thumb|Archaeological survey map ''Schweden Schantze an der Wardau'' drawn by Julius Döring for the Kurland Provincial Museum (Mitau, 1885)]]\n"
		),
		summary='Add 1885 Mitau archaeological survey map by Julius Döring (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Heinrich von Gorkum',
		filename=GORKUM_FILE,
		old_block='== Werke (Auswahl) ==\n',
		new_block=(
			'== Werke (Auswahl) ==\n'
			f"[[Datei:{GORKUM_FILE}|mini|Titelseite der ''Tractatus consultatorii'' Heinrichs von Gorkum (Köln, 1503)]]\n"
		),
		summary='Titelseite der Kölner Ausgabe der Tractatus consultatorii (1503, Polona / Wikimedia Commons) ergänzt',
	),
	WikiEmbed(
		lang='en',
		title='Valentinus Smalcius',
		filename=SMALCIUS_FILE,
		old_block='{{short description|German Socinian theologian (1572–1622)}}\n',
		new_block=(
			'{{short description|German Socinian theologian (1572–1622)}}\n'
			f"[[File:{SMALCIUS_FILE}|thumb|Title page of Valentinus Smalcius's ''Defensio brevis'' printed at Raków by Sebastian Sternacki (1612)]]\n"
		),
		summary='Add 1612 Raków title page of Valentinus Smalcius Defensio brevis (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Karl Friedrich Vollrath Hoffmann',
		filename=HOFFMANN_FILE,
		old_block='== Selected works ==\n',
		new_block=(
			'== Selected works ==\n'
			f"[[File:{HOFFMANN_FILE}|thumb|Double-hemisphere world map from Karl Friedrich Vollrath Hoffmann's ''Allgemeiner Atlas über alle Theile der Erde'' (Stuttgart, 1837)]]\n"
		),
		summary='Add 1837 Stuttgart world map from Karl Friedrich Vollrath Hoffmann Allgemeiner Atlas (Polona / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 192 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 192 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batches 382 and 383 Polona scans strictly into verified
zero-image direct-subject Wikipedia articles (Wave 197: 5 zero-image targets —
en:Ericus Olai, pl:Arnold z Lubeki, pl:Jan Szeliga, en:Jan Szeliga, and
de:Guillaume Sanson), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave197_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave197_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


ERICUS_FILE = 'Ericus Olai edited by Johannes Loccenius - Historia Suecorum Gothorumque title page Stockholm 1654 (Polona BJ St. Dr. 910485 I).jpg'
ARNOLD_FILE = 'Helmold of Bosau and Arnold of Lubeck - Chronica Slavorum Baroque engraved frontispiece Lubeck 1659 (Polona 7706 I).jpg'
SZELIGA_FILE = 'Wincenty Kadlubek - Historia Polonica first printed edition title page Dobromil Jan Szeliga 1612 (Polona SD XVII.2.808).jpg'
SANSON_FILE = 'Guillaume Sanson and Alexis Hubert Jaillot - L Europe monumental Baroque map Paris 1706 194 MP (Polona ZZK 6 A).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Ericus Olai',
		filename=ERICUS_FILE,
		old_block="'''Ericus Olai'''",
		new_block=(
			f"[[File:{ERICUS_FILE}|thumb|1654 Stockholm title page of Ericus Olai's ''Historia Suecorum Gothorumque'', edited by Johannes Loccenius]]\n"
			"'''Ericus Olai'''"
		),
		summary='Add 1654 Stockholm title page of Ericus Olai Historia Suecorum Gothorumque (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Arnold z Lubeki',
		filename=ARNOLD_FILE,
		old_block="'''Arnold z Lubeki'''",
		new_block=(
			f"[[Plik:{ARNOLD_FILE}|mały|Frontyspis wydania ''Chronica Slavorum'' Helmolda z Bozowa i Arnolda z Lubeki (Lubeka, 1659)]]\n"
			"'''Arnold z Lubeki'''"
		),
		summary='Dodano frontyspis lubeckiego wydania Chronica Slavorum Helmolda i Arnolda z Lubeki z 1659 roku (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Jan Szeliga',
		filename=SZELIGA_FILE,
		old_block=' |grafika                   = \n |opis grafiki              = \n',
		new_block=(
			f' |grafika                   = {SZELIGA_FILE}\n'
			" |opis grafiki              = Pierwodruk ''Historii Polskiej'' Wincentego Kadłubka z dobromilskiej oficyny Jana Szeligi (1612)\n"
		),
		summary='Dodano kartę tytułową pierwodruku Historia Polonica z dobromilskiej drukarni Jana Szeligi (1612, Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Jan Szeliga',
		filename=SZELIGA_FILE,
		old_block="'''Jan Szeliga'''",
		new_block=(
			f"[[File:{SZELIGA_FILE}|thumb|1612 Dobromyl first printed edition of Wincenty Kadłubek's ''Historia Polonica'' from the press of Jan Szeliga (''In Officina Ioannis Szeligae'')]]\n"
			"'''Jan Szeliga'''"
		),
		summary='Add 1612 Dobromyl title page of Historia Polonica printed by Jan Szeliga (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Guillaume Sanson',
		filename=SANSON_FILE,
		old_block="'''Guillaume Sanson'''",
		new_block=(
			f"[[Datei:{SANSON_FILE}|mini|Europakarte ''L'Europe'' von Guillaume Sanson und Alexis Hubert Jaillot (Paris, 1706)]]\n"
			"'''Guillaume Sanson'''"
		),
		summary='Europakarte L\'Europe von Guillaume Sanson und Alexis Hubert Jaillot (Paris, 1706, Polona / Wikimedia Commons) ergänzt',
	),
)


def main() -> None:
	'''Idempotently embed Wave 197 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 197 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

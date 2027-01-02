'''Embed verified Batches 397, 399, and 400 Polona scans strictly into verified
zero-image direct-subject Wikipedia articles (Wave 200: 3 zero-image targets —
en:Cypriano de Soarez, pl:Jan Cervus, and de:Rudolf Bibl (Komponist)), guarded
at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave200_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave200_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


SOAREZ_FILE = 'Cipriano Suarez - De Arte Rhetorica Libri Tres title page Gdansk Georg Forster 1651 (Polona BJ St. Dr. 51669 I).jpg'
CERVUS_FILE = 'Jan Cervus of Tuchola - Epitome pontificii ac caesarei iuris Renaissance leaf Krakow Florian Ungler 1534 (Polona SD XVI.O.6418).jpg'
BIBL_FILE = 'Frederic Chopin arr. Rudolf Bibl - Sechs Praludien Op. 28 for harmonium and piano cover Berlin 1880-1885 (Polona Mus.III.113.074).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Cypriano de Soarez',
		filename=SOAREZ_FILE,
		old_block="'''Cypriano Soarez y Herrera, S.J.'''",
		new_block=(
			f"[[File:{SOAREZ_FILE}|thumb|Title page of Cipriano Suárez's ''De Arte Rhetorica Libri Tres'' (Gdańsk, 1651)]]\n"
			"'''Cypriano Soarez y Herrera, S.J.'''"
		),
		summary='Add 1651 Gdansk title page of De Arte Rhetorica Libri Tres by Cypriano de Soarez (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Jan Cervus',
		filename=CERVUS_FILE,
		old_block='== Twórczość ==\n',
		new_block=(
			'== Twórczość ==\n'
			f"[[Plik:{CERVUS_FILE}|mały|Karta z traktatu ''Epitome pontificii ac caesarei iuris'' Jana Cervusa z Tucholi (Kraków, drukarnia Floriana Unglera, 1534)]]\n"
		),
		summary='Dodano kartę z traktatu Epitome pontificii ac caesarei iuris Jana Cervusa z Tucholi (Kraków 1534, Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Rudolf Bibl (Komponist)',
		filename=BIBL_FILE,
		old_block='== Werke (Auswahl) ==\n',
		new_block=(
			'== Werke (Auswahl) ==\n'
			f"[[Datei:{BIBL_FILE}|mini|Titelblatt der von Rudolf Bibl bearbeiteten ''Sechs Präludien'' op. 28 von Frédéric Chopin (Berlin, um 1880–1885)]]\n"
		),
		summary='Titelblatt einer Bearbeitung von Rudolf Bibl (Chopin, Sechs Präludien op. 28, Berlin um 1880–1885, Polona / Wikimedia Commons) ergänzt',
	),
)


def main() -> None:
	'''Idempotently embed Wave 200 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 200 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

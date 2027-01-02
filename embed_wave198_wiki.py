'''Embed verified Batches 387 and 389 Polona scans strictly into verified
zero-image direct-subject Wikipedia articles (Wave 198: 4 zero-image targets —
be:Любчанская друкарня, pl:Aleksander Konstanty Batowski, pl:Michał Krogulski,
and de:Adolf Brecher), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave198_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave198_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


LYUBCHA_FILE = 'Baltazar Labecki - Anatomia conscientiae title page Lubcz Jan Daniel Kmita 1638 (Polona SD XVII.3.506).jpg'
BRECHER_FILE = 'Adolf Brecher - Darstellung der territorialen Entwicklung des Brandenburgisch-Preussischen Staates 1415-1868 Berlin 1868 117 MP (Polona M-820).jpg'
BATOWSKI_FILE = 'Kajetan Wincenty Kielisinski - Ex libris Aleksander Konstanty Batowski etching 1835 (Polona E.4134).jpg'
KROGULSKI_FILE = 'Michal Krogulski - Piekna Podolanka polka cover Warsaw Sennewald ca 1850 (Polona BJ Muz. 2699 III).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='be',
		title='Любчанская друкарня',
		filename=LYUBCHA_FILE,
		old_block="'''Любча\u0301нская друка\u0301рня'''",
		new_block=(
			f"[[Файл:{LYUBCHA_FILE}|thumb|Тытульны аркуш кнігі Бальтазара Лабэнцкага «Anatomia conscientiae», надрукаванай у Любчанскай друкарні Яна Даніэля Кміты ў 1638 годзе]]\n"
			"'''Любча\u0301нская друка\u0301рня'''"
		),
		summary='Дададзены тытульны аркуш выдання Любчанскай друкарні Яна Даніэля Кміты 1638 года (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Aleksander Konstanty Batowski',
		filename=BATOWSKI_FILE,
		old_block='== Życiorys ==\n',
		new_block=(
			'== Życiorys ==\n'
			f'[[Plik:{BATOWSKI_FILE}|mały|Ekslibris księgozbioru Aleksandra Konstantego Batowskiego wykonany przez Kajetana Wincentego Kielisińskiego (1835)]]\n'
		),
		summary='Dodano ekslibris księgozbioru Aleksandra Konstantego Batowskiego autorstwa Kajetana Wincentego Kielisińskiego z 1835 roku (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Michał Krogulski',
		filename=KROGULSKI_FILE,
		old_block='== Wybrane kompozycje ==\n',
		new_block=(
			'== Wybrane kompozycje ==\n'
			f"[[Plik:{KROGULSKI_FILE}|mały|Okładka warszawskiego wydania polki ''Piękna Podolanka'' Michała Krogulskiego (ok. 1850, nakł. G. Sennewalda)]]\n"
		),
		summary='Dodano okładkę wydania polki Piękna Podolanka Michała Krogulskiego z ok. 1850 roku (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Adolf Brecher',
		filename=BRECHER_FILE,
		old_block='== Werke ==\n',
		new_block=(
			'== Werke ==\n'
			f"[[Datei:{BRECHER_FILE}|mini|''Darstellung der territorialen Entwicklung des Brandenburgisch-Preussischen Staates'' von Adolf Brecher (Berlin, 1868)]]\n"
		),
		summary='Historische Karte von Adolf Brecher (Berlin 1868, Polona / Wikimedia Commons) ergänzt',
	),
)


def main() -> None:
	'''Idempotently embed Wave 198 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 198 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

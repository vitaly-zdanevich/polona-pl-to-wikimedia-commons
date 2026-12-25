'''Embed verified Batch 101 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 95: 2 zero-image targets — pl:Fizyka (Arystoteles) and
be-tarask:Станіслаў Ішора), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave95_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave95_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	caption: str
	anchor: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='pl',
		title='Fizyka (Arystoteles)',
		filename='Aristotle translated by William of Moerbeke - Physica 55 MP Leipzig incunabulum title page (Leipzig Martin Landsberg ante 18 May 1500, Polona BJ St. Dr. Inc. 588).jpg',
		caption='Karta tytułowa lipskiego inkunabułu \'\'Fizyki\'\' Arystotelesa w przekładzie Wilhelma z Moerbeke (przed 18 maja 1500, Biblioteka Jagiellońska)',
		anchor='== Pięć elementów ==',
		summary='Dodano kartę tytułową inkunabułu Fizyki Arystotelesa (Lipsk, 1500) do nieilustrowanego artykułu',
	),
	WikiEmbed(
		lang='be-tarask',
		title='Станіслаў Ішора',
		filename='January Uprising Vilnius underground proclamation on the execution of Father Stanislaw Iszora on Lukiskes Square (Vilnius 3 June 1863 broadside, Polona DZS IA 4f Cim.).jpg',
		caption='Падпольная адозва Літоўскага правінцыйнага камітэту ад 3 чэрвеня 1863 году ў сувязі з расстрэлам ксяндза Станіслава Ішоры на Лукіскім пляцы ў Вільні',
		anchor='== Жыцьцяпіс ==',
		summary='Дададзена віленская адозва ад 3 чэрвеня 1863 году пра расстрэл Станіслава Ішоры ў неілюстраваны артыкул',
	),
)


def thumb_markup(lang: str, filename: str, caption: str) -> str:
	'''Format localized Wikipedia thumbnail syntax.'''
	if lang == 'de':
		return f'[[Datei:{filename}|mini|{caption}]]'
	if lang == 'fr':
		return f'[[Fichier:{filename}|vignette|{caption}]]'
	if lang == 'pl':
		return f'[[Plik:{filename}|thumb|{caption}]]'
	if lang == 'ru':
		return f'[[Файл:{filename}|мини|{caption}]]'
	if lang in {'uk', 'be', 'be-tarask'}:
		return f'[[Файл:{filename}|міні|{caption}]]'
	return f'[[File:{filename}|thumb|{caption}]]'


def main() -> None:
	'''Idempotently embed Wave 95 zero-image targets and write deterministic receipts.'''
	receipts: list[dict] = []
	sites: dict[str, pywikibot.Site] = {}
	for emb in EMBEDS:
		ok_zero, reason = wiki_zero_image_guard.check_live_zero_images(emb.lang, emb.title)
		if not ok_zero:
			print(f'SKIP not zero-image ({reason}): {emb.lang}:{emb.title}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'status': 'skipped_has_images', 'reason': reason})
			continue
		site = sites.setdefault(emb.lang, pywikibot.Site(emb.lang, 'wikipedia'))
		page = pywikibot.Page(site, emb.title)
		text = page.text
		if emb.filename in text:
			print(f'SKIP already present: {emb.lang}:{emb.title}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'status': 'already_present'})
			continue
		if emb.anchor not in text:
			raise RuntimeError(f'Anchor not found in {emb.lang}:{emb.title}: {emb.anchor!r}')
		snippet = thumb_markup(emb.lang, emb.filename, emb.caption)
		page.text = text.replace(emb.anchor, f'{emb.anchor}\n{snippet}', 1)
		page.save(summary=emb.summary, minor=False)
		rev_id = page.latest_revision_id
		print(f'EMBEDDED {emb.lang}:{emb.title} rev={rev_id}', flush=True)
		receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'rev_id': rev_id, 'status': 'embedded'})
		time.sleep(2.5)
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 95 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 107 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 99: 3 zero-image targets — pl:Piotr Roizjusz,
en:Pseudo-Hegesippus, and de:Pseudo-Hegesippus), guarded at runtime by
`wiki_zero_image_guard`.

Saves deterministic receipts to `wave99_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave99_wiki_receipts.json')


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
		title='Piotr Roizjusz',
		filename='Pedro Ruiz de Moros Piotr Roizjusz - Historia funebris in obitu divi Sigismundi Sarmatiarum regis with Polish Eagle woodcut title page (Krakow Helena Unglerowa 1 August 1548, Polona SD XVI.Qu.967 adl.).jpg',
		caption='Karta tytułowa \'\'Historia funebris in obitu divi Sigismundi\'\' Piotra Roizjusza (Kraków, drukarnia Heleny Unglerowej, 1548, Biblioteka Narodowa)',
		anchor='== Twórczość ==',
		summary='Dodano kartę tytułową utworu Historia funebris (Kraków, 1548) do nieilustrowanego artykułu',
	),
	WikiEmbed(
		lang='en',
		title='Pseudo-Hegesippus',
		filename='Pseudo-Hegesippus edited by Jacques Lefevre d Etaples - Historia de bello Iudaico 19 MP Renaissance title page with Josse Bade printing press woodcut (Paris 1511, Polona SD XVI.F.1786).jpg',
		caption='Title page of the 1511 Paris edition of Pseudo-Hegesippus\'s \'\'Historia de bello Iudaico\'\' printed by Josse Bade and edited by Jacques Lefèvre d\'Étaples (National Library of Poland)',
		anchor='==The text==',
		summary='Add 1511 Paris title page of Pseudo-Hegesippus Historia de bello Iudaico to unillustrated article',
	),
	WikiEmbed(
		lang='de',
		title='Pseudo-Hegesippus',
		filename='Pseudo-Hegesippus edited by Jacques Lefevre d Etaples - Historia de bello Iudaico 19 MP Renaissance title page with Josse Bade printing press woodcut (Paris 1511, Polona SD XVI.F.1786).jpg',
		caption='Titelblatt der Pariser Ausgabe der \'\'Historia de bello Iudaico\'\' (Josse Bade, 1511)',
		anchor='== Überlieferung ==',
		summary='Titelblatt der Pariser Ausgabe (1511) im bisher unbebilderten Artikel ergänzt',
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
	'''Idempotently embed Wave 99 zero-image targets and write deterministic receipts.'''
	receipts: list[dict] = []
	sites: dict[str, pywikibot.Site] = {}
	for emb in EMBEDS:
		site = sites.setdefault(emb.lang, pywikibot.Site(emb.lang, 'wikipedia'))
		page = pywikibot.Page(site, emb.title)
		text = page.text
		if emb.filename in text:
			rev_id = page.latest_revision_id
			print(f'ALREADY EMBEDDED {emb.lang}:{emb.title} rev={rev_id}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'rev_id': rev_id, 'status': 'embedded'})
			continue
		ok_zero, reason = wiki_zero_image_guard.check_live_zero_images(emb.lang, emb.title)
		if not ok_zero:
			print(f'SKIP not zero-image ({reason}): {emb.lang}:{emb.title}', flush=True)
			receipts.append({'lang': emb.lang, 'title': emb.title, 'filename': emb.filename, 'status': 'skipped_has_images', 'reason': reason})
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
	print(f'WAVE 99 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

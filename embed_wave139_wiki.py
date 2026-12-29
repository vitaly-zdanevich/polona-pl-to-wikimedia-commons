'''Embed verified Batch 197 Polona scan strictly into verified zero-image direct-subject
Wikipedia articles (Wave 139: 3 zero-image targets — de:Stanislaus Socolovius,
pl:Stanisław Sokołowski (kaznodzieja), uk:Станіслав Соколовскі),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave139_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave139_wiki_receipts.json')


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
		lang='de',
		title='Stanislaus Socolovius',
		filename='Stanislaw Sokolowski - Opera Vol. 1 Renaissance title page with Crucifixion device (Krakow Drukarnia Lazarzowa 1591, Polona Franciscan 1591).jpg',
		caption='Titelblatt von „Opera“, Bd. 1 (Krakau, Drukarnia Łazarzowa, 1591)',
		anchor='== Werke ==',
		summary='Titelblatt der Werkausgabe Opera (Krakau 1591) ergänzt (Polona)',
	),
	WikiEmbed(
		lang='pl',
		title='Stanisław Sokołowski (kaznodzieja)',
		filename='Stanislaw Sokolowski - Opera Vol. 1 Renaissance title page with Crucifixion device (Krakow Drukarnia Lazarzowa 1591, Polona Franciscan 1591).jpg',
		caption='Strona tytułowa zbioru „Opera”, t. 1 Stanisława Sokołowskiego (Kraków, Drukarnia Łazarzowa, 1591)',
		anchor='== Twórczość ==',
		summary='Dodano stronę tytułową wydania „Opera” Stanisława Sokołowskiego z 1591 roku (Polona)',
	),
	WikiEmbed(
		lang='uk',
		title='Станіслав Соколовскі',
		filename='Stanislaw Sokolowski - Opera Vol. 1 Renaissance title page with Crucifixion device (Krakow Drukarnia Lazarzowa 1591, Polona Franciscan 1591).jpg',
		caption='Титульна сторінка видання «Opera», т. 1 Станіслава Соколовського (Краків, Друкарня Лазажа, 1591)',
		anchor='== Творчість ==',
		summary='Додано титульну сторінку видання «Opera» Станіслава Соколовського 1591 року (Polona)',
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
	'''Idempotently embed Wave 139 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 139 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

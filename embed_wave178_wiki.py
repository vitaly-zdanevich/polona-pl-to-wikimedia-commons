'''Embed verified Batch 278 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 178: 2 zero-image targets — be:Лявон Мамоніч and pl:Flis (opera)),
guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave178_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave178_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


MAMONICZ_FILE = 'Stanisław Rochowicz - Funeral sermon for Hetman Jan Karol Chodkiewicz Vilnius Leon Mamonicz 1622 title page (Polona SD W.1.3263).jpg'
FLIS_FILE = 'Stanisław Moniuszko - Flis opera w jednym akcie No. 2i Dumka Zosi Warsaw Sennewald ca 1860 title page 30 MP (Polona Mus.III.127.389-2).jpg'

EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='be',
		title='Лявон Мамоніч',
		filename=MAMONICZ_FILE,
		old_block='== Творчасць ==',
		new_block=(
			'== Творчасць ==\n'
			f'[[Файл:{MAMONICZ_FILE}|thumb|Тытульны аркуш казання Станіслава Раховіча памяці гетмана Яна Караля Хадкевіча, выдадзенага ў 1622 годзе ў віленскай друкарні Лявона Мамоніча]]'
		),
		summary='Дададзены тытульны аркуш выдання 1622 года з віленскай друкарні Лявона Мамоніча (Polona / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Flis (opera)',
		filename=FLIS_FILE,
		old_block=' |grafika           = \n |opis grafiki      = ',
		new_block=(
			f' |grafika           = {FLIS_FILE}\n'
			" |opis grafiki      = Strona tytułowa wydania nutowego opery ''Flis'' (Warszawa, ok. 1860)"
		),
		summary='Dodano stronę tytułową wydania nutowego opery Flis Stanisława Moniuszki z ok. 1860 (Polona / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Idempotently embed Wave 178 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 178 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

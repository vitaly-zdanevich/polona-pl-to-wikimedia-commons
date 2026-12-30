'''Embed verified Batch 236 Polona scans strictly into verified zero-image direct-subject
Wikipedia articles (Wave 158: 2 zero-image targets — pl:Sebastian Sternacki,
de:Lazare de Baïf), guarded at runtime by `wiki_zero_image_guard`.

Saves deterministic receipts to `wave158_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time

import pywikibot

import wiki_zero_image_guard


RECEIPTS_PATH = Path('wave158_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''Specification for one strictly zero-image Wikipedia article image embed.'''

	lang: str
	title: str
	filename: str
	old_block: str
	new_block: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='pl',
		title='Sebastian Sternacki',
		filename='Fausto Sozzini edited by Walenty Smalc - Pontificios sua dogmata Rakow press title page (Rakow Sebastian Sternacki ca. 1605-1607, Polona SD XVII.2.770).jpg',
		old_block='== Życiorys ==\n',
		new_block=(
			'== Życiorys ==\n'
			"[[Plik:Fausto Sozzini edited by Walenty Smalc - Pontificios sua dogmata Rakow press title page (Rakow Sebastian Sternacki ca. 1605-1607, Polona SD XVII.2.770).jpg|thumb|Karta tytułowa druku z rakowskiej oficyny Sebastiana Sternackiego (''Pontificios sua dogmata...'' Fausta Socyna, ok. 1605–1607)]]\n"
		),
		summary='Dodano kartę tytułową druku z rakowskiej oficyny Sebastiana Sternackiego (ok. 1605–1607, Polona)',
	),
	WikiEmbed(
		lang='de',
		title='Lazare de Baïf',
		filename='Lazare de Baif - Opus de re vestimentaria et De vasculorum materiis Froben title page (Basel Hieronymus Froben 1531, Polona SD XVI.O.1270).jpg',
		old_block='== Leben und Wirken ==\n',
		new_block=(
			'== Leben und Wirken ==\n'
			"[[Datei:Lazare de Baif - Opus de re vestimentaria et De vasculorum materiis Froben title page (Basel Hieronymus Froben 1531, Polona SD XVI.O.1270).jpg|mini|Titelblatt von Lazare de Baïfs ''Opus de re vestimentaria'' (Basel, Hieronymus Froben, 1531)]]\n"
		),
		summary="Titelblatt von Lazare de Baïfs ''Opus de re vestimentaria'' (Basel 1531, Polona) ergänzt",
	),
)


def main() -> None:
	'''Idempotently embed Wave 158 zero-image targets and write deterministic receipts.'''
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
	print(f'WAVE 158 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

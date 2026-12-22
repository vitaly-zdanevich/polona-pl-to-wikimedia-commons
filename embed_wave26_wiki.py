'''Embed verified Batch 32 medieval manuscript, watercolor, and opera score into low-image English Wikipedia articles (en:The Kiss (opera), en:Chronica seu originale regum et principum Poloniae, en:Teofil Kwiatkowski).

Saves deterministic receipts to `wave26_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave26_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	anchor: str
	insert_before: bool
	filename: str
	caption: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='The Kiss (opera)',
		anchor='== Synopsis ==',
		insert_before=False,
		filename='Bedrich Smetana - Ukolebavka (Lullaby) from the opera Hubicka (The Kiss), Prague Gregr and Dattel ca. 1890 score cover (Polona Mus.III.91.733).jpg',
		caption='Title cover of \'\'Ukolébavka\'\' (Lullaby) from Bedřich Smetana\'s opera \'\'Hubička\'\' (\'\'The Kiss\'\', Prague, circa 1890)',
		summary='Add ca. 1890 Prague sheet music cover of Lullaby from Smetana The Kiss (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Chronica seu originale regum et principum Poloniae',
		anchor='The first, second, and third books',
		insert_before=True,
		filename='Wincenty Kadlubek - Chronica Polonorum with commentary by Jan Dabrowka, 1450 medieval Polish manuscript leaf (Polona Rps 12523 II).jpg',
		caption='Opening leaf of a 1450 medieval Polish manuscript of \'\'Chronica Polonorum\'\' with commentary by Jan Dąbrówka (National Library of Poland)',
		summary='Add 1450 medieval manuscript leaf of Wincenty Kadlubek Chronica Polonorum (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Teofil Kwiatkowski',
		anchor='==Life==',
		insert_before=False,
		filename='Teofil Kwiatkowski - Jewish woman of Algiers (Juife d Alger), 1841 watercolor costume study (Polona R.21623-III).jpg',
		caption='Watercolor costume study \'\'Juife d\'Alger\'\' by Teofil Kwiatkowski (1841)',
		summary='Add 1841 watercolor study Juife d Alger by Teofil Kwiatkowski (Polona.pl / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Insert verified thumbnail embeds into target Wikipedia articles sequentially.'''
	receipts: list[dict[str, Any]] = json.loads(RECEIPTS_PATH.read_text(encoding='utf-8')) if RECEIPTS_PATH.exists() else []
	done = {(r['lang'], r['title']) for r in receipts}
	sites: dict[str, Any] = {}

	for item in EMBEDS:
		key = (item.lang, item.title)
		if key in done:
			print(f'SKIP already embedded {item.lang}:{item.title}', flush=True)
			continue
		if item.lang not in sites:
			sites[item.lang] = pywikibot.Site(item.lang, 'wikipedia')
		site = sites[item.lang]
		page = pywikibot.Page(site, item.title)
		text = page.text
		if item.filename in text or item.filename.replace(' ', '_') in text:
			print(f'SKIP filename already in {item.lang}:{item.title}', flush=True)
			continue
		if item.anchor not in text:
			raise RuntimeError(f'Anchor {item.anchor!r} not found in {item.lang}:{item.title}')
		file_ns = 'Plik' if item.lang == 'pl' else 'File'
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		if item.insert_before:
			new_text = text.replace(item.anchor, f'{embed_line}\n\n{item.anchor}', 1)
		else:
			new_text = text.replace(item.anchor, f'{item.anchor}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} <- {item.filename}', flush=True)
		receipts.append({
			'lang': item.lang,
			'title': item.title,
			'file': item.filename,
			'revid': page.latest_revision_id,
		})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(2.0)

	print(f'WAVE 26 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

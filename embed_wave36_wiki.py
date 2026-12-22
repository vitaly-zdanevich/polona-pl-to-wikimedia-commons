'''Embed verified Batch 42 photography, etching, and historic Napoleonic broadside into low-image Wikipedia articles (de:Hermann Heid, de:Johann Carl August Richter, en:Berlin Decree).

Saves deterministic receipts to `wave36_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave36_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	anchor: str
	place_before: bool
	filename: str
	caption: str
	summary: str
	thumb_kw: str = 'thumb'
	file_prefix: str = 'File'


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='de',
		title='Hermann Heid',
		anchor='== Leben ==',
		place_before=False,
		filename='Hermann Heid - Panoramic view of Vienna (Wien), ca. 1870 large-format albumen photograph (Polona F.12995-IV A).jpg',
		caption='Panorama von Wien, Albuminabzug von Hermann Heid (um 1870)',
		summary='Ergänzung einer historischen Wien-Panoramafotografie von Hermann Heid (um 1870, Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Johann Carl August Richter',
		anchor='== Leben ==',
		place_before=False,
		filename='Johann Carl August Richter - Hand-colored panoramic view of Dresden across the Elbe meadows, ca. 1845 etching (Polona G.35551).jpg',
		caption='Kolorierte Panoramaansicht von Dresden, Johann Carl August Richter (um 1845)',
		summary='Ergänzung einer kolorierten Dresden-Panoramaansicht von Johann Carl August Richter (um 1845, Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Berlin Decree',
		anchor='==References==',
		place_before=True,
		filename='Napoleon I - Berlin Decree of 21 November 1806 establishing the Continental System (Contemporary bilingual Polish and French printed broadside, Polona DZS IA 3a Cim.).jpg',
		caption='Contemporary bilingual Polish–French printed broadside of Napoleon\'s Berlin Decree of 21 November 1806',
		summary='Add contemporary 1806 bilingual Polish-French broadside printing of Napoleon Berlin Decree (Polona.pl / Wikimedia Commons)',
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
		embed_line = f'[[{item.file_prefix}:{item.filename}|{item.thumb_kw}|{item.caption}]]'
		if item.place_before:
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

	print(f'WAVE 36 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

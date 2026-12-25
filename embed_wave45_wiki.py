'''Embed verified Batch 51 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Filipina Brzezińska-Szymanowska [first image on article!] (1871 floral cover of Spiew bez slow)
- pl:Filipina Brzezińska [first image on article!] (1871 floral cover of Spiew bez slow)
- en:Stefan Garczyński (1690–1756) [first image on article!] (1750 Warsaw Anatomia Rzeczypospolitey-Polskiey title page)
- de:Friedrich Wilhelm Streit (1832 Leipzig 137 MP Afrika map)
- en:Francis Planté (ca. 1890 Paris Heugel Gavotte Celebre de Gluck title page)

Saves deterministic receipts to `wave45_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave45_wiki_receipts.json')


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
		lang='en',
		title='Filipina Brzezińska-Szymanowska',
		anchor='==Works==',
		place_before=True,
		filename='Filipina Brzezinska-Szymanowska - Spiew bez slow for piano (Warsaw J. Kaufmann 1871 illustrated lithographic sheet music cover, Polona Mus.III.112.563 Cim.).jpg',
		caption='Illustrated Warsaw cover of Filipina Brzezińska-Szymanowska\'s \'\'Śpiew bez słów\'\' (Song without Words) for piano (1871)',
		summary='Add 1871 Warsaw sheet music cover of Filipina Brzezińska-Szymanowska\'s Śpiew bez słów (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Filipina Brzezińska',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Filipina Brzezinska-Szymanowska - Spiew bez slow for piano (Warsaw J. Kaufmann 1871 illustrated lithographic sheet music cover, Polona Mus.III.112.563 Cim.).jpg',
		caption='Litografowana okładka utworu fortepianowego Filipiny Brzezińskiej \'\'Śpiew bez słów\'\' (Warszawa, 1871)',
		summary='Dodanie okładki wydania z 1871 r. utworu Filipiny Brzezińskiej Śpiew bez słów (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Stefan Garczyński (1690–1756)',
		anchor='== Works ==',
		place_before=False,
		filename='Stefan Garczynski - Anatomia Rzeczypospolitey-Polskiey (Warsaw Jozef Andrzej Zaluski 1750 political treatise title page with crowned Polish eagle, Polona BJ St. Dr. 390397 I).jpg',
		caption='Title page of Stefan Garczyński\'s political treatise \'\'Anatomia Rzeczypospolitey-Polskiey\'\' (Warsaw, 1750)',
		summary='Add 1750 title page of Stefan Garczyński\'s Anatomia Rzeczypospolitey-Polskiey (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Friedrich Wilhelm Streit',
		anchor='== Werke ==',
		place_before=False,
		filename='Friedrich Wilhelm Streit - Afrika nach den neuesten vorhandenen Hulfsmitteln (Leipzig J. C. Hinrichs 1832 137 MP hand-colored map of Africa, Polona ZZK 5 297).jpg',
		caption='Karte von Afrika (\'\'Afrika nach den neuesten vorhandenen Hülfsmitteln\'\') von Friedrich Wilhelm Streit (Leipzig, 1832)',
		summary='Afrika-Karte von Friedrich Wilhelm Streit aus dem Jahr 1832 ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Francis Planté',
		anchor='== References ==',
		place_before=True,
		filename='Christoph Willibald Gluck arranged by Francis Plante - Gavotte Celebre from Iphigenie en Aulide (Paris Heugel ca. 1890 title page, Polona Mus.III.91.660).jpg',
		caption='Title page of Francis Planté\'s concert piano transcription of [[Christoph Willibald Gluck|Gluck]]\'s Gavotte from \'\'Iphigénie en Aulide\'\' (Paris: Heugel, ca. 1890)',
		summary='Add ca. 1890 Heugel edition title page of Francis Planté\'s Gluck Gavotte transcription (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 45 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

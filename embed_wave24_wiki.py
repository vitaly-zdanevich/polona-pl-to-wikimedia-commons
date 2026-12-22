'''Embed verified Batch 30 historical prints into low-image English Wikipedia articles (en:Daugavgrīva, en:Joseph Anton von Maffei, en:Johann Jakob Breitinger (philologist)).

Saves deterministic receipts to `wave24_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave24_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	heading: str
	filename: str
	caption: str
	summary: str


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='en',
		title='Daugavgrīva',
		heading='==Fortress==',
		filename='Geometrischer Grundries der Dunamunder-Schantz (Star-bastion plan of Daugavgriva Fortress near Riga), Nuremberg Riegel ca. 1702 engraving (Polona ZZK 7 185).jpg',
		caption='Engraved star-bastion plan of Daugavgrīva (Dünamünde) Fortress near Riga (Nuremberg: Riegel, circa 1702)',
		summary='Add ca. 1702 star-bastion engineering plan of Daugavgriva Fortress (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Joseph Anton von Maffei',
		heading='==Railway pioneer==',
		filename='J. A. Maffei Locomotive and Machine Works near Munich (Maffei Maschinenfabrick bei Munchen), Hildburghausen ca. 1845 steel engraving (Polona G.8898-I).jpg',
		caption='Steel engraving of J. A. Maffei\'s locomotive and machine works near Munich (circa 1845)',
		summary='Add ca. 1845 steel engraving of J. A. Maffei Machine Works near Munich (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Johann Jakob Breitinger (philologist)',
		heading='== Life ==',
		filename='Johann Christoph Sysang - Portrait of Swiss philologist and literary theorist Johann Jakob Breitinger of Zurich, pre-1750 engraving (Polona G.30578-WAF.190).jpg',
		caption='Copperplate portrait engraving of Johann Jakob Breitinger by Johann Christoph Sysang (before 1750)',
		summary='Add pre-1750 copperplate portrait engraving of Johann Jakob Breitinger by Johann Christoph Sysang (Polona.pl / Wikimedia Commons)',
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
		if item.heading not in text:
			raise RuntimeError(f'Heading {item.heading!r} not found in {item.lang}:{item.title}')
		file_ns = 'Plik' if item.lang == 'pl' else 'File'
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		new_text = text.replace(item.heading, f'{item.heading}\n{embed_line}', 1)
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

	print(f'WAVE 24 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

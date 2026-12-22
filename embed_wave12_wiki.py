'''Embed verified Batch 16 classical first editions into low-image Wikipedia articles (en:Impromptus (Schubert), en:Septet (Beethoven)).

Saves deterministic receipts to `wave12_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave12_wiki_receipts.json')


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
		title='Impromptus (Schubert)',
		heading='==Four Impromptus, D. 899 (Op. 90)==',
		filename='Franz Schubert - Impromptu No. 2 Op. 90 (D 899), ca. 1827 Vienna lifetime first edition title page (Polona Mus.III.72.698 Cim.).jpg',
		caption='Title page of the lifetime Vienna first edition of Schubert\'s Impromptu No. 2, Op. 90 (D. 899), published circa 1827',
		summary='Add 1827 lifetime first-edition title page of Schubert Impromptu No. 2, Op. 90 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Septet (Beethoven)',
		heading='==Influence==',
		filename='Ludwig van Beethoven - Grand Septuor Op. 20 for piano four hands, Vienna title page (1836, Polona Mus.II.20.749 Cim.).jpg',
		caption='Title page of an 1836 Vienna piano four-hands arrangement of Beethoven\'s Septet, Op. 20',
		summary='Add 1836 Vienna title page of a piano four-hands arrangement of Beethoven Septet Op. 20 (Polona.pl / Wikimedia Commons)',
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
		if item.filename in text:
			print(f'ALREADY PRESENT {item.lang}:{item.title}', flush=True)
			receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'already_present'})
			RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
			continue
		if item.heading not in text:
			raise RuntimeError(f'Heading {item.heading!r} not found in {item.lang}:{item.title}')
		file_ns = site.namespace(6)
		embed_line = f'[[{file_ns}:{item.filename}|thumb|{item.caption}]]'
		new_text = text.replace(item.heading, f'{item.heading}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} -> {item.filename}', flush=True)
		receipts.append({'lang': item.lang, 'title': item.title, 'file': item.filename, 'status': 'embedded'})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)
	print(f'WAVE 12 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

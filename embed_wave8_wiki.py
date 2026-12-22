'''Embed verified Batch 12 music manuscripts and lifetime first editions into zero/low-image Wikipedia articles.

Saves deterministic receipts to `wave8_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave8_wiki_receipts.json')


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
		lang='pl',
		title='Etiudy op. 10 (Chopin)',
		heading='== Etiudy ==',
		filename='Frederic Chopin - Autograph manuscript of Etude in A minor Op. 10 No. 2 (1830, Polona M-191 D-15).jpg',
		caption='Rękopis (autograf) Etiudy a-moll op. 10 nr 2 Fryderyka Chopina (1830)',
		summary='Dodano archiwalny autograf Etiudy a-moll op. 10 nr 2 Fryderyka Chopina (1830) z Wikimedia Commons',
	),
	WikiEmbed(
		lang='en',
		title='Maria Szymanowska',
		heading='==Compositions==',
		filename='Maria Szymanowska - Switezianka ballada Adama Mickiewicza, Moscow first edition title page (1830, Polona Mus.III.78.790 Cim.).jpg',
		caption="First-edition title page of Maria Szymanowska's setting of Adam Mickiewicz's ballad ''Świtezianka'' (Moscow, 1830)",
		summary='Add 1830 lifetime first-edition sheet music title page (Polona.pl / Wikimedia Commons) to Compositions section',
	),
	WikiEmbed(
		lang='uk',
		title='Марія Шимановська',
		heading='== Біографія ==',
		filename='Maria Szymanowska - Switezianka ballada Adama Mickiewicza, Moscow first edition title page (1830, Polona Mus.III.78.790 Cim.).jpg',
		caption='Титульна сторінка першого видання балади «Світязянка» Адама Міцкевича з музикою Марії Шимановської (1830)',
		summary='Додано прижиттєву титульну сторінку першого видання твору Марії Шимановської (1830) з Вікісховішча',
	),
	WikiEmbed(
		lang='uk',
		title='Генрик Венявський',
		heading='== Біографія ==',
		filename='Henryk Wieniawski - Chanson Polonaise (Spiew polski), Berlin and Poznan lifetime title page (1859, Polona Mus.III.75.631 Cim.).jpg',
		caption='Титульна сторінка прижиттєвого видання «Chanson Polonaise» («Польська пісня») Генрика Венявського (1859)',
		summary='Додано прижиттєву титульну сторінку видання Генрика Венявського (1859) з Вікісховішча',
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
	print(f'WAVE 8 WIKIPEDIA COMPLETE: {len(receipts)} articles', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 29 Old Master engravings into low-image English Wikipedia articles (en:Ludovico Caracciolo, en:Gaspard Duchange, en:Edward Rooker, en:Gilles Rousselet).

Saves deterministic receipts to `wave23_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave23_wiki_receipts.json')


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
		title='Ludovico Caracciolo',
		anchor="'''Ludovico Caracciolo'''",
		insert_before=True,
		filename='Ludovico Caracciolo after Claude Lorrain - Erminia and the Shepherds (Erminia alla Capanna), 1826 etching (Polona G.25984-I).jpg',
		caption='\'\'Erminia alla Capanna\'\' etched by Ludovico Caracciolo after Claude Lorrain (1826)',
		summary='Add 1826 etching after Claude Lorrain by Ludovico Caracciolo (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Gaspard Duchange',
		anchor='==List of works==',
		insert_before=False,
		filename='Gaspard Duchange after Peter Paul Rubens - The Birth of Marie de Medici (La Naissance de la Reine), Paris 1710 engraving (Polona G.23245-III).jpg',
		caption='Engraving of \'\'The Birth of Marie de\' Medici\'\' by Gaspard Duchange after Peter Paul Rubens (Paris, 1710)',
		summary='Add 1710 engraving after Rubens Marie de Medici cycle by Gaspard Duchange (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Edward Rooker',
		anchor='==Life and work==',
		insert_before=False,
		filename='Edward Rooker after Canaletto - A View from Somerset Gardens to London Bridge, London Robert Sayer 1 August 1750 engraving (Polona G.14564-Sz.).jpg',
		caption='\'\'A View from Somerset Gardens to London Bridge\'\' engraved by Edward Rooker after Canaletto (London, 1750)',
		summary='Add 1750 Thames panorama engraved by Edward Rooker after Canaletto (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Gilles Rousselet',
		anchor='== About ==',
		insert_before=False,
		filename='Gilles Rousselet after Nicolas Poussin - The Finding of Moses (Moise tire des eaux du Nil par la fille de Pharaon), 1677 engraving (Polona G.42336-AFG.V-6).jpg',
		caption='\'\'The Finding of Moses\'\' engraved by Gilles Rousselet after Nicolas Poussin (1677)',
		summary='Add 1677 engraving of Nicolas Poussin Finding of Moses by Gilles Rousselet (Polona.pl / Wikimedia Commons)',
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
			new_text = text.replace(item.anchor, f'{embed_line}\n{item.anchor}', 1)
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

	print(f'WAVE 23 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

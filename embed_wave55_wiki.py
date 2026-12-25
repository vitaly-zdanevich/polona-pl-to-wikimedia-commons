'''Embed verified Batch 61 Polona scans into zero/low-image direct-subject Wikipedia articles:
- de:Wilhelm Hammerschmidt (Fotograf) [first image!] (ca. 1862 49 MP albumen print of Cairo Citadel)
- en:W. & D. Downey (ca. 1880 London studio cabinet portrait of Sarah Bernhardt with parasol)
- pl:Przyjaciel Ludu (Leszno 1834–1849) (20 August 1836 Year 3 No. 8 Strasbourg Cathedral front page)
- pl:Kurier Warszawski (dziennik) (15 June 1888 Year 68 No. 164 morning edition front page with Dewajtis)

Saves deterministic receipts to `wave55_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave55_wiki_receipts.json')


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
		title='Wilhelm Hammerschmidt (Fotograf)',
		anchor='== Leben ==',
		place_before=True,
		filename='Anton Wilhelm Hammerschmidt - Cairo Citadel and Mosque of Muhammad Ali viewed from the north (ca. 1862 49 MP albumen print, Polona F.24875-AFF.IV-10).jpg',
		caption='Die [[Zitadelle von Saladin|Zitadelle von Kairo]] mit der [[Muhammad-Ali-Moschee]] von Norden gesehen, Albuminabzug von Wilhelm Hammerschmidt, um 1862',
		summary='Historischen Albuminabzug der Zitadelle von Kairo (um 1862) von Wilhelm Hammerschmidt ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='W. & D. Downey',
		anchor='==Marriages and families==',
		place_before=True,
		filename='W. and D. Downey London - Studio portrait of Sarah Bernhardt with parasol (London ca. 1880 cabinet photograph, Polona F.30240-AFF.III-63).jpg',
		caption='Studio cabinet photograph of [[Sarah Bernhardt]] with a parasol by W. & D. Downey, London, ca. 1880',
		summary='Add ca. 1880 W. & D. Downey London cabinet portrait of Sarah Bernhardt (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Przyjaciel Ludu (Leszno 1834–1849)',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Przyjaciel Ludu Year 3 No. 8 - 20 August 1836 Strasbourg Cathedral cover (Leszno Ernest Gunther 1836, Polona 443 III czasop.).jpg',
		caption='Pierwsza strona „Przyjaciela Ludu” (R. 3, nr 8, 20 sierpnia 1836) z drzeworytem [[Katedra Najświętszej Marii Panny w Strasburgu|katedry w Strasburgu]]',
		summary='Dodano pierwszą stronę tygodnika „Przyjaciel Ludu” z 20 sierpnia 1836 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='pl',
		title='Kurier Warszawski (dziennik)',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Kurjer Warszawski Year 68 No. 164 - 15 June 1888 morning edition with Dewajtis (Warsaw 1888, Polona 508 III czasop.).jpg',
		caption='Pierwsza strona porannego wydania „Kurjera Warszawskiego” z 15 czerwca 1888 roku z odcinkiem powieści \'\'[[Dewajtis]]\'\' [[Maria Rodziewiczówna|Marii Rodziewiczówny]]',
		summary='Dodano pierwszą stronę XIX-wiecznego wydania „Kurjera Warszawskiego” z 15 czerwca 1888 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 55 Wikipedia thumbnail embeds and write deterministic receipts.'''
	receipts: list[dict[str, Any]] = []
	sites: dict[str, Any] = {}
	for emb in EMBEDS:
		if emb.lang not in sites:
			sites[emb.lang] = pywikibot.Site(emb.lang, 'wikipedia')
		page = pywikibot.Page(sites[emb.lang], emb.title)
		if not page.exists():
			raise RuntimeError(f'Page does not exist: {emb.lang}:{emb.title}')
		if page.isRedirectPage():
			raise RuntimeError(f'Page is redirect: {emb.lang}:{emb.title} -> {page.getRedirectTarget().title()}')
		text = page.text
		if emb.filename in text:
			print(f'SKIP already embedded: {emb.lang}:{emb.title}', flush=True)
			receipts.append({
				'lang': emb.lang,
				'title': emb.title,
				'filename': emb.filename,
				'status': 'already_present',
			})
			continue
		if emb.anchor not in text:
			raise RuntimeError(f'Anchor not found in {emb.lang}:{emb.title}: {emb.anchor!r}')
		snippet = f'[[{emb.file_prefix}:{emb.filename}|{emb.thumb_kw}|{emb.caption}]]'
		if emb.place_before:
			new_text = text.replace(emb.anchor, f'{snippet}\n\n{emb.anchor}', 1)
		else:
			new_text = text.replace(emb.anchor, f'{emb.anchor}\n{snippet}', 1)
		page.text = new_text
		page.save(summary=emb.summary, minor=False)
		rev_id = page.latest_revision_id
		print(f'EMBEDDED {emb.lang}:{emb.title} rev={rev_id}', flush=True)
		receipts.append({
			'lang': emb.lang,
			'title': emb.title,
			'filename': emb.filename,
			'revision_id': rev_id,
			'diff_url': f'https://{emb.lang}.wikipedia.org/w/index.php?diff={rev_id}',
			'status': 'embedded',
		})
		time.sleep(2.0)
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 55 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 47 Polona scans into zero/low-image direct-subject Wikipedia articles:
- de:Wilhelm Krüger (Komponist) [first image on article!] (1888 Le cosaque Op. 123 title page)
- en:Thomas Zebrowski (1753 Vilnius Academy Specimen mathematicum title page)
- en:Alexandre Goria (ca. 1850 Schott Nocturne de soiree Op. 34 title page)
- en:Alexandre Artôt (ca. 1880 Schott Souvenir de Bellini title page)
- pl:Adolf Rzepko (ca. 1880 Portefeuille des jeunes pianistes Op. 12 No. 10 title page)
- en:The Two Widows (1893 Berlin Bote & Bock Art Nouveau chromolithographic vocal score cover)

Saves deterministic receipts to `wave41_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave41_wiki_receipts.json')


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
		title='Wilhelm Krüger (Komponist)',
		anchor='== Werke ==',
		place_before=False,
		filename='Wilhelm Kruger after Stanislaw Moniuszko - Le cosaque melodie de Moniuszko Op. 123 (Warsaw Gebethner and Wolff 1888 Album du Pianiste title page, Polona Mus.III.154.194).jpg',
		caption='Titelblatt von Wilhelm Krügers \'\'Le cosaque: mélodie de Moniuszko\'\', Op. 123 (Warschau, 1888)',
		summary='Titelblatt einer 1888 erschienenen Ausgabe von Wilhelm Krügers Op. 123 ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Thomas Zebrowski',
		anchor='==References==',
		place_before=True,
		filename='Tomasz Zebrowski - Specimen mathematicum ex arithmetica geometria trigonometria et algebra (Vilnius Academy 1753 mathematics thesis title page, Polona SD XVIII.2.181).jpg',
		caption='Title page of the 1753 Vilnius University mathematical examination thesis \'\'Specimen mathematicum\'\', presided over by Thomas Zebrowski',
		summary='Add 1753 Vilnius Academy Specimen mathematicum title page presided over by Thomas Zebrowski (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Alexandre Goria',
		anchor='==Music==',
		place_before=False,
		filename='Alexandre Goria after Gaetano Donizetti - Nocturne de soiree sur Una Furtiva Lagrima Op. 34 (Mainz B. Schott ca. 1850 lithographic title page, Polona Mus.III.75.323).jpg',
		caption='Title page of Alexandre Goria\'s \'\'Nocturne de soirée sur Una Furtiva Lagrima\'\', Op. 34 (Mainz, ca. 1850)',
		summary='Add ca. 1850 Schott edition title page of Alexandre Goria Op. 34 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Alexandre Artôt',
		anchor='==Compositions==',
		place_before=False,
		filename='Alexandre Artot after Vincenzo Bellini - Souvenir de Bellini Fantaisie brillante for violin and piano (Mainz B. Schott ca. 1880 title page, Polona Mus.III.116.411).jpg',
		caption='Title page of Alexandre Artôt\'s \'\'Souvenir de Bellini\'\' for violin and piano (Mainz: B. Schott\'s Söhne, ca. 1880)',
		summary='Add Schott edition title page of Alexandre Artôt\'s Souvenir de Bellini (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Adolf Rzepko',
		anchor='== Twórczość ==',
		place_before=False,
		filename='Adolf Rzepko after Stanislaw Moniuszko - Portefeuille des jeunes pianistes Op. 12 No. 10 Jawnuta (Warsaw Gebethner and Wolff ca. 1880 title page, Polona Mus.III.118.708-10).jpg',
		caption='Strona tytułowa transkrypcji fortepianowej Adolfa Rzepki \'\'Portefeuille des jeunes pianistes\'\', Op. 12 nr 10 (\'\'Jawnuta\'\' St. Moniuszki, ok. 1880)',
		summary='Dodanie strony tytułowej wydania Gebethnera i Wolffa utworu Adolfa Rzepki Op. 12 nr 10 (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='The Two Widows',
		anchor='==Performance history==',
		place_before=False,
		filename='Bedrich Smetana - Zwei Wittwen (Dve vdovy - The Two Widows) comic opera (Berlin Ed. Bote and G. Bock 1893 chromolithographic vocal score cover, Polona Mus.III.106.900).jpg',
		caption='Cover of the 1893 Berlin vocal score (\'\'Zwei Wittwen / Dvě vdovy\'\', Ed. Bote & G. Bock)',
		summary='Add 1893 Berlin vocal score cover of Smetana\'s The Two Widows (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 41 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()

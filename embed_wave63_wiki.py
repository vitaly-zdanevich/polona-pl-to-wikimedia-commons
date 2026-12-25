'''Embed verified Batch 69 Polona scans into zero/low-image direct-subject Wikipedia articles:
- pl:Jan z Dąbrówki [first image!] (1456 80 MP illuminated manuscript folio of Wincenty Kadłubek's Chronica Polonorum with Jan z Dąbrówki's commentary)
- pl:Adolf Sonnenfeld (ca. 1870 Warsaw title page of Musette sur une mélodie du XVIIe siècle)
- de:Albert Löschhorn (1895 Warsaw edition score page of Es blinkt der Thau Op. 117 No. 2)
- de:Der Zigeunerbaron (ca. 1886-1890 St. Petersburg cover of Der Zigeunerbaron Potpourri No. 2)

Saves deterministic receipts to `wave63_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave63_wiki_receipts.json')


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
		lang='pl',
		title='Jan z Dąbrówki',
		anchor='== Twórczość ==',
		place_before=False,
		filename='Wincenty Kadlubek and Jan z Dabrowki - Chronica Polonorum 1456 illuminated manuscript leaf (Poland 1456 80 MP folio with blue-and-red initial O, Polona Rps 3376 II).jpg',
		caption='Karta z iluminowanego rękopisu \'\'Kroniki polskiej\'\' Wincentego Kadłubka z komentarzem Jana z Dąbrówki (1456, Biblioteka Narodowa)',
		summary='Dodano kartę z rękopisu Kroniki polskiej Wincentego Kadłubka z komentarzem Jana z Dąbrówki z 1456 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='pl',
		title='Adolf Sonnenfeld',
		anchor='== Wybrane utwory ==',
		place_before=False,
		filename='Adolf Gustaw Sonnenfeld after Jacques Offenbach - Musette sur une melodie du XVIIe siecle (Warsaw Julien Muller ca. 1870 title page, Polona Mus.III.97.104).jpg',
		caption='Strona tytułowa transkrypcji fortepianowej \'\'Musette sur une mélodie du XVIIe siècle\'\' Adolfa Gustawa Sonnenfelda (Warszawa, ok. 1870)',
		summary='Dodano stronę tytułową wydania nutowego utworu Adolfa Gustawa Sonnenfelda (ok. 1870) (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Albert Löschhorn',
		anchor='== Literatur ==',
		place_before=True,
		filename='Albert Loschhorn after Anton Rubinstein - Es blinkt der Thau Op. 117 No. 2 (Warsaw Gebethner and Wolff 1895 score page, Polona Mus.III.81.330).jpg',
		caption='Notenausgabe von Albert Löschhorns Klavierbearbeitung \'\'Es blinkt der Thau\'\' (op. 117 Nr. 2) nach Anton Rubinstein (Warschau: Gebethner & Wolff, 1895)',
		summary='Notenausgabe einer Klavierbearbeitung von Albert Löschhorn (1895) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Der Zigeunerbaron',
		anchor='== Musikalische Nummern ==',
		place_before=False,
		filename='Johann Strauss II - Der Zigeunerbaron Potpourri No. 2 for solo piano (Saint Petersburg A. Buttner late 1880s cover, Polona Mus.III.64.076).jpg',
		caption='Titelblatt einer zeitgenössischen Klavierausgabe eines Potpourris aus Johann Strauss’ Operette \'\'Der Zigeunerbaron\'\' (Sankt Petersburg: A. Büttner, späte 1880er Jahre)',
		summary='Titelblatt einer historischen Klavierausgabe aus Der Zigeunerbaron ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 63 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 63 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

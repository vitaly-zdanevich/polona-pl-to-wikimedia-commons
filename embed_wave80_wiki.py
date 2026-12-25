'''Embed verified Batch 86 Polona scans (and two verified higher-resolution existing Commons
Polona scans skipped during deduplication) into zero/low-image direct-subject Wikipedia articles:
- en:De vita libri tres [first image!] (1498 Basel Johannes Amerbach incunabulum title page of Marsilio Ficino's De triplici vita)
- fr:Martin Kromer [first image!] (1589 Cologne 50.9 MP Arnold Mylius folio title page of Polonia)
- fr:Observatoire du Vésuve [first image!] (ca. 1871 Giorgio Sommer albumen photograph Vesuvio dall'Osservatorio)
- fr:Souvenir de Paganini [first image!] (existing Commons 1881 Warsaw Echo Muzyczne first posthumous publication of Chopin's Souvenir de Paganini)
- en:Marcin Kromer (1589 Cologne 50.9 MP folio title page of Polonia)
- en:Szymon Starowolski (1636 Kraków Franciszek Cezary title page of Stacye żołnierskie)
- de:Szymon Starowolski (1636 Kraków Franciszek Cezary title page of Stacye żołnierskie)
- en:John Walsh (printer) (1735 London John Walsh engraved title page of The British Musical Miscellany Vol. IV)
- pl:Kajetan Kielisiński (1836 34.3 MP six Polish genre figure etchings)
- de:Vesuv-Observatorium (ca. 1871 Giorgio Sommer albumen photograph Vesuvio dall'Osservatorio)
- de:Friedrich Christoph Dietrich (existing Commons 89.2 MP 1829 hand-colored aquatint Widok zewnętrzny)

Saves deterministic receipts to `wave80_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave80_wiki_receipts.json')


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
		title='De vita libri tres',
		anchor='{{italic title}}',
		place_before=False,
		filename='Marsilio Ficino - De triplici vita De vita libri tres incunabulum (Basel Johannes Amerbach 1498 title page, Polona BJ St. Dr. Inc. 213).jpg',
		caption='Title page of the 1498 Basel incunabulum edition of Marsilio Ficino\'s \'\'De triplici vita\'\' (\'\'De vita libri tres\'\'), printed by Johannes Amerbach',
		summary='Add 1498 Basel incunabulum title page of Marsilio Ficino\'s De triplici vita (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Martin Kromer',
		anchor='== Biographie ==',
		place_before=False,
		filename='Marcin Kromer - Polonia sive De origine et rebus gestis Polonorum libri XXX 51 MP royal folio (Cologne Arnold Mylius 1589 title page, Polona 11 III Cim).jpg',
		caption='Page de titre de l\'édition définitive de \'\'Polonia: sive De origine et rebus gestis Polonorum\'\' de Martin Kromer (Cologne, Arnold Mylius, 1589)',
		summary='Ajout de la page de titre de Polonia (Cologne, 1589) de Martin Kromer (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='fr',
		title='Observatoire du Vésuve',
		anchor='== Histoire ==',
		place_before=False,
		filename='Giorgio Sommer - Vesuvio dall Osservatorio Mount Vesuvius from the Vesuvius Observatory albumen print (Naples ca. 1871, Polona F.73766-G).jpg',
		caption='Le Vésuve vu depuis l\'observatoire du Vésuve, photographie sur papier albuminé de [[Giorgio Sommer]] (vers 1871)',
		summary='Ajout d\'une photographie historique de l\'observatoire du Vésuve par Giorgio Sommer (vers 1871, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='fr',
		title='Souvenir de Paganini',
		anchor='{{Titre en italique}}',
		place_before=False,
		filename='Frederic Chopin - Souvenir de Paganini (Warsaw Echo Muzyczne 1881 first posthumous publication opening score page, Polona Mus.III.127.186-5 Cim.).jpg',
		caption='Première page de l\'édition posthume originale du \'\'Souvenir de Paganini\'\' de Frédéric Chopin (\'\'Echo Muzyczne\'\', Varsovie, 1881)',
		summary='Ajout de la première édition posthume du Souvenir de Paganini de Chopin (Varsovie, 1881, Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Marcin Kromer',
		anchor='==Works==',
		place_before=False,
		filename='Marcin Kromer - Polonia sive De origine et rebus gestis Polonorum libri XXX 51 MP royal folio (Cologne Arnold Mylius 1589 title page, Polona 11 III Cim).jpg',
		caption='Title page of the 1589 Cologne folio edition of Marcin Kromer\'s \'\'Polonia: sive De origine et rebus gestis Polonorum\'\', printed by Arnold Mylius',
		summary='Add 1589 Cologne folio title page of Marcin Kromer\'s Polonia (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='en',
		title='Szymon Starowolski',
		anchor='==Works==',
		place_before=False,
		filename='Szymon Starowolski - Stacye zolnierskie abo w wyciaganiu ich z dobr koscielnych potrzebne przestrogi (Krakow Franciszek Cezary 1636 title page, Polona 4cba401f).jpg',
		caption='Title page of Szymon Starowolski\'s \'\'Stacye żołnierskie\'\' (Kraków, Franciszek Cezary, 1636)',
		summary='Add 1636 Kraków title page of Szymon Starowolski\'s Stacye żołnierskie (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Szymon Starowolski',
		anchor='== Leben ==',
		place_before=False,
		filename='Szymon Starowolski - Stacye zolnierskie abo w wyciaganiu ich z dobr koscielnych potrzebne przestrogi (Krakow Franciszek Cezary 1636 title page, Polona 4cba401f).jpg',
		caption='Titelseite von Szymon Starowolskis \'\'Stacye żołnierskie\'\' (Krakau, Franciszek Cezary, 1636)',
		summary='Titelseite von Szymon Starowolskis Stacye żołnierskie (Krakau 1636) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='John Walsh (printer)',
		anchor='==John Walsh the elder==',
		place_before=False,
		filename='John Walsh - The British Musical Miscellany or the Delightful Grove Vol. IV engraved music collection (London 1735 title page, Polona Mus.I.227-IV).jpg',
		caption='Copperplate-engraved title page of \'\'The British Musical Miscellany; or, the Delightful Grove\'\' (Vol. IV), published by John Walsh in London in 1735',
		summary='Add 1735 John Walsh engraved title page of The British Musical Miscellany Vol. IV (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='pl',
		title='Kajetan Kielisiński',
		anchor='== Życiorys ==',
		place_before=False,
		filename='Kajetan Wincenty Kielisinski - Six Polish genre figure etchings with bagpiper Jewish merchants beggar and rat-catcher (1836 34 MP, Polona G.11388-I).jpg',
		caption='Akwaforta Kajetana Wincentego Kielisińskiego z sześcioma kompozycjami rodzajowymi (1836, Biblioteka Narodowa)',
		summary='Dodanie akwaforty Kajetana Wincentego Kielisińskiego z 1836 roku (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Vesuv-Observatorium',
		anchor='== Geschichte ==',
		place_before=False,
		filename='Giorgio Sommer - Vesuvio dall Osservatorio Mount Vesuvius from the Vesuvius Observatory albumen print (Naples ca. 1871, Polona F.73766-G).jpg',
		caption='Das Vesuv-Observatorium mit dem rauchenden Vesuv, Albuminabzug von [[Giorgio Sommer]] (um 1871)',
		summary='Historische Aufnahme des Vesuv-Observatoriums von Giorgio Sommer (um 1871) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Friedrich Christoph Dietrich',
		anchor='== Leben ==',
		place_before=False,
		filename="Widok zewnetrzny - Vue de l'exterieur 1829 (17872121).jpg",
		caption='Kolorierte Aquatinta \'\'Widok zewnętrzny – Vue de l\'extérieur\'\' von Friedrich Christoph Dietrich nach Jan Feliks Piwarski (Warschau, 1829)',
		summary='Kolorierte Aquatinta von Friedrich Christoph Dietrich (1829) aus Wikimedia Commons ergänzt',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 80 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 80 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

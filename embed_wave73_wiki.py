'''Embed verified Batch 79 Polona scans into zero/low-image direct-subject Wikipedia articles:
- de:Pietro d’Argellata [first image!] (1497-1498 Venice incunabulum title page of Chirurgia)
- fr:Pietro d'Argelata [first image!] (1497-1498 Venice incunabulum title page of Chirurgia)
- pl:Joachim Bielski [first image!] (1597 Kraków 31.1 MP full woodcut title page of Kronika polska)
- en:Matthew Peter King [first image!] (ca. 1795 London first edition of The Sound of the Harps)
- en:Élie Vinet [first image!] (1581 Cologne title page of Sacrobosco Sphaera emendata with Vinet scholia)
- de:Élie Vinet (1581 Cologne title page of Sacrobosco Sphaera emendata with Vinet scholia)
- de:Johann von Glogau (1514 Kraków woodcut title page of Introductorium astronomie in ephemerides)
- pl:Stanisław Zaborowski (1529 Kraków title page of De celibatu christianorum)
- de:Martin Cromer (1566 Cologne title page of Martini Cromeri Sermones Tres Synodici)
- en:Theodore Henry Adolphus Fielding (1825 London hand-colored aquatint of Bodiam Castle from British Castles)
- be:Гарадзенскі сойм (1793) (6 May 1793 Grodno Royal Universal summoning the extraordinary Grodno Sejm)

Saves deterministic receipts to `wave73_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave73_wiki_receipts.json')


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
		title='Pietro d’Argellata',
		anchor='== Drucke ==',
		place_before=False,
		filename='Petrus de Argelata Pietro d Argellata - Chirurgia (Venice Bonetus Locatellus Octavianus Scotus 1497-1498 incunabulum title page, Polona 136382491).jpg',
		caption='Titelblatt der Venezianer Inkunabelausgabe von Pietro d’Argellatas \'\'Chirurgia\'\' (Bonetus Locatellus für Octavianus Scotus, 1497/1498)',
		summary='Titelblatt der Venezianer Inkunabelausgabe von Pietro d’Argellatas Chirurgia (1497/1498) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Pietro d\'Argelata',
		anchor='== Biographie ==',
		place_before=False,
		filename='Petrus de Argelata Pietro d Argellata - Chirurgia (Venice Bonetus Locatellus Octavianus Scotus 1497-1498 incunabulum title page, Polona 136382491).jpg',
		caption='Page de titre de l\'édition incunable vénitienne de la \'\'Chirurgia\'\' de Pietro d\'Argelata (Bonetus Locatellus pour Octavianus Scotus, 1497-1498)',
		summary='Ajout de la page de titre de l\'édition incunable vénitienne de la Chirurgia de Pietro d\'Argelata (1497-1498, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='pl',
		title='Joachim Bielski',
		anchor='== Twórczość literacka ==',
		place_before=False,
		filename='Marcin Bielski and Joachim Bielski - Kronika polska full Renaissance woodcut title page (Krakow Jakub Siebeneicher 1597, Polona 75003715).jpg',
		caption='Strona tytułowa \'\'Kroniki polskiej\'\' Marcina Bielskiego wydanej i uzupełnionej przez Joachima Bielskiego (Kraków, drukarnia Jakuba Siebeneichera, 1597)',
		summary='Dodano stronę tytułową Kroniki polskiej wydanej przez Joachima Bielskiego w 1597 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Matthew Peter King',
		anchor='==Compositions==',
		place_before=False,
		filename='Matthew Peter King and Peter Pindar - The Sound of the Harps engraved vocal and harp score (London R. Birchall ca. 1795, Polona Mus.III.127.090).jpg',
		caption='First-edition score of Matthew Peter King\'s \'\'The Sound of the Harps\'\' (words by Peter Pindar; London: R. Birchall, ca. 1795)',
		summary='Add ca. 1795 London engraved score of Matthew Peter King\'s The Sound of the Harps (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Élie Vinet',
		anchor='==Works==',
		place_before=False,
		filename='Johannes de Sacrobosco and Elie Vinet - Sphaera emendata with armillary sphere woodcut (Cologne Maternus Cholinus 1581 title page, Polona SD XVI.O.876).jpg',
		caption='Title page of the 1581 Cologne edition of Johannes de Sacrobosco\'s \'\'Sphaera emendata\'\' with scholia by Élie Vinet',
		summary='Add 1581 Cologne title page of Sacrobosco\'s Sphaera emendata with scholia by Élie Vinet (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Élie Vinet',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Johannes de Sacrobosco and Elie Vinet - Sphaera emendata with armillary sphere woodcut (Cologne Maternus Cholinus 1581 title page, Polona SD XVI.O.876).jpg',
		caption='Titelblatt der Kölner Ausgabe von Johannes de Sacroboscos \'\'Sphaera emendata\'\' mit Scholien von Élie Vinet (1581)',
		summary='Titelblatt der Kölner Sphaera-Ausgabe mit Scholien von Élie Vinet (1581) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Johann von Glogau',
		anchor='== Werke ==',
		place_before=False,
		filename='Jan z Glogowa - Introductorium astronomie in ephemerides with Poland Lithuania Krakow coats of arms woodcut (Krakow Ungler Lern 1514 title page, Polona 41754710).jpg',
		caption='Titelblatt von Johann von Glogaus \'\'Introductorium astronomie in ephemerides\'\' (Krakau, 1514)',
		summary='Titelblatt von Johann von Glogaus Introductorium astronomie in ephemerides (Krakau, 1514) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Stanisław Zaborowski',
		anchor='=== Dzieła ===',
		place_before=False,
		filename='Stanislaw Zaborowski - De celibatu christianorum et presertim sacerdotum (Krakow Florian Ungler 31 July 1529 title page, Polona SD XVI.O.187).jpg',
		caption='Strona tytułowa traktatu Stanisława Zaborowskiego \'\'De celibatu christianorum\'\' (Kraków, Florian Ungler, 1529)',
		summary='Dodano stronę tytułową traktatu Stanisława Zaborowskiego De celibatu christianorum z 1529 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Martin Cromer',
		anchor='== Schriften ==',
		place_before=False,
		filename='Marcin Kromer - Martini Cromeri Sermones Tres Synodici (Cologne Maternus Cholinus 1566 title page, Polona BJ St. Dr. Cim. 579).jpg',
		caption='Titelblatt von Martin Cromers \'\'Sermones Tres Synodici\'\' (Köln, Maternus Cholinus, 1566)',
		summary='Titelblatt von Martin Cromers Sermones Tres Synodici (Köln, 1566) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Theodore Henry Adolphus Fielding',
		anchor='==Works==',
		place_before=False,
		filename='Theodore Henry Adolphus Fielding - Bodiam Castle hand-colored aquatint from British Castles (London Howlett and Brimmer 1825, Polona 66848423).jpg',
		caption='Hand-colored aquatint of [[Bodiam Castle]] by Theodore Henry Adolphus Fielding from \'\'British Castles\'\' (London: Howlett & Brimmer, 1825)',
		summary='Add 1825 hand-colored aquatint of Bodiam Castle by Theodore Henry Adolphus Fielding (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='be',
		title='Гарадзенскі сойм (1793)',
		anchor='== Гродна падчас сойма ==',
		place_before=False,
		filename='King Stanislaw August Poniatowski - Royal universal summoning the extraordinary Grodno Sejm (Grodno 6 May 1793, Polona SD XVIII.4.1757).jpg',
		caption='Універсал караля Станіслава Аўгуста Панятоўскага ад 6 мая 1793 года аб скліканні надзвычайнага Гарадзенскага сойма',
		summary='Дададзены арыгінальны каралеўскі ўніверсал ад 6 мая 1793 года аб скліканні Гарадзенскага сойма (Polona.pl / Wikimedia Commons)',
		file_prefix='Файл',
	),
)


def main() -> None:
	'''Apply Wave 73 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 73 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

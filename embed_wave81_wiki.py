'''Embed verified Batch 87 Polona scans into zero/low-image direct-subject Wikipedia articles:
- fr:Joachim de Watt [first image!] (May 1518 Vienna 38 MP Pomponius Mela edited by Joachim Vadian)
- de:Reinhard Lorich [first image!] (1598 Frankfurt Aphthonius Progymnasmata with Reinhard Lorich scholia)
- en:Aphthonius of Antioch [first image!] (1598 Frankfurt Aphthonius Progymnasmata title page)
- de:Aphthonios [first image!] (1598 Frankfurt Aphthonius Progymnasmata title page)
- fr:Aphthonios [first image!] (1598 Frankfurt Aphthonius Progymnasmata title page)
- de:Klaviersonate Nr. 15 (Beethoven) [first image!] (ca. 1860 Franz Liszt edition of Beethoven Op. 28)
- en:Joachim Vadian (May 1518 Vienna 38 MP Pomponius Mela edited by Joachim Vadian)
- fr:Pomponius Mela (May 1518 Vienna 38 MP De situ orbis edited by Joachim Vadian)
- en:Pierre-Charles Canot (ante 1777 72 MP maritime engraving Vue des Environs de Flessingue after Pillement)
- en:Études (Chopin) (1833 Leipzig Fr. Kistner first German edition of Op. 10 dedicated to Franz Liszt)
- fr:Études de Chopin (1833 Leipzig Fr. Kistner first German edition of Op. 10 dedicated to Franz Liszt)
- pl:Etiudy op. 10 (Chopin) (1833 Leipzig Fr. Kistner first German edition of Op. 10 dedicated to Franz Liszt)
- en:Karl Klindworth (ca. 1870 Moscow P. Jurgenson edition of Chopin edited by Karl Klindworth)
- fr:Karl Klindworth (ca. 1870 Moscow P. Jurgenson edition of Chopin edited by Karl Klindworth)

Saves deterministic receipts to `wave81_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave81_wiki_receipts.json')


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
		lang='fr',
		title='Joachim de Watt',
		anchor='== Biographie ==',
		place_before=False,
		filename='Pomponius Mela edited by Joachim Vadian - Libri de situ orbis tres Renaissance woodcut border (Vienna Johann Singriener May 1518 38 MP title page, Polona SD XVI.F.383).jpg',
		caption='Page de titre du \'\'De situ orbis\'\' de Pomponius Mela commenté par Joachim Vadian (Vienne, Johann Singriener, mai 1518)',
		summary='Ajout de la page de titre du Pomponius Mela commenté par Joachim Vadian (Vienne, 1518, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Reinhard Lorich',
		anchor='== Leben ==',
		place_before=False,
		filename='Aphthonius of Antioch with scholia by Reinhard Lorich - Progymnasmata translated by Rudolf Agricola (Frankfurt Egenolff Heirs 1598 title page, Polona BJ Bien. A. VII. 18).jpg',
		caption='Titelseite der \'\'Progymnasmata\'\' des Aphthonios mit Scholien von Reinhard Lorich (Frankfurt am Main, 1598)',
		summary='Titelseite der Progymnasmata des Aphthonios mit Scholien von Reinhard Lorich (Frankfurt 1598) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Aphthonius of Antioch',
		anchor='==Life==',
		place_before=False,
		filename='Aphthonius of Antioch with scholia by Reinhard Lorich - Progymnasmata translated by Rudolf Agricola (Frankfurt Egenolff Heirs 1598 title page, Polona BJ Bien. A. VII. 18).jpg',
		caption='Title page of the 1598 Frankfurt edition of Aphthonius\'s \'\'Progymnasmata\'\', translated by Rudolf Agricola with scholia by Reinhard Lorich',
		summary='Add 1598 Frankfurt title page of Aphthonius Progymnasmata (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Aphthonios',
		anchor='\'\'\'Aphthonios von Antiochia\'\'\'',
		place_before=True,
		filename='Aphthonius of Antioch with scholia by Reinhard Lorich - Progymnasmata translated by Rudolf Agricola (Frankfurt Egenolff Heirs 1598 title page, Polona BJ Bien. A. VII. 18).jpg',
		caption='Titelseite der lateinischen Ausgabe der \'\'Progymnasmata\'\' des Aphthonios mit Scholien von Reinhard Lorich (Frankfurt am Main, 1598)',
		summary='Titelseite der Progymnasmata des Aphthonios (Frankfurt 1598) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Aphthonios',
		anchor='== Ouvrage ==',
		place_before=False,
		filename='Aphthonius of Antioch with scholia by Reinhard Lorich - Progymnasmata translated by Rudolf Agricola (Frankfurt Egenolff Heirs 1598 title page, Polona BJ Bien. A. VII. 18).jpg',
		caption='Page de titre des \'\'Progymnasmata\'\' d\'Aphthonios traduits en latin par Rudolf Agricola avec scolies de Reinhard Lorich (Francfort, 1598)',
		summary='Ajout de la page de titre des Progymnasmata d\'Aphthonios (Francfort, 1598, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Klaviersonate Nr. 15 (Beethoven)',
		anchor='== Aufbau ==',
		place_before=False,
		filename='Ludwig van Beethoven revised by Franz Liszt - Piano Sonata No. 15 Pastorale Op. 28 complete edition (Wolfenbuttel L. Holle ca. 1860 title page, Polona Mus.III.146.408).jpg',
		caption='Titelseite der von [[Franz Liszt]] revidierten Ausgabe von Beethovens Klaviersonate op. 28 (\'\'Pastorale\'\'), Wolfenbüttel um 1860',
		summary='Titelseite der von Franz Liszt revidierten Ausgabe von Beethovens Klaviersonate op. 28 ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Joachim Vadian',
		anchor='==Selected works==',
		place_before=False,
		filename='Pomponius Mela edited by Joachim Vadian - Libri de situ orbis tres Renaissance woodcut border (Vienna Johann Singriener May 1518 38 MP title page, Polona SD XVI.F.383).jpg',
		caption='Title page of Joachim Vadian\'s 1518 Vienna commentary on Pomponius Mela\'s \'\'De situ orbis\'\' (printed by Johann Singriener)',
		summary='Add May 1518 Vienna title page of Joachim Vadian\'s Pomponius Mela commentary (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Pomponius Mela',
		anchor='== Biographie ==',
		place_before=False,
		filename='Pomponius Mela edited by Joachim Vadian - Libri de situ orbis tres Renaissance woodcut border (Vienna Johann Singriener May 1518 38 MP title page, Polona SD XVI.F.383).jpg',
		caption='Page de titre de l\'édition viennoise du \'\'De situ orbis\'\' de Pomponius Mela commentée par [[Joachim de Watt|Joachim Vadian]] (mai 1518)',
		summary='Ajout de la page de titre de l\'édition de 1518 du De situ orbis de Pomponius Mela (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Pierre-Charles Canot',
		anchor='==Works==',
		place_before=False,
		filename='Pierre-Charles Canot after Jean-Baptiste Pillement - Vue des Environs de Flessingue maritime engraving (ante 1777 72 MP, Polona G.5099-II).jpg',
		caption='\'\'Vue des Environs de Flessingue\'\', maritime engraving by Pierre-Charles Canot after [[Jean-Baptiste Pillement]]',
		summary='Add maritime engraving Vue des Environs de Flessingue by Pierre-Charles Canot after Jean-Baptiste Pillement (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='en',
		title='Études (Chopin)',
		anchor='===Op. 10===',
		place_before=False,
		filename='Frederic Chopin - Douze grandes etudes pour le pianoforte Op. 10 Liv. 1 dedicated to Franz Liszt first German edition (Leipzig Fr. Kistner 1833 title page, Polona Mus.III.94.365).jpg',
		caption='Title page of the 1833 first German edition of Chopin\'s \'\'Douze grandes études\'\', Op. 10 (Leipzig, Fr. Kistner), dedicated "à son ami F. Liszt"',
		summary='Add 1833 Leipzig first German edition title page of Chopin Études Op. 10 dedicated to Franz Liszt (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Études de Chopin',
		anchor='== Opus 10 ==',
		place_before=False,
		filename='Frederic Chopin - Douze grandes etudes pour le pianoforte Op. 10 Liv. 1 dedicated to Franz Liszt first German edition (Leipzig Fr. Kistner 1833 title page, Polona Mus.III.94.365).jpg',
		caption='Page de titre de la première édition allemande des \'\'Douze grandes études\'\' op. 10 de Chopin dédiées « à son ami F. Liszt » (Leipzig, Fr. Kistner, 1833)',
		summary='Ajout de la page de titre de la première édition allemande des Études op. 10 de Chopin (1833, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='pl',
		title='Etiudy op. 10 (Chopin)',
		anchor='\'\'\'Etiudy op. 10\'\'\'',
		place_before=True,
		filename='Frederic Chopin - Douze grandes etudes pour le pianoforte Op. 10 Liv. 1 dedicated to Franz Liszt first German edition (Leipzig Fr. Kistner 1833 title page, Polona Mus.III.94.365).jpg',
		caption='Strona tytułowa pierwszego niemieckiego wydania \'\'Etiud\'\' op. 10 Chopina z dedykacją dla Ferenca Liszta (Lipsk, Fr. Kistner, 1833)',
		summary='Dodanie strony tytułowej pierwszego niemieckiego wydania Etiud op. 10 Chopina z 1833 r. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Karl Klindworth',
		anchor='==Works==',
		place_before=False,
		filename='Frederic Chopin edited by Karl Klindworth - Oeuvres de Fr. Chopin Tome III architectural title page (Moscow P. Jurgenson ca. 1870, Polona Mus.II.28.644-3).jpg',
		caption='Title page of Karl Klindworth\'s critical edition of Chopin\'s works (\'\'Oeuvres de Fr. Chopin\'\', Vol. III, Moscow, P. Jurgenson, ca. 1870)',
		summary='Add ca. 1870 Moscow P. Jurgenson title page of Karl Klindworth\'s edition of Chopin (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Karl Klindworth',
		anchor='== Bibliographie ==',
		place_before=True,
		filename='Frederic Chopin edited by Karl Klindworth - Oeuvres de Fr. Chopin Tome III architectural title page (Moscow P. Jurgenson ca. 1870, Polona Mus.II.28.644-3).jpg',
		caption='Page de titre des \'\'Œuvres de Fr. Chopin\'\' (tome III) dans l\'édition critique de Karl Klindworth (Moscou, P. Jurgenson, vers 1870)',
		summary='Ajout de la page de titre de l\'édition critique de Chopin par Karl Klindworth (Moscou, vers 1870, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
)


def main() -> None:
	'''Apply Wave 81 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 81 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

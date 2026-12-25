'''Embed verified Batch 94 Polona scans into zero/low-image direct-subject Wikipedia articles:
- de:Joachim Périon [first image!] (1553 Basel Oporinus Aristotle De Animo trans. Joachim Périon)
- fr:Joachim Périon [first image!] (1553 Basel Oporinus Aristotle De Animo trans. Joachim Périon)
- en:On Interpretation [first image!] (ca. 1497-1500 Leipzig 42 MP Aristotle De interpretatione incunabulum)
- fr:De l'interprétation [first image!] (ca. 1497-1500 Leipzig 42 MP Aristotle De interpretatione incunabulum)
- de:Paradoxa Stoicorum [first image!] (1512 Vienna Wietor & Singriener Cicero Paradoxa Stoicorum)
- en:Peltro William Tomkins (1 January 1802 148 MP The Birth of the Thames after Maria Cosway)
- en:Friedrich August Kummer (ca. 1860 32 MP Airs célèbres pour violoncelle et piano Op. 142 No. 11)
- de:Friedrich August Kummer der Jüngere (ca. 1860 32 MP Airs célèbres Op. 142 No. 11)
- fr:Friedrich August Kummer (ca. 1860 32 MP Airs célèbres Op. 142 No. 11)
- fr:Carl Reinecke (ca. 1880 Leipzig Breitkopf & Härtel Mozart K. 238 cadenza Op. 87 No. 33)
- en:Piano Concerto No. 6 (Mozart) (ca. 1880 Carl Reinecke third-movement cadenza Op. 87 No. 33 for K. 238)
- en:Myrthen (ca. 1860 Leipzig Fr. Kistner Franz Liszt Liebeslied/Widmung S. 566 after Schumann Op. 25 No. 1)
- pl:Nagrobek Kazimierza III Wielkiego (ca. 1880 101 MP Ignacy Krieger photograph of the Tomb of Casimir III)

Saves deterministic receipts to `wave88_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave88_wiki_receipts.json')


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
		title='Joachim Périon',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Aristotle translated by Joachim Perion - Aristotelis De Animo Libri Tres with Observationes (Basel Johann Oporinus 1553 title page, Polona BJ Bien. G. II. 13b).jpg',
		caption='Titelseite von Périons lateinischer Übersetzung und Kommentierung von [[Aristoteles]]\' \'\'De Animo\'\' (Basel, [[Johannes Oporinus]], 1553)',
		summary='Titelseite von Joachim Périons Aristoteles-Übersetzung De Animo (Basel 1553) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Joachim Périon',
		anchor='=== Traductions d\'Aristote ===',
		place_before=False,
		filename='Aristotle translated by Joachim Perion - Aristotelis De Animo Libri Tres with Observationes (Basel Johann Oporinus 1553 title page, Polona BJ Bien. G. II. 13b).jpg',
		caption='Page de titre de la traduction latine commentée du \'\'De Animo\'\' d\'[[Aristote]] par Joachim Périon (Bâle, [[Jean Oporin]], 1553)',
		summary='Ajout de la page de titre du De Animo d\'Aristote traduit par Joachim Périon (Bâle 1553, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='On Interpretation',
		anchor='== Contents ==',
		place_before=False,
		filename='Aristotle - Textus Libri Perihermenias De interpretatione Gothic incunabulum 42 MP (Leipzig Martin Landsberg ca. 1497-1500 title page, Polona BJ St. Dr. 1448).jpg',
		caption='Title page of a late 15th-century Leipzig Latin incunabulum edition of \'\'De interpretatione\'\' (\'\'Textus Libri Perihermenias Aristotelis\'\', printed by Martin Landsberg, ca. 1497–1500)',
		summary='Add ca. 1497-1500 Leipzig incunabulum title page of Aristotle\'s De interpretatione (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='De l\'interprétation',
		anchor='== Présentation ==',
		place_before=False,
		filename='Aristotle - Textus Libri Perihermenias De interpretatione Gothic incunabulum 42 MP (Leipzig Martin Landsberg ca. 1497-1500 title page, Polona BJ St. Dr. 1448).jpg',
		caption='Page de titre d\'un incunable latin du \'\'Peri Hermeneias\'\' (\'\'Textus Libri Perihermenias Aristotelis\'\', Leipzig, Martin Landsberg, vers 1497–1500)',
		summary='Ajout de la page de titre de l\'incunable de Leipzig (vers 1497-1500) du De l\'interprétation (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Paradoxa Stoicorum',
		anchor='== Nachwirkung und Überlieferung ==',
		place_before=False,
		filename='Cicero - M. T. C. Paradoxa Stoicorum with Greek citations and woodcut initial A (Vienna Hieronim Wietor and Johann Singriener 1512 leaf, Polona BJ St. Dr. Cim. 6438).jpg',
		caption='Eröffnungsblatt der Wiener Renaissance-Ausgabe von Ciceros \'\'Paradoxa Stoicorum\'\' mit griechischen Zitaten und Holzschnittinitiale ([[Hieronymus Vietor]] und [[Johann Singriener]], 1512)',
		summary='Eröffnungsblatt der Wiener Ausgabe von Ciceros Paradoxa Stoicorum (1512) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Peltro William Tomkins',
		anchor='==Works==',
		place_before=False,
		filename='Peltro William Tomkins after Maria Cosway - The Birth of the Thames allegorical stipple engraving 148 MP (London Rudolph Ackermann 1 January 1802, Polona G.32469).jpg',
		caption='\'\'The Birth of the Thames\'\', stipple engraving by Peltro William Tomkins after [[Maria Cosway]] (London, [[Rudolph Ackermann]], 1 January 1802)',
		summary='Add 1802 stipple engraving The Birth of the Thames by Peltro William Tomkins after Maria Cosway (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='en',
		title='Friedrich August Kummer',
		anchor='===Operatic fantasias and transcriptions===',
		place_before=False,
		filename='Friedrich August Kummer after Louis Spohr - Airs celebres pour violoncelle et piano Op. 142 No. 11 Die Rose from Zemire und Azor 32 MP (Hamburg Aug. Cranz ca. 1860 title page, Polona Mus.III.153.321-11).jpg',
		caption='Title page of Kummer\'s \'\'Airs célèbres\'\' for cello and piano, Op. 142 (No. 11 after [[Louis Spohr]]\'s \'\'[[Zemire und Azor]]\'\', Hamburg, Aug. Cranz, ca. 1860)',
		summary='Add ca. 1860 Hamburg title page of Friedrich August Kummer\'s Airs célèbres Op. 142 (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Friedrich August Kummer der Jüngere',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Friedrich August Kummer after Louis Spohr - Airs celebres pour violoncelle et piano Op. 142 No. 11 Die Rose from Zemire und Azor 32 MP (Hamburg Aug. Cranz ca. 1860 title page, Polona Mus.III.153.321-11).jpg',
		caption='Titelseite von Kummers \'\'Airs célèbres\'\' für Violoncello und Klavier op. 142 (Nr. 11 nach [[Louis Spohr]]s \'\'[[Zemire und Azor]]\'\', Hamburg, Aug. Cranz, um 1860)',
		summary='Titelseite von Kummers Airs célèbres op. 142 für Violoncello und Klavier ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Friedrich August Kummer',
		anchor='== Œuvres (liste partielle) ==',
		place_before=False,
		filename='Friedrich August Kummer after Louis Spohr - Airs celebres pour violoncelle et piano Op. 142 No. 11 Die Rose from Zemire und Azor 32 MP (Hamburg Aug. Cranz ca. 1860 title page, Polona Mus.III.153.321-11).jpg',
		caption='Page de titre des \'\'Airs célèbres\'\' pour violoncelle et piano op. 142 de Friedrich August Kummer (Hambourg, Aug. Cranz, vers 1860)',
		summary='Ajout de la page de titre des Airs célèbres op. 142 de Friedrich August Kummer (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='fr',
		title='Carl Reinecke',
		anchor='=== Œuvres pour piano ===',
		place_before=False,
		filename='Carl Reinecke - Cadenz zum dritten Satze des Concertes No. 6 B dur von Mozart KV 238 Op. 87 No. 33 (Leipzig Breitkopf and Hartel ca. 1880 score leaf, Polona Mus.III.160.594).jpg',
		caption='Cadence de Carl Reinecke pour le troisième mouvement du \'\'[[Concerto pour piano nº 6 de Mozart|Concerto pour piano {{n°|6}}]]\'\' K. 238 de Mozart, op. 87 {{n°|33}} (Leipzig, Breitkopf & Härtel, vers 1880)',
		summary='Ajout de la partition de la cadence op. 87 n° 33 de Carl Reinecke pour le Concerto K. 238 de Mozart (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Piano Concerto No. 6 (Mozart)',
		anchor='== Music ==',
		place_before=False,
		filename='Carl Reinecke - Cadenz zum dritten Satze des Concertes No. 6 B dur von Mozart KV 238 Op. 87 No. 33 (Leipzig Breitkopf and Hartel ca. 1880 score leaf, Polona Mus.III.160.594).jpg',
		caption='[[Carl Reinecke]]\'s third-movement cadenza for Mozart\'s Piano Concerto No. 6, K. 238 (Op. 87 No. 33, Leipzig, Breitkopf & Härtel, ca. 1880)',
		summary='Add Carl Reinecke\'s third-movement cadenza score for Mozart\'s Piano Concerto No. 6 K. 238 (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='en',
		title='Myrthen',
		anchor='=== Book 1 ===',
		place_before=False,
		filename='Franz Liszt after Robert Schumann - Liebeslied Widmung S. 566 piano transcription (Leipzig Fr. Kistner ca. 1860 title page, Polona Mus.III.85.979).jpg',
		caption='Title page of [[Franz Liszt]]\'s solo piano transcription \'\'Liebeslied (Widmung)\'\', S. 566, based on the opening song of \'\'Myrthen\'\' (Leipzig, Fr. Kistner, ca. 1860)',
		summary='Add ca. 1860 Leipzig title page of Franz Liszt\'s piano transcription of Widmung from Myrthen (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='pl',
		title='Nagrobek Kazimierza III Wielkiego',
		anchor='== Historia ==',
		place_before=False,
		filename='Ignacy Krieger - Tomb of King Casimir III the Great in Wawel Cathedral Krakow 101 MP albumen photograph (Krakow ca. 1880, Polona F.20803).jpg',
		caption='Nagrobek Kazimierza III Wielkiego w katedrze wawelskiej na historycznej fotografii [[Ignacy Krieger|Ignacego Kriegera]] (ok. 1880)',
		summary='Dodanie historycznej fotografii nagrobka Kazimierza III Wielkiego autorstwa Ignacego Kriegera z ok. 1880 r. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 88 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 88 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

'''Embed verified Batch 88 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Nonius Marcellus [first image!] (12 February 1498 Venice Antonius de Gusago incunabulum title page)
- fr:Nonius Marcellus [first image!] (12 February 1498 Venice Antonius de Gusago incunabulum title page)
- fr:Heinrich Bullinger [first image!] (1532 Zurich Christoph Froschauer first edition title page)
- en:Johannes Brenz (1549 Frankfurt 46 MP architectural woodcut title page of Evangelion secundum Ioannem)
- fr:Johan Brentius (1549 Frankfurt 46 MP architectural woodcut title page of Evangelion secundum Ioannem)
- en:Theodor Kullak (1842 Berlin Schlesinger title page of Transcriptions faciles: Lucrezia Borgia)
- fr:Theodor Kullak (1842 Berlin Schlesinger title page of Transcriptions faciles: Lucrezia Borgia)
- de:Antoni Kątski (ca. 1850 Berlin Trautwein title page of Souvenir de Dantzig Op. 142)
- de:Bernhard Vogel (Kupferstecher) (1708 Augsburg 52 MP double mezzotint portrait of Jacob and Regina Christina von Sandrart)
- en:Jacob von Sandrart (ca. 1668 91 MP Baroque engraved portrait of Georg Widmann)

Saves deterministic receipts to `wave82_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave82_wiki_receipts.json')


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
		title='Nonius Marcellus',
		anchor='==Works==',
		place_before=False,
		filename='Nonius Marcellus Festus and Varro - De proprietate Latini sermonis incunabulum (Venice Antonius de Gusago 12 February 1498 title page, Polona SD Inc.F.1716).jpg',
		caption='Title page of the 1498 Venetian incunabulum edition of Nonius Marcellus\'s \'\'De proprietate Latini sermonis\'\', printed by Antonius de Gusago',
		summary='Add 1498 Venice incunabulum title page of Nonius Marcellus (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Nonius Marcellus',
		anchor='== Biographie ==',
		place_before=False,
		filename='Nonius Marcellus Festus and Varro - De proprietate Latini sermonis incunabulum (Venice Antonius de Gusago 12 February 1498 title page, Polona SD Inc.F.1716).jpg',
		caption='Page de titre de l\'incunable vénitien du \'\'De proprietate Latini sermonis\'\' de Nonius Marcellus (Venise, Antonius de Gusago, 12 février 1498)',
		summary='Ajout de la page de titre de l\'incunable de 1498 de Nonius Marcellus (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='fr',
		title='Heinrich Bullinger',
		anchor='== Biographie ==',
		place_before=False,
		filename='Heinrich Bullinger - In epistolam Ioannis Apostoli et Evangelistae canonicam brevis et catholica expositio (Zurich Christoph Froschauer 1532 first edition title page, Polona SD XVI.O.3043).jpg',
		caption='Page de titre de la première édition du commentaire de Heinrich Bullinger sur l\'épître de Jean (Zurich, [[Christoph Froschauer]], 1532)',
		summary='Ajout de la page de titre de la première édition de Heinrich Bullinger (Zurich, 1532, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Johannes Brenz',
		anchor='==Activity, 1550–53==',
		place_before=True,
		filename='Johannes Brenz - Evangelion Quod Inscribitur Secundum Ioannem architectural woodcut border (Frankfurt Peter Braubach 1549 46 MP title page, Polona 53882279).jpg',
		caption='Woodcut-bordered title page of Johannes Brenz\'s homilies on the Gospel of John (\'\'Evangelion... Secundum Ioannem\'\', Frankfurt am Main, Peter Braubach, 1549)',
		summary='Add 1549 Frankfurt woodcut title page of Johannes Brenz\'s Gospel of John homilies (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Johan Brentius',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Johannes Brenz - Evangelion Quod Inscribitur Secundum Ioannem architectural woodcut border (Frankfurt Peter Braubach 1549 46 MP title page, Polona 53882279).jpg',
		caption='Page de titre gravée des homélies de Johannes Brenz sur l\'Évangile selon Jean (Francfort, Peter Braubach, 1549)',
		summary='Ajout de la page de titre de 1549 de Johannes Brenz (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Theodor Kullak',
		anchor='==Compositions==',
		place_before=False,
		filename='Theodor Kullak after Gaetano Donizetti - Transcriptions faciles No. 4 Finale de Lucrezia Borgia (Berlin A. M. Schlesinger 1842 title page, Polona Mus.III.75.393).jpg',
		caption='Title page of Theodor Kullak\'s \'\'Transcriptions faciles pour le piano\'\' (No. 4, Finale from Donizetti\'s \'\'Lucrezia Borgia\'\', Berlin, A. M. Schlesinger, 1842)',
		summary='Add 1842 Berlin title page of Theodor Kullak\'s Transcriptions faciles (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Theodor Kullak',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Theodor Kullak after Gaetano Donizetti - Transcriptions faciles No. 4 Finale de Lucrezia Borgia (Berlin A. M. Schlesinger 1842 title page, Polona Mus.III.75.393).jpg',
		caption='Page de titre des \'\'Transcriptions faciles pour le piano\'\' de Theodor Kullak (Berlin, A. M. Schlesinger, 1842)',
		summary='Ajout de la page de titre de 1842 des Transcriptions faciles de Theodor Kullak (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Antoni Kątski',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Antoni Katski - Souvenir de Dantzig Romance sans paroles Op. 142 dedicated to Giacomo Meyerbeer (Berlin T. Trautwein ca. 1850 title page, Polona Mus.III.72.695).jpg',
		caption='Titelseite von Antoni Kątskis \'\'Souvenir de Dantzig\'\' op. 142, gewidmet [[Giacomo Meyerbeer]] (Berlin, T. Trautwein, um 1850)',
		summary='Titelseite von Antoni Kątskis Souvenir de Dantzig op. 142 ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Bernhard Vogel (Kupferstecher)',
		anchor='== Literatur ==',
		place_before=True,
		filename='Bernhard Vogel after Johann Leonhard Hirschmann - Double mezzotint portrait of Jacob von Sandrart and Regina Christina Eimmart 52 MP (Augsburg 1708, Polona BJ Graf. I. 23475).jpg',
		caption='Schabkunst-Doppelporträt von [[Jacob von Sandrart]] und Regina Christina Eimmart von Bernhard Vogel nach Johann Leonhard Hirschmann (Augsburg, 1708)',
		summary='Schabkunst-Doppelporträt von Bernhard Vogel (Augsburg 1708) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Jacob von Sandrart',
		anchor='==References==',
		place_before=True,
		filename='Jacob von Sandrart after Georg Strauch - Baroque portrait engraving of Georg Widmann 91 MP (ca. 1668, Polona G.30171).jpg',
		caption='Baroque portrait engraving of Georg Widmann attributed to Jacob von Sandrart after [[Georg Strauch]] (ca. 1668)',
		summary='Add ca. 1668 Baroque portrait engraving by Jacob von Sandrart (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
)


def main() -> None:
	'''Apply Wave 82 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 82 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

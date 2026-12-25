'''Embed verified Batch 65 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Hugo Falcandus [first image!] (1550 Paris editio princeps where the name "Hugo Falcandus" first appeared in print)
- fr:Hugues Falcand [first image!] (1550 Paris editio princeps by Mathurin Dupuys & Guillaume Morel)
- de:Joachim Cureus [first image!] (1571 Wittenberg first edition of Gentis Silesiae Annales)
- pl:Joachim Cureus [first image!] (1571 Wittenberg first edition of Gentis Silesiae Annales)
- de:Albrecht Linemann [first image!] (1644 Königsberg University centenary Memoria secularis Acad. mathematica)
- de:Sebastiano Moratelli (1692 Düsseldorf carnival opera libretto Didone, drama per Musica)
- en:Stanisław Orzechowski (1611 Dobromyl Jan Szeliga first edition of Annales)
- pl:Ratusz w Nowym Wiśniczu (1857 61.5 MP Andrzej Grabowski watercolor before the 1863 fire)

Saves deterministic receipts to `wave59_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave59_wiki_receipts.json')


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
		title='Hugo Falcandus',
		anchor='==References==',
		place_before=True,
		filename='Hugo Falcandus - Historia de rebus gestis in Siciliae regno (Paris Mathurin Dupuys and Guillaume Morel 1 September 1550 editio princeps title page, Polona SD Z.A.83).jpg',
		caption='Title page of the 1550 Paris \'\'editio princeps\'\' (\'\'Historia Hugonis Falcandi Siculi de rebus gestis in Siciliae regno\'\', printed by Guillaume Morel for Mathurin Dupuys), in which the name "Hugo Falcandus" first appeared in print',
		summary='Add title page of the 1550 Paris editio princeps of Hugo Falcandus (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='fr',
		title='Hugues Falcand',
		anchor='== Biographie ==',
		place_before=False,
		filename='Hugo Falcandus - Historia de rebus gestis in Siciliae regno (Paris Mathurin Dupuys and Guillaume Morel 1 September 1550 editio princeps title page, Polona SD Z.A.83).jpg',
		caption='Page de titre de l\'édition princeps parisienne de 1550 (\'\'Historia Hugonis Falcandi Siculi de rebus gestis in Siciliae regno\'\', Mathurin Dupuys et Guillaume Morel)',
		summary='Ajout de la page de titre de l\'édition princeps parisienne de 1550 d\'Hugues Falcand (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Joachim Cureus',
		anchor='== Schriften (Auswahl) ==',
		place_before=False,
		filename='Joachim Cureus - Gentis Silesiae Annales first history of Silesia (Wittenberg Johann Krafft 1571 first edition title page, Polona SD XVI.F.42).jpg',
		caption='Titelblatt der Erstausgabe von Joachim Cureus\' \'\'Gentis Silesiae Annales\'\' (Wittenberg: Johann Krafft, 1571)',
		summary='Titelblatt der Erstausgabe von Gentis Silesiae Annales (Wittenberg 1571) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Joachim Cureus',
		anchor='== Wybór dzieł ==',
		place_before=False,
		filename='Joachim Cureus - Gentis Silesiae Annales first history of Silesia (Wittenberg Johann Krafft 1571 first edition title page, Polona SD XVI.F.42).jpg',
		caption='Strona tytułowa pierwszego wydania \'\'Gentis Silesiae Annales\'\' Joachima Cureusa (Wittenberga: Johann Krafft, 1571)',
		summary='Dodano stronę tytułową pierwszego wydania Gentis Silesiae Annales (Wittenberga 1571) (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Albrecht Linemann',
		anchor='== Werke ==',
		place_before=False,
		filename='Albrecht Linemann - Memoria secularis Acad. mathematica University of Konigsberg centenary (Konigsberg Reusner 1644 title page, Polona SD XVII.3.1145).jpg',
		caption='Titelblatt von Albrecht Linemanns Festschrift \'\'Memoria secularis Acad. mathematica\'\' zur Hundertjahrfeier der [[Albertus-Universität Königsberg]] (Königsberg: Reusner, 1644)',
		summary='Titelblatt von Albrecht Linemanns Memoria secularis Acad. mathematica (Königsberg 1644) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Sebastiano Moratelli',
		anchor='== Werke ==',
		place_before=False,
		filename='Giorgio Maria Rapparini and Sebastiano Moratelli - Didone drama per Musica (Dusseldorf 1692 Baroque opera libretto title page, Polona BJ St. Dr. 26494 I).jpg',
		caption='Titelblatt des Düsseldorfer Karnevals-Opernlibrettos \'\'Didone, drama per Musica\'\' von [[Giorgio Maria Rapparini]] mit der Musik Sebastiano Moratellis (Düsseldorf, 1692)',
		summary='Titelblatt des Düsseldorfer Opernlibrettos Didone (1692) mit Musik von Sebastiano Moratelli ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Stanisław Orzechowski',
		anchor='==References==',
		place_before=True,
		filename='Stanislaw Orzechowski - Annales Stanislai Orichovi Okszi with Vita Petri Kmitae (Dobromyl Jan Szeliga 1611 first edition title page, Polona 851460df).jpg',
		caption='Title page of Stanisław Orzechowski\'s \'\'Annales\'\' with \'\'Vita Petri Kmitae\'\', printed by Jan Szeliga in [[Dobromyl]] in 1611',
		summary='Add 1611 Dobromyl title page of Stanisław Orzechowski\'s Annales (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Ratusz w Nowym Wiśniczu',
		anchor='== Historia i architektura ==',
		place_before=False,
		filename='Andrzej Grabowski - Nowy Wisnicz Town Hall before the 1863 fire (Nowy Wisnicz 1857 61.5 MP watercolor, Polona BJ Graf. I.R. 496).jpg',
		caption='Ratusz w Nowym Wiśniczu na akwareli [[Andrzej Grabowski (malarz)|Andrzeja Grabowskiego]] z 1857 roku, przed pożarem miasta w 1863 roku',
		summary='Dodano akwarelę Andrzeja Grabowskiego z 1857 roku przedstawiającą ratusz przed pożarem w 1863 roku (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 59 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 59 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

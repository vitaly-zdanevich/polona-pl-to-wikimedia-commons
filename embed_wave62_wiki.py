'''Embed verified Batch 68 Polona scans into zero/low-image direct-subject Wikipedia articles:
- fr:Guillaume Mauquest de La Motte [first image!] (1722 Paris first edition of Traité Complet de Chirurgie)
- fr:Bernard de Gordon (1496-1497 Venice incunabulum title page of Practica seu Lilium medicinae)
- de:Heinrich Gottfried von Mattuschka (1777 Breslau first edition of Flora Silesiaca Vol. 2)
- pl:Heinrich Gottfried von Mattuschka (1777 Breslau first edition of Flora Silesiaca Vol. 2)
- fr:Jacques Aliamet (ca. 1766 132 MP maritime engraving Ancien port de Gênes)
- en:Jacques Aliamet (ca. 1766 132 MP maritime engraving Ancien port de Gênes)

Saves deterministic receipts to `wave62_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave62_wiki_receipts.json')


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
		title='Guillaume Mauquest de La Motte',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Guillaume Mauquest de La Motte - Traite Complet de Chirurgie Vol. 1 (Paris Pierre-Michel Huart 1722 first edition title page, Polona BJ Bien. K. I. 18).jpg',
		caption='Page de titre de l\'édition originale du \'\'Traité complet de chirurgie\'\' de Guillaume Mauquest de La Motte (Paris, Pierre-Michel Huart, 1722)',
		summary='Ajout de la page de titre du Traité complet de chirurgie (Paris, 1722) de Guillaume Mauquest de La Motte (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='fr',
		title='Bernard de Gordon',
		anchor='== Sa production scientifique ==',
		place_before=False,
		filename='Bernard de Gordon - Practica seu Lilium medicinae (Venice Giovanni and Gregorio de Gregori 1496-1497 incunabulum title page, Polona BJ St. Dr. Inc. 196).jpg',
		caption='Page de titre d\'un incunable vénitien du \'\'Lilium medicine\'\' de Bernard de Gordon (Venise, Giovanni et Gregorio de Gregori, 1496–1497)',
		summary='Ajout de la page de titre de l\'édition incunable vénitienne du Lilium medicine (1496-1497) (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Heinrich Gottfried von Mattuschka',
		anchor='== Werk ==',
		place_before=False,
		filename='Heinrich Gottfried von Mattuschka - Flora Silesiaca Vol. 2 (Wroclaw and Leipzig Wilhelm Gottlieb Korn 1777 first edition title page, Polona SD XVIII.2.3629).jpg',
		caption='Titelblatt des zweiten Teils der \'\'Flora Silesiaca\'\' von Heinrich Gottfried Graf von Mattuschka (Breslau und Leipzig: Wilhelm Gottlieb Korn, 1777)',
		summary='Titelblatt der Erstausgabe der Flora Silesiaca (1777) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Heinrich Gottfried von Mattuschka',
		anchor='== Praca naukowa ==',
		place_before=False,
		filename='Heinrich Gottfried von Mattuschka - Flora Silesiaca Vol. 2 (Wroclaw and Leipzig Wilhelm Gottlieb Korn 1777 first edition title page, Polona SD XVIII.2.3629).jpg',
		caption='Strona tytułowa drugiego tomu \'\'Flora Silesiaca\'\' Heinricha Gottfrieda von Mattuschki (Wrocław i Lipsk: Wilhelm Gottlieb Korn, 1777)',
		summary='Dodano stronę tytułową dzieła Flora Silesiaca (1777) Heinricha Gottfrieda von Mattuschki (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='fr',
		title='Jacques Aliamet',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Jacques Aliamet after Claude-Joseph Vernet - Ancien port de Genes old harbor of Genoa (Paris ca. 1766 132 MP maritime copperplate engraving, Polona G.31614-WAF.299).jpg',
		caption='\'\'Ancien port de Gênes\'\', gravure sur cuivre de Jacques Aliamet (vers 1766)',
		summary='Ajout de la gravure Ancien port de Gênes (vers 1766) de Jacques Aliamet (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Jacques Aliamet',
		anchor='== References ==',
		place_before=True,
		filename='Jacques Aliamet after Claude-Joseph Vernet - Ancien port de Genes old harbor of Genoa (Paris ca. 1766 132 MP maritime copperplate engraving, Polona G.31614-WAF.299).jpg',
		caption='\'\'Ancien port de Gênes\'\', maritime copperplate engraving by Jacques Aliamet (ca. 1766)',
		summary='Add ca. 1766 maritime engraving Ancien port de Gênes by Jacques Aliamet (Polona.pl / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Apply Wave 62 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 62 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

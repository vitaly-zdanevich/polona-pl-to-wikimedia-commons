'''Embed verified Batch 89 Polona scans (plus one verified existing 94.3 MP Commons
Schweidnitz siege map skipped during deduplication) into zero/low-image direct-subject
Wikipedia articles:
- pl:Jakub z Gostynina [first image!] (23 February 1507 Kraków Jan Haller first edition of Theoremata seu Propositiones Auctoris Causarum)
- de:Komisja Edukacji Narodowej [first image!] (1775 Warsaw textbook proclamation of the Commission of National Education)
- fr:Jean de Beaurain [first image!] (1782 Paris 112 MP siege map of Dachstein 1675)
- en:Jean de Beaurain [first image!] (1782 Paris 112 MP siege map of Dachstein 1675)
- uk:Ходоровський Григорій Костянтинович [first image!] (14 May 1875 Kiev edition of La Fileuse after Moniuszko)
- ru:Ходоровский, Григорий Константинович [first image!] (14 May 1875 Kiev edition of La Fileuse after Moniuszko)
- fr:Commission de l'éducation nationale (1775 Warsaw textbook proclamation of the Commission of National Education)
- de:Funicolare vesuviana (ca. 1880 Giorgio Sommer photograph of the Vesuvius Funicular Railway)
- fr:Funiculaire du Vésuve (ca. 1880 Giorgio Sommer photograph of the Vesuvius Funicular Railway)
- de:Józef Struś (1529 Kraków bilingual Greek-Latin Aristotle edited by Józef Struś)
- fr:Le Manoir hanté (opéra) (1889 Warsaw Gebethner & Wolff title page of Le château mystérieux / Straszny Dwór)
- en:Siege of Schweidnitz (1762) (existing Commons 94.3 MP 1781 Grundriss der Festung Schweidnitz)

Saves deterministic receipts to `wave83_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave83_wiki_receipts.json')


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
		title='Jakub z Gostynina',
		anchor='\'\'\'Jakub z Gostynina\'\'\'',
		place_before=True,
		filename='Jakub z Gostynina - Theoremata seu Propositiones Auctoris Causarum Liber de causis commentary (Krakow Jan Haller 23 February 1507 first edition title page, Polona mf. B119).jpg',
		caption='Strona tytułowa pośmiertnego pierwszego wydania dzieła Jakuba z Gostynina \'\'Theoremata seu Propositiones Auctoris Causarum\'\' (Kraków, [[Jan Haller]], 23 lutego 1507)',
		summary='Dodanie strony tytułowej pierwszego wydania dzieła Jakuba z Gostynina z 1507 r. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Komisja Edukacji Narodowej',
		anchor='\'\'\'Komisja Edukacji Narodowej\'\'\'',
		place_before=True,
		filename='Commission of National Education Komisja Edukacji Narodowej - Obwieszczenie wzgledem napisania ksiazek elementarnych textbook competition proclamation (Warsaw 1775, Polona SD XVIII.2.512).jpg',
		caption='Bekanntmachung der Komisja Edukacji Narodowej zur Ausschreibung von Schulbüchern für Woiwodschaftsschulen (Warschau, 1775)',
		summary='Bekanntmachung der Komisja Edukacji Narodowej (Warschau 1775) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Jean de Beaurain',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Jean de Beaurain - Plan de la ville et du Chateau de Dachstein 1675 siege plan of Dachstein Alsace 112 MP (Paris 1782, Polona ZZK 147).jpg',
		caption='\'\'Plan de la ville et du Château de Dachstein\'\' (siège de 1675) par Jean de Beaurain (Paris, 1782)',
		summary='Ajout du plan du siège de Dachstein par Jean de Beaurain (Paris, 1782, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Jean de Beaurain',
		anchor='== Biography ==',
		place_before=False,
		filename='Jean de Beaurain - Plan de la ville et du Chateau de Dachstein 1675 siege plan of Dachstein Alsace 112 MP (Paris 1782, Polona ZZK 147).jpg',
		caption='Military siege plan of [[Dachstein, Bas-Rhin|Dachstein]] (1675) by Jean de Beaurain (Paris, 1782)',
		summary='Add 1782 Paris military siege plan of Dachstein by Jean de Beaurain (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='uk',
		title='Ходоровський Григорій Костянтинович',
		anchor='== Творчість ==',
		place_before=False,
		filename='Grigory Khodorovsky after Stanislaw Moniuszko - La Fileuse Przasniczka piano etude transcription (Kiev Boleslaw Koreywo 14 May 1875 title page, Polona Mus.III.98.253).jpg',
		caption='Титульна сторінка фортепіанного етюду Григорія Ходоровського «La Fileuse (Пряха)» на тему [[Станіслав Монюшко|Станіслава Монюшка]] (Київ, 1875)',
		summary='Додано титульну сторінку київського видання фортепіанного етюду Григорія Ходоровського (1875, Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='ru',
		title='Ходоровский, Григорий Константинович',
		anchor='== Биография ==',
		place_before=False,
		filename='Grigory Khodorovsky after Stanislaw Moniuszko - La Fileuse Przasniczka piano etude transcription (Kiev Boleslaw Koreywo 14 May 1875 title page, Polona Mus.III.98.253).jpg',
		caption='Титульный лист фортепианного этюда Григория Ходоровского «La Fileuse (Пряха)» на тему [[Монюшко, Станислав|Станислава Монюшко]] (Киев, 1875)',
		summary='Добавлен титульный лист киевского издания фортепианного этюда Г. К. Ходоровского (1875, Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='fr',
		title='Commission de l\'éducation nationale',
		anchor='=== Réalisations ===',
		place_before=False,
		filename='Commission of National Education Komisja Edukacji Narodowej - Obwieszczenie wzgledem napisania ksiazek elementarnych textbook competition proclamation (Warsaw 1775, Polona SD XVIII.2.512).jpg',
		caption='Avis officiel de la Commission de l\'éducation nationale lançant le concours de rédaction des manuels scolaires élémentaires (Varsovie, 1775)',
		summary='Ajout de l\'avis officiel de 1775 de la Commission de l\'éducation nationale sur les manuels scolaires (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Funicolare vesuviana',
		anchor='=== Einschienenbahn ===',
		place_before=False,
		filename='Giorgio Sommer - Vesuvio ferrovia funicolare Mount Vesuvius Funicular Railway lower station albumen print (Naples ca. 1880, Polona F.73768-G).jpg',
		caption='Talstation und Trasse der \'\'Funicolare vesuviana\'\' am Vesuv, Albuminabzug von [[Giorgio Sommer]] (um 1880)',
		summary='Historische Aufnahme der Funicolare vesuviana von Giorgio Sommer (um 1880) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Funiculaire du Vésuve',
		anchor='== Histoire ==',
		place_before=False,
		filename='Giorgio Sommer - Vesuvio ferrovia funicolare Mount Vesuvius Funicular Railway lower station albumen print (Naples ca. 1880, Polona F.73768-G).jpg',
		caption='La station inférieure et la voie du funiculaire du Vésuve, photographie sur papier albuminé de [[Giorgio Sommer]] (vers 1880)',
		summary='Ajout d\'une photographie historique du funiculaire du Vésuve par Giorgio Sommer (vers 1880, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Józef Struś',
		anchor='== Siehe auch ==',
		place_before=True,
		filename='Jozef Strus Josephus Struthius - Aristotle De divinatione per somnum Greek and Latin edition (Krakow Maciej Szarfenberg 1529 title page, Polona SD XVI.O.322).jpg',
		caption='Titelseite der von Józef Struś herausgegebenen griechisch-lateinischen Aristoteles-Ausgabe \'\'De divinatione per somnum\'\' (Krakau, 1529)',
		summary='Titelseite der von Józef Struś herausgegebenen Aristoteles-Ausgabe (Krakau 1529) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Le Manoir hanté (opéra)',
		anchor='== Rôles ==',
		place_before=False,
		filename='Maurycy Dietrich after Stanislaw Moniuszko - Le chateau mysterieux Straszny Dwor opera transcription Op. 51 (Warsaw Gebethner and Wolff 1889 title page, Polona Mus.III.63.133).jpg',
		caption='Page de titre d\'une transcription pour piano de l\'opéra \'\'Straszny dwór\'\' (\'\'Le château mystérieux\'\') par Maurycy Dietrich (Varsovie, Gebethner & Wolff, 1889)',
		summary='Ajout d\'une page de titre de partition de 1889 pour Straszny dwór (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Siege of Schweidnitz (1762)',
		anchor='==Siege and relief attempts==',
		place_before=False,
		filename='Grundriss der Festung Schweidnitz - nebst dagegen gefuhrte Belagerungen 1781 (33073863).jpg',
		caption='Engraved plan of the fortress of Schweidnitz and the siege approaches (\'\'Grundriss der Festung Schweidnitz nebst dagegen geführte Belagerungen\'\', 1781)',
		summary='Add 1781 engraved siege plan of Schweidnitz fortress from Wikimedia Commons',
		thumb_kw='thumb',
		file_prefix='File',
	),
)


def main() -> None:
	'''Apply Wave 83 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 83 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()

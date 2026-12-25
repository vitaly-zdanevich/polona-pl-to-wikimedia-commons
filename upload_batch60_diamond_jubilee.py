'''Download full-resolution IIIF scans and upload Polona.pl Batch 60 — 1,500+ Diamond Jubilee Milestone! (24 verified 1479-1895 landmark Venetian/Nuremberg/Leipzig incunabula, monumental 83-209 MP antique maps of Africa/Europe/Ancient World, and iconic 1844-1895 first-edition Romantic music masterworks: including 31 January 1479 Venice Mesue Opera medicinalia, 1480 Vicenza Ovid Opera, 1481 Venice Pseudo-Phalaris Epistolae, 1495 Leipzig Cicero Pro Marcello, 1496 Nuremberg Koberger Pius II Epistolae familiares, 1500 Venice Themistius Paraphrasis in Aristotelem, 1496-1500 Venice Asconius Pedianus Commentarii in orationes Ciceronis, 1642 Amsterdam 132 MP Blaeu Guinea dedicated to Dr. Nicolaes Tulp, 1714 Paris 209 MP Guillaume Delisle Orbis veteribus noti tabula nova, ca. 1800 Vienna 83 MP Europa, 1825 London Eastern Roman Empire, 1836 Weimar 85 MP Weiland Africa, plus scores including 1844 Mainz Schott first-edition Franz Liszt Réminiscences de Norma, 1845 Leipzig Sigismond Thalberg Grand caprice sur Berlioz Op. 58, ca. 1850 St. Petersburg Konstantin Lyadov Liszt Réminiscences, 1854-1855 Leipzig Friedrich Grützmacher Fantaisies des Opéras, 1878 Berlin N. Simrock first-edition Antonín Dvořák Slavonic Dances Op. 46 Book 1, ca. 1880 Moscow Brahms Hungarian Dances Book 1, ca. 1880 Louis Köhler Wagner Tannhäuser March, 1884 Leipzig C. F. Peters embossed red-and-gold Schubert-Album Vol. 1, 1886 & 1893 Warsaw Edvard Grieg Lyric Pieces Opp. 38 & 47, ca. 1890 Paris Choudens Georges Bizet Vieille chanson, 1895 Warsaw Bedřich Smetana Bartered Bride Polka, and 1895 Warsaw Dvořák Piano Waltz Op. 54 No. 1) to Wikimedia Commons.

Saves deterministic upload receipts to `batch60_receipts.json` and skips any item
already uploaded or whose exact archival SHA-1 already exists on Commons.
'''

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import time
from typing import Any

from PIL import Image

import commons_ops
from polona_client import PolonaClient, parse_search_hit
import rights


Image.MAX_IMAGE_PIXELS = None
META_PATH = Path('downloads/batch60_discovery/meta.json')
FULL_DIR = Path('downloads/batch60_full')
RECEIPTS_PATH = Path('batch60_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Mesue͏̈ (924-1015) Autor': 1015,
	'Owidiusz (43 p.n.e.-ok. 17) Autor': 17,
	'Pius II (papież ; 1405-1464) Autor': 1464,
	'Temistios (ok. 317-ok. 388) Autor': 388,
	'Askoniusz Pedianus (9 p.n.e.-76) Autor': 76,
	'Blaeu, Willem Jansz (1571-1638) Autor dedykacji Wydawca': 1638,
	'Delisle, Guillaume (1675-1726). Autor Wydawca': 1726,
	'Weiland, Carl Ferdinand (1782-1847) Autor': 1847,
	'Liszt, Ferenc (1811-1886) Kompozytor': 1886,
	'Thalberg, Sigismond (1812-1871)': 1871,
	'Ljadov, Konstantin Nikolaevič (1820-1868)': 1868,
	'Grützmacher, Friedrich (1832-1903). Kompozytor': 1903,
	'Dvořák, Antonín (1841-1904)': 1904,
	'Dvořák, Antonín (1841-1904). Kompozytor': 1904,
	'Brahms, Johannes (1833-1897). Kompozytor': 1897,
	'Köhler, Louis (1820-1886). Kompozytor': 1886,
	'Schubert, Franz (1797-1828) Kompozytor': 1828,
	'Grieg, Edvard (1843-1907)': 1907,
	'Grieg, Edvard (1843-1907). Kompozytor': 1907,
	'Bizet, Georges (1838-1875) Kompozytor': 1875,
	'Smetana, Bedřich (1824-1884). Kompozytor': 1884,
}


@dataclass(frozen=True)
class CuratedBatch60Item:
	'''Curated upload specification for one Polona Batch 60 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH60_ITEMS: tuple[CuratedBatch60Item, ...] = (
	CuratedBatch60Item(
		seq=1,
		stem='Mesue the Younger Masawaih al-Mardini - Opera medicinalia (Venice Reynaldus de Novimagio 31 January 1479 Gothic incunabulum leaf, Polona SD Inc.F.1038a adl.)',
		description_en=(
			'Two-column Venetian Gothic-type incunabulum leaf from Mesue the Younger\'s (Masawaih al-Mardini, '
			'924–1015) pharmacological compendium "Opera medicinalia", printed in Venice by Reynaldus de Novimagio '
			'on 31 January 1479; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Books about medicine'),
		author_override='Mesue the Younger (Masawaih al-Mardini, 924–1015)',
		date_override='1479-01-31',
	),
	CuratedBatch60Item(
		seq=3,
		stem='Ovid - Opera with Vita Ovidii by Bonus Accursius (Vicenza Hermann Liechtenstein 1480 Roman-type incunabulum opening leaf, Polona SD Inc.F.1815)',
		description_en=(
			'Opening leaf of the 1480 Vicenza Roman-type incunabulum edition of Ovid\'s (43 BCE – ca. 17 CE) "Opera", '
			'edited by Barnabas Celsanus with the "Vita Ovidii" by Bonus Accursius and printed by Hermann '
			'Liechtenstein in 1480; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Ovid'),
		author_override='Ovid (43 BCE – ca. 17 CE); Bonus Accursius',
		date_override='1480',
	),
	CuratedBatch60Item(
		seq=4,
		stem='Pseudo-Phalaris - Epistolae translated by Francesco Griffolini (Venice 1481 Roman-type incunabulum opening leaf, Polona BJ St. Dr. Inc. 138)',
		description_en=(
			'Opening Venetian Roman-type incunabulum leaf with red manuscript rubrication of Pseudo-Phalaris\'s '
			'"Epistolae" translated into Latin by Francesco Griffolini (Franciscus Aretinus), printed in Venice '
			'in 1481; Jagiellonian Library, Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Biblioteka Jagiellońska'),
		author_override='Pseudo-Phalaris; Francesco Griffolini (1420–1465)',
		date_override='1481',
		allow_anonymous_override=True,
	),
	CuratedBatch60Item(
		seq=6,
		stem='Marcus Tullius Cicero - Pro Marcello oratio edited by Paulus Niavis (Leipzig Martin Landsberg ca. 1495 incunabulum title page, Polona BJ St. Dr. Inc. 223)',
		description_en=(
			'Gothic-type incunabulum title page of Marcus Tullius Cicero\'s (106–43 BCE) oration "Pro Marcello", '
			'edited by humanist Paulus Niavis and printed in Leipzig by Martin Landsberg around 1495; Jagiellonian '
			'Library, Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Cicero', 'Biblioteka Jagiellońska'),
		author_override='Marcus Tullius Cicero (106–43 BCE); Paulus Niavis (ca. 1460–1514)',
		date_override='ca. 1495',
		allow_anonymous_override=True,
	),
	CuratedBatch60Item(
		seq=7,
		stem='Pope Pius II Aeneas Silvius Piccolomini - Epistolae familiares (Nuremberg Anton Koberger 17 May 1496 incunabulum title page with marginalia, Polona SD Inc.Qu.232)',
		description_en=(
			'Title page adorned with dense contemporary humanist manuscript notes from Pope Pius II\'s (Aeneas '
			'Silvius Piccolomini, 1405–1464) "Epistolae familiares", printed in Nuremberg by Anton Koberger on '
			'17 May 1496; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Pius II'),
		author_override='Pope Pius II (1405–1464)',
		date_override='1496-05-17',
	),
	CuratedBatch60Item(
		seq=8,
		stem='Themistius - Paraphrasis in Aristotelem translated by Ermolao Barbaro (Venice Johannes Hamman 1500 incunabulum title page, Polona SD Inc.F.1260 adl.)',
		description_en=(
			'Title page of the 1500 Venetian incunabulum edition of late-antique philosopher Themistius\'s '
			'(ca. 317–ca. 388) "Paraphrasis in Aristotelem" translated into Latin by Ermolao Barbaro (1454–1493), '
			'together with Alexander of Aphrodisias, printed by Johannes Hamman in Venice in 1500; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Aristotle'),
		author_override='Themistius (ca. 317–ca. 388); Ermolao Barbaro (1454–1493)',
		date_override='1500',
	),
	CuratedBatch60Item(
		seq=9,
		stem='Quintus Asconius Pedianus - Commentarii in orationes Ciceronis (Venice Christophorus de Pensis 1496-1500 incunabulum title page, Polona SD Inc.F.1386 adl.)',
		description_en=(
			'Venetian incunabulum contents title leaf of Roman scholar Quintus Asconius Pedianus\'s (9 BCE – 76 CE) '
			'"Commentarii in orationes Ciceronis" alongside commentaries by Georgius Trapezuntius and Antonio Loschi, '
			'printed in Venice by Christophorus de Pensis between 1496 and 1500; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Cicero'),
		author_override='Quintus Asconius Pedianus (9 BCE – 76 CE)',
		date_override='1496–1500',
	),
	CuratedBatch60Item(
		seq=14,
		stem='Willem Janszoon Blaeu and Joan Blaeu - Guinea dedicated to Dr. Nicolaes Tulp (Amsterdam 1642 132 MP hand-colored Dutch Golden Age map of West Africa, Polona ZZK 12 196)',
		description_en=(
			'High-resolution 132-megapixel scan of the hand-colored Dutch Golden Age map of West Africa ("Guinea"), '
			'decorated with ships, African wildlife, and an allegorical cartouche dedicated to famed Amsterdam '
			'anatomist and magistrate Dr. Nicolaes Tulp (1593–1674), published in Amsterdam by Joan Blaeu in 1642; '
			'National Library of Poland.'
		),
		categories=('Old maps of West Africa', 'Old maps of Guinea', 'Old maps of Africa', 'Willem Blaeu', 'Joan Blaeu'),
		author_override='Willem Janszoon Blaeu (1571–1638); Joan Blaeu (1596–1673)',
		date_override='1642',
	),
	CuratedBatch60Item(
		seq=15,
		stem='Guillaume Delisle - Orbis veteribus noti tabula nova (Paris 1714 209 MP hand-colored hemispherical map of the Ancient World, Polona ZZK 2 221)',
		description_en=(
			'High-resolution 209-megapixel scan of French royal geographer Guillaume Delisle\'s (1675–1726) '
			'hand-colored hemispherical map of the classical ancient world ("Orbis veteribus noti tabula nova"), '
			'published by the author in Paris in 1714; National Library of Poland.'
		),
		categories=('Old maps of the world', 'Guillaume Delisle'),
		author_override='Guillaume Delisle (1675–1726)',
		date_override='1714',
	),
	CuratedBatch60Item(
		seq=16,
		stem='Europa hand-colored engraved continental map (Vienna ca. 1800 83 MP map of Europe, Polona ZZK 21 294)',
		description_en=(
			'High-resolution 83-megapixel scan of a ca. 1800 Viennese hand-colored engraved map of Europe ("Europa"); '
			'National Library of Poland.'
		),
		categories=('Old maps of Europe',),
		author_override='Anonymous Viennese cartographer (ca. 1800)',
		date_override='ca. 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch60Item(
		seq=17,
		stem='Orbis Romani pars orientalis map of the Eastern Roman Empire (London Thomas Dolby 1825 hand-colored historical map, Polona ZZK 9 946 A)',
		description_en=(
			'Hand-colored English classical atlas map of the Eastern Roman Empire ("Orbis Romani: pars orientalis"), '
			'published in London by Thomas Dolby in 1825; National Library of Poland.'
		),
		categories=('Old maps of the Roman Empire',),
		author_override='Thomas Dolby (London, 1825)',
		date_override='1825',
		allow_anonymous_override=True,
	),
	CuratedBatch60Item(
		seq=20,
		stem='Carl Ferdinand Weiland - Africa (Weimar Geographisches Institut 1836 85 MP hand-colored continental map of Africa, Polona 43-IX)',
		description_en=(
			'High-resolution 85-megapixel scan of German cartographer Carl Ferdinand Weiland\'s (1782–1847) '
			'hand-colored continental map "Africa", published in Weimar by the Geographisches Institut in 1836; '
			'National Library of Poland.'
		),
		categories=('Old maps of Africa', 'Carl Ferdinand Weiland'),
		author_override='Carl Ferdinand Weiland (1782–1847)',
		date_override='1836',
	),
	CuratedBatch60Item(
		seq=21,
		stem='Franz Liszt - Reminiscences de Norma Grande Fantaisie after Vincenzo Bellini S. 394 (Mainz B. Schott 1844 first edition title page, Polona Mus.III.97.739)',
		description_en=(
			'First-edition 1844 Mainz title page of Franz Liszt\'s (1811–1886) monumental piano opera fantasy '
			'"Réminiscences de Norma: grande fantaisie" (S. 394, on themes from Vincenzo Bellini\'s "Norma"), '
			'published by B. Schott\'s Söhne in 1844; National Library of Poland.'
		),
		categories=('Sheet music', 'Franz Liszt', 'Vincenzo Bellini', 'Norma (opera)'),
		author_override='Franz Liszt (1811–1886); Vincenzo Bellini (1801–1835)',
		date_override='1844',
	),
	CuratedBatch60Item(
		seq=22,
		stem='Sigismond Thalberg - Grand caprice for piano on Hector Berlioz Apotheose Op. 58 (Leipzig Breitkopf & Hartel 1845 first edition title page, Polona Mus.III.108.312)',
		description_en=(
			'First-edition 1845 title page of virtuoso pianist Sigismond Thalberg\'s (1812–1871) "Grand caprice '
			'pour le piano sur la marche de l\'Apothéose de H. Berlioz" Op. 58, published in Leipzig by Breitkopf '
			'& Härtel in 1845; National Library of Poland.'
		),
		categories=('Sheet music', 'Hector Berlioz'),
		author_override='Sigismond Thalberg (1812–1871); Hector Berlioz (1803–1869)',
		date_override='1845',
	),
	CuratedBatch60Item(
		seq=23,
		stem='Konstantin Lyadov - Reminiscences quadrille on Liszt Weber Chopin Henselt Schubert Rossini (Saint Petersburg ca. 1850 illustrated Liszt portrait cover, Polona Mus.III.78.772 Cim.)',
		description_en=(
			'Illustrated Saint Petersburg sheet music cover featuring a portrait medallion of Franz Liszt for Russian '
			'conductor and composer Konstantin Lyadov\'s (1820–1868) piano quadrille "Réminiscences sur Liszt, Weber, '
			'Chopin, Henselt, Schubert, Rossini", ca. 1850; National Library of Poland.'
		),
		categories=('Sheet music', 'Franz Liszt'),
		author_override='Konstantin Lyadov (1820–1868)',
		date_override='ca. 1850',
	),
	CuratedBatch60Item(
		seq=24,
		stem='Friedrich Grutzmacher - Collection de Fantaisies des Operas for violoncello and piano (Leipzig C. F. Peters 1854-1855 title page, Polona Mus.III.84.957)',
		description_en=(
			'Engraved Leipzig C. F. Peters title page of German cellist and composer Friedrich Grützmacher\'s '
			'(1832–1903) "Collection de Fantaisies des Opéras: Pièces pour les Amateurs pour Violoncelle et Piano", '
			'published in 1854–1855; National Library of Poland.'
		),
		categories=('Sheet music', 'Friedrich Grützmacher'),
		author_override='Friedrich Grützmacher (1832–1903)',
		date_override='1854–1855',
	),
	CuratedBatch60Item(
		seq=25,
		stem='Antonin Dvorak - Slavische Tanze Slavonic Dances Op. 46 Book 1 for piano four hands (Berlin N. Simrock 1878 first edition color cover, Polona Mus.III.163.893)',
		description_en=(
			'Iconic red-and-black floral first-edition cover of Czech composer Antonín Dvořák\'s (1841–1904) '
			'"Slavische Tänze für Pianoforte zu vier Händen" (Slavonic Dances), Op. 46, Book 1, published in Berlin '
			'by N. Simrock in 1878; National Library of Poland.'
		),
		categories=('Sheet music', 'Antonín Dvořák'),
		author_override='Antonín Dvořák (1841–1904)',
		date_override='1878',
	),
	CuratedBatch60Item(
		seq=27,
		stem='Johannes Brahms - Danses hongroises Ungarische Tanze Book 1 arranged by Robert Keller (Moscow P. Jurgenson ca. 1880 cover, Polona Mus.III.75.303-1)',
		description_en=(
			'Moscow P. Jurgenson edition cover of Johannes Brahms\'s (1833–1897) "Danses hongroises" (Hungarian '
			'Dances, Book 1) arranged for piano by Robert Keller (1828–1891), published around 1880; National Library '
			'of Poland.'
		),
		categories=('Sheet music', 'Johannes Brahms'),
		author_override='Johannes Brahms (1833–1897); Robert Keller (1828–1891)',
		date_override='ca. 1880',
	),
	CuratedBatch60Item(
		seq=28,
		stem='Louis Kohler after Richard Wagner - Marsch aus Tannhauser Op. 240 (Vienna F. Schreiber ca. 1880 opening score page, Polona Mus.III.87.305)',
		description_en=(
			'Opening engraved piano-score page of Louis Köhler\'s (1820–1886) concert transcription "Marsch aus '
			'Tannhäuser von R. Wagner" Op. 240, published in Vienna by F. Schreiber around 1880; National Library of Poland.'
		),
		categories=('Sheet music', 'Louis Köhler', 'Richard Wagner'),
		author_override='Louis Köhler (1820–1886); Richard Wagner (1813–1883)',
		date_override='ca. 1880',
	),
	CuratedBatch60Item(
		seq=30,
		stem='Franz Schubert - Schubert-Album Sammlung der Lieder Vol. 1 (Leipzig C. F. Peters 1884 embossed crimson and gold cloth binding, Polona Mus.III.66.871)',
		description_en=(
			'Embossed crimson-and-gold publisher cloth binding of Edition Peters\'s "Schubert-Album: Sammlung der '
			'Lieder für eine Singstimme mit Pianofortebegleitung", Volume 1, by Franz Schubert (1797–1828), published '
			'in Leipzig by C. F. Peters in 1884; National Library of Poland.'
		),
		categories=('Sheet music', 'Franz Schubert'),
		author_override='Franz Schubert (1797–1828)',
		date_override='1884',
	),
	CuratedBatch60Item(
		seq=31,
		stem='Edvard Grieg - Poemes lyriques Lyric Pieces Op. 38 No. 1 Berceuse (Warsaw Gebethner & Wolff 1886 opening score page, Polona Mus.III.81.297)',
		description_en=(
			'Opening engraved Warsaw score page of Norwegian composer Edvard Grieg\'s (1843–1907) "Poèmes lyriques" '
			'(Lyric Pieces), Op. 38 No. 1 ("Berceuse"), published by Gebethner & Wolff in 1886; National Library of Poland.'
		),
		categories=('Sheet music', 'Edvard Grieg'),
		author_override='Edvard Grieg (1843–1907)',
		date_override='1886',
	),
	CuratedBatch60Item(
		seq=33,
		stem='Georges Bizet - Vieille chanson text by Charles Millevoye (Paris Choudens ca. 1890 illustrated lithographic song cover, Polona Mus.III.86.165)',
		description_en=(
			'Illustrated Parisian lithographic song cover for French composer Georges Bizet\'s (1838–1875) art song '
			'"Vieille chanson" (poetry by Charles Hubert Millevoye, 1782–1816), published by Choudens in Paris '
			'around 1890; National Library of Poland.'
		),
		categories=('Sheet music', 'Georges Bizet'),
		author_override='Georges Bizet (1838–1875); Charles Hubert Millevoye (1782–1816)',
		date_override='ca. 1890',
	),
	CuratedBatch60Item(
		seq=36,
		stem='Bedrich Smetana arranged by Bernhard Wolff - Polka from Sprzedana Narzeczona The Bartered Bride (Warsaw Echo Muzyczne 1895 cover, Polona Mus.III.85.711)',
		description_en=(
			'Warsaw Echo Muzyczne edition cover of the Polka from Czech composer Bedřich Smetana\'s (1824–1884) '
			'comic opera "Sprzedana Narzeczona" (The Bartered Bride / Prodaná nevěsta), arranged for piano by '
			'Bernhard Wolff (1835–1906), 1895; National Library of Poland.'
		),
		categories=('Sheet music', 'Bedřich Smetana', 'The Bartered Bride'),
		author_override='Bedřich Smetana (1824–1884); Bernhard Wolff (1835–1906)',
		date_override='1895',
	),
	CuratedBatch60Item(
		seq=37,
		stem='Antonin Dvorak - Walc fortepianowy Waltz for piano Op. 54 No. 1 (Warsaw Echo Muzyczne 1895 cover, Polona Mus.III.98.629)',
		description_en=(
			'Warsaw Echo Muzyczne cover of Czech composer Antonín Dvořák\'s (1841–1904) Piano Waltz Op. 54 No. 1 '
			'("Walc fortepianowy"), published by Aleksander Rajchman in Warsaw in 1895; National Library of Poland.'
		),
		categories=('Sheet music', 'Antonín Dvořák'),
		author_override='Antonín Dvořák (1841–1904)',
		date_override='1895',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 60 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 60 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 60 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH60_ITEMS, 1):
		row = meta[item.seq]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=CREATOR_DEATH_YEARS,
			allow_anonymous_override=item.allow_anonymous_override,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order:02d}] #{item.seq} ({oid}): {decision.reason}')
		if dry_run:
			title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
			print(
				f'DRY-RUN [{order:02d}/{len(BATCH60_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH60_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[item.page_index]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=600)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH60_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size
		if max(width, height) < 800:
			raise RuntimeError(f'Unexpectedly small full scan for {oid}: {width}x{height}')

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 60,
				'seq': item.seq,
				'object_id': oid,
				'old_id': rec.old_id,
				'status': 'skipped_sha1',
				'existing_titles': dup_sha1,
				'sha1': sha1,
			})
			save_receipts(receipts)
			continue

		wikitext = commons_ops.build_commons_wikitext(
			rec,
			decision,
			description_en=item.description_en,
			description_be='',
			categories=item.categories,
			page_index=item.page_index,
			use_artwork_template=item.use_artwork_template,
			author_override=item.author_override,
			date_override=item.date_override,
		)
		target_title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
		summary = (
			f'Upload archival public-domain scan from Polona.pl '
			f'({width}×{height} px, {rec.call_number or rec.object_id}): {rec.title}'
		)

		t1 = time.monotonic()
		uploaded = commons_ops.upload_to_commons(local_path, target_title, wikitext, summary)
		dt_up = time.monotonic() - t1
		print(
			f'UPLOADED [{order:02d}/{len(BATCH60_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 60,
			'order': order,
			'seq': item.seq,
			'object_id': oid,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.page_url(item.page_index),
			'commons_title': uploaded['title'],
			'commons_url': uploaded['url'],
			'sha1': uploaded['sha1'],
			'sha256': sha256,
			'width': uploaded['width'],
			'height': uploaded['height'],
			'bytes': uploaded['size'],
			'license': decision.license_wikitext,
			'status': 'uploaded',
		})
		save_receipts(receipts)
		time.sleep(2.0)

	if not dry_run:
		print(f'BATCH 60 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

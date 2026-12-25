'''Download full-resolution IIIF scans and upload Polona.pl Batch 74 (25 verified 1482-1890 incunabula, Renaissance humanism & law, monumental 147-232 MP Baroque maps, and landmark Classical/Romantic music scores: including 1482 Milan Justinian Institutiones & 1485 Nuremberg Koberger Paolo di Castro incunabula, 1537 Lyon Étienne Dolet De re navali, 1544 Basel Justinian, 1551 Basel Joachim Camerarius Commentarii, 1585 Antwerp Plantin Vegetius De Re Militari, 1598 Cologne Roberto Maranta, 1678 Poznań Jesuit Press Jan Noskowic, 1633 147 MP Janssonius Silesia, 1649 174 MP Makowski-Janssonius Grand Duchy of Lithuania, 1684 153 MP Justus Danckerts Novi Belgii [2.3x higher res than Commons], ca. 1735 230 MP Matthäus Seutter Amplissima Ucraniae [7.5x higher res than Commons], ca. 1770 Lotter Grand Duchy of Lithuania, ca. 1820 232 MP Walch XVII Provinces, ca. 1830 Lviv Franz Xaver Wolfgang Mozart Deux Polonaises, and scores by Czerny/Beethoven, Gounod/Bach, Haydn, Brahms Liebestreu & Hungarian Dances, Beethoven Op. 51, Zogbaum, Vieuxtemps/Mozart, Saint-Saëns & Grieg, and Clara Schumann-edited Robert Schumann Lieder) to Wikimedia Commons.

Saves deterministic upload receipts to `batch74_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch74_discovery/meta.json')
FULL_DIR = Path('downloads/batch74_full')
RECEIPTS_PATH = Path('batch74_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Paolo di Castro (1360-ca 1441) Autor': 1441,
	'Dolet, Étienne (1509?-1546)': 1546,
	'Camerarius, Joachim (1500-1574)': 1574,
	'Maranta, Roberto (1476-1530)': 1530,
	'Danckerts, Justus (1635-1701) Autor Wydawca': 1701,
	'Seutter, Matthäus (1678-1756). Autor Wydawca': 1756,
	'Czerny, Carl (1791-1857)': 1857,
	'Mozart, Franz Xaver Wolfgang (1791-1844). Kompozytor': 1844,
	'Gounod, Charles (1818-1893)': 1893,
	'Haydn, Joseph (1732-1809). Kompozytor': 1809,
	'Brahms, Johannes (1833-1897)': 1897,
	'Brahms, Johannes (1833-1897). Kompozytor': 1897,
	'Beethoven, Ludwig van (1770-1827)': 1827,
	'Zogbaum, Gustav (1814-1872)': 1872,
	'Vieuxtemps, Henri (1820-1881). Kompozytor': 1881,
	'Saint-Saëns, Camille (1835-1921)': 1921,
	'Schumann, Robert (1810-1856)': 1856,
}


@dataclass(frozen=True)
class CuratedBatch74Item:
	'''Curated upload specification for one Polona Batch 74 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH74_ITEMS: tuple[CuratedBatch74Item, ...] = (
	CuratedBatch74Item(
		seq=1,
		stem='Iustiniani Institutiones with Glossa ordinaria of Franciscus Accursius (Milan Honate 14 November 1482 illuminated incunabulum leaf, Polona SD Inc.F.1505)',
		description_en=(
			'1482 Milan red-and-black Roman law incunabulum opening leaf (printed by Joannes Antonius de Honate on '
			'14 November 1482) of Emperor Justinian\'s "Institutiones" surrounded by the Glossa ordinaria of '
			'Franciscus Accursius, decorated with a hand-painted coat of arms in the lower margin; National Library '
			'of Poland.'
		),
		categories=('Corpus Iuris Civilis', '1482 books', 'Incunabula'),
		author_override='Emperor Justinian I (482–565); gloss by Franciscus Accursius (ca. 1182–1263)',
		date_override='14 November 1482',
		allow_anonymous_override=True,
	),
	CuratedBatch74Item(
		seq=2,
		stem='Paolo di Castro - Consilia et allegationes edited by Bartholomaeus Cepolla (Nuremberg Anton Koberger October 1485 incunabulum leaf, Polona SD Inc.F.1525)',
		description_en=(
			'October 1485 Nuremberg Gothic incunabulum opening leaf (printed by Anton Koberger) of Italian jurist '
			'Paolo di Castro\'s (1360–1441) "Consilia et allegationes" edited by Bartholomaeus Cepolla, with large '
			'hand-rubricated red initial; National Library of Poland.'
		),
		categories=('1485 books', 'Incunabula', 'Anton Koberger'),
		author_override='Paolo di Castro (1360–1441); edited by Bartholomaeus Cepolla (ca. 1420–1477)',
		date_override='October 1485',
	),
	CuratedBatch74Item(
		seq=4,
		stem='Etienne Dolet - De re navali liber ad Lazarum Bayfium (Lyon Sebastien Gryphe 1537 first edition title page, Polona SD Z.A.77 adl.)',
		description_en=(
			'1537 Lyon Renaissance first-edition title page (printed by Sébastien Gryphe with his griffin printer\'s '
			'device) of French humanist Étienne Dolet\'s (1509–1546) maritime antiquity treatise "De re navali liber '
			'ad Lazarum Bayfium"; National Library of Poland.'
		),
		categories=('Étienne Dolet', '1537 books'),
		author_override='Étienne Dolet (1509–1546)',
		date_override='1537',
	),
	CuratedBatch74Item(
		seq=5,
		stem='Justiniani Augusti Institutionum Libri IIII (Basel Henricus Petri March 1544 Renaissance title page, Polona S7600 I)',
		description_en=(
			'1544 Basel Renaissance title page (printed by Henricus Petri in March 1544) of Emperor Justinian\'s '
			'"Institutionum Libri IIII" with Greek paraphrase references; National Library of Poland.'
		),
		categories=('Corpus Iuris Civilis', '1544 books'),
		author_override='Emperor Justinian I (482–565)',
		date_override='March 1544',
		allow_anonymous_override=True,
	),
	CuratedBatch74Item(
		seq=6,
		stem='Joachim Camerarius - Commentarii utriusque linguae Greek and Latin philology (Basel Johann Herwagen 1551 first edition title page, Polona SD Z.A.121)',
		description_en=(
			'1551 Basel Renaissance first-edition title page (printed by Johann Herwagen) of German classical '
			'scholar Joachim Camerarius the Elder\'s (1500–1574) monumental Greek-Latin lexicon and treatise '
			'"Commentarii utriusque linguae"; National Library of Poland.'
		),
		categories=('Joachim Camerarius', '1551 books'),
		author_override='Joachim Camerarius the Elder (1500–1574)',
		date_override='1551',
	),
	CuratedBatch74Item(
		seq=7,
		stem='Flavius Vegetius Renatus - De Re Militari Libri Quatuor (Antwerp Christophe Plantin 1585 title page with compass device, Polona BK II 451)',
		description_en=(
			'1585 Antwerp Renaissance title page (printed by Christophe Plantin with his Labore et Constantia golden '
			'compass woodcut device) of Roman military writer Flavius Vegetius Renatus\'s classic treatise "De Re '
			'Militari Libri Quatuor"; Kórnik Library / Polona.'
		),
		categories=('Publius Flavius Vegetius Renatus', '1585 books', 'Christophe Plantin'),
		author_override='Publius Flavius Vegetius Renatus (4th–5th century)',
		date_override='1585',
		allow_anonymous_override=True,
	),
	CuratedBatch74Item(
		seq=8,
		stem='Roberto Maranta - Consilia Sive Responsa legal treatises (Cologne Johann Gymnich 1598 title page, Polona BJ Bien. K. VI. 7)',
		description_en=(
			'1598 Cologne Renaissance title page (printed by Johann Gymnich with unicorn printer\'s device) of '
			'Italian jurist Roberto Maranta\'s (1476–1530) "Consilia Sive Responsa"; Jagiellonian Library, Kraków.'
		),
		categories=('1598 books', 'Biblioteka Jagiellońska'),
		author_override='Roberto Maranta (1476–1530)',
		date_override='1598',
	),
	CuratedBatch74Item(
		seq=10,
		stem='Jan Noskowic - Methodus Practica Catechizandi Rudes De Symbolo Fidei (Poznan Jesuit Press 1678 title page, Polona BJ St. Dr. 36500 I)',
		description_en=(
			'1678 Poznań Baroque title page (printed by the Jesuit Press) of Polish theologian Jan Noskowic\'s '
			'(ca. 1606–ca. 1690) pastoral manual "Methodus Practica Catechizandi Rudes De Symbolo Fidei"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('1678 books', 'Biblioteka Jagiellońska'),
		author_override='Jan Noskowic (17th century)',
		date_override='1678',
		allow_anonymous_override=True,
	),
	CuratedBatch74Item(
		seq=11,
		stem='Jan Janssonius - Silesiae Ducatus nova et accurata descriptio (Amsterdam 1633 147 MP Baroque map of Silesia, Polona ZZK 18 626)',
		description_en=(
			'Monumental 147 MP 1633 Amsterdam copperplate map "Silesiae Ducatus nova et accurata descriptio" '
			'published by Dutch cartographer Jan Janssonius (1588–1664); National Library of Poland.'
		),
		categories=('Jan Janssonius', 'Old maps of Silesia'),
		author_override='Jan Janssonius (1588–1664)',
		date_override='1633',
		allow_anonymous_override=True,
	),
	CuratedBatch74Item(
		seq=12,
		stem='Tomasz Makowski and Jan Janssonius - Magni Ducatus Lithuaniae Radziwill map (Amsterdam 1649 174 MP hand-colored Baroque map, Polona M-2037)',
		description_en=(
			'Monumental 174 MP 1649 Amsterdam hand-colored edition by Jan Janssonius of the celebrated Radziwiłł '
			'map of the Grand Duchy of Lithuania ("Magni Ducatus Lithuaniae caeterarumque regionum illi '
			'adiacentium exacta descriptio") surveyed by Tomasz Makowski, including the Dnieper River inset; '
			'National Library of Poland.'
		),
		categories=('Jan Janssonius', 'Old maps of Lithuania', 'Old maps of Belarus'),
		author_override='Tomasz Makowski (16th–17th century); Jan Janssonius (1588–1664)',
		date_override='1649',
		allow_anonymous_override=True,
	),
	CuratedBatch74Item(
		seq=13,
		stem='Justus Danckerts - Novi Belgii Novaeque Angliae nec non Pennsylvaniae et partis Virginiae tabula with New York view (Amsterdam 1684 153 MP map, Polona ZZK 15 101)',
		description_en=(
			'Monumental 153 MP 1684 Amsterdam hand-colored copperplate map by Dutch cartographer Justus Danckerts '
			'(1635–1701): "Novi Belgii Novaeque Angliae nec non Pennsylvaniae et partis Virginiae tabula", featuring '
			'the celebrated early engraved panoramic view of New York ("Nieuw Yorck, eertys genaemt Nieuw '
			'Amsterdam") in the lower cartouche; National Library of Poland.'
		),
		categories=('Justus Danckerts', 'New Netherland', 'Old maps of New York (state)'),
		author_override='Justus Danckerts (1635–1701)',
		date_override='1684',
	),
	CuratedBatch74Item(
		seq=14,
		stem='Matthaus Seutter - Amplissima Ucraniae regio Palatinatus Kioviensem et Braclaviensem complectens (Augsburg ca. 1735 230 MP hand-colored Baroque map, Polona ZZK 6 672)',
		description_en=(
			'Monumental 230 MP ca. 1735 Augsburg hand-colored copperplate map of Ukraine ("Amplissima Ucraniae '
			'regio, Palatinatus Kioviensem et Braclaviensem complectens") by Imperial Geographer Matthäus Seutter '
			'(1678–1756), featuring an allegorical Cossack and Tatar cartouche; National Library of Poland.'
		),
		categories=('Matthäus Seutter', 'Maps by Matthäus Seutter', 'Old maps of Ukraine'),
		author_override='Matthäus Seutter (1678–1756)',
		date_override='ca. 1735',
	),
	CuratedBatch74Item(
		seq=15,
		stem='Tobias Conrad Lotter - Magnus Ducatus Lithuania in suos Palatinatus et Castellanias divisa (Augsburg ca. 1770 32 MP hand-colored map, Polona ZZK 1 585)',
		description_en=(
			'ca. 1770 Augsburg hand-colored copperplate map of the Grand Duchy of Lithuania and Belarus ("Magnus '
			'Ducatus Lithuania in suos Palatinatus et Castellanias divisa") published by Tobias Conrad Lotter '
			'(1717–1777); National Library of Poland.'
		),
		categories=('Tobias Conrad Lotter', 'Maps by Tobias Conrad Lotter', 'Old maps of Lithuania', 'Old maps of Belarus'),
		author_override='Tobias Conrad Lotter (1717–1777)',
		date_override='ca. 1770',
		allow_anonymous_override=True,
	),
	CuratedBatch74Item(
		seq=16,
		stem='Johannes Walch - XVII Provinciae Belgii Low Countries (Augsburg ca. 1820 232 MP hand-colored map, Polona ZZK 4 012)',
		description_en=(
			'Monumental 232 MP ca. 1820 Augsburg hand-colored engraved map of the Seventeen Provinces of the Low '
			'Countries ("XVII Provinciae Belgii") published by Johannes Walch (1757–1815) / Kunstverlag des J. '
			'Walch; National Library of Poland.'
		),
		categories=('Old maps of the Netherlands', 'Old maps of Belgium'),
		author_override='Kunstverlag des J. Walch, Augsburg (ca. 1820)',
		date_override='ca. 1820',
		allow_anonymous_override=True,
	),
	CuratedBatch74Item(
		seq=17,
		stem='Carl Czerny - Variationen uber den beliebten Sehnsuchts Walzer von L. van Beethoven (Heidelberg Wilhelm Thiese ca. 1830 lithographed title page, Polona Mus.III.162.540)',
		description_en=(
			'ca. 1830 Heidelberg lithographed title page (published by Wilhelm Thiese) of Austrian pianist-composer '
			'Carl Czerny\'s (1791–1857) piano variations on the "Sehnsuchts-Walzer" attributed to Ludwig van '
			'Beethoven; National Library of Poland.'
		),
		categories=('Carl Czerny', 'Ludwig van Beethoven', 'Sheet music'),
		author_override='Carl Czerny (1791–1857)',
		date_override='ca. 1830',
	),
	CuratedBatch74Item(
		seq=18,
		stem='Franz Xaver Wolfgang Mozart - Deux Polonaises pour le Piano-Forte dedicated to Countess Glogowska nee Stadnicka (Lviv Piller ca. 1830 26 MP lifetime title page, Polona Mus.III.127.182 Cim.)',
		description_en=(
			'Rare 26 MP ca. 1830 Lviv (Léopol) lithographed lifetime first-edition title page (printed by Piller) of '
			'Franz Xaver Wolfgang Mozart\'s (1791–1844, youngest son of Wolfgang Amadeus Mozart, resident in Lviv) '
			'"Deux Polonaises pour le Piano-Forte", dedicated to Countess Głogowska née Stadnicka; National Library '
			'of Poland.'
		),
		categories=('Franz Xaver Wolfgang Mozart', 'Sheet music'),
		author_override='Franz Xaver Wolfgang Mozart (1791–1844)',
		date_override='ca. 1830',
	),
	CuratedBatch74Item(
		seq=20,
		stem='Charles Gounod after Johann Sebastian Bach - Meditation sur le 1er prelude de S. Bach (ca. 1851 early engraved score page, Polona Mus.III.80.695 Cim.)',
		description_en=(
			'Early ca. 1851 engraved score page of French composer Charles Gounod\'s (1818–1893) celebrated '
			'"Méditation sur le 1er prélude de S. Bach" (later adapted as the famous Bach/Gounod "Ave Maria"); '
			'National Library of Poland.'
		),
		categories=('Charles Gounod', 'Sheet music'),
		author_override='Charles Gounod (1818–1893); after Johann Sebastian Bach (1685–1750)',
		date_override='ca. 1851',
	),
	CuratedBatch74Item(
		seq=21,
		stem='Joseph Haydn - Sinfonies No. 5 in G major Hob. I 100 arranged for piano four hands (Berlin Bote and Bock 1853 50 MP ornamental title page, Polona Mus.III.83.602)',
		description_en=(
			'49.5 MP 1853 Berlin ornamental series cover ("Collection d\'Oeuvres Classiques", published by Bote & '
			'Bock) for Joseph Haydn\'s (1732–1809) Symphony No. 100 in G major ("Military", Hob. I:100) arranged for '
			'piano four hands; National Library of Poland.'
		),
		categories=('Joseph Haydn', 'Sheet music'),
		author_override='Joseph Haydn (1732–1809)',
		date_override='1853',
	),
	CuratedBatch74Item(
		seq=22,
		stem='Johannes Brahms - Liebestreu Op. 3 No. 1 for voice and piano (Leipzig Breitkopf and Hartel ca. 1865 lifetime score page, Polona Mus.III.146.517)',
		description_en=(
			'ca. 1865 Leipzig lifetime edition score page (published by Breitkopf & Härtel) of Johannes Brahms\'s '
			'(1833–1897) celebrated art song "Liebestreu", Op. 3 No. 1, on a poem by Robert Reinick; National '
			'Library of Poland.'
		),
		categories=('Johannes Brahms', 'Sheet music'),
		author_override='Johannes Brahms (1833–1897)',
		date_override='ca. 1865',
	),
	CuratedBatch74Item(
		seq=24,
		stem='Ludwig van Beethoven - Rondo in G major Op. 51 No. 2 Classische Compositionen (Langensalza Hermann Beyer ca. 1870 cover, Polona Mus.III.98.360)',
		description_en=(
			'ca. 1870 Langensalza edition cover ("Classische Compositionen von Clementi, Haydn, Mozart, Beethoven", '
			'published by Hermann Beyer) for Ludwig van Beethoven\'s (1770–1827) Rondo in G major, Op. 51 No. 2; '
			'National Library of Poland.'
		),
		categories=('Ludwig van Beethoven', 'Sheet music'),
		author_override='Ludwig van Beethoven (1770–1827)',
		date_override='ca. 1870',
	),
	CuratedBatch74Item(
		seq=25,
		stem='Gustav Zogbaum after Johann Sebastian Bach - Meditation sur le 1er prelude de S. Bach Op. 70 (Warsaw J. Kaufmann 1870 score page, Polona Mus.III.162.097 Cim.)',
		description_en=(
			'1870 Warsaw lifetime score page (published by J. Kaufmann) of German-born composer Gustav Zogbaum\'s '
			'(1814–1872) "Méditation sur le 1er prélude de S. Bach", Op. 70; National Library of Poland.'
		),
		categories=('Sheet music',),
		author_override='Gustav Zogbaum (1814–1872)',
		date_override='1870',
	),
	CuratedBatch74Item(
		seq=26,
		stem='Henri Vieuxtemps after Wolfgang Amadeus Mozart - Six Morceaux de salon No. 6 Larghetto for violin and piano (Philadelphia J. Schuberth ca. 1880 lifetime score page, Polona Mus.III.121.146-6)',
		description_en=(
			'ca. 1880 Philadelphia lifetime score page (published by J. Schuberth & Co.) of Belgian violin virtuoso '
			'Henri Vieuxtemps\'s (1820–1881) transcription of the Larghetto from Wolfgang Amadeus Mozart\'s Clarinet '
			'Quintet K. 581 for violin and piano; National Library of Poland.'
		),
		categories=('Henri Vieuxtemps', 'Sheet music'),
		author_override='Henri Vieuxtemps (1820–1881); after Wolfgang Amadeus Mozart (1756–1791)',
		date_override='ca. 1880',
	),
	CuratedBatch74Item(
		seq=27,
		stem='Camille Saint-Saens Gavotte Op. 23 and Edvard Grieg Anitra Dance Echo Muzyczne supplement (Warsaw 1888 ornamental cover, Polona Mus.III.161.685)',
		description_en=(
			'1888 Warsaw ornamental music supplement cover of "Echo Muzyczne, Teatralne i Artystyczne" featuring '
			'Camille Saint-Saëns\'s (1835–1921) Gavotte Op. 23 ("Gawot") and Edvard Grieg\'s (1843–1907) "Anitra\'s '
			'Dance" ("Taniec Anitry") from "Peer Gynt"; National Library of Poland.'
		),
		categories=('Camille Saint-Saëns', 'Edvard Grieg', 'Sheet music'),
		author_override='Camille Saint-Saëns (1835–1921); Edvard Grieg (1843–1907)',
		date_override='1888',
	),
	CuratedBatch74Item(
		seq=28,
		stem='Robert Schumann edited by Clara Schumann - Samtliche Lieder und Gesange Vol. 1 (Leipzig Breitkopf and Hartel ca. 1890 cover, Polona Mus.II.23.241-1)',
		description_en=(
			'ca. 1890 Leipzig edition cover (published by Breitkopf & Härtel) of "Sämtliche Lieder und Gesänge für '
			'eine Singstimme mit Begleitung des Pianoforte" Vol. 1 by Robert Schumann (1810–1856), critically edited '
			'by Clara Schumann (1819–1896); National Library of Poland.'
		),
		categories=('Robert Schumann', 'Clara Schumann', 'Sheet music'),
		author_override='Robert Schumann (1810–1856); edited by Clara Schumann (1819–1896)',
		date_override='ca. 1890',
	),
	CuratedBatch74Item(
		seq=30,
		stem='Johannes Brahms - Ungarische Tanze Hungarian Dances Book 2 Nos. 6-10 for solo piano (Moscow P. Jurgenson ca. 1890 lifetime score page, Polona Mus.III.97.210)',
		description_en=(
			'ca. 1890 Moscow lifetime score page (published by P. Jurgenson) of Johannes Brahms\'s (1833–1897) '
			'Hungarian Dances ("Ungarische Tänze / Danses hongroises"), Book 2, opening with Dance No. 6; National '
			'Library of Poland.'
		),
		categories=('Johannes Brahms', 'Sheet music'),
		author_override='Johannes Brahms (1833–1897)',
		date_override='ca. 1890',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 74 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 74 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 74 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH74_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH74_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH74_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH74_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 74,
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
			f'UPLOADED [{order:02d}/{len(BATCH74_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 74,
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
		print(f'BATCH 74 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

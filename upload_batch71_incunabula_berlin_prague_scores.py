'''Download full-resolution IIIF scans and upload Polona.pl Batch 71 (24 verified 1492-1891 incunabula, Renaissance diplomacy, Baroque Berlin & Prussia maps, 1848 Prague Slavic Congress broadside, historic Lviv/Kraków posters, and 1841-1890 Classical/Romantic & Polish opera scores: including 1492 Venice Francesco Filelfo Epistolae, 1497 Leipzig Konrad Wimpina Oratio invocatoria, 1573 Paris François Baudouin De Legatione Polonica to Jan Zamoyski, 1757 London 65 MP Baltic/Prussia map, 1758 Berlin 112.6 MP six-city plan with panoramic Berlin skyline, 1780 Nuremberg 182 MP Güssefeld Brandenburg & Pomerania map, 1848 Prague Slavic Congress program, 1860 Lviv 125 MP Town Hall art exhibition poster, 1866 Kraków Offenbach Un mari à la porte & 1876 Kraków Johann Strauss II Indigo posters, 1880 Sukiennice & 1885/1891 Kraków concert programs, and scores by Diabelli/Verdi, Thalberg/Donizetti, Prudent/Bellini, Moniuszko lifetime Marzenie & Halka, Ketterer/Gounod, Bellini Norma, Osborne/Verdi, Schubert/Dubuque, and Liszt/Gounod Faust) to Wikimedia Commons.

Saves deterministic upload receipts to `batch71_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch71_discovery/meta.json')
FULL_DIR = Path('downloads/batch71_full')
RECEIPTS_PATH = Path('batch71_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Filelfo, Francesco (1398-1481) Autor': 1481,
	'Wimpina, Konrad (1460/64-1531)': 1531,
	'Bauduin, François (1520-1573)': 1573,
	'Güssefeld, Franz Ludwig (1744-1807)': 1807,
	'Diabelli, Anton (1781-1858)': 1858,
	'Thalberg, Sigismond (1812-1871)': 1871,
	'Prudent, Emile (1817-1863) Kompozytor': 1863,
	'Moniuszko, Stanisław (1819-1872)': 1872,
	'Ketterer, Eugène (1831-1870). Kompozytor': 1870,
	'Bellini, Vincenzo (1801-1835)': 1835,
	'Osborne, George Alexander (1806-1893)': 1893,
	'Schubert, Franz (1797-1828)': 1828,
	'Liszt, Ferenc (1811-1886). Kompozytor': 1886,
}


@dataclass(frozen=True)
class CuratedBatch71Item:
	'''Curated upload specification for one Polona Batch 71 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH71_ITEMS: tuple[CuratedBatch71Item, ...] = (
	CuratedBatch71Item(
		seq=1,
		stem='Francesco Filelfo - Epistolae (Venice Philippus Pincius 5 September 1492 incunabulum opening leaf, Polona SD Inc.F.1100)',
		description_en=(
			'1492 Venetian incunabulum opening leaf (printed by Philippus Pincius on 5 September 1492) of Italian '
			'Renaissance humanist Francesco Filelfo\'s (1398–1481) collected Latin letters ("Epistolae"), with '
			'hand-rubricated red headings and initial; National Library of Poland.'
		),
		categories=('Francesco Filelfo', '1492 books', 'Incunabula'),
		author_override='Francesco Filelfo (1398–1481)',
		date_override='5 September 1492',
	),
	CuratedBatch71Item(
		seq=2,
		stem='Konrad Wimpina - Oratio invocatoria in missa quodlibet Lipsiensi (Leipzig Martin Landsberg 1497 incunabulum title page, Polona BJ St. Dr. Inc. 161)',
		description_en=(
			'1497 Leipzig Gothic incunabulum title page (printed by Martin Landsberg) of German humanist and '
			'theologian Konrad Wimpina\'s (ca. 1465–1531) University of Leipzig quodlibet disputation address '
			'"Oratio invocatoria in missa quodlibet Lipsiensi", with contemporary manuscript annotations; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('Konrad Wimpina', '1497 books', 'Incunabula', 'Biblioteka Jagiellońska'),
		author_override='Konrad Wimpina (ca. 1465–1531)',
		date_override='1497',
	),
	CuratedBatch71Item(
		seq=3,
		stem='Epistolae magni Turci etc edited by Laudivius Zacchia (Venice Otinus de Luna ca. 1500 incunabulum opening leaf, Polona SD Inc.Qu.32)',
		description_en=(
			'ca. 1500 Venetian incunabulum opening leaf (printed by Otinus de Luna) of the celebrated Renaissance '
			'epistolary anthology "Epistolae magni Turci" (letters attributed to Ottoman Sultan Mehmed II, edited '
			'by Laudivius Zacchia / Laudivius Hierosolymitanus) alongside letters of Diogenes and Hippocrates; '
			'National Library of Poland.'
		),
		categories=('1500 books', 'Incunabula', 'Mehmed II'),
		author_override='Laudivius Zacchia (Laudivius Hierosolymitanus, 15th century)',
		date_override='ca. 1500',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=6,
		stem='Francois Baudouin - De Legatione Polonica Oratio to Jan Zamoyski (Paris Pierre L Huillier 1573 first edition title page, Polona BJ St. Dr. Cim. 5382)',
		description_en=(
			'1573 Paris Renaissance title page (printed by Pierre L\'Huillier) of French jurist and historian '
			'François Baudouin\'s (1520–1573) diplomatic oration "De Legatione Polonica Oratio" addressed to Polish '
			'envoy Jan Zamoyski during the Polish royal delegation offering the crown to Henry of Valois; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('François Baudouin', '1573 books', 'Jan Zamoyski', 'Biblioteka Jagiellońska'),
		author_override='François Baudouin (1520–1573)',
		date_override='1573',
	),
	CuratedBatch71Item(
		seq=8,
		stem='A New and Accurate Map of the Kingdom of Prussia Pomerania Courland and the Baltic Sea (London J. Hinton 1757 65 MP hand-colored map, Polona ZZK 37 145)',
		description_en=(
			'1757 65 MP hand-colored English copperplate map published in London by John Hinton: "A New and Accurate '
			'Map of the Kingdom of Prussia, Pomerania, Courland, & the adjacent Parts bordering on the Baltic Sea"; '
			'National Library of Poland.'
		),
		categories=('Old maps of Prussia', 'Old maps of Pomerania', 'Old maps of Courland'),
		author_override='John Hinton (London publisher, 1757)',
		date_override='1757',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=9,
		stem='Plan von den Sechs Stadten der Konigl. Residenz Berlin with panoramic skyline and Brandenburg inset maps (Berlin 1758 113 MP Baroque plan, Polona ZZK 6 660)',
		description_en=(
			'Monumental 113 MP 1758 Berlin Baroque composite engraving "Plan von den Sechs Städten der Königl. und '
			'Churf. Residenz Berlin", combining a detailed street plan of Berlin with a full-width panoramic '
			'skyline view across the top and four hand-colored regional inset maps of Brandenburg and Prussia along '
			'the bottom; National Library of Poland.'
		),
		categories=('Old maps of Berlin', 'Old maps of Brandenburg', 'Old maps of Prussia'),
		author_override='Anonymous (Berlin engraver, 1758)',
		date_override='1758',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=10,
		stem='Franz Ludwig Gussefeld - Der nordliche Theil des Ober Sachsischen Kreises Brandenburg and Pommern (Nuremberg Homann Heirs 1780 182 MP map, Polona ZZK 6 964)',
		description_en=(
			'Monumental 182 MP 1780 Nuremberg hand-colored copperplate map by German cartographer Franz Ludwig '
			'Güssefeld (1744–1807), published by Homann Heirs (Homannsche Erben): "Der nördliche Theil des Ober '
			'Sächsischen Kreises oder die Mark Brandenburg und das Herzogthum Pommern"; National Library of Poland.'
		),
		categories=('Franz Ludwig Güssefeld', 'Maps by Homannsche Erben', 'Old maps of Brandenburg', 'Old maps of Pomerania'),
		author_override='Franz Ludwig Güssefeld (1744–1807)',
		date_override='1780',
	),
	CuratedBatch71Item(
		seq=11,
		stem='Prague Slavic Congress 1848 Polish program broadside Program przedmiotow ktore maja byc roztrzane na zjezdzie slowianskim (Prague Haase 1848, Polona DZS IIA 4)',
		description_en=(
			'Original 1848 Spring of Nations printed Polish-language program broadside of the Prague Slavic Congress '
			'("Program przedmiotów, które mają być roztrząsane na zjeździe słowiańskim"), printed in Prague by '
			'Gottlieb Haase Sons (Drukarnia synów Bogumiła Haase) in 1848; National Library of Poland.'
		),
		categories=('1848 in Bohemia', 'Revolutions of 1848', '1848 books'),
		author_override='Prague Slavic Congress (1848)',
		date_override='1848',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=12,
		stem='Odnowiona wystawa obrazow w sali ratuszowej Lviv Town Hall art exhibition poster (Lviv 1860 125 MP red-printed poster, Polona 224653 IV 152)',
		description_en=(
			'Monumental 125 MP 1860 red-printed Polish exhibition poster announcing the renewed painting exhibition '
			'at the Lviv Town Hall ("Odnowiona wystawa obrazów w sali ratuszowej otwarta codziennie aż do 5. lipca '
			'1860"); National Library of Poland.'
		),
		categories=('Lviv in the 1860s', '1860 posters', 'Posters of Poland'),
		author_override='Anonymous (1860 Lviv printer)',
		date_override='1860',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=14,
		stem='Jacques Offenbach - Maz za drzwiami Un mari a la porte Krakow Polish premiere poster (Krakow 22 May 1866 red-and-black playbill, Polona DZS XIXA 7)',
		description_en=(
			'1866 Kraków red-and-black theatrical playbill (printed by Drukarnia "Czasu") announcing the first '
			'Kraków performance on 22 May 1866 at the Polish Theatre (C. K. Teatr Polski w Krakowie) of Jacques '
			'Offenbach\'s one-act opéra bouffe "Mąż za drzwiami" ("Un mari à la porte") alongside "Niema męża w '
			'domu"; National Library of Poland.'
		),
		categories=('Posters of Kraków', 'Opera posters', 'Jacques Offenbach'),
		author_override='C. K. Teatr Polski w Krakowie (1866)',
		date_override='22 May 1866',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=15,
		stem='Johann Strauss II Indigo and Offenbach Les Brigands Letni Teatr Krakowski benefit poster for Rufin Morozowicz (Krakow 16 September 1876 playbill, Polona DZS XIXA 5)',
		description_en=(
			'1876 Kraków red-printed theatrical playbill (Letni Teatr Krakowski, 16 September 1876) announcing a '
			'benefit evening for actor Rufin Morozowicz featuring Johann Strauss II\'s operetta "Indigo" ("Indigo '
			'und die vierzig Räuber") and Jacques Offenbach\'s "Rozbójnicy" ("Les Brigands"); National Library of '
			'Poland.'
		),
		categories=('Posters of Kraków', 'Opera posters', 'Johann Strauss II', 'Jacques Offenbach'),
		author_override='Letni Teatr Krakowski (1876)',
		date_override='16 September 1876',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=16,
		stem='Program muzyki obiadowej w Sukiennicach Krakow Cloth Hall concert program (Krakow 20 May 1880 blue handbill, Polona DZS XIXA 5)',
		description_en=(
			'1880 blue-paper Kraków concert handbill ("Program muzyki obiadowej w Sukiennicach dnia 20 maja 1880 '
			'roku", printed by W. Kornecki) listing works by Chopin, Mendelssohn, Johann Strauss, Moniuszko, and '
			'Wieniawski performed at the Kraków Cloth Hall; National Library of Poland.'
		),
		categories=('Posters of Kraków', 'Concert posters', 'Sukiennice'),
		author_override='W. Kornecki press, Kraków (1880)',
		date_override='20 May 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=17,
		stem='Koncert Wincentego Singera w Sali Redutowej Krakow concert handbill (Krakow 20 March 1885 program, Polona DZS XIXA 5)',
		description_en=(
			'1885 Kraków concert handbill (printed by Józef Fischer) announcing Wincenty Singer\'s concert on 20 '
			'March 1885 at the Sala Redutowa with the Kraków orchestra, performing Beethoven, Chopin, Weber, '
			'Schumann, Mendelssohn, Moniuszko, and Wagner; National Library of Poland.'
		),
		categories=('Posters of Kraków', 'Concert posters'),
		author_override='Józef Fischer press, Kraków (1885)',
		date_override='20 March 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=18,
		stem='Koncert Dolores Lochocki-Bochollinger i Wladyslawa Zelenskiego w Sali Towarzystwa Muzycznego (Krakow 25 February 1891 program, Polona DZS XIXA 5)',
		description_en=(
			'1891 Kraków Musical Society concert handbill (printed by Drukarnia "Czasu") for 25 February 1891 '
			'featuring singer Dolores Lochocki-Bochollinger and Polish composer Władysław Żeleński; National '
			'Library of Poland.'
		),
		categories=('Posters of Kraków', 'Concert posters'),
		author_override='Towarzystwo Muzyczne w Krakowie (1891)',
		date_override='25 February 1891',
		allow_anonymous_override=True,
	),
	CuratedBatch71Item(
		seq=19,
		stem='Anton Diabelli after Giuseppe Verdi - Favorit-Melodien aus der Oper Ernani for piano four hands (Vienna A. Diabelli ca. 1844-1850 title page, Polona Mus.III.96.790)',
		description_en=(
			'Mid-19th-century Vienna lithographed title page (published by Anton Diabelli & Co.) of Austrian '
			'composer-publisher Anton Diabelli\'s (1781–1858) four-hand piano arrangement "Favorit-Melodien aus der '
			'Oper Ernani von G. Verdi"; National Library of Poland.'
		),
		categories=('Anton Diabelli', 'Ernani (opera)', 'Giuseppe Verdi', 'Sheet music'),
		author_override='Anton Diabelli (1781–1858); after Giuseppe Verdi (1813–1901)',
		date_override='ca. 1844–1850',
	),
	CuratedBatch71Item(
		seq=20,
		stem='Sigismond Thalberg after Gaetano Donizetti - Andante final de Lucia di Lammermoor Op. 44 (Vienna P. Mechetti 1841 red-bordered title page, Polona Mus.III.153.820)',
		description_en=(
			'1841 Vienna ornamental red-bordered first-edition title page (published by Pietro Mechetti) of virtuoso '
			'pianist Sigismond Thalberg\'s (1812–1871) celebrated piano transcription "Andante final de Lucia di '
			'Lammermoor de G. Donizetti, varié pour le piano", Op. 44; National Library of Poland.'
		),
		categories=('Sigismund Thalberg', 'Lucia di Lammermoor', 'Sheet music'),
		author_override='Sigismond Thalberg (1812–1871); after Gaetano Donizetti (1797–1848)',
		date_override='1841',
	),
	CuratedBatch71Item(
		seq=23,
		stem='Emile Prudent after Vincenzo Bellini - Caprice-Etude de concert sur La Sonnambula (Mainz B. Schott 1845-1846 title page, Polona Mus.III.96.028)',
		description_en=(
			'1845–1846 Mainz lithographed title page (published by B. Schott\'s Söhne) of French pianist-composer '
			'Émile Prudent\'s (1817–1863) virtuoso concert study "Caprice-Étude de concert sur La Sonnambula de '
			'Bellini"; National Library of Poland.'
		),
		categories=('Émile Prudent', 'La sonnambula', 'Vincenzo Bellini', 'Sheet music'),
		author_override='Émile Prudent (1817–1863); after Vincenzo Bellini (1801–1835)',
		date_override='1845–1846',
	),
	CuratedBatch71Item(
		seq=25,
		stem='Stanislaw Moniuszko - Marzenie song for voice and piano (Vilnius Jozef Zawadzki 1855 lifetime edition score page, Polona Mus.III.63.115-11)',
		description_en=(
			'1855 Vilnius lifetime first-edition score page (published by Józef Zawadzki, lithographed in Leipzig by '
			'C. G. Röder) of Polish composer Stanisław Moniuszko\'s (1819–1872) art song "Marzenie"; National '
			'Library of Poland.'
		),
		categories=('Stanisław Moniuszko', 'Sheet music'),
		author_override='Stanisław Moniuszko (1819–1872)',
		date_override='1855',
	),
	CuratedBatch71Item(
		seq=26,
		stem='Stanislaw Moniuszko - Halka opera in four acts No. 7 Recit. i aria Gdyby rannem slonkiem (Warsaw G. Gebethner and Co. 1857-1860 early vocal score cover, Polona Mus.III.63.178-7)',
		description_en=(
			'Early 1857–1860 Warsaw lifetime vocal score cover (published by G. Gebethner & Co. around the 1858 '
			'Warsaw four-act premiere) of Stanisław Moniuszko\'s (1819–1872) national opera "Halka", No. 7 '
			'"Recit. i aria: Gdyby rannem słonkiem"; National Library of Poland.'
		),
		categories=('Stanisław Moniuszko', 'Halka', 'Sheet music'),
		author_override='Stanisław Moniuszko (1819–1872)',
		date_override='1857–1860',
	),
	CuratedBatch71Item(
		seq=27,
		stem='Eugene Ketterer after Charles Gounod - Au printemps melodie for piano Op. 275 (Paris Choudens ca. 1870 engraved score page, Polona Mus.III.88.079)',
		description_en=(
			'ca. 1870 Paris engraved score page (published by Choudens) of French pianist-composer Eugène Ketterer\'s '
			'(1831–1870) piano transcription "Au printemps" (Op. 275) after Charles Gounod\'s song; National Library '
			'of Poland.'
		),
		categories=('Eugène Ketterer', 'Charles Gounod', 'Sheet music'),
		author_override='Eugène Ketterer (1831–1870); after Charles Gounod (1818–1893)',
		date_override='ca. 1870',
	),
	CuratedBatch71Item(
		seq=29,
		stem='Vincenzo Bellini - Cavatine from Norma (Warsaw Gebethner and Wolff ca. 1880 engraved score page, Polona Mus.III.147.739)',
		description_en=(
			'ca. 1880 Warsaw edition engraved score page (published by Gebethner & Wolff) of the opening Cavatine '
			'from Italian composer Vincenzo Bellini\'s (1801–1835) bel canto opera "Norma"; National Library of '
			'Poland.'
		),
		categories=('Vincenzo Bellini', 'Norma (opera)', 'Sheet music'),
		author_override='Vincenzo Bellini (1801–1835)',
		date_override='ca. 1880',
	),
	CuratedBatch71Item(
		seq=30,
		stem='George Alexander Osborne after Giuseppe Verdi - Ah che la morte and Miserere from Il Trovatore (Mainz B. Schott ca. 1880 score page, Polona Mus.III.70.041)',
		description_en=(
			'ca. 1880 Mainz edition piano score page (published by B. Schott\'s Söhne) of Irish pianist-composer '
			'George Alexander Osborne\'s (1806–1893) transcription of "Ah che la morte" and the "Miserere" from '
			'Giuseppe Verdi\'s opera "Il trovatore"; National Library of Poland.'
		),
		categories=('George Alexander Osborne', 'Il trovatore', 'Giuseppe Verdi', 'Sheet music'),
		author_override='George Alexander Osborne (1806–1893); after Giuseppe Verdi (1813–1901)',
		date_override='ca. 1880',
	),
	CuratedBatch71Item(
		seq=31,
		stem='Franz Schubert arranged by Alexander Dubuque - 30 Lieder Schwanengesang Nr. 5 Aufenthalt (Moscow P. Jurgenson ca. 1890 blue-bordered cover, Polona Mus.III.96.138)',
		description_en=(
			'ca. 1890 Moscow blue-bordered series cover (published by P. Jurgenson) for "30 Lieder von Franz '
			'Schubert für das Pianoforte übertragen von Alexander Dubuque" (1812–1898), containing "Schwanengesang" '
			'No. 5 "Aufenthalt"; National Library of Poland.'
		),
		categories=('Franz Schubert', 'Sheet music'),
		author_override='Franz Schubert (1797–1828); arranged by Alexander Dubuque (1812–1898)',
		date_override='ca. 1890',
	),
	CuratedBatch71Item(
		seq=32,
		stem='Franz Liszt after Charles Gounod - Valse de l Opera Faust S. 407 Recueil de compositions celebres (Moscow P. Jurgenson ca. 1890 cover, Polona Mus.III.85.986)',
		description_en=(
			'ca. 1890 Moscow series cover ("Recueil de compositions célèbres pour le piano", published by P. '
			'Jurgenson) for Franz Liszt\'s (1811–1886) concert paraphrase "Valse de l\'opéra Faust de Gounod" '
			'(S. 407); National Library of Poland.'
		),
		categories=('Franz Liszt', 'Faust (opera)', 'Charles Gounod', 'Sheet music'),
		author_override='Franz Liszt (1811–1886); after Charles Gounod (1818–1893)',
		date_override='ca. 1890',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 71 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 71 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 71 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH71_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH71_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH71_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH71_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 71,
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
			f'UPLOADED [{order:02d}/{len(BATCH71_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 71,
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
		print(f'BATCH 71 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

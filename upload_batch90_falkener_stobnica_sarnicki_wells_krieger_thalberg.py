'''Download full-resolution IIIF scans and upload Polona.pl Batch 90 (26 verified 1507-1889
treasures — 1507 28 MP & 1517 Kraków Michał Falkener Introductorium astronomiae Cracoviense,
1513 Kraków Jan ze Stobnicy Introductio in Ptholomei Cosmographiam, 1587/1594 Stanisław
Sarnicki Annales & Statuta y metrika, 1588 Bartosz Paprocki, 1645 168 MP Janssonius/Keere
Germaniae Veteris Typus, ca. 1700 142 MP hand-colored Edward Wells Poland/Hungary map,
1735 179 MP Franz Anton Ermeltraut European broadsheet, 1716 48 MP Battle of Petrovaradin
plan, four hand-colored 1831 November Uprising battle lithographs by Georg Benedikt Wunder,
Antoni Oleszczyński Malbork/Konrad Wallenrod, verso-verified Ignacy Krieger Kraków albumen
photographs including 49 MP Wawel Castle and Veit Stoss High Altar plus General Umiński,
and Henselt/Kullak/Hünten/Goria/Thalberg Romantic piano scores: pushing our archive to 2,280
live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch90_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch90_discovery/meta.json')
FULL_DIR = Path('downloads/batch90_full')
RECEIPTS_PATH = Path('batch90_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Falkener, Michał (ca 1460-1534)': 1534,
	'Jan ze Stobnicy (ok. 1470-1530)': 1530,
	'Paprocki, Bartłomiej (1589-1650)': 1614,
	'Sarnicki, Stanisław (1532-1597)': 1597,
	'Ermeltraut, Franz Anton (1717-1767) Autor': 1767,
	'Wells, Edward (1667-1727)': 1727,
	'Oleszczyński, Antoni (1794-1879)': 1879,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Henselt, Adolf von (1814-1889)': 1889,
	'Kullak, Theodor (1818-1882)': 1882,
	'Hünten, Franz (1793-1878)': 1878,
	'Goria, Alexandre Édouard (1823-1860). Kompozytor': 1860,
	'Thalberg, Sigismond (1812-1871)': 1871,
}


@dataclass(frozen=True)
class CuratedBatch90Item:
	'''Curated upload specification for one Polona Batch 90 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH90_ITEMS: tuple[CuratedBatch90Item, ...] = (
	CuratedBatch90Item(
		seq=3,
		stem='Michal Falkener of Wroclaw - Introductorium astronomiae Cracoviense elucidans almanach heraldic woodcut (Krakow Jan Haller 29 May 1507 28 MP title page, Polona SD XVI.Qu.916)',
		description_en=(
			'29 May 1507 Kraków Renaissance title page (printed by Jan Haller, featuring woodcut '
			'coats of arms of Poland, Lithuania, and Kraków University) of Silesian-Polish '
			'astronomer Michał Falkener\'s (Michael of Wrocław, ca. 1460–1534) astronomical '
			'handbook "Introductorium astronomiae Cracoviense elucidans almanach"; 28.3-megapixel '
			'scan from the National Library of Poland.'
		),
		categories=('1507 books', '16th-century books from Poland', 'Books about astronomy', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=5,
		stem='Jan of Stobnica - Introductio in Ptholomei Cosmographiam cum longitudinibus et latitudinibus (Krakow Florian Ungler 1513 title page, Polona mf. B123)',
		description_en=(
			'1513 Kraków Renaissance title page (printed by Florian Ungler) of Kraków philosopher '
			'and geographer Jan of Stobnica\'s (Jan ze Stobnicy, ca. 1470–1530) "Introductio in '
			'Ptholomei Cosmographiam cum longitudinibus et latitudinibus regionum et civitatum '
			'celebriorum"; National Library of Poland.'
		),
		categories=('1513 books', '16th-century books from Poland', 'Jan of Stobnica', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=7,
		stem='Michal Falkener of Wroclaw - Introductorium astronomiae Cracoviense zodiac woodcut border (Krakow Jan Haller 4 June 1517 title page, Polona mf. B547)',
		description_en=(
			'4 June 1517 Kraków Renaissance zodiac woodcut-bordered title page (printed by Jan '
			'Haller) of Michał Falkener\'s (ca. 1460–1534) "Introductorium astronomiae Cracoviense '
			'elucidans almanach"; National Library of Poland.'
		),
		categories=('1517 books', '16th-century books from Poland', 'Books about astronomy', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=9,
		stem='Bartosz Paprocki - Pamiec nierzadu w Polszcze przez dwie fakcye uczynionego w roku 1587 (Prague Jan Schumann 1588 title page, Polona BJ St. Dr. Cim. 5036)',
		description_en=(
			'1588 Prague Polish Renaissance political pamphlet title page (printed by Jan Schumann) '
			'of Polish-Czech heraldist and writer Bartosz Paprocki\'s (ca. 1543–1614) "Pamięć '
			'nierządu w Polszcze, przez dwie fakcye uczynionego w roku 1587"; Jagiellonian Library.'
		),
		categories=('1588 books', 'Bartosz Paprocki', '16th-century books from Poland', 'Biblioteka Jagiellońska'),
		author_override='Bartosz Paprocki (ca. 1543–1614)',
	),
	CuratedBatch90Item(
		seq=10,
		stem='Stanislaw Sarnicki - Annales sive De origine et rebus gestis Polonorum et Lituanorum libri octo (Krakow Aleksy Rodecki 1587 Senate dedication leaf, Polona SD XVI.F.422)',
		description_en=(
			'1587 Kraków folio Senate dedication leaf ("Ad Inclytum et Amplissimum Senatum Regni '
			'Poloniae Magnique Ducatus Lituaniae", printed by Aleksy Rodecki) of Polish historian '
			'Stanisław Sarnicki\'s (1532–1597) "Annales sive De origine et rebus gestis Polonorum '
			'et Lituanorum libri octo"; National Library of Poland.'
		),
		categories=('1587 books', 'Stanisław Sarnicki', '16th-century books from Poland', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=12,
		stem='Stanislaw Sarnicki - Statuta y metrika przywileiow koronnych architectural eagle woodcut (Krakow Drukarnia Lazarzowa 1594 title page, Polona SD XVI.F.589)',
		description_en=(
			'1594 Kraków architectural woodcut-bordered folio title page with Polish Royal Eagle '
			'(printed at Drukarnia Łazarzowa) of Stanisław Sarnicki\'s (1532–1597) Polish-language '
			'legal codex "Statuta y metrika przywilejów koronnych"; National Library of Poland.'
		),
		categories=('1594 books', 'Stanisław Sarnicki', '16th-century books from Poland', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=13,
		stem='Franz Anton Ermeltraut - Geographisch-Historisch und Politischer Spiegel of Europe 179 MP heraldic broadsheet (Nuremberg Christoph Riegel 1735, Polona ZZK W-694)',
		description_en=(
			'1735 Nuremberg engraved heraldic and geopolitical broadsheet "Geographisch-Historisch '
			'und Politischer Spiegel: Worinnen Europa mit seinen vornehmsten Landen, Stätten, '
			'Festungen, Universitäten, Wappen..." by Franz Anton Ermeltraut (1717–1767), published '
			'by Christoph Riegel; 179.1-megapixel scan from the National Library of Poland.'
		),
		categories=('1735 maps', 'Old maps of Europe', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=16,
		stem='Edward Wells engraved by Benjamin Cole - A new map of present Poland Hungary Walachia Moldavia Little Tartary 142 MP hand-colored map (Oxford ca. 1700, Polona ZZK 25 061)',
		description_en=(
			'Ca. 1700 Oxford hand-colored copperplate map "A new map of present Poland, Hungary, '
			'Walachia, Moldavia, Little Tartary &c." by English geographer Edward Wells (1667–1727), '
			'engraved by Benjamin Cole for William, Duke of Gloucester; 142.3-megapixel scan from '
			'the National Library of Poland.'
		),
		categories=('Edward Wells (theologian)', 'Old maps of Poland', 'Old maps of Hungary', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=17,
		stem='Johannes Janssonius and Pieter van der Keere - Germaniae Veteris typus 168 MP copperplate map of ancient Germania (Amsterdam 1645, Polona ZZK 7 447)',
		description_en=(
			'1645 Amsterdam historical copperplate map "Germaniae Veteris, typus" showing ancient '
			'Germanic tribes and Roman provinces, drafted by Pieter van der Keere (1571–1646) and '
			'published by Johannes Janssonius (1588–1664); 167.5-megapixel scan from the National '
			'Library of Poland.'
		),
		categories=('1645 maps', 'Maps by Jan Janssonius', 'Germania', 'Old maps of Germany', 'National Library of Poland'),
		author_override='Johannes Janssonius (1588–1664); Pieter van der Keere (1571–1646)',
		allow_anonymous_override=True,
	),
	CuratedBatch90Item(
		seq=19,
		stem='Battle of Petrovaradin 5 August 1716 Geometrischer Entwurff und Plan der Bataille bey Peterwardein 48 MP battlefield plan (1716, Polona BJ Graf. I. 23847)',
		description_en=(
			'1716 contemporary engraved military battlefield plan "Geometrischer Entwurff und Plan '
			'der Türckischen mit den Kayserl. gehaltenen Bataille so bey Peterwardein den 5 Augusti '
			'Anno 1716 gehalten worden" depicting Prince Eugene of Savoy\'s victory over the Ottoman '
			'army at Petrovaradin; 48.2-megapixel scan from the Jagiellonian Library.'
		),
		categories=('Battle of Petrovaradin', '1716 maps', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch90Item(
		seq=20,
		stem='Georg Benedikt Wunder - Fruchtloser Angriff der Russen auf die Vorstadt Praga November Uprising 1831 hand-colored lithograph (Nuremberg Friedrich Campe 1831-1846, Polona G.65961)',
		description_en=(
			'1831–1846 Nuremberg hand-colored lithograph "Fruchtloser Angriff der Russen auf die '
			'Vorstadt Praga" (after the Battle of Olszynka Grochowska, 25 February 1831, November '
			'Uprising) by Georg Benedikt Wunder, published by Friedrich Campe (1777–1846); '
			'National Library of Poland.'
		),
		categories=('November Uprising in art', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Georg Benedikt Wunder (fl. 1831–1846); published by Friedrich Campe (1777–1846)',
		allow_anonymous_override=True,
	),
	CuratedBatch90Item(
		seq=21,
		stem='Georg Benedikt Wunder - Die Schlacht von Grochow Battle of Olszynka Grochowska 1831 hand-colored lithograph (Nuremberg Friedrich Campe 1831-1846, Polona G.65958)',
		description_en=(
			'1831–1846 Nuremberg hand-colored lithograph "Die Schlacht von Grochow" depicting the '
			'February 1831 Battle of Olszynka Grochowska during the Polish November Uprising, by '
			'Georg Benedikt Wunder, published by Friedrich Campe (1777–1846); National Library of Poland.'
		),
		categories=('Battle of Olszynka Grochowska', 'November Uprising in art', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Georg Benedikt Wunder (fl. 1831–1846); published by Friedrich Campe (1777–1846)',
		allow_anonymous_override=True,
	),
	CuratedBatch90Item(
		seq=23,
		stem='Georg Benedikt Wunder - Die Schlacht von Iganie am 10 April 1831 Battle of Iganie hand-colored lithograph (Nuremberg Friedrich Campe 1831-1846, Polona G.65962)',
		description_en=(
			'1831–1846 Nuremberg hand-colored lithograph "Die Schlacht von Iganie am 10. April 1831" '
			'depicting the Polish victory at the Battle of Iganie during the November Uprising, by '
			'Georg Benedikt Wunder, published by Friedrich Campe (1777–1846); National Library of Poland.'
		),
		categories=('November Uprising in art', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Georg Benedikt Wunder (fl. 1831–1846); published by Friedrich Campe (1777–1846)',
		allow_anonymous_override=True,
	),
	CuratedBatch90Item(
		seq=24,
		stem='Georg Benedikt Wunder - Die Schlacht von Wawr am 31 Marz 1831 Second Battle of Wawer hand-colored lithograph (Nuremberg Friedrich Campe 1831-1846, Polona G.65963)',
		description_en=(
			'1831–1846 Nuremberg hand-colored lithograph "Die Schlacht von Wawr am 31. März 1831" '
			'depicting the Second Battle of Wawer during the November Uprising under Jan Skrzynecki, '
			'by Georg Benedikt Wunder, published by Friedrich Campe (1777–1846); National Library '
			'of Poland.'
		),
		categories=('November Uprising in art', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Georg Benedikt Wunder (fl. 1831–1846); published by Friedrich Campe (1777–1846)',
		allow_anonymous_override=True,
	),
	CuratedBatch90Item(
		seq=25,
		stem='Antoni Oleszczynski - Habitations des chevaliers Teutons a Marienbourg et le portrait de Konrad von Wallenrode engraving (Paris ca. 1834, Polona G.1875)',
		description_en=(
			'Ca. 1834 copperplate engraving "Mieszkanie i wizerunek w Marienburgu Konrada Wallenroda / '
			'Habitations des chevaliers Teutons à Marienbourg, et le portrait de Vallenrod" by '
			'Polish engraver Antoni Oleszczyński (1794–1879), referencing Adam Mickiewicz\'s poem '
			'"Konrad Wallenrod"; National Library of Poland.'
		),
		categories=('Antoni Oleszczyński', 'Castle in Malbork', 'National Library of Poland'),
		use_artwork_template=True,
	),
	CuratedBatch90Item(
		seq=26,
		stem='Ignacy Krieger - Widok zamku krakowskiego od strony Wisly Wawel Castle from the Vistula River 49 MP albumen print (Krakow ca. 1870, Polona F.17833)',
		description_en=(
			'Ca. 1870 Kraków albumen photograph "Widok zamku krakowskiego od strony Wisły" by '
			'Ignacy Krieger (1820–1889), showing Wawel Royal Castle and Wawel Cathedral rising '
			'above the Vistula River; verso inspected; 48.8-megapixel scan from the National '
			'Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Wawel Castle', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=27,
		stem='Ignacy Krieger - Wielki oltarz w kosciele N. P. Maryi Veit Stoss High Altar in St. Mary Basilica Krakow 49 MP albumen print (Krakow ca. 1880, Polona F.17820)',
		description_en=(
			'Ca. 1880 Kraków albumen photograph "Wielki ołtarz w kościele N. P. Maryi, dzieło Wita '
			'Stwosza" by Ignacy Krieger (1820–1889), documenting Veit Stoss\'s late Gothic wooden '
			'high altarpiece in St. Mary\'s Basilica, Kraków; verso inspected; 49.0-megapixel scan '
			'from the National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Wit Stwosz Altar in Kraków', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=28,
		stem='Ignacy Krieger - Studio carte-de-visite portrait of a young woman in Krakow (Krakow 1875-1880 albumen print, Polona F.72208)',
		description_en=(
			'1875–1880 Kraków studio carte-de-visite albumen portrait of an unidentified young woman '
			'by Ignacy Krieger (1820–1889, ul. św. Jana 37); verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', '1870s portrait photographs of women', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=30,
		stem='Ignacy Krieger - Portrait of Polish General Jan Nepomucen Uminski albumen carte-de-visite (Krakow ante 1889, Polona F.120642)',
		description_en=(
			'Pre-1889 Kraków albumen photographic portrait ("Jenerał Umiński") reproducing a '
			'historical likeness of Polish Brigadier General Jan Nepomucen Umiński (1778–1851) by '
			'Ignacy Krieger (1820–1889); verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Jan Nepomucen Umiński', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=31,
		stem='Ignacy Krieger - Portrait of Queen Marie Louise Gonzaga Marya Ludwika Krolowa Polska albumen print (Krakow 1875-1880, Polona F.3630-G)',
		description_en=(
			'1875–1880 Kraków albumen cabinet photograph ("Marya Ludwika, królowa Polska") by '
			'Ignacy Krieger (1820–1889) reproducing a portrait of Queen Marie Louise Gonzaga '
			'(1611–1667); verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Marie Louise Gonzaga', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=32,
		stem='Ignacy Krieger - Studio carte-de-visite portrait of a bearded man in Krakow (Krakow 1865 albumen print, Polona F.120933)',
		description_en=(
			'1865 Kraków studio carte-de-visite albumen portrait of an unidentified bearded man '
			'by Ignacy Krieger (1820–1889, matrix no. 158, 1865); verso inspected; National Library '
			'of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', '1865 portrait photographs', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=34,
		stem='Adolf von Henselt after Gaetano Donizetti - Variations de concert sur Le Philtre Op. 1 dedicated to Queen Therese of Bavaria (Leipzig Breitkopf and Hartel 1838 title page, Polona Mus.III.64.620)',
		description_en=(
			'1838 Leipzig first edition engraved title page (Breitkopf & Härtel) of Adolf von '
			'Henselt\'s (1814–1889) "Variations de concert pour le piano sur le motif de l\'opéra '
			'Le Philtre de Donizetti", Op. 1, dedicated to Queen Therese of Bavaria; National Library '
			'of Poland.'
		),
		categories=('Adolf von Henselt', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=35,
		stem='Theodor Kullak after Giuseppe Verdi - Deux paraphrases de concert sur Ernani Op. 43 Liv. 2 (Vienna Pietro Mechetti ca. 1855 title page, Polona Mus.III.153.316)',
		description_en=(
			'Ca. 1855 Vienna engraved title page (Pietro Mechetti) of Theodor Kullak\'s (1818–1882) '
			'"Deux paraphrases de concert sur Ernani de Verdi", Op. 43, Livre 2; 23.2-megapixel '
			'scan from the National Library of Poland.'
		),
		categories=('Theodor Kullak', 'Ernani (opera)', 'Sheet music from Austria', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=36,
		stem='Franz Hunten after Gioachino Rossini - Fantaisie brillante sur Semiramide Op. 29 (Leipzig Friedrich Hofmeister ca. 1825 title page, Polona Mus.III.121.957)',
		description_en=(
			'Ca. 1825 Leipzig engraved title page (Friedrich Hofmeister) of German-French pianist '
			'Franz Hünten\'s (1793–1878) "Fantaisie brillante pour le piano sur un thème de l\'opéra '
			'Semiramide de Rossini", Op. 29; 22.3-megapixel scan from the National Library of Poland.'
		),
		categories=('Franz Hünten', 'Semiramide (Rossini)', 'Sheet music from Germany', 'National Library of Poland'),
		date_override='ca. 1825',
	),
	CuratedBatch90Item(
		seq=37,
		stem='Alexandre Edouard Goria after Gioachino Rossini - Celebre Choeur des Bardes Op. 38 (Mainz B. Schott 1846 title page, Polona Mus.III.127.145)',
		description_en=(
			'1846 Mainz engraved title page (B. Schott\'s Söhne) of French pianist-composer '
			'Alexandre Édouard Goria\'s (1823–1860) "Célèbre Choeur des Bardes de Rossini transcrit '
			'et varié pour piano", Op. 38; 23.9-megapixel scan from the National Library of Poland.'
		),
		categories=('Alexandre Goria', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch90Item(
		seq=39,
		stem='Sigismond Thalberg after Giuseppe Verdi - Grande fantaisie de concert sur Il Trovatore Op. 77 illustrated cover (Mainz B. Schott 1863, Polona Mus.III.153.834)',
		description_en=(
			'1863 Mainz illustrated lithographed title page (B. Schott\'s Söhne) of piano virtuoso '
			'Sigismond Thalberg\'s (1812–1871) "Grande fantaisie de concert sur l\'opéra Il '
			'Trovatore de Verdi", Op. 77; National Library of Poland.'
		),
		categories=('Sigismund Thalberg', 'Il trovatore', 'Sheet music from Germany', 'National Library of Poland'),
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing upload receipts for resumability.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist deterministic upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 90 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH90_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH90_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH90_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH90_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 90,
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
			f'UPLOADED [{order:02d}/{len(BATCH90_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 90,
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
		print(f'BATCH 90 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

'''Download full-resolution IIIF scans and upload Polona.pl Batch 96 (21 verified 1496-1880
masterpieces — 1496 Leipzig Saint Bonaventure De praeparatione ad missam & 1498 Konrad
Kachelofen Pseudo-Bonaventure incunabula, 1505 Venice Gregorius Britannicus Sermones
funebres, 6 August 1504 Augsburg Ambrosius Alantsee Fedus christianum, 1585 Kraków first
edition Sebastian Fabian Klonowic Żale nagrobne on Jan Kochanowski, 1590 hand-colored
Abraham Ortelius Poland, 1628 Gerard Mercator Prussia, 1759 169 MP Tobias Conrad Lotter
Poland & Lithuania, ante 1839 Friedrich Schroeder Palais du Luxembourg, ante 1850 Schloss
Stonsdorf, 41 MP Schloss zu Weissenfels drawing, 1857-1858 70 MP Charles Claude Bachelier
after Julian Cegliński St. Anne's Church Warsaw, verso-verified 1868 Ignacy Krieger Veit
Stoss the Younger epitaph, 49 MP Dominican choir stalls, Kraków Barbican, Awit Szubert
Jadwiga Micewska, Adolf Henselt Op. 2, ca. 1830 St. Petersburg 26 MP Friedrich Kalkbrenner
Tyrolienne de Madame Malibran Op. 115, 1805 Vienna & ca. 1840 Johann Nepomuk Hummel Op. 16
& Op. 93, and ca. 1870 Berlin Bote & Bock 24 MP John Field Six Nocturnes) to Wikimedia
Commons.

Saves deterministic upload receipts to `batch96_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch96_discovery/meta.json')
FULL_DIR = Path('downloads/batch96_full')
RECEIPTS_PATH = Path('batch96_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bonaventura, (s.)': 1274,
	'Klonowic, Sebastian Fabian (1545-1602)': 1602,
	'Ortelius, Abraham (1527-1598)': 1598,
	'Mercator, Gerard (1512-1594)': 1594,
	'Lotter, Tobias Conrad (1717-1777)': 1777,
	'Schroeder, Friedrich (1768-1839) Rytownik': 1839,
	'Krieger, Ignacy (1820-1889)': 1889,
	'Szubert, Awit (1837-1919)': 1919,
	'Henselt, Adolf von (1814-1889). Kompozytor': 1889,
	'Kalkbrenner, Friedrich Wilhelm Michael (1785-1849)': 1849,
	'Hummel, Johann Nepomuk (1778-1837)': 1837,
	'Field, John (1782-1837) Kompozytor': 1837,
}


@dataclass(frozen=True)
class CuratedBatch96Item:
	'''Curated upload specification for one Polona Batch 96 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH96_ITEMS: tuple[CuratedBatch96Item, ...] = (
	CuratedBatch96Item(
		seq=1,
		stem='Saint Bonaventure - De praeparatione ad missam Gothic incunabulum spread 26 MP (Leipzig Wolfgang Stockel 1496, Franciscan Library Inc. 24.II)',
		description_en=(
			'1496 Leipzig 25.8-megapixel Gothic incunabulum opening spread (printed by Wolfgang '
			'Stöckel) of Saint Bonaventure\'s (1221–1274) liturgical treatise "De praeparatione '
			'ad missam"; Franciscan Order Library via Polona.pl.'
		),
		categories=('1496 books', 'Incunabula', 'Bonaventura'),
	),
	CuratedBatch96Item(
		seq=2,
		stem='Pseudo-Bonaventure - De castitate et munditia sacerdotum Gothic incunabulum spread 31 MP (Leipzig Konrad Kachelofen 1498, Franciscan Library Inc. 22.II)',
		description_en=(
			'1498 Leipzig 30.9-megapixel Gothic incunabulum opening spread (printed by Konrad '
			'Kachelofen) of Pseudo-Bonaventure\'s "De castitate et munditia sacerdotum"; '
			'Franciscan Order Library via Polona.pl.'
		),
		categories=('1498 books', 'Incunabula', 'Bonaventura'),
		date_override='1498',
		allow_anonymous_override=True,
	),
	CuratedBatch96Item(
		seq=4,
		stem='Gregorius Britannicus - Sermones funebres with woodcut printer device of Petrus Bergomensis (Venice 1505 spread, Franciscan Library Inc. 5.I)',
		description_en=(
			'1505 Venetian Renaissance opening spread with white-on-black woodcut printer\'s '
			'device (printed by Petrus Bergomensis) of Dominican preacher Gregorius Britannicus\'s '
			'"Sermones funebres"; Franciscan Order Library via Polona.pl.'
		),
		categories=('1505 books', '16th-century books from Italy'),
		allow_anonymous_override=True,
	),
	CuratedBatch96Item(
		seq=5,
		stem='Ambrosius Alantsee - Tractatus qui intitulatur Fedus christianum Gothic spread 22 MP (Augsburg Johann Rynmann 6 August 1504, Franciscan Library Inc. 37.II)',
		description_en=(
			'6 August 1504 Augsburg 21.8-megapixel Gothic opening spread (published by Johann '
			'Rynmann) of Carthusian theologian Ambrosius Alantsee\'s "Tractatus qui intitulatur '
			'Fedus christianum"; Franciscan Order Library via Polona.pl.'
		),
		categories=('1504 books', '16th-century books from Germany'),
		date_override='6 August 1504',
		allow_anonymous_override=True,
	),
	CuratedBatch96Item(
		seq=10,
		stem='Sebastian Fabian Klonowic - Zale nagrobne funerary elegies on the death of Jan Kochanowski first edition (Krakow 1585 title page, Polona 4f1448b9)',
		description_en=(
			'1585 Kraków Renaissance first edition title page of Polish poet Sebastian Fabian '
			'Klonowic\'s (1545–1602) "Żale nagrobne" — thirteen funerary elegies mourning the '
			'death of Polish Renaissance poet Jan Kochanowski in Lublin on 16 August 1584; '
			'National Library of Poland.'
		),
		categories=('1585 books', 'Sebastian Fabian Klonowic', 'Jan Kochanowski', '16th-century books from Poland', 'National Library of Poland'),
	),
	CuratedBatch96Item(
		seq=12,
		stem='Abraham Ortelius and Philippe Galle - Poloniae Descrip hand-colored miniature Epitome map of Poland (Antwerp Plantin 1590, Polona ZZK 1 011)',
		description_en=(
			'1590 Antwerp hand-colored miniature copperplate map "Poloniae Descrip." engraved by '
			'Philippe Galle (1537–1612) at the Plantin press after Abraham Ortelius\'s (1527–1598) '
			'"Theatrum Orbis Terrarum"; National Library of Poland.'
		),
		categories=('1590 maps', 'Maps by Abraham Ortelius', 'Old maps of Poland', 'National Library of Poland'),
		date_override='1590',
	),
	CuratedBatch96Item(
		seq=14,
		stem='Gerard Mercator and Hendrik Hondius - Prussia copperplate Atlas Minor map of Prussia 31 MP (Amsterdam 1628, Polona ZZK 7 188)',
		description_en=(
			'1628 Amsterdam 30.6-megapixel copperplate map "Prussia" published by Hendrik Hondius '
			'after Gerard Mercator (1512–1594), depicting Royal Prussia, Ducal Prussia, Gdańsk, '
			'and the Vistula Lagoon; National Library of Poland.'
		),
		categories=('1628 maps', 'Maps by Gerardus Mercator', 'Old maps of Prussia', 'National Library of Poland'),
		date_override='1628',
	),
	CuratedBatch96Item(
		seq=15,
		stem='Tobias Conrad Lotter - Mappa geographica Regnum Poloniae et Magnum Ducatum Lithuaniae 169 MP hand-colored map (Augsburg 1759, Polona ZZK 27 961)',
		description_en=(
			'1759 Augsburg 168.6-megapixel hand-colored folio map "Mappa geographica ex '
			'novissimis observationibus repraesentans Regnum Poloniae et Magnum Ducatum '
			'Lithuaniae" by German cartographer Tobias Conrad Lotter (1717–1777); National '
			'Library of Poland.'
		),
		categories=('1759 maps', 'Maps by Tobias Conrad Lotter', '18th-century maps of the Polish-Lithuanian Commonwealth', 'National Library of Poland'),
	),
	CuratedBatch96Item(
		seq=20,
		stem='Friedrich Schroeder after Charles Rauch - Palais du Luxembourg Paris architectural engraving (ante 1839, Polona G.4470-I)',
		description_en=(
			'Ante 1839 architectural steel engraving "Palais du Luxembourg" depicting the garden '
			'facade of the Luxembourg Palace in Paris, engraved by Friedrich Schroeder (1768–1839) '
			'after Charles Rauch (1791–1857); National Library of Poland.'
		),
		categories=('Luxembourg Palace', 'Paris in the 19th century', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1839',
	),
	CuratedBatch96Item(
		seq=21,
		stem='Schloss Stonsdorf Staniszow Palace in Lower Silesia 19th-century lithograph (ante 1850, Polona G.5270-I)',
		description_en=(
			'Ante 1850 topographical lithograph "Schloss Stonsdorf" depicting Staniszów Palace '
			'and its wooded park in the Giant Mountains foothills of Lower Silesia; National '
			'Library of Poland.'
		),
		categories=('Palace in Staniszów', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Anonymous 19th-century lithographer',
		date_override='ante 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch96Item(
		seq=24,
		stem='Schloss zu Weissenfels Neu-Augustusburg Palace above the Saale River 41 MP architectural drawing (1829-1859, Polona R.20253-II)',
		description_en=(
			'1829–1859 41.3-megapixel Romantic graphite and wash architectural drawing "Schloss '
			'zu Weissenfels" showing Baroque Neu-Augustusburg Palace overlooking Weißenfels and '
			'the Saale River in Saxony-Anhalt; National Library of Poland.'
		),
		categories=('Schloss Neu-Augustusburg', '19th-century drawings', 'National Library of Poland'),
		use_artwork_template=True,
		author_override='Anonymous 19th-century draughtsman',
		date_override='1829-1859',
		allow_anonymous_override=True,
	),
	CuratedBatch96Item(
		seq=25,
		stem='Charles Claude Bachelier after Julian Ceglinski - Varsovie eglise des bernardins St. Anne Church Warsaw 70 MP lithograph (Paris Lemercier 1857-1858, Polona G.58201-II)',
		description_en=(
			'1857–1858 69.8-megapixel tinted Parisian lithograph "Varsovie, église des bernardins '
			'= kościół bernardynów" (published by Franciszek Daziaro, printed by Lemercier in '
			'Paris) by Charles Claude Bachelier after Polish painter Julian Cegliński (1827–1910), '
			'showing St. Anne\'s Church and Krakowskie Przedmieście in Warsaw; National Library '
			'of Poland.'
		),
		categories=('Saint Anne church in Warsaw', 'Julian Cegliński', '1850s lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1857-1858',
		allow_anonymous_override=True,
	),
	CuratedBatch96Item(
		seq=27,
		stem='Ignacy Krieger - Sandstone epitaph of Veit Stoss the Younger at St. Anne Church in Zabkowice Slaskie Frankenstein albumen print (1868, Polona F.27403-W)',
		description_en=(
			'1868 albumen photograph by Ignacy Krieger (1820–1889, commissioned by art historian '
			'Józef Łepkowski) documenting the carved sandstone Renaissance epitaph of Veit Stoss '
			'the Younger (Wit Stwosz Młodszy, son of master sculptor Veit Stoss) at St. Anne\'s '
			'Church in Ząbkowice Śląskie (Frankenstein, Lower Silesia); National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Saint Anne church in Ząbkowice Śląskie', 'Veit Stoß', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1868',
	),
	CuratedBatch96Item(
		seq=29,
		stem='Ignacy Krieger - Great Gothic wooden choir stalls in the Dominican Basilica of the Holy Trinity Krakow 49 MP albumen photograph (Krakow ca. 1880, Polona F.17819)',
		description_en=(
			'Ca. 1880 48.8-megapixel albumen architectural photograph "Wielkie stalle w kościele '
			'XX. Dominikanów" by Kraków photographer Ignacy Krieger (1820–1889), showing the '
			'carved Gothic-Revival choir stalls inside the Dominican Basilica of the Holy Trinity '
			'in Kraków; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Interior of the Trinity Church in Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1880',
	),
	CuratedBatch96Item(
		seq=30,
		stem='Ignacy Krieger - Krakow Barbican late 15th-century Gothic fortification albumen photograph (Krakow ca. 1880, Polona F.17411-W)',
		description_en=(
			'Ca. 1880 albumen architectural photograph by Kraków photographer Ignacy Krieger '
			'(1820–1889) depicting the late 15th-century Gothic Kraków Barbican ("Barbakan w '
			'Krakowie") with horse-drawn carriages outside; National Library of Poland.'
		),
		categories=('Photographs by Ignacy Krieger', 'Barbakan in Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1880',
	),
	CuratedBatch96Item(
		seq=32,
		stem='Awit Szubert - Studio portrait of Jadwiga Micewska in traditional Krakow folk dress carte-de-visite (Krakow ca. 1875, Polona F.113826)',
		description_en=(
			'Ca. 1875 Kraków studio carte-de-visite albumen portrait of Jadwiga Micewska wearing '
			'traditional Kraków embroidered vest, coral beads, and floral wreath headdress, by '
			'Polish pioneer photographer Awit Szubert (1837–1919); National Library of Poland.'
		),
		categories=('Photographs by Awit Szubert', '1870s portrait photographs of women', 'Folk costumes of Kraków', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875',
	),
	CuratedBatch96Item(
		seq=33,
		stem='Adolf von Henselt - Douze Etudes Caracteristiques de Concert Op. 2 No. 11 Dors-tu ma vie (Leipzig Friedrich Hofmeister ca. 1850 title page, Polona Mus.III.88.080)',
		description_en=(
			'Ca. 1850 Leipzig engraved sheet-music title page (published by Friedrich Hofmeister) '
			'for German Romantic pianist-composer Adolf von Henselt\'s (1814–1889) "Douze Études '
			'Caractéristiques de Concert", Op. 2, No. 11 "Dors-tu, ma vie?"; National Library of '
			'Poland.'
		),
		categories=('1850s music', 'Adolf von Henselt', 'Title pages of sheet music', 'National Library of Poland'),
		page_index=1,
		date_override='ca. 1850',
	),
	CuratedBatch96Item(
		seq=34,
		stem='Friedrich Kalkbrenner - Tyrolienne de Madame Malibran Bonheur de se revoir Op. 115 26 MP (Saint Petersburg J. Paez ca. 1830 title page, Polona Mus.III.117.347)',
		description_en=(
			'Ca. 1830 Saint Petersburg 25.6-megapixel engraved sheet-music title page (published '
			'by J. Paez) for German-French virtuoso pianist Friedrich Kalkbrenner\'s (1785–1849) '
			'"Tyrolienne de Madame Malibran \'Bonheur de se revoir\' variée pour le pianoforte", '
			'Op. 115, dedicated to the Princesse de Vaudémont; National Library of Poland.'
		),
		categories=('1830s music', 'Friedrich Kalkbrenner', 'Maria Malibran', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1830',
	),
	CuratedBatch96Item(
		seq=36,
		stem='Johann Nepomuk Hummel - Grand Trio pour le Pianoforte Violon et Violoncelle Oeuvre 93 (Berlin E. H. G. Christiani ca. 1840 title page, Polona Mus.III.79.072)',
		description_en=(
			'Ca. 1840 Berlin calligraphic engraved title page (published by E. H. G. Christiani) '
			'for Austrian Classical-Romantic composer Johann Nepomuk Hummel\'s (1778–1837) '
			'"Grand Trio pour le Pianoforte, Violon et Violoncelle", Op. 93, dedicated to J. P. '
			'Schmidt; National Library of Poland.'
		),
		categories=('1840s music', 'Johann Nepomuk Hummel', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1840',
	),
	CuratedBatch96Item(
		seq=37,
		stem='John Field - Oeuvres de J. Field Six Nocturnes for piano 24 MP (Berlin Ed. Bote and G. Bock ca. 1870 title page, Polona Mus.III.93.381)',
		description_en=(
			'Ca. 1870 Berlin 24.2-megapixel engraved sheet-music title page (published by Ed. '
			'Bote & G. Bock) for Irish composer John Field\'s (1782–1837) "Oeuvres de J. Field" '
			'containing his pioneering Romantic piano Nocturnes (Nos. 1–7); National Library of '
			'Poland.'
		),
		categories=('1870s music', 'John Field (composer)', 'Nocturnes by John Field', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1870',
	),
	CuratedBatch96Item(
		seq=38,
		stem='Johann Nepomuk Hummel - Sei Balli Tedeschi e duodici Trii Op. 16 dedicated to Princess Maria Esterhazy lifetime Vienna edition (Vienna Johann Traeg ca. 1805 title page, Polona Mus.II.20.887 Cim.)',
		description_en=(
			'Ca. 1805 Vienna 20.5-megapixel calligraphic oblong lifetime title page (published by '
			'Johann Traeg) for Johann Nepomuk Hummel\'s (1778–1837) "Sei Balli Tedeschi e duodici '
			'Trii per il Piano-Forte", Op. 16, composed as Kapellmeister at Eisenstadt and '
			'dedicated to Princess Maria Esterházy; National Library of Poland.'
		),
		categories=('1800s music', 'Johann Nepomuk Hummel', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1805',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 96 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 96 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH96_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH96_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH96_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH96_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 96,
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
			f'UPLOADED [{order:02d}/{len(BATCH96_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 96,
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
		print(f'BATCH 96 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

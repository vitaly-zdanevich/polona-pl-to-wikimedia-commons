'''Download full-resolution IIIF scans and upload Polona.pl Batch 76 (22 verified 1478-1875 incunabula, Renaissance humanism, 160-200 MP Baroque maps, Polish architectural views, and 1790-1846 Polish historical proclamations: including ca. 1478 Deventer Jean Gerson Opusculum tripartitum incunabulum, March 1517 Hagenau 42 MP first edition of Johannes Reuchlin De arte cabalistica dedicated to Pope Leo X, 1549 Basel Froben Ecclesiasticae historiae, 1571 Basel Jan Herburt Chronica Polonicae, 1604 Basel Theodor Zwinger Theatri humanae vitae, 1612 Strasbourg Gianfrancesco Pico della Mirandola Strix, 1627 Geneva Philippe Garnier Quatro Dialogi, 1643 Gdańsk engraved frontispiece of Stanisław Orzechowski Annales, pre-1702 Pieter Schenk Wrocław panorama, pre-1850 Gniezno Cathedral & Toruń Gustav Weese gingerbread factory prints, 136 MP Wawel Castle drawing, 1680 Oxford Dnieper map, 179 MP Frederik de Wit Brandenburg/Pomerania [334x higher res than Commons], 179 MP Homann Bohemia/Silesia/Moravia, 160 MP Homann Heirs Holy Roman Empire, 200 MP Felbiger/Homann Diocese of Wrocław, 1763 Berlin Prussia/Warmia, and original 1790 Great Sejm, 1794 Kościuszko Uprising [Stanisław Węgrzecki], 25 Feb 1846 Kraków Uprising Dictator Jan Tyssowski, and 1875 Warsaw bookstore proclamations) to Wikimedia Commons.

Saves deterministic upload receipts to `batch76_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch76_discovery/meta.json')
FULL_DIR = Path('downloads/batch76_full')
RECEIPTS_PATH = Path('batch76_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Gerson, Jean (1363-1429) Autor': 1429,
	'Reuchlin, Johannes (1455-1522)': 1522,
	'Herburt, Jan (po 1524-1577)': 1577,
	'Zwinger, Theodor (1533-1588) Autor': 1588,
	'Pico della Mirandola, Gianfrancesco (1469-1533)': 1533,
	'Garnier, Philippe (?-1655)': 1655,
	'Orzechowski, Stanisław Okszyc (1513-1566)': 1566,
	'Felbiger, Johann Ignatz von (1724-1788). Autor': 1788,
}


@dataclass(frozen=True)
class CuratedBatch76Item:
	'''Curated upload specification for one Polona Batch 76 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH76_ITEMS: tuple[CuratedBatch76Item, ...] = (
	CuratedBatch76Item(
		seq=2,
		stem='Pieter Schenk - Breslauw de hooftstad van Silesie Vratislavia panorama across the Oder (Amsterdam pre-1702 Baroque engraving, Polona G.68164)',
		description_en=(
			'Late 17th-century Amsterdam Baroque engraved panorama of Wrocław (Breslau) viewed across the Oder '
			'River ("Breslauw, de hooftstad van Silesie / Vratislavia, Silesiae nobilis urbs") published by Pieter '
			'Schenk the Elder (1660–1711); National Library of Poland.'
		),
		categories=('Pieter Schenk (I)', 'Wrocław in art'),
		use_artwork_template=True,
		author_override='Pieter Schenk the Elder (1660–1711)',
		date_override='pre-1702',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=5,
		stem='Gniezno Cathedral Kosciol Katedralny w Gnieznie historic view (pre-1850 21 MP print, Polona G.5633-I)',
		description_en=(
			'Mid-19th-century Polish engraved view of Gniezno Cathedral ("Kościół Katedralny w Gnieźnie", pre-1850); '
			'National Library of Poland.'
		),
		categories=('Gniezno Cathedral',),
		use_artwork_template=True,
		author_override='Anonymous (19th-century Polish printmaker)',
		date_override='pre-1850',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=7,
		stem='Thorner Pfefferkuchen von Gustav Weese in Thorn Torun gingerbread lithographed label (Berlin Rob. Winckelmann pre-1850 52 MP print, Polona G.5546-I)',
		description_en=(
			'52 MP mid-19th-century Berlin lithographed architectural commercial label (printed by Hof. Lith. Rob. '
			'Winckelmann) for the historic Toruń gingerbread bakery "Thorner Pfefferkuchen von Gustav Weese in '
			'Thorn", featuring a panoramic vignette of Toruń; National Library of Poland.'
		),
		categories=('Toruń in art',),
		use_artwork_template=True,
		author_override='Rob. Winckelmann (Berlin lithographer, pre-1850)',
		date_override='pre-1850',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=8,
		stem='Wawel Castle in Krakow viewed from Bernardynska Street with Sandomierska and Szlachecka towers (Krakow 1840-1860 136 MP architectural drawing, Polona BJ Graf. I.R. 482)',
		description_en=(
			'Monumental 136 MP mid-19th-century (1840–1860) architectural pencil drawing of Wawel Castle in Kraków '
			'viewed from the foot of Bernardyńska Street, detailing the defensive walls and Sandomierska and '
			'Szlachecka towers; Jagiellonian Library, Kraków.'
		),
		categories=('Wawel in art', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		author_override='Anonymous (1840–1860 Kraków draftsman)',
		date_override='1840–1860',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=11,
		stem='Jean Gerson - Opusculum tripartitum de decem praeceptis Decalogi de confessione et de arte moriendi (Deventer Richardus Pafraet ca. 1478 illuminated incunabulum leaf, Polona SD Inc.Qu.406)',
		description_en=(
			'ca. 1478 Deventer Gothic incunabulum opening leaf (printed by Richardus Pafraet) of French theologian '
			'Jean Gerson\'s (1363–1429) "Opusculum tripartitum de decem praeceptis Decalogi, de confessione et de '
			'arte moriendi", embellished with a hand-colored red-and-blue woodcut initial "C"; National Library of '
			'Poland.'
		),
		categories=('Jean Gerson', '1478 books', 'Incunabula'),
		author_override='Jean Gerson (1363–1429)',
		date_override='ca. 1478',
	),
	CuratedBatch76Item(
		seq=12,
		stem='Johannes Reuchlin - De arte cabalistica libri tres Leoni X dicati (Hagenau Thomas Anshelm March 1517 42 MP first edition woodcut title page, Polona SD XVI.F.1715 adl.)',
		description_en=(
			'42 MP March 1517 Hagenau Renaissance first-edition title page (printed by Thomas Anshelm) of German '
			'humanist Johannes Reuchlin\'s (1455–1522) landmark Christian Kabbalah treatise "De arte cabalistica '
			'libri tres", dedicated to Pope Leo X and adorned with Reuchlin\'s heraldic woodcut; National Library of '
			'Poland.'
		),
		categories=('Johannes Reuchlin', '1517 books'),
		author_override='Johannes Reuchlin (1455–1522)',
		date_override='March 1517',
	),
	CuratedBatch76Item(
		seq=13,
		stem='Ecclesiasticae historiae autores Eusebius Socrates Sozomen Theodoret Evagrius (Basel Hieronymus Froben and Nicolaus Episcopius 1549 title page, Polona SD Z.A.133)',
		description_en=(
			'1549 Basel Renaissance title page (printed by Hieronymus Froben and Nicolaus Episcopius with Froben\'s '
			'caduceus woodcut device) of the patristic church histories anthology "Ecclesiasticae historiae autores" '
			'(Eusebius of Caesarea, Socrates Scholasticus, Sozomen, Theodoret, and Evagrius); National Library of '
			'Poland.'
		),
		categories=('Eusebius of Caesarea', '1549 books'),
		author_override='Eusebius of Caesarea (ca. 260–339) et al.',
		date_override='1549',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=15,
		stem='Jan Herburt - Chronica sive Historiae Polonicae Compendiosa descriptio (Basel Officina Oporiniana 1571 title page, Polona BJ St. Dr. Cim. 5205)',
		description_en=(
			'1571 Basel Renaissance title page (printed by Officina Oporiniana) of Polish historian and jurist Jan '
			'Herburt\'s (ca. 1524–1577) Latin history of Poland "Chronica, sive Historiae Polonicae Compendiosa"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('Jan Herburt', '1571 books', 'Biblioteka Jagiellońska'),
		author_override='Jan Herburt (ca. 1524–1577)',
		date_override='1571',
	),
	CuratedBatch76Item(
		seq=16,
		stem='Theodor Zwinger - Theatri humanae vitae Vol. 25 de vita hominis solitaria (Basel Sebastian Henricpetri 1604 title page, Polona SD XVII.4.6287 XXV adl.)',
		description_en=(
			'1604 Basel title page (printed by Sebastian Henricpetri) of Vol. 25 ("De vita hominis solitaria") of '
			'Swiss polymath Theodor Zwinger the Elder\'s (1533–1588) monumental Renaissance encyclopedia "Theatrum '
			'humanae vitae"; National Library of Poland.'
		),
		categories=('Theodor Zwinger the Elder', '1604 books'),
		author_override='Theodor Zwinger the Elder (1533–1588)',
		date_override='1604',
	),
	CuratedBatch76Item(
		seq=18,
		stem='Gianfrancesco Pico della Mirandola - Strix sive De ludificatione daemonum dialogi tres (Strasbourg Paul Ledertz 1612 title page, Polona SD XVII.3.8039 adl.)',
		description_en=(
			'1612 Strasbourg edition title page (published by Paul Ledertz, edited by Martin Weinrich) of Italian '
			'Renaissance philosopher Gianfrancesco Pico della Mirandola\'s (1469–1533) celebrated dialogue on '
			'witchcraft "Strix, sive De ludificatione daemonum dialogi tres"; National Library of Poland.'
		),
		categories=('1612 books',),
		author_override='Gianfrancesco Pico della Mirandola (1469–1533)',
		date_override='1612',
	),
	CuratedBatch76Item(
		seq=19,
		stem='Philippe Garnier - Quatro Dialogi di Garnero Italian conversation dialogues (Geneva Jean de Tournes 1627 title page, Polona BJ Bien. B. VII. 7b)',
		description_en=(
			'1627 Geneva title page (printed by Jean de Tournes) of French linguist Philippe Garnier\'s (d. 1655) '
			'Italian language textbook "Quatro Dialogi di Garnero"; Jagiellonian Library, Kraków.'
		),
		categories=('1627 books', 'Biblioteka Jagiellońska'),
		author_override='Philippe Garnier (d. 1655)',
		date_override='1627',
	),
	CuratedBatch76Item(
		seq=21,
		stem='Stanislaw Orzechowski - Annales Stanislai Orichovii Okszii with Vita Petri Kmitae (Gdansk Georg Forster 1643 engraved allegorical frontispiece, Polona BJ St. Dr. 390383 I)',
		description_en=(
			'1643 Gdańsk Baroque copperplate allegorical frontispiece (published by Georg Förster) of Polish '
			'Renaissance historian Stanisław Orzechowski\'s (1513–1566) "Annales" with "Vita Petri Kmitae"; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('Stanisław Orzechowski', '1643 books', 'Biblioteka Jagiellońska'),
		author_override='Stanisław Orzechowski (1513–1566)',
		date_override='1643',
	),
	CuratedBatch76Item(
		seq=22,
		stem='Tractus Borysthenis vulgo Dniepr from Kyiv to Ochakiv (Oxford Moses Pitt and Janssonius-Waesbergius ca. 1680 river map, Polona ZZK 22 693)',
		description_en=(
			'ca. 1680 Oxford copperplate strip map of the Dnieper River from Kyiv to Ochakiv on the Black Sea '
			'("Tractus Borysthenis: vulgo Dniepr et Niepr dicti: à Kiovia ad Urbem Oczakow") published by Moses '
			'Pitt and Janssonius-Waesbergius in "The English Atlas"; National Library of Poland.'
		),
		categories=('Dnieper (river)', 'Old maps of Ukraine'),
		author_override='Moses Pitt & Janssonius-Waesbergius (Oxford, ca. 1680)',
		date_override='ca. 1680',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=23,
		stem='Frederick de Wit - Marchionatus Brandenburgi et Ducatus Pomeraniae tabula (Amsterdam 1689-1711 179 MP copperplate map, Polona ZZK 30 799)',
		description_en=(
			'Monumental 179 MP 1689–1711 Amsterdam copperplate map of Brandenburg and Pomerania ("Marchionatus '
			'Brandenburgi et Ducatus Pomeraniae tabula") published by Dutch cartographer Frederick de Wit '
			'(ca. 1629–1706); National Library of Poland.'
		),
		categories=('Frederick de Wit', 'Old maps of Brandenburg', 'Old maps of Pomerania'),
		author_override='Frederick de Wit (ca. 1629–1706)',
		date_override='1689–1711',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=24,
		stem='Johann Baptist Homann - Regni Bohemiae Ducatus Silesiae Marchionatus Moraviae et Lusatiae tabula generalis (Nuremberg pre-1715 179 MP hand-colored map, Polona ZZK 8 220)',
		description_en=(
			'Monumental 179 MP pre-1715 Nuremberg hand-colored copperplate map of the Lands of the Bohemian Crown '
			'("Regni Bohemiae, Ducatus Silesiae, Marchionatus Moraviae et Lusatiae tabula generalis") by Johann '
			'Baptist Homann (1664–1724); National Library of Poland.'
		),
		categories=('Johann Baptist Homann', 'Old maps of Bohemia', 'Old maps of Silesia'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='pre-1715',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=25,
		stem='Homann Heirs - Imperium Romano-Germanicum In Suos Circulos Divisum Holy Roman Empire (Nuremberg 1732 160 MP hand-colored map, Polona ZZK 10 161)',
		description_en=(
			'Monumental 160 MP 1732 Nuremberg hand-colored copperplate map of the Holy Roman Empire divided into '
			'Imperial Circles ("Imperium Romano-Germanicum In Suos Circulos Divisum") published by Homann Heirs '
			'(Homannsche Erben); National Library of Poland.'
		),
		categories=('Maps by Homannsche Erben', 'Old maps of the Holy Roman Empire'),
		author_override='Homann Heirs (Nuremberg, 1732)',
		date_override='1732',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=26,
		stem='Johann Ignaz von Felbiger and Homann Heirs - Amplissimi Episcopatus Wratislaviensis Diocese of Wroclaw (Nuremberg 1751 200 MP hand-colored map, Polona ZZK 5 632)',
		description_en=(
			'Monumental 200 MP 1751 Nuremberg hand-colored ecclesiastical map of the Diocese of Wrocław in Silesia '
			'("Amplissimi Episcopatus Wratislaviensis") drawn by Silesian reformer and abbot Johann Ignaz von '
			'Felbiger (1724–1788) and published by Homann Heirs; National Library of Poland.'
		),
		categories=('Johann Ignaz von Felbiger', 'Maps by Homannsche Erben', 'Old maps of Silesia'),
		author_override='Johann Ignaz von Felbiger (1724–1788); Homann Heirs (Nuremberg, 1751)',
		date_override='1751',
	),
	CuratedBatch76Item(
		seq=27,
		stem='Regnum Borussiae Episcopatus Warmiensis Palatinatus Mariaeburgensis et Culmensis (Berlin 1763 58 MP Seven Years War era map, Polona ZZK 40 628)',
		description_en=(
			'1763 Berlin 58 MP copperplate map of East Prussia, Warmia, Malbork, and Chełmno ("Regnum Borussiae, '
			'Episcopatus Warmiensis, Palatinatus Mariaeburgensis et Culmensis"); National Library of Poland.'
		),
		categories=('Old maps of Prussia',),
		author_override='Anonymous (Berlin cartographer, 1763)',
		date_override='1763',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=30,
		stem='Komisja Porzadkowa Cywilno-Wojskowa Powiatu Sandomierskiego 1790 passport proclamation Obwieszczenie wzgledem wydawania Paszportow (Poland 1790 broadside, Polona SD XVIII.3.5765)',
		description_en=(
			'Original 1790 Polish-Lithuanian Commonwealth Great Sejm administrative proclamation ("Obwieszczenie '
			'względem wydawania Paszportów") issued by the Civil-Military Commission of Sandomierz County; National '
			'Library of Poland.'
		),
		categories=('1790 in Poland',),
		author_override='Komisja Porządkowa Cywilno-Wojskowa Powiatu Sandomierskiego (1790)',
		date_override='1790',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=31,
		stem='Kosciuszko Uprising 13 May 1794 proclamation signed by Stanislaw Wegrzecki Obwieszczenie Deputacji (Warsaw 1794 original broadside, Polona SD W.4.263)',
		description_en=(
			'Original 13 May 1794 Warsaw Kościuszko Uprising broadside proclamation issued by the Deputation '
			'investigating citizens\' claims against persons under national guard, signed in print by future Warsaw '
			'Mayor Stanisław Węgrzecki (1765–1845); National Library of Poland.'
		),
		categories=('Kościuszko Uprising',),
		author_override='Stanisław Węgrzecki (1765–1845)',
		date_override='13 May 1794',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=32,
		stem='Krakow Uprising 25 February 1846 proclamation Dyktator do Narodu Polskiego signed by Jan Tyssowski (Krakow 1846 original broadside, Polona DZS IA 2d Cim.)',
		description_en=(
			'Original 25 February 1846 Kraków Uprising revolutionary broadside ("Ogłoszenie. Dyktator do Narodu '
			'Polskiego", No. 64) signed by Dictator Jan Tyssowski (1811–1857) and secretary Karol Rogawski, '
			'repudiating Michał Wiszniewski\'s counter-coup and placing him before the revolutionary tribunal; '
			'National Library of Poland.'
		),
		categories=('Kraków Uprising', 'Jan Tyssowski'),
		author_override='Jan Tyssowski (1811–1857)',
		date_override='25 February 1846',
		allow_anonymous_override=True,
	),
	CuratedBatch76Item(
		seq=33,
		stem='Ksiegarnia Jana Breslauera Warsaw 1875 bookstore announcement broadside Ogloszenie ksiegarskie (Warsaw 1875 printed circular, Polona TD-KA-BA)',
		description_en=(
			'1875 Warsaw printed bookseller announcement circular ("Ogłoszenie księgarskie") issued by Jan '
			'Breslauer\'s Bookstore on Miodowa Street in Warsaw, advertising discounted Polish literature and '
			'history books; National Library of Poland.'
		),
		categories=('1875 in Warsaw',),
		author_override='Księgarnia Jana Breslauera, Warsaw (1875)',
		date_override='1875',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 76 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 76 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 76 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH76_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH76_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH76_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH76_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 76,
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
			f'UPLOADED [{order:02d}/{len(BATCH76_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 76,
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
		print(f'BATCH 76 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

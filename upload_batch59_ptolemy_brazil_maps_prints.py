'''Download full-resolution IIIF scans and upload Polona.pl Batch 59 (24 verified 1486-1864 landmark incunabula, Renaissance/Baroque natural history & science books, monumental 90-443.5 MP European maps, and 1837-1864 historic battle & city prints: including 21 July 1486 Ulm Ptolemy Cosmographia 165.5 MP hand-colored woodcut world map, 1499 Memmingen Pseudo-Methodius incunabulum, 1513 Kraków Jan ze Stobnicy Introductio in Ptholomei Cosmographiam, 1531 Strasbourg Ulrich Kern Visierbüch woodcut barrel-gauging spread, 1561 Benedykt Herbest Arithmetica linearis, 1585 Venice 31 MP Girolamo Mercuriale De Morbis Cutaneis, 1612 Frankfurt Medicina Salernitana, 1625 Nuremberg Daniel Schwenter Geometriae Practicae engraved title page, 1648 Amsterdam Elzevir 76.5 MP first edition Willem Piso & Georg Marcgraf Historia Naturalis Brasiliae, ca. 1700 Nicolas Sanson/Visscher Poland, 1716 229 MP Johann Baptist Homann Danube Belgrade-Constantinople, ca. 1750 239 MP Tobias Conrad Lotter Styria, 1761 313 MP Berlin Royal Academy Seven Years' War Pomerania map, 1782 94 MP & 92 MP Antonio Zatta maps of Masovia & Franconia, 1800 London 443.5 MP William Faden/Delarochette Italy & Dalmatia, 1827 Gotha Justus Perthes Northeastern Germany, 1845 90 MP London Charles Knight Northern Germany, 1837 Kazimierz Bachmatowicz Vilnius street scenes, ca. 1850 Ernest Lambeck Toruń panorama & ca. 1860 St. James Church Toruń, ca. 1850 63.6 MP & pre-1863 57 MP Charles Beyer Napoleonic Battles of Jena & Hohenlinden, and 1864 29 MP Gdańsk waterfront wood engraving) to Wikimedia Commons.

Saves deterministic upload receipts to `batch59_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch59_discovery/meta.json')
FULL_DIR = Path('downloads/batch59_full')
RECEIPTS_PATH = Path('batch59_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Klaudiusz Ptolemeusz (ok. 100-ok. 168)': 168,
	'Jan ze Stobnicy (ok. 1470-1530)': 1530,
	'Herbest, Benedykt (ca 1531-1598)': 1598,
	'Mercuriale, Girolamo (1530-1606)': 1606,
	'Schwenter, Daniel (1585-1636).': 1636,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Lotter, Tobias Conrad (1717-1777)': 1777,
	"Delarochette, Louis Stanislas d'Arcy (1731-1802)": 1802,
	'Bachmatowicz, Kazimierz (1808-1837). Rytownik': 1837,
}


@dataclass(frozen=True)
class CuratedBatch59Item:
	'''Curated upload specification for one Polona Batch 59 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH59_ITEMS: tuple[CuratedBatch59Item, ...] = (
	CuratedBatch59Item(
		seq=1,
		stem='Claudius Ptolemy - Cosmographia Ulm 1486 woodcut world map with twelve wind heads (Ulm Johann Reger 21 July 1486 165.5 MP hand-colored incunabulum map, Polona SD Inc.F.1622)',
		description_en=(
			'Monumental 165.5-megapixel scan of the celebrated 1486 Ulm hand-colored woodcut world map surrounded by '
			'twelve wind heads from Claudius Ptolemy\'s "Cosmographia", engraved by Johannes Schnitzer of Armszheim '
			'and printed in Ulm by Johann Reger for Justus de Albano on 21 July 1486; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Old maps of the world', 'Ptolemy'),
		author_override='Claudius Ptolemy (ca. 100–ca. 168); Johannes Schnitzer of Armszheim; Johann Reger',
		date_override='1486-07-21',
	),
	CuratedBatch59Item(
		seq=2,
		stem='Pseudo-Methodius and Wolfgang Aytinger - Revelationes divinae (Memmingen Albrecht Kunne ca. 1499 incunabulum title page, Polona SD Inc.Qu.387)',
		description_en=(
			'Gothic-type incunabulum title leaf of Pseudo-Methodius\'s prophetic treatise "Revelationes divinae a '
			'sanctis angelis factae" with commentary by Wolfgang Aytinger, printed in Memmingen by Albrecht Kunne '
			'around 1499; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books'),
		author_override='Pseudo-Methodius; Wolfgang Aytinger',
		date_override='ca. 1499',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=3,
		stem='Jan ze Stobnicy - Introductio in Ptholomei Cosmographiam (Krakow Florian Ungler 1513 Renaissance title page, Polona SD XVI.Qu.6456)',
		description_en=(
			'Title page of Kraków geographer and Jagiellonian University professor Jan ze Stobnicy\'s (Jan of '
			'Stobnica, ca. 1470–1530) landmark treatise "Introductio in Ptholomei Cosmographiam", printed in Kraków '
			'by Florian Ungler in 1513; National Library of Poland.'
		),
		categories=('16th-century books', 'Books about geography', 'Ptolemy'),
		author_override='Jan ze Stobnicy (ca. 1470–1530)',
		date_override='1513',
	),
	CuratedBatch59Item(
		seq=4,
		stem='Ulrich Kern - Eyn new Kunstlichs wolgegrundts Visierbuch geometric barrel-gauging treatise (Strasbourg Peter Schoffer 1531 woodcut spread, Polona SD XVI.F.2171 adl.)',
		description_en=(
			'Opening title spread with large Renaissance woodcut depicting merchants gauging wine barrels with '
			'geometric measuring rods from Ulrich Kern\'s "Eyn new Kunstlichs wolgegründts Visierbüch", printed in '
			'Strasbourg by Peter Schöffer and Hans Schwintzer on 1 April 1531; National Library of Poland.'
		),
		categories=('16th-century books', 'Books about geometry'),
		author_override='Ulrich Kern (fl. 1531)',
		date_override='1531-04-01',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=5,
		stem='Benedykt Herbest - Arithmetica linearis (1561 Renaissance arithmetic textbook title page, Polona SD XVI.O.657)',
		description_en=(
			'Title page of Polish humanist and educator Benedykt Herbest\'s (ca. 1531–1598) Renaissance textbook '
			'"Benedicti Herbesti Neapolitani arithmetica linearis", printed in 1561; National Library of Poland.'
		),
		categories=('16th-century books', 'Books about arithmetic'),
		author_override='Benedykt Herbest (ca. 1531–1598)',
		date_override='1561',
	),
	CuratedBatch59Item(
		seq=7,
		stem='Girolamo Mercuriale - De Morbis Cutaneis et de omnibus corporis humani excrementis (Venice 1585 31 MP foundational dermatology title page, Polona BJ St. Dr. Med. 5956)',
		description_en=(
			'High-resolution 31-megapixel scan of the 1585 Venetian second-edition title page of Italian physician '
			'Girolamo Mercuriale\'s (1530–1606) foundational treatise on skin diseases — the first systematic textbook '
			'of dermatology — "De Morbis Cutaneis, et de omnibus corporis humani excrementis"; Jagiellonian Library, Kraków.'
		),
		categories=('16th-century books', 'Books about medicine', 'Books about dermatology', 'Biblioteka Jagiellońska'),
		author_override='Girolamo Mercuriale (1530–1606)',
		date_override='1585',
	),
	CuratedBatch59Item(
		seq=8,
		stem='Medicina Salernitana conservandae bonae valetudinis praecepta edited by Johannes Curio (Frankfurt Vincentius Steinmeyer 1612 title page, Polona BJ Bien. A. II. 10)',
		description_en=(
			'Title page of the 1612 Frankfurt edition of the celebrated medieval medical poem "Medicina Salernitana" '
			'(Regimen Sanitatis Salernitanum), edited by Johannes Curio and published by Vincentius Steinmeyer; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Books about medicine', 'Schola Medica Salernitana', 'Biblioteka Jagiellońska'),
		author_override='Schola Medica Salernitana; ed. Johannes Curio (d. 1561)',
		date_override='1612',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=9,
		stem='Daniel Schwenter - Geometriae Practicae Novae et Auctae Tractatus Vol. 1 (Nuremberg Simon Halbmayer 1625 engraved architectural title page, Polona BK II 002-1)',
		description_en=(
			'Baroque engraved architectural title page depicting land surveyors and mathematical instruments for '
			'Altdorf mathematician Daniel Schwenter\'s (1585–1636) "Geometriae Practicae Novae et Auctae Tractatus" '
			'(Volume 1), published in Nuremberg by Simon Halbmayer in 1625; Kórnik Library / National Library of Poland.'
		),
		categories=('17th-century books', 'Daniel Schwenter', 'Books about geometry'),
		author_override='Daniel Schwenter (1585–1636)',
		date_override='1625',
	),
	CuratedBatch59Item(
		seq=10,
		stem='Willem Piso and Georg Marcgraf - Historia Naturalis Brasiliae (Amsterdam Louis Elzevir and Leiden Frans Hackius 1648 76.5 MP first edition title page, Polona BJ Cam. L. XV. 2a)',
		description_en=(
			'High-resolution 76.5-megapixel scan of the typographic first-edition title page of the pioneering 1648 '
			'scientific survey of South America, "Historia Naturalis Brasiliae" by Willem Piso (1611–1678) and Georg '
			'Marcgraf (1610–1644), sponsored by Count Johan Maurits of Nassau and published in Amsterdam by Louis '
			'Elzevir and Leiden by Frans Hackius in 1648; Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Historia Naturalis Brasiliae', 'Biblioteka Jagiellońska'),
		author_override='Willem Piso (1611–1678); Georg Marcgraf (1610–1644)',
		date_override='1648',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=12,
		stem='Nicolas Sanson and Nicolaes Visscher - Tabula nova totius Regni Poloniae (Amsterdam ca. 1700 hand-colored map of Poland, Polona ZZK 7 881)',
		description_en=(
			'Hand-colored Dutch Golden Age map of the Kingdom of Poland ("Tabula nova totius Regni Poloniae: '
			'Prussia, Cujavia, Mazovia...") by Nicolas Sanson (1600–1667), published in Amsterdam by Nicolaes '
			'Visscher around 1700; National Library of Poland.'
		),
		categories=('Old maps of Poland',),
		author_override='Nicolas Sanson (1600–1667); Nicolaes Visscher',
		date_override='ca. 1700',
	),
	CuratedBatch59Item(
		seq=13,
		stem='Johann Baptist Homann - Danubii fluminis ab urbe Belgrado per Mare Nigrum usque Constantinopolim (Nuremberg 1716 229 MP hand-colored map of the Lower Danube and Balkans, Polona ZZK 9 312)',
		description_en=(
			'High-resolution 229-megapixel scan of German cartographer Johann Baptist Homann\'s (1664–1724) '
			'hand-colored Baroque map of the Lower Danube from Belgrade through Wallachia, Bulgaria, and the Black '
			'Sea to Constantinople ("Danubii fluminis..."), published in Nuremberg in 1716; National Library of Poland.'
		),
		categories=('Old maps of the Danube', 'Old maps of the Balkans', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1716',
	),
	CuratedBatch59Item(
		seq=14,
		stem='Tobias Conrad Lotter - Stiria Ducatus (Augsburg ca. 1750 239 MP hand-colored Baroque map of the Duchy of Styria, Polona ZZK 7 364)',
		description_en=(
			'High-resolution 239-megapixel scan of Augsburg publisher Tobias Conrad Lotter\'s (1717–1777) '
			'hand-colored Baroque map of the Duchy of Styria ("Stiria Ducatus"), published around 1750; National '
			'Library of Poland.'
		),
		categories=('Old maps of Styria', 'Tobias Conrad Lotter'),
		author_override='Tobias Conrad Lotter (1717–1777)',
		date_override='ca. 1750',
	),
	CuratedBatch59Item(
		seq=15,
		stem='Theatri belli in Pomerania Citeriori Seven Years War theatre map (Berlin Royal Academy of Sciences 1761 313 MP hand-colored map of Western Pomerania, Polona ZZK 28 294)',
		description_en=(
			'Monumental 313-megapixel scan of the 1761 Seven Years\' War theatre map of Western Pomerania '
			'("Theatri belli in Pomerania Citeriori"), issued in Berlin under the auspices of the Royal Prussian '
			'Academy of Sciences in 1761; National Library of Poland.'
		),
		categories=('Old maps of Pomerania', "Maps of the Seven Years' War", "Seven Years' War"),
		author_override='Royal Prussian Academy of Sciences (Berlin, 1761)',
		date_override='1761',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=16,
		stem='Antonio Zatta - Li Palatinati di Mazovia Rawa e Plock (Venice 1782 94 MP hand-colored map of Masovia and Warsaw, Polona ZZK 22 729)',
		description_en=(
			'High-resolution 94-megapixel scan of Venetian publisher Antonio Zatta\'s (1722–1804) hand-colored '
			'copperplate map "Li Palatinati di Mazovia, Rawa, e Plock" (after Rizzi Zannoni\'s Atlas of Poland), '
			'published in Venice in 1782; National Library of Poland.'
		),
		categories=('Old maps of Poland', 'Masovia', 'Antonio Zatta'),
		author_override='Antonio Zatta (1722–1804)',
		date_override='1782',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=17,
		stem='Antonio Zatta - I Margraviati di Anspach e Bayreuth nella Franconia (Venice 1782 92 MP hand-colored map of Franconia and Bavaria, Polona ZZK 22 708)',
		description_en=(
			'High-resolution 92-megapixel scan of Venetian publisher Antonio Zatta\'s (1722–1804) hand-colored map '
			'of the Margraviates of Ansbach and Bayreuth in Franconia ("I Margraviati di Anspach, e Bayreuth nella '
			'Franconia"), published in Venice in 1782; National Library of Poland.'
		),
		categories=('Old maps of Franconia', 'Old maps of Bavaria', 'Antonio Zatta'),
		author_override='Antonio Zatta (1722–1804)',
		date_override='1782',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=18,
		stem='Louis Stanislas d Arcy Delarochette and William Faden - Italy with southern Germany and Dalmatia (London William Faden 1800 443.5 MP monumental engraved map, Polona ZZK 22 750)',
		description_en=(
			'Colossal 443.5-megapixel scan of Louis Stanislas d\'Arcy Delarochette\'s (1731–1802) engraved map '
			'"Italy: with the addition of the southern parts of Germany as far as Pettau in Stiria, Murlakia, '
			'Dalmatia...", published in London by royal geographer William Faden in 1800; National Library of Poland.'
		),
		categories=('Old maps of Italy', 'Old maps of Dalmatia', 'William Faden'),
		author_override="Louis Stanislas d'Arcy Delarochette (1731–1802); William Faden (1749–1836)",
		date_override='1800',
	),
	CuratedBatch59Item(
		seq=19,
		stem='Justus Perthes - Nordostliches Deutschland Saxony Prussia Mecklenburg and Pomerania (Gotha 1827 hand-colored map, Polona ZZK 3 511)',
		description_en=(
			'Hand-colored map of Northeastern Germany ("Nordöstliches Deutschland: enthält die Sächsischen Lande, '
			'die Preussischen Besitzungen an der Elbe und Oder..."), published in Gotha by Justus Perthes in 1827; '
			'National Library of Poland.'
		),
		categories=('Old maps of Germany',),
		author_override='Justus Perthes (Gotha, 1827)',
		date_override='1827',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=20,
		stem='Charles Knight SDUK - Germany 1 Holstein Hanover Mecklenburg Prussian States Saxony (London 1845 90 MP hand-colored map, Polona ZZK 22 962)',
		description_en=(
			'High-resolution 90-megapixel scan of the 1845 London hand-colored engraved map "Germany 1: Holstein, '
			'Hanover, Mecklenburg, the Prussian States, Saxony &c.", published by Charles Knight & Co.; National '
			'Library of Poland.'
		),
		categories=('Old maps of Germany',),
		author_override='Charles Knight & Co. (London, 1845)',
		date_override='1845',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=22,
		stem='Kazimierz Bachmatowicz - Wilno street scenes and urban types (Vilnius 1837 three-register lithograph, Polona G.11289)',
		description_en=(
			'Three-register lithographic print depicting everyday nineteenth-century street scenes, pedestrians, '
			'carriages, and urban life in Vilnius ("Wilno, scenki uliczne") by Polish–Belarusian–Lithuanian '
			'artist Kazimierz Bachmatowicz (1808–1837), 1837; National Library of Poland.'
		),
		categories=('Kazimierz Bachmatowicz', 'Vilnius in the 1830s'),
		use_artwork_template=True,
		author_override='Kazimierz Bachmatowicz (1808–1837)',
		date_override='1837',
	),
	CuratedBatch59Item(
		seq=24,
		stem='Ernest Lambeck - Panorama of Torun Thorn from across the Vistula (Torun ca. 1850 lithograph, Polona Teka 1-17)',
		description_en=(
			'Nineteenth-century lithographic panorama of Toruń ("Thorn") showing the medieval brick towers along '
			'the Vistula River, printed in Toruń by Ernest Lambeck around 1850; National Library of Poland.'
		),
		categories=('Toruń in art',),
		use_artwork_template=True,
		author_override='Ernest Lambeck (Toruń, ca. 1850)',
		date_override='ca. 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=25,
		stem='Charles Beyer - Battle of Jena 14 October 1806 (ca. 1850 63.6 MP Napoleonic Wars battle engraving, Polona G.7512-I)',
		description_en=(
			'High-resolution 63.6-megapixel scan of French engraver Charles Beyer\'s (1792–before 1863) historical '
			'battle engraving depicting the Napoleonic Battle of Jena on 14 October 1806, executed around 1850; '
			'National Library of Poland.'
		),
		categories=('Battle of Jena-Auerstedt',),
		use_artwork_template=True,
		author_override='Charles Beyer (1792–before 1863)',
		date_override='ca. 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=28,
		stem='Ernest Lambeck - Church of Saint James the Greater in Torun Die St. Jacobs Kirche (Torun ca. 1860 lithograph, Polona Teka 7-1)',
		description_en=(
			'Nineteenth-century architectural lithograph of the Brick Gothic Church of Saint James the Greater '
			'("Die St. Jacobs Kirche") in Toruń, printed by Ernest Lambeck around 1860; National Library of Poland.'
		),
		categories=('Church of Saint James the Greater (Toruń)', 'Toruń in art'),
		use_artwork_template=True,
		author_override='Ernest Lambeck (Toruń, ca. 1860)',
		date_override='ca. 1860',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=29,
		stem='Charles Beyer - Battle of Hohenlinden 3 December 1800 (pre-1863 57 MP winter battle engraving, Polona G.7548-I)',
		description_en=(
			'High-resolution 57-megapixel scan of Charles Beyer\'s (1792–before 1863) dramatic winter battle '
			'engraving depicting the Battle of Hohenlinden (3 December 1800) in snow-covered Bavarian forests; '
			'National Library of Poland.'
		),
		categories=('Battle of Hohenlinden',),
		use_artwork_template=True,
		author_override='Charles Beyer (1792–before 1863)',
		date_override='before 1863',
		allow_anonymous_override=True,
	),
	CuratedBatch59Item(
		seq=30,
		stem='Gdansk Motlawa River embankment and medieval Crane with sailing ships (1864 29 MP wood engraving, Polona G.25819-I)',
		description_en=(
			'High-resolution 29-megapixel scan of an 1864 wood engraving depicting the Motława River embankment, '
			'historic burgher houses, merchants, sailing vessels, and the medieval Crane in Gdańsk (Danzig); '
			'National Library of Poland.'
		),
		categories=('Gdańsk in art', 'Gdańsk in the 1860s'),
		use_artwork_template=True,
		author_override='Anonymous wood engraver (1864)',
		date_override='1864',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 59 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 59 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 59 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH59_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH59_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH59_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH59_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 59,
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
			f'UPLOADED [{order:02d}/{len(BATCH59_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 59,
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
		print(f'BATCH 59 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

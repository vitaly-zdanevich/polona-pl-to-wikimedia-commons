'''Download full-resolution IIIF scans and upload Polona.pl Batch 84 (26 verified 1401-1890
illuminated 1488 Statuta Regni Poloniae & 1492-1500 Suso/Gniezno incunabula, 1518 Kraków Erasmus
Querela pacis, 1707 London James Drake Anthropologia nova, 142-184 MP Pieter van der Keere/Homann/
Friedrich Handtke/Marengo maps, 1862 Karol Beyer Brühl & Staszic palaces, 44-71 MP Giacomo Brogi
St. Peter's Basilica/Roman Forum/Arch of Constantine & Félix Bonfils Damascus photos, and 1833
63 MP first lifetime edition of Chopin Piano Concerto No. 1 Op. 11: pushing our archive to
2,114 live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch84_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch84_discovery/meta.json')
FULL_DIR = Path('downloads/batch84_full')
RECEIPTS_PATH = Path('batch84_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Drake, James (1667-1707)': 1707,
	'Henryk Suzo (błogosławiony ; ok. 1295-1366) Autor': 1366,
	'Suso, Henricus': 1366,
	'Erazm z Rotterdamu (1467-1536)': 1536,
	'Lubin, Eilhard (1565-1621)': 1621,
	'Keere, Pieter van der (1571-1646)': 1646,
	'Homann, Johann Baptista (1664-1724)': 1724,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Handtke, Friedrich H. (1815-1879) Autor Rysunki': 1879,
	'Beyer, Karol (1818-1877)': 1877,
	'Bonfils, Félix (1831-1885)': 1885,
	'Brogi, Giacomo (1822-1881)': 1881,
	'Chopin, Fryderyk (1810-1849)': 1849,
	'Chopin, Fryderyk (1810-1849) Kompozytor': 1849,
	'Rzepko, Adolf (1825-1892). Kompozytor': 1892,
}


@dataclass(frozen=True)
class CuratedBatch84Item:
	'''Curated upload specification for one Polona Batch 84 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH84_ITEMS: tuple[CuratedBatch84Item, ...] = (
	CuratedBatch84Item(
		seq=1,
		stem='James Drake - Anthropologia Nova or A New System of Anatomy Vol. 1 (London Sam. Smith and Benj. Walford 1707 first edition title page, Polona SD XVIII.2.17081)',
		description_en=(
			'1707 London first-edition title page (printed for Sam. Smith and Benj. Walford) of English '
			'physician James Drake\'s (1667–1707) landmark anatomical textbook "Anthropologia Nova; or, '
			'A New System of Anatomy" Vol. I; National Library of Poland.'
		),
		categories=('1707 books', 'Books about anatomy', 'Books published in London'),
	),
	CuratedBatch84Item(
		seq=4,
		stem='Henry Suso - Horologium aeternae sapientiae illuminated rubricated leaf (Venice Petrus de Quarengiis 24 January 1492-1493 incunabulum, Polona SD Inc.Qu.416)',
		description_en=(
			'24 January 1492/1493 Venetian incunabulum opening leaf with hand-rubricated red initials '
			'(printed by Petrus de Quarengiis) of German Dominican mystic Henry Suso\'s (ca. 1295–1366) '
			'"Horologium aeternae sapientiae"; National Library of Poland.'
		),
		categories=('1493 books', 'Incunabula', 'Henry Suso', 'Books published in Venice'),
	),
	CuratedBatch84Item(
		seq=5,
		stem='Henry Suso - Horologium aeternae sapientiae Gothic woodcut title page (Cologne Johann Landen 9 September 1496 30 MP incunabulum, Polona Inc.11.II)',
		description_en=(
			'9 September 1496 Cologne Gothic incunabulum title page with sacred woodcut medallion (printed '
			'by Johann Landen) of Henry Suso\'s (ca. 1295–1366) "Horologium eternae sapientiae"; '
			'Franciscan Order Library collection.'
		),
		categories=('1496 books', 'Incunabula', 'Henry Suso', 'Books published in Cologne'),
	),
	CuratedBatch84Item(
		seq=8,
		stem='Statuta provincialia Gnesnensia Archdiocese of Gniezno statutes with calligraphic initial S (Strasbourg Johannes Gruninger 1500 incunabulum, Polona BJ St. Dr. Inc. 2276 II)',
		description_en=(
			'1500 Strasbourg Gothic incunabulum title page with calligraphic woodcut initial S (Johannes '
			'Grüninger and Friedrich Ruch) of the Polish ecclesiastical statutes "Statuta provincialia '
			'Gnesnensia"; Jagiellonian Library, Kraków.'
		),
		categories=('1500 books', 'Incunabula', 'Books published in Strasbourg', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch84Item(
		seq=9,
		stem='Constitutiones archiepiscoporum Gnesnensium medieval rubricated manuscript folio (ca. 1401-1450, Polona Rps 12598 III)',
		description_en=(
			'First half of the 15th century medieval paper manuscript opening folio with red rubricated '
			'incipit of "Constitutiones archiepiscoporum Gnesnensium" (Statutes of the Archbishops of '
			'Gniezno); National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'National Library of Poland'),
	),
	CuratedBatch84Item(
		seq=10,
		stem='Statuta Regni Poloniae first printed Statutes of the Kingdom of Poland hand-illuminated opening folio (Leipzig Mauritius Brandis 1488 incunabulum, Polona SD Inc.Qu.160)',
		description_en=(
			'1488 Leipzig hand-illuminated incunabulum opening folio with gold-and-blue decorated initial C '
			'and polychrome floral marginalia (printed by Mauritius Brandis) from the first printed edition '
			'of the "Statuta Regni Poloniae" (Statutes of Casimir the Great and later Polish kings); '
			'National Library of Poland.'
		),
		categories=('1488 books', 'Incunabula', 'Statutes of Casimir the Great', 'Books published in Leipzig'),
	),
	CuratedBatch84Item(
		seq=12,
		stem='Erasmus of Rotterdam - Querela pacis undique gentium ejectae profligataeque Renaissance woodcut border (Krakow Hieronim Wietor 30 April 1518 title page, Polona SD XVI.Qu.1652)',
		description_en=(
			'30 April 1518 Kraków Renaissance woodcut-border title page (printed by Hieronim Wietor) of '
			'Desiderius Erasmus\'s (1467–1536) pacifist treatise "Querela pacis undique gentium ejectae '
			'profligataeque" (The Complaint of Peace); National Library of Poland.'
		),
		categories=('1518 books', 'Desiderius Erasmus', 'Books published in Kraków'),
	),
	CuratedBatch84Item(
		seq=16,
		stem='Eilhard Lubin and Albrecht Carl Seutter - Ducatus Pomeraniae citerioris et ulterioris nova descriptio (Augsburg ca. 1760 30 MP map, Polona ZZK 34 143)',
		description_en=(
			'ca. 1760 Augsburg engraved map of Pomerania with Baltic sailing fleet ("Ducatus Pomeraniae '
			'citerioris et ulterioris... nova et ampla descriptio", published by Albrecht Carl Seutter) '
			'after Eilhard Lubin (1565–1621); National Library of Poland.'
		),
		categories=('1760s maps', 'Old maps of Pomerania', '18th-century maps of Pomerania'),
	),
	CuratedBatch84Item(
		seq=17,
		stem='Pieter van der Keere - Silesiae Ducatus nova descriptio 143 MP copperplate map of Silesia (Amsterdam 1621, Polona ZZK 34 015)',
		description_en=(
			'1621 Amsterdam ultra-high-resolution copperplate map "Silesiae Ducatus nova descriptio" by Dutch '
			'engraver and cartographer Pieter van der Keere (1571–1646); National Library of Poland.'
		),
		categories=('1621 maps', 'Pieter van der Keere', 'Old maps of Silesia', '17th-century maps of Silesia'),
	),
	CuratedBatch84Item(
		seq=18,
		stem='Johann Baptist Homann - Ducatus Meklenburgici tabula generalis 183 MP hand-colored Baroque map of Mecklenburg (Nuremberg ca. 1710, Polona ZZK 9 387)',
		description_en=(
			'ca. 1710 Nuremberg hand-colored copperplate map "Ducatus Meklenburgici tabula generalis" by '
			'Johann Baptist Homann (1664–1724); National Library of Poland.'
		),
		categories=('1710s maps', 'Maps by Johann Baptist Homann', 'Old maps of Mecklenburg', '18th-century maps of Germany'),
	),
	CuratedBatch84Item(
		seq=19,
		stem='Homann Heirs - Landgraviatus Thuringiae Tabula Generalis 182 MP hand-colored map of Thuringia (Nuremberg 1738, Polona ZZK 3 590)',
		description_en=(
			'1738 Nuremberg hand-colored copperplate map "Landgraviatus Thuringiae Tabula Generalis" '
			'(published by Homann Heirs / Homannsche Erben); National Library of Poland.'
		),
		categories=('1738 maps', 'Maps by Homannsche Erben', 'Old maps of Thuringia', '18th-century maps of Germany'),
	),
	CuratedBatch84Item(
		seq=20,
		stem='Johann Baptist Homann - Archiepiscopatus et Electoratus Coloniensis Cologne Julich and Berg 184 MP map (Nuremberg 1729-1750, Polona ZZK 3 346)',
		description_en=(
			'1729–1750 Nuremberg hand-colored copperplate map "Archiepiscopatus et Electoratus Coloniensis '
			'ut et Ducatuum Juliacensis et Montensis nec non Comitatus Meursiae" by Johann Baptist Homann '
			'(1664–1724); National Library of Poland.'
		),
		categories=('Maps by Johann Baptist Homann', 'Old maps of Cologne', '18th-century maps of Germany'),
	),
	CuratedBatch84Item(
		seq=22,
		stem='Schlacht von Marengo Karte 2 Battle of Marengo 1800 tactical battlefield map (1809 56 MP map, Polona ZZK 19 116)',
		description_en=(
			'1809 hand-tinted tactical military map "Schlacht von Marengo: Karte 2" depicting troop '
			'deployments around Alessandria and the Bormida River during Napoleon\'s 14 June 1800 Battle '
			'of Marengo; National Library of Poland.'
		),
		categories=('1809 maps', 'Battle of Marengo'),
	),
	CuratedBatch84Item(
		seq=25,
		stem='Friedrich Handtke - General-Karte vom Asowschen Meere Sea of Azov Kerch Strait and Crimea 162 MP map (Glogow C. Flemming 1850-1860, Polona ZZK 9 524)',
		description_en=(
			'1850–1860 Głogów (Glogau) large-format lithographed map "General-Karte vom Asowschen Meere" '
			'(C. Flemming) by German cartographer Friedrich H. Handtke (1815–1879), showing the Sea of Azov, '
			'Kerch Strait, eastern Crimea, Taganrog, Mariupol, and Berdyansk with coastal harbor insets; '
			'National Library of Poland.'
		),
		categories=('1850s maps', 'Friedrich Handtke', 'Old maps of the Sea of Azov'),
	),
	CuratedBatch84Item(
		seq=28,
		stem='Karol Beyer - Bruhl Palace Palac Bryllowski facade in Warsaw (Warsaw 1862 albumen photograph, Polona F.115626)',
		description_en=(
			'1862 Warsaw archival albumen photograph by Karol Beyer (1818–1877) showing the Baroque-Rococo '
			'courtyard and facade of the Brühl Palace ("Pałac Bryllowski", destroyed in 1944); '
			'National Library of Poland.'
		),
		categories=('Karol Beyer', 'Brühl Palace in Warsaw', '1862 in Warsaw', '1862 photographs'),
	),
	CuratedBatch84Item(
		seq=29,
		stem='Karol Beyer - Staszic Palace Dom Przyjaciol Nauk neoclassical facade in Warsaw (Warsaw 1862 albumen photograph, Polona F.115617)',
		description_en=(
			'1862 Warsaw archival albumen photograph by Karol Beyer (1818–1877) showing Antonio Corazzi\'s '
			'original neoclassical facade of the Staszic Palace ("Dom Przyjaciół Nauk") prior to its '
			'1890s Russian-Byzantine remodeling; National Library of Poland.'
		),
		categories=('Karol Beyer', 'Staszic Palace', '1862 in Warsaw', '1862 photographs'),
	),
	CuratedBatch84Item(
		seq=30,
		stem='Felix Bonfils - Four seated men in Damascus 71 MP albumen photograph (Syria ca. 1875, Polona F.20408)',
		description_en=(
			'ca. 1875 archival albumen photograph by French photographer Félix Bonfils (1831–1885) depicting '
			'four seated men in traditional dress in Damascus, Syria; National Library of Poland.'
		),
		categories=('Félix Bonfils', 'Damascus', '19th-century photographs of Syria'),
	),
	CuratedBatch84Item(
		seq=31,
		stem='Giacomo Brogi - Arch of Constantine and Colosseum in Rome 56 MP albumen print (Rome ca. 1870, Polona F.12384)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) depicting the Arch of '
			'Constantine with the Colosseum rising behind it in Rome ("Roma, arco di Costantino con il '
			'Colosseo"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Arch of Constantine (Rome)', '19th-century photographs of Italy'),
	),
	CuratedBatch84Item(
		seq=32,
		stem='Giacomo Brogi - Roman Forum excavations panorama from Campanile of Santa Francesca Romana 56 MP albumen print (Rome ca. 1870, Polona F.12441)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) showing an elevated panorama '
			'of the Roman Forum during 19th-century archaeological excavations from the bell tower of '
			'Santa Francesca Romana ("Roma, Foro Romano, panorama dal Campanile di S. Francesca Romana"); '
			'National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Forum Romanum', '19th-century photographs of Italy'),
	),
	CuratedBatch84Item(
		seq=33,
		stem='Giacomo Brogi - Interior nave and Bernini baldachin of St. Peter Basilica in Rome 57 MP albumen print (Rome ca. 1870, Polona F.12391)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) showing the vaulted nave and '
			'Bernini\'s baldachin inside St. Peter\'s Basilica in Rome ("Roma, basilica di S. Pietro, '
			'interno"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Interior of Saint Peter\'s Basilica', '19th-century photographs of Italy'),
	),
	CuratedBatch84Item(
		seq=34,
		stem='Giacomo Brogi - Andrea Pisano hexagonal relief Invention of Sound Jubal on Giotto Bell Tower Florence 44 MP albumen print (Florence ca. 1875, Polona F.20815)',
		description_en=(
			'ca. 1875 archival albumen photograph by Giacomo Brogi (1822–1881) documenting Andrea Pisano\'s '
			'14th-century marble relief "Invenzione del suono" (Jubal / Invention of Music) on Giotto\'s '
			'Bell Tower in Florence; National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Giotto\'s Bell Tower', '19th-century photographs of Italy'),
	),
	CuratedBatch84Item(
		seq=35,
		stem='Frederic Chopin - Marche funebre Op. 35 illustrated portrait medallion cover (Warsaw Gebethner and Wolff ca. 1890, Polona BJ Muz. 6112)',
		description_en=(
			'ca. 1890 Warsaw illustrated lithograph cover with medallion portrait of Chopin (Gebethner & '
			'Wolff) for Frédéric Chopin\'s (1810–1849) "Marche funèbre" from Piano Sonata No. 2 Op. 35; '
			'Jagiellonian Library, Kraków.'
		),
		categories=('Frédéric Chopin', 'Piano Sonata No. 2 (Chopin)', 'Sheet music of Frédéric Chopin', 'Sheet music from Poland', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch84Item(
		seq=37,
		stem='Adolf Rzepko after Stanislaw Moniuszko - Portefeuille des jeunes pianistes Op. 12 No. 9 Rokiczana (Warsaw Gebethner and Wolff ca. 1880 30 MP cover, Polona Mus.III.71.174-9)',
		description_en=(
			'ca. 1880 Warsaw lithographed title page (Gebethner & Wolff) of Polish composer Adolf Rzepko\'s '
			'(1825–1892) piano transcription "Portefeuille des jeunes pianistes" Op. 12 No. 9 on Stanisław '
			'Moniuszko\'s "Rokiczana"; National Library of Poland.'
		),
		categories=('Stanisław Moniuszko', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch84Item(
		seq=39,
		stem='Frederic Chopin - 1er Concerto pour le piano avec accompagnement d orchestre Op. 11 dedicated to F. Kalkbrenner (Paris Maurice Schlesinger 1833 63 MP first edition title page, Polona Mus.III.79.483)',
		description_en=(
			'1833 Paris first lifetime edition engraved title page (Maurice Schlesinger) of Frédéric '
			'Chopin\'s (1810–1849) Piano Concerto No. 1 in E minor, Op. 11 ("1er Concerto pour le piano '
			'avec accompagnement d\'orchestre"), dedicated to Friedrich Kalkbrenner; National Library of Poland.'
		),
		categories=('Frédéric Chopin', 'Sheet music of Frédéric Chopin', 'Sheet music from France', 'National Library of Poland'),
	),
	CuratedBatch84Item(
		seq=40,
		stem='Frederic Chopin - Zakochana Mazurek illustrated portrait cover (Warsaw Gebethner and Wolff ca. 1880, Polona BJ Muz. 10285)',
		description_en=(
			'ca. 1880 Warsaw illustrated cover with Chopin medallion portrait (Gebethner & Wolff) for the '
			'vocal-mazurka edition "Zakochana: mazurek" after Frédéric Chopin (1810–1849); '
			'Jagiellonian Library, Kraków.'
		),
		categories=('Frédéric Chopin', 'Mazurkas by Frédéric Chopin', 'Sheet music of Frédéric Chopin', 'Sheet music from Poland', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch84Item(
		seq=41,
		stem='Frederic Chopin edited by Karl Klindworth - Douze grandes Etudes Op. 10 No. 7 in C major (Berlin Bote and Bock ca. 1875 score, Polona BJ Muz. 10472)',
		description_en=(
			'ca. 1875 Berlin engraved score (Ed. Bote & G. Bock / Moscow P. Jurgenson, edited by Karl '
			'Klindworth) of Frédéric Chopin\'s (1810–1849) Étude Op. 10 No. 7 in C major ("Douze grandes '
			'Études"); Jagiellonian Library, Kraków.'
		),
		categories=('Frédéric Chopin', 'Sheet music of Frédéric Chopin', 'Sheet music from Germany', 'Biblioteka Jagiellońska'),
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
	'''Download full-resolution Polona Batch 84 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH84_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH84_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH84_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH84_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 84,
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
			f'UPLOADED [{order:02d}/{len(BATCH84_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 84,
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
		print(f'BATCH 84 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

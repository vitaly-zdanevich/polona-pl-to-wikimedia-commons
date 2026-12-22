'''Download full-resolution IIIF scans and upload Polona.pl Batch 40 (20 museum-grade 1425-1852 illuminated manuscripts, medieval/early-modern legal statutes, antique world/regional maps, and historic prints: including 1425 Breviarium Cracoviense, 1470-1480 Horae Beatae Mariae Virginis, 1500 Breviarium Caminense, 1524 & 1528 Italian gold-leaf illuminated Augustinian Antiphonaria from the Czartoryski Library, 1536 Masovian Statutes, 1617-1623 Courland Statutes, 1685 Krakow Jurists Statutes, 1584 Stefan Batory woodcut, ca. 1700 67 MP Siege of Syracuse engraving, 1790-1800 57 MP Khotyn Fortress watercolor, 1835 Charles Beyer Siege of Danzig 1807, 1840-1841 Moritz Scholtz Warsaw Astronomical Observatory, 330 MP Edme Mentelle Pays-Bas, 156 MP 1748 Homann Heirs East Indies & Philippines, 1790 Rigobert Bonne double-hemisphere world map, and 216-240 MP 1820 Walch & Heinrich Keller Switzerland maps) to Wikimedia Commons.

Saves deterministic upload receipts to `batch40_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch40_manuscripts_naval_levant/meta.json')
FULL_DIR = Path('downloads/batch40_full')
RECEIPTS_PATH = Path('batch40_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Zienkiewicz, Jan (1825-1888)': 1888,
	'Mentelle, Edme (1730-1815)': 1815,
	'Bonne, Rigobert (1727-1795). Autor': 1795,
	'Keller, Heinrich (1778-1862)': 1862,
}


@dataclass(frozen=True)
class CuratedBatch40Item:
	'''Curated upload specification for one Polona Batch 40 manuscript, map, or historic print.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH40_ITEMS: tuple[CuratedBatch40Item, ...] = (
	CuratedBatch40Item(
		seq=1,
		stem='King Stefan Batory (Stephen Bathory) - 1584 Polish Renaissance woodcut portrait from Jakub Wujek Postilla Catholica (1849 woodblock impression, Polona G.10532-III)',
		description_en=(
			'16th-century Polish Renaissance woodcut portrait of King Stefan Batory (Stephen Báthory, 1533–1586), '
			'printed in 1849 from the original 1584 woodblock used on the verso of the title page of Jakub Wujek\'s '
			'"Postilla Catholica" (Kraków, 1584).'
		),
		categories=('Portraits of Stefan Batory', 'Stefan Batory'),
		use_artwork_template=True,
		date_override='1584 (1849 impression from original woodblock)',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=2,
		stem='Siege of Syracuse (212 BC) - Archimedes burning mirrors and naval grappling engines against the Roman fleet, ca. 1700 copperplate engraving (Polona G.50076-I)',
		description_en=(
			'Baroque copperplate engraving depicting the Siege of Syracuse (212 BC) during the Second Punic War, '
			'showing Archimedes\' legendary burning mirrors and naval cranes defending the harbor walls against '
			'the besieging Roman fleet, ca. 1700.'
		),
		categories=('Archimedes in art', 'Archimedes'),
		use_artwork_template=True,
		date_override='ca. 1700',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=3,
		stem='Khotyn Fortress on the Dniester - Chotim, wie es vor dem Kriege im Jahre 1786 war, 1790-1800 German architectural watercolor and wash view (Polona BJ Graf. I.R. 443)',
		description_en=(
			'Late 18th-century German pen, ink, and watercolor view titled "Chotim, wie es vor dem Kriege im Jahre '
			'1786 war", depicting Khotyn Fortress on the Dniester River prior to the 1788 Austro-Turkish siege; '
			'preserved in the Jagiellonian Library (Biblioteka Jagiellońska), Kraków, 1790–1800.'
		),
		categories=('Khotyn Fortress in art', 'Khotyn Fortress', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		date_override='1790–1800',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=5,
		stem='Anton Tepplar - Zygmunt August II krol Polski (Portrait of King Sigismund II Augustus of Poland), 1833 lithograph (Polona G.3596-I)',
		description_en=(
			'1833 lithographic portrait of King Sigismund II Augustus of Poland and Grand Duke of Lithuania '
			'(1520–1572), titled "Zygmunt August II [!] król Polski", by Anton Tepplar (1804–after 1839).'
		),
		categories=('Sigismund II August of Poland',),
		use_artwork_template=True,
		author_override='Anton Tepplar (1804–after 1839)',
		date_override='1833',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=7,
		stem='Charles Beyer - Siege de Dantzig (Siege of Danzig 1807 during the War of the Fourth Coalition), ca. 1835 French steel engraving (Polona G.7521-I)',
		description_en=(
			'French historical engraving "Siège de Dantzig" depicting the 1807 Siege of Danzig (Gdańsk) during the '
			'Napoleonic War of the Fourth Coalition, engraved by Charles Beyer (1792–before 1863), ca. 1835.'
		),
		categories=('Siege of Gdańsk (1807)', 'Sieges of Gdańsk', 'Gdańsk in art', 'Napoleonic Wars'),
		use_artwork_template=True,
		author_override='Charles Beyer (1792–before 1863)',
		date_override='ca. 1835',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=10,
		stem='Moritz Scholtz - Observatorium w Warszawie (Astronomical Observatory of the University of Warsaw from Widoki Warszawy), 1840-1841 lithograph (Polona G.847-sz.)',
		description_en=(
			'Early Warsaw architectural lithograph "Observatorium w Warszawie = L\'Observatoire à Varsovie" (plate 9 '
			'from the series "Widoki Warszawy"), executed by pioneer Warsaw lithographer and daguerreotypist Moritz '
			'(Maurycy) Scholtz (fl. ca. 1840–1850), 1840–1841.'
		),
		categories=('Warsaw University Astronomical Observatory', 'Warsaw in art'),
		use_artwork_template=True,
		author_override='Moritz (Maurycy) Scholtz (fl. ca. 1840–1850)',
		date_override='1840–1841',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=12,
		stem='Jan Zienkiewicz - Zygmunt August (Portrait of King Sigismund II Augustus of Poland), 1852 lithograph (Polona G.63539-I)',
		description_en=(
			'Mid-19th-century lithographic portrait of King Sigismund II Augustus of Poland (1520–1572) wearing the '
			'royal crown and collar, drawn by Polish artist Jan Zienkiewicz (1825–1888), 1852.'
		),
		categories=('Sigismund II August of Poland',),
		use_artwork_template=True,
		author_override='Jan Zienkiewicz (1825–1888)',
		date_override='1852',
	),
	CuratedBatch40Item(
		seq=15,
		stem='Edme Mentelle - Pays-Bas en 4 feuilles (Large-scale 18th-century French dissected map of the Low Countries), Paris ca. 1780-1799 map (Polona ZZK 20 615)',
		description_en=(
			'Large-scale 18th-century French dissected folding map "Pays-Bas en 4 feuilles" covering the Dutch '
			'Republic, the Austrian Netherlands, and neighboring Rhineland territories, compiled and published in '
			'Paris by French geographer Edme Mentelle (1730–1815), late 18th century.'
		),
		categories=('Old maps of the Netherlands', '18th-century maps of the Netherlands', 'Old maps of Belgium', 'Edme Mentelle'),
		author_override='Edme Mentelle (1730–1815)',
		date_override='18th century (ca. 1780–1799)',
	),
	CuratedBatch40Item(
		seq=16,
		stem='Homann Heirs - Carte des Indes Orientales sheet 2 (Sunda Islands, Philippines Archipelago, Borneo, and Moluccas), Nuremberg 1748 hand-colored map (Polona ZZK 9 545)',
		description_en=(
			'Hand-colored 1748 German copperplate map (second sheet of "Carte des Indes Orientales") depicting the '
			'Sunda Islands (Java, Borneo, Sulawesi), the Philippine Archipelago, the Moluccas, and the Malay '
			'Peninsula, published in Nuremberg by Homann Heirs (Homannsche Erben), 1748.'
		),
		categories=('Maps by Homannsche Erben', 'Old maps of Southeast Asia', 'Old maps of the Philippines', '18th-century maps of Asia'),
		author_override='Homann Heirs (Homannsche Erben, Nuremberg)',
		date_override='1748',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=18,
		stem='Rigobert Bonne - Double-hemisphere world map from Atlas de toutes les parties connues du globe terrestre, ca. 1790 map (Polona ZZK 0.239)',
		description_en=(
			'Late 18th-century double-hemisphere world map opening Rigobert Bonne\'s (1727–1795) "Atlas de toutes '
			'les parties connues du globe terrestre : dressé pour l\'Histoire philosophique et politique des '
			'établissemens et du commerce des Européens dans les deux Indes", ca. 1790.'
		),
		categories=('Old maps of the world', 'Rigobert Bonne'),
		author_override='Rigobert Bonne (1727–1795)',
		date_override='ca. 1790',
	),
	CuratedBatch40Item(
		seq=21,
		stem='Johann Walch - Carte generale de la Suisse oder die Helvetische Republik in XXII Cantone eingetheilt, Augsburg 1820 hand-colored map (Polona ZZK 1 883)',
		description_en=(
			'Large-format hand-colored copperplate map of the 22 Swiss cantons titled "Carte générale de la Suisse : '
			'oder die Helvetische Republik in XXII Cantone eingetheilt", published in Augsburg by the firm of Johann '
			'Walch (1757–1815), 1820.'
		),
		categories=('Old maps of Switzerland', '19th-century maps of Switzerland'),
		author_override='Johann Walch publishing house (Augsburg)',
		date_override='1820',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=22,
		stem='Heinrich Keller - Carte itineraire de la Suisse (Large-format French edition Swiss road and alpine map), Paris 1820 map (Polona ZZK 20 612)',
		description_en=(
			'Large-scale 1820 French edition of Swiss cartographer Heinrich Keller\'s (1778–1862) celebrated alpine '
			'travel map "Carte itinéraire de la Suisse", published in Paris by Hyacinthe Langlois, 1820.'
		),
		categories=('Old maps of Switzerland', '19th-century maps of Switzerland', 'Heinrich Keller'),
		author_override='Heinrich Keller (1778–1862)',
		date_override='1820',
	),
	CuratedBatch40Item(
		seq=24,
		stem='Breviarium Cracoviense (1425 medieval illuminated Krakow breviary manuscript opening folio, Polona BJ Rkp. 1256 III)',
		description_en=(
			'Opening folio with Gothic script and red-and-blue penwork flourished initials from the 1425 medieval '
			'Latin liturgical manuscript "Breviarium Cracoviense", preserved in the Jagiellonian Library '
			'(Biblioteka Jagiellońska), Kraków.'
		),
		categories=('15th-century illuminated manuscripts', 'Breviaries', 'Latin-language manuscripts', 'Illuminated manuscripts in Poland', 'Biblioteka Jagiellońska'),
		date_override='1425',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=26,
		stem='Horae Beatae Mariae Virginis (1470-1480 late medieval illuminated Book of Hours calendar folio, Polona BJ Rkp. 7901 I)',
		description_en=(
			'Illuminated calendar folio with red and blue Gothic initials from a 1470–1480 medieval Latin Book of '
			'Hours ("Horae Beatae Mariae Virginis"), preserved in the Jagiellonian Library (Biblioteka '
			'Jagiellońska), Kraków.'
		),
		categories=('15th-century illuminated manuscripts', 'Books of Hours', 'Latin-language manuscripts', 'Biblioteka Jagiellońska'),
		date_override='1470–1480',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=29,
		stem='Breviarium Caminense (1500 Pomeranian medieval Latin breviary manuscript calendar leaf, Polona Rps 8059 I)',
		description_en=(
			'Rubricated liturgical calendar leaf from the 1500 Latin manuscript "Breviarium Caminense" (Cammin '
			'Diocese Breviary), preserved in the National Library of Poland (Biblioteka Narodowa), Warsaw.'
		),
		categories=('15th-century manuscripts', 'Breviaries', 'Latin-language manuscripts', 'Manuscripts in Poland'),
		date_override='1500',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=30,
		stem='Antiphonarium Ordinis Aeremitarum Sancti Augustini (1524 Italian Renaissance gold-leaf illuminated choir manuscript, Polona Czartoryski 2830 V Rkps)',
		description_en=(
			'Renaissance Italian gold-leaf illuminated choir-book folio with historiated initial and floral marginal '
			'medallions from "Antiphonarium Ordinis Aeremitarum Sancti Augustini" (Italy, 1524), preserved in the '
			'Princes Czartoryski Library (Biblioteka Książąt Czartoryskich), Kraków.'
		),
		categories=('16th-century illuminated manuscripts', 'Antiphonaries', 'Latin-language manuscripts', 'Illuminated manuscripts in Poland', 'Czartoryski Library in Kraków'),
		date_override='1524',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=31,
		stem='Antiphonarium Ordinis Aeremitarum Sancti Augustini (1528 Italian Renaissance gold-leaf illuminated choir manuscript, Polona Czartoryski 2831 V Rkps)',
		description_en=(
			'Renaissance Italian gold-leaf illuminated choir-book folio with architectural historiated initial and '
			'botanical border from "Antiphonarium Ordinis Aeremitarum Sancti Augustini" (Italy, 1528), preserved '
			'in the Princes Czartoryski Library (Biblioteka Książąt Czartoryskich), Kraków.'
		),
		categories=('16th-century illuminated manuscripts', 'Antiphonaries', 'Latin-language manuscripts', 'Illuminated manuscripts in Poland', 'Czartoryski Library in Kraków'),
		date_override='1528',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=33,
		stem='Statuta et consuetudines terrarum Mazoviae (1536 Renaissance Latin legal manuscript of the Statutes of Masovia, Polona Rps 3074 III)',
		description_en=(
			'Opening title leaf of the 1536 Renaissance Latin legal manuscript codifying the "Statuta et '
			'consuetudines terrarum Mazoviae" (Statutes and customs of the Duchy of Masovia), preserved in the '
			'National Library of Poland (Biblioteka Narodowa), Warsaw.'
		),
		categories=('16th-century manuscripts', 'Latin-language manuscripts', 'Manuscripts in Poland', 'Duchy of Masovia', 'Statutes'),
		date_override='1536',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=34,
		stem='Cuhrlandische Statuta (ca. 1617-1623 calligraphic legal manuscript of the Statutes of the Duchy of Courland, Polona Rps 3076 II)',
		description_en=(
			'Calligraphic title leaf of the early 17th-century legal codex "Cuhrländische Statuta" (Statutes of '
			'the Duchy of Courland and Semigallia, ca. 1617–1623), preserved in the National Library of Poland '
			'(Biblioteka Narodowa), Warsaw.'
		),
		categories=('17th-century manuscripts', 'Duchy of Courland and Semigallia', 'Statutes', 'Manuscripts in Poland'),
		date_override='ca. 1617–1623',
		allow_anonymous_override=True,
	),
	CuratedBatch40Item(
		seq=35,
		stem='In Statuta Contubernii iurisperitorum (1685 Krakow jurists guild reformed statutes Latin manuscript, Polona BJ Rkp. 5485 II)',
		description_en=(
			'Opening folio of the 1685 Latin legal manuscript "In Statuta Contubernii iurisperitorum a. 1685 die '
			'19 Sept. reformata" (Reformed statutes of the Kraków jurists\' confraternity), preserved in the '
			'Jagiellonian Library (Biblioteka Jagiellońska), Kraków.'
		),
		categories=('17th-century manuscripts', 'Latin-language manuscripts', 'Statutes', 'Biblioteka Jagiellońska'),
		date_override='1685',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 40 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 40 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 40 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH40_ITEMS, 1):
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] seq={item.seq} ({oid}): {decision.reason}')
		if dry_run:
			title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
			print(
				f'DRY-RUN [{order:02d}/{len(BATCH40_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH40_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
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
				f'DOWNLOADED [{order:02d}/{len(BATCH40_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 40,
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
			page_index=0,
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
			f'UPLOADED [{order:02d}/{len(BATCH40_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 40,
			'order': order,
			'seq': item.seq,
			'object_id': oid,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.page_url(0),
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
		print(f'BATCH 40 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

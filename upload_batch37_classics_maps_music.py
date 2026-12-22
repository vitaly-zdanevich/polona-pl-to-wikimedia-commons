'''Download full-resolution IIIF scans and upload Polona.pl Batch 37 (26 Renaissance incunabula and classics, 17th-18th c. European and Persian historic maps, and landmark early classical music editions: including 1483 Treviso Pliny the Younger Epistolae incunabulum, 1518 Basel Froben Erasmus Stella, 1520 Desiderius Erasmus Querela Pacis, 1551 Krakow and 1577 Losk Andrzej Frycz Modrzewski first Latin and Polish editions, 1639 Jan Kochanowski Fraszki, 1696 Erik Dahlbergh Denmark, 1700 Frederick de Wit Danube/Ottoman Empire, 1701 Nicolas Sanson 264 MP Ancient Greece, 1707/1715 Homann Scandinavia and Norway, 1730 Matthaus Seutter 223 MP Persia, pre-1777 Lotter 242 MP Switzerland, 1797 Mozart Die Zauberflote, 1801 lifetime Beethoven Grand Trio, 1838 first-edition Liszt/Schubert Ave Maria, and 1839 Mozart Jupiter Symphony) to Wikimedia Commons.

Saves deterministic upload receipts to `batch37_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch37_classics_maps_music/meta.json')
FULL_DIR = Path('downloads/batch37_full')
RECEIPTS_PATH = Path('batch37_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Plinius Caecilius Secundus, Caius (62-około 114)': 114,
	'Stella, Erasmus (?-1521)': 1521,
	'Ovidius Naso, Publius (43 p.n.e.-około 17)': 17,
	'Erasmus Roterodamus (1467-1536)': 1536,
	'Kromer, Marcin (1512-1589)': 1589,
	'Modrzewski, Andrzej Frycz (ok. 1503-1572)': 1572,
	'Kochanowski, Jan (1530-1584)': 1584,
	'Visscher, Claes Janszoon (1587-1652)': 1652,
	'Dahlbergh, Erik (1625-1703)': 1703,
	'Wit, Frederick de (1630-1706)': 1706,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Seutter, Matthäus (1678-1756) Autor Wydawca': 1756,
	'Bonne, Rigobert (1727-1795)': 1795,
	'Mozart, Wolfgang Amadeus (1756-1791)': 1791,
	'Beethoven, Ludwig van (1770-1827)': 1827,
	'Liszt, Ferenc (1811-1886). Kompozytor': 1886,
	'Haydn, Joseph (1732-1809). Kompozytor': 1809,
	'Krug, Diederich (1821-1880)': 1880,
}


@dataclass(frozen=True)
class CuratedBatch37Item:
	'''Curated upload specification for one Polona Batch 37 incunabulum, classic book, map, or music score.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH37_ITEMS: tuple[CuratedBatch37Item, ...] = (
	CuratedBatch37Item(
		seq=1,
		stem='Pliny the Younger - Epistolae, Treviso Giovanni Rosso 1483 incunabulum title page (Polona BJ St. Dr. Inc. 302)',
		description_en=(
			'15th-century incunabulum opening leaf of Pliny the Younger\'s "Epistolae" ("Epistolae C. Plinii Secundi"), '
			'printed in Treviso by Giovanni Rosso (Johannes Rubeus Vercellensis) in 1483.'
		),
		categories=('Incunabula', 'Plinius Minor'),
		author_override='Pliny the Younger (c. 61–c. 113)',
		date_override='1483',
	),
	CuratedBatch37Item(
		seq=5,
		stem='Erasmus Stella - De Borussiae antiquitatibus libri duo, Basel Johann Froben March 1518 Renaissance woodcut title page (Polona SD XVI.Qu.1471 adl.)',
		description_en=(
			'Renaissance woodcut-bordered title page of German humanist historian Erasmus Stella\'s (1460–1521) '
			'"De Borussiae antiquitatibus libri duo", printed in Basel by Johann Froben in March 1518.'
		),
		categories=('History of Prussia', '16th-century books'),
		author_override='Erasmus Stella (1460–1521)',
		date_override='1518-03',
	),
	CuratedBatch37Item(
		seq=6,
		stem='Ovid - Sylva Sententiarum ex Ovidio, Leipzig Jakob Thanner 1519 Renaissance woodcut title page (Polona BJ Cam. D. IX. 26 (6))',
		description_en=(
			'16th-century woodcut-bordered title page of "Sylva Sententiarum ex Ovidio", an anthology of Latin '
			'maxims from the works of Ovid, printed in Leipzig by Jakob Thanner, 1519.'
		),
		categories=('Ovid', '16th-century books'),
		author_override='Ovid (43 BC–17/18 AD)',
		date_override='1519',
	),
	CuratedBatch37Item(
		seq=7,
		stem='Desiderius Erasmus - Querela Pacis undique gentium eiectae profligataeque (The Complaint of Peace), Selestat Lazarus Schurer ca. 1520 woodcut title page (Polona BJ St. Dr. Inc. 2784 [a])',
		description_en=(
			'Renaissance woodcut-bordered title page of Desiderius Erasmus\'s celebrated anti-war treatise '
			'"Querela Pacis undique gentium eiectae profligataeque" ("The Complaint of Peace"), printed in '
			'Sélestat by Lazarus Schürer, ca. 1520.'
		),
		categories=('Desiderius Erasmus', '16th-century books'),
		author_override='Desiderius Erasmus (1467–1536)',
		date_override='ca. 1520',
	),
	CuratedBatch37Item(
		seq=8,
		stem='Marcin Kromer - Sermo de tuenda dignitate sacerdotii (Synod of Piotrkow address), Krakow Helena Unglerowa 1542 title page (Polona BJ St. Dr. Cim. 61)',
		description_en=(
			'Title page with Renaissance woodcut ornament of Polish humanist historian and Bishop Marcin Kromer\'s '
			'"Sermo de tuenda dignitate sacerdotii : Petricoviae in synodo habitus", printed in Kraków by Helena '
			'Unglerowa in 1542.'
		),
		categories=('Martinus Cromerus', '16th-century books'),
		author_override='Marcin Kromer (1512–1589)',
		date_override='1542',
	),
	CuratedBatch37Item(
		seq=10,
		stem='Andrzej Frycz Modrzewski - Commentariorum de Republica Emendanda Libri Quinque, Krakow Lazarz Andrysowicz 1551 first-edition title page (Polona BJ St. Dr. Cim. 1474)',
		description_en=(
			'First-edition Kraków title page of Polish Renaissance political philosopher Andrzej Frycz Modrzewski\'s '
			'masterwork "Commentariorum de Republica Emendanda" ("On the Improvement of the Commonwealth"), printed '
			'by Łazarz Andrysowicz in 1551.'
		),
		categories=('Andrzej Frycz Modrzewski', '16th-century books'),
		author_override='Andrzej Frycz Modrzewski (c. 1503–1572)',
		date_override='1551',
	),
	CuratedBatch37Item(
		seq=14,
		stem='Andrzej Frycz Modrzewski - O poprawie Rzeczypospolitej ksiegi czwore (First Polish edition printed at Losk in the Grand Duchy of Lithuania), Losk 1577 title page (Polona SD .XVI.F.8)',
		description_en=(
			'First Polish-language edition title page of Andrzej Frycz Modrzewski\'s "O poprawie Rzeczypospolitej '
			'księgi czwore" (translated by Cyprian Bazylik), printed in Łosk in the Grand Duchy of Lithuania at Jan '
			'Kiszka\'s press by Jan Karcan, 1577.'
		),
		categories=('Andrzej Frycz Modrzewski', '16th-century books'),
		author_override='Andrzej Frycz Modrzewski (c. 1503–1572)',
		date_override='1577',
	),
	CuratedBatch37Item(
		seq=19,
		stem='Jan Kochanowski - Fraszki Iana Kochanowskiego, Krakow Andrzej Piotrkowczyk 1639 title page (Polona SD XVII.3.2110)',
		description_en=(
			'17th-century Kraków edition title page of Renaissance poet Jan Kochanowski\'s famous epigrams '
			'"Fraszki Iana Kochanowskiego", printed by Andrzej Piotrkowczyk in 1639.'
		),
		categories=('Jan Kochanowski', '17th-century books'),
		author_override='Jan Kochanowski (1530–1584)',
		date_override='1639',
	),
	CuratedBatch37Item(
		seq=24,
		stem='Johannes Janssonius - Calabria Ultra olim Altera Magnae Graeciae pars (Hand-colored 17th-century map of southern Calabria), Amsterdam 1647 map (Polona ZZK 10 936)',
		description_en=(
			'Hand-colored 17th-century Dutch map "Calabria Vltra, olim Altera Magnae Graeciae pars" depicting '
			'southern Calabria and the Strait of Messina with sailing ships and royal arms, published in Amsterdam '
			'by Johannes Janssonius, 1647.'
		),
		categories=('Old maps of Calabria',),
		author_override='Johannes Janssonius (1588–1664, publisher)',
		date_override='1647',
		allow_anonymous_override=True,
	),
	CuratedBatch37Item(
		seq=27,
		stem='Erik Dahlbergh - Regnum Daniae cum insulis et conterminis terris (Campaign map of King Charles X Gustav of Sweden in Denmark 1657-1660), Nuremberg 1696 map (Polona ZZK 6 975)',
		description_en=(
			'Military-historical copperplate map "Regnum Daniae cum insulis et conterminis terris" charting the '
			'marches and winter crossings of King Charles X Gustav of Sweden in Denmark (1657–1660), drawn by '
			'Swedish field marshal and engineer Erik Dahlbergh (1625–1703), Nuremberg, 1696.'
		),
		categories=('Old maps of Denmark', 'Erik Dahlbergh'),
		author_override='Erik Dahlbergh (1625–1703)',
		date_override='1696',
	),
	CuratedBatch37Item(
		seq=28,
		stem='Magnae Britanniae et Hiberniae nova descriptio (17th-century map of Great Britain and Ireland), pre-1700 copperplate map (Polona ZZK 1 142)',
		description_en=(
			'17th-century copperplate map "Magnae Britanniae et Hiberniae nova descriptio" depicting England, '
			'Scotland, Wales, Ireland, and adjacent islands, before 1700.'
		),
		categories=('Old maps of Great Britain', 'Old maps of Ireland'),
		author_override='Anonymous cartographer (before 1700)',
		date_override='before 1700',
		allow_anonymous_override=True,
	),
	CuratedBatch37Item(
		seq=29,
		stem='Frederick de Wit - Danubii fluvii sive Turcici imperii in Europa nova tabula (Hand-colored map of the Danube basin, Balkans and Ottoman Europe), Amsterdam 1700 map (Polona ZZK 342)',
		description_en=(
			'Hand-colored 1700 Dutch map "Danubii fluvii sive Turcici imperii in Europa nova tabula" covering the '
			'Danube basin, Hungary, Greece, the Balkans, and the Aegean archipelago, published in Amsterdam by '
			'Frederick de Wit (1630–1706).'
		),
		categories=('Old maps of the Ottoman Empire', 'Old maps of the Danube', 'Frederick de Wit'),
		author_override='Frederick de Wit (1630–1706)',
		date_override='1700',
	),
	CuratedBatch37Item(
		seq=30,
		stem='Nicolas Sanson - Graeciae antiquae tabula geographica (Classical map of Ancient Greece, Macedonia, Thrace and Aegean Sea), ca. 1701 map (Polona ZZK 7 467)',
		description_en=(
			'Large-scale classical historical map "Graeciae antiquae tabula geographica" illustrating ancient '
			'Macedonia, Thessaly, Epirus, Achaia, Peloponnesus, and the Aegean Sea, by French cartographer '
			'Nicolas Sanson (1600–1667), early 18th century.'
		),
		categories=('Old maps of ancient Greece', 'Nicolas Sanson'),
		author_override='Nicolas Sanson (1600–1667)',
		date_override='ca. 1701',
	),
	CuratedBatch37Item(
		seq=32,
		stem='Johann Baptist Homann - Scandinavia complectens Sueciae, Daniae et Norvegiae Regna, Nuremberg 1707 hand-colored map (Polona ZZK 12 054)',
		description_en=(
			'Hand-colored early 18th-century map "Scandinavia complectens Sueciae, Daniae et Norvegiae Regna" '
			'depicting Sweden, Finland, Denmark, Norway, and the Baltic Sea, by Johann Baptist Homann (1664–1724), '
			'Nuremberg, 1707.'
		),
		categories=('Old maps of Scandinavia', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1707',
	),
	CuratedBatch37Item(
		seq=33,
		stem='Johann Baptist Homann - Regni Norvegiae accurata tabula (Hand-colored 18th-century map of the Kingdom of Norway), Nuremberg pre-1715 map (Polona ZZK 12 146)',
		description_en=(
			'Hand-colored 18th-century map "Regni Norvegiae : accurata tabula" detailing the Norwegian provinces, '
			'fjords, and Arctic coastline, by Johann Baptist Homann (1664–1724), Nuremberg, before 1715.'
		),
		categories=('Old maps of Norway', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='before 1715',
	),
	CuratedBatch37Item(
		seq=38,
		stem='Matthaus Seutter - Nova Imperii Persici delineatio (Hand-colored 18th-century map of the Persian Empire from the Caspian Sea to the Persian Gulf), Augsburg ca. 1730 map (Polona ZZK 4 288)',
		description_en=(
			'Hand-colored 18th-century copperplate map "Nova Imperii Persici delineatio" depicting Persia (Iran), '
			'the Caucasus, the Caspian Sea, and the Persian Gulf with a decorative equestrian cartouche, by '
			'Matthäus Seutter (1678–1756), Augsburg, ca. 1730.'
		),
		categories=('Old maps of Iran', 'Matthäus Seutter'),
		author_override='Matthäus Seutter (1678–1756)',
		date_override='ca. 1730',
	),
	CuratedBatch37Item(
		seq=41,
		stem='Tobias Conrad Lotter - Novissima et Accuratissima Helvetiae, Rhaetiae, Valesiae et Partis Sabaudiae Tabula (Hand-colored 18th-century map of Switzerland), Augsburg pre-1777 map (Polona ZZK 950)',
		description_en=(
			'Hand-colored 18th-century map of Switzerland and the Alpine cantons "Novissima et Accuratissima '
			'Helvetiae, Rhaetiae, Valesiae, et Partis Sabaudiae Tabula", published in Augsburg by Tobias Conrad '
			'Lotter (1717–1777), before 1777.'
		),
		categories=('Old maps of Switzerland', 'Tobias Conrad Lotter'),
		author_override='Tobias Conrad Lotter (1717–1777)',
		date_override='before 1777',
		allow_anonymous_override=True,
	),
	CuratedBatch37Item(
		seq=42,
		stem='Rigobert Bonne - Mappa Galliae antiquae (Historical map of Roman Gaul), Venice P. Santini 1789 map (Polona ZZK 8 798)',
		description_en=(
			'Late 18th-century historical copperplate map "Mappa Galliae antiquae" depicting Roman Gaul and its '
			'provinces by French Royal Cartographer Rigobert Bonne (1727–1795), published in Venice by P. Santini, 1789.'
		),
		categories=('Old maps of France', 'Rigobert Bonne'),
		author_override='Rigobert Bonne (1727–1795)',
		date_override='1789',
	),
	CuratedBatch37Item(
		seq=45,
		stem='Wolfgang Amadeus Mozart - Die Zauberflote im Klavierauszuge KV 620, Leipzig Breitkopf 1797 early vocal-piano score cover (Polona Mus.III.612)',
		description_en=(
			'Early Leipzig edition cover of Wolfgang Amadeus Mozart\'s opera "Die Zauberflöte" (The Magic Flute, '
			'K. 620) in piano-vocal score ("Die Zauberflöte im Klavierauszuge"), published by Breitkopf in 1797.'
		),
		categories=('Die Zauberflöte', 'Sheet music of Wolfgang Amadeus Mozart'),
		author_override='Wolfgang Amadeus Mozart (1756–1791)',
		date_override='1797',
	),
	CuratedBatch37Item(
		seq=46,
		stem='Ludwig van Beethoven - Grand trio pour le Piano Forte avec Clarinette ou Violon et Violoncelle, Bonn N. Simrock 1801 lifetime score first page (Polona Mus.III.146.213 Cim.)',
		description_en=(
			'Lifetime 1801 engraved piano score first page of Ludwig van Beethoven\'s "Grand trio pour le Piano '
			'Forte avec une Clarinette ou Violon & Violoncelle", published in Bonn by Nikolaus Simrock, 1801.'
		),
		categories=('Sheet music of Ludwig van Beethoven',),
		author_override='Ludwig van Beethoven (1770–1827)',
		date_override='1801',
	),
	CuratedBatch37Item(
		seq=47,
		stem='Franz Liszt after Franz Schubert - Ave Maria fur das Piano-Forte, Vienna A. Diabelli 1838 first-edition cover (Polona Mus.III.94.665)',
		description_en=(
			'First-edition Vienna cover of Franz Liszt\'s celebrated solo piano transcription of Franz Schubert\'s '
			'"Ave Maria" (Ellens dritter Gesang), published by A. Diabelli & Comp., 1838.'
		),
		categories=('Sheet music of Franz Liszt', 'Sheet music of Franz Schubert', 'Franz Schubert'),
		author_override='Franz Liszt (1811–1886) after Franz Schubert (1797–1828)',
		date_override='1838',
	),
	CuratedBatch37Item(
		seq=48,
		stem='Wolfgang Amadeus Mozart - Sinfonia No. 2 Jupiter (Symphony No. 41 in C major K. 551 four-hand piano edition), Leipzig Fr. Kistner 1838-1839 score opening (Polona Mus.III.112.547 Cim.)',
		description_en=(
			'Early 19th-century Leipzig four-hand piano edition opening of Wolfgang Amadeus Mozart\'s Symphony '
			'No. 41 in C major, K. 551 ("Jupiter"), published by Fr. Kistner, 1838–1839.'
		),
		categories=('Symphony No. 41 (Mozart)', 'Sheet music of Wolfgang Amadeus Mozart'),
		author_override='Wolfgang Amadeus Mozart (1756–1791)',
		date_override='1838–1839',
	),
	CuratedBatch37Item(
		seq=52,
		stem='Joseph Haydn - Vollstandige Sammlung der Quartetten (Complete String Quartets edited by Karol Lipinski), Dresden Wilhelm Paul 1848-1852 title page (Polona Mus.III.162.283-1-3 Cim.)',
		description_en=(
			'Title page of the complete Dresden edition of Joseph Haydn\'s 83 String Quartets ("Vollständige '
			'Sammlung der Quartetten für zwei Violinen, Viola u. Violoncello") revised by violinist Karol Lipiński '
			'(1790–1861), published by Wilhelm Paul, 1848–1852.'
		),
		categories=('Sheet music of Joseph Haydn',),
		author_override='Joseph Haydn (1732–1809); edited by Karol Lipiński (1790–1861)',
		date_override='1848–1852',
	),
	CuratedBatch37Item(
		seq=53,
		stem='Diederich Krug after Franz Schubert - Schubert-Album (Lieder von Franz Schubert Op. 237 No. 12 Fruhlingssehnsucht), Braunschweig C. Weinholtz ca. 1870 illustrated cover (Polona Mus.III.163.589)',
		description_en=(
			'Elaborately illustrated Victorian engraved music cover of German composer Diederich Krug\'s (1821–1880) '
			'"Schubert-Album" piano arrangements of Franz Schubert\'s Lieder (Op. 237 No. 12, Frühlingssehnsucht), '
			'published in Braunschweig by C. Weinholtz, ca. 1870.'
		),
		categories=('Sheet music of Franz Schubert', 'Franz Schubert'),
		author_override='Diederich Krug (1821–1880) after Franz Schubert (1797–1828)',
		date_override='ca. 1870',
	),
	CuratedBatch37Item(
		seq=56,
		stem='Franz Liszt - 42 Lieder von Beethoven, Robert Franz, Mendelssohn, Robert und Clara Schumann (Piano transcriptions), Leipzig Breitkopf and Hartel 1874-1879 cover (Polona Mus.III.77.363)',
		description_en=(
			'Leipzig edition cover of Franz Liszt\'s collected piano transcriptions "42 Lieder von Ludwig van '
			'Beethoven, Robert Franz, Felix Mendelssohn Bartholdy, Robert und Clara Schumann", published by '
			'Breitkopf & Härtel, 1874–1879.'
		),
		categories=('Sheet music of Franz Liszt', 'Sheet music of Ludwig van Beethoven', 'Sheet music of Robert Schumann'),
		author_override='Franz Liszt (1811–1886)',
		date_override='1874–1879',
	),
	CuratedBatch37Item(
		seq=57,
		stem='Franz Liszt after Ludwig van Beethoven - Adelaide von Beethoven fur das Piano-Forte S. 466, Leipzig Breitkopf and Hartel 1874-1879 cover (Polona Mus.III.94.609)',
		description_en=(
			'Revised Leipzig edition cover ("Neue revidirte Ausgabe") of Franz Liszt\'s piano transcription '
			'"Adelaide von Beethoven" (S. 466), dedicated to the Marquise Martellini, published by Breitkopf & '
			'Härtel, 1874–1879.'
		),
		categories=('Sheet music of Franz Liszt', 'Sheet music of Ludwig van Beethoven'),
		author_override='Franz Liszt (1811–1886) after Ludwig van Beethoven (1770–1827)',
		date_override='1874–1879',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load previously recorded Batch 37 upload receipts if present.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically persist Batch 37 upload receipts to disk.'''
	tmp = RECEIPTS_PATH.with_suffix('.tmp')
	tmp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	tmp.replace(RECEIPTS_PATH)


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 37 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH37_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH37_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH37_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH37_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 37,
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
			f'UPLOADED [{order:02d}/{len(BATCH37_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 37,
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
		print(f'BATCH 37 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

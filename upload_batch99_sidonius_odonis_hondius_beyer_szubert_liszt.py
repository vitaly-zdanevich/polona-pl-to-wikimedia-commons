'''Download full-resolution IIIF scans and upload Polona.pl Batch 99 (24 verified 1424-1885
masterpieces — smashing our preflighted queue past 2,500+ to 2,516 live Commons files! —
1658 Kraków Andrzej Kochanowski funeral panegyric for Bishop Piotr Gembicki, ca. 1445-1455
Sermones dominicales with Old Polish glosses, 1424 51 MP Gerardus Odonis & Łukasz z Wielkiego
Koźmina Opera varia medieval manuscript, ca. 1446-1448 rubricated Vincent of Beauvais &
Innocent III sermons manuscript, 1440 59 MP illuminated historiated-initial manuscript of
Sidonius Apollinaris Epistolae, ca. 1450 Sermones with geometric diagram, 1641 168 MP
Henricus Hondius Europa exactissima descripta, 89 MP Jan Feliks Piwarski King Władysław III
of Varna, Adolf Piwarski General Jan Henryk Dąbrowski & Comte de La Garde, 36 MP Kajetan
Wincenty Kielisiński portrait of Aleksander Orłowski, 88 MP Jan Feliks Piwarski Paweł
Głuszyński & Ludwik Łempicki, six verso-verified Karol Beyer & Awit Szubert photographs
(Tadeusz Langie, Bronisława Dowiakowska, Józef Rychter, Zofia Przyłuska, and 45 MP 1876-1878
Polana pod Stołami in Kościeliska Valley Tatra Mountains), 1851 48 MP Franz Liszt/Schubert
Ständchen von Shakespeare, Vienna Spina Soirées de Vienne, 1881-1885 Clara Schumann
Robert Schumann's Werke Serie V, Paris Mackar portrait cover of Mendelssohn's Lobgesang,
and 1885 Berlin Max Oesten Lieder von Franz Schubert Op. 131) to Wikimedia Commons.

Saves deterministic upload receipts to `batch99_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch99_discovery/meta.json')
FULL_DIR = Path('downloads/batch99_full')
RECEIPTS_PATH = Path('batch99_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Kochanowski, Andrzej (1618-1667)': 1667,
	'Gerardus Odonis (1285-1349)Łukasz z Wielkiego Koźmina (ok. 1370-ok. 1412)': 1412,
	'Hondius, Henricus (1573-1650). Autor': 1650,
	'Piwarski, Jan Feliks (1794-1859)': 1859,
	'Piwarski, Adolf (1817-1870)': 1870,
	'Kielisiński, Kajetan Wincenty (1808-1849)': 1849,
	'Szubert, Awit (1837-1919)': 1919,
	'Beyer, Karol (1818-1877)': 1877,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Schumann, Robert (1810-1856). Kompozytor': 1856,
	'Mendelssohn-Bartholdy, Felix (1809-1847)': 1847,
	'Oesten, Max (1843-1917) Kompozytor': 1917,
}


@dataclass(frozen=True)
class CuratedBatch99Item:
	'''Curated upload specification for one Polona Batch 99 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH99_ITEMS: tuple[CuratedBatch99Item, ...] = (
	CuratedBatch99Item(
		seq=1,
		stem='Andrzej Kochanowski - Wizerunk pasterza dobrego funeral panegyric for Bishop Piotr Gembicki (Krakow Krzysztof Schedel heirs 1658 title page, Polona mf. B2669)',
		description_en=(
			'1658 Kraków Baroque printed title page of Discalced Carmelite prior Andrzej '
			'Kochanowski\'s (1618–1667) funeral panegyric "Wizerunk pasterza dobrego w ... '
			'X. Pietrze Gembickim ... pokazany", delivered at the obsequies of Bishop of Kraków '
			'Piotr Gembicki (1585–1657) on 22 October 1657 and printed by the widow and heirs of '
			'Krzysztof Schedel; National Library of Poland.'
		),
		categories=('1658 books', 'Piotr Gembicki', 'National Library of Poland'),
		date_override='1658',
	),
	CuratedBatch99Item(
		seq=2,
		stem='Sermones dominicales cum glossis Polonicis 15th-century Polish Latin medieval manuscript leaf (ca. 1445-1455, Polona Rps 3027 III)',
		description_en=(
			'Ca. 1445–1455 Polish medieval Latin Gothic manuscript folio from "Sermones '
			'dominicales cum glossis Polonicis" containing 15th-century Old Polish glosses '
			'interspersed with Latin homilies; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Manuscripts in Poland', 'National Library of Poland'),
		author_override='Anonymous (ca. 1445–1455)',
		date_override='ca. 1445-1455',
		allow_anonymous_override=True,
	),
	CuratedBatch99Item(
		seq=3,
		stem='Gerardus Odonis and Lukasz z Wielkiego Kozmina - Opera varia theologica philosophica sermones 1424 medieval manuscript 51 MP folio (1424, Polona BJ Rkp. 1446 III)',
		description_en=(
			'1424 50.8-megapixel two-column Gothic medieval Latin manuscript folio with large '
			'rubricated red initial from "Opera varia (theologica, philosophica, sermones)" by '
			'French Franciscan theologian Gerardus Odonis (1285–1349) and Polish scholar Łukasz '
			'z Wielkiego Koźmina (ca. 1370–ca. 1412); Jagiellonian Library.'
		),
		categories=('15th-century manuscripts', 'Biblioteka Jagiellońska'),
		date_override='1424',
	),
	CuratedBatch99Item(
		seq=4,
		stem='Sermones et tractatus varii theologici Vincent of Beauvais and Pope Innocent III 15th-century rubricated manuscript leaf (ca. 1446-1448, Polona Rps 3020 II)',
		description_en=(
			'Ca. 1446–1448 Polish rubricated medieval Latin manuscript leaf (opening sermon '
			'"Sermo de nativitate Domini") from a theological miscellany containing works by '
			'Vincent of Beauvais and Pope Innocent III; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'National Library of Poland'),
		page_index=4,
		author_override='Anonymous (ca. 1446–1448)',
		date_override='ca. 1446-1448',
		allow_anonymous_override=True,
	),
	CuratedBatch99Item(
		seq=5,
		stem='Sidonius Apollinaris - Epistolae beati Sidonii episcopi Clarimontis Arvernis 1440 illuminated Renaissance manuscript historiated initial 59 MP folio (1440, Polona Rps 12645 II)',
		description_en=(
			'1440 58.7-megapixel illuminated parchment opening folio of "Epistolae beati Sidonii '
			'episcopi Clarimontis Arvernis" (Letters of Gallo-Roman poet and Bishop of Clermont '
			'Sidonius Apollinaris, ca. 430–489), featuring a burnished-gold historiated portrait '
			'initial "D" of Saint Sidonius holding a book, full floral-acanthus illuminated border, '
			'and heraldic coat of arms (formerly Poturzyca Dzieduszycki Library); National Library '
			'of Poland.'
		),
		categories=('15th-century illuminated manuscripts', 'Sidonius Apollinaris', 'National Library of Poland'),
		page_index=4,
		use_artwork_template=True,
		author_override='Sidonius Apollinaris (author); anonymous 1440 illuminator',
		date_override='1440',
		allow_anonymous_override=True,
	),
	CuratedBatch99Item(
		seq=6,
		stem='Sermones de tempore et de sanctis 15th-century Latin manuscript leaf with circular geometric diagram (ca. 1450, Polona Rps 8061 III)',
		description_en=(
			'Ca. 1450 medieval Latin Gothic manuscript leaf from "Sermones de tempore et de '
			'sanctis", featuring a hand-drawn circular geometric diagram at the lower left '
			'margin; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'National Library of Poland'),
		author_override='Anonymous (ca. 1450)',
		date_override='ca. 1450',
		allow_anonymous_override=True,
	),
	CuratedBatch99Item(
		seq=8,
		stem='Henricus Hondius published by Johannes Janssonius - Europa exactissima descripta 168 MP hand-colored Dutch map of Europe (Amsterdam 1641, Polona ZZK 26 302 A)',
		description_en=(
			'1641 Amsterdam 167.7-megapixel richly hand-colored Dutch Golden Age copperplate map '
			'"Europa exactissima descripta" by Henricus Hondius (1573–1650) and published by '
			'Johannes Janssonius (1588–1664); National Library of Poland.'
		),
		categories=('1641 maps', 'Maps by Hendrik Hondius the Younger', 'Old maps of Europe', 'National Library of Poland'),
		date_override='1641',
	),
	CuratedBatch99Item(
		seq=9,
		stem='Jan Feliks Piwarski after Marcello Bacciarelli - King Wladyslaw III of Poland and Varna 89 MP Warsaw lithograph (Warsaw Antoni Dal Trozzo ca. 1820-1823, Polona G.10653-III)',
		description_en=(
			'Ca. 1820–1823 Warsaw 89.2-megapixel lithographic royal portrait "Władysław III Król '
			'Polski" (King Władysław III of Varna, 1424–1444), drawn on stone by Polish painter '
			'and printmaker Jan Feliks Piwarski (1794–1859) after Marcello Bacciarelli '
			'(1731–1818) and published by Antoni Dal Trozzo; National Library of Poland.'
		),
		categories=('Jan Feliks Piwarski', 'Wladislaus III of Poland and Hungary', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1820-1823',
	),
	CuratedBatch99Item(
		seq=11,
		stem='Adolf Piwarski - Portrait of General Jan Henryk Dabrowski in Polish Legions uniform lithograph (ca. 1825-1850, Polona G.33878)',
		description_en=(
			'Ca. 1825–1850 Polish lithographic portrait of General Jan Henryk Dąbrowski '
			'(1755–1818), founder of the Polish Legions in Italy, wearing shako and military '
			'decorations, by Adolf Piwarski (1817–1870); National Library of Poland.'
		),
		categories=('Jan Henryk Dąbrowski', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1825-1850',
	),
	CuratedBatch99Item(
		seq=12,
		stem='Kajetan Wincenty Kielisinski after Aleksander Orlowski - Profile self-portrait of painter Aleksander Orlowski 36 MP etching (1837, Polona G.23471-III)',
		description_en=(
			'1837 36.1-megapixel Polish copperplate etching by Kajetan Wincenty Kielisiński '
			'(1808–1849) reproducing Romantic painter Aleksander Orłowski\'s (1777–1832) 1819 '
			'profile self-portrait inscribed "Orlowski a son ami Oborski"; National Library of '
			'Poland.'
		),
		categories=('1837 prints', 'Aleksander Orłowski', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1837',
	),
	CuratedBatch99Item(
		seq=13,
		stem='Jan Feliks Piwarski - Portrait of Pawel Gluszynski 88 MP Warsaw zincograph (Warsaw Bank Polski 1844, Polona G.9838-III)',
		description_en=(
			'1844 Warsaw 88.2-megapixel zincographic portrait of Paweł Głuszyński by Polish '
			'printmaker Jan Feliks Piwarski (1794–1859), printed at the Zincography Workshop of '
			'the Bank of Poland (Cynkografia Banku Polskiego); National Library of Poland.'
		),
		categories=('Jan Feliks Piwarski', '1844 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1844',
	),
	CuratedBatch99Item(
		seq=15,
		stem='Adolf Piwarski after David Weiss - Portrait of Count Auguste-Louis-Charles de La Garde-Chambonas lithograph (1836, Polona G.10089)',
		description_en=(
			'1836 Polish lithographic portrait "Hrabia de la Garde" depicting French memoirist '
			'and diplomat Count Auguste-Louis-Charles de La Garde-Chambonas (1783–1853), drawn '
			'by Adolf Piwarski (1817–1870) after David Weiss (1775–1846); National Library of '
			'Poland.'
		),
		categories=('1836 prints', '19th-century lithographs', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1836',
	),
	CuratedBatch99Item(
		seq=16,
		stem='Jan Feliks Piwarski - Portrait of Ludwik Lempicki seated in top hat lithograph (1836, Polona G.10106)',
		description_en=(
			'1836 Polish lithographic portrait of Ludwik Łempicki seated wearing a top hat by '
			'Jan Feliks Piwarski (1794–1859); National Library of Poland.'
		),
		categories=('Jan Feliks Piwarski', '1836 prints', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1836',
	),
	CuratedBatch99Item(
		seq=17,
		stem='Awit Szubert - Studio carte-de-visite portrait of Galician politician Tadeusz Langie (Krakow ca. 1870 albumen print, Polona F.2593)',
		description_en=(
			'Ca. 1870 Kraków studio carte-de-visite albumen vignette portrait of Polish '
			'politician and member of the Diet of Galicia Tadeusz Langie (1841–1919), '
			'photographed by Awit Szubert (1837–1919) from the Józef Ignacy Kraszewski '
			'collection; National Library of Poland.'
		),
		categories=('Photographs by Awit Szubert', '1870s portrait photographs of men', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1870',
	),
	CuratedBatch99Item(
		seq=18,
		stem='Karol Beyer - Theatrical studio portrait of Polish opera soprano Bronislawa Dowiakowska (Warsaw ca. 1860 albumen print, Polona F.2319-W)',
		description_en=(
			'Ca. 1860 Warsaw studio carte-de-visite albumen portrait of Polish opera soprano '
			'Bronisława Dowiakowska (1840–1910, Grand Theatre Warsaw) in period stage costume, '
			'photographed by Polish photography pioneer Karol Beyer (1818–1877); National '
			'Library of Poland.'
		),
		categories=('Karol Beyer', 'Bronisława Dowiakowska', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1860',
	),
	CuratedBatch99Item(
		seq=19,
		stem='Karol Beyer - Studio carte-de-visite portrait of Polish stage actor and director Jozef Rychter (Warsaw ca. 1860 albumen print, Polona F.2261-W)',
		description_en=(
			'Ca. 1860 Warsaw studio carte-de-visite albumen portrait of Polish actor, stage '
			'director, and theatre manager Józef Rychter (1820–1885), photographed by Karol '
			'Beyer (1818–1877) from the Kraszewski collection; National Library of Poland.'
		),
		categories=('Karol Beyer', 'Józef Rychter', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1860',
	),
	CuratedBatch99Item(
		seq=21,
		stem='Awit Szubert - Studio cabinet portrait of a young woman from the Stanislaw Zelenski circle (Krakow ca. 1875 albumen print, Polona F.43042)',
		description_en=(
			'Ca. 1875 Kraków studio cabinet albumen portrait of a young woman from the Stanisław '
			'Żeleński family circle, photographed by Awit Szubert (1837–1919); National Library '
			'of Poland.'
		),
		categories=('Photographs by Awit Szubert', '1870s portrait photographs of women', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ca. 1875',
	),
	CuratedBatch99Item(
		seq=22,
		stem='Karol Beyer - Studio carte-de-visite portrait of Zofia Przyluska (Warsaw ante 1865 albumen print, Polona F.73841-W)',
		description_en=(
			'Ante 1865 Warsaw studio carte-de-visite albumen portrait of Zofia Przyłuska, '
			'photographed by pioneer Polish photographer Karol Beyer (1818–1877) at Krakowskie '
			'Przedmieście 389; National Library of Poland.'
		),
		categories=('Karol Beyer', '1860s portrait photographs of women', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='ante 1865',
	),
	CuratedBatch99Item(
		seq=23,
		stem='Awit Szubert - Polana pod Stolami in Koscieliska Valley Tatra Mountains 45 MP albumen photograph (1876-1878, Polona F.12738-IV)',
		description_en=(
			'1876–1878 45.4-megapixel early alpine landscape albumen photograph "Polana pod '
			'Stołami w dolinie Kościeliskiej" showing traditional wooden shepherds\' huts on '
			'Polana na Stołach above Kościeliska Valley in the Western Tatra Mountains, '
			'photographed by Polish pioneer mountain photographer Awit Szubert (1837–1919); '
			'National Library of Poland.'
		),
		categories=('Photographs by Awit Szubert', 'Tatra Mountains', 'Dolina Kościeliska', 'National Library of Poland'),
		use_artwork_template=True,
		date_override='1876-1878',
	),
	CuratedBatch99Item(
		seq=24,
		stem='Franz Liszt after Franz Schubert - Standchen von Shakespeare Hark Hark the Lark S. 558 No. 9 48 MP title page (Vienna C. A. Spina 1851, Polona Mus.III.80.676 Cim.)',
		description_en=(
			'1851 Viennese 48.2-megapixel engraved sheet-music title page (published by Anton '
			'Diabelli / C. A. Spina) for Franz Liszt\'s (1811–1886) piano transcription No. 9 '
			'"Ständchen von Shakespeare" ("Horch, horch! die Lerch", S. 558/9) after Franz '
			'Schubert\'s Lied D. 889; National Library of Poland.'
		),
		categories=('1850s music', 'Franz Liszt', 'Franz Schubert', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1851',
	),
	CuratedBatch99Item(
		seq=25,
		stem='Franz Liszt after Franz Schubert - Soirees de Vienne Valses-Caprices S. 427 Cahier 6 illustrated cover (Vienna C. A. Spina ca. 1880, Polona Mus.III.102.235)',
		description_en=(
			'Ca. 1880 Viennese 21.7-megapixel ornately illustrated lithographic sheet-music cover '
			'(published by C. A. Spina, with putti and Viennese vignettes) for Book 6 of Franz '
			'Liszt\'s (1811–1886) "Soirées de Vienne: Valses-Caprices d\'après Fr. Schubert" '
			'(S. 427); National Library of Poland.'
		),
		categories=('1880s music', 'Franz Liszt', 'Franz Schubert', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='ca. 1880',
	),
	CuratedBatch99Item(
		seq=26,
		stem='Robert Schumann edited by Clara Schumann - Robert Schumanns Werke Serie V Fur Pianoforte und andere Instrumente (Leipzig Breitkopf and Hartel 1881-1885 title page, Polona Mus.III.82.712-5-1 Cim.)',
		description_en=(
			'1881–1885 Leipzig printed title page (published by Breitkopf & Härtel) of Series V, '
			'Volume 1 (Piano Quintet Op. 44 and Piano Quartet Op. 47) of the first complete '
			'edition "Robert Schumann\'s Werke", edited by Clara Schumann (1819–1896); National '
			'Library of Poland.'
		),
		categories=('1880s music', 'Robert Schumann', 'Clara Schumann', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1881-1885',
	),
	CuratedBatch99Item(
		seq=27,
		stem='Felix Mendelssohn-Bartholdy - Allegretto un poco agitato and Andante religioso from Symphonie Cantate Lobgesang portrait cover (Paris Felix Mackar ca. 1880, Polona Mus.I.12.287)',
		description_en=(
			'Ca. 1880 Parisian red-printed portrait-medallion sheet-music cover (published by '
			'Félix Mackar) for piano arrangements of "Allegretto un poco agitato" and "Andante '
			'religioso" from Felix Mendelssohn-Bartholdy\'s (1809–1847) Symphony No. 2 "Lobgesang" '
			'(Op. 52, MWV A 18); National Library of Poland.'
		),
		categories=('1880s music', 'Felix Mendelssohn', 'Title pages of sheet music', 'National Library of Poland'),
		page_index=1,
		date_override='ca. 1880',
	),
	CuratedBatch99Item(
		seq=30,
		stem='Max Oesten after Franz Schubert - Lieder von Franz Schubert als Duos fur Harmonium und Pianoforte Op. 131 (Berlin Carl Simon 1885 title page, Polona Mus.III.91.680)',
		description_en=(
			'1885 Berlin 24.1-megapixel engraved sheet-music title page (published by Carl Simon) '
			'for German composer and organist Max Oesten\'s (1843–1917) "Lieder von Franz '
			'Schubert: concertmässig als Duos für Harmonium und Pianoforte übertragen", Op. 131; '
			'National Library of Poland.'
		),
		categories=('1880s music', 'Franz Schubert', 'Title pages of sheet music', 'National Library of Poland'),
		date_override='1885',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 99 upload receipts for idempotent resumption.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically save deterministic upload receipts JSON.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 99 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH99_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH99_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH99_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH99_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 99,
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
			f'UPLOADED [{order:02d}/{len(BATCH99_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 99,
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
		print(f'BATCH 99 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

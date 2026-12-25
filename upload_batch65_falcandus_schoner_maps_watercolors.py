'''Download full-resolution IIIF scans and upload Polona.pl Batch 65 (19 verified 1489-1857 Renaissance/Baroque scholarly first editions, monumental 159-257 MP maps of the Danube, Naples, and European Russia, and Polish architectural drawings/watercolors: including 17 March 1489 Strasbourg Historia Alexandri Magni incunabulum, 1541 Basel Henricus Petri Ptolemy Opera Omnia, 1546 Paris Wechel Greek-Latin Ptolemy Geographia, 1 September 1550 Paris editio princeps Hugo Falcandus Historia de rebus gestis in Siciliae regno, 1551 Nuremberg Johannes Schöner Opera mathematica red-and-black woodcut title page, 1571 Wittenberg first-edition Joachim Cureus Gentis Silesiae Annales, 1599 Silesia Nathanael Tilesius Musica treatise, 1611 Dobromyl Stanisław Orzechowski Annales, 1644 Königsberg Albert Linemann Memoria secularis Acad. mathematica, 1692 Düsseldorf Giorgio Maria Rapparini & Sebastiano Moratelli Didone opera libretto, 1598 Venice Descrittione del Regno della Polonia, 1684 Rome 159 MP Giacomo Cantelli Corso del Danubio, pre-1715 Nuremberg 219 MP Johann Baptist Homann Regni Neapolis Tabula, 1812 Carte de la campagne de Russie, 1812-1814 Paris 257 MP Dépôt général de la Guerre Carte de la Russie Européenne, 18th-c. 73 MP Imperial Palace architectural elevation drawing, ca. 1836 53 MP Gdańsk Main Town Hall engraving, 1834-1841 Carl Wilhelm Ullrich Kraków panorama, and 1857 61.5 MP Andrzej Grabowski watercolor of Nowy Wiśnicz Town Hall before its 1863 fire) to Wikimedia Commons.

Saves deterministic upload receipts to `batch65_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch65_discovery/meta.json')
FULL_DIR = Path('downloads/batch65_full')
RECEIPTS_PATH = Path('batch65_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Klaudiusz Ptolemeusz (ok. 100-ok. 168)': 168,
	'Falcandus, Hugo (11..-1200?)': 1200,
	'Schöner, Johannes (1477-1547)': 1547,
	'Curaeus, Joachim (1532-1573)': 1573,
	'Tilesius, Nathanael (ca 1565-1616)': 1616,
	'Orzechowski, Stanisław Okszyc (1513-1566)': 1566,
	'Linemann, Albert (1603-1653)': 1653,
	'Rapparini, Giorgio Maria (1660-1726)': 1726,
	'Cantelli, Giacomo (1643-1695)': 1695,
	'Homann, Johann Baptist (1664-1724). Autor': 1724,
	'Ullrich, Carl Wilhelm (1815-1875) Rytownik': 1875,
	'Grabowski, Andrzej (1833-1886)': 1886,
}


@dataclass(frozen=True)
class CuratedBatch65Item:
	'''Curated upload specification for one Polona Batch 65 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH65_ITEMS: tuple[CuratedBatch65Item, ...] = (
	CuratedBatch65Item(
		seq=1,
		stem='Leo of Naples - Historia Alexandri Magni (Strasbourg Georg Husner 17 March 1489 incunabulum title page, Polona SD Inc.F.1228)',
		description_en=(
			'Gothic-type incunabulum title page of "Historia Alexandri Magni regis Macedonie de preliis" (Leo of '
			'Naples\'s medieval Latin Alexander Romance), printed in Strasbourg by Georg Husner (Printer of the '
			'1483 Jordanus de Quedlinburg) on 17 March 1489; National Library of Poland.'
		),
		categories=('Incunabula', '15th-century books', 'Alexander the Great'),
		author_override='Leo of Naples (10th century); Georg Husner (printer, Strasbourg)',
		date_override='1489-03-17',
		allow_anonymous_override=True,
	),
	CuratedBatch65Item(
		seq=2,
		stem='Claudius Ptolemy - Omnia quae extant opera Geographia excepta (Basel Henricus Petri March 1541 Renaissance title page, Polona SD Z.A.112 adl.)',
		description_en=(
			'Renaissance title page of "Claudii Ptolemaei Pelusiensis Alexandrini Omnia, quae extant, opera, '
			'Geographia excepta" (including the Almagest), printed in Basel by Henricus Petri in March 1541; '
			'National Library of Poland.'
		),
		categories=('Ptolemy', '1541 books', '16th-century books', 'Books about astronomy'),
		author_override='Claudius Ptolemy (ca. 100–170); Henricus Petri (printer, Basel)',
		date_override='1541-03',
	),
	CuratedBatch65Item(
		seq=3,
		stem='Claudius Ptolemy - Peri tes geographias biblia okto Greek-Latin Geographia (Paris Christian Wechel 1546 title page, Polona SD Z.A.84)',
		description_en=(
			'Renaissance Greek-and-Latin title page of Claudius Ptolemy\'s "Geographia" ("Peri tes geographias '
			'biblia okto"), printed in Paris by Christian Wechel in 1546 with his Pegasus printer\'s device; '
			'National Library of Poland.'
		),
		categories=('Ptolemy', '1546 books', '16th-century books', 'Books about geography'),
		author_override='Claudius Ptolemy (ca. 100–170); Christian Wechel (printer, Paris)',
		date_override='1546',
	),
	CuratedBatch65Item(
		seq=4,
		stem='Hugo Falcandus - Historia de rebus gestis in Siciliae regno (Paris Mathurin Dupuys and Guillaume Morel 1 September 1550 editio princeps title page, Polona SD Z.A.83)',
		description_en=(
			'Title page of the landmark editio princeps (first printed edition) of "Historia Hugonis Falcandi Siculi '
			'de rebus gestis in Siciliae regno, iam primum typis excusa", the source in which the name "Hugo '
			'Falcandus" first appeared in print; published in Paris by Mathurin Dupuys and printed by Guillaume Morel '
			'on 1 September 1550; National Library of Poland.'
		),
		categories=('1550 books', '16th-century books', 'History of Sicily'),
		author_override='Hugo Falcandus (12th century); Mathurin Dupuys and Guillaume Morel (Paris)',
		date_override='1550-09-01',
	),
	CuratedBatch65Item(
		seq=5,
		stem='Johannes Schoner - Opera mathematica in unum volumen congesta (Nuremberg Johann vom Berg and Ulrich Neuber 1551 red-and-black woodcut title page, Polona SD XVI.F.562 adl.)',
		description_en=(
			'Striking red-and-black Renaissance title page with astronomical armillary sphere woodcut of German '
			'astronomer and globe-maker Johannes Schöner\'s (1477–1547) "Opera mathematica", printed in Nuremberg by '
			'Johann vom Berg (Montanus) and Ulrich Neuber in 1551; National Library of Poland.'
		),
		categories=('Johannes Schöner', '1551 books', '16th-century books', 'Books about mathematics', 'Books about astronomy'),
		author_override='Johannes Schöner (1477–1547)',
		date_override='1551',
	),
	CuratedBatch65Item(
		seq=6,
		stem='Joachim Cureus - Gentis Silesiae Annales first history of Silesia (Wittenberg Johann Krafft 1571 first edition title page, Polona SD XVI.F.42)',
		description_en=(
			'Title page with woodcut vignette of the first printed history of Silesia, Joachim Cureus\'s (1532–1573) '
			'"Gentis Silesiae Annales", printed in Wittenberg by Johann Krafft (Iohannes Crato) in 1571; National '
			'Library of Poland.'
		),
		categories=('1571 books', '16th-century books', 'History of Silesia'),
		author_override='Joachim Cureus (1532–1573)',
		date_override='1571',
	),
	CuratedBatch65Item(
		seq=8,
		stem='Nathanael Tilesius - Christliche und grundliche Erweisung dass die Musica und Singekunst Gott wolgefellig (1599 German music treatise title page, Polona SD XVI.Qu.6383 adl.)',
		description_en=(
			'Renaissance red-and-black Fraktur title page of Silesian Lutheran pastor Nathanael Tilesius\'s (ca. '
			'1565–1616) treatise on sacred music, "Christliche und gründliche Erweisung, dass die Musica und '
			'Singekunst Gott wolgefellig", printed in 1599; National Library of Poland.'
		),
		categories=('1599 books', '16th-century books', 'Books about music'),
		author_override='Nathanael Tilesius (ca. 1565–1616)',
		date_override='1599',
	),
	CuratedBatch65Item(
		seq=10,
		stem='Stanislaw Orzechowski - Annales Stanislai Orichovi Okszi with Vita Petri Kmitae (Dobromyl Jan Szeliga 1611 first edition title page, Polona 851460df)',
		description_en=(
			'Title page of Polish-Ruthenian Renaissance political writer Stanisław Orzechowski\'s (1513–1566) '
			'"Annales Stanislai Orichovi Okszi; adiunximus Vitam Petri Kmitae", printed at Jan Szeliga\'s famous '
			'press in Dobromyl in 1611; National Library of Poland.'
		),
		categories=('Stanisław Orzechowski', '1611 books', '17th-century books'),
		author_override='Stanisław Orzechowski (1513–1566)',
		date_override='1611',
	),
	CuratedBatch65Item(
		seq=11,
		stem='Albrecht Linemann - Memoria secularis Acad. mathematica University of Konigsberg centenary (Konigsberg Reusner 1644 title page, Polona SD XVII.3.1145)',
		description_en=(
			'Title page with woodcut astronomical armillary sphere of Königsberg mathematician and rector Albrecht '
			'Linemann\'s (1603–1653) "Memoria secularis Acad. mathematica", published for the centenary of the '
			'University of Königsberg by the Reusner Press in 1644; National Library of Poland.'
		),
		categories=('1644 books', '17th-century books', 'Books about mathematics', 'Königsberg'),
		author_override='Albrecht Linemann (1603–1653)',
		date_override='1644',
	),
	CuratedBatch65Item(
		seq=12,
		stem='Giorgio Maria Rapparini and Sebastiano Moratelli - Didone drama per Musica (Dusseldorf 1692 Baroque opera libretto title page, Polona BJ St. Dr. 26494 I)',
		description_en=(
			'Title page of the 1692 Düsseldorf Electoral Court carnival opera libretto "Didone, drama per Musica", '
			'libretto by Giorgio Maria Rapparini (1660–1726) with music by court Kapellmeister Sebastiano Moratelli '
			'(ca. 1640–1706); Jagiellonian Library, Kraków.'
		),
		categories=('1692 books', '17th-century books', 'Librettos', 'Biblioteka Jagiellońska'),
		author_override='Giorgio Maria Rapparini (1660–1726); Sebastiano Moratelli (ca. 1640–1706)',
		date_override='1692',
	),
	CuratedBatch65Item(
		seq=13,
		stem='Descrittione del Regno della Polonia - Poloniae Regnum (Venice Galignani Brothers 1598 37 MP Renaissance map, Polona ZZK 14 652)',
		description_en=(
			'Renaissance 37 MP Italian folio map sheet "Descrittione del Regno della Polonia" ("Poloniae Regnum"), '
			'printed in Venice by Giovanni Battista and Giorgio Galignani in 1598; National Library of Poland.'
		),
		categories=('Old maps of Poland', '1598 maps'),
		author_override='Giovanni Battista and Giorgio Galignani (Venice)',
		date_override='1598',
		allow_anonymous_override=True,
	),
	CuratedBatch65Item(
		seq=14,
		stem='Giacomo Cantelli da Vignola - Corso del Danubio da Belgrado fino al Mar Nero (Rome Giovanni Giacomo de Rossi 1684 159 MP Baroque map, Polona ZZK 18 608)',
		description_en=(
			'Monumental 159 MP Baroque copperplate map "Corso del Danubio da Belgrado fino al Mar Nero" covering '
			'Wallachia, Moldavia, Podolia, Bulgaria, and the Lower Danube, drawn by Giacomo Cantelli da Vignola '
			'(1643–1695) and published in Rome by Giovanni Giacomo de Rossi in 1684; National Library of Poland.'
		),
		categories=('Giacomo Cantelli da Vignola', 'Old maps of the Danube', '1684 maps'),
		author_override='Giacomo Cantelli da Vignola (1643–1695); Giovanni Giacomo de Rossi',
		date_override='1684',
	),
	CuratedBatch65Item(
		seq=15,
		stem='Johann Baptist Homann - Novissima et exactissima totius Regni Neapolis tabula (Nuremberg pre-1715 219 MP hand-colored Baroque map of Naples, Polona ZZK 3 857)',
		description_en=(
			'Monumental 219 MP hand-colored Baroque copperplate map "Novissima & exactissima totius Regni Neapolis '
			'tabula" showing the Kingdom of Naples, southern Italy, and coastal Sicily, engraved and published in '
			'Nuremberg by Johann Baptist Homann (1664–1724) before 1715; National Library of Poland.'
		),
		categories=('Johann Baptist Homann', 'Old maps of the Kingdom of Naples'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='before 1715',
	),
	CuratedBatch65Item(
		seq=17,
		stem='Carte de la campagne de Russie en 1812 Napoleonic invasion map (1812 42 MP French engraved war map, Polona ZZK 6 321)',
		description_en=(
			'Large-format 42 MP contemporary 1812 French engraved campaign map titled "Carte de la campagne de '
			'Russie en 1812", depicting the theatre of Napoleon\'s 1812 invasion from Poland and Prussia to Moscow; '
			'National Library of Poland.'
		),
		categories=('French invasion of Russia', '1812 maps', 'Old maps of Russia'),
		author_override='Anonymous (1812 French cartographer)',
		date_override='1812',
		allow_anonymous_override=True,
	),
	CuratedBatch65Item(
		seq=18,
		stem='Depot general de la Guerre - Carte de la Russie Europeenne en LXXVII feuilles (Paris 1812-1814 257 MP Napoleonic map sheet, Polona ZZK 672)',
		description_en=(
			'Monumental 257 MP sheet from the landmark French military cartographic survey "Carte de la Russie '
			'Européenne en LXXVII feuilles", produced by the Dépôt général de la Guerre in Paris between 1812 and '
			'1814; National Library of Poland.'
		),
		categories=('Old maps of Russia', '1814 maps'),
		author_override='Dépôt général de la Guerre (Paris)',
		date_override='1812–1814',
		allow_anonymous_override=True,
	),
	CuratedBatch65Item(
		seq=20,
		stem='Imperial Palace neoclassical facade architectural elevation drawing (late 18th century 73 MP wash drawing, Polona R.5035-WAF.69)',
		description_en=(
			'Large-format 73 MP late 18th-century architectural ink-and-wash elevation drawing of a twin-towered '
			'neoclassical palace ("Pałac cesarski, elewacja"), ca. 1750–1800; National Library of Poland.'
		),
		categories=('Architectural drawings',),
		use_artwork_template=True,
		author_override='Anonymous (late 18th-century architect)',
		date_override='1750–1800',
		allow_anonymous_override=True,
	),
	CuratedBatch65Item(
		seq=23,
		stem='Gdansk Main Town Hall Ratusz w Gdansku architectural steel engraving (ca. 1836 53 MP print, Polona G.5553-I)',
		description_en=(
			'Crisp 53 MP ca. 1836 steel engraving showing the Renaissance spire and brick facade of Gdańsk Main '
			'Town Hall (Ratusz Głównego Miasta) on Długa Street; National Library of Poland.'
		),
		categories=('Gdańsk Main Town Hall', 'Gdańsk in art', '19th-century prints'),
		use_artwork_template=True,
		author_override='Anonymous (ca. 1836 engraver)',
		date_override='ca. 1836',
		allow_anonymous_override=True,
	),
	CuratedBatch65Item(
		seq=27,
		stem='Carl Wilhelm Ullrich - Panorama of Krakow with Wawel and spires (Warsaw Bulakowski 1834-1841 30 MP lithograph, Polona G.11509-I)',
		description_en=(
			'Large-format 30 MP lithograph panorama of Kraków by Carl Wilhelm Ullrich (1815–1875), printed in '
			'Warsaw at the lithographic press of Bułakowski i Sp. between 1834 and 1841; National Library of Poland.'
		),
		categories=('Kraków in art', '19th-century prints'),
		use_artwork_template=True,
		author_override='Carl Wilhelm Ullrich (1815–1875)',
		date_override='1834–1841',
	),
	CuratedBatch65Item(
		seq=30,
		stem='Andrzej Grabowski - Nowy Wisnicz Town Hall before the 1863 fire (Nowy Wisnicz 1857 61.5 MP watercolor, Polona BJ Graf. I.R. 496)',
		description_en=(
			'Vibrant 61.5 MP 1857 watercolor painting by Polish artist Andrzej Grabowski (1833–1886) depicting the '
			'Baroque Town Hall in Nowy Wiśnicz (Ratusz w Nowym Wiśniczu) six years before its destruction in the '
			'great fire of 1863; Jagiellonian Library, Kraków.'
		),
		categories=('Andrzej Grabowski (painter)', 'Nowy Wiśnicz Town Hall', 'Nowy Wiśnicz', 'Biblioteka Jagiellońska'),
		use_artwork_template=True,
		author_override='Andrzej Grabowski (1833–1886)',
		date_override='1857',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 65 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 65 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 65 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH65_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH65_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH65_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH65_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 65,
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
			f'UPLOADED [{order:02d}/{len(BATCH65_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 65,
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
		print(f'BATCH 65 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

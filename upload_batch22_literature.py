'''Download full-resolution IIIF scans and upload Polona.pl Batch 22 (20 landmark European and Polish literary first and early editions by Lord Byron, Miguel de Cervantes, Dante Alighieri, Johann Wolfgang von Goethe, Johann Peter Eckermann, Jan Kochanowski, Ignacy Krasicki, Adam Mickiewicz, Friedrich Schiller, William Shakespeare, Henryk Sienkiewicz, and Juliusz Słowacki) to Wikimedia Commons.

Saves deterministic upload receipts to `batch22_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch22_literature/meta.json')
FULL_DIR = Path('downloads/batch22_full')
RECEIPTS_PATH = Path('batch22_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Byron, George Gordon (1788-1824) Autor': 1824,
	'Byron, George Gordon Byron (1788-1824)': 1824,
	'Florian, Jean-Pierre Claris de (1755-1794) Autor': 1794,
	'Cervantes Saavedra, Miguel de (1547-1616) Autor': 1616,
	'Dante Alighieri (1265-1321) Autor': 1321,
	'Dante Alighieri (1265-1321). Autor': 1321,
	'Goethe, Johann Wolfgang von (1749-1832) Autor': 1832,
	'Eckermann, Johann Peter (1792-1854)': 1854,
	'Kochanowski, Jan (1530-1584)': 1584,
	'Krasicki, Ignacy (1735-1801) Autor': 1801,
	'Mickiewicz, Adam (1798-1855)': 1855,
	'Gruber, Johann Gottfried (1774-1851) Autor': 1851,
	'Schiller, Friedrich (1759-1805) Autor': 1805,
	'Shakespeare, William (1564-1616)': 1616,
	'Sienkiewicz, Henryk (1846-1916)': 1916,
	'Słowacki, Juliusz (1809-1849)': 1849,
}


@dataclass(frozen=True)
class CuratedBatch22Item:
	'''Curated upload specification for one Polona Batch 22 literary edition title page.'''

	seq: int  # 1-based seq in downloads/batch22_literature/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	author_override: str | None = None
	date_override: str | None = None


BATCH22_ITEMS: tuple[CuratedBatch22Item, ...] = (
	CuratedBatch22Item(
		seq=1,
		stem='Lord Byron - The Works of Byron Vol. 11 Sardanapalus, Leipzig G. Fleischer 1822 lifetime edition title page (Polona 646.870)',
		description_en=(
			'Lifetime continental English-language edition title page of Lord Byron\'s historical tragedy "Sardanapalus" '
			'("The Works of the Right Honourable Lord Byron, Vol. XI"), printed in Leipzig by G. Fleischer in 1822.'
		),
		categories=('Lord Byron', 'Title pages'),
		author_override='Lord Byron (1788–1824)',
		date_override='1822',
	),
	CuratedBatch22Item(
		seq=3,
		stem='Lord Byron - Powiesci (Tales translated into Polish by Wanda Malecka), Warsaw 1828 title page (Polona I.2.006.337A)',
		description_en=(
			'Early Polish translation of Lord Byron\'s narrative poems ("Powieści Lorda Byrona", translated by Wanda '
			'Malecka), printed in Warsaw by J. Wróblewski in 1828.'
		),
		categories=('Lord Byron', 'Title pages'),
		author_override='Lord Byron (1788–1824); translated by Wanda Malecka (1800–1860)',
		date_override='1828',
	),
	CuratedBatch22Item(
		seq=4,
		stem='Lord Byron - Oeuvres completes de Lord Byron (translated by Amedee Pichot), Paris Furne 1838 illustrated cover (Polona 2.022.352)',
		description_en=(
			'Romantic illustrated French wrapper of "Oeuvres complètes de Lord Byron" translated by Amédée Pichot, '
			'published in Paris by Furne et Cie in 1838.'
		),
		categories=('Lord Byron', 'Title pages'),
		author_override='Lord Byron (1788–1824)',
		date_override='1838',
	),
	CuratedBatch22Item(
		seq=6,
		stem='Jean-Pierre Claris de Florian after Miguel de Cervantes - Galatee pastorale, Paris 1803 title page (Polona 2.042.585)',
		description_en=(
			'Consulate-era French title page of Jean-Pierre Claris de Florian\'s pastoral romance "Galatée, pastorale '
			'imitée de Cervantes" after Miguel de Cervantes\'s "La Galatea", published in Paris in 1803 (An XI).'
		),
		categories=('Miguel de Cervantes', 'Title pages'),
		author_override='Jean-Pierre Claris de Florian (1755–1794) after Miguel de Cervantes (1547–1616)',
		date_override='1803',
	),
	CuratedBatch22Item(
		seq=7,
		stem='Miguel de Cervantes - Oeuvres choisies de Cervantes Tome 1, Paris 1807 title page (Polona 2.040.462)',
		description_en=(
			'Early 19th-century French collected edition title page "Oeuvres choisies de Cervantes, Tome Premier", '
			'printed in Paris by Imprimerie des Sciences et des Arts in 1807.'
		),
		categories=('Miguel de Cervantes', 'Title pages'),
		author_override='Miguel de Cervantes (1547–1616)',
		date_override='1807',
	),
	CuratedBatch22Item(
		seq=10,
		stem='Dante Alighieri - Die gottliche Komodie (trans. Karl Ludwig Kannegiesser), Leipzig F. A. Brockhaus 1825 title page (Polona 2.020.692)',
		description_en=(
			'German Romantic edition title page of Dante Alighieri\'s "Divine Comedy" ("Die göttliche Komödie des '
			'Dante", Part 2, translated and annotated by Karl Ludwig Kannegießer), published in Leipzig by F. A. '
			'Brockhaus in 1825.'
		),
		categories=('The Divine Comedy', 'Title pages'),
		author_override='Dante Alighieri (1265–1321); translated by Karl Ludwig Kannegießer (1781–1861)',
		date_override='1825',
	),
	CuratedBatch22Item(
		seq=12,
		stem='Dante Alighieri - La Divina Commedia Vol. 3 Del Paradiso (ed. G. Borghi), Paris Baudry 1844 title page (Polona 46.478)',
		description_en=(
			'Nineteenth-century Italian edition title page of Dante Alighieri\'s "La Divina Commedia, Tomo Terzo: '
			'Del Paradiso", annotated by Giuseppe Borghi, published in Paris by Baudry Libreria Europea in 1844.'
		),
		categories=('The Divine Comedy', 'Title pages'),
		author_override='Dante Alighieri (1265–1321)',
		date_override='1844',
	),
	CuratedBatch22Item(
		seq=15,
		stem='Johann Wolfgang von Goethe - Faust tragedie (trans. Albert Stapfer), Brussels 1828 lifetime French edition (Polona 2.043.089)',
		description_en=(
			'Lifetime French-language Romantic edition title page of Johann Wolfgang von Goethe\'s "Faust, tragédie" '
			'translated by Albert Stapfer, featuring a woodcut vignette, published in Brussels by Librairie Romantique '
			'in 1828.'
		),
		categories=('Faust (Goethe)', 'Johann Wolfgang von Goethe', 'Title pages'),
		author_override='Johann Wolfgang von Goethe (1749–1832); translated by Albert Stapfer (1802–1892)',
		date_override='1828',
	),
	CuratedBatch22Item(
		seq=16,
		stem='Johann Peter Eckermann - Gesprache mit Goethe in den letzten Jahren seines Lebens Part 3, Magdeburg 1848 first edition (Polona 1.563.725)',
		description_en=(
			'First-edition title page of Volume 3 of Johann Peter Eckermann\'s celebrated "Gespräche mit Goethe in den '
			'letzten Jahren seines Lebens" (Conversations with Goethe), published in Magdeburg by Heinrichshofen in 1848.'
		),
		categories=('Johann Peter Eckermann', 'Johann Wolfgang von Goethe', 'Title pages'),
		author_override='Johann Peter Eckermann (1792–1854)',
		date_override='1848',
	),
	CuratedBatch22Item(
		seq=20,
		stem='Jan Kochanowski - Collected Works (Jan Kochanowski), Krakow Andrzej Piotrkowczyk 1639 title page (Polona SD XVII.3.856)',
		description_en=(
			'Seventeenth-century Baroque collected works title page of Polish Renaissance master poet Jan Kochanowski '
			'(1530–1584), printed in Kraków by royal typographer Andrzej Piotrkowczyk in 1639.'
		),
		categories=('Jan Kochanowski', 'Title pages'),
		author_override='Jan Kochanowski (1530–1584)',
		date_override='1639',
	),
	CuratedBatch22Item(
		seq=23,
		stem='Ignacy Krasicki - Historya na dwie ksiegi podzielona, Warsaw Michal Groll 1779 first edition title page (Polona SD W.1.9626)',
		description_en=(
			'Enlightenment first-edition title page with rococo engraved vignette of Polish poet and Prince-Bishop '
			'Ignacy Krasicki\'s philosophical novel "Historya na dwie księgi podzielona", printed in Warsaw by royal '
			'bookseller Michał Gröll in 1779.'
		),
		categories=('Ignacy Krasicki', 'Title pages'),
		author_override='Ignacy Krasicki (1735–1801)',
		date_override='1779',
	),
	CuratedBatch22Item(
		seq=25,
		stem='Adam Mickiewicz - Księgi narodu polskiego i pielgrzymstwa polskiego, Paris A. Pinard 1832 first edition title page (Polona 2.006.371 A Cim.)',
		description_en=(
			'Rare 1832 Parisian first-edition title page of Adam Mickiewicz\'s "Księgi narodu polskiego i pielgrzymstwa '
			'polskiego" (The Books of the Polish Nation and of the Polish Pilgrimage), printed in Paris by A. Pinard '
			'in December 1832.'
		),
		categories=('Adam Mickiewicz', 'Title pages'),
		author_override='Adam Mickiewicz (1798–1855)',
		date_override='1832',
	),
	CuratedBatch22Item(
		seq=27,
		stem='Adam Mickiewicz - Księgi narodu polskiego i pielgrzymstwa polskiego, Paris Hector Bossange 1833 second edition cover (Polona 805.466 A Cim.)',
		description_en=(
			'Original 1833 printed wrapper of the early Parisian edition of Adam Mickiewicz\'s "Księgi narodu polskiego '
			'i pielgrzymstwa polskiego", published in Paris by Hector Bossange et Cie in 1833.'
		),
		categories=('Adam Mickiewicz', 'Title pages'),
		author_override='Adam Mickiewicz (1798–1855)',
		date_override='1833',
	),
	CuratedBatch22Item(
		seq=29,
		stem='Johann Gottfried Gruber - Friedrich Schiller Skizze einer Biographie, Leipzig K. Tauchnitz 1805 first edition (Polona 41.131)',
		description_en=(
			'First-edition title page of Johann Gottfried Gruber\'s biography "Friedrich Schiller: Skizze einer '
			'Biographie und ein Wort über seinen und seiner Schriften Charakter", published in Leipzig by Karl Tauchnitz '
			'in 1805 — the very year of Schiller\'s death.'
		),
		categories=('Friedrich Schiller', 'Title pages'),
		author_override='Johann Gottfried Gruber (1774–1851)',
		date_override='1805',
	),
	CuratedBatch22Item(
		seq=30,
		stem='Friedrich Schiller - Oeuvres dramatiques de F. Schiller Tome 4, Paris Ladvocat 1821 title page (Polona 2.055.268)',
		description_en=(
			'Early French edition title page of "Oeuvres dramatiques de F. Schiller" (Volume 4), published in Paris '
			'by Ladvocat in 1821.'
		),
		categories=('Friedrich Schiller', 'Title pages'),
		author_override='Friedrich Schiller (1759–1805)',
		date_override='1821',
	),
	CuratedBatch22Item(
		seq=34,
		stem='William Shakespeare - Dziela Williama Shakspeare (trans. Ignacy Kefalinski), Vilnius T. Glucksberg 1841 title page (Polona I 48.497)',
		description_en=(
			'Landmark 19th-century Vilnius edition title page of "Dzieła Williama Shakspeare" (Works of William '
			'Shakespeare, translated into Polish by Archbishop Ignacy Hołowiński under the pseudonym Ignacy Kefaliński), '
			'published and printed in Vilnius (Wilno) by Teofil Glücksberg.'
		),
		categories=('William Shakespeare', 'Title pages'),
		author_override='William Shakespeare (1564–1616); translated by Ignacy Hołowiński / Kefaliński (1807–1855)',
		date_override='1839–1841',
	),
	CuratedBatch22Item(
		seq=36,
		stem='Henryk Sienkiewicz - Quo Vadis illustrated first-year summary broadsheet, St. Petersburg Kraj 1896 (Polona 79.073)',
		description_en=(
			'Illustrated 1896 broadsheet summary of Henryk Sienkiewicz\'s Nobel Prize-winning historical novel '
			'"Quo Vadis" with portrait medallion of the author and classical frieze header, printed in Saint Petersburg '
			'by Drukarnia "Kraju" in 1896 — the year of the novel\'s first book publication.'
		),
		categories=('Henryk Sienkiewicz',),
		author_override='Henryk Sienkiewicz (1846–1916)',
		date_override='1896',
	),
	CuratedBatch22Item(
		seq=40,
		stem='Juliusz Slowacki - Kordjan (Kordian), Paris A. Pinard 1834 first edition title page (Polona I 84.738 Cim)',
		description_en=(
			'Rare 1834 Parisian first-edition title page with engraved vignette of Polish Romantic poet Juliusz '
			'Słowacki\'s landmark drama "Kordjan: część pierwsza trilogji Spisek koronacyjny" (Kordian), self-published '
			'by the author and printed in Paris by A. Pinard in 1834.'
		),
		categories=('Juliusz Słowacki', 'Title pages'),
		author_override='Juliusz Słowacki (1809–1849)',
		date_override='1834',
	),
	CuratedBatch22Item(
		seq=41,
		stem='Juliusz Slowacki - Do emigracyi o potrzebie idei, Paris Maulde and Renou 1847 first edition (Polona 489.654 A Cim.)',
		description_en=(
			'First-edition opening page of Polish Romantic poet Juliusz Słowacki\'s political manifesto "Do emigracyi '
			'o potrzebie idei" (To the Emigration on the Need for an Idea), printed in Paris by Maulde & Renou in 1847.'
		),
		categories=('Juliusz Słowacki',),
		author_override='Juliusz Słowacki (1809–1849)',
		date_override='1847',
	),
	CuratedBatch22Item(
		seq=42,
		stem='Juliusz Slowacki - Krol-Duch (King-Spirit), Paris and Leipzig 1847 first edition cover (Polona III 79.969 A Cim.)',
		description_en=(
			'Rare 1847 Parisian first-edition printed cover of Polish Romantic poet Juliusz Słowacki\'s mystical epic '
			'poem "Król-Duch" (King-Spirit), published by Radwański in Paris and Leopold Michelsen in Leipzig '
			'(printed by Maulde & Renou, 1847).'
		),
		categories=('Juliusz Słowacki', 'Title pages'),
		author_override='Juliusz Słowacki (1809–1849)',
		date_override='1847',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 22 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 22 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 22 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH22_ITEMS, 1):
		row = meta[item.seq]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=CREATOR_DEATH_YEARS,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{order:02d}/{len(BATCH22_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH22_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=420)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH22_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 22,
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
			use_artwork_template=False,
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
			f'UPLOADED [{order:02d}/{len(BATCH22_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 22,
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
		print(f'BATCH 22 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

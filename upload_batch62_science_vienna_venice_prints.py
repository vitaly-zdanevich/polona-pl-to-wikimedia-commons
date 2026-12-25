'''Download full-resolution IIIF scans and upload Polona.pl Batch 62 (19 verified 1541-1850 Renaissance/Baroque scholarly treatises, 102-104 MP Salomon Kleiner Vienna architectural engravings, 86 MP Filippo Pistrucci Rome print, 70 MP Deroy Venice & 35 MP hand-colored Piazza San Marco plates, 68-73 MP hand-colored 1846 Paris fashion plates, and 51.5 MP Constantinople Dolmabahçe Palace engraving: including 1541 Kraków Maciej Szarfenberg Computus Novus with woodcut armillary sphere, 1591 Vilnius Andrzej Jurgiewicz Anatomia libelli, 1599 Frankfurt Wechel first-edition Gobelinus Persona Cosmodromium, 1613 Cologne Aubertus Miraeus Ordinis Praemonstratensis Chronicon, 1631 Leiden Elzevir first-edition Adam Freytag Architectura militaris nova et aucta, 1680 Kraków 32 MP Piotr Praczlewicz Quaestio physica, 1681 Wittenberg Adam Erdmann Mirus Disputatio physica de monstris, 1835 Warsaw Józef Kośmiński Karta Anglii, 1724 102 MP & 1733 104 MP Salomon Kleiner / Pfeffel Vienna engravings, 1758-1794 Fall of Constantinople print, 1815 86 MP Pistrucci Romulus & Remus founding Rome, 1829 Winkles Paris Barrière de l'Étoile, pre-1840 32 MP Provost Paris École de Droit, 1838-1841 70 MP Deroy Venice Riva degli Schiavoni & Doge's Palace, two 1846 68-73 MP Petit Courrier des Dames color fashion plates, 1847 35 MP hand-colored Venice Piazza San Marco & St. Mark's Basilica plate, and ca. 1850 51.5 MP Bertrand Constantinople Dolmabahçe Palace view) to Wikimedia Commons.

Saves deterministic upload receipts to `batch62_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch62_discovery/meta.json')
FULL_DIR = Path('downloads/batch62_full')
RECEIPTS_PATH = Path('batch62_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Jurgiewicz, Andrzej (1560-1604)': 1604,
	'Gobelinus, Persona (1358-1421)': 1421,
	'Miraeus, Albertus (1573-1640)': 1640,
	'Freitag, Adam': 1650,
	'Praczlewicz, Piotr (ca 1647-1711)': 1711,
	'Kleiner, Salomon (1700-1761)': 1761,
	'Pistrucci, Filippo (1782-1859). Rytownik': 1859,
	'Deroy, Isidore-Laurent (1797-1886). Rytownik': 1886,
}


@dataclass(frozen=True)
class CuratedBatch62Item:
	'''Curated upload specification for one Polona Batch 62 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH62_ITEMS: tuple[CuratedBatch62Item, ...] = (
	CuratedBatch62Item(
		seq=2,
		stem='Computus Novus Nuper Denuo revisus with armillary sphere woodcut (Krakow Maciej Szarfenberg 1541 title page, Polona BJ St. Dr. Cim. 190)',
		description_en=(
			'Renaissance title page of the ecclesiastical astronomy and calendar handbook "Computus Novus Nuper Denuo '
			'revisus, & recollectus", featuring a large woodcut armillary sphere held by a hand emerging from clouds, '
			'printed in Kraków by Maciej Szarfenberg in 1541; Jagiellonian Library, Kraków.'
		),
		categories=('1541 books', '16th-century books', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Maciej Szarfenberg (printer, Kraków)',
		date_override='1541',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=3,
		stem='Andrzej Jurgiewicz - Anatomia libelli famosi et scurrilis Andreae Volani (Vilnius Academic Press 1591 title page, Polona SD XVI.Qu.1947)',
		description_en=(
			'Title page of Andrzej Jurgiewicz\'s (1560–1604) Counter-Reformation polemic against Andrzej Wolan, '
			'"Anatomia libelli famosi et scurrilis Andreae Volani Lwowcoviensis", printed in Vilnius by the Academic '
			'Press (Drukarnia Akademicka) in 1591; National Library of Poland.'
		),
		categories=('1591 books', '16th-century books', 'Books published in Vilnius'),
		author_override='Andrzej Jurgiewicz (1560–1604)',
		date_override='1591',
	),
	CuratedBatch62Item(
		seq=4,
		stem='Gobelinus Persona - Cosmodromium hoc est Chronicon Universale (Frankfurt Wechel 1599 first edition title page, Polona SD XVI.F.3120 adl.)',
		description_en=(
			'First printed edition title page of Westphalian historian Gobelinus Persona\'s (1358–1421) landmark '
			'medieval universal chronicle "Cosmodromium, hoc est Chronicon Universale" (completed 1418), edited by '
			'Heinrich Meibom and printed in Frankfurt by the heirs of Andreas Wechel in 1599 with the Pegasus '
			'printer\'s device; National Library of Poland.'
		),
		categories=('1599 books', '16th-century books'),
		author_override='Gobelinus Persona (1358–1421)',
		date_override='1599',
	),
	CuratedBatch62Item(
		seq=5,
		stem='Aubertus Miraeus Aubert Le Mire - Ordinis Praemonstratensis Chronicon (Cologne Bernardus Gualterus 1613 title page, Polona SD XVII.2.1051 adl.)',
		description_en=(
			'Engraved title page of Belgian ecclesiastical historian Aubertus Miraeus\'s (Aubert Le Mire, 1573–1640) '
			'"Ordinis Praemonstratensis Chronicon", printed in Cologne by Bernardus Gualterus in 1613; National '
			'Library of Poland.'
		),
		categories=('1613 books', '17th-century books'),
		author_override='Aubertus Miraeus (Aubert Le Mire, 1573–1640)',
		date_override='1613',
	),
	CuratedBatch62Item(
		seq=6,
		stem='Adam Freytag - Architectura militaris nova et aucta dedication to Wladyslaw IV (Leiden Bonaventura and Abraham Elzevir 1631 first edition, Polona SD XVII.4.1564)',
		description_en=(
			'Opening dedication leaf to Prince Władysław Zygmunt (later King Władysław IV Vasa) from the landmark '
			'1631 Leiden first edition of Polish military engineer Adam Freytag\'s (1608–1650) fortification manual '
			'"Architectura militaris nova et aucta", printed by Bonaventura and Abraham Elzevir; National Library of '
			'Poland.'
		),
		categories=('Adam Freytag', '1631 books', '17th-century books', 'Military architecture'),
		author_override='Adam Freytag (1608–1650)',
		date_override='1631',
	),
	CuratedBatch62Item(
		seq=9,
		stem='Piotr Praczlewicz - Quaestio physica De concursu causae primae (Krakow University Press 1680 32 MP title page, Polona SD XVII.4.16157)',
		description_en=(
			'Large-format 32 MP Baroque title page of future Kraków Academy rector Piotr Praczlewicz\'s (ca. '
			'1647–1711) natural philosophy disputation "Quaestio physica De concursu causae primae ad operationes '
			'causarum secundarum", printed in Kraków by the University Press after 6 April 1680; National Library of '
			'Poland.'
		),
		categories=('1680 books', '17th-century books'),
		author_override='Piotr Praczlewicz (ca. 1647–1711)',
		date_override='1680',
	),
	CuratedBatch62Item(
		seq=10,
		stem='Adam Erdmann Mirus and Johann Heinrich Fischer - Disputatio physica de monstris (Wittenberg Matthaeus Henckel 1681 title page, Polona SD XVII.3.28958 adl.)',
		description_en=(
			'Title page of the University of Wittenberg natural philosophy disputation "Disputatio physica de '
			'monstris", presided over by Adam Erdmann Mirus (1656–1727) with respondent Johann Heinrich Fischer and '
			'printed by Matthaeus Henckel in May 1681; National Library of Poland.'
		),
		categories=('1681 books', '17th-century books'),
		author_override='Adam Erdmann Mirus (1656–1727); Johann Heinrich Fischer',
		date_override='1681-05',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=11,
		stem='Jozef Kosminski - Karta Anglii lithographic map of England (Warsaw 1835, Polona e2610c7a)',
		description_en=(
			'Polish-language 1835 lithographic map of England and Wales ("Karta Anglii") with decorative compass rose '
			'and mileage scales, printed and published at the lithographic press of Józef Kośmiński in Warsaw; '
			'National Library of Poland.'
		),
		categories=('Old maps of England', '1835 maps'),
		author_override='Józef Kośmiński (Warsaw lithographer, fl. 1830s)',
		date_override='1835',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=12,
		stem='Salomon Kleiner and Johann Andreas Pfeffel - Vera et accurata delineatio Viennae Austriae Vol. 1 engraved frontispiece (Augsburg 1724 102 MP, Polona A.854-t.1)',
		description_en=(
			'Monumental 102 MP Baroque allegorical copperplate frontispiece designed by Salomon Kleiner (1700–1761) '
			'and published by Johann Andreas Pfeffel in Augsburg (1724) for Part 1 of "Vera et accurata delineatio '
			'omnium templorum et coenobiorum... Viennae Austriae"; National Library of Poland.'
		),
		categories=('Salomon Kleiner', 'Vienna in the 18th century', 'Prints of Vienna', 'Engravings of Vienna'),
		page_index=6,
		use_artwork_template=True,
		author_override='Salomon Kleiner (1700–1761); Johann Andreas Pfeffel (1674–1748)',
		date_override='1724',
	),
	CuratedBatch62Item(
		seq=13,
		stem='Salomon Kleiner and Johann Andreas Pfeffel - Neo-aucta Vienna Austriae Vol. 3 Baroque church engraving (Augsburg 1733 104 MP, Polona A.854-t.3)',
		description_en=(
			'Monumental 104 MP Baroque architectural copperplate engraving designed by Salomon Kleiner (1700–1761) '
			'and published by Johann Andreas Pfeffel in Augsburg (1733) from Part 3 of "Neo-aucta Vienna Austriae", '
			'depicting a historic Viennese church facade and street life; National Library of Poland.'
		),
		categories=('Salomon Kleiner', 'Vienna in the 18th century', 'Prints of Vienna', 'Engravings of Vienna'),
		page_index=4,
		use_artwork_template=True,
		author_override='Salomon Kleiner (1700–1761); Johann Andreas Pfeffel (1674–1748)',
		date_override='1733',
	),
	CuratedBatch62Item(
		seq=14,
		stem='C. Storcklin - Constantinopolis a Turcis expugnata Fall of Constantinople (ca. 1758-1794 engraving, Polona G.58590-I)',
		description_en=(
			'18th-century copperplate historical engraving by C. Störcklin titled "Constantinopolis a Turcis '
			'expugnata", depicting the 1453 Ottoman siege and capture of Constantinople, engraved between 1758 and '
			'1794; National Library of Poland.'
		),
		categories=('1453 in the Ottoman Empire', 'Constantinople in art', '18th-century prints'),
		use_artwork_template=True,
		author_override='C. Störcklin (18th-century engraver)',
		date_override='1758–1794',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=15,
		stem='Filippo Pistrucci - Romulus and Remus founding the city of Rome (1815 86 MP neoclassical engraving, Polona G.23184-III)',
		description_en=(
			'Monumental 86 MP neoclassical engraving by Italian artist Filippo Pistrucci (1782–1859) depicting '
			'Romulus and Remus plowing the ritual boundary furrow (pomerium) at the legendary founding of Rome, 1815; '
			'National Library of Poland.'
		),
		categories=('Filippo Pistrucci', 'Romulus and Remus', '19th-century prints'),
		use_artwork_template=True,
		author_override='Filippo Pistrucci (1782–1859)',
		date_override='1815',
	),
	CuratedBatch62Item(
		seq=16,
		stem='T. Winkles - Barriere de l Etoile ou de Neuilly Paris toll pavilions (1829 steel engraving, Polona G.4924-I)',
		description_en=(
			'1829 architectural steel engraving by T. Winkles titled "Barrière de l\'Étoile, ou de Neuilly", '
			'depicting Claude-Nicolas Ledoux\'s twin neoclassical tollgate pavilions on the western approach to Paris; '
			'National Library of Poland.'
		),
		categories=('Barrière de l\'Étoile', '1829 prints', '19th-century prints'),
		use_artwork_template=True,
		author_override='T. Winkles (early 19th-century engraver)',
		date_override='1829',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=17,
		stem='A. Provost - Ecole de Droit Paris Law Faculty building (pre-1840 32 MP lithograph, Polona G.4458-I)',
		description_en=(
			'Large-format 32 MP tinted architectural lithograph by A. Provost depicting Jacques-Germain Soufflot\'s '
			'neoclassical École de Droit (Faculty of Law) building on Place du Panthéon in Paris, not later than '
			'1840; National Library of Poland.'
		),
		categories=('Faculté de droit de Paris', '1840 prints', '19th-century prints'),
		use_artwork_template=True,
		author_override='A. Provost (early 19th-century lithographer)',
		date_override='before 1840',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=18,
		stem='Isidore-Laurent Deroy - Riva degli Schiavoni and Doges Palace in Venice (1838-1841 70 MP lithograph, Polona G.14232-III)',
		description_en=(
			'Monumental 70 MP architectural lithograph by French artist Isidore-Laurent Deroy (1797–1886) depicting '
			'the Riva degli Schiavoni waterfront, Ponte della Paglia, and the Doge\'s Palace in Venice, 1838–1841; '
			'National Library of Poland.'
		),
		categories=('Isidore Laurent Deroy', 'Riva degli Schiavoni (Venice)', 'Doge\'s Palace (Venice)', 'Venice in the 1840s'),
		use_artwork_template=True,
		author_override='Isidore-Laurent Deroy (1797–1886)',
		date_override='1838–1841',
	),
	CuratedBatch62Item(
		seq=19,
		stem='Modes de Paris Petit Courrier des Dames - Chapeau des Mns d Alexandrine fashion plate (London S. and J. Fuller 1846 73 MP color engraving, Polona G.43208-I)',
		description_en=(
			'Large-format 73 MP hand-colored 1846 fashion plate from "Modes de Paris, Petit Courrier des Dames" '
			'(published in London by Messrs. S. & J. Fuller), illustrating Parisian women\'s plaid and silk day '
			'dresses and bonnets; National Library of Poland.'
		),
		categories=('Petit Courrier des Dames', '1840s fashion', '19th-century prints'),
		use_artwork_template=True,
		author_override='Petit Courrier des Dames (London: S. & J. Fuller)',
		date_override='1846',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=20,
		stem='Modes de Paris Petit Courrier des Dames - Bonnet et Chapeau de la Mon Lejay fashion plate (London S. and J. Fuller 1846 68 MP color engraving, Polona G.43200-I)',
		description_en=(
			'Large-format 68 MP hand-colored 1846 fashion plate from "Modes de Paris, Petit Courrier des Dames" '
			'(published in London by Messrs. S. & J. Fuller), illustrating Parisian afternoon gowns, cloaks, and '
			'millinery by Maison Lejay; National Library of Poland.'
		),
		categories=('Petit Courrier des Dames', '1840s fashion', '19th-century prints'),
		use_artwork_template=True,
		author_override='Petit Courrier des Dames (London: S. & J. Fuller)',
		date_override='1846',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=21,
		stem='Piazza San Marco and St. Marks Basilica in Venice hand-colored view (1847 35 MP album plate, Polona AFG.19-II)',
		description_en=(
			'Large-format 35 MP hand-colored 1847 architectural view of Piazza San Marco and St. Mark\'s Basilica '
			'in Venice with decorative rococo border, from "Album z widokami Wenecji" (1847); National Library of '
			'Poland.'
		),
		categories=('Piazza San Marco (Venice)', 'St. Mark\'s Basilica (Venice)', 'Venice in the 1840s', '19th-century prints'),
		page_index=6,
		use_artwork_template=True,
		author_override='Anonymous (1847 Venice album printmaker)',
		date_override='1847',
		allow_anonymous_override=True,
	),
	CuratedBatch62Item(
		seq=22,
		stem='C. Bertrand - Dolmabahce Palace on the Bosphorus in Constantinople (ca. 1850 51.5 MP engraving, Polona G.13890-I)',
		description_en=(
			'Large-format 51.5 MP mid-19th-century engraving by C. Bertrand titled "Dolma Bagdsche", depicting '
			'the Bosphorus waterfront, palace buildings, and a multi-oared Ottoman imperial caique in Constantinople '
			'(Istanbul), ca. 1850; National Library of Poland.'
		),
		categories=('Dolmabahçe Palace', 'Istanbul in the 19th century', 'Constantinople in art', '19th-century prints'),
		use_artwork_template=True,
		author_override='C. Bertrand (19th-century engraver)',
		date_override='ca. 1850',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 62 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 62 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 62 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH62_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH62_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH62_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH62_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 62,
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
			f'UPLOADED [{order:02d}/{len(BATCH62_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 62,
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
		print(f'BATCH 62 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

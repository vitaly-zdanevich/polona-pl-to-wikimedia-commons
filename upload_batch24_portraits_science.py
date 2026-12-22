'''Download full-resolution IIIF scans and upload Polona.pl Batch 24 (25 engraved portraits and historical prints of world scientists, philosophers, and statesmen: Copernicus, Descartes, Franklin, Humboldt, Kosciuszko, Napoleon I & III, Isaac Newton, Rousseau, Sobieski, Voltaire, Washington Irving, and the 1814 Burning & Hall of Congress of the US Capitol) to Wikimedia Commons.

Saves deterministic upload receipts to `batch24_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch24_portraits_science/meta.json')
FULL_DIR = Path('downloads/batch24_full')
RECEIPTS_PATH = Path('batch24_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Steifensand, Xaver (1809-1876)': 1876,
	'Styfi, Jan (1839?-1921)': 1921,
	'Stachowicz, Michał (1768-1825)': 1825,
	'Nordheim, Johann Georg (1804-1853). Rytownik': 1853,
	'Böhme, Johann Christian (1771-?)': 1850,
	'Beyer, Charles (1792-ante 1863). Rytownik': 1863,
	'Janet-Lange (1815-1872). Rytownik': 1872,
	'Bolt, Johann Friedrich (1769-1836). Rytownik': 1836,
	'Schuler, Edouard (1806-1882) Rytownik': 1882,
	'Hofmann, Ernst Rytownik': 1910,
	'Chodowiecki, Daniel Rytownik': 1801,
	'Hubert, Johann Joseph (1730-1815). Rytownik': 1815,
	'Manceau, François (1786-1854?). Rytownik': 1854,
	'Bernigeroth, Martin (1670-1733)': 1733,
	'Auer, Karol (ok. 1818-po 1858). Rytownik': 1890,
	'Demautort. Rytownik': 1820,
	'Berthault, Pierre Gabriel (1737-1831). Rytownik': 1831,
	'Desmadryl, Narcisse Edmond Joseph (1801-post 1864). Rytownik': 1890,
	'Appert, G. Rytownik': 1890,
}


@dataclass(frozen=True)
class CuratedBatch24Item:
	'''Curated upload specification for one Polona Batch 24 portrait or historical print.'''

	seq: int  # 1-based seq in downloads/batch24_portraits_science/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH24_ITEMS: tuple[CuratedBatch24Item, ...] = (
	CuratedBatch24Item(
		seq=2,
		stem='Xaver Steifensand - Nicolaus Copernicus explaining his heliocentric system (Kopernik), ca. 1850 engraving (Polona G.33686-WAF.617)',
		description_en=(
			'Nineteenth-century historical engraving by Xaver Steifensand (1809–1876) depicting astronomer Nicolaus '
			'Copernicus demonstrating his planetary model in his Frombork observatory, circa 1850 (Wilanów Album).'
		),
		categories=('Nicolaus Copernicus',),
		author_override='Xaver Steifensand (1809–1876)',
		date_override='circa 1850',
	),
	CuratedBatch24Item(
		seq=3,
		stem='Jan Styfi after Jan Matejko - Astronomer Copernicus Conversation with God (Mikolaj Kopernik), Warsaw 1874 wood engraving (Polona G.7328)',
		description_en=(
			'Contemporary 1874 wood engraving by Jan Styfi (1839–1921) reproducing Jan Matejko\'s celebrated 1873 '
			'painting "Astronomer Copernicus, or Conversations with God", printed in Warsaw by S. Lewental.'
		),
		categories=('Nicolaus Copernicus', 'Jan Styfi', 'Jan Matejko'),
		author_override='Jan Styfi (1839–1921) after Jan Matejko (1838–1893)',
		date_override='1874',
	),
	CuratedBatch24Item(
		seq=5,
		stem='Michal Stachowicz - Portrait of philosopher Rene Descartes (Carthesius Filosophus), Krakow 1820-1821 drawing (Polona BJ Graf. I.R. 1132)',
		description_en=(
			'Wash and pencil portrait of French philosopher and mathematician René Descartes (1596–1650) inscribed '
			'"Carthesius Filosophus Ruit hora etc. 1645" by Michał Stachowicz (1768–1825), Kraków, 1820–1821 '
			'(Jagiellonian Library collection).'
		),
		categories=('René Descartes', 'Michał Stachowicz'),
		author_override='Michał Stachowicz (1768–1825)',
		date_override='1820–1821',
	),
	CuratedBatch24Item(
		seq=8,
		stem='Engraved portrait of Benjamin Franklin wearing fur-trimmed coat, pre-1800 print (Polona G.6985-I)',
		description_en=(
			'Eighteenth-century copperplate portrait engraving of American polymath, statesman, and Founding Father '
			'Benjamin Franklin (1706–1790), published before 1800.'
		),
		categories=('Benjamin Franklin', '18th-century engravings'),
		author_override='Unknown 18th-century engraver',
		date_override='before 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch24Item(
		seq=10,
		stem='Johann Georg Nordheim - Portrait of Benjamin Franklin, pre-1853 steel engraving (Polona G.11950-I)',
		description_en=(
			'Nineteenth-century steel-engraved portrait of Benjamin Franklin (1706–1790) by German engraver Johann '
			'Georg Nordheim (1804–1853), published no later than 1853.'
		),
		categories=('Benjamin Franklin',),
		author_override='Johann Georg Nordheim (1804–1853)',
		date_override='before 1853',
	),
	CuratedBatch24Item(
		seq=13,
		stem='Portrait of naturalist and explorer Alexander von Humboldt, ca. 1860 drawing (Polona R.15332-III)',
		description_en=(
			'Mid-19th-century pencil portrait drawing of German polymath, naturalist, and explorer Alexander von '
			'Humboldt (1769–1859), circa 1860.'
		),
		categories=('Alexander von Humboldt',),
		author_override='Unknown 19th-century artist',
		date_override='circa 1860',
		allow_anonymous_override=True,
	),
	CuratedBatch24Item(
		seq=14,
		stem='Michal Stachowicz - Tadeusz Kosciuszko at the Battle of Maciejowice (10 October 1794), ca. 1800 drawing (Polona R.202)',
		description_en=(
			'Original pen-and-ink historical battle drawing by Michał Stachowicz (1768–1825) depicting Tadeusz '
			'Kościuszko wounded and falling from his horse at the Battle of Maciejowice on 10 October 1794, drawn circa 1800.'
		),
		categories=('Battle of Maciejowice', 'Tadeusz Kościuszko', 'Michał Stachowicz'),
		author_override='Michał Stachowicz (1768–1825)',
		date_override='circa 1800',
	),
	CuratedBatch24Item(
		seq=16,
		stem='Johann Christian Bohme - Portrait of Tadeusz Kosciuszko, 1827 stipple engraving (Polona G.5863-I)',
		description_en=(
			'Early 19th-century stipple-engraved portrait of Polish and American Revolutionary War general Tadeusz '
			'Kościuszko ("Tadeusz Kościuszko, naczelnik siły zbrojnej narodowej") by Johann Christian Böhme, 1827.'
		),
		categories=('Tadeusz Kościuszko',),
		author_override='Johann Christian Böhme (1771–1840s)',
		date_override='1827',
	),
	CuratedBatch24Item(
		seq=19,
		stem='Batailles de Napoleon (Napoleon Bonaparte and marshals on the battlefield), pre-1845 engraving (Polona WAF.218)',
		description_en=(
			'Nineteenth-century French military engraving from "Batailles de Napoléon" depicting Emperor Napoleon '
			'Bonaparte and his cavalry staff surveying a Napoleonic battle, before 1845 (Wilanów Album).'
		),
		categories=('Napoleon I of France',),
		author_override='Unknown 19th-century French engraver',
		date_override='before 1845',
		allow_anonymous_override=True,
	),
	CuratedBatch24Item(
		seq=20,
		stem='Charles Beyer - Napoleon before Moscow in 1812 (Napoleon pod Moskwa w 1812), 1851 engraving (Polona G.7484-I)',
		description_en=(
			'Historical steel engraving by Charles Beyer (1792–before 1863) depicting Emperor Napoleon Bonaparte and '
			'the Grande Armée approaching Moscow in September 1812, published in 1851.'
		),
		categories=('Napoleon I of France',),
		author_override='Charles Beyer (1792–before 1863)',
		date_override='1851',
	),
	CuratedBatch24Item(
		seq=21,
		stem='Janet-Lange - Emperor Napoleon III surrounded by his Marshals (Cesarz Napoleon III wsrod marszalkow), 1859 lithograph (Polona G.58366-II)',
		description_en=(
			'Equestrian group lithograph by Ange-Louis Janet (Janet-Lange, 1815–1872) portraying Emperor Napoleon III '
			'on horseback surrounded by the Marshals of the Second French Empire, 1859.'
		),
		categories=('Napoleon III of France', 'Janet-Lange', 'Equestrian portraits'),
		author_override='Janet-Lange (1815–1872)',
		date_override='1859',
	),
	CuratedBatch24Item(
		seq=22,
		stem='Johann Friedrich Bolt - Sanguine stipple portrait of Sir Isaac Newton (Nevton), 1794 engraving (Polona G.32268-WAF.372)',
		description_en=(
			'Fine 18th-century red-chalk (sanguine) stipple engraving portrait of English physicist and mathematician '
			'Sir Isaac Newton (1642–1727) titled "NEVTON." by Berlin engraver Johann Friedrich Bolt (1769–1836), 1794 '
			'(Wilanów Album collection).'
		),
		categories=('Isaac Newton', 'Johann Friedrich Bolt', '18th-century engravings'),
		author_override='Johann Friedrich Bolt (1769–1836)',
		date_override='1794',
	),
	CuratedBatch24Item(
		seq=23,
		stem='Edouard Schuler - Newton discovers the Law of Heaven (Newton entdeckt das Gesetz des Himmels), Darmstadt pre-1843 engraving (Polona G.26099-I)',
		description_en=(
			'Nineteenth-century German historical steel engraving "Newton entdeckt das Gesetz des Himmels" (Newton '
			'discovers the law of universal gravitation) by Edouard Schuler (1806–1882), printed in Darmstadt by '
			'Gustav Georg Lange before 1843.'
		),
		categories=('Isaac Newton',),
		author_override='Edouard Schuler (1806–1882)',
		date_override='before 1843',
	),
	CuratedBatch24Item(
		seq=25,
		stem='Ernst Hofmann - Wood-engraved portrait of Sir Isaac Newton, 1877 (Polona G.26098-I)',
		description_en=(
			'Nineteenth-century German wood-engraved portrait of Sir Isaac Newton (1642–1727) by Ernst Hofmann, 1877.'
		),
		categories=('Isaac Newton',),
		author_override='Ernst Hofmann (19th-century engraver)',
		date_override='1877',
	),
	CuratedBatch24Item(
		seq=26,
		stem='Daniel Chodowiecki - Illustration to Rousseau Julie ou la Nouvelle Heloise (Plate I), 1782 etching (Polona G.13346-II)',
		description_en=(
			'Eighteenth-century literary book etching by Daniel Chodowiecki (1726–1801) illustrating Jean-Jacques '
			'Rousseau\'s epistolary novel "Julie, ou la Nouvelle Héloïse", 1782.'
		),
		categories=('Daniel Chodowiecki', 'Jean-Jacques Rousseau', '18th-century engravings'),
		author_override='Daniel Chodowiecki (1726–1801)',
		date_override='1782',
	),
	CuratedBatch24Item(
		seq=27,
		stem='Daniel Chodowiecki - Illustration to Rousseau Julie ou la Nouvelle Heloise (Plate II), 1782 etching (Polona G.13347-II)',
		description_en=(
			'Eighteenth-century literary book etching by Daniel Chodowiecki (1726–1801) illustrating a domestic scene '
			'from Jean-Jacques Rousseau\'s "Julie, ou la Nouvelle Héloïse", 1782.'
		),
		categories=('Daniel Chodowiecki', 'Jean-Jacques Rousseau', '18th-century engravings'),
		author_override='Daniel Chodowiecki (1726–1801)',
		date_override='1782',
	),
	CuratedBatch24Item(
		seq=28,
		stem='Johann Joseph Hubert - Frontispiece to Volume I of Rousseau La Nouvelle Heloise, ca. 1788-1793 engraving (Polona G.53185-I)',
		description_en=(
			'Engraved frontispiece to Volume I of Jean-Jacques Rousseau\'s "La Nouvelle Héloïse" featuring six oval '
			'medallion scenes framed around Lake Geneva, engraved by Johann Joseph Hubert (1730–1815), 1788–1793.'
		),
		categories=('Jean-Jacques Rousseau', '18th-century engravings'),
		author_override='Johann Joseph Hubert (1730–1815)',
		date_override='1788–1793',
	),
	CuratedBatch24Item(
		seq=29,
		stem='Francois Manceau - Full-length portrait of Jean-Jacques Rousseau, pre-1826 engraving (Polona G.31478-WAF.283)',
		description_en=(
			'Early 19th-century full-length engraved portrait of Enlightenment philosopher Jean-Jacques Rousseau '
			'(1712–1778) leaning on a classical plinth by François Manceau (1786–1854), before 1826 (Wilanów Album).'
		),
		categories=('Jean-Jacques Rousseau',),
		author_override='François Manceau (1786–1854)',
		date_override='before 1826',
	),
	CuratedBatch24Item(
		seq=30,
		stem='Martin Bernigeroth - Portrait of Prince Jakub Ludwik Sobieski (1667-1737), pre-1733 baroque engraving (Polona G.565-Sz.)',
		description_en=(
			'Baroque copperplate portrait engraving of Prince Jakub Ludwik Sobieski (1667–1737, eldest son of King '
			'John III Sobieski of Poland) in armor by Leipzig engraver Martin Bernigeroth (1670–1733), before 1733.'
		),
		categories=('Jakub Ludwik Sobieski', 'Martin Bernigeroth', '18th-century engravings'),
		author_override='Martin Bernigeroth (1670–1733)',
		date_override='before 1733',
	),
	CuratedBatch24Item(
		seq=34,
		stem='Demautort - Portrait of Enlightenment philosopher Voltaire, pre-1784 engraving (Polona G.30474-WAF.178)',
		description_en=(
			'Eighteenth-century French copperplate oval portrait of François-Marie Arouet (Voltaire, 1694–1778) '
			'by Demautort, published no later than 1784 (Wilanów Album collection).'
		),
		categories=('Voltaire', '18th-century engravings'),
		author_override='Demautort (18th-century French engraver)',
		date_override='before 1784',
	),
	CuratedBatch24Item(
		seq=35,
		stem='Pierre-Gabriel Berthault - Triomphe de Voltaire (Transfer of Voltaire remains to the Pantheon in Paris, 11 July 1791), ca. 1791-1802 engraving (Polona G.63685-II)',
		description_en=(
			'French Revolutionary historical copperplate engraving by Pierre-Gabriel Berthault (1737–1831) depicting '
			'"Triomphe de Voltaire, le 11 Juillet 1791" — the triumphal civic procession transferring Voltaire\'s '
			'remains across Paris to the Panthéon, published between 1791 and 1802.'
		),
		categories=('Voltaire', '18th-century engravings'),
		author_override='Pierre-Gabriel Berthault (1737–1831)',
		date_override='1791–1802',
	),
	CuratedBatch24Item(
		seq=36,
		stem='Narcisse Edmond Joseph Desmadryl - Voltaire visiting Madame de Pompadour (Voltaire chez Mme Pompadour), ca. 1830 engraving (Polona G.32460-WAF.410)',
		description_en=(
			'Nineteenth-century French historical genre print by Narcisse Edmond Joseph Desmadryl (1801–after 1864) '
			'depicting Voltaire conversing with Madame de Pompadour, circa 1830 (Wilanów Album collection).'
		),
		categories=('Voltaire', 'Madame de Pompadour'),
		author_override='Narcisse Edmond Joseph Desmadryl (1801–after 1864)',
		date_override='circa 1830',
	),
	CuratedBatch24Item(
		seq=38,
		stem='Engraved portrait of American author Washington Irving, 1826 (Polona G.29022-I)',
		description_en=(
			'Early 19th-century lithographed portrait of American author and diplomat Washington Irving (1783–1859), 1826.'
		),
		categories=('Washington Irving',),
		author_override='Unknown early 19th-century artist',
		date_override='1826',
		allow_anonymous_override=True,
	),
	CuratedBatch24Item(
		seq=39,
		stem='G. Appert - Burning of the United States Capitol in Washington (Facade principale du Capitole a Washington), Paris ca. 1836 hand-colored aquatint (Polona T.VII-868)',
		description_en=(
			'Hand-colored French historical aquatint by G. Appert, published in Paris by Wild (38 Passage du Saumon) '
			'circa 1836, depicting the main facade of the United States Capitol in Washington, D.C. engulfed in smoke '
			'during the 1814 Burning of Washington.'
		),
		categories=('Burning of Washington', 'United States Capitol in art'),
		author_override='G. Appert (19th-century French engraver)',
		date_override='circa 1836',
	),
	CuratedBatch24Item(
		seq=41,
		stem='Hall of the United States House of Representatives in the Capitol (Salle des Seances du Congres, au Capitole de Washington), pre-1870 engraving (Polona G.22730-I)',
		description_en=(
			'Nineteenth-century architectural steel engraving depicting the Old Hall of the House of Representatives '
			'(today National Statuary Hall) inside the United States Capitol in Washington, D.C., published before 1870.'
		),
		categories=('United States Capitol in art',),
		author_override='Unknown 19th-century engraver',
		date_override='before 1870',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 24 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 24 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 24 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH24_ITEMS, 1):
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{order:02d}/{len(BATCH24_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH24_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH24_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 24,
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
			f'UPLOADED [{order:02d}/{len(BATCH24_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 24,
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
		print(f'BATCH 24 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

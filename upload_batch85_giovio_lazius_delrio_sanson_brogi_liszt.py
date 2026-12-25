'''Download full-resolution IIIF scans and upload Polona.pl Batch 85 (26 verified 1491-1870
Froben 1495 Bible & 1491 William of Auvergne incunabula, 1517 Holbein-bordered Scipione
Forteguerri, 1526 Beatus Rhenanus, 1527 Paolo Giovio, 1529 St. Augustine, 1557 Wolfgang Lazius,
1572 Plantin Martin Delrio, 1597 Ptolemy, 1773 London Theophilus Lindsey Polish Partition,
1676 164 MP Guillaume Sanson Crete, 1708 La Feuille, 1813-1831 Engelhardt & Streit maps,
56-58 MP verso-verified Giacomo Brogi Rome monuments/aqueducts/Marcus Aurelius, and 1830-1860
Rossini/Liszt-Schubert Fruhlingsglaube/Osborne/Prudent scores: pushing our archive to 2,140
live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch85_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch85_discovery/meta.json')
FULL_DIR = Path('downloads/batch85_full')
RECEIPTS_PATH = Path('batch85_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Lindsey, Theophilus (1753-1808) Autor': 1808,
	'Giovio, Paolo (1483-1552)': 1552,
	'Augustyn (święty ; 354-430) Autor': 430,
	'Delrio, Martinus Antonius (1551-1608). Autor': 1608,
	'Beatus Rhenanus (1485-1547)': 1547,
	'Forteguerri, Scipione (1466-1515)': 1515,
	'Lazius, Wolfgang (1514-1565)': 1565,
	'Guillelmus Alvernus': 1249,
	'La Feuille, Daniel de (1640-1709) Autor Wydawca': 1709,
	'Streit, Friedrich Wilhelm (1772-1839) Autor': 1839,
	'Sanson, Guillaume (1633-1703)': 1703,
	'Engelhardt, Friedrich Bernhard (1768-1854) Autor Rysunki': 1854,
	'Engelhardt, Friedrich Bernhard (1768-1854)': 1854,
	'Brogi, Giacomo (1822-1881)': 1881,
	'Rossini, Gioacchino (1792-1868). Kompozytor': 1868,
	'Osborne, George Alexander (1806-1893)': 1893,
	'Prudent, Emile (1817-1863) Kompozytor': 1863,
	'Liszt, Ferenc (1811-1886)': 1886,
}


@dataclass(frozen=True)
class CuratedBatch85Item:
	'''Curated upload specification for one Polona Batch 85 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH85_ITEMS: tuple[CuratedBatch85Item, ...] = (
	CuratedBatch85Item(
		seq=1,
		stem='Theophilus Lindsey - The Polish Partition Illustrated in Seven Dramatick Dialogues (London P. Elmsly 1773 title page, Polona SD XVIII.2.3353)',
		description_en=(
			'1773 London satirical political treatise title page (printed for P. Elmsly) of English '
			'theologian Theophilus Lindsey\'s (1723–1808) "The Polish Partition: Illustrated; in Seven '
			'Dramatick Dialogues, or, Conversation Pieces, between Remarkable Personages"; '
			'National Library of Poland.'
		),
		categories=('1773 books', 'Partitions of Poland', 'Books published in London'),
	),
	CuratedBatch85Item(
		seq=4,
		stem='Paolo Giovio - Libellus de legatione Basilii Magni Principis Moschoviae ad Clementem VII (Basel Johann Froben 1527 title page, Polona SD XVI.Qu.7128)',
		description_en=(
			'1527 Basel title page with Froben caduceus printer\'s device (Johann Froben) of Italian '
			'Renaissance historian Paolo Giovio\'s (1483–1552) "Libellus de legatione Basilii Magni '
			'Principis Moschoviae ad Clementem VII", describing the embassy of Grand Prince Vasili III of '
			'Moscow to Pope Clement VII; National Library of Poland.'
		),
		categories=('1527 books', 'Paolo Giovio', 'Books published in Basel'),
	),
	CuratedBatch85Item(
		seq=5,
		stem='Biblia Latina cum Tabula Gabrielis Bruni rubricated double-page spread (Basel Johann Froben 27 October 1495 24 MP incunabulum, Polona KUL XV.1)',
		description_en=(
			'27 October 1495 Basel octavo Latin Bible incunabulum double-page opening with hand-rubricated '
			'initials (printed by Johann Froben, "Biblia cum Tabula Gabrielis Bruni"); University Library '
			'of the John Paul II Catholic University of Lublin.'
		),
		categories=('1495 books', 'Incunabula', 'Latin Bibles', '15th-century Bibles', 'Books published in Basel'),
	),
	CuratedBatch85Item(
		seq=6,
		stem='Augustine of Hippo edited by Erasmus - Opera Tomus IX Froben caduceus title page (Basel Officina Frobeniana April 1529 24 MP, Polona Franciscan)',
		description_en=(
			'April 1529 Basel Officina Frobeniana title page with Froben caduceus printer\'s mark of '
			'Volume 9 of St. Augustine\'s (354–430) "Opera" edited by Desiderius Erasmus; '
			'Franciscan Order Library collection.'
		),
		categories=('1529 books', 'Augustinus', 'Books published in Basel'),
	),
	CuratedBatch85Item(
		seq=7,
		stem='Martin Delrio - Ad Cl. Claudiani Opera Martini Antonii Del-Rio Notae Plantin compass title page (Antwerp Christophe Plantin 1572, Polona SD XVI.O.3913a)',
		description_en=(
			'1572 Antwerp Christophe Plantin first-edition title page with golden compass printer\'s mark '
			'of Jesuit humanist scholar Martin Anton Delrio\'s (1551–1608) commentary "Ad Cl. Claudiani '
			'V. C. Opera Martini Antonii Del-Rio Notae"; National Library of Poland.'
		),
		categories=('1572 books', 'Martin Delrio', 'Books published in Antwerp'),
	),
	CuratedBatch85Item(
		seq=8,
		stem='Beatus Rhenanus - In C. Plinium commentary on Pliny Natural History (Basel Johann Froben March 1526 title page, Polona SD XVI.F.887)',
		description_en=(
			'March 1526 Basel title page with Froben caduceus device (Johann Froben) of Alsatian humanist '
			'Beatus Rhenanus\'s (1485–1547) philological commentary on Pliny the Elder, "Beatus Rhenanus '
			'Selestadiensis in C. Plinium"; National Library of Poland.'
		),
		categories=('1526 books', 'Beatus Rhenanus', 'Books published in Basel'),
	),
	CuratedBatch85Item(
		seq=9,
		stem='Scipione Forteguerri Carteromachus - Oratio de laudibus literarum Graecarum Holbein woodcut border (Basel Johann Froben March 1517 title page, Polona SD XVI.Qu.1466)',
		description_en=(
			'March 1517 Basel Renaissance woodcut-border title page (Johann Froben, border after Hans '
			'Holbein) of Italian Hellenist Scipione Forteguerri\'s (Carteromachus, 1466–1515) celebrated '
			'oration "Oratio de laudibus literarum Graecarum"; National Library of Poland.'
		),
		categories=('1517 books', 'Ancient Greek language', 'Books published in Basel'),
	),
	CuratedBatch85Item(
		seq=10,
		stem='Wolfgang Lazius - De gentium aliquot migrationibus first edition Arion dolphin device (Basel Johannes Oporinus March 1557 24 MP title page, Polona SD Z.A.149)',
		description_en=(
			'March 1557 Basel first-edition title page with Arion-and-dolphin woodcut mark (Johannes '
			'Oporinus) of Viennese humanist, physician, and cartographer Wolfgang Lazius\'s (1514–1565) '
			'ethnographic and historical treatise "De gentium aliquot migrationibus"; '
			'National Library of Poland.'
		),
		categories=('1557 books', 'Wolfgang Lazius', 'Books published in Basel'),
	),
	CuratedBatch85Item(
		seq=11,
		stem='William of Auvergne Guillelmus Alvernus - Rhetorica divina rubricated prologue spread (Basel Johann Froben ca. 1491 incunabulum, Polona Inc.8.I)',
		description_en=(
			'ca. 1491 Basel Gothic incunabulum rubricated prologue spread (printed by Johann Froben) of '
			'Bishop of Paris William of Auvergne\'s (Guillelmus Alvernus, d. 1249) theological treatise '
			'"Rhetorica divina"; Franciscan Order Library collection.'
		),
		categories=('1491 books', 'Incunabula', 'Books published in Basel'),
		page_index=1,
	),
	CuratedBatch85Item(
		seq=12,
		stem='Daniel de La Feuille - Carte generale des 17 Provinces des Pais Bas Low Countries map (Amsterdam 1708 33 MP map, Polona ZZK 5 281)',
		description_en=(
			'1708 Amsterdam copperplate map "Carte générale des 17 Provinces des Païs-Bas" by French-Dutch '
			'engraver and publisher Daniel de La Feuille (1640–1709); National Library of Poland.'
		),
		categories=('1708 maps', 'Daniel de La Feuille', 'Old maps of the Netherlands'),
	),
	CuratedBatch85Item(
		seq=14,
		stem='Friedrich Wilhelm Streit - Charte von dem Europaisch-Russischen Reiche 138 MP engraved map of European Russia (Leipzig J. C. Hinrichs 1831, Polona ZZK 9 486)',
		description_en=(
			'1831 Leipzig large-format hand-tinted engraved map "Charte von dem Europäisch-Russischen '
			'Reiche" (J. C. Hinrichs) by German cartographer Friedrich Wilhelm Streit (1772–1839); '
			'National Library of Poland.'
		),
		categories=('1831 maps', 'Friedrich Wilhelm Streit', '19th-century maps of Russia'),
	),
	CuratedBatch85Item(
		seq=15,
		stem='Guillaume Sanson - Creta Insula 164 MP hand-colored Baroque copperplate map of Crete (Paris 1676, Polona ZZK 7 339)',
		description_en=(
			'1676 Paris ultra-high-resolution copperplate historical map of Crete ("Creta Insula: plerumq. '
			'Deum natalibus, Jovis incunabulis, sepulchroq. inclyta") by French royal geographer Guillaume '
			'Sanson (1633–1703); National Library of Poland.'
		),
		categories=('1676 maps', 'Guillaume Sanson', 'Old maps of Crete'),
	),
	CuratedBatch85Item(
		seq=16,
		stem='Claudius Ptolemy - Geographiae Pars Secunda engraved Renaissance architectural title page (Cologne Petrus Keschedt 1597, Polona SD XVI.Qu.980 II)',
		description_en=(
			'1597 Cologne full engraved Renaissance architectural title page with allegorical figures and '
			'globe (printed by Petrus Keschedt) of Claudius Ptolemy\'s "Geographiae Pars Secunda"; '
			'National Library of Poland.'
		),
		categories=('1597 books', 'Ptolemy', 'Books published in Cologne'),
		allow_anonymous_override=True,
	),
	CuratedBatch85Item(
		seq=18,
		stem='Friedrich Bernhard Engelhardt - Karte von Ost-Preussen Litthauen West-Preussen Baltic coast sheet (Berlin Simon Schropp 1819 156 MP map, Polona ZZK 10 351)',
		description_en=(
			'1819 Berlin detailed topographic map sheet from "Karte von Ost-Preussen, Litthauen, '
			'West-Preussen und dem Netz-Distrikte" (Simon Schropp & Co.) by Prussian cartographer Friedrich '
			'Bernhard Engelhardt (1768–1854); National Library of Poland.'
		),
		categories=('1819 maps', 'Old maps of East Prussia', 'Old maps of Prussia'),
	),
	CuratedBatch85Item(
		seq=21,
		stem='Friedrich Bernhard Engelhardt - Plan von der Gegend um Danzig Im Anfange des Jahres 1807 Siege of Danzig map (Berlin Carl Gall 1813 122 MP, Polona ZZK 25 169)',
		description_en=(
			'1813 Berlin large-format engraved topographic military map "Plan von der Gegend um Danzig: '
			'Im Anfange des Jahres 1807" (Carl Gall) by Prussian cartographer Friedrich Bernhard Engelhardt '
			'(1768–1854), documenting Gdańsk and its fortifications during the 1807 Siege of Danzig; '
			'National Library of Poland.'
		),
		categories=('1813 maps', 'Old maps of Gdańsk', 'Old maps of Prussia'),
	),
	CuratedBatch85Item(
		seq=22,
		stem='Giacomo Brogi - Temple of Concord and Temple of Saturn in the Roman Forum 57 MP albumen print (Rome ca. 1870, Polona F.12389)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) showing the columns of the '
			'Temple of Saturn and Temple of Concord in the Roman Forum ("Roma, tempio della Concordia, '
			'Foro Romano"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Temple of Concord (Rome)', '19th-century photographs of Italy'),
	),
	CuratedBatch85Item(
		seq=23,
		stem='Giacomo Brogi - Arch of Septimius Severus south facade in the Roman Forum 57 MP albumen print (Rome ca. 1870, Polona F.12386)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) depicting the south facade of '
			'the triumphal Arch of Septimius Severus in Rome ("Roma, arco di Settimio Severo, lato '
			'meridionale"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Arch of Septimius Severus (Rome)', '19th-century photographs of Italy'),
	),
	CuratedBatch85Item(
		seq=24,
		stem='Giacomo Brogi - Elevated view of St. Peter Basilica and Piazza San Pietro in Rome 57 MP albumen print (Rome ca. 1870, Polona F.12390)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) showing an elevated view of '
			'St. Peter\'s Basilica and Bernini\'s colonnade in Rome ("Roma, basilica di S. Pietro '
			'(Vaticano) dall\'alto"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Saint Peter\'s Basilica', '19th-century photographs of Italy'),
	),
	CuratedBatch85Item(
		seq=25,
		stem='Giacomo Brogi - Renaissance courtyard portico of Palazzo della Cancelleria in Rome 56 MP albumen print (Rome ca. 1870, Polona F.12376)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) depicting the High Renaissance '
			'arcaded courtyard of Palazzo della Cancelleria in Rome ("Roma, palazzo della Cancelleria, '
			'portico"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Palazzo della Cancelleria', '19th-century photographs of Italy'),
	),
	CuratedBatch85Item(
		seq=26,
		stem='Giacomo Brogi - Roman Aqueduct and grazing oxen in the Campagna Romana 57 MP albumen print (Rome ca. 1870, Polona F.12440)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) depicting ancient Roman '
			'aqueduct arches with grazing oxen along a stream in the Roman Campagna ("Roma, acquedotti '
			'con buoi"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Aqueducts in Rome', '19th-century photographs of Italy'),
	),
	CuratedBatch85Item(
		seq=27,
		stem='Giacomo Brogi - Facade of the Archbasilica of St. John Lateran in Rome 56 MP albumen print (Rome ca. 1870, Polona F.12375)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) depicting Alessandro Galilei\'s '
			'monumental facade of the Archbasilica of St. John Lateran in Rome ("Roma, basilica di S. '
			'Giovanni (Laterano)"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Archbasilica of Saint John Lateran', '19th-century photographs of Italy'),
	),
	CuratedBatch85Item(
		seq=28,
		stem='Giacomo Brogi - Equestrian Statue of Marcus Aurelius on the Capitoline Hill in Rome 58 MP albumen print (Rome ca. 1870, Polona F.12450)',
		description_en=(
			'ca. 1870 archival albumen photograph by Giacomo Brogi (1822–1881) portraying the ancient Roman '
			'bronze Equestrian Statue of Marcus Aurelius on Piazza del Campidoglio in Rome ("Roma, '
			'Campidoglio, Marco Aurelio"); National Library of Poland.'
		),
		categories=('Photographs by Giacomo Brogi', 'Equestrian statue of Marcus Aurelius (Rome)', '19th-century photographs of Italy'),
	),
	CuratedBatch85Item(
		seq=29,
		stem='Gioachino Rossini - Bel raggio lusinghiero Coro e Cavatina from Semiramide (Milan Giovanni Ricordi ca. 1830 28 MP score, Polona Mus.III.94.747)',
		description_en=(
			'ca. 1830 Milan engraved vocal-piano score (Giovanni Ricordi) of Gioachino Rossini\'s '
			'(1792–1868) celebrated chorus and cavatina "Bel raggio lusinghiero" from the opera '
			'"Semiramide"; National Library of Poland.'
		),
		categories=('Gioachino Rossini', 'Semiramide (Rossini)', 'Sheet music from Italy', 'National Library of Poland'),
	),
	CuratedBatch85Item(
		seq=33,
		stem='George Alexander Osborne after Wolfgang Amadeus Mozart - Grande fantaisie sur Don Juan Op. 87 (Mainz B. Schott 1852 25 MP score, Polona Mus.III.146.241)',
		description_en=(
			'1852 Mainz engraved piano score (B. Schott) of Irish composer George Alexander Osborne\'s '
			'(1806–1893) "Grande fantaisie sur Don Juan de Mozart" Op. 87; National Library of Poland.'
		),
		categories=('George Alexander Osborne', 'Don Giovanni', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch85Item(
		seq=34,
		stem='Emile Prudent after Gaetano Donizetti - Fantaisie sur Lucie de Lammermoor Op. 8 dedicated to Sigismond Thalberg (Mainz B. Schott ca. 1860 floral cover, Polona Mus.III.94.406)',
		description_en=(
			'ca. 1860 Mainz floral lithograph title page (Les Fils de B. Schott) of French pianist-composer '
			'Émile Prudent\'s (1817–1863) celebrated "Fantaisie sur Lucie de Lammermoor de Donizetti" '
			'Op. 8, dedicated to Sigismond Thalberg; National Library of Poland.'
		),
		categories=('Émile Prudent', 'Lucia di Lammermoor', 'Sheet music from Germany', 'National Library of Poland'),
	),
	CuratedBatch85Item(
		seq=35,
		stem='Franz Liszt after Franz Schubert - Fruhlingsglaube S. 558 No. 7 first edition piano transcription (Vienna A. Diabelli 1838 score, Polona Mus.III.80.673-7)',
		description_en=(
			'1838 Vienna first-edition engraved piano score (A. Diabelli & Comp.) of Franz Liszt\'s '
			'(1811–1886) transcription of Franz Schubert\'s (1797–1828) lied "Frühlingsglaube" '
			'(12 Lieder von Franz Schubert, S. 558 No. 7); National Library of Poland.'
		),
		categories=('Franz Liszt', 'Franz Schubert', 'Sheet music from Austria', 'National Library of Poland'),
		page_index=1,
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
	'''Download full-resolution Polona Batch 85 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH85_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH85_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH85_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH85_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 85,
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
			f'UPLOADED [{order:02d}/{len(BATCH85_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 85,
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
		print(f'BATCH 85 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

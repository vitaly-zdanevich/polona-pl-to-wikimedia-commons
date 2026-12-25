'''Download full-resolution IIIF scans and upload Polona.pl Batch 89 (25 verified 1497-1890
treasures — 1507 Kraków Jakub z Gostynina Liber de causis, 1529 Kraków bilingual Greek-Latin
Aristotle edited by Józef Struś, 1516 Guillaume Budé woodcut Plutarch, 1508 Leonardo Bruni
Oeconomica, 1528 Kraków Problemata Aristotelis, 1497-1527 Archbishop Jan Łaski Gniezno
Statutes, 1774 Esztergom/Párkány and 1782 112 MP Jean de Beaurain Siege of Dachstein maps,
1773 Casimir Pulaski printed manifesto, 1775 Commission of National Education textbook
proclamation, 1704 & 1788 Polish historical broadsides, verso-verified Giorgio Sommer Mount
Vesuvius Funicular Railway and 53-54 MP Amalfi & Palermo Cathedrals, 103 MP Carlo Naya Roman
Sarcophagus of Countess Beatrice of Lorraine in Pisa Camposanto, Carlo Naya Venice Accademia
paintings, and 1875 Kiev Grigory Khodorovsky / 1880-1890 Maurycy Dietrich & Adolf Rzepko
Moniuszko scores: pushing our archive past 2,250 to 2,254 live files) to Wikimedia Commons.

Saves deterministic upload receipts to `batch89_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch89_discovery/meta.json')
FULL_DIR = Path('downloads/batch89_full')
RECEIPTS_PATH = Path('batch89_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Beaurain, Jean (1696-1771)': 1771,
	'Pułaski, Kazimierz (1746-1779)': 1779,
	'Sommer, Giorgio (1834-1914)': 1914,
	'Naya, Carlo (1816-1882) Fotografie': 1882,
	'Naya, Carlo (1816-1882). Fotografie': 1882,
	"Hodorovs'kij, Grigorìj Kostântinovič (1853-1927)": 1927,
	'Dietrich, Maurycy (1816-1887)': 1887,
	'Rzepko, Adolf (1825-1892)': 1892,
}


@dataclass(frozen=True)
class CuratedBatch89Item:
	'''Curated upload specification for one Polona Batch 89 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH89_ITEMS: tuple[CuratedBatch89Item, ...] = (
	CuratedBatch89Item(
		seq=1,
		stem='Jakub z Gostynina - Theoremata seu Propositiones Auctoris Causarum Liber de causis commentary (Krakow Jan Haller 23 February 1507 first edition title page, Polona mf. B119)',
		description_en=(
			'23 February 1507 Kraków posthumous first edition Gothic title page (printed by Jan '
			'Haller) of Kraków University Rector Jakub z Gostynina\'s (ca. 1454–1506) commentary '
			'on the Pseudo-Aristotelian "Liber de causis" ("Theoremata seu Propositiones autoris '
			'causarum"); National Library of Poland.'
		),
		categories=('1507 books', '16th-century books from Poland', 'National Library of Poland'),
		author_override='Pseudo-Aristotle; commentary by Jakub z Gostynina (ca. 1454–1506); printed by Jan Haller',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=3,
		stem='Jozef Strus Josephus Struthius - Aristotle De divinatione per somnum Greek and Latin edition (Krakow Maciej Szarfenberg 1529 title page, Polona SD XVI.O.322)',
		description_en=(
			'1529 Kraków bilingual Greek-and-Latin title page (printed by Maciej Szarfenberg) of '
			'Aristotle\'s "De divinatione per somnum" edited with Latin epigram by Polish '
			'Renaissance physician and scholar Józef Struś (Josephus Struthius, 1510–1568); '
			'National Library of Poland.'
		),
		categories=('1529 books', '16th-century books from Poland', 'Józef Struś', 'National Library of Poland'),
		author_override='Aristotle; edited by Józef Struś (Josephus Struthius, 1510–1568)',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=4,
		stem='Pseudo-Plutarch translated by Guillaume Bude - De Philosophorum Placitis Renaissance woodcut border (Strasbourg Matthias Schurer July 1516 title page, Polona BJ St. Dr. Inc. 2711b)',
		description_en=(
			'July 1516 Strasbourg Renaissance woodcut-bordered title page (printed by Matthias '
			'Schürer) of Pseudo-Plutarch\'s "De Philosophorum Placitis" translated into Latin by '
			'French humanist Guillaume Budé (1467–1540); Jagiellonian Library.'
		),
		categories=('1516 books', 'Guillaume Budé', 'Books published in Strasbourg', 'Biblioteka Jagiellońska'),
		author_override='Pseudo-Plutarch; translated by Guillaume Budé (1467–1540)',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=5,
		stem='Pseudo-Aristotle - Problemata Aristotelis Gothic title page (Krakow Maciej Szarfenberg 26 February 1528, Polona SD XVI.O.32)',
		description_en=(
			'26 February 1528 Kraków Gothic-type title page (printed by Maciej Szarfenberg for '
			'Marek Szarfenberg) of the Pseudo-Aristotelian medical and natural-philosophical '
			'compendium "Problemata Aristotelis"; National Library of Poland.'
		),
		categories=('1528 books', '16th-century books from Poland', 'National Library of Poland'),
		author_override='Pseudo-Aristotle; printed by Maciej Szarfenberg (d. 1547)',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=7,
		stem='Pseudo-Aristotle translated by Leonardo Bruni - Oeconomicorum Aristotelis libelli (Siena Simone Nardi 1 February 1508 title page, Polona SD XVI.O.3423)',
		description_en=(
			'1 February 1508 Siena title page (printed by Simone Nardi and Michelangelo da Siena) '
			'of the Pseudo-Aristotelian "Oeconomica" with Latin translation and commentary by '
			'Florentine humanist Leonardo Bruni Aretino (ca. 1370–1444); National Library of Poland.'
		),
		categories=('1508 books', 'Leonardo Bruni', 'National Library of Poland'),
		author_override='Pseudo-Aristotle; translated and commented by Leonardo Bruni (ca. 1370–1444)',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=11,
		stem='Statuta provincialia Gnesnensia Archdiocese of Gniezno provincial statutes incunabulum (Strasbourg Friedrich Ruch ca. 1497-1500 title page, Polona SD Inc.Qu.72)',
		description_en=(
			'Ca. 1497–1500 Strasbourg Gothic incunabulum title page with ornamental calligraphic '
			'initial S (printed by Friedrich Ruch) of the provincial ecclesiastical statutes of the '
			'Archdiocese of Gniezno, "Statuta provincialia Gnesnensia"; National Library of Poland.'
		),
		categories=('1500 books', 'Incunabula', 'Roman Catholic Archdiocese of Gniezno', 'National Library of Poland'),
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=14,
		stem='Jan Laski Archdiocese of Gniezno - Statuta Diocesana pro dioecesi Gnesnensi Korab coat of arms woodcut (Krakow 1513 22 MP title page, Polona BJ St. Dr. Cim. 4845)',
		description_en=(
			'1513 Kraków Renaissance title page with woodcut heraldry of Primate Archbishop Jan '
			'Łaski (1456–1531, Korab coat of arms) for "Statuta Diocesana pro dioecesi Gnesnensi"; '
			'22.4-megapixel scan from the Jagiellonian Library.'
		),
		categories=('1513 books', '16th-century books from Poland', 'Roman Catholic Archdiocese of Gniezno', 'Biblioteka Jagiellońska'),
		author_override='Archdiocese of Gniezno; Archbishop Jan Łaski (1456–1531)',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=15,
		stem='Jan Laski and Mikolaj Traba - Statuta nova inclitae provinciae Gnesnensis Saint Adalbert woodcut (Krakow Maciej Szarfenberg 1527 title page, Polona mf. B117)',
		description_en=(
			'1527 Kraków title page with full woodcut of Saint Adalbert and Archbishop Jan Łaski '
			'(printed by Maciej Szarfenberg) for "Statuta nova inclitae provinciae Gnesnensis"; '
			'National Library of Poland.'
		),
		categories=('1527 books', '16th-century books from Poland', 'Roman Catholic Archdiocese of Gniezno', 'National Library of Poland'),
		author_override='Archbishop Jan Łaski (1456–1531); Archbishop Mikołaj Trąba (1358–1422)',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=16,
		stem='Johanna Dorothea Sysang - Plan de la ville de Strigonie et de la forteresse Parcan Esztergom and Sturovo 1683 Danube map (Leipzig 1774 40 MP, Polona ZZK 1 347)',
		description_en=(
			'1774 Leipzig copperplate military plan "Plan de la ville de Strigonie et de la '
			'forteresse Parcan" (Esztergom and Párkány/Štúrovo on the Danube during the 1683 Great '
			'Turkish War campaign), engraved by Johanna Dorothea Sysang (1729–1791); 39.7-megapixel '
			'scan from the National Library of Poland.'
		),
		categories=('1774 maps', 'Old maps of Esztergom', 'National Library of Poland'),
		author_override='Engraved by Johanna Dorothea Sysang (1729–1791)',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=18,
		stem='Jean de Beaurain - Plan de la ville et du Chateau de Dachstein 1675 siege plan of Dachstein Alsace 112 MP (Paris 1782, Polona ZZK 147)',
		description_en=(
			'1782 Paris hand-colored military siege map "Plan de la ville et du Château de '
			'Dachstein: assiégés le 25 de janvier 1675" (Franco-Dutch War, Alsace) by French royal '
			'geographer Jean de Beaurain (1696–1771) and Philippe-Henri de Grimoard; 111.9-megapixel '
			'scan from the National Library of Poland.'
		),
		categories=('1782 maps', 'Maps by Jean de Beaurain', 'Old maps of Alsace', 'National Library of Poland'),
	),
	CuratedBatch89Item(
		seq=24,
		stem='Kazimierz Pulaski Casimir Pulaski - Manifest JW JM Pana Pulawskiego Marszalka Lomzynskiego Bar Confederation printed manifesto (1773 22 MP, Polona BJ St. Dr. 391358 II)',
		description_en=(
			'1773 original printed Polish manifesto of Bar Confederation commander and later '
			'American Revolutionary War general Casimir Pulaski (Kazimierz Pułaski, 1746–1779), '
			'"Manifest J.W. J.M. Pana Puławskiego Marszałka Łomżyńskiego"; 21.8-megapixel scan from '
			'the Jagiellonian Library.'
		),
		categories=('1773 books', 'Kazimierz Pułaski', 'Konfederacja Barska', 'Biblioteka Jagiellońska'),
	),
	CuratedBatch89Item(
		seq=25,
		stem='Commission of National Education Komisja Edukacji Narodowej - Obwieszczenie wzgledem napisania ksiazek elementarnych textbook competition proclamation (Warsaw 1775, Polona SD XVIII.2.512)',
		description_en=(
			'1775 Warsaw printed official proclamation of the Polish-Lithuanian Commission of '
			'National Education (Komisja Edukacji Narodowej, the world\'s first ministry of '
			'education), "Obwieszczenie od Kommissyi Edukacyi Narodowey względem napisania książek '
			'elementarnych do szkół wojewódzkich", announcing the competition for elementary school '
			'textbooks; National Library of Poland.'
		),
		categories=('1775 books', 'Komisja Edukacji Narodowej', 'National Library of Poland'),
		author_override='Commission of National Education (Komisja Edukacji Narodowej)',
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=27,
		stem='Odezwa Obywatelska Do Dam Great Sejm Polish patriotic address to women 49 MP broadside (1788, Polona BJ St. Dr. 15033 III-2)',
		description_en=(
			'1788 Great Sejm (Four-Year Sejm) Polish patriotic printed address "Odezwa Obywatelska '
			'Do Dam" calling on Polish women to support domestic goods and national reform; '
			'48.7-megapixel scan from the Jagiellonian Library.'
		),
		categories=('1788 in Poland', 'History of Poland', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=28,
		stem='Glossa na Manifest Krolewica Iego Mosci Alexandra Great Northern War Polish political tract (1704 37 MP, Polona BJ St. Dr. 21642 III)',
		description_en=(
			'1704 Great Northern War Polish printed political polemic "Glossa na Manifest Królewicza '
			'Jego Mości Aleksandra" responding to Prince Aleksander Benedykt Sobieski\'s manifesto; '
			'36.8-megapixel scan from the Jagiellonian Library.'
		),
		categories=('1704 in Poland', 'Great Northern War', 'Biblioteka Jagiellońska'),
		allow_anonymous_override=True,
	),
	CuratedBatch89Item(
		seq=29,
		stem='Giorgio Sommer - Vesuvio ferrovia funicolare Mount Vesuvius Funicular Railway lower station albumen print (Naples ca. 1880, Polona F.73768-G)',
		description_en=(
			'Ca. 1880 albumen photograph No. 6051 "Vesuvio ferrovia funicolare" by German-Italian '
			'photographer Giorgio Sommer (1834–1914, Naples), showing the newly opened Mount '
			'Vesuvius Funicular Railway lower station and incline up the volcano cone (which '
			'inspired the 1880 song "Funiculì, Funiculà"); verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Giorgio Sommer', 'Mount Vesuvius', 'National Library of Poland'),
		date_override='ca. 1880',
	),
	CuratedBatch89Item(
		seq=30,
		stem='Giorgio Sommer - Cattedrale Amalfi Amalfi Cathedral facade 54 MP albumen print (ante 1890, Polona KUL F-927)',
		description_en=(
			'Pre-1890 architectural albumen photograph No. 3644 "Cattedrale Amalfi" by Giorgio '
			'Sommer (1834–1914), showing the Arab-Norman mosaic facade and grand staircase of '
			'Amalfi Cathedral; 53.8-megapixel scan from the Catholic University of Lublin Library '
			'via Polona.pl.'
		),
		categories=('Photographs by Giorgio Sommer', 'Duomo (Amalfi)'),
	),
	CuratedBatch89Item(
		seq=31,
		stem='Giorgio Sommer - Palermo Cattedrale Palermo Cathedral 53 MP albumen print (ante 1890, Polona KUL F-920)',
		description_en=(
			'Pre-1890 architectural albumen photograph No. 1528 "Palermo. Cattedrale" by Giorgio '
			'Sommer (1834–1914), showing the south facade, dome, and forecourt of Palermo '
			'Cathedral in Sicily; 52.6-megapixel scan from the Catholic University of Lublin '
			'Library via Polona.pl.'
		),
		categories=('Photographs by Giorgio Sommer', 'Cathedral (Palermo)'),
	),
	CuratedBatch89Item(
		seq=32,
		stem='Giorgio Sommer - Vesuvio stazione superiore Mount Vesuvius Funicular upper summit station albumen print (Naples ca. 1880, Polona F.73770-G)',
		description_en=(
			'Ca. 1880 albumen photograph No. 6047 "Vesuvio stazione superiore" by Giorgio Sommer '
			'(1834–1914, Naples), showing the upper summit station of the Mount Vesuvius Funicular '
			'Railway near the crater rim; verso inspected; National Library of Poland.'
		),
		categories=('Photographs by Giorgio Sommer', 'Mount Vesuvius', 'National Library of Poland'),
		date_override='ca. 1880',
	),
	CuratedBatch89Item(
		seq=33,
		stem='Carlo Naya - Roman Sarcophagus of Countess Beatrice of Lorraine Phaedra and Hippolytus at Camposanto Monumentale Pisa 103 MP albumen print (ante 1882, Polona F.18071)',
		description_en=(
			'Pre-1882 albumen photograph by Carlo Naya (1816–1882) documenting the ancient Roman '
			'Phaedra and Hippolytus marble sarcophagus reused in 1076 for Countess Beatrice of '
			'Lorraine (mother of Matilda of Tuscany, inscribed "QUAMVIS PECCATRIX SUM DOMNA VOCATA '
			'BEATRIX... MLXXVI") in the Camposanto Monumentale of Pisa; verso inspected; '
			'102.9-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Sarcophagus of Phaedra and Hippolytus (Pisa)', 'Beatrice of Upper Lorraine', 'National Library of Poland'),
	),
	CuratedBatch89Item(
		seq=34,
		stem='Carlo Naya - Paolo Veronese Madonna and Child with Five Saints Gallerie dell Accademia Venice albumen print (ca. 1870 29 MP, Polona F.17567)',
		description_en=(
			'Ca. 1870 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Paolo '
			'Veronese\'s (1528–1588) painting "Madonna e cinque Santi" at the Gallerie '
			'dell\'Accademia in Venice; 28.6-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Paintings by Paolo Veronese', 'Gallerie dell\'Accademia (Venice)', 'National Library of Poland'),
	),
	CuratedBatch89Item(
		seq=35,
		stem='Carlo Naya - Andrea Previtali Cordegliaghi Madonna and Saints Gallerie dell Accademia Venice albumen print (ca. 1870 26 MP, Polona F.17600)',
		description_en=(
			'Ca. 1870 Venetian albumen photograph by Carlo Naya (1816–1882) documenting Renaissance '
			'painter Andrea Previtali\'s (Cordegliaghi, ca. 1480–1528) "Madonna and Saints" at the '
			'Gallerie dell\'Accademia in Venice; 25.9-megapixel scan from the National Library of Poland.'
		),
		categories=('Carlo Naya', 'Andrea Previtali', 'Gallerie dell\'Accademia (Venice)', 'National Library of Poland'),
	),
	CuratedBatch89Item(
		seq=37,
		stem='Grigory Khodorovsky after Stanislaw Moniuszko - La Fileuse Przasniczka piano etude transcription (Kiev Boleslaw Koreywo 14 May 1875 title page, Polona Mus.III.98.253)',
		description_en=(
			'14 May 1875 Kiev bilingual French-and-Russian lithographed title page (published by '
			'Bolesław Koreywo) of Ukrainian pianist-composer Grigory Khodorovsky\'s (1853–1927) '
			'piano etude transcription "La Fileuse (Пряха)" on Stanisław Moniuszko\'s "Prząśniczka"; '
			'National Library of Poland.'
		),
		categories=('Stanisław Moniuszko', 'Sheet music from Ukraine', 'National Library of Poland'),
	),
	CuratedBatch89Item(
		seq=38,
		stem='Maurycy Dietrich after Stanislaw Moniuszko - Deux chansonnettes La Fileuse and Le Poisson d or Op. 68 (Warsaw Gebethner and Wolff ca. 1880 title page, Polona Mus.III.64.039)',
		description_en=(
			'Ca. 1880 Warsaw title page (Gebethner & Wolff) of Maurycy Dietrich\'s (1816–1887) '
			'piano transcriptions Op. 68 of two songs by Stanisław Moniuszko ("La Fileuse / '
			'Prząśniczka" and "Le Poisson d\'or / Złota rybka"); National Library of Poland.'
		),
		categories=('Stanisław Moniuszko', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch89Item(
		seq=41,
		stem='Adolf Rzepko after Stanislaw Moniuszko - Fleurs melodiques Op. 15 No. 8 La fileuse piano four-hands (Warsaw Gebethner and Wolff ca. 1890 title page, Polona Mus.III.152.830)',
		description_en=(
			'Ca. 1890 Warsaw ornamental floral lithographed title page (Gebethner & Wolff) of '
			'Adolf Rzepko\'s (1825–1892, pseudonym R. Adolf) "Fleurs mélodiques" Op. 15 No. 8 '
			'("La fileuse" of Stanisław Moniuszko) for piano four hands; 30.4-megapixel scan from '
			'the National Library of Poland.'
		),
		categories=('Adolf Rzepko', 'Stanisław Moniuszko', 'Sheet music from Poland', 'National Library of Poland'),
	),
	CuratedBatch89Item(
		seq=42,
		stem='Maurycy Dietrich after Stanislaw Moniuszko - Le chateau mysterieux Straszny Dwor opera transcription Op. 51 (Warsaw Gebethner and Wolff 1889 title page, Polona Mus.III.63.133)',
		description_en=(
			'1889 Warsaw title page (Gebethner & Wolff) of Maurycy Dietrich\'s (1816–1887) piano '
			'transcriptions Op. 51 ("Duettino et Mélodie du quatuor") from Stanisław Moniuszko\'s '
			'opera "Straszny dwór" ("Le château mystérieux", The Haunted Manor); National Library '
			'of Poland.'
		),
		categories=('Straszny dwór', 'Stanisław Moniuszko', 'Sheet music from Poland', 'National Library of Poland'),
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
	'''Download full-resolution Polona Batch 89 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH89_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH89_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH89_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH89_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 89,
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
			f'UPLOADED [{order:02d}/{len(BATCH89_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 89,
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
		print(f'BATCH 89 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

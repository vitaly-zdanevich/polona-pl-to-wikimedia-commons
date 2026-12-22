'''Download full-resolution IIIF scans and upload Polona.pl Batch 19 (13 ultra-high-resolution 18th-19th-c. European city plans of Berlin, Kyiv, London, Rome, and the Netherlands up to 411 MP + 11 classical composer editions by Brahms, Haydn, Chopin, Schumann, Tchaikovsky, Verdi, and Wagner + 3 Italian/Greek views) to Wikimedia Commons.

Saves deterministic upload receipts to `batch19_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch19_opera_cities/meta.json')
FULL_DIR = Path('downloads/batch19_full')
RECEIPTS_PATH = Path('batch19_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Oesfeld, Carl Ludwig von (1741-1804)': 1804,
	'Laurie, Richard Holmes (fl. 1822-1858)': 1858,
	'Brahms, Johannes (1833-1897)': 1897,
	'Haydn, Joseph (1732-1809). Kompozytor': 1809,
	'Chopin, Fryderyk (1810-1849). Kompozytor': 1849,
	'Schumann, Robert (1810-1856) Kompozytor': 1856,
	'Czajkowski, Piotr (1840-1893)': 1893,
	'Prudent, Emile (1817-1863)': 1863,
	'Verdi, Giuseppe (1813-1901)': 1901,
	'Wilhelmj, August (1845-1908)': 1908,
	'Corsi, Francesco S. Rytownik': 1890,
	'Stachowicz, Michał (1768-1825)': 1825,
}


@dataclass(frozen=True)
class CuratedBatch19Item:
	'''Curated upload specification for one Polona Batch 19 city plan, classical score, or view scan.'''

	seq: int  # 1-based seq in downloads/batch19_opera_cities/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH19_ITEMS: tuple[CuratedBatch19Item, ...] = (
	CuratedBatch19Item(
		seq=4,
		stem='Carte du Royaume des Pays-Bas (Post roads from Paris to Holland and Amsterdam), Audin 1829 map (Polona ZZK 3 593)',
		description_en=(
			'Nineteenth-century French post-road map of the United Kingdom of the Netherlands ("Carte du Royaume des '
			'Pays-Bas: comprenant les routes de poste et relais depuis Paris jusqu\'aux frontières Septentrionales de '
			'la Hollande"), published in Paris by Audin in 1829.'
		),
		categories=('19th-century maps of the Netherlands',),
		author_override='Published by Audin (Paris)',
		date_override='1829',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=5,
		stem='Die Konigl. Residenz Berlin (after Schmettau, with architectural prospects), ca. 1773 ultra-high-resolution map (Polona ZZK 481)',
		description_en=(
			'Monumental 411-megapixel (20,989×19,590 px) 18th-century engraved plan of Royal Berlin after Samuel von '
			'Schmettau ("Die Königl. Residenz Berlin... bis Ao. 1773 verändert, verbessert, und mit den Prospecten '
			'der vornehmsten Gebäuden ausgezieret"), featuring panoramic elevations of Berlin\'s principal buildings, '
			'published circa 1773.'
		),
		categories=('18th-century maps of Berlin',),
		author_override='After Samuel von Schmettau (1684–1751)',
		date_override='circa 1773',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=6,
		stem='Carl Ludwig von Oesfeld - Gegend bey Berlin und Potsdam, 1778 engraved regional map (Polona ZZK 6 191)',
		description_en=(
			'Eighteenth-century topographic map of the environs of Berlin and Potsdam ("Gegend bey Berlin und Potsdam") '
			'by Prussian cartographer Carl Ludwig von Oesfeld (1741–1804), published in Berlin in 1778.'
		),
		categories=('18th-century maps of Berlin', 'Carl Ludwig von Oesfeld'),
		author_override='Carl Ludwig von Oesfeld (1741–1804)',
		date_override='1778',
	),
	CuratedBatch19Item(
		seq=7,
		stem='Neuester Plan von Berlin (with architectural border vignettes), Gebruder Rocca 1840 map (Polona ZZK 12 717)',
		description_en=(
			'Ultra-high-resolution (213 MP) 1840 city plan of Berlin ("Neuester Plan von Berlin") framed by engraved '
			'vignettes of major landmarks including the Brandenburg Gate and Royal Palace, published by Gebrüder Rocca '
			'in Berlin and Göttingen.'
		),
		categories=('19th-century maps of Berlin',),
		author_override='Verlag von Gebrüder Rocca (Berlin and Göttingen)',
		date_override='1840',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=8,
		stem='Grundriss von Berlin mit nachster Umgegend, Dietrich Reimer 1850 hand-colored map (Polona ZZK 482)',
		description_en=(
			'Ultra-high-resolution (223 MP) hand-colored mid-19th-century city plan of Berlin and its immediate '
			'surroundings ("Grundriss von Berlin mit nächster Umgegend"), published in Berlin by Dietrich Reimer in 1850.'
		),
		categories=('19th-century maps of Berlin',),
		author_override='Published by Dietrich Reimer (Berlin)',
		date_override='1850',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=9,
		stem='Franz Johann Joseph von Reilly - Kyiv Voivodeship (Woiwodschaft Kiow, Upper Polish Ukraine), Vienna 1789 map (Polona ZZK 3 429)',
		description_en=(
			'Eighteenth-century hand-colored copperplate map of the Kyiv Voivodeship of the Polish-Lithuanian '
			'Commonwealth ("Der königlichen Republik Polen Woiwodschaft Kiow das ist die obere Polnische Ukraine"), '
			'published in Vienna by Franz Johann Joseph von Reilly in 1789.'
		),
		categories=('18th-century maps of Ukraine',),
		author_override='Franz Johann Joseph von Reilly (1766–1820)',
		date_override='1789',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=10,
		stem='Plan of the City of Kyiv (Plan goroda Kieva), St. Petersburg 1846 ultra-high-resolution archival city map (Polona ZZK 13 287)',
		description_en=(
			'Monumental 312-megapixel (24,377×12,802 px) mid-19th-century city plan of Kyiv along the Dnieper River '
			'(Russian: Планъ города Кіева), published in Saint Petersburg in 1846.'
		),
		categories=('Old maps of Kyiv',),
		author_override='Unknown 19th-century cartographer (Saint Petersburg)',
		date_override='1846',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=14,
		stem='Richard Holmes Laurie - Plan of London, Westminster, and Southwark, 1823 hand-colored map (Polona ZZK 3 556)',
		description_en=(
			'Ultra-high-resolution (174 MP) hand-colored Regency-era street map "Laurie\'s plan of London, Westminster, '
			'Southwark, &c. 1824", published in London by Richard Holmes Laurie in 1823.'
		),
		categories=('19th-century maps of London',),
		author_override='Richard Holmes Laurie (1777–1858)',
		date_override='1823',
	),
	CuratedBatch19Item(
		seq=15,
		stem='London at One View - A New Map (with border monument vignettes), G. Biggs ca. 1842 map (Polona ZZK 13 208)',
		description_en=(
			'Monumental 292-megapixel (21,857×13,349 px) hand-colored early Victorian map titled "London at One View: '
			'a new map", bordered by finely engraved vignettes of London landmarks, published in London by G. Biggs circa 1842.'
		),
		categories=('19th-century maps of London',),
		author_override='Published by G. Biggs (London)',
		date_override='circa 1842',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=16,
		stem='George Frederick Cruchley - Cab Fare Map of London, ca. 1858 hand-colored street plan (Polona ZZK 18 499)',
		description_en=(
			'Ultra-high-resolution (166 MP) Victorian street and Hackney carriage fare map ("Cab Fare Map of London"), '
			'published in London by George Frederick Cruchley circa 1858.'
		),
		categories=('19th-century maps of London',),
		author_override='George Frederick Cruchley (1796–1880)',
		date_override='circa 1858',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=18,
		stem='Pianta delle vestigia di Roma Antica (Plan of Ancient Rome after Antonio de Romanis), Rome 1826 map (Polona ZZK 3 173)',
		description_en=(
			'Monumental 315-megapixel (20,427×15,418 px) archaeological map of Ancient Rome ("Pianta delle vestigia '
			'di Roma Antica") based on the research of architect Antonio de Romanis, published in Rome by Venanzio '
			'Monaldini in 1826.'
		),
		categories=('Old maps of ancient Rome', '19th-century maps of Rome'),
		author_override='After Antonio de Romanis; published by Venanzio Monaldini (Rome)',
		date_override='1826',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=19,
		stem='Pianta della citta di Roma nell anno MDCCCXXX (Plan of Rome in 1830), Cotta 1833 ultra-high-resolution map (Polona ZZK 28 623)',
		description_en=(
			'Monumental 395-megapixel (22,676×17,407 px) engraved city plan of Rome ("Pianta della città di Roma nell\'anno '
			'MDCCCXXX"), published in Stuttgart by J. G. Cotta\'sche Buchhandlung in 1833.'
		),
		categories=('19th-century maps of Rome',),
		author_override='J. G. Cotta\'sche Buchhandlung (Stuttgart)',
		date_override='1833',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=20,
		stem='Pianta topografica della citta di Roma dell anno 1836 (with monument floor plans), Niccola de Antoni 1836 map (Polona ZZK 2 159)',
		description_en=(
			'Monumental 313-megapixel (20,049×15,588 px) engraved topographic plan of Rome ("Pianta topografica della '
			'città di Roma dell\'anno 1836") surrounded by architectural plans of the Colosseum, Pantheon, St. Peter\'s '
			'Basilica, and imperial forums, published in Rome by Niccola de Antoni in 1836.'
		),
		categories=('19th-century maps of Rome',),
		author_override='Published by Niccola de Antoni (Rome)',
		date_override='1836',
		allow_anonymous_override=True,
	),
	CuratedBatch19Item(
		seq=21,
		stem='Johannes Brahms - Volks-Kinderlieder (dedicated to the children of Robert and Clara Schumann), Leipzig ca. 1875 title page (Polona Mus.III.144.674)',
		description_en=(
			'Ornamental lithographed title page of Johannes Brahms\'s "Volks-Kinderlieder" (WoO 31, including No. 4 '
			'"Sandmännchen"), famously dedicated to the children of Robert and Clara Schumann, published in Leipzig '
			'by J. Rieter-Biedermann circa 1875.'
		),
		categories=('Sheet music of Johannes Brahms', 'Title pages'),
		author_override='Johannes Brahms (1833–1897)',
		date_override='circa 1875',
	),
	CuratedBatch19Item(
		seq=23,
		stem='Johannes Brahms - Piano Trio in B major Op. 8 (revised version), Berlin N. Simrock 1891 first edition title page (Polona Mus.III.163.302)',
		description_en=(
			'Lifetime first-edition title page of Johannes Brahms\'s revised Piano Trio No. 1 in B major, Op. 8 '
			'("Trio (H dur) für Pianoforte, Violine und Violoncell"), published in Berlin by N. Simrock in 1891.'
		),
		categories=('Sheet music of Johannes Brahms', 'Title pages'),
		author_override='Johannes Brahms (1833–1897)',
		date_override='1891',
	),
	CuratedBatch19Item(
		seq=24,
		stem='Johannes Brahms - Drei Intermezzi Op. 117, Berlin N. Simrock 1894 early edition title page (Polona Mus.III.118.855)',
		description_en=(
			'Lifetime edition title page of Johannes Brahms\'s "Drei Intermezzi", Op. 117, published in Berlin by '
			'N. Simrock in 1894.'
		),
		categories=('Sheet music of Johannes Brahms', 'Title pages'),
		author_override='Johannes Brahms (1833–1897)',
		date_override='1894',
	),
	CuratedBatch19Item(
		seq=28,
		stem='Joseph Haydn - Complete String Quartets (Vollstandige Sammlung der Quartette), Dresden 1860 title page (Polona Mus.III.162.284-1-3 Cim.)',
		description_en=(
			'Decorative 19th-century title page of Joseph Haydn\'s Complete String Quartets ("Vollständige Sammlung der '
			'Quartette für zwei Violinen, Viola und Violoncello", edited by Karol Lipiński), published in Dresden by '
			'Bernhard Friedel in 1860.'
		),
		categories=('Sheet music of Joseph Haydn', 'Title pages'),
		author_override='Joseph Haydn (1732–1809)',
		date_override='1860',
	),
	CuratedBatch19Item(
		seq=34,
		stem='Frederic Chopin - Ballade No. 2 Op. 38 dedicated to Robert Schumann, Leipzig Breitkopf and Hartel ca. 1840-1843 first German edition (Polona Mus.III.127.501 Cim.)',
		description_en=(
			'Lifetime first German edition title page of Frédéric Chopin\'s Ballade No. 2 in F major, Op. 38, '
			'dedicated to Robert Schumann ("Ballade pour le piano, dédiée à Monsieur Robert Schumann, Oeuvr. 38"), '
			'published in Leipzig by Breitkopf & Härtel in 1840–1843.'
		),
		categories=('Sheet music of Frédéric Chopin', 'Title pages'),
		author_override='Frédéric Chopin (1810–1849)',
		date_override='1840–1843',
	),
	CuratedBatch19Item(
		seq=35,
		stem='Robert Schumann - Impromptus on a Theme by Clara Wieck Op. 5, Leipzig Friedrich Hofmeister 1861 edition title page (Polona Mus.III.97.307)',
		description_en=(
			'Engraved title page of Robert Schumann\'s "Impromptus über ein Thema von Clara Wieck", Op. 5, published '
			'in Leipzig by Friedrich Hofmeister in 1861.'
		),
		categories=('Sheet music of Robert Schumann', 'Title pages'),
		author_override='Robert Schumann (1810–1856)',
		date_override='1861',
	),
	CuratedBatch19Item(
		seq=38,
		stem='Pyotr Ilyich Tchaikovsky - The Queen of Spades (Pikovaja dama - La Dame de Pique), Moscow P. Jurgenson ca. 1890 lifetime edition (Polona Mus.III.101.928)',
		description_en=(
			'First score page of a lifetime Russian edition of Pyotr Ilyich Tchaikovsky\'s opera "The Queen of Spades" '
			'(Russian: Пиковая дама, French: La Dame de Pique), published in Moscow by P. Jurgenson circa 1890.'
		),
		categories=('Sheet music of Pyotr Ilyich Tchaikovsky',),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893)',
		date_override='circa 1890',
	),
	CuratedBatch19Item(
		seq=39,
		stem='Pyotr Ilyich Tchaikovsky - Romance for Piano Op. 5, Leipzig D. Rahter ca. 1890 chromolithograph cover (Polona Mus.III.151.323)',
		description_en=(
			'Art Nouveau gilded and polychrome lithographed title page of Pyotr Ilyich Tchaikovsky\'s "Romance pour '
			'piano, Op. 5" (dedicated to Désirée Artôt), published in Leipzig by D. Rahter circa 1890.'
		),
		categories=('Sheet music of Pyotr Ilyich Tchaikovsky', 'Title pages'),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893)',
		date_override='circa 1890',
	),
	CuratedBatch19Item(
		seq=41,
		stem='Pyotr Ilyich Tchaikovsky - Eugene Onegin (Mazurka Act II), Paris L Illustration 1895 illustrated score (Polona Mus.III.100.109)',
		description_en=(
			'Illustrated Parisian musical supplement from "L\'Illustration" (1895) printing the Act II Mazurka from '
			'Pyotr Ilyich Tchaikovsky\'s opera "Eugene Onegin", headed by engraved portraits of Tchaikovsky and '
			'Édouard Lalo.'
		),
		categories=('Sheet music of Pyotr Ilyich Tchaikovsky', 'Eugene Onegin'),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893)',
		date_override='1895',
	),
	CuratedBatch19Item(
		seq=44,
		stem='Emile Prudent after Giuseppe Verdi - Miserere du Trovatore Op. 55, Mainz B. Schott ca. 1860 title page (Polona Mus.III.78.729 Cim.)',
		description_en=(
			'Engraved title page of Émile Prudent\'s concert paraphrase "Miserere du Trovatore de Verdi pour piano, '
			'Op. 55" after Giuseppe Verdi\'s opera "Il trovatore", published in Mainz by B. Schott\'s Söhne circa 1860.'
		),
		categories=('Sheet music of Giuseppe Verdi', 'Il trovatore', 'Title pages'),
		author_override='Émile Prudent (1817–1863) after Giuseppe Verdi (1813–1901)',
		date_override='circa 1860',
	),
	CuratedBatch19Item(
		seq=45,
		stem='Giuseppe Verdi (Oberto aria) and Anton Rubinstein (Ondina Op. 1), Warsaw Echo Muzyczne 1889 illustrated cover (Polona Mus.III.85.671)',
		description_en=(
			'Illustrated musical supplement cover published in Warsaw by "Echo Muzyczne, Teatralne i Artystyczne" '
			'(printed by S. Orgelbrand, October 1889) featuring an aria from Giuseppe Verdi\'s first opera "Oberto, '
			'Conte di San Bonifacio" and Anton Rubinstein\'s "Ondina" Op. 1, with portraits of both composers.'
		),
		categories=('Sheet music of Giuseppe Verdi', 'Anton Rubinstein', 'Title pages'),
		author_override='Giuseppe Verdi (1813–1901); Anton Rubinstein (1829–1894)',
		date_override='1889-10-26',
	),
	CuratedBatch19Item(
		seq=49,
		stem='Richard Wagner arr. August Wilhelmj - Albumblatt Romanze for Violin, Leipzig C. F. W. Siegel ca. 1890 title page (Polona Mus.III.147.000)',
		description_en=(
			'Ornamental lithographed title page of Richard Wagner\'s "Albumblatt" (WWV 94) arranged as a Romance for '
			'violin with orchestra or piano by August Wilhelmj (1845–1908), published in Leipzig by C. F. W. Siegel '
			'circa 1890.'
		),
		categories=('Sheet music of Richard Wagner', 'August Wilhelmj', 'Title pages'),
		author_override='Richard Wagner (1813–1883); arranged by August Wilhelmj (1845–1908)',
		date_override='circa 1890',
	),
	CuratedBatch19Item(
		seq=52,
		stem='Francesco S. Corsi - Panoramic view of Florence (Vue generale de Florence), pre-1850 hand-colored aquatint (Polona G.8821-I)',
		description_en=(
			'Hand-colored panoramic print of Florence seen across the Arno valley ("Vue générale de Florence", showing '
			'Florence Cathedral, Palazzo Vecchio, and Ponte Vecchio), engraved by Francesco S. Corsi and published '
			'in Florence by Natale Volpi before 1850.'
		),
		categories=('Florence in art',),
		use_artwork_template=True,
		author_override='Francesco S. Corsi (19th-century engraver)',
		date_override='before 1850',
	),
	CuratedBatch19Item(
		seq=55,
		stem='Michal Stachowicz - View of Nafplio in the Peloponnese (Napoli czyli Anaplia miasto greckie w Morei), ca. 1800-1803 drawing (Polona BJ Graf. I.R. 1193)',
		description_en=(
			'Monochrome landscape wash drawing by Polish artist Michał Stachowicz (1768–1825) depicting the fortified '
			'Greek port city of Nafplio (Napoli di Romania / Anaplia) in the Morea (Peloponnese), circa 1800–1803 '
			'(Jagiellonian Library collection).'
		),
		categories=('Michał Stachowicz', 'Greece in art'),
		use_artwork_template=True,
		author_override='Michał Stachowicz (1768–1825)',
		date_override='1800–1803',
	),
	CuratedBatch19Item(
		seq=56,
		stem='View of Lake Avernus, Lake Lucrinus, and Baiae near Naples (Pozzuolo, Cuma e Baja), Rome pre-1830 engraving (Polona A.2055-G.XIX-II-40)',
		description_en=(
			'Early 19th-century Italian landscape engraving of Lake Avernus, Lake Lucrinus, and the Bay of Baiae '
			'in the Phlegraean Fields near Naples ("Raccolta degli antichi monumenti esistenti fra Pozzuolo, Cuma e '
			'Baja"), published in Rome by Agapito Franzetti before 1830.'
		),
		categories=('Campi Flegrei',),
		use_artwork_template=True,
		author_override='Published by Agapito Franzetti (Rome)',
		date_override='before 1830',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 19 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 19 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 19 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH19_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH19_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH19_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=480)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH19_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 19,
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
			f'UPLOADED [{order:02d}/{len(BATCH19_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 19,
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
		print(f'BATCH 19 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

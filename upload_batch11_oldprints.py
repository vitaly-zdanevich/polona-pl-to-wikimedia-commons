'''Download full-resolution IIIF scans and upload Polona.pl Batch 11 (16 historic 1673-1797 Belarusian printing-house title pages + 4 verified archival visuals) to Wikimedia Commons.

Saves deterministic upload receipts to `batch11_receipts.json` and skips any item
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
OLDPRINTS_META = Path('downloads/batch11_oldprints/raw_selected.json')
VISUALS_META = Path('downloads/batch11_visuals/meta.json')
FULL_DIR = Path('downloads/batch11_full')
RECEIPTS_PATH = Path('batch11_receipts.json')

EXPLICIT_DEATH_YEARS: dict[str, int] = {
	'Stanisław August Poniatowski (król Polski ; 1732-1798)': 1798,
	'Morsztyn, Zbigniew (ca 1628-1689)': 1689,
	'Fredro, Andrzej Maksymilian (ok. 1620-1679)': 1679,
	'Rycaut, Paul (1628-1700)': 1700,
}


@dataclass(frozen=True)
class CuratedBatch11Item:
	'''Curated upload specification for one Polona Batch 11 old print or archival visual.'''

	source: str  # 'oldprints' (1-based idx) or 'visuals' (seq)
	idx: int
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False
	is_polish_photo_no_notice: bool = False
	use_artwork_template: bool = False


BATCH11_ITEMS: tuple[CuratedBatch11Item, ...] = (
	CuratedBatch11Item(
		source='oldprints',
		idx=2,
		stem='King Stanislaw August Poniatowski - Speech to the Grodno Sejm (Traduction du Discours du Roy a la Diete de Grodno), Hrodna 1793 (Polona BJ St. Dr. 589423 III-19)',
		description_en='1793 printed French translation "Traduction du Discours du Roy à la Diète de Grodno" of King Stanisław August Poniatowski\'s speech at the Grodno Sejm, printed in Hrodna (Grodno, Belarus), 1793.',
		description_be='Друкаваны французскі пераклад прамовы караля Станіслава Аўгуста Панятоўскага на Гродзенскім сойме 1793 года («Traduction du Discours du Roy à la Diète de Grodno»), Гродна, 1793 год.',
		categories=('Hrodna', 'Printing in Belarus', 'Title pages', '18th-century books', '1793 in Belarus', '1793 in Poland', 'Grand Duchy of Lithuania'),
		author_override='Stanisław August Poniatowski (1732–1798)',
		date_override='1793',
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=4,
		stem='Acte de Demarcation des Limites entre l Empire de Russie et le Royaume de Prusse, Hrodna Royal Printing House 1796 (Polona BJ St. Dr. 392492 III)',
		description_en='1796 bilingual French-Russian official imprint "Acte de Démarcation des Limites entre l\'Empire de Toutes les Russies et le Royaume de Prusse", printed at the Royal Printing House in Hrodna (Grodno, Belarus), 1796.',
		description_be='Двухмоўнае французска-рускае выданне «Acte de Démarcation des Limites...», надрукаванае ў Гродзенскай каралеўскай друкарні ў 1796 годзе.',
		categories=('Hrodna', 'Printing in Belarus', 'Title pages', '18th-century books', '1796 in Belarus', 'History of Belarus'),
		author_override='Royal Printing House in Hrodna (Drukarnia Jego Królewskiej Mości w Grodnie)',
		date_override='1796',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=5,
		stem='Kalendarz polocki na rok 1797, title page printed by Jesuit College Printing House in Polotsk (Polona SD XVIII.1.5)',
		description_en='1797 title page of "Kalendarz połocki na rok 1797" with engraved emblem, printed at the Jesuit College Printing House (Drukarnia Collegium Societatis Jesu) in Polotsk (Połack, Belarus), 1797.',
		description_be='Тытульная старонка выдання «Kalendarz połocki na rok 1797» («Полацкі каляндар на 1797 год»), надрукаванага ў друкарні Полацкага езуіцкага калегіума, Полацк, 1797 год.',
		categories=('Polotsk', 'Printing in Belarus', 'Society of Jesus in Belarus', 'Title pages', '18th-century books', 'History of Belarus'),
		author_override='Jesuit College Printing House in Polotsk (Drukarnia Collegium Societatis Jesu w Połocku)',
		date_override='1797',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=6,
		stem='Jan Damascen Trydenski - Funeral sermon for Adam Hrebnicki, Polotsk Jesuit Printing House 1797 (Polona SD XVIII.2.483)',
		description_en='1797 title page of Jan Damascen Trydeński\'s funeral sermon for Adam Hrebnicki, printed at the Jesuit Printing House in Polotsk (Połack, Belarus), 1797.',
		description_be='Тытульная старонка казання Яна Дамасцэна Трыдэнскага на пахаванні Адама Грабніцкага, надрукаванага ў Полацкай езуіцкай друкарні ў 1797 годзе.',
		categories=('Polotsk', 'Printing in Belarus', 'Society of Jesus in Belarus', 'Title pages', '18th-century books'),
		author_override='Jan Damascen Trydeński (18th century)',
		date_override='1797',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=7,
		stem='Krotkie zebranie odpustow dla Kosciola Bozego Ciala w Nieswiezu, Niasviz Ducal Jesuit Printing House 1761 (Polona SD XVIII.1.6292)',
		description_en='1761 title page of "Krótkie zebranie odpustów, przywilejów i łask" for Corpus Christi Church in Niasviž, printed at the Ducal Jesuit Printing House in Niasviž (Nieśwież, Belarus), 1761.',
		description_be='Тытульная старонка выдання «Krótkie zebranie odpustów...» для касцёла Божага Цела ў Нясвіжы, надрукаванага ў Нясвіжскай княжацкай друкарні езуіцкага калегіума, 1761 год.',
		categories=('Niasviž', 'Printing in Belarus', 'Society of Jesus in Belarus', 'Title pages', '18th-century books', 'Grand Duchy of Lithuania'),
		author_override='Ducal Jesuit Printing House in Niasviž (Drukarnia Xiążęca Collegii Soc. Jesu w Nieświeżu)',
		date_override='1761',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=8,
		stem='Jan Hercyk - Brevis theoria motus corporum projectorum, Niasviz Radziwill Printing House 1766 (Polona SD XVIII.2.50)',
		description_en='1766 title page of the Latin physics treatise "Brevis theoria motus corporum projectorum in medio non resistente" presided over by Jan Hercyk S.J., printed at the Radziwiłł Printing House of the Jesuit College in Niasviž (Nieśwież, Belarus), 1766.',
		description_be='Тытульная старонка лацінамоўнага трактата па фізіцы «Brevis theoria motus corporum projectorum» пад кіраўніцтвам Яна Герцыка, надрукаванага ў Нясвіжскай друкарні Радзівілаў пры езуіцкім калегіуме ў 1766 годзе.',
		categories=('Niasviž', 'Printing in Belarus', 'Society of Jesus in Belarus', 'House of Radziwiłł', 'Title pages', '18th-century books', 'Grand Duchy of Lithuania'),
		author_override='Jan Hercyk S.J. (18th century)',
		date_override='1766',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=9,
		stem='Kazania y Mowy pod czas pogrzebu Jerzego Radziwilla, Niasviz Radziwill Printing House 1758 (Polona SD XVIII.3.691 I)',
		description_en='1758 title page of "Kazania y Mowy pod czas pogrzebu ś.p. Jerzego Radziwiłła", printed at the Radziwiłł Jesuit Printing House in Niasviž (Nieśwież, Belarus), 1758.',
		description_be='Тытульная старонка зборніка прамоў і казанняў на пахаванні Юрыя Радзівіла, надрукаванага ў Нясвіжскай друкарні Радзівілаў у 1758 годзе.',
		categories=('Niasviž', 'House of Radziwiłł', 'Printing in Belarus', 'Title pages', '18th-century books', 'Grand Duchy of Lithuania'),
		author_override='Radziwiłł Printing House in Niasviž (Drukarnia Radziwiłłowska w Nieświeżu)',
		date_override='1758',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=10,
		stem='In nuptiarum solenniis Stanislai Brzostowski et Theophilae Radziwill, Niasviz 1761 (Polona SD XVIII.2.496)',
		description_en='1761 Latin epithalamium title page celebrating the wedding of Stanisław Brzostowski and Teofila Radziwiłł, printed in Niasviž (Nieśwież, Belarus), 1761.',
		description_be='Тытульная старонка лацінамоўнага віншавальнага выдання на шлюб Станіслава Бжастоўскага і Тэафілі Радзівіл, Нясвіж, 1761 год.',
		categories=('Niasviž', 'House of Radziwiłł', 'Printing in Belarus', 'Title pages', '18th-century books', 'Grand Duchy of Lithuania'),
		author_override='Jesuit Printing House in Niasviž',
		date_override='1761',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=11,
		stem='Strata niepowetowana - Sluck Printing House (Bazylij Lazarowicz), 1677 title page (Polona SD XVII.4.224 adl.)',
		description_en='1677 title page of "Strata niepowetowana...", printed by Bazylij Łazarowicz at the Słuck Printing House (Drukarnia Słucka, Słuck, Grand Duchy of Lithuania / Belarus), 1677.',
		description_be='Тытульная старонка выдання «Strata niepowetowana...», надрукаванага Базылём Лазаровічам у Слуцкай друкарні ў 1677 годзе.',
		categories=('Sluck', 'Printing in Belarus', 'Title pages', '17th-century books', 'Grand Duchy of Lithuania'),
		author_override='Bazylij Łazarowicz (printer, Słuck Printing House)',
		date_override='1677',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=12,
		stem='Zbigniew Morsztyn - Slawna victoria nad Turkami (Battle of Khotyn), Sluck Radziwill Printing House 1673 (Polona SD XVII.3.17285)',
		description_en='1673 first-edition title page of Zbigniew Morsztyn\'s "Sławna victoria nad Turkami od woysk koronnych y Wielkiego Xięstwa Litewskiego pod Chocimem otrzymana", printed at the Radziwiłł Printing House in Słuck (Belarus), 1673.',
		description_be='Тытульная старонка першага выдання паэмы Збігнева Морштына пра Хоцінскую бітву («Sławna victoria nad Turkami...»), Слуцкая друкарня Радзівілаў, 1673 год.',
		categories=('Sluck', 'Printing in Belarus', 'Title pages', '17th-century books', 'Grand Duchy of Lithuania'),
		author_override='Zbigniew Morsztyn (ca. 1628–1689)',
		date_override='1673',
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=13,
		stem='Andrzej Maksymilian Fredro - Potrzebne consideratie okolo porzadku woiennego, Sluck Radziwill Printing House 1675 (Polona SD XVII.3.2062)',
		description_en='1675 title page of Andrzej Maksymilian Fredro\'s military treatise "Potrzebne consideratie około porządku woiennego", printed at the Radziwiłł Printing House in Słuck (Belarus), 1675.',
		description_be='Тытульная старонка ваеннага трактата Андрэя Максіміліяна Фрэдры «Potrzebne consideratie około porządku woiennego», надрукаванага ў Слуцкай друкарні Радзівілаў у 1675 годзе.',
		categories=('Sluck', 'Printing in Belarus', 'Title pages', '17th-century books', 'Grand Duchy of Lithuania'),
		author_override='Andrzej Maksymilian Fredro (ca. 1620–1679)',
		date_override='1675',
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=14,
		stem='Paul Rycaut - Monarchia turecka, Sluck Radziwill Printing House 1678 title page (Polona SD XVII.4.2359)',
		description_en='1678 title page of the first Polish edition of Paul Rycaut\'s "Monarchia turecka" (The Present State of the Ottoman Empire), printed at the Radziwiłł Printing House in Słuck (Belarus), 1678.',
		description_be='Тытульная старонка выдання працы Пола Рыко «Monarchia turecka» («Турэцкая манархія»), надрукаванага ў Слуцкай друкарні Радзівілаў у 1678 годзе.',
		categories=('Sluck', 'Printing in Belarus', 'Title pages', '17th-century books', 'Grand Duchy of Lithuania'),
		author_override='Paul Rycaut (1628–1700)',
		date_override='1678',
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=15,
		stem='Jesuit College in Mahiliou - Serenissimis Imperatoriis principibus, Mahiliou Episcopal Printing House 1781 (Polona BJ St. Dr. 3894 II)',
		description_en='1781 Latin panegyric title page printed by the Jesuit College in Mahilioŭ at the Episcopal Printing House in Mahilioŭ (Mohylew / Mogilev, Belarus), 1781.',
		description_be='Тытульная старонка лацінамоўнага выдання Магілёўскага езуіцкага калегіума, надрукаванага ў Магілёўскай біскупскай друкарні ў 1781 годзе.',
		categories=('Mogilev', 'Printing in Belarus', 'Society of Jesus in Belarus', 'Title pages', '18th-century books'),
		author_override='Jesuit College in Mahilioŭ (Kolegium Jezuickie w Mohylewie)',
		date_override='1781',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=16,
		stem='Powitanie arcybiskupa Stanislawa Bohusza Siestrzencewicza, Mahiliou 1784 title page (Polona SD XVIII.2.524 adl.)',
		description_en='1784 title page of "Powitanie Jaśnie Wielmożnego Jmci Xiędza Stanisława Bohusza Siestrzeńcewicza, Arcybiskupa Mohilewskiego", printed in Mahilioŭ (Mohylew / Mogilev, Belarus), 1784.',
		description_be='Тытульная старонка выдання «Powitanie... Stanisława Bohusza Siestrzeńcewicza» ў гонар магілёўскага арцыбіскупа Станіслава Богуша-Сестранцэвіча, Магілёў, 1784 год.',
		categories=('Mogilev', 'Stanisław Bohusz Siestrzeńcewicz', 'Printing in Belarus', 'Title pages', '18th-century books'),
		author_override='Anonymous (Mahilioŭ, 1784)',
		date_override='1784',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=19,
		stem='Professya zakonna panienska bazylianska, Suprasl Basilian Printing House 1718 title page (Polona mf. 94718)',
		description_en='1718 title page of "Professya zakonna panieńska bazyliańska", printed at the Basilian Monastery Printing House in Supraśl (Grand Duchy of Lithuania / Podlachia), 12 August 1718.',
		description_be='Тытульная старонка выдання «Professya zakonna panieńska bazyliańska», надрукаванага ў Супрасльскай друкарні базыльянаў 12 жніўня 1718 года.',
		categories=('Supraśl', 'Printing in Belarus', 'Title pages', '18th-century books', 'Grand Duchy of Lithuania'),
		author_override='Basilian Monastery Printing House in Supraśl (Drukarnia Bazylianów w Supraślu)',
		date_override='1718-08-12',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='oldprints',
		idx=20,
		stem='Jan Krzysztof Lewek - List pewnego statysty dedicated to Michal Antoni Radziwill, Suprasl Basilian Printing House 1728 (Polona SD XVIII.2.254)',
		description_en='1728 title page of Jan Krzysztof Lewek\'s "List pewnego statysty" dedicated to Prince Michał Antoni Radziwiłł, printed at the Basilian Monastery Printing House in Supraśl, 1728.',
		description_be='Тытульная старонка твора Яна Крыштафа Леўка «List pewnego statysty», прысвечанага князю Міхалу Антонію Радзівілу, Супрасльская друкарня базыльянаў, 1728 год.',
		categories=('Supraśl', 'House of Radziwiłł', 'Printing in Belarus', 'Title pages', '18th-century books', 'Grand Duchy of Lithuania'),
		author_override='Jan Krzysztof Lewek (18th century)',
		date_override='1728',
		allow_anonymous_override=True,
	),
	CuratedBatch11Item(
		source='visuals',
		idx=32,
		stem='Rear facade of Niasviz Radziwill Castle, ca. 1925 archival photograph (Polona F.22484-I)',
		description_en='Ca. 1925 archival silver-gelatin photograph showing the rear elevation of Niasviž Radziwiłł Castle (Minsk Region, Belarus).',
		description_be='Архіўная фатаграфія тыльнага фасада Нясвіжскага замка Радзівілаў (Мінская вобласць, Беларусь), каля 1925 года.',
		categories=('Niasviž Castle Complex', 'Historical images of Niaśviž', 'Niasviž'),
		date_override='ca. 1925',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch11Item(
		source='visuals',
		idx=60,
		stem='Saint Angela after the painting in the Bernardine Church in Sluck (with hymn by Wladyslaw Syrokomla), ca. 1850 engraving (Polona G.11616-I)',
		description_en='Ca. 1850 devotional lace-bordered engraving "S. Aniela: podług obrazu znajdującego się w Kościele XX. Bernardynów w Słucku" reproducing a painting from the Bernardine Church in Słuck (Belarus), with a printed hymn by Władysław Syrokomla (1823–1862) on the verso.',
		description_be='Гравіраваны абразок «S. Aniela» паводле абраза з касцёла бернардзінцаў у Слуцку (Беларусь), на адвароце — гімн Уладзіслава Сыракомлі (1823–1862), каля 1850 года.',
		categories=('Sluck', 'Władysław Syrokomla', 'History of Belarus'),
		date_override='ca. 1850',
		allow_anonymous_override=True,
		use_artwork_template=True,
	),
	CuratedBatch11Item(
		source='visuals',
		idx=7,
		stem='Great fire in Brest-Litovsk during World War I retreat, August 1915 archival photograph (Polona F.90634)',
		description_en='August 1915 World War I archival photograph documenting burning buildings in Brest-Litovsk (Brest, Belarus) during the Great Retreat of 1915.',
		description_be='Архіўная фатаграфія жніўня 1915 года: пажар у Брэст-Літоўску (Брэст, Беларусь) падчас Вялікага адступлення ў Першай сусветнай вайне.',
		categories=('Brest (Belarus)', 'August 1915', '1915 photographs', 'History of Belarus'),
		date_override='1915-08',
		is_polish_photo_no_notice=True,
	),
	CuratedBatch11Item(
		source='visuals',
		idx=12,
		stem='Burning two-story house in Brest-Litovsk during World War I retreat, August 1915 archival photograph (Polona F.90630)',
		description_en='August 1915 World War I archival photograph showing a burning two-story building and smoke plumes in Brest-Litovsk (Brest, Belarus) during the Great Retreat of 1915.',
		description_be='Архіўная фатаграфія жніўня 1915 года: пажар двухпавярховага дома ў Брэст-Літоўску (Брэст, Беларусь) падчас Вялікага адступлення ў Першай сусветнай вайне.',
		categories=('Brest (Belarus)', 'August 1915', '1915 photographs', 'History of Belarus'),
		date_override='1915-08',
		is_polish_photo_no_notice=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 11 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 11 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full archival scans and upload all 20 curated Batch 11 items sequentially.'''
	op_rows = json.loads(OLDPRINTS_META.read_text(encoding='utf-8'))
	vis_rows = {int(r['seq']): r for r in json.loads(VISUALS_META.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for seq, item in enumerate(BATCH11_ITEMS, 1):
		row = op_rows[item.idx - 1] if item.source == 'oldprints' else vis_rows[item.idx]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=EXPLICIT_DEATH_YEARS,
			allow_anonymous_override=item.allow_anonymous_override,
			is_polish_photo_no_notice=item.is_polish_photo_no_notice,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{seq:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{seq:02d}/{len(BATCH11_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{seq:02d}/{len(BATCH11_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{seq:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=300)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{seq:02d}/{len(BATCH11_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{seq:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 11,
				'seq': seq,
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
			description_be=item.description_be,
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
			f'UPLOADED [{seq:02d}/{len(BATCH11_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 11,
			'seq': seq,
			'source': item.source,
			'idx': item.idx,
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
		print(f'BATCH 11 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)

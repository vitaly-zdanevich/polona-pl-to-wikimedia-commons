'''Link Polona Batches 3 & 4 to 12 P18=0 Wikidata items (auto-populating 14 be/be-tarask/uk Wikipedia infoboxes) and embed Wave 2 Polish Wikipedia infoboxes.'''

import json
import os
from pathlib import Path
from typing import Any

os.environ.setdefault('PYWIKIBOT_DIR', '/home/vitaly/.pywikibot')
import pywikibot

import wikidata_ops


RECEIPTS_PATH = Path('wave2_receipts.json')


def main() -> None:
	'''Add P18 + P854 to 12 P18=0 Wikidata items and fill empty Polish Wikipedia infoboxes.'''
	b3 = json.loads(Path('batch3_receipts.json').read_text(encoding='utf-8'))
	b4 = json.loads(Path('batch4_receipts.json').read_text(encoding='utf-8'))
	cat_qids = json.loads(Path('batch4_press_categories.json').read_text(encoding='utf-8'))

	b3_by_key = {(r['pool'], r['idx']): r for r in b3 if r.get('status') == 'uploaded'}
	b4_by_key = {(r['pool'], r['idx']): r for r in b4 if r.get('status') == 'uploaded'}

	receipts: list[dict[str, Any]] = []
	if RECEIPTS_PATH.exists():
		receipts = json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	done_qids = {r['qid'] for r in receipts if r.get('type') == 'wikidata_p18'}
	done_wiki = {(r['lang'], r['title']) for r in receipts if r.get('type') == 'wikipedia'}

	# 1. Wikidata P18 links (8 existing P18=0 Belarusian literature/press QIDs + 4 new periodical QIDs)
	p18_targets: list[tuple[str, dict[str, Any], str]] = [
		('Q17043508', b3_by_key[('4c', 10)], 'Add P18 1919 first-edition cover of Maksim Harecki Dzvie dusy from Polona.pl'),
		('Q6485581', b4_by_key[('b4', 1)], 'Add P18 1936 cover of Da Zlucennia from Polona.pl'),
		('Q13028561', b4_by_key[('4b', 4)], 'Add P18 1934 front page of Asva satirical magazine from Polona.pl'),
		('Q13028788', b4_by_key[('4b', 2)], 'Add P18 1928 front page of Bielaruski Radny from Polona.pl'),
		('Q13028719', b4_by_key[('4b', 5)], 'Add P18 1925 front page of Bielaruskaja Dola from Polona.pl'),
		('Q13028782', b4_by_key[('4b', 6)], 'Add P18 1930 front page of Bielaruski Klic from Polona.pl'),
		('Q13028796', b4_by_key[('4b', 1)], 'Add P18 1938 front page of Bielaruski Front from Polona.pl'),
		('Q32128915', b4_by_key[('4b', 8)], 'Add P18 1927 front page of Nasa Praca from Polona.pl'),
	]
	for cat_name, key in [
		('Narod (1927–1929 newspaper)', ('4b', 3)),
		('Zorka (1939 magazine)', ('4b', 9)),
		('Golos Polesya (Luninets)', ('b4', 4)),
		('Kooperacja (1921 Vilnius newspaper)', ('b4', 5)),
	]:
		qid = cat_qids.get(cat_name, '')
		if qid and key in b4_by_key:
			p18_targets.append((qid, b4_by_key[key], f'Add P18 front page of {cat_name} from Polona.pl'))

	for qid, row, summary in p18_targets:
		if qid in done_qids:
			print(f'SKIP WD {qid}', flush=True)
			continue
		fname = str(row['commons_title']).replace('File:', '', 1)
		url = str(row['polona_url'])
		added = wikidata_ops.add_image_to_wikidata_item(qid, fname, url, summary)
		print(f'WIKIDATA {qid} P18 added={added} ({fname})', flush=True)
		receipts.append({'type': 'wikidata_p18', 'qid': qid, 'file': fname, 'added': added})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

	# 2. Polish Wikipedia infoboxes (Czasopismo infobox does not auto-pull Wikidata P18)
	pl_site = pywikibot.Site('pl', 'wikipedia')
	pl_site.login()

	zluc_file = str(b4_by_key[('b4', 2)]['commons_title']).replace('File:', '', 1)
	asva_file = str(b4_by_key[('4b', 4)]['commons_title']).replace('File:', '', 1)

	pl_edits = [
		(
			'Złuczeńnie',
			zluc_file,
			'Okładka numeru 5 miesięcznika „Złučeńnie” (maj 1938)',
			'Dodano okładkę miesięcznika „Złučeńnie” z maja 1938 r. (Polona.pl, 2054×3281 px)',
		),
		(
			'Aswa',
			asva_file,
			'Pierwsza strona numeru 3 czasopisma „Asva” (25 kwietnia 1934)',
			'Dodano pierwszą stronę czasopisma „Asva” z 25 kwietnia 1934 r. (Polona.pl, 3576×4833 px)',
		),
	]

	for title, fname, caption, summary in pl_edits:
		if ('pl', title) in done_wiki:
			print(f'SKIP pl:{title}', flush=True)
			continue
		page = pywikibot.Page(pl_site, title)
		txt = page.get()
		if fname not in txt and ' |grafika               = \n |opis grafiki          = \n' in txt:
			page.text = txt.replace(
				' |grafika               = \n |opis grafiki          = \n',
				f' |grafika               = {fname}\n |opis grafiki          = {caption}\n',
				1,
			)
			page.save(summary=summary)
			print(f'EMBEDDED pl:{title}', flush=True)
			receipts.append({'type': 'wikipedia', 'lang': 'pl', 'title': title, 'file': fname, 'status': 'embedded'})
			RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

	print(f'WAVE 2 COMPLETE: {len(receipts)} actions logged', flush=True)


if __name__ == '__main__':
	main()

'''Add P18 (image) + P854 (Polona.pl reference URL) to all 13 Wikidata items for Polona Batch 6 periodicals.

Reads `batch6_receipts.json` and records deterministic receipts in `batch6_wikidata_p18_receipts.json`.
'''

import json
from pathlib import Path
import time
from typing import Any

import wikidata_ops


RECEIPTS_IN = Path('batch6_receipts.json')
RECEIPTS_OUT = Path('batch6_wikidata_p18_receipts.json')


def main() -> None:
	'''Link each uploaded Batch 6 periodical scan as P18 + P854 on its dedicated Wikidata item.'''
	uploads = json.loads(RECEIPTS_IN.read_text(encoding='utf-8'))
	done_rows: list[dict[str, Any]] = json.loads(RECEIPTS_OUT.read_text(encoding='utf-8')) if RECEIPTS_OUT.exists() else []
	done_qids = {r['qid'] for r in done_rows}

	seen_qids: set[str] = set()
	for rec in uploads:
		if rec.get('status') != 'uploaded':
			continue
		qid = str(rec.get('press_qid', '')).strip()
		if not qid or qid in seen_qids:
			continue
		seen_qids.add(qid)
		if qid in done_qids:
			print(f'SKIP already linked {qid}', flush=True)
			continue
		title = str(rec['commons_title'])
		polona_url = str(rec['polona_url'])
		cat = str(rec.get('press_category', ''))
		added = wikidata_ops.add_image_to_wikidata_item(
			qid=qid,
			commons_filename=title,
			source_url=polona_url,
			summary=f'Add P18 image from Polona.pl scan for {cat or qid}',
		)
		print(f'{"LINKED" if added else "EXISTS"} {qid} <- {title}', flush=True)
		done_rows.append({
			'qid': qid,
			'press_category': cat,
			'commons_title': title,
			'polona_url': polona_url,
			'added': added,
		})
		RECEIPTS_OUT.write_text(json.dumps(done_rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.5)

	print(f'BATCH 6 WIKIDATA P18 COMPLETE: {len(done_rows)} items linked', flush=True)


if __name__ == '__main__':
	main()

'''Unit tests for `preflight_helper` category redirect extraction and manifest rewriting.'''

import json
from pathlib import Path

import preflight_helper


def test_extract_category_redirect_targets() -> None:
	'''Hard and soft Wikimedia Commons category redirects resolve to canonical category names.'''
	assert preflight_helper.extract_category_redirect_target('#REDIRECT [[Category:Old maps of Sápmi]]') == 'Old maps of Sápmi'
	assert preflight_helper.extract_category_redirect_target('{{Category redirect|Category:Decretals of Gregory IX}}') == 'Decretals of Gregory IX'
	assert preflight_helper.extract_category_redirect_target('{{cat redir|1=Watercolor paintings}}') == 'Watercolor paintings'
	assert preflight_helper.extract_category_redirect_target('{{redirect category|Elisabeth of Hungary, Landgravine of Thuringia}}') == 'Elisabeth of Hungary, Landgravine of Thuringia'
	assert preflight_helper.extract_category_redirect_target('{{Wikidata Infobox}}\n[[Category:Books]]') is None


def test_apply_category_replacements_deduplicates_manifest(tmp_path: Path) -> None:
	'''Redirect normalization rewrites categories in place and removes duplicates.'''
	mp = tmp_path / 'batch.json'
	mp.write_text(
		json.dumps({
			'batch': 102,
			'items': [
				{'seq': 1, 'categories': ['Watercolors', 'Watercolor paintings', 'Old maps of Lapland']},
			],
		}),
		encoding='utf-8',
	)
	changed = preflight_helper.apply_category_replacements_to_manifest(
		mp,
		{'Watercolors': 'Watercolor paintings', 'Old maps of Lapland': 'Old maps of Sápmi'},
	)
	assert changed == 2
	updated = json.loads(mp.read_text(encoding='utf-8'))
	assert updated['items'][0]['categories'] == ['Watercolor paintings', 'Old maps of Sápmi']


def test_check_trailing_whitespace(tmp_path: Path) -> None:
	'''Trailing spaces and tabs are reported with exact file:line locations.'''
	f = tmp_path / 'sample.py'
	f.write_text('ok = 1\nbad = 2 \nstill_bad = 3\t\n', encoding='utf-8')
	assert preflight_helper.check_trailing_whitespace([f]) == ['sample.py:2', 'sample.py:3']

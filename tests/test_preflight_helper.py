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


def test_expand_category_ancestors_multihop_and_cycle_safe() -> None:
	'''Multi-hop ancestor expansion respects max_depth and handles Commons category cycles safely.'''
	graph = {
		'1512 books': {'1510s books'},
		'1510s books': {'16th-century books'},
		'16th-century books': {'Books by century'},
		'Books by century': {'Books'},
		'Old maps of Kraków': {'Old maps of Lesser Poland'},
		'Old maps of Lesser Poland': {'Old maps of Poland'},
		'CycleA': {'CycleB'},
		'CycleB': {'CycleA'},
	}

	def fake_fetch(cats: set[str]) -> dict[str, set[str]]:
		return {c: set(graph.get(c, set())) for c in cats}

	ancestors = preflight_helper.fetch_category_ancestors(
		{'1512 books', 'Old maps of Kraków', 'CycleA', 'CycleB'},
		max_depth=3,
		fetch_direct_parents=fake_fetch,
	)
	assert ancestors['1512 books'] == {'1510s books', '16th-century books', 'Books by century'}
	assert 'Books' not in ancestors['1512 books']
	assert ancestors['Old maps of Kraków'] == {'Old maps of Lesser Poland', 'Old maps of Poland'}
	assert 'CycleA' not in ancestors['CycleA']
	assert ancestors['CycleA'] == {'CycleB'}
	assert ancestors['CycleB'] == {'CycleA'}


def test_find_and_prune_redundant_parent_categories(tmp_path: Path) -> None:
	'''Strictly narrower child categories trigger COM:OVERCAT pruning of parent/ancestor categories.'''
	ancestors = {
		'1512 books': {'1510s books', '16th-century books'},
		'16th-century books': {'Books by century'},
		'Title pages of sheet music': {'Sheet music'},
		'Old maps of Kraków': {'Old maps of Lesser Poland', 'Old maps of Poland'},
		'CycleA': {'CycleB'},
		'CycleB': {'CycleA'},
	}
	redundant = preflight_helper.find_redundant_parent_categories(
		['16th-century books', '1512 books', 'Latin-language books', 'CycleA', 'CycleB'],
		ancestors,
	)
	assert redundant == [('16th-century books', '1512 books')]

	mp = tmp_path / 'batch198.json'
	mp.write_text(
		json.dumps({
			'batch': 198,
			'items': [
				{'seq': 1, 'categories': ['16th-century books', '1512 books', 'Latin-language books']},
				{'seq': 2, 'categories': ['Sheet music', 'Title pages of sheet music']},
				{'seq': 3, 'categories': ['Old maps of Kraków', 'Old maps of Poland']},
			],
		}),
		encoding='utf-8',
	)
	pruned = preflight_helper.prune_redundant_parents_in_manifest(mp, ancestors)
	assert len(pruned) == 3
	updated = json.loads(mp.read_text(encoding='utf-8'))
	assert updated['items'][0]['categories'] == ['1512 books', 'Latin-language books']
	assert updated['items'][1]['categories'] == ['Title pages of sheet music']
	assert updated['items'][2]['categories'] == ['Old maps of Kraków']

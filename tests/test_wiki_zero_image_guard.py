'''Unit tests for `wiki_zero_image_guard` ensuring articles with inline, infobox, or
Wikidata-transcluded images are strictly rejected while true zero-image pages pass.
'''

import wiki_zero_image_guard as guard


def _page(wikitext: str, *, images: list[str] | None = None, pageimage: str | None = None) -> dict:
	'''Build a mock MediaWiki API page payload.'''
	payload: dict = {
		'title': 'Test Article',
		'revisions': [{'slots': {'main': {'*': wikitext}}}],
		'images': [{'title': t} for t in (images or [])],
	}
	if pageimage is not None:
		payload['pageimage'] = pageimage
	return payload


def test_accepts_truly_zero_image_article_with_ui_icons_and_audio() -> None:
	'''Pages with only UI/maintenance icons or audio clips count as zero-image articles.'''
	pg = _page(
		'== Life ==\nText about subject.\n{{Authority control}}',
		images=['File:Commons-logo.svg', 'File:Question book-new.svg', 'File:Sample.ogg'],
	)
	ok, reason = guard.evaluate_page_zero_images(pg)
	assert ok is True
	assert reason == 'zero_images'


def test_rejects_wikidata_transcluded_pageimage() -> None:
	'''Pages with a Wikidata-transcluded portrait (`pageimage`) must be rejected.'''
	pg = _page(
		'{{Infobox Biographie2}}\n== Biographie ==\nText.',
		images=['Fichier:Portrait_example.jpg'],
		pageimage='Portrait_example.jpg',
	)
	ok, reason = guard.evaluate_page_zero_images(pg)
	assert ok is False
	assert reason.startswith('pageimage:')


def test_rejects_inline_file_or_gallery() -> None:
	'''Pages containing inline File/Datei/Fichier/Plik/Файл markup or gallery tags must be rejected.'''
	for snippet in (
		'[[Datei:Example.jpg|mini|Caption]]',
		'[[Fichier:Example.png|vignette|Caption]]',
		'[[Plik:Example.jpg|thumb|Caption]]',
		'[[Файл:Example.jpg|мини|Caption]]',
		'<gallery>\nExample.jpg\n</gallery>',
	):
		ok, _ = guard.evaluate_page_zero_images(_page(snippet))
		assert ok is False


def test_rejects_infobox_image_field() -> None:
	'''Pages specifying a non-empty infobox image parameter must be rejected.'''
	pg = _page('{{Polityk infobox\n |grafika = Portrait.jpg\n |opis grafiki = Desc\n}}')
	ok, reason = guard.evaluate_page_zero_images(pg)
	assert ok is False
	assert reason.startswith('infobox_image:')


def test_rejects_rendered_template_photo() -> None:
	'''Pages whose rendered `prop=images` list contains a real photograph must be rejected.'''
	pg = _page(
		'== Biography ==\nPlain text without explicit File tag.',
		images=['File:Hidden_Transcluded_Photo.jpg'],
	)
	ok, reason = guard.evaluate_page_zero_images(pg)
	assert ok is False
	assert reason.startswith('rendered_images:')


def test_rejects_localized_redirects_and_api_redirect_flag() -> None:
	'''Localized redirect directives (#WEITERLEITUNG, #PATRZ) and API redirect flags must be rejected.'''
	for snippet in (
		'#WEITERLEITUNG [[Johann Wigand]]',
		'#PATRZ [[Jakub Walenty Lewiński]]',
		'#REDIRECTION [[Example]]',
		'#ПЕРЕНАПРАВЛЕНИЕ [[Пример]]',
	):
		ok, reason = guard.evaluate_page_zero_images(_page(snippet))
		assert ok is False
		assert reason == 'redirect'
	flagged = _page('Normal text')
	flagged['redirect'] = ''
	ok, reason = guard.evaluate_page_zero_images(flagged)
	assert ok is False
	assert reason == 'redirect'


def test_rejects_disambiguation_pages() -> None:
	'''Disambiguation pages flagged via MediaWiki `pageprops.disambiguation` must be rejected.'''
	pg = _page('Jan Herburt may refer to:\n* [[Jan Herburt (1524–1577)]]\n{{Disambig}}')
	pg['pageprops'] = {'disambiguation': ''}
	ok, reason = guard.evaluate_page_zero_images(pg)
	assert ok is False
	assert reason == 'disambiguation'


def test_accepts_ruwiki_interwiki_gear_icon_ui_chrome() -> None:
	'''Ruwiki authority-control interwiki gear icon SVG is pure UI chrome, not an article image.'''
	pg = _page(
		'== Биография ==\nТекст статьи.\n{{ВС}}',
		images=['Файл:Wikipedia interwiki section gear icon.svg'],
	)
	ok, reason = guard.evaluate_page_zero_images(pg)
	assert ok is True
	assert reason == 'zero_images'

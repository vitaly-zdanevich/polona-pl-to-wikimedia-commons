'''Link Polona Batch 1 to Wikidata (P18=0) and embed Wave 1 high-resolution images in zero/low-image Wikipedia articles.'''

import json
import os
from pathlib import Path
from typing import Any

os.environ.setdefault('PYWIKIBOT_DIR', '/home/vitaly/.pywikibot')
import pywikibot

import wikidata_ops


RECEIPTS_PATH = Path('wave1_receipts.json')


def main() -> None:
	'''Execute Wikidata Q9144562 P18 linking and strictly direct-subject Wikipedia Wave 1 embeds.'''
	receipts: list[dict[str, Any]] = []

	# 1. Wikidata Q9144562 (Album widoków historycznych Polski, P18=0)
	orda_file = 'Album Widokow Historycznych Polski title sheet with Varacevicy manor by Napoleon Orda and Alojzy Misierowicz (Polona G.5304-II).jpg'
	orda_url = 'https://polona.pl/item-view/52e79ca3-04aa-4cc5-a058-06806b22e124?page=0'
	added = wikidata_ops.add_image_to_wikidata_item(
		'Q9144562',
		orda_file,
		orda_url,
		'Add P18 title sheet of Album widoków historycznych Polski from Polona.pl (10066x7366 px)',
	)
	print(f'WIKIDATA Q9144562 P18 added={added}', flush=True)
	receipts.append({'type': 'wikidata_p18', 'qid': 'Q9144562', 'file': orda_file, 'added': added})

	# 2. pl:Album widoków historycznych Polski (empty |grafika in {{Książka infobox}})
	pl_site = pywikibot.Site('pl', 'wikipedia')
	pl_site.login()
	p_orda = pywikibot.Page(pl_site, 'Album widoków historycznych Polski')
	txt = p_orda.get()
	if orda_file not in txt and ' |grafika           = \n' in txt:
		new_txt = txt.replace(
			' |grafika           = \n |opis grafiki      = <small>\'\'Słownik geograficzny...\'\', tom I, Warszawa 1880</small>',
			f' |grafika           = {orda_file}\n |opis grafiki      = Karta tytułowa \'\'Albumu widoków historycznych Polski\'\' (litografia Alojzego Misierowicza według rysunku Napoleona Ordy, 1873–1883)',
			1,
		)
		if new_txt != txt:
			p_orda.text = new_txt
			p_orda.save(summary='Dodano kartę tytułową „Albumu widoków historycznych Polski” (Polona.pl, 10066×7366 px)')
			print('EMBEDDED pl:Album widoków historycznych Polski', flush=True)
			receipts.append({'type': 'wikipedia', 'lang': 'pl', 'title': p_orda.title(), 'file': orda_file, 'status': 'embedded'})

	# 3. be:Суша (Лепельскі раён) (0 images; == Гісторыя == describes the 1566/1579 Suša fortress)
	be_site = pywikibot.Site('be', 'wikipedia')
	be_site.login()
	susa_file = 'Susa Fortress (Svssa Arx, 1579), 1837 lithograph after Stanislaw Pacholowiecki (Polona ZZK 5 087).jpg'
	p_susa = pywikibot.Page(be_site, 'Суша (Лепельскі раён)')
	txt = p_susa.get()
	if susa_file not in txt and '== Гісторыя ==\n' in txt:
		embed = f'[[File:{susa_file}|thumb|Крэпасць Суша ў 1579 годзе (літаграфія 1837 года паводле малюнка Станіслава Пахалавецкага)]]\n'
		p_susa.text = txt.replace('== Гісторыя ==\n', f'== Гісторыя ==\n{embed}', 1)
		p_susa.save(summary='Дададзена архіўная выява крэпасці Суша 1579 года (Polona.pl, 7022×6493 px)')
		print('EMBEDDED be:Суша (Лепельскі раён)', flush=True)
		receipts.append({'type': 'wikipedia', 'lang': 'be', 'title': p_susa.title(), 'file': susa_file, 'status': 'embedded'})

	# 4. uk:Сопоцькин (0 photos/engravings)
	uk_site = pywikibot.Site('uk', 'wikipedia')
	uk_site.login()
	sap_file = 'Old wooden granary (lamus) near Sapockin, 1878 (Polona G.4809-I).jpg'
	p_sap = pywikibot.Page(uk_site, 'Сопоцькин')
	txt = p_sap.get()
	if sap_file not in txt and "\n'''Сопо́цькин'''" in txt:
		embed = f"[[File:{sap_file}|thumb|Старий дерев'яний лямус біля Сопоцькина (гравюра 1878 року за малюнком Францішка Тегаццо)]]\n"
		p_sap.text = txt.replace("\n'''Сопо́цькин'''", f"\n{embed}'''Сопо́цькин'''", 1)
		p_sap.save(summary='Додано історичну гравюру 1878 року з околиць Сопоцькина (Polona.pl, 7469×4707 px)')
		print('EMBEDDED uk:Сопоцькин', flush=True)
		receipts.append({'type': 'wikipedia', 'lang': 'uk', 'title': p_sap.title(), 'file': sap_file, 'status': 'embedded'})

	# 5. uk:Дісна (місто) (only 1 modern photo; == Історія == describes Vilna Governorate era)
	dzisna_file = 'Layout plan of the uyezd town of Dzisna across the Dzisnienka River (Vilna Governorate), 1890 manuscript map (Polona ZZK 1 200).jpg'
	p_dz = pywikibot.Page(uk_site, 'Дісна (місто)')
	txt = p_dz.get()
	if dzisna_file not in txt and '== Історія ==\n' in txt:
		embed = f'[[File:{dzisna_file}|thumb|Рукописний план повітового міста Дісна Віленської губернії (1890)]]\n'
		p_dz.text = txt.replace('== Історія ==\n', f'== Історія ==\n{embed}', 1)
		p_dz.save(summary='Додано історичний план Дісни 1890 року (Polona.pl, 12239×9955 px)')
		print('EMBEDDED uk:Дісна (місто)', flush=True)
		receipts.append({'type': 'wikipedia', 'lang': 'uk', 'title': p_dz.title(), 'file': dzisna_file, 'status': 'embedded'})

	# 6. uk:Могильовська ратуша (check if == Історія == exists and has no historical engraving)
	mah_file = 'Former Town Hall in Mahiliou (Byly ratusz w Mohylewie), 19th-century engraving (Polona G.5030-I).jpg'
	p_mah = pywikibot.Page(uk_site, 'Могильовська ратуша')
	txt = p_mah.get()
	if mah_file not in txt and '== Історія ==\n' in txt:
		embed = f'[[File:{mah_file}|thumb|Колишня ратуша в Могильові (гравюра XIX століття)]]\n'
		p_mah.text = txt.replace('== Історія ==\n', f'== Історія ==\n{embed}', 1)
		p_mah.save(summary='Додано історичну гравюру Могильовської ратуші XIX століття (Polona.pl, 4417×5801 px)')
		print('EMBEDDED uk:Могильовська ратуша', flush=True)
		receipts.append({'type': 'wikipedia', 'lang': 'uk', 'title': p_mah.title(), 'file': mah_file, 'status': 'embedded'})

	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 1 COMPLETE: {len(receipts)} actions logged', flush=True)


if __name__ == '__main__':
	main()

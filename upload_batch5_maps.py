'''Download full-resolution IIIF scans and upload Polona.pl Batch 5 (25 pre-1906 Belarusian historical maps + 2 postcards) to Wikimedia Commons.

Saves deterministic upload receipts to `batch5_receipts.json` and skips any item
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
MAPS_META_PATH = Path('downloads/batch5_maps_pre1906/meta.json')
POSTCARDS_META_PATH = Path('downloads/batch6_belarus_postcards/meta.json')
FULL_DIR = Path('downloads/batch5_full')
RECEIPTS_PATH = Path('batch5_receipts.json')


@dataclass(frozen=True)
class CuratedBatch5Item:
	'''Curated upload specification for one Polona Batch 5 historical map or postcard.'''

	source_pool: str  # 'maps' or 'postcards'
	idx: int
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	author_override: str = ''
	date_override: str = ''
	anonymous_published_country: str = ''


BATCH5_ITEMS: tuple[CuratedBatch5Item, ...] = (
	CuratedBatch5Item(
		source_pool='maps',
		idx=4,
		stem='Map of Barysau County, Minsk Governorate (Mappa powiatu borysowskiego Minskey Gubernii), 1847 manuscript (Polona M-5929)',
		description_en='1847 hand-drawn color map of Barysaŭ County (Powiat borysowski) in Minsk Governorate (Belarus), scale ca. 1:256,000, commissioned by Barysaŭ County Marshal Count Eustachy Tyszkiewicz (1814–1873).',
		description_be='Рукапісная каляровая карта Барысаўскага павета Мінскай губерні (Беларусь) 1847 года, маштаб каля 1:256 000, складзеная па даручэнні барысаўскага павятовага маршалка графа Яўстахія Тышкевіча (1814–1873).',
		categories=('Maps of Barysaŭ', 'Barysaŭ', 'Barysaŭ District', 'Maps of Minsk Governorate', 'Eustachy Tyszkiewicz', '19th-century maps of Belarus', 'Old maps of Belarus', '1847 maps'),
		author_override='Unknown cartographer, commissioned by Eustachy Tyszkiewicz (1814–1873)',
		date_override='1847',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=5,
		stem='Palatinates of Minsk, Mscislau, Polotsk and Vitebsk in Lithuania by Antonio Zatta, Venice 1782 (Polona ZZK 22 734)',
		description_en='High-resolution archival scan of Antonio Zatta\'s 1782 copperplate map "Li Palatinati di Minsk, Mscislaw, Polok, e Witebsk Nella Littuania", drawn after Giovanni Antonio Rizzi Zannoni\'s Polish Atlas and engraved by Giovanni Marco Pitteri and Giovanni Zuliani, Venice, 1782.',
		description_be='Архіўны скан высокага разрознення медзярытавай карты Антоніа Дзаты «Li Palatinati di Minsk, Mscislaw, Polok, e Witebsk Nella Littuania» (ваяводствы Мінскае, Мсціслаўскае, Полацкае і Віцебскае ў Вялікім Княстве Літоўскім) паводле атласа Джавані Антоніа Рыцы Дзаноні, Венецыя, 1782 год.',
		categories=('Maps by Antonio Zatta', 'Giovanni Antonio Rizzi Zannoni', 'Old maps of Minsk', 'Old maps of Polotsk', 'Mscislaŭ', 'Viciebsk', '18th-century maps of Belarus', 'Old maps of Belarus', '1782 maps'),
		author_override='Antonio Zatta (1730–1804), after Giovanni Antonio Rizzi Zannoni (1736–1814); engraved by Giovanni Marco Pitteri (1702–1786) and Giovanni Zuliani (1730–ca. 1814)',
		date_override='1782',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=2,
		stem='Minsk, 1896 Prussian General Staff color topographic map (Polona ZZK S-21 217)',
		description_en='1896 multicolor topographic map sheet "Mińsk" (Minsk and surroundings, Belarus) published by the Cartographic Department of the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin.',
		description_be='Шматколерная тапаграфічная карта «Mińsk» (Мінск і ваколіцы, Беларусь) 1896 года, выдадзеная Картаграфічным аддзелам Каралеўскай прускай земскай здымкі, Берлін.',
		categories=('Old maps of Minsk', 'Maps of Minsk', 'Preußische Landesaufnahme', '19th-century maps of Belarus', 'Old maps of Belarus', '1896 maps'),
		author_override='Kartographische Abteilung der Königlich Preußischen Landesaufnahme',
		date_override='1896',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=8,
		stem='Viliejka (Wilejka), 1896 Prussian General Staff color topographic map (Polona ZZK S-30 635 A)',
		description_en='1896 multicolor topographic map sheet "Wilejka" (Viliejka and surroundings, Minsk Region, Belarus) published by the Cartographic Department of the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin.',
		description_be='Шматколерная тапаграфічная карта «Wilejka» (Вілейка і ваколіцы, Мінская вобласць, Беларусь) 1896 года, выдадзеная Картаграфічным аддзелам Каралеўскай прускай земскай здымкі, Берлін.',
		categories=('Viliejka', 'Preußische Landesaufnahme', '19th-century maps of Belarus', 'Old maps of Belarus', '1896 maps'),
		author_override='Kartographische Abteilung der Königlich Preußischen Landesaufnahme',
		date_override='1896',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=10,
		stem='Hrodna (Grodno), 1900 Prussian General Staff color topographic map (Polona ZZK S-6 370 A)',
		description_en='1900 multicolor topographic map sheet "Grodno" (Hrodna and surroundings, Belarus) published by the Cartographic Department of the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin.',
		description_be='Шматколерная тапаграфічная карта «Grodno» (Гродна і ваколіцы, Беларусь) 1900 года, выдадзеная Картаграфічным аддзелам Каралеўскай прускай земскай здымкі, Берлін.',
		categories=('Old maps of Hrodna', 'Maps of Grodno Governorate', 'Preußische Landesaufnahme', '19th-century maps of Belarus', 'Old maps of Belarus', '1900 maps'),
		author_override='Kartographische Abteilung der Königlich Preußischen Landesaufnahme',
		date_override='1900',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=11,
		stem='General map of Mogilev Governorate (Mappa generalna gubernii mohilewskiey) by Vasily Pyadyshev, 1829 (Polona ZZK 21 098)',
		description_en='Bilingual Russian-Polish general road map of Mogilev (Mahilioŭ) Governorate (Belarus) showing postal stations and distances in versts, compiled by Vasily Petrovich Pyadyshev (1768–1835) and engraved by I. Faleleev, Military Topographical Depot, Saint Petersburg, 1829.',
		description_be='Двухмоўная руска-польская генеральная карта Магілёўскай губерні (Беларусь) з пазначэннем паштовых і праезных дарог, станцый і адлегласцяў у вёрстах; складзена Васілём Пятровічам Пядышавым (1768–1835), Ваенна-тапаграфічнае дэпо, Санкт-Пецярбург, 1829 год.',
		categories=('Maps of Mahilioŭ Governorate', 'Mahilioŭ Governorate', 'Vasily Pyadyshev', '19th-century maps of Belarus', 'Old maps of Belarus', '1829 maps'),
		author_override='Vasily Petrovich Pyadyshev (1768–1835); engraved by I. Faleleev',
		date_override='1829',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=12,
		stem='Color map of Grodno Governorate (Karta Grodnenskoj gubernii) by A. Ilyin Cartographic Establishment, 1871-1905 (Polona ZZK 9 472)',
		description_en='Color map of Grodno (Hrodna) Governorate (Belarus) published by the A. Ilyin Cartographic Establishment in Saint Petersburg, between 1871 and 1905.',
		description_be='Каляровая карта Гродзенскай губерні (Беларусь), выдадзеная Картаграфічнай установай А. Ільіна ў Санкт-Пецярбургу паміж 1871 і 1905 гадамі.',
		categories=('Maps of Grodno Governorate', 'Grodno Governorate', 'Old maps of Hrodna', '19th-century maps of Belarus', 'Old maps of Belarus'),
		author_override='A. Ilyin Cartographic Establishment (Картографическое заведение А. Ильина)',
		date_override='1871–1905',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=13,
		stem='Slonim, 1903 Prussian General Staff topographic map (Polona ZZK S-6 372)',
		description_en='1903 monochrome topographic map sheet "Slonim" (Słonim and surroundings, Hrodna Region, Belarus) printed by the Cartographic Department of the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin.',
		description_be='Аднакаляровая тапаграфічная карта «Slonim» (Слонім і ваколіцы, Гродзенская вобласць, Беларусь) 1903 года, надрукаваная Картаграфічным аддзелам Каралеўскай прускай земскай здымкі, Берлін.',
		categories=('Maps of Slonim', 'Slonim', 'Preußische Landesaufnahme', '20th-century maps of Belarus', 'Old maps of Belarus', '1903 maps'),
		author_override='Kartographische Abteilung der Königlich Preußischen Landesaufnahme',
		date_override='1903',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=14,
		stem='General map of Minsk Governorate (Mappa generalna gubernii minskiey) by Vasily Pyadyshev, 1821 (Polona ZZK 1 718)',
		description_en='Bilingual Russian-Polish general road map of Minsk Governorate (Belarus) showing postal stations and distances in versts, compiled by Vasily Petrovich Pyadyshev (1768–1835) and engraved by M. Ivanov, Military Topographical Depot, Saint Petersburg, 1821.',
		description_be='Двухмоўная руска-польская генеральная карта Мінскай губерні (Беларусь) з пазначэннем паштовых і праезных дарог, станцый і адлегласцяў у вёрстах; складзена Васілём Пятровічам Пядышавым (1768–1835), гравіравана М. Івановым, Санкт-Пецярбург, 1821 год.',
		categories=('Maps of Minsk Governorate', 'Minsk Governorate', 'Vasily Pyadyshev', '19th-century maps of Belarus', 'Old maps of Belarus', '1821 maps'),
		author_override='Vasily Petrovich Pyadyshev (1768–1835); engraved by M. Ivanov',
		date_override='1821',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=16,
		stem='General map of Vitebsk Governorate (Mappa generalna gubernii witebskiey) by Vasily Pyadyshev, 1820 (Polona ZZK 1 717)',
		description_en='Hand-colored bilingual Russian-Polish general road map of Vitebsk (Viciebsk) Governorate (Belarus) showing postal stations and distances in versts, compiled by Vasily Petrovich Pyadyshev (1768–1835) and engraved by M. Ivanov, Military Topographical Depot, Saint Petersburg, 1820.',
		description_be='Уручную расфарбаваная двухмоўная руска-польская генеральная карта Віцебскай губерні (Беларусь) з пазначэннем паштовых і праезных дарог, станцый і адлегласцяў у вёрстах; складзена Васілём Пятровічам Пядышавым (1768–1835), Санкт-Пецярбург, 1820 год.',
		categories=('Maps of Vitebsk Governorate', 'Vitebsk Governorate', 'Vasily Pyadyshev', '19th-century maps of Belarus', 'Old maps of Belarus', '1820 maps'),
		author_override='Vasily Petrovich Pyadyshev (1768–1835); engraved by M. Ivanov',
		date_override='1820',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=18,
		stem='Brest-Litovsk (Brest Litowsk), 1899 Prussian General Staff color topographic map (Polona ZZK S-30 627 A)',
		description_en='1899 multicolor topographic map sheet "Brest Litowsk" (Brest and surroundings, Belarus) published by the Cartographic Department of the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin.',
		description_be='Шматколерная тапаграфічная карта «Brest Litowsk» (Брэст і ваколіцы, Беларусь) 1899 года, выдадзеная Картаграфічным аддзелам Каралеўскай прускай земскай здымкі, Берлін.',
		categories=('19th-century maps of Brest', 'Preußische Landesaufnahme', '19th-century maps of Belarus', 'Old maps of Belarus', '1899 maps'),
		author_override='Kartographische Abteilung der Königlich Preußischen Landesaufnahme',
		date_override='1899',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=21,
		stem='Geometric manuscript estate plan of Rymdziuny (Vilna Governorate), 1872 (Polona ZZK 24 816)',
		description_en='1872 hand-drawn color geometric estate plan of Rymdziuny (Astraviec District, Hrodna Region, Belarus; then Vilna Governorate and Uyezd), showing the apportioned half belonging to Konstancja Kurkowska (née Dauksza).',
		description_be='Рукапісны каляровы геаметрычны план маёнтка Рымдзюны (цяпер Астравецкі раён, Гродзенская вобласць, Беларусь; тады Віленскі павет Віленскай губерні) 1872 года з пазначэннем выдзеленай паловы памешчыцы Канстанцыі Адамаўны Куркоўскай з Даўкшаў.',
		categories=('Rymdziuny', 'Astraviec District', 'Vilno Governorate', '19th-century maps of Belarus', 'Old maps of Belarus', '1872 maps'),
		date_override='1872',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=24,
		stem='Manuscript estate plan of Rymdziuny (Zenkowycz heirs, Vilna Governorate), 1808 (Polona ZZK 24 817)',
		description_en='1808 hand-drawn color estate plan of Rymdziuny (Astraviec District, Hrodna Region, Belarus; then Vilna Governorate and Uyezd) belonging to the heirs of Zenkovič, compiled from the 1808 survey plans by surveyor Kamenski.',
		description_be='Рукапісны каляровы план маёнтка Рымдзюны (цяпер Астравецкі раён, Гродзенская вобласць, Беларусь; тады Віленскі павет Віленскай губерні) спадкаемцаў Зянковіча, складзены паводле планаў каморніка Каменскага 1808 года.',
		categories=('Rymdziuny', 'Astraviec District', 'Vilno Governorate', '19th-century maps of Belarus', 'Old maps of Belarus', '1808 maps'),
		author_override='Surveyor Kamenski (землемер Каменский)',
		date_override='1808',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=25,
		stem='Geographical map of the canals in Lithuania and Belarus (Geographische Charte von den Kanaelen in Lithauen), pre-1848 (Polona ZZK 5 756)',
		description_en='Copperplate engraving "Geographische Charte von den Kanaelen in Lithauen" (before 1848) depicting the historic navigable canal systems of Belarus and Lithuania, including the Ogiński Canal (connecting the Niemen and Pripyat basins), the Royal / Dnieper–Bug Canal, and the Berezina waterway.',
		description_be='Медзярытавая карта «Geographische Charte von den Kanaelen in Lithauen» (да 1848 года) з выявай гістарычных суднаходных каналаў Беларусі і Літвы, уключаючы Агінскі канал, Дняпроўска-Бугскі (Каралеўскі) канал і Бярэзінскую водную сістэму.',
		categories=('Canals in Belarus', 'Dnieper–Bug Canal', '19th-century maps of Belarus', 'Old maps of Belarus'),
		date_override='before 1848',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=26,
		stem='Pinsk, 1893 Prussian General Staff color topographic map (Polona ZZK S-5 623 A)',
		description_en='1893 multicolor topographic map sheet "Pińsk" (Pinsk and Polesian surroundings, Brest Region, Belarus) published by the Cartographic Department of the Royal Prussian Land Survey (Königliche Preußische Landesaufnahme), Berlin.',
		description_be='Шматколерная тапаграфічная карта «Pińsk» (Пінск і палескія ваколіцы, Брэсцкая вобласць, Беларусь) 1893 года, выдадзеная Картаграфічным аддзелам Каралеўскай прускай земскай здымкі, Берлін.',
		categories=('Maps of Pinsk', 'Maps of Polesia', 'Preußische Landesaufnahme', '19th-century maps of Belarus', 'Old maps of Belarus', '1893 maps'),
		author_override='Kartographische Abteilung der Königlich Preußischen Landesaufnahme',
		date_override='1893',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=30,
		stem='Palatinates of Navahrudak, Podlachia and Brest-Litovsk by Antonio Zatta, Venice 1781 (Polona ZZK 22 732)',
		description_en='High-resolution archival scan of Antonio Zatta\'s 1781 copperplate map "Li Palatinati di Nowogrodek, Podlachia e Brzesk Littew", drawn after Giovanni Antonio Rizzi Zannoni\'s Polish Atlas and engraved by Giovanni Marco Pitteri and Giovanni Zuliani, Venice, 1781.',
		description_be='Архіўны скан высокага разрознення медзярытавай карты Антоніа Дзаты «Li Palatinati di Nowogrodek, Podlachia e Brzesk Littew» (ваяводствы Навагрудскае, Падляшскае і Берасцейскае) паводле атласа Джавані Антоніа Рыцы Дзаноні, Венецыя, 1781 год.',
		categories=('Maps by Antonio Zatta', 'Giovanni Antonio Rizzi Zannoni', 'Maps of Navahrudak', '18th-century maps of Brest', 'Maps of Polesia', '18th-century maps of Belarus', 'Old maps of Belarus', '1781 maps'),
		author_override='Antonio Zatta (1730–1804), after Giovanni Antonio Rizzi Zannoni (1736–1814); engraved by Giovanni Marco Pitteri (1702–1786) and Giovanni Zuliani (1730–ca. 1814)',
		date_override='1781',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=33,
		stem='Plan of the Battle of Lesnaya (28 September 1708), bilingual Russian-French lithograph, Saint Petersburg 1819 (Polona ZZK 3 480)',
		description_en='1819 bilingual Russian-French military lithograph plan of the Battle of Lesnaya (Lasnaja, Mahilioŭ Region, Belarus) fought on 28 September 1708 between Peter I\'s Russian corps and General Lewenhaupt\'s Swedish corps during the Great Northern War; compiled by Aleksandr Khatov and Dmitrii Buturlin, lithographed by Baron Aleksandr Fridriks, Military Printing Office of the General Staff, Saint Petersburg.',
		description_be='Двухмоўны руска-французскі ваенны літаграфічны план бітвы пры вёсцы Лясной (цяпер Слаўгарадскі раён Магілёўскай вобласці, Беларусь) 28 верасня 1708 года падчас Паўночнай вайны; складзены А. Хатавым і Д. Бутурліным, літаграфія барона А. Фрыдрыкса, Санкт-Пецярбург, 1819 год.',
		categories=('Battle of Lesnaya', 'Great Northern War', '19th-century maps of Belarus', 'Old maps of Belarus', '1819 maps'),
		author_override='Compiled by Aleksandr Khatov and Dmitrii Buturlin (1790–1849); lithographed by Baron Aleksandr Fridriks',
		date_override='1819 (depicting 1708)',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=35,
		stem='Map of Asmiany County (Powiat oszmianski 1896) by Czeslaw Jankowski, 1896 (Polona ZZK 28 298)',
		description_en='1896 lithographed map "Powiat oszmiański 1896" (Ašmiany / Oszmiana County, Vilna Governorate, now mostly Hrodna Region, Belarus) by Czesław Jankowski (1857–1929), Saint Petersburg, 1896.',
		description_be='Літаграфічная карта «Powiat oszmiański 1896» (Ашмянскі павет Віленскай губерні, цяпер пераважна Гродзенская вобласць, Беларусь) працы Чэслава Янкоўскага (1857–1929), Санкт-Пецярбург, 1896 год.',
		categories=('Ašmiany', 'Ašmiany District', 'Vilno Governorate', 'Czesław Jankowski', '19th-century maps of Belarus', 'Old maps of Belarus', '1896 maps'),
		author_override='Czesław Jankowski (1857–1929)',
		date_override='1896',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=36,
		stem='Historical map of the Land of Polotsk up to the late 14th century (Karta Polockoj zemli do konca XIV stoletija) by V. E. Danilevich, Kyiv 1896 (Polona ZZK 1 875)',
		description_en='1896 historical map "Karta Polockoj zemli do konca XIV stolětija" (Map of the Polotsk Land / Principality of Polotsk up to the end of the 14th century) from Vasilii Danilevich\'s monograph "Očerk istorii Polockoj zemli do konca XIV stolětija", printed at St. Vladimir Imperial University Lithography (V. I. Zavadzkii), Kyiv, 1896.',
		description_be='Гістарычная карта «Карта Полоцкой земли до конца XIV столетия» (Полацкае княства да канца XIV стагоддзя) з манаграфіі Васіля Яўхімавіча Данілевіча «Нарыс гісторыі Полацкай зямлі да канца XIV стагоддзя», Кіеў, 1896 год.',
		categories=('Principality of Polotsk', 'Old maps of Polotsk', 'Maps of Polotsk', '19th-century maps of Belarus', 'Old maps of Belarus', '1896 maps'),
		author_override='Vasilii Efimovich Danilevich (1872–1936)',
		date_override='1896',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=44,
		stem='Plan of the fortified camp at Hrodna (Grodno) in January-February 1706, bilingual Russian-French lithograph, Saint Petersburg 1819 (Polona ZZK 1 832)',
		description_en='1819 bilingual Russian-French military lithograph plan of the fortified Russian army camp at Hrodna (Grodno, Belarus) under Field Marshal Ogilvy in January–February 1706 during the Great Northern War; compiled by Aleksandr Khatov and Dmitrii Buturlin, lithographed by Baron Aleksandr Fridriks, Saint Petersburg.',
		description_be='Двухмоўны руска-французскі ваенны літаграфічны план умацаванага лагера расійскай арміі пад камандаваннем фельдмаршала Агільві каля Гродна (Беларусь) у студзені–лютым 1706 года падчас Паўночнай вайны; Санкт-Пецярбург, 1819 год.',
		categories=('Old maps of Hrodna', 'Great Northern War', '19th-century maps of Belarus', 'Old maps of Belarus', '1819 maps'),
		author_override='Compiled by Aleksandr Khatov and Dmitrii Buturlin (1790–1849); lithographed by Baron Aleksandr Fridriks',
		date_override='1819 (depicting 1706)',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=46,
		stem='Fortified camp of Duke Janusz Radziwill at Recyca (1651) - Castra defensiva Ducis Radivily Reciciae, Frankfurt 1663 (Polona ZZK 14 735)',
		description_en='1663 copperplate engraving "Castra defensiva Ducis Radivily Reciciae" depicting the 1651 fortified camp of Lithuanian Field Hetman Janusz Radziwiłł at Rečyca on the Dnieper (Belarus) during the Khmelnytsky Uprising, with rampart cross-section inset; after a drawing by Krzysztof Eygird, published by Matthäus Merian\'s heirs in Frankfurt am Main, 1663.',
		description_be='Медзярыт 1663 года «Castra defensiva Ducis Radivily Reciciae» з выявай умацаванага лагера польнага гетмана літоўскага Януша Радзівіла каля Рэчыцы на Дняпры (Беларусь) у 1651 годзе, з профілем вала ў ніжнім левым куце; паводле малюнка Крыштафа Эйгірда, Франкфурт-на-Майне, спадкаемцы Матэўса Мерыяна, 1663 год.',
		categories=('Rečyca', 'Janusz Radziwiłł (1612–1655)', 'Khmelnytsky Uprising', '17th-century maps of Belarus', 'Old maps of Belarus', '1663 maps'),
		author_override='Matthäus Merian\'s heirs (Frankfurt am Main), after Krzysztof Eygird',
		date_override='1663 (depicting 1651)',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=56,
		stem='Pinsk County in Southern Lithuania (Powiat Pinski w Litwie Poludniowey), 1772 multicolor manuscript map after Rizzi Zannoni (Polona ZZK 2 021)',
		description_en='1772 multicolor hand-drawn manuscript map "Część Pułnocna Woiewudztw wołyńskiego y kijowskiego : Powiat Piński w Litwie Południowey" (Pinsk County in Southern Lithuania / Polesia, Belarus), with bilingual Polish and French title, after Giovanni Antonio Rizzi Zannoni.',
		description_be='Шматколерная рукапісная карта 1772 года «Część Pułnocna Woiewudztw wołyńskiego y kijowskiego : Powiat Piński w Litwie Południowey» (Пінскі павет у Паўднёвай Літве / Палессі, Беларусь) з польскім і французскім загалоўкамі паводле Джавані Антоніа Рыцы Дзаноні.',
		categories=('Maps of Pinsk', 'Maps of Polesia', 'Giovanni Antonio Rizzi Zannoni', '18th-century maps of Belarus', 'Old maps of Belarus', '1772 maps'),
		author_override='After Giovanni Antonio Rizzi Zannoni (1736–1814)',
		date_override='1772',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=65,
		stem='Map of Russian Lithuania (Charte von Russisch Litauen - First Partition of Eastern Belarus), Homann Heirs, Nuremberg 1775 (Polona ZZK 502)',
		description_en='1775 hand-colored copperplate map "Charte von Russisch Litauen" published by Homann Heirs (Homännische Erben) in Nuremberg, depicting the territories of the Grand Duchy of Lithuania annexed by the Russian Empire in the First Partition of 1772 (Vitebsk, Mścisłaŭ, and parts of Polotsk and Minsk Voivodeships in eastern Belarus).',
		description_be='Уручную расфарбаваны медзярыт 1775 года «Charte von Russisch Litauen» выдавецтва спадкаемцаў Гомана (Нюрнберг), які паказвае землі Вялікага Княства Літоўскага, далучаныя да Расійскай імперыі паводле Першага падзелу Рэчы Паспалітай 1772 года (Віцебскае, Мсціслаўскае і часткі Полацкага і Мінскага ваяводстваў).',
		categories=('Maps by Homannsche Erben', 'Viciebsk', 'Mscislaŭ', 'Old maps of Polotsk', '18th-century maps of Belarus', 'Old maps of Belarus', '1775 maps'),
		author_override='Homann Heirs (Homännische Erben)',
		date_override='1775',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=71,
		stem='Palatinates of Minsk and Mscislau with Rahacou and Recyca by Nicolas Sanson, Paris 1666 (Polona ZZK 267)',
		description_en='1666 hand-colored copperplate map "Partie de Lithuanie ou sont en partie les palatinats de Minsk, et Mseislaw : et les Seign.ries ou terres de Rohaczow, Rzeczica..." by Nicolas Sanson (1600–1667), engraved by Abraham Peyrounin and published by Pierre Mariette, Paris, 1666.',
		description_be='Уручную расфарбаваны медзярыт 1666 года «Partie de Lithuanie ou sont en partie les palatinats de Minsk, et Mseislaw...» (Мінскае і Мсціслаўскае ваяводствы, Рагачоўшчына і Рэчыччына) працы Нікаля Сансона (1600–1667), гравіраваны Абрагамам Пейруненам, выдадзены П’ерам Мар’етам, Парыж, 1666 год.',
		categories=('Maps by Nicolas Sanson', 'Old maps of Minsk', 'Mscislaŭ', 'Rečyca', '17th-century maps of Belarus', 'Old maps of Belarus', '1666 maps'),
		author_override='{{Creator:Nicolas Sanson}}; engraved by Abraham Peyrounin (1620–1666)',
		date_override='1666',
	),
	CuratedBatch5Item(
		source_pool='maps',
		idx=97,
		stem='Map of the Polesian Marshes (Nova et nunc primum edita Paludum Polesiae tabula) by Daniel Zwicker, 1837 Vilnius lithograph (Polona ZZK 1 537)',
		description_en='1837 Vilnius lithograph by Józef Oziębłowski reproducing Daniel Zwicker\'s (1612–1678) celebrated 1650 map "Nova et nunc primum edita Paludum Polesiae tabula" (originally engraved by Wilhelm Hondius) — the first detailed cartographic depiction of the Polesian Marshes (Pinsk Marshes, southern Belarus).',
		description_be='Віленская літаграфія 1837 года майстэрні Юзафа Азямблоўскага, якая ўзнаўляе знакамітую карту Палескіх балотаў «Nova et nunc primum edita Paludum Polesiae tabula» Даніэля Цвікера (1612–1678; першапачатковая гравюра Вільгельма Гондзіуса, 1650) — першую падрабязную карту Беларускага Палесся.',
		categories=('Maps of Polesia', 'Polesia', 'Maps of Pinsk', '17th-century maps of Belarus', '19th-century maps of Belarus', 'Old maps of Belarus', '1837 maps'),
		author_override='Daniel Zwicker (1612–1678), after engraving by Wilhelm Hondius (after 1597–1652); lithographed by Józef Oziębłowski (1837)',
		date_override='1837 (original 1650)',
	),
	CuratedBatch5Item(
		source_pool='postcards',
		idx=17,
		stem='Watering horses near Parecca (Tranke bei Porietschje, Hrodna District), 1917 WWI postcard (Polona Poczt.11675)',
		description_en='1917 World War I photographic postcard "Tränke bei Porietschje" showing horse-drawn carts watering horses in a river near Parečča (Hrodna District, Belarus); published by Verlag für allgemeines Wissen, Berlin W.9, postmarked 12 April 1917.',
		description_be='Фотапаштоўка часоў Першай сусветнай вайны «Tränke bei Porietschje» (вадапой коней каля Парэчча, Гродзенскі раён, Беларусь), выдадзена «Verlag für allgemeines Wissen» (Берлін), паштовы штэмпель 12 красавіка 1917 года.',
		categories=('Parečča, Hrodna District', 'Hrodna District', 'Postcards of Belarus', '1917 postcards'),
		author_override='Unknown photographer (published by Verlag für allgemeines Wissen, Berlin)',
		date_override='1917 (postmarked 12 April 1917)',
		anonymous_published_country='EU',
	),
	CuratedBatch5Item(
		source_pool='postcards',
		idx=30,
		stem='Church of Saints Simon and Helena (Red Church) in Minsk (Kosciol w Minsku Gubernialnym), 1910 color postcard (Polona Poczt.16524)',
		description_en='1910 color illustrated postcard "Kościół w Mińsku Gubernialnym" depicting the newly completed Church of Saints Simon and Helena (Red Church) in Minsk, Belarus, together with its original parish building.',
		description_be='Каляровая ілюстраваная паштоўка 1910 года «Kościół w Mińsku Gubernialnym» з выявай новазбудаванага касцёла Святых Сымона і Алены (Чырвонага касцёла) у Мінску (Беларусь) разам з плябаніяй.',
		categories=('Church of Saints Simon and Helena, Minsk', 'Postcards of Minsk', 'Postcards of Belarus', '1910 postcards'),
		author_override='{{unknown|author}}',
		date_override='1910',
		anonymous_published_country='BY',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 5 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 5 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
	'''Download archival IIIF scans and upload all curated Batch 5 maps and postcards sequentially.'''
	maps_meta = json.loads(MAPS_META_PATH.read_text(encoding='utf-8'))['standalone']
	maps_by_idx = {int(row['standalone_index']): row for row in maps_meta}
	postcards_meta = json.loads(POSTCARDS_META_PATH.read_text(encoding='utf-8'))
	postcards_by_idx = {i + 1: row for i, row in enumerate(postcards_meta)}

	client = PolonaClient(timeout=30)
	FULL_DIR.mkdir(parents=True, exist_ok=True)

	receipts = load_receipts()
	done_oids = {str(r['object_id']) for r in receipts if r.get('status') in ('uploaded', 'skipped_sha1')}

	for order_num, spec in enumerate(BATCH5_ITEMS, 1):
		raw_row = maps_by_idx[spec.idx] if spec.source_pool == 'maps' else postcards_by_idx[spec.idx]
		rec = parse_search_hit(raw_row['raw_search_hit'], raw_row['raw_object_json'])
		if rec.object_id in done_oids:
			print(f'SKIP already processed [{order_num:02d}/{len(BATCH5_ITEMS)}] {rec.object_id}', flush=True)
			continue

		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			anonymous_published_country=spec.anonymous_published_country,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order_num:02d}] ({rec.title}): {decision.reason}')

		tile0 = rec.tiles[0]
		local_path = FULL_DIR / f'{order_num:02d}_{spec.source_pool}_{spec.idx:02d}_{rec.object_id[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10000:
			raw_bytes = local_path.read_bytes()
			sha1_hex = hashlib.sha1(raw_bytes).hexdigest()
			sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.time()
			raw_bytes, sha1_hex, sha256_hex = client.download_image(tile0.image_url('max'), local_path, timeout=240)
			print(
				f'DOWNLOADED [{order_num:02d}/{len(BATCH5_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {time.time() - t0:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			w, h = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1_hex)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order_num:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'idx': spec.idx,
				'source_pool': spec.source_pool,
				'object_id': rec.object_id,
				'old_id': rec.old_id,
				'status': 'skipped_sha1',
				'existing_titles': dup_sha1,
				'sha1': sha1_hex,
			})
			save_receipts(receipts)
			continue

		target_filename = commons_ops.sanitize_commons_filename(spec.stem, '.jpg')
		wikitext = commons_ops.build_commons_wikitext(
			rec,
			decision,
			description_en=spec.description_en,
			description_be=spec.description_be,
			categories=spec.categories,
			page_index=0,
			use_artwork_template=False,
			author_override=spec.author_override,
			date_override=spec.date_override,
		)
		summary = (
			f'Upload archival public-domain scan from Polona.pl ({w}×{h} px, {rec.call_number or rec.object_id}): '
			f'{rec.title}'
		)

		t_up = time.time()
		uploaded = commons_ops.upload_to_commons(local_path, target_filename, wikitext, summary)
		print(
			f'UPLOADED [{order_num:02d}/{len(BATCH5_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) '
			f'in {time.time() - t_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'idx': spec.idx,
			'source_pool': spec.source_pool,
			'object_id': rec.object_id,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.item_url,
			'commons_title': uploaded['title'],
			'commons_url': uploaded['url'],
			'sha1': uploaded['sha1'],
			'sha256': sha256_hex,
			'width': uploaded['width'],
			'height': uploaded['height'],
			'bytes': uploaded['size'],
			'license': decision.license_wikitext,
			'status': 'uploaded',
		})
		save_receipts(receipts)
		time.sleep(2.0)

	uploaded_count = len([r for r in receipts if r.get('status') == 'uploaded'])
	print(f'BATCH 5 COMPLETE: {uploaded_count} uploaded', flush=True)


if __name__ == '__main__':
	main()

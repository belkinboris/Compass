# -*- coding: utf-8 -*-
"""Правки из resolve_duplicates.py (2026-12-11): поля, которые дочитывание
чтением дубликатов дополнило существующим карточкам-кандидатам, а не
новым черновикам — сама сделка не изменилась, изменилось то, что о
ней узнали.
"""

FIXES = [{'id': 'gmru-vim-poklonka', 'field': 'src', 'old': [['Ведомости', 'https://www.vedomosti.ru/realty/articles/2026/07/06/1211350-bivshaya-struktura-vtb-mozhet-zakrit-odnu-iz-krupneishih-sdelok'], ['РИА Недвижимость', 'https://realty.ria.ru/20261201/zpikf-2135115720.html'], ['Ведомости', 'https://www.vedomosti.ru/realty/articles/2026/12/01/1416881-kompaniya-vim-sberezheniya']], 'new': ['ALUMNI Partners (Telegram)', 'https://t.me/alumnipartnerslawfirm/2923'], 'quote': 'Ключевыми участниками команды ALUMNI Partners выступили партнер Рустам Алиев и советник Дмитрий Ильин', 'why': 'источник сведений о консультанте покупателя'}]
